"""MG211 (scelte dell'utente, 22-12): meno Warning nei cicli EJ200 ed Error con i due lati.
Codici e testi inventati."""

import asyncio
import re
from dataclasses import replace
from pathlib import Path

import pytest
from pvrm320_report_fixtures import as_document, block, page
from test_ej200 import EJ, _codes_ctx, make_kb
from test_operation_check import QUOTE_OK, SETTINGS, ScriptedSession, answer, ctx, op

from cycle_validation.checks.base import make_result
from cycle_validation.checks.operation import check_operations
from cycle_validation.checks.source import check_sources
from cycle_validation.config import AgentSettings
from cycle_validation.domain.check import (
    CheckName,
    CheckResult,
    Evidence,
    Reason,
    Target,
    Verdict,
    sides,
    with_sides,
)
from cycle_validation.domain.cycle import Cycle, Operation, Source
from cycle_validation.extract.pvrm320_report import parse_pvrm320_report
from cycle_validation.report.legacy_payload import feedback_text
from cycle_validation.resolve.civil import cited_documents
from cycle_validation.verdict.final_rules import apply_final_rules

OP = CheckName.OPERATION_DESCRIPTION
RULES = AgentSettings().final_rules


def _cycle(*descriptions: str, engine: str = "EJ200") -> Cycle:
    return Cycle(
        engine_model=engine,
        operations=[
            Operation(operation_number=f"0{n}0", operation_description=text)
            for n, text in enumerate(descriptions, start=1)
        ],
    )


def _row(cycle: Cycle, index: int, reason: Reason, why: str, check: CheckName = OP) -> CheckResult:
    proof = Evidence(document_key="EF100-1", page=3, line=20, quote="See figure 4.", step="2")
    agent = check is OP
    return make_result(
        check,
        Target.operation(index, cycle.operations[index]),
        reason,
        why,
        evidence=[proof],
        decided_by="agent" if agent else "code",
    )


# --- n. 9: i due lati di un Error


def test_an_error_says_what_the_cycle_and_the_manual_say() -> None:
    cycle = _cycle("x")
    why = with_sides("raggio massimo 0,5 mm.", "raggio «massimo» 0,3 mm", "Il manuale dà altro.")
    assert sides(why) == ("raggio massimo 0,5 mm", 'raggio "massimo" 0,3 mm')
    error = _row(cycle, 0, Reason.CONTRADDIZIONE, why)
    text = 'Error found: Nel ciclo: raggio massimo 0,5 mm. Nel manuale: raggio "massimo" 0,3 mm '
    assert feedback_text(error, headings=True) == f"{text}(EF100-1, pag. 3, passo 2)."
    assert feedback_text(error) == f"{text}(EF100-1, pag. 3)."  # civili: senza il passo
    # senza uno dei due lati la cella resta quella di prima
    assert with_sides("", "raggio 0,3 mm", "Il manuale dà altro.") == "Il manuale dà altro."
    old = feedback_text(_row(cycle, 0, Reason.CONTRADDIZIONE, "Il raggio è diverso."))
    assert old.startswith("Error found: Il manuale dice altro. Il raggio è diverso.")


def test_the_full_text_keeps_the_explanation_and_the_quote(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CV_TESTO_CELLE", "intero")
    why = with_sides("raggio 0,5 mm", "raggio 0,3 mm", "Il manuale dà un raggio più piccolo.")
    text = feedback_text(_row(_cycle("x"), 0, Reason.CONTRADDIZIONE, why))
    assert text.count("Nel ciclo:") == 1
    assert "Il manuale dà un raggio più piccolo." in text and "See figure 4." in text


def test_the_two_sides_arrive_from_the_model_to_the_cell() -> None:
    output = {
        **answer("contraddetto", [QUOTE_OK]),
        "cycle_says": "pulire a secco",
        "manual_says": "pulire con solvente",
    }
    results, errors = asyncio.run(
        check_operations(ctx([op()]), ScriptedSession(lambda r, a: output), SETTINGS, "s")
    )
    assert not errors and results[0].reason is Reason.CONTRADDIZIONE
    text = feedback_text(results[0])
    assert text.startswith("Error found: Nel ciclo: pulire a secco. Nel manuale: pulire con solv")
    # una conferma su due non la ritrova: Warning, con i due lati
    calm = answer("coerente", [QUOTE_OK])
    seen: list[str] = []

    def script(request, attempt):  # type: ignore[no-untyped-def]
        seen.append(request.session_id)
        return output if len(seen) < 3 else calm

    results, _ = asyncio.run(check_operations(ctx([op()]), ScriptedSession(script), SETTINGS, "s"))
    assert results[0].reason is Reason.GIUDIZIO_INSTABILE
    text = feedback_text(results[0])
    assert "nel ciclo pulire a secco, nel manuale pulire con solvente." in text


# --- n. 1: solo la figura

FIGURE = with_sides(
    "figura 5 per la geometria dopo la raccordatura", "figura 4 (passo 2)", "Figura diversa."
)


def test_only_a_different_figure_is_one_warning() -> None:
    cycle = _cycle("VEDI LA FIGURA 5", "SECONDO FIGURA 5")
    unstable = f"Giudizio non stabile: x in 1 verifiche su 3. Verifica 1: CONTRADDIZIONE. {FIGURE}"
    rows = [
        _row(cycle, 0, Reason.CONTRADDIZIONE, FIGURE),
        _row(cycle, 1, Reason.GIUDIZIO_INSTABILE, unstable),
    ]
    first, second = apply_final_rules(cycle, rows, RULES)
    assert feedback_text(first) == (
        "Warning: [da guardare] Il ciclo cita la figura 5, la RI la figura 4: controlla che sia "
        "lo stesso disegno. Da guardare in EF100-1, pag. 3."
    )
    assert second.verdict is Verdict.NON_APPLICABILE
    assert feedback_text(second) == (
        "N/A - Già segnalato. Figura 5 contro figura 4, già nell'avviso dell'operazione 010."
    )


@pytest.mark.parametrize(
    ("mine", "theirs"),
    [
        ("figura 5, raggio 0,5 mm", "figura 4, raggio 0,3 mm"),
        ("figura 5, non lucidare", "figura 4, lucidare"),
        ("materiale titanio, figura 5", "materiale acciaio, figura 4"),
        ("figura 5 e tabella 2", "figura 4 e tabella 1"),
        ("raggio 0,5 mm", "raggio 0,3 mm"),
        ("figura 5", "figura 5 con un'altra vista"),
    ],
)
def test_any_other_difference_stays_an_error(mine: str, theirs: str) -> None:
    cycle = _cycle("VEDI LA FIGURA 5")
    rows = [_row(cycle, 0, Reason.CONTRADDIZIONE, with_sides(mine, theirs, "Diverso."))]
    assert apply_final_rules(cycle, rows, RULES) == rows


def test_a_civil_cycle_keeps_the_error_on_the_figure() -> None:
    cycle = _cycle("VEDI LA FIGURA 5", engine="GENX-1B")
    rows = [_row(cycle, 0, Reason.CONTRADDIZIONE, FIGURE)]
    assert apply_final_rules(cycle, rows, RULES) == rows


# --- n. 2: la marcatura


def test_the_marking_is_said_once_in_the_code_column() -> None:
    cycle = _cycle(
        "MARCARE CON ALTEZZA MIN 0.75 MAX 6.5MM", "RACCORDARE, RAGGIO 6 MM", ". MARCARE IL NUMERO"
    )
    code = CheckName.TASK_CODE
    rows = [
        _row(cycle, 0, Reason.DETTAGLIO_NON_TROVATO, "Altezza 0,75 mm."),
        _row(cycle, 0, Reason.CODICE_IN_ALTRO_DOCUMENTO, "Nel catalogo: …", code),
        _row(cycle, 1, Reason.DETTAGLIO_NON_TROVATO, "Raggio 6 mm."),
        _row(cycle, 1, Reason.CODICE_IN_ALTRO_DOCUMENTO, "Nel catalogo: …", code),
        _row(cycle, 2, Reason.EVIDENZA_NON_TROVATA, "Non ne parla."),
        _row(cycle, 2, Reason.VERIFICATO, "Tutti.", code),
    ]
    out = apply_final_rules(cycle, rows, RULES)
    assert feedback_text(out[0]) == (
        "N/A - Già segnalato. I limiti della marcatura stanno nei codici della colonna Task Code."
    )
    assert out[1:] == rows[1:]  # le altre lavorazioni e i codici a posto non cambiano
    fuori_tema = [_row(cycle, 0, Reason.FUORI_TEMA, "Niente da confrontare: x"), rows[1]]
    assert apply_final_rules(cycle, fuori_tema, RULES)[0].reason is Reason.GIA_SEGNALATO
    error = [_row(cycle, 0, Reason.CONTRADDIZIONE, "Altezza diversa."), rows[1]]
    assert apply_final_rules(cycle, error, RULES) == error


# --- n. 4: la SD


def _sd(tmp_path: Path, description: str) -> CheckResult:
    kb, _ = make_kb(tmp_path)
    context = _codes_ctx(kb, [])
    [document] = cited_documents(context.cycle, kb, EJ.document_order)
    text = document.path.read_text("utf-8")
    document.path.write_text(f"{text}\nRiferimento SD S00-0123 del pezzo\n", "utf-8")
    operation = Operation(operation_number="005", operation_description=description)
    context = replace(context, cycle=context.cycle.model_copy(update={"operations": [operation]}))
    session = ScriptedSession(lambda r, a: answer("non_verificabile", []))
    results, errors = asyncio.run(check_operations(context, session, SETTINGS, "s"))
    assert not errors
    return results[0]


def test_the_sd_number_is_searched_in_the_cited_document(tmp_path: Path) -> None:
    found = _sd(tmp_path / "a", ". RIPARAZIONE SECONDO SD S00/0123.")
    assert (found.verdict, found.usage.sessions) == (Verdict.CORRETTO, 0)
    assert feedback_text(found).startswith("No errors found. Trovato in RN-100")
    wrong = _sd(tmp_path / "b", "RIPARAZIONE SECONDO SD S00/0124.")
    assert (wrong.reason, wrong.usage.sessions) == (Reason.EVIDENZA_NON_TROVATA, 0)
    text = feedback_text(wrong)
    assert text.startswith("Warning: [non controllabile] Il numero della SD (S00/0124) non è scri")
    assert text.endswith("controlla che sia giusto.")
    # se la riga dice altro decide il modello, come prima
    more = _sd(tmp_path / "c", "RIPARAZIONE SECONDO SD S00/0123. RAGGIO MINIMO 6 MM")
    assert more.decided_by == "agent"


# --- n. 8: la seconda riga OEM


def test_the_second_oem_row_is_a_source_but_not_a_warning(tmp_path: Path) -> None:
    body = block(["NOTE"], "005", ["RIPARAZIONE SECONDO RI EF000A0000"])
    footer = [
        f"RIP: C2 OEM: {oem}".ljust(46) + "CHANGE: 5" for oem in ("EJ-X100", "EJ-X200", "ABCDE")
    ]
    text = re.sub(r"(PROGETTO\.*\s+).*", r"\1EJ200 RICAMBI N", page(1, body, footer))
    cycle = parse_pvrm320_report(as_document([text]))
    assert "EJ200" in (cycle.engine_model or "")
    manuals = {source.manual: source.second for source in cycle.sources}
    assert manuals == {"EJ-X100": False, "EJ-X200": True, "EF000A0000": False}  # non «ABCDE»

    kb, _ = make_kb(tmp_path)
    sources = [Source(manual="EJ-X200", second=True), Source(manual="EJ-X100")]
    sources.append(Source(manual="RN-100", second=True))
    context = replace(_codes_ctx(kb, []), profile=EJ)
    context = replace(context, cycle=context.cycle.model_copy(update={"sources": sources}))
    missing, first, there = check_sources(context)
    assert feedback_text(missing) == (
        "N/A - Secondo manuale citato, non caricato: non controllato."
    )
    assert first.reason is Reason.FONTE_ASSENTE  # la prima riga resta un Warning
    assert there.verdict is not Verdict.NON_APPLICABILE  # se c'è si controlla come le altre
