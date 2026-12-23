"""MG250: ogni DT con il file del suo data module (PDF disegnati, codici inventati)."""

from pathlib import Path

import pytest
from pdf_factory import build_drawn_pdf, build_pdf
from pvrm320_report_fixtures import TIMED_PRINT
from test_sheet_grid import BOLT, DM_A, DM_B, DM_C, Row, draw, italian
from test_technical_sheet import CHANGES_IT
from typer.testing import CliRunner

from cycle_validation import cli
from cycle_validation.evaluation.module_match import codes_in, module_folder

ATTACHED = "DMC-{}_{}.pdf"


def name_of(code: str, issue: str = "002") -> str:
    return ATTACHED.format(code.replace("-", ""), issue)


def module_pdf(code: str, engine: str = "XX200, 1") -> bytes:
    return build_pdf([f"DMC:   {code}\nEffectivity:  {engine}\nProcedure"])


def washing(root: Path, name: str, rows: list[Row], print_text: str = TIMED_PRINT) -> None:
    page, lines = draw(italian(), rows, CHANGES_IT)
    (root / name / "DT").mkdir(parents=True)
    (root / name / "DT" / "020.pdf").write_bytes(build_drawn_pdf([page], [lines]))
    (root / name / "ciclo.pdf").write_bytes(build_pdf([print_text]))


def run(root: Path, *more: str) -> list[str]:
    result = CliRunner().invoke(cli.app, ["dm-dei-dt", str(root), *more])
    assert result.exit_code == 0, result.output
    return result.output.splitlines()


def test_each_sheet_gets_its_module_files(tmp_path: Path) -> None:
    washing(tmp_path, "L1", [BOLT])
    cut = "-".join(part for part in DM_C.split("-") if part != "11")
    washing(tmp_path, "L2", [("Dado\n(RN-XX-136-0014)", "AB3043G04", "1", f"PG100\n({cut})")])
    folder = tmp_path / "data module"
    folder.mkdir()
    (folder / name_of(DM_A)).write_bytes(module_pdf(DM_A))
    (folder / name_of(DM_A, "001")).write_bytes(module_pdf(DM_A))
    other = DM_B.replace("04E", "04A")
    (folder / name_of(other)).write_bytes(module_pdf(other))
    # il nome del file non conta: vale il codice scritto dentro
    (folder / name_of(DM_B.replace("04E", "17E"))).write_bytes(module_pdf(DM_C))
    (folder / "altro.pdf").write_bytes(build_pdf(["un altro PDF, senza codici " * 10]))
    assert module_folder(tmp_path) == folder
    lines = run(tmp_path)
    wrong = name_of(DM_B.replace("04E", "17E"))
    assert lines == [
        "L1",
        f"  020  {DM_A} (riga 1): {name_of(DM_A)}",
        f"  020  {DM_B} (riga 1): MANCA (hai 04A, qui serve 04E: è un altro data module)",
        f"  DA CARICARE CON QUESTO CICLO: {name_of(DM_A)}",
        "L2",
        f"  020  {cut} (riga 1): al codice manca un pezzo, forse è {wrong}",
        "  DA CARICARE CON QUESTO CICLO: nessuno",
        "I TUOI DATA MODULE: 4",
        f"  {name_of(DM_A, '001')}, issue 001: non serve, hai un'issue più recente",
        f"  {name_of(DM_A)}, issue 002: L1 op. 020",
        f"  {name_of(other)}, issue 002: nessun DT lo scrive",
        f"  {wrong}, issue 002: nessun DT lo scrive [ATTENZIONE: il nome del file dice "
        f"{DM_B.replace('04E', '17E')}, dentro c'è {DM_C}]",
        "DATA MODULE DA CERCARE: 1",
        f"  {DM_B}   (L1 op. 020)",
        "DA GUARDARE:",
        "  altro.pdf: codice non trovato, né dentro né nel nome",
    ]


def test_another_engine_and_a_print_that_is_not_read(tmp_path: Path) -> None:
    washing(tmp_path, "L1", [BOLT], "un altro PDF")
    folder = tmp_path / "moduli"
    folder.mkdir()
    (folder / name_of(DM_A)).write_bytes(module_pdf(DM_A, "XX999, 7"))
    assert CliRunner().invoke(cli.app, ["dm-dei-dt", str(tmp_path)]).exit_code != 0
    lines = run(tmp_path, "--dm", str(folder))
    assert "ATTENZIONE: motore o versione diversi dal DT" in lines[1]
    assert lines[-2:] == ["DA GUARDARE:", "  L1: la stampa non si legge, valgono solo i DT"]


@pytest.mark.parametrize(
    "text",
    [
        DM_A,
        DM_A.replace("-", ""),
        f"DMC-{DM_A.replace('-', '')}",
        DM_A.replace("01A-300B", "01A300B"),
    ],
)
def test_attached_codes_get_their_dashes(text: str) -> None:
    assert codes_in(f"vedi {text}.") == [DM_A]


def test_the_same_code_in_the_print_is_not_said_twice(tmp_path: Path) -> None:
    # la stampa scrive lo stesso codice del DT, ma dimentica un trattino
    text = TIMED_PRINT.replace("RN-XX-100-0001", DM_A.replace("01A-300B", "01A300B"))
    assert text != TIMED_PRINT
    washing(tmp_path, "L1", [BOLT], text)
    folder = tmp_path / "data module"
    folder.mkdir()
    (folder / name_of(DM_A)).write_bytes(module_pdf(DM_A))
    lines = run(tmp_path)
    assert [line for line in lines if DM_A in line] == [f"  020  {DM_A} (riga 1): {name_of(DM_A)}"]
    assert not any("01A300B-" in line for line in lines)


def test_a_folder_without_washings_stops(tmp_path: Path) -> None:
    assert CliRunner().invoke(cli.app, ["dm-dei-dt", str(tmp_path)]).exit_code != 0
    assert CliRunner().invoke(cli.app, ["dm-dei-dt", str(tmp_path / "no")]).exit_code != 0
