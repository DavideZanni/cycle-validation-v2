"""MG262: un ciclo provato con i documenti della sua cartella, senza modello e senza AWS."""

from pathlib import Path

from pdf_factory import build_pdf
from pvrm320_report_fixtures import TIMED_PRINT
from test_technical_sheet import PAGE_1, RN_TEXTS
from typer.testing import CliRunner

from cycle_validation import cli
from cycle_validation.evaluation.folder_trial import cycle_folders

PRINT = (
    TIMED_PRINT.replace("11AA-B02-CC1-01", "XX-AA-0001     ")
    .replace("10-06-22", "30-06-26")
    .replace("OEM: XX-X1 ", "OEM: EJ-Z999")
)
SECOND_TASK = (
    "          *       *  Task.....: RN-XX-100-0002           *                *     *\nSCHEDA"
)


def note(code: str, issue: str) -> bytes:
    body = [x for x in RN_TEXTS[(code, issue)] if not x.startswith(("<!--", "REPAIR NOTE"))]
    return build_pdf(["\n".join([f"REPAIR NOTE {code}-{issue}", *body])])


def washing(root: Path, name: str, notes: dict[str, bytes]) -> Path:
    folder = root / name
    (folder / "DT").mkdir(parents=True)
    (folder / "RN" / "nuove").mkdir(parents=True)
    (folder / "ciclo.pdf").write_bytes(build_pdf([PRINT.replace("SCHEDA", SECOND_TASK, 1)]))
    (folder / "DT" / "020.pdf").write_bytes(build_pdf(["\n".join(PAGE_1)]))
    for file, data in notes.items():
        (folder / "RN" / "nuove" / file).write_bytes(data)
    return folder


def test_every_cycle_with_the_documents_of_its_folder(tmp_path: Path) -> None:
    first, second = note("RN-XX-100-0001", "08"), note("RN-XX-100-0002", "01")
    linked = note("RN-XX-100-0003", "01")
    good = washing(tmp_path, "L1", {"a.pdf": first, "b.pdf": second, "c.pdf": linked})
    washing(tmp_path, "L2", {"a.pdf": first, "rotto.pdf": b"%PDF"})
    (tmp_path / "data module").mkdir()
    (tmp_path / "data module" / "x.pdf").write_bytes(first)
    (tmp_path / "vuota").mkdir()
    assert [folder.name for folder in cycle_folders(tmp_path)] == ["L1", "L2"]

    result = CliRunner().invoke(cli.app, ["prova-cartelle", str(tmp_path)])
    assert result.exit_code == 0, result.output
    one, two = result.output.split("L2: ")
    assert one.startswith("L1: 1 DT, 3 documenti, 0 data module, ")
    assert "In alto" not in one
    assert "  DT giusti: 020\n" in one
    assert "In alto: Documenti da caricare con il ciclo: RN-XX-100-0002." in two
    assert "2 di 2 non letto" in two
    assert "    2 = rotto.pdf\n" in two
    assert "Riga 2 (pag. 1): RN-XX-100-0002 non è tra i documenti: va caricata." in two
    # una cartella sola; due stampe non si provano
    alone = CliRunner().invoke(cli.app, ["prova-cartelle", str(good)])
    assert alone.output.startswith("L1: 1 DT")
    (good / "altra.pdf").write_bytes(first)
    twice = CliRunner().invoke(cli.app, ["prova-cartelle", str(good)])
    assert "NON PROVATO: 2 PDF" in twice.output
    assert CliRunner().invoke(cli.app, ["prova-cartelle", str(tmp_path / "vuota")]).exit_code == 1
    assert CliRunner().invoke(cli.app, ["prova-cartelle", str(tmp_path / "no")]).exit_code == 1
