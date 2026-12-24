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
from cycle_validation.checks.missing_details import with_missing_details
from cycle_validation.checks.operation import check_operations
from cycle_validation.checks.source import check_sources
from cycle_validation.domain.check import (
    MANUAL_CHECK,
    CheckName,
    Evidence,
    Reason,
    Target,
    Verdict,
    with_sides,
)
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
    # MG231 (sì dell'utente, 23-12): il modello sa che la issue diversa è già segnalata
    told = [r.prompt for r in session.requests]
    assert told and all("Il ciclo cita RN-100-09" in p and "issue 2" in p for p in told)
    assert all("è già segnalata" in p for p in told)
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


NO_RESIDUES = (
    "ESEGUIRE IL CONTROLLO BOROSCOPICO. VERIFICARE CHE NON SIANO PRESENTI RESIDUI DI LAVORAZIONE. "
    "CONSULTARE LA REPAIR NOTE RN-100-09 PARA 4.18"
)


@pytest.mark.parametrize(
    ("note", "description", "verdict"),
    [
        ("Limite residui non quantificato", NO_RESIDUES, Verdict.CORRETTO),
        ("Limiti di accettabilità non definiti", NO_RESIDUES, Verdict.CORRETTO),
        # il ciclo scrive un valore, con l'unità o dopo «massimo»
        ("Limite residui non quantificato", "RESIDUI FINO A 0,5 MM", Verdict.WARNING),
        ("Limite di finitura non trovato", "FINITURA RA 1,6", Verdict.WARNING),
        ("Limite residui non quantificato", "MASSIMO 4 RESIDUI PER LATO", Verdict.WARNING),
        # il valore del ciclo è scritto in una tabella
        ("Limiti non trovati", "RISPETTARE I LIMITI DELLA TABELLA 3", Verdict.WARNING),
        # la nota scrive un numero o un materiale
        ("Limite residui 0,5 mm non trovato", "RESIDUI FINO A 0,5 MM", Verdict.WARNING),
        ("Materiale INCONEL e limite non trovati", f"{NO_RESIDUES}. INCONEL", Verdict.WARNING),
    ],
)
def test_a_limit_without_a_number_and_without_a_dimension(
    note: str, description: str, verdict: Verdict, tmp_path: Path, repo_root: Path
) -> None:
    """MG228 (scelta dell'utente, 22-12): supporto cuscinetto 067."""
    result = run(note, tmp_path, repo_root, description=description)
    assert result.verdict is verdict
    if verdict is Verdict.CORRETTO:
        assert note not in feedback_text(result) and note in result.rationale


@pytest.mark.parametrize(
    ("description", "verdict"),
    [
        ("FINITURA RA 1,6", Verdict.WARNING),
        ("FINITURA MAX RA1.6 SULLA SUPERFICIE", Verdict.WARNING),
        ("FINITURA 1,6 RA", Verdict.WARNING),
        ("RUGOSITÀ RA 1,6", Verdict.WARNING),
        ("FINITURA LISCIA, RAGGIO 6 MM", Verdict.CORRETTO),
        ("SOPRA 20 MM, FINITURA LISCIA", Verdict.CORRETTO),
    ],
)
def test_ra_is_the_roughness(
    description: str, verdict: Verdict, tmp_path: Path, repo_root: Path
) -> None:
    """MG229 (scelta dell'utente, 22-12): «Ra 1,6» è una rugosità con il suo numero."""
    note = "Limite di rugosità non trovato"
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


DT_FIGURE = "RACCORDATURE SECONDO FIGURA 5 DEL DT"


@pytest.mark.parametrize("reason", [Reason.CONTRADDIZIONE, Reason.GIUDIZIO_INSTABILE])
@pytest.mark.parametrize(
    "manual",
    [
        "Geometria tipica di raccordatura: figura 4; figura 5 è vista flangia",
        "figura 5 è vista flangia",
    ],
)
def test_the_figures_of_the_manual_do_not_count_against_the_drawing(
    manual: str, reason: Reason
) -> None:
    """MG230 (scelta dell'utente, 23-12): D1 022, il modello nomina due figure della RI."""
    cycle = _cycle(DT_FIGURE)
    said = with_sides("Raccordature secondo figura 5 del DT", manual, "Figura diversa.")
    [result] = apply_final_rules(cycle, [_row(cycle, 0, reason, said)], RULES)
    assert result.verdict is Verdict.CORRETTO
    assert feedback_text(result) == "No errors found. Trovato in EF100-1, pag. 3."


@pytest.mark.parametrize(
    ("description", "mine", "manual"),
    [
        # la figura del ciclo non è del DT
        ("VEDI LA FIGURA 5", "figura 5", "figura 4; figura 5 è vista flangia"),
        # c'è anche un'altra differenza
        (DT_FIGURE, "figura 5 del DT", "figura 4; figura 5, raggio 0,3 mm"),
        (DT_FIGURE, "figura 5 del DT", "figura 4; figura 5, non lucidare"),
        (DT_FIGURE, "figura 5 del DT, raggio 0,5 mm", "figura 4 e figura 5"),
        # il manuale non parla di figure, o il ciclo ne cita due
        (DT_FIGURE, "figura 5 del DT", "geometria libera"),
        (DT_FIGURE, "figura 5 del DT e figura 6", "figura 4"),
    ],
)
def test_other_differences_stay_even_with_the_drawing(
    description: str, mine: str, manual: str
) -> None:
    cycle = _cycle(description)
    rows = [_row(cycle, 0, Reason.CONTRADDIZIONE, with_sides(mine, manual, "Diverso."))]
    assert apply_final_rules(cycle, rows, RULES) == rows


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
    # C3 080 (22-12, MG222): i due limiti vicini, anche con l'unità solo in fondo
    for n, limits in enumerate(("MIN 0.75 MAX 6.5MM", "MIN 0,75 MM E MAX 6,5 MM")):
        both = _not_enough(tmp_path / f"d{n}", f"MARCARE CON ALTEZZA {limits}; DISTANZA MIN 0.8 MM")
        assert "Valori da controllare: altezza min 0,75 max 6,5 mm, distanza min 0,8 mm." in both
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


@pytest.mark.parametrize(
    ("note", "warning"),
    [
        ("Codice RN-100-09 diverso dal file -2", False),  # 067 (22-12)
        ("Revisione -09 citata dal ciclo non presente", False),  # 069
        ("Codice RN-100-09 diverso dal documento (rev. 2)", False),  # 067, ore 18:31
        ("Codice RN-100-09 diverso dal documento (Rev 2, ediz. 2)", False),
        ("Codice RN-100-09 diverso dal documento (rev. 3)", True),
        ("RN-100 issue 09 non presente, è caricata la issue 2", False),
        ("Revisione -09 non presente; altezza massima 6 mm non scritta", True),
        ("Tabella 9 del documento RN-100-09 non presente", True),
        ("Revisione -08 non presente", True),
        ("9 fori non indicati nella revisione -09", True),
    ],
)
def test_the_other_issue_is_said_only_by_the_source(
    tmp_path: Path, note: str, warning: bool
) -> None:
    """MG223 (scelta dell'utente, 22-12): la issue diversa la dice già la riga della fonte."""
    kb, _ = make_kb(tmp_path)
    text = "CONTROLLO DEI 9 FORI, ALTEZZA MASSIMA 6 MM, TABELLA 9 E 8. NOTE RN-100-09"
    operation = Operation(operation_number="067", operation_description=text, machine_tag="AB1")
    context = _codes_ctx(kb, [])
    cycle = context.cycle.model_copy(
        update={"operations": [operation], "sources": [Source(manual="RN-100-09")]}
    )
    result = make_result(
        CheckName.OPERATION_DESCRIPTION,
        Target.operation(0, operation),
        Reason.VERIFICATO,
        f"Il documento descrive il controllo. {MANUAL_CHECK}{note}.",
        evidence=[Evidence(document_key="RN-100", version="2", line=1, quote="Controllo")],
        decided_by="agent",
    )
    (checked,) = with_missing_details(replace(context, cycle=cycle), [result], lambda _: [])
    assert (checked.verdict is Verdict.WARNING) is warning
    if warning and ";" in note:
        assert "evisione" not in feedback_text(checked)
