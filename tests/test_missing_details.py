"""MG206: un punto della descrizione che i documenti non dicono (scelta dell'utente, 22-12)."""

from pathlib import Path

import pytest
from kb_fixtures import memory_knowledge

from cycle_validation.checks.base import CheckContext, make_result
from cycle_validation.checks.missing_details import matters, with_missing_details
from cycle_validation.config import load_profile
from cycle_validation.domain.check import (
    MANUAL_CHECK,
    CheckName,
    CheckResult,
    Evidence,
    Reason,
    Target,
    Verdict,
)
from cycle_validation.domain.cycle import Cycle, Operation, ProcessSheet
from cycle_validation.kb.port import DocumentInfo
from cycle_validation.report.legacy_payload import feedback_text
from cycle_validation.services.machines import StaticMachineRegistry
from cycle_validation.verdict.final_rules import limit_against_quote

DOCUMENT = "Raccordare il difetto.\nRugosità 1.60 µm.\n<!-- page 2 -->\nUsare MIL-PRF-680.\n"


def run(
    note: str, tmp_path: Path, repo_root: Path, *, profile: str = "ej200", sheet: str = ""
) -> CheckResult:
    path = tmp_path / "RN-1.md"
    path.write_text(DOCUMENT, "utf-8")
    document = DocumentInfo(key="RN-1", kind="RN", path=path, version="1")
    operation = Operation(
        operation_number="020",
        operation_description="RACCORDARE IL DIFETTO, RAGGIO MINIMO 6 MM",
        machine_tag="AB1",
        process_sheet=ProcessSheet(code=sheet) if sheet else None,
    )
    ctx = CheckContext(
        Cycle(operations=[operation]),
        memory_knowledge(),
        StaticMachineRegistry([]),
        load_profile(profile, repo_root / "config" / "profiles"),
    )
    evidence = Evidence(document_key="RN-1", version="1", page=1, line=1, quote="Raccordare")
    result = make_result(
        CheckName.OPERATION_DESCRIPTION,
        Target.operation(0, operation),
        Reason.VERIFICATO,
        f"Il documento descrive la raccordatura. {MANUAL_CHECK}{note}.",
        evidence=[evidence],
        decided_by="agent",
    )
    return with_missing_details(ctx, [result], lambda _: [document])[0]


@pytest.mark.parametrize(
    "part, expected",
    [
        ("raggio minimo 6 mm", True),
        ("materiale carta abrasiva all'ossido", True),
        ("codice AMS 2644", True),
        ("grana 120", True),
        ("guanti puliti", False),
        ("scheda PG 100", False),
        ("modulo 12", False),
        ("codice del provino", False),
        ("mascheratura con materiale adesivo", False),
        ("controllo dell'op. 20", False),
        ("spessore 25 micron sul provino", True),
    ],
)
def test_only_numbers_limits_materials_and_codes_matter(part: str, expected: bool) -> None:
    assert matters(part) is expected


def test_a_missing_value_is_a_warning_and_the_gloves_are_not(
    tmp_path: Path, repo_root: Path
) -> None:
    result = run("raggio minimo 6 mm; guanti puliti", tmp_path, repo_root)
    assert (result.verdict, result.reason) == (Verdict.WARNING, Reason.DETTAGLIO_NON_TROVATO)
    assert feedback_text(result) == (
        "Warning: [da guardare] Punto non trovato nei documenti citati. Raggio minimo 6 mm. "
        "Il resto: trovato in RN-1, pag. 1."
    )
    assert run("guanti puliti", tmp_path, repo_root).verdict is Verdict.CORRETTO


def test_a_value_written_elsewhere_in_the_document_stays_ok(
    tmp_path: Path, repo_root: Path
) -> None:
    for note in ("rugosità 1,6 micron", "codice MIL-PRF-680"):
        assert run(note, tmp_path, repo_root).verdict is Verdict.CORRETTO
    assert run("codice MIL-PRF-999", tmp_path, repo_root).verdict is Verdict.WARNING


def test_the_sheet_is_named_and_civil_cycles_do_not_change(tmp_path: Path, repo_root: Path) -> None:
    text = feedback_text(run("raggio minimo 6 mm", tmp_path, repo_root, sheet="PG 100"))
    assert "Può essere nella scheda PG 100" in text
    for profile in ("mos", "dr"):
        civil = run("raggio minimo 6 mm", tmp_path, repo_root, profile=profile)
        assert civil.verdict is Verdict.CORRETTO


def test_a_reversed_limit_still_wins(tmp_path: Path, repo_root: Path) -> None:
    """Un limite al contrario resta un Error anche se manca pure un dettaglio."""
    result = run("materiale carta abrasiva", tmp_path, repo_root)
    quote = Evidence(document_key="RN-1", version="1", page=1, line=1, quote="AL MASSIMO 6 MM")
    result = result.model_copy(update={"evidence": (quote,)})
    operation = Operation(
        operation_number="020", operation_description="RACCORDARE CON RAGGIO ALMENO 6 MM"
    )
    (final,) = limit_against_quote(Cycle(operations=[operation]), [result])
    assert final.reason is Reason.LIMITE_CONTRO_CITAZIONE
