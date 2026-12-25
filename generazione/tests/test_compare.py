"""`confronta`: la bozza contro il ciclo scritto da una persona. RDR, ciclo e codici inventati."""

from pathlib import Path

import pytest
from pdf_factory import build_pdf
from pvrm320_report_fixtures import block, page
from rdr_factory import BLEND_DM, ETCH_DM, rdr_form
from typer.testing import CliRunner

from cycle_generation.cli import app
from cycle_generation.compare import compare, read_written
from cycle_generation.draft import make_draft
from cycle_generation.rdr import read_rdr
from cycle_generation.rules import load_rules

# il ciclo vero: il lavaggio in più, niente bilanciatura, il collaudo che nomina la raccordatura
WRITTEN = [
    ("005", ["QUESTO CICLO DI PROVA DESCRIVE LA RIPARAZIONE."]),
    ("010", ["PRELIEVO E IDENTIFICAZIONE."]),
    ("020", ["PRESA IN CARICO DA PERIZIA."]),
    ("030", ["PULIRE IL PEZZO."]),
    ("050", ["ESEGUIRE LA RACCORDATURA SECONDO", BLEND_DM]),
    ("055", ["AVVISARE IL REPARTO."]),
    ("065", ["LIQUIDI PENETRANTI SECONDO", ETCH_DM]),
    ("075", ["MARCARE IL NUMERO."]),
    ("080", ["COLLAUDO VISIVO DELLA RACCORDATURA."]),
    ("090", ["PRESERVAZIONE DEL PEZZO."]),
    ("100", ["COLLAUDO FINALE."]),
]


def written(operations: list[tuple[str, list[str]]]) -> bytes:
    rows = [line for number, text in operations for line in block(["QQ/900"], number, text)]
    return build_pdf([page(1, rows, repair="A3", note="S30/00001")])


def test_the_counts_say_what_the_draft_misses_and_adds() -> None:
    rules = load_rules()
    draft = make_draft(read_rdr(rdr_form()), rules)
    found = compare(draft, read_written(written(WRITTEN)), rules)
    assert (found.drafted, found.written) == (10, 11)
    assert found.operations.same == 9
    assert found.operations.missing == ("LAVAGGIO",)
    assert found.operations.extra == ("BILANCIATURA",)
    assert found.same_order and found.same_number == 8  # l'FPI è la 065 invece della 070
    assert found.unknown_written == ("055",) and not found.unknown_drafted
    assert (found.documents.same, len(found.documents.missing)) == (1, 1)


def test_another_order_is_said() -> None:
    rules = load_rules()
    draft = make_draft(read_rdr(rdr_form()), rules)
    moved = [WRITTEN[0], WRITTEN[2], WRITTEN[1], *WRITTEN[3:]]
    renumbered = [(number, text) for (number, _), (_, text) in zip(WRITTEN, moved, strict=True)]
    assert not compare(draft, read_written(written(renumbered)), rules).same_order


def test_the_command_shows_only_counts(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    Path("rdr.pdf").write_bytes(rdr_form())
    Path("ciclo.pdf").write_bytes(written(WRITTEN))
    result = CliRunner().invoke(app, ["confronta", "rdr.pdf", "ciclo.pdf"])
    assert result.exit_code == 0, result.output
    assert "Uguali 9, mancanti 1 (LAVAGGIO), di troppo 1 (BILANCIATURA)." in result.output
    assert "nel ciclo vero 1 (055)" in result.output
    assert "EJ" not in result.output and "E2-" not in result.output
    assert sorted(path.name for path in tmp_path.iterdir()) == ["ciclo.pdf", "rdr.pdf"]
    wrong = CliRunner().invoke(app, ["confronta", "rdr.pdf", "rdr.pdf"])
    assert wrong.exit_code == 1 and "Confronto non fatto." in wrong.output
