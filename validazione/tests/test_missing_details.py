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
    note: str,
    tmp_path: Path,
    repo_root: Path,
    *,
    profile: str = "ej200",
    sheet: str = "",
    description: str = "RACCORDARE IL DIFETTO, RAGGIO MINIMO 6 MM",
    document_text: str = DOCUMENT,
) -> CheckResult:
    path = tmp_path / "RN-1.md"
    path.write_text(document_text, "utf-8")
    document = DocumentInfo(key="RN-1", kind="RN", path=path, version="1")
    operation = Operation(
        operation_number="020",
        operation_description=description,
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


DESCRIPTION = (
    "RACCORDARE CON CARTA ABRASIVA, RAGGIO MINIMO 6 MM, GRANA 120, SECONDO AMS 2644, SPESSORE "
    "25 MICRON SUL PROVINO, TABELLA 3, AREA A5, OP. 20, SCHEDA PG 100, ASSENZA DELLE RIGATURE, "
    "TAMPONE IMBEVUTO DI SOLUZIONE DELLA SCHEDA, MATERIALE BASE"
)


@pytest.mark.parametrize(
    "part, expected",
    [
        ("raggio minimo 6 mm", True),
        ("materiale carta abrasiva all'ossido", True),
        ("codice AMS 2644", True),
        ("grana 120", True),
        ("Tabella 3 non presente nel testo", True),
        ("spessore 25 micron sul provino", True),
        ("guanti puliti", False),
        ("scheda PG 100", False),
        ("codice del provino", False),
        ("mascheratura con materiale adesivo", False),
        ("controllo dell'op. 20", False),
        # le note viste in QA il 22-12 (MG209)
        ("Materiale o reagente dell'attacco non nominati", False),
        ("Materiale della carta abrasiva non nominato", True),
        ("Materiale della soluzione non nominato", False),  # D1 035 (22-12, MG227)
        ("Materiale del tampone non nominato", False),
        ("Materiale base non nominato", False),
        ("Codice SD e documento DT non nominati", False),
        ("ispezione del materiale rigature non dettagliata", False),
        ("Codice DT per identificare le aree", False),
        ("Area A5 non citata", False),
        ("Aree A5-A20 e A6 non citate", False),
        ("testo indica 1,25 volte profondità difetto", False),
    ],
)
def test_only_numbers_limits_materials_and_codes_matter(part: str, expected: bool) -> None:
    assert matters(part, DESCRIPTION) is expected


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
    words = "RUGOSITÀ 1.6 RA, MIL-PRF-680, MIL-PRF-999, TABELLA 1, TABELLA 3, SPIGOLI 0.1-0.6"
    text = DOCUMENT + "See Table 1.\n"
    for note, verdict in (
        ("rugosità 1,6 micron", Verdict.CORRETTO),
        ("rugosità 1.6 Ra", Verdict.CORRETTO),
        ("codice MIL-PRF-680", Verdict.CORRETTO),
        ("Tabella 1 non citata", Verdict.CORRETTO),
        ("codice MIL-PRF-999", Verdict.WARNING),
        ("Tabella 3 non presente nel testo", Verdict.WARNING),
        ("spigoli 0,1-0,6 mm", Verdict.WARNING),
    ):
        result = run(note, tmp_path, repo_root, description=words, document_text=text)
        assert result.verdict is verdict, note


def test_a_value_computed_from_the_manual_is_ok(tmp_path: Path, repo_root: Path) -> None:
    """MG193 (A3 020 e 040, QA del 22-12): 0,31 mm è 1,25 volte il difetto di 0,25 mm."""
    note = "Profondità massima 0,31 mm non esplicita; testo indica 1,25 volte profondità difetto"
    text = "Blend to a depth of 1.25 times the depth of the damage.\nDamage depth 0.25 mm.\n"
    good = run(
        note, tmp_path, repo_root, description="PROFONDITÀ MASSIMA 0.31 MM", document_text=text
    )
    assert good.verdict is Verdict.CORRETTO
    assert "1,25 × 0,25 mm = 0,31 mm" in good.rationale
    cell = feedback_text(good)
    assert cell.endswith("Calcolo del manuale: 1,25 × 0,25 mm = 0,31 mm.")
    assert "Da guardare" not in cell
    # 0,25 mm c'è, ma non è una profondità: il conto non si fa
    other = run(
        note,
        tmp_path,
        repo_root,
        description="PROFONDITÀ MASSIMA 0.31 MM",
        document_text="Blend to 1.25 times the depth of the damage.\nGap 0.25 mm.\n",
    )
    assert other.verdict is Verdict.WARNING
    wrong = run(
        note.replace("0,31", "0,41"),
        tmp_path,
        repo_root,
        description="PROFONDITÀ MASSIMA 0.41 MM",
        document_text=text,
    )
    assert wrong.verdict is Verdict.WARNING


def test_the_sheet_is_named_and_civil_cycles_do_not_change(tmp_path: Path, repo_root: Path) -> None:
    text = feedback_text(run("raggio minimo 6 mm", tmp_path, repo_root, sheet="PG 100"))
    assert "Può essere nella scheda PG 100" in text
    for profile in ("mos", "dr"):
        civil = run("raggio minimo 6 mm", tmp_path, repo_root, profile=profile)
        assert civil.verdict is Verdict.CORRETTO


def test_a_reversed_limit_still_wins(tmp_path: Path, repo_root: Path) -> None:
    """Un limite al contrario resta un Error anche se manca pure un dettaglio."""
    result = run("raggio minimo 6 mm", tmp_path, repo_root)
    quote = Evidence(document_key="RN-1", version="1", page=1, line=1, quote="AL MASSIMO 6 MM")
    result = result.model_copy(update={"evidence": (quote,)})
    operation = Operation(
        operation_number="020", operation_description="RACCORDARE CON RAGGIO ALMENO 6 MM"
    )
    (final,) = limit_against_quote(Cycle(operations=[operation]), [result])
    assert final.reason is Reason.LIMITE_CONTRO_CITAZIONE


def test_the_note_says_which_figure_to_look_at(tmp_path: Path, repo_root: Path) -> None:
    """MG210: il modello dice che il valore può stare in una figura: quale e a che pagina."""
    text = "Vedere la figura 2.\n<!-- page 6 -->\nFigure 2 Finitura delle superfici\n"
    note = "raggio minimo 6 mm (vedi figura 2)"
    result = run(note, tmp_path, repo_root, document_text=text)
    assert result.reason is Reason.DETTAGLIO_NON_TROVATO
    assert "Il valore può essere nella figura 2, pag. 6: guardala sul PDF." in result.rationale
    # senza la didascalia non si inventa la pagina; con due figure non si dice niente
    result = run(note, tmp_path, repo_root)
    assert "nella figura 2: guardala sul PDF." in result.rationale
    result = run("raggio minimo 6 mm (figura 2 o figura 3)", tmp_path, repo_root)
    assert "guardala" not in result.rationale
