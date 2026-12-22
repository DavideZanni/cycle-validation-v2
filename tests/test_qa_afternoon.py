"""MG212 (scelte dell'utente, 22-12): le sei correzioni dopo le prove in QA. Testi inventati."""

import asyncio
from dataclasses import replace
from pathlib import Path

import pytest
from test_ej200 import _codes_ctx, make_kb
from test_fewer_warnings import FIGURE, RULES, _cycle, _row
from test_missing_details import run
from test_operation_check import SETTINGS, ScriptedSession, answer
from test_report import _payload_with

from cycle_validation.checks.base import make_result
from cycle_validation.checks.operation import check_operations
from cycle_validation.checks.source import check_sources
from cycle_validation.domain.check import CheckName, Reason, Target, Verdict
from cycle_validation.domain.cycle import Operation, Source
from cycle_validation.report.legacy_payload import feedback_text
from cycle_validation.verdict.final_rules import apply_final_rules


def test_another_issue_is_used_only_by_the_operations_that_cite_it(tmp_path: Path) -> None:
    kb, _ = make_kb(tmp_path)  # RN-100, issue 1 e 2
    context = _codes_ctx(kb, [])
    operations = [
        Operation(operation_number="010", operation_description="TORNIRE IL DIAMETRO 25 MM"),
        Operation(
            operation_number="067",
            operation_description="CONTROLLO BOROSCOPICO. CONSULTARE LA REPAIR NOTE RN-100-09 PARA 4",
        ),
    ]
    cycle = context.cycle.model_copy(
        update={"sources": [Source(manual="RN-100-09")], "operations": operations}
    )
    context = replace(context, cycle=cycle)
    [source] = check_sources(context)
    assert source.reason is Reason.VERSIONE_DIVERSA
    assert feedback_text(source) == (
        "Warning: [da guardare] Edizione del documento diversa da quella citata. Il ciclo cita "
        "RN-100-09; è caricata la issue 2, usata solo per le operazioni che la citano."
    )
    session = ScriptedSession(lambda r, a: answer("non_verificabile", []))
    results, errors = asyncio.run(check_operations(context, session, SETTINGS, "s"))
    assert not errors
    first, naming = results
    assert (first.reason, first.usage.sessions) == (Reason.FONTE_ASSENTE, 0)
    assert naming.decided_by == "agent" and naming.usage.sessions >= 1
    # un codice che il catalogo non ha con nessuna issue resta «non caricato»
    unknown = cycle.model_copy(update={"sources": [Source(manual="RN-999-09")]})
    [missing] = check_sources(replace(context, cycle=unknown))
    assert missing.reason is Reason.FONTE_ASSENTE


BLEND = (
    "RIMUOVERE LA QUANTITÀ MINIMA DI MATERIALE, RISPETTANDO: PROFONDITà MASSIMA DI RACCORDATURA "
    "0.31MM; RAGGIO DI RACCORDATURA: MIN 6 MM; LUNGHEZZA E LARGHEZZA DI RACCORDATURA: IL MINIMO "
    "NECESSARIO PER I REQUISITI DI CUI SOPRA. SPESSORE DELLA PARETE DI MIN 1,9 MM."
)


@pytest.mark.parametrize(
    ("note", "verdict"),
    [
        ("Lunghezza e larghezza minime non quantificate", Verdict.CORRETTO),
        ("Quantità minima di materiale non quantificata", Verdict.CORRETTO),
        ("Raggio minimo non trovato", Verdict.WARNING),
        ("Spessore minimo non citato", Verdict.WARNING),
        ("Lunghezza minima non quantificata; raggio minimo 6 mm", Verdict.WARNING),
    ],
)
def test_a_limit_the_cycle_writes_without_a_number(
    note: str, verdict: Verdict, tmp_path: Path, repo_root: Path
) -> None:
    result = run(note, tmp_path, repo_root, description=BLEND)
    assert result.verdict is verdict
    if verdict is Verdict.CORRETTO:
        assert feedback_text(result) == "No errors found. Trovato in RN-1, pag. 1."
        assert note in result.rationale  # nel report resta
    else:
        assert "unghezza" not in feedback_text(result)


@pytest.mark.parametrize(
    ("description", "verdict"),
    [
        ("LUNGHEZZA E LARGHEZZA MAX 5 MM", Verdict.WARNING),
        ("5 MM DI LUNGHEZZA", Verdict.WARNING),
        ("LUNGHEZZA MINIMA NECESSARIA, RAGGIO 6 MM", Verdict.CORRETTO),
    ],
)
def test_where_the_number_of_a_dimension_is(
    description: str, verdict: Verdict, tmp_path: Path, repo_root: Path
) -> None:
    note = "Lunghezza minima non quantificata"
    assert run(note, tmp_path, repo_root, description=description).verdict is verdict


@pytest.mark.parametrize(
    ("note", "verdict"),
    [
        ("Lente 10X come attrezzo non nominata", Verdict.CORRETTO),
        ("Lente 10X non nominata, il documento dice 5X", Verdict.WARNING),
        ("Lente 10X non nominata; il documento scrive 5X", Verdict.WARNING),
        ("Lente 10X e grana 120 non nominate", Verdict.WARNING),
    ],
)
def test_the_lens_is_a_tool(note: str, verdict: Verdict, tmp_path: Path, repo_root: Path) -> None:
    description = "ISPEZIONE VISIVA, GRANA 120. USARE UNA LENTE 10X."
    result = run(note, tmp_path, repo_root, description=description)
    assert result.verdict is verdict
    if verdict is Verdict.CORRETTO:
        assert feedback_text(result) == "No errors found. Trovato in RN-1, pag. 1."


@pytest.mark.parametrize("other", ["SECONDO IMMAGINE FIGURA 5 DEL DT.", "VEDI FIG. 5 DEL D.T."])
def test_the_figure_of_the_technical_drawing_is_ok(other: str) -> None:
    cycle = _cycle("VEDI LA FIGURA 5", other)
    [result] = apply_final_rules(cycle, [_row(cycle, 0, Reason.CONTRADDIZIONE, FIGURE)], RULES)
    assert result.verdict is Verdict.CORRETTO
    assert "come scrive l'operazione 020" in result.rationale
    assert feedback_text(result) == "No errors found. Trovato in EF100-1, pag. 3."


@pytest.mark.parametrize("other", ["FIGURA 15 DEL DT", "FIGURA 5", "FIGURA 5 DEL DTM"])
def test_another_figure_does_not_count(other: str) -> None:
    cycle = _cycle("VEDI LA FIGURA 5", other)
    [result] = apply_final_rules(cycle, [_row(cycle, 0, Reason.CONTRADDIZIONE, FIGURE)], RULES)
    assert result.reason is Reason.FIGURA_DIVERSA


def _not_enough(tmp_path: Path, description: str) -> str:
    kb, _ = make_kb(tmp_path)
    context = _codes_ctx(kb, [])
    operation = Operation(operation_number="035", operation_description=description)
    context = replace(context, cycle=context.cycle.model_copy(update={"operations": [operation]}))
    session = ScriptedSession(lambda r, a: answer("non_verificabile", []))
    results, errors = asyncio.run(check_operations(context, session, SETTINGS, "s"))
    assert not errors and results[0].reason is Reason.EVIDENZA_NON_TROVATA
    return feedback_text(results[0])


def test_not_enough_says_which_values_to_check(tmp_path: Path) -> None:
    text = "COLLAUDO DEL DIAMETRO VEDI DT.\nVERIFICARE LA RUGOSITÀ DEI TRE FORI\nVALORE 1.6 RA"
    cell = _not_enough(tmp_path / "a", text)
    assert cell.startswith("Warning: [non controllabile] Il manuale non basta per decidere")
    assert "Valori da controllare: rugosità 1,6 Ra." in cell
    two = _not_enough(tmp_path / "b", "RAGGIO DI RACCORDATURA: MIN 6 MM; PROFONDITà MASSIMA 0.31MM")
    assert "Valori da controllare: raggio min 6 mm, profondità max 0,31 mm." in two
    assert "Valori da" not in _not_enough(tmp_path / "c", "COLLAUDO DEL DIAMETRO VEDI DT.")


def test_the_reason_of_a_machine_without_data_is_never_shortened() -> None:
    cycle = _cycle("PULIRE", "TORNIRE")
    rows = [
        make_result(
            CheckName.MACHINE_TAG,
            Target.operation(i, operation),
            Reason.FONTE_ASSENTE,
            f"La macchina AB{i} è attiva ma non è presente nei dati.",
        )
        for i, operation in enumerate(cycle.operations)
    ]
    cells = [row["targaCRespFeedback"] for row in _payload_with(rows, cycle)["operations"]]
    assert cells[0] == cells[1]
    assert "Macchina attiva, ma non è nei dati delle targhe" in cells[1]
