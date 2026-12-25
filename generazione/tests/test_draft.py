"""Dalla RDR all'Excel, con RDR semplici senza la pagina della decisione. Codici e testi inventati."""

import errno
import io
from pathlib import Path
from typing import Any

import openpyxl
import pytest
from pdf_factory import build_pdf
from typer.testing import CliRunner

from cycle_generation.cli import app
from cycle_generation.draft import ALWAYS_BY_HAND, Draft, make_draft
from cycle_generation.errors import GenerationError
from cycle_generation.rdr import read_rdr
from cycle_generation.review import NOT_JUDGED, review
from cycle_generation.rules import load_rules
from cycle_generation.workbook import CYCLE, _write_new, write_workbook

ASKED = "Parts to be marked with RDR No.: Yes"
WORK = "1 Blend the damaged area.\n2 Local etch.\n3 Fluorescent\npenetrant inspection."
FIXED = ["005", "010", "020", "080", "090", "100"]


def rdr_pdf(work: str = WORK, asked: str = ASKED, head: str = "RDR NO: EJ11111A-02") -> bytes:
    return build_pdf([f"{head}\nISSUE 02\nEngine EJ200\n{asked}", f"EJ11111A-02\n{work}"])


def draft_of(data: bytes) -> Draft:
    return make_draft(read_rdr(data), load_rules())


def numbers(draft: Draft) -> list[str]:
    return [operation.number for operation in draft.operations]


def cells(path: Path, sheet: str = "Ciclo") -> dict[str, dict[str, Any]]:
    rows = list(openpyxl.load_workbook(path)[sheet].iter_rows(values_only=True))
    at = rows[0].index("Op.")
    return {str(row[at]): dict(zip(rows[0], row, strict=True)) for row in rows[1:]}


def test_without_the_decision_the_words_give_the_operations() -> None:
    draft = draft_of(rdr_pdf())
    assert numbers(draft) == ["005", "010", "020", "050", "060", "070", "075", "080", "090", "100"]
    assert (draft.code, draft.issue) == ("EJ11111A", "02")
    by_number = {operation.number: operation for operation in draft.operations}
    assert by_number["075"].description.startswith("MARCARE IL SEGUENTE NUMERO: EJ11111A.")
    assert by_number["050"].quote == "1 Blend the damaged area."
    assert by_number["050"].missing[0] == "se la RDR la chiede davvero"
    # una parola doppia che va a capo si trova lo stesso
    assert by_number["070"].quote == "3 Fluorescent penetrant inspection."
    assert by_number["010"].missing == ()
    assert "Decision of approval nominee" in draft.notes[0]
    assert draft.notes[-1] == ALWAYS_BY_HAND


def test_what_the_rdr_does_not_say_is_not_invented() -> None:
    draft = draft_of(rdr_pdf(work="Nothing to do.", asked="Parts to be marked with RDR No.: No"))
    assert numbers(draft) == FIXED
    assert "RACCORDATURA, ATTACCO ACIDO, FPI" in draft.notes[1]
    assert draft.notes[2] == "Niente marcatura: la RDR risponde No (pagina 1)."


def test_a_marking_answer_that_cannot_be_read_is_left_to_the_person() -> None:
    draft = draft_of(rdr_pdf(asked="Parts to be marked with RDR No"))
    marking = next(o for o in draft.operations if o.number == "075")
    assert marking.missing[0] == "se la RDR chiede la marcatura"


@pytest.mark.parametrize("word", ["sketch", "stretching", "FPIX", "unblended"])
def test_a_piece_of_a_word_is_not_an_operation(word: str) -> None:
    assert numbers(draft_of(rdr_pdf(work=f"See {word} below."))) == [*FIXED[:3], "075", *FIXED[3:]]


@pytest.mark.parametrize(
    ("data", "message"),
    [
        (rdr_pdf(head="REPAIR NOTE RN-100-0001-05"), "RN, non una RDR"),
        (build_pdf(["Una lettera qualunque, senza codici."] * 2), "Il codice nella testata"),
        (build_pdf(["RDR NO: EJ11111A-02"])[:200], "La RDR non si legge"),
        (b"non un pdf", "La RDR non si legge"),
        (b"", "La RDR non si legge"),
    ],
)
def test_a_file_that_is_not_an_rdr_is_refused(data: bytes, message: str) -> None:
    with pytest.raises(GenerationError, match=message):
        read_rdr(data)


def test_the_validation_checks_the_draft() -> None:
    rdr = read_rdr(rdr_pdf())
    checked = review(make_draft(rdr, load_rules()), rdr)
    assert checked.operations["075"].startswith("Testo: No errors found.")  # marcatura confermata
    assert checked.operations["050"] == f"Testo: {NOT_JUDGED}"
    assert checked.source.startswith("No errors found.") and not checked.problems


def test_the_workbook_keeps_the_text_as_it_is_written(tmp_path: Path) -> None:
    rdr = read_rdr(rdr_pdf(work="=SUM(A1) blend"))
    draft = make_draft(rdr, load_rules())
    path = tmp_path / "nuova" / "bozza.xlsx"
    write_workbook(draft, rdr, review(draft, rdr), path)
    row = cells(path)["050"]
    assert list(row) == [title for title, _ in CYCLE]
    assert row["Targa"] is None and row["Tempi"] is None
    assert cells(path, "Da dove viene")["050"]["Testo della RDR"] == "=SUM(A1) blend"
    book = openpyxl.load_workbook(path)
    assert all(
        cell.data_type != "f" for sheet in book for line in sheet.iter_rows() for cell in line
    )


def test_the_command_writes_once_and_shows_no_codes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    (tmp_path / "rdr.pdf").write_bytes(rdr_pdf())
    first = CliRunner().invoke(app, ["bozza", "rdr.pdf"])
    assert first.exit_code == 0, first.output
    (written,) = (tmp_path / "runs").glob("bozza-*.xlsx")
    assert "11111" not in first.output and "11111" not in written.name
    assert (tmp_path / "runs" / ".gitignore").read_text("utf-8") == "*\n"
    before = written.read_bytes()
    again = CliRunner().invoke(app, ["bozza", "rdr.pdf"])
    assert again.exit_code == 1 and "c'è già" in again.output
    assert written.read_bytes() == before


def test_a_place_where_nothing_can_be_written_is_said(tmp_path: Path) -> None:
    (tmp_path / "rdr.pdf").write_bytes(rdr_pdf())
    (tmp_path / "occupato").write_text("un file, non una cartella", "utf-8")
    where = tmp_path / "occupato" / "bozza.xlsx"
    said = CliRunner().invoke(app, ["bozza", str(tmp_path / "rdr.pdf"), "--uscita", str(where)])
    assert said.exit_code == 1 and "non si può scrivere" in said.output


def test_a_full_disk_leaves_no_half_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    class FullDisk(io.FileIO):
        def write(self, data: Any) -> int:
            super().write(data[:10])
            raise OSError(errno.ENOSPC, "No space left on device")

    monkeypatch.setattr(Path, "open", lambda path, mode: FullDisk(path, mode))
    path = tmp_path / "bozza.xlsx"
    with pytest.raises(GenerationError, match="non si può scrivere"):
        _write_new(path, b"x" * 100)
    assert not path.exists()


def test_a_wrong_rules_file_says_where(tmp_path: Path) -> None:
    path = tmp_path / "operazioni.yaml"
    path.write_text(
        "dt_over: 9\nfixed: []\nfrom_rdr: []\nmarking: {number: '7', title: X, description: X}",
        "utf-8",
    )
    with pytest.raises(GenerationError, match=r"marking\.number"):
        load_rules(path)
