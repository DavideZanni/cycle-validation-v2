import asyncio
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest
from fakes import ONE_CALL, ScriptedSession
from kb_fixtures import DOC_72, BrokenKnowledge, memory_knowledge, profile

from cycle_validation.agent.prompt import (
    build_operation_prompt,
    judgement_schema,
    load_prompt,
    prompt_version,
)
from cycle_validation.agent.session import SessionOutcome, SessionRequest, SessionStatus
from cycle_validation.checks import operation as operation_check
from cycle_validation.checks.base import CheckContext
from cycle_validation.checks.operation import (
    CONFIRM_ROUND,
    FIRST_ROUND,
    OperationJob,
    check_operations,
    decide_operation,
    plan_operation_checks,
)
from cycle_validation.config import AgentSettings
from cycle_validation.domain.check import Reason, Verdict
from cycle_validation.domain.cycle import Cycle, Operation, Source
from cycle_validation.errors import SourceUnavailableError
from cycle_validation.report.messages import fit
from cycle_validation.services.machines import StaticMachineRegistry

# le lingue di più operazioni in una sessione (MG55) hanno i loro test
SETTINGS = AgentSettings(retry_backoff_s=0, language_batch_size=0)
QUOTE_OK = {"file": "MAN-DEMO-72.md", "line": 7, "quote": "Pulire il supporto con solvente tipo A."}


def ctx(operations: list[Operation], kb: Any = None) -> CheckContext:
    cycle = Cycle(
        engine_model="GENX-1B",
        sources=[Source(manual="MAN-DEMO-72", task="72-00-01-110-001", repair_code="R-01")],
        operations=operations,
    )
    return CheckContext(cycle, kb or memory_knowledge(), StaticMachineRegistry([]), profile("mos"))


def op(description: str = "Pulire il supporto", codes: list[str] | None = None) -> Operation:
    return Operation(
        operation_number="0010",
        operation_description=description,
        repair_code="R-01",
        task_codes=codes if codes is not None else ["72-00-01-110-001"],
        machine_tag="TM-1001",
    )


def answer(judgement: str, citations: list[dict[str, Any]], why: str = "perché") -> dict[str, Any]:
    return {"judgement": judgement, "rationale": why, "citations": citations}


def job_for(operation: Operation | None = None, settings: AgentSettings = SETTINGS) -> Any:
    jobs, _ = plan_operation_checks(ctx([operation or op()]), settings, "sistema")
    return jobs[0]


def decide(
    output: dict[str, Any] | None, status: SessionStatus = SessionStatus.OK, error: str = ""
):  # type: ignore[no-untyped-def]
    outcome = SessionOutcome(status=status, output=output, error=error, usage=ONE_CALL, attempts=3)
    return decide_operation(job_for(), outcome, SETTINGS)


def test_empty_description_is_not_applicable() -> None:
    jobs, immediate = plan_operation_checks(ctx([op("")]), SETTINGS, "s")
    assert jobs == []
    assert immediate[0].reason is Reason.CAMPO_ASSENTE


def test_no_resolved_reference_means_no_session() -> None:
    context = ctx([op(codes=["99-99"])])
    bare = CheckContext(
        context.cycle.model_copy(update={"sources": []}),
        context.kb,
        context.machines,
        context.profile,
    )
    jobs, immediate = plan_operation_checks(bare, SETTINGS, "s")
    assert jobs == []
    assert immediate[0].reason is Reason.FONTE_ASSENTE
    assert immediate[0].verdict is Verdict.WARNING


def test_unreachable_knowledge_is_technical_warning() -> None:
    jobs, immediate = plan_operation_checks(ctx([op()], BrokenKnowledge()), SETTINGS, "s")
    assert jobs == []
    assert immediate[0].reason is Reason.ERRORE_TECNICO


def test_short_text_goes_inline_without_tools() -> None:
    job = job_for()
    request = job.request
    assert not request.use_tools
    assert request.max_turns == SETTINGS.inline_max_turns
    assert "7: 2. Pulire il supporto con solvente tipo A." in request.prompt
    assert "Macchina TM-1001: Banco di lavaggio" in request.prompt
    assert "GENX-1B" in request.prompt


def test_long_text_goes_to_search_with_tools_on_cited_files_only() -> None:
    request = job_for(settings=AgentSettings(inline_max_lines=2)).request
    assert request.use_tools
    assert request.max_turns == SETTINGS.max_turns
    assert [p.name for p in request.allowed_files] == ["MAN-DEMO-72.md"]
    assert "Grep" in request.prompt
    assert "7: 2. Pulire" not in request.prompt


def test_coherent_with_verified_citation_is_correct() -> None:
    result, error = decide(answer("coerente", [QUOTE_OK]))
    assert (result.verdict, result.reason, result.decided_by) == (
        Verdict.CORRETTO,
        Reason.VERIFICATO,
        "agent",
    )
    assert result.evidence[0].line == 7
    assert error is None


def test_contradicted_with_verified_citation_is_wrong() -> None:
    result, _ = decide(answer("contraddetto", [QUOTE_OK]))
    assert (result.verdict, result.reason) == (Verdict.ERRATO, Reason.CONTRADDIZIONE)


def test_not_verifiable_is_a_warning() -> None:
    result, _ = decide(answer("non_verificabile", []))
    assert result.reason is Reason.EVIDENZA_NON_TROVATA


def test_judgement_without_verified_citation_is_a_warning() -> None:
    fake = {"file": "MAN-DEMO-72.md", "line": 7, "quote": "Immergere in acido a 80 gradi"}
    for judgement in ("coerente", "contraddetto"):
        for citations in ([], [fake]):
            result, _ = decide(answer(judgement, citations))
            assert result.reason is Reason.CITAZIONE_NON_VERIFICATA
            assert result.verdict is Verdict.WARNING


def test_max_turns_is_budget_warning() -> None:
    result, error = decide(None, SessionStatus.MAX_TURNS)
    assert result.reason is Reason.BUDGET_ESAURITO
    assert error is None


def test_technical_failure_gives_warning_and_pipeline_error() -> None:
    result, error = decide(None, SessionStatus.ERROR, "throttling")
    assert result.reason is Reason.ERRORE_TECNICO
    assert error is not None
    assert "throttling" in error.message
    assert "3 tentativi" in error.message


def test_malformed_output_is_technical_failure() -> None:
    result, error = decide({"judgement": "boh"})
    assert result.reason is Reason.ERRORE_TECNICO
    assert error is not None


def test_check_operations_end_to_end_with_scripted_session() -> None:
    operations = [op(), op("Descrizione sbagliata"), op(""), op(codes=["99-99"])]
    session = ScriptedSession(
        lambda r, a: answer("coerente" if "-000-" in r.session_id else "contraddetto", [QUOTE_OK])
    )
    off = SETTINGS.model_copy(update={"compare_without_task": False})
    results, errors = asyncio.run(check_operations(ctx(operations), session, off, "s"))
    assert errors == []
    assert [r.target.index for r in results] == [0, 1, 2, 3]
    # l'operazione 3 cita un task che il manuale non ha: WARNING subito, senza modello (B6)
    assert [r.reason for r in results] == [
        Reason.VERIFICATO,
        Reason.CONTRADDIZIONE,
        Reason.CAMPO_ASSENTE,
        Reason.FONTE_ASSENTE,
    ]
    assert len(session.planned) == 2
    assert len(session.requests) == 2 + SETTINGS.confirm_contradiction


def test_schema_is_closed_and_prompt_loads(repo_root: Path) -> None:
    schema = judgement_schema()
    assert schema["additionalProperties"] is False
    assert set(schema["required"]) == set(schema["properties"])
    assert {"unchecked", "cycle_says", "manual_says"} <= set(schema["required"])
    text = load_prompt(repo_root / "prompts", "operation_check.md")
    assert "coerente" in text
    assert prompt_version(text) == prompt_version(text) != prompt_version(text + "x")


def test_build_prompt_lists_task_codes() -> None:
    operation = op()
    cycle = ctx([operation]).cycle
    locations = job_for().locations
    prompt = build_operation_prompt(cycle, operation, [], locations, inline=True, settings=SETTINGS)
    assert "Task code citati: 72-00-01-110-001" in prompt


def test_request_is_frozen_model() -> None:
    assert isinstance(job_for().request, SessionRequest)


# --- sorgenti che smettono di rispondere a metà controllo ----------------------------------


def test_a_cited_document_that_cannot_be_read_anymore_gives_a_warning_not_a_verdict(
    tmp_path: Path,
) -> None:
    # la citazione non si può più verificare: il giudizio dell'agente da solo non basta,
    # né per CORRETTO né per ERRATO
    from kb_fixtures import DOC_72

    from cycle_validation.kb.port import TaskLocation

    copy = tmp_path / "MAN-DEMO-72.md"
    copy.write_bytes(DOC_72.path.read_bytes())
    document = DOC_72.model_copy(update={"path": copy})
    location = TaskLocation(
        manual_key=document.key,
        task="72-00-01-110-001",
        document=document,
        line_start=5,
        line_end=9,
    )
    job = OperationJob(0, op(), (location,), job_for().request)
    copy.unlink()
    for judgement in ("coerente", "contraddetto"):
        outcome = SessionOutcome(
            status=SessionStatus.OK, output=answer(judgement, [QUOTE_OK]), usage=ONE_CALL
        )
        result, _ = decide_operation(job, outcome, SETTINGS)
        assert (result.verdict, result.reason) == (
            Verdict.WARNING,
            Reason.CITAZIONE_NON_VERIFICATA,
        )
        assert not result.evidence


class WithoutStructuredData:
    """Knowledge base in cui i manuali rispondono e i dati di targhe e schede no."""

    def __init__(self) -> None:
        self._inner = memory_knowledge()

    def find_machine_tag(self, tag: str) -> Any:

        raise SourceUnavailableError("dati TM non raggiungibili")

    def __getattr__(self, name: str) -> Any:
        return getattr(self._inner, name)


def test_the_session_is_still_planned_when_the_extra_facts_are_unavailable() -> None:
    with_facts, _ = plan_operation_checks(ctx([op()]), SETTINGS, "sistema")
    assert "Macchina TM-1001" in with_facts[0].request.prompt

    jobs, immediate = plan_operation_checks(
        ctx([op()], kb=WithoutStructuredData()), SETTINGS, "sistema"
    )
    assert immediate == [] and len(jobs) == 1
    assert "Macchina TM-1001" not in jobs[0].request.prompt
    assert "Pulire il supporto" in jobs[0].request.prompt


def test_a_stuck_session_gives_a_technical_warning_not_a_wait() -> None:
    class Stuck:
        async def run(self, request: Any) -> Any:
            await asyncio.sleep(60)

    settings = SETTINGS.model_copy(update={"session_timeout_s": 0.05})
    results, errors = asyncio.run(check_operations(ctx([op()]), Stuck(), settings, "s"))
    assert [r.reason for r in results] == [Reason.ERRORE_TECNICO]
    assert errors and "tempo massimo" in errors[0].message


def test_a_missing_task_can_skip_the_model_with_a_direct_warning() -> None:
    # MIGLIORIE B6, con `compare_without_task` spento: niente sessione, WARNING con il task
    off = SETTINGS.model_copy(update={"compare_without_task": False})
    jobs, immediate = plan_operation_checks(ctx([op(codes=["72-00-01-999-009"]), op()]), off, "s")
    assert [job.index for job in jobs] == [1]
    assert [r.reason for r in immediate] == [Reason.FONTE_ASSENTE]
    assert immediate[0].verdict is Verdict.WARNING
    assert "72-00-01-999-009" in immediate[0].rationale


def test_a_missing_task_is_compared_with_the_source_text() -> None:
    """MG125: il task citato manca, la fonte del ciclo c'è: si confronta con il suo testo e il
    modello sa che il task manca (l'avviso resta nella colonna Task code)."""
    jobs, immediate = plan_operation_checks(ctx([op(codes=["72-00-01-999-009"])]), SETTINGS, "s")
    assert immediate == []
    assert [item.task for item in jobs[0].locations] == ["72-00-01-110-001"]
    assert "I task citati (72-00-01-999-009) non sono nel manuale" in jobs[0].request.prompt


def test_a_missing_task_without_a_source_text_is_not_compared() -> None:
    """MG125: se nemmeno la fonte del ciclo è nel manuale, niente modello, come prima."""
    context = ctx([op(codes=["72-00-01-999-009"])])
    context.cycle.sources[0] = context.cycle.sources[0].model_copy(
        update={"task": "72-99-99-999-999"}
    )
    jobs, immediate = plan_operation_checks(context, SETTINGS, "s")
    assert jobs == []
    assert [r.reason for r in immediate] == [Reason.FONTE_ASSENTE]


def test_a_source_that_cannot_be_read_stops_only_its_operation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def broken(*_: object) -> bool:
        raise SourceUnavailableError("la conoscenza non risponde")

    monkeypatch.setattr(operation_check, "_source_has_text", broken)
    context = ctx([op(codes=["72-00-01-999-009"]), op()])
    jobs, immediate = plan_operation_checks(context, SETTINGS, "s")
    assert [job.index for job in jobs] == [1]
    assert [r.reason for r in immediate] == [Reason.ERRORE_TECNICO]


def _kb_with_sheet(treatment: str) -> Any:
    from cycle_validation.kb.memory import IndexedKnowledgeBase
    from cycle_validation.kb.port import ProcessSheetEntry

    base = memory_knowledge()
    sheet = ProcessSheetEntry(code="SP-0101", treatment=treatment, engine_families=("GENX", "LEAP"))
    return IndexedKnowledgeBase(
        base.version,
        documents=[DOC_72],
        tasks=[base.find_task("MAN-DEMO-72", "72-00-01-110-001")],  # type: ignore[list-item]
        machine_tags=base.machine_tags(),
        process_sheets=[sheet],
    )


def _prompt_with_sheet(treatment: str, engine_model: str = "GENX-1B") -> str:
    operation = Operation.model_validate({**op().model_dump(), "process_sheet": "SP-0101"})
    context = ctx([operation], _kb_with_sheet(treatment))
    context = CheckContext(
        context.cycle.model_copy(update={"engine_model": engine_model}),
        context.kb,
        context.machines,
        context.profile,
    )
    jobs, _ = plan_operation_checks(context, SETTINGS, "sistema")
    return jobs[0].request.prompt


def test_the_agent_sees_only_the_treatment_of_the_cycle_engine() -> None:
    prompt = _prompt_with_sheet("Lavaggio con solvente [GENX]; Lavaggio ad acqua [LEAP]")
    assert "Scheda SP-0101: Lavaggio con solvente" in prompt
    assert "Lavaggio ad acqua" not in prompt


def test_the_treatment_keeps_every_value_when_the_engine_is_unknown() -> None:
    prompt = _prompt_with_sheet("Lavaggio con solvente [GENX]; Lavaggio ad acqua [LEAP]", "XYZ")
    assert "Lavaggio con solvente [GENX]; Lavaggio ad acqua [LEAP]" in prompt


# --- conferma delle contraddizioni ----------------------------------------------------------


def _flipping(confirm: str) -> ScriptedSession:
    """Prima sessione: contraddizione; sessioni di conferma: `confirm`."""

    def reply(request: SessionRequest, attempt: int) -> dict[str, Any]:
        if "-conferma-" not in request.session_id:
            return answer("contraddetto", [QUOTE_OK])
        return answer(confirm, [] if confirm == "non_verificabile" else [QUOTE_OK])

    return ScriptedSession(reply)


def test_a_contradiction_found_again_by_every_confirmation_stays_wrong() -> None:
    session = _flipping("contraddetto")
    results, _ = asyncio.run(check_operations(ctx([op()]), session, SETTINGS, "s"))
    assert (results[0].verdict, results[0].reason) == (Verdict.ERRATO, Reason.CONTRADDIZIONE)
    assert [r.session_id for r in session.requests] == [
        "op-000-0010",
        "op-000-0010-conferma-1",
        "op-000-0010-conferma-2",
    ]
    assert results[0].usage.sessions == 3 * ONE_CALL.sessions


def test_a_contradiction_that_a_confirmation_does_not_find_is_an_unstable_warning() -> None:
    for confirm in ("coerente", "non_verificabile"):
        stats: dict[str, int] = {}
        rounds: dict[str, int] = {}
        results, errors = asyncio.run(
            check_operations(ctx([op()]), _flipping(confirm), SETTINGS, "s", stats, rounds)
        )
        result = results[0]
        assert (result.verdict, result.reason) == (Verdict.WARNING, Reason.GIUDIZIO_INSTABILE)
        assert "1 verifiche su 3" in result.rationale
        assert result.evidence  # la riga della contraddizione resta, per chi controlla a mano
        assert errors == []
        assert stats["conferma"] == 2
        # MG105: le tornate che ci sono state, con il loro tempo (qui niente seconda ricerca)
        assert sorted(rounds) == [CONFIRM_ROUND, FIRST_ROUND]


def test_a_confirmation_that_fails_technically_does_not_keep_the_error() -> None:
    session = ScriptedSession(
        lambda r, a: (
            RuntimeError("throttling")
            if "-conferma-2" in r.session_id
            else answer("contraddetto", [QUOTE_OK])
        )
    )
    results, errors = asyncio.run(check_operations(ctx([op()]), session, SETTINGS, "s"))
    assert (results[0].verdict, results[0].reason) == (Verdict.WARNING, Reason.ERRORE_TECNICO)
    assert errors and errors[0].target == "0010"


def test_no_confirmation_for_correct_judgements_or_when_turned_off() -> None:
    session = ScriptedSession(lambda r, a: answer("coerente", [QUOTE_OK]))
    asyncio.run(check_operations(ctx([op()]), session, SETTINGS, "s"))
    assert len(session.requests) == 1

    off = SETTINGS.model_copy(update={"confirm_contradiction": 0})
    session = _flipping("coerente")
    results, _ = asyncio.run(check_operations(ctx([op()]), session, off, "s"))
    assert results[0].reason is Reason.CONTRADDIZIONE
    assert len(session.requests) == 1


def test_numbers_that_differ_between_the_two_languages_are_errato_without_a_session() -> None:
    description = "SPESSORE 13-38 MICRON / THICKNESS 13-58 MICRON"
    jobs, immediate = plan_operation_checks(ctx([op(description)]), SETTINGS, "s")
    assert jobs == []
    assert immediate[0].reason is Reason.INCOERENZA_LINGUE
    assert immediate[0].verdict is Verdict.ERRATO
    assert "38 → 58" in immediate[0].rationale


def test_a_limit_the_other_way_round_shows_both_phrases_in_the_cell() -> None:
    """Prova di un DR (10-12): il messaggio tagliato a 120 caratteri perdeva le due frasi."""
    description = (
        "LENTE CON INGRANDIMENTO SUPERIORE A 4X PUO' ESSERE UTILIZZATA SOLO COME RIFERIMENTO. / "
        "MAGNIFICATION NOT TO EXCEED 4X CAN BE USED FOR REFERENCE PURPOSES ONLY."
    )
    _, immediate = plan_operation_checks(ctx([op(description)]), SETTINGS, "s")
    assert immediate[0].reason is Reason.INCOERENZA_LINGUE
    cell = fit(immediate[0].rationale)
    assert "«LENTE CON INGRANDIMENTO SUPERIORE A 4X»" in cell
    assert "«MAGNIFICATION NOT TO EXCEED 4X»" in cell


def test_the_two_languages_are_judged_separately() -> None:
    """Una lingua giusta non deve coprire l'altra."""
    prompt = job_for(op("NON USARE SPAZZOLE / DO NOT USE BRUSHES")).request.prompt
    assert "Parte in italiano: NON USARE SPAZZOLE" in prompt
    assert "Parte in inglese: DO NOT USE BRUSHES" in prompt
    assert "ognuna delle due parti, separatamente" in prompt
    # una descrizione in una lingua sola resta com'è
    assert "Parte in italiano" not in job_for(op()).request.prompt


def test_the_elements_are_checked_one_by_one() -> None:
    assert "scomponi la descrizione nei suoi elementi tecnici" in job_for(op()).request.prompt


# --- seconda ricerca di un «fuori tema» non accettato (MG45) ---

RULE = "NON PULIRE IL SUPPORTO CON SOLVENTE"  # un divieto: «fuori tema» non vale


def _second_search(second: str) -> ScriptedSession:
    """Prima verifica: fuori tema; seconda ricerca (sessione `-ricerca`): `second`."""
    return ScriptedSession(
        lambda r, a: (
            answer(second, [QUOTE_OK]) if "-ricerca" in r.session_id else answer("fuori_tema", [])
        )
    )


def test_a_not_verifiable_does_not_search_again() -> None:
    session = ScriptedSession(lambda r, a: answer("non_verificabile", []))
    off = SETTINGS.model_copy(update={"repeat_not_enough": False})
    results, _ = asyncio.run(check_operations(ctx([op(RULE)]), session, off, "s"))
    assert results[0].reason is Reason.EVIDENZA_NON_TROVATA
    assert len(session.requests) == 1


@pytest.mark.parametrize(
    ("second", "reason", "sessions"),
    [
        (answer("coerente", [QUOTE_OK]), Reason.VERIFICATO, 2),
        (answer("contraddetto", [QUOTE_OK]), Reason.CONTRADDIZIONE, 4),  # con le 2 conferme
        (answer("coerente", []), Reason.EVIDENZA_NON_TROVATA, 2),  # senza citazione non vale
        (answer("non_verificabile", []), Reason.EVIDENZA_NON_TROVATA, 2),
        (SessionOutcome(status=SessionStatus.ERROR, error="x"), Reason.EVIDENZA_NON_TROVATA, None),
    ],
)
def test_not_enough_is_asked_once_more(second: Any, reason: Reason, sessions: int | None) -> None:
    """MG130 (scelta dell'utente, 22-12): stadio 7 060, Warning una volta sì e una no."""
    session = ScriptedSession(
        lambda r, a: second if "-ripetuta" in r.session_id else answer("non_verificabile", [])
    )
    stats: dict[str, int] = {}
    (result,), errors = asyncio.run(
        check_operations(ctx([op(RULE)]), session, SETTINGS, "s", stats=stats)
    )
    assert (result.reason, errors, stats["rifatte"]) == (reason, [], 1)
    assert "ricerca" not in stats
    first, again = session.requests[:2]
    assert again.session_id == f"{first.session_id}-ripetuta"
    assert again.prompt == first.prompt
    if sessions is not None:
        assert len(session.requests) == result.usage.sessions == sessions


def test_the_second_search_looks_in_the_whole_cited_documents_with_tools() -> None:
    session = _second_search("coerente")
    results, errors = asyncio.run(check_operations(ctx([op(RULE)]), session, SETTINGS, "s"))
    assert errors == []
    assert results[0].reason is Reason.VERIFICATO
    first, second = session.requests
    assert not first.use_tools and second.use_tools
    assert second.session_id == "op-000-0010-ricerca"
    assert "tutti i documenti citati dal ciclo" in second.prompt
    assert "documento intero" in second.prompt
    assert {p.name for p in second.allowed_files} == {"MAN-DEMO-72.md"}
    assert results[0].usage.sessions == 2 * ONE_CALL.sessions  # si pagano tutte e due


def test_a_second_search_that_finds_nothing_keeps_the_first_warning() -> None:
    session = _second_search("non_verificabile")
    results, _ = asyncio.run(check_operations(ctx([op(RULE)]), session, SETTINGS, "s"))
    assert results[0].reason is Reason.EVIDENZA_NON_TROVATA
    assert results[0].usage.sessions == 2 * ONE_CALL.sessions


def test_a_contradiction_from_the_second_search_is_confirmed_on_the_same_documents() -> None:
    session = _second_search("contraddetto")
    results, _ = asyncio.run(check_operations(ctx([op(RULE)]), session, SETTINGS, "s"))
    assert results[0].reason is Reason.CONTRADDIZIONE
    assert [r.session_id for r in session.requests] == [
        "op-000-0010",
        "op-000-0010-ricerca",
        "op-000-0010-ricerca-conferma-1",
        "op-000-0010-ricerca-conferma-2",
    ]


# --- confronto tra le due lingue: solo negazioni e limiti al contrario ---

BILINGUAL = "NON RACCORDARE IL BORDO / BLEND THE EDGE"


def _languages(
    verdict: str, italian: str = "NON RACCORDARE", english: str = "BLEND", kind: str = "negazione"
) -> dict:
    return {
        "languages": verdict,
        "rationale": "la negazione c'è solo in italiano",
        "italian_quote": italian,
        "english_quote": english,
        "kind": kind,
    }


def _script(languages: Any, manual: str = "coerente") -> ScriptedSession:
    def reply(request: SessionRequest, attempt: int) -> dict[str, Any]:
        if "-lingue" in request.session_id:
            return languages(request) if callable(languages) else languages
        return answer(manual, [QUOTE_OK])

    return ScriptedSession(reply)


def test_two_languages_that_say_different_things_are_errato_after_confirmation() -> None:
    session = _script(_languages("diverse"))
    stats: dict[str, int] = {}
    results, errors = asyncio.run(
        check_operations(ctx([op(BILINGUAL)]), session, SETTINGS, "s", stats)
    )
    result = results[0]
    assert (result.verdict, result.reason) == (Verdict.ERRATO, Reason.INCOERENZA_LINGUE)
    assert "NON RACCORDARE" in result.rationale and result.decided_by == "agent"
    assert errors == []
    assert sorted(r.session_id for r in session.requests) == [
        "op-000-0010",
        "op-000-0010-lingue",
        "op-000-0010-lingue-conferma-1",
        "op-000-0010-lingue-conferma-2",
    ]
    assert result.usage.sessions == 4 * ONE_CALL.sessions
    assert stats["lingue"] == 1 and stats["conferma"] == 2


def test_the_languages_check_needs_quotes_found_in_their_own_language() -> None:
    for wrong in (_languages("diverse", "BLEND", "NON RACCORDARE"), _languages("diverse", "", "")):
        session = _script(wrong)
        results, _ = asyncio.run(check_operations(ctx([op(BILINGUAL)]), session, SETTINGS, "s"))
        assert results[0].reason is Reason.VERIFICATO
        # la sessione delle lingue si paga anche quando non cambia l'esito
        assert results[0].usage.sessions == 2 * ONE_CALL.sessions


def test_a_languages_difference_not_confirmed_leaves_the_manual_verdict() -> None:
    def flip(request: SessionRequest) -> dict[str, Any]:
        same = "-conferma-2" in request.session_id
        return _languages("uguali", "", "", "nessuna") if same else _languages("diverse")

    results, _ = asyncio.run(check_operations(ctx([op(BILINGUAL)]), _script(flip), SETTINGS, "s"))
    assert results[0].reason is Reason.VERIFICATO
    assert results[0].usage.sessions == 4 * ONE_CALL.sessions


def test_the_languages_are_compared_also_where_the_manual_is_missing() -> None:
    # il task citato non è nel manuale: senza il confronto tra le lingue sarebbe FONTE_ASSENTE
    operation = op(BILINGUAL, codes=["72-00-01-110-999"])
    session = _script(_languages("diverse"))
    results, _ = asyncio.run(check_operations(ctx([operation]), session, SETTINGS, "s"))
    assert results[0].reason is Reason.INCOERENZA_LINGUE


def test_no_languages_session_for_one_language_or_numbers_already_different() -> None:
    operations = [op("PULIRE IL PEZZO"), op("SPESSORE 13 MICRON / THICKNESS 18 MICRON")]
    session = _script(_languages("diverse"))
    results, _ = asyncio.run(check_operations(ctx(operations), session, SETTINGS, "s"))
    assert not any("-lingue" in r.session_id for r in session.requests)
    assert results[1].reason is Reason.INCOERENZA_LINGUE


def test_the_languages_prompt_has_both_texts_and_a_closed_schema() -> None:
    from cycle_validation.agent.prompt import build_languages_prompt, languages_schema

    prompt = build_languages_prompt(" NON RACCORDARE ", "BLEND")
    assert "## Descrizione in italiano\n\nNON RACCORDARE" in prompt
    assert "## Descrizione in inglese\n\nBLEND" in prompt
    assert "Nel dubbio rispondi `uguali`" in prompt
    schema = languages_schema()
    assert schema["additionalProperties"] is False
    assert set(schema["required"]) == set(schema["properties"])


def test_the_languages_check_keeps_a_negation_found_by_the_code() -> None:
    results, _ = asyncio.run(
        check_operations(ctx([op(BILINGUAL)]), _script(_languages("diverse")), SETTINGS, "s")
    )
    assert results[0].reason is Reason.INCOERENZA_LINGUE


def test_the_languages_check_drops_a_free_translation() -> None:
    """Titoli e frasi tradotti liberamente non sono un errore."""
    text = "PRESA IN CARICO DA PERIZIA / HANDLING OF THE PART TO THE REPAIR AREA"
    for kind in ("negazione", "limite", "nessuna"):
        reply = _languages("diverse", "DA PERIZIA", "TO THE REPAIR AREA", kind)
        results, _ = asyncio.run(check_operations(ctx([op(text)]), _script(reply), SETTINGS, "s"))
        assert results[0].reason is Reason.VERIFICATO, kind


def test_the_languages_prompt_asks_only_negations_and_limits() -> None:
    from cycle_validation.agent.prompt import languages_schema

    session = _script(_languages("uguali", "", "", "nessuna"))
    asyncio.run(check_operations(ctx([op(BILINGUAL)]), session, SETTINGS, "s"))
    request = next(r for r in session.requests if r.session_id.endswith("-lingue"))
    assert "`negazione`" in request.prompt and "`limite`" in request.prompt
    assert request.output_schema == languages_schema()
    assert request.output_schema["properties"]["kind"]["enum"] == [
        "negazione",
        "limite",
        "nessuna",
    ]


# --- procedura della D.R. insieme ai task (`agent.dr_procedure_always`, `procedura_dr`) ---


def _dr_ctx(tmp_path: Path) -> CheckContext:
    from cycle_validation.kb.memory import IndexedKnowledgeBase
    from cycle_validation.kb.port import DocumentInfo, DrRecommendation
    from cycle_validation.resolve.dr import DrSelectors

    path = tmp_path / "proc.md"
    path.write_text("<!-- page 1 -->\nDEROGA DI PROVA\n1. Raccordare la zona.\n", "utf-8")
    procedure = DocumentInfo(key="DR_PROC_77", path=path, code="DR-77", kind="DR_PROC")
    task = memory_knowledge().find_task("MAN-DEMO-72", "72-00-01-110-001")
    assert task is not None
    kb = IndexedKnowledgeBase(
        "v",
        documents=[procedure, DOC_72],
        tasks=[task],
        dr_recommendations=[
            DrRecommendation(
                serial_number="SN-1",
                conditions=(1,),
                procedure="Repair",
                reference="DR-77",
                manual="DR_PROC_77",
            )
        ],
    )
    cycle = Cycle(
        engine_model="GENX-1B",
        sources=[Source(manual="MAN-DEMO-72", task="72-00-01-110-001", repair_code="R-01")],
        operations=[op()],
    )
    return CheckContext(
        cycle, kb, StaticMachineRegistry([]), profile("dr"), selectors=DrSelectors("SN-1", (1,))
    )


def test_the_dr_procedure_goes_with_the_found_tasks(tmp_path: Path) -> None:
    jobs, _ = plan_operation_checks(_dr_ctx(tmp_path), SETTINGS, "s")
    assert [item.document.key for item in jobs[0].locations] == ["MAN-DEMO-72", "DR_PROC_77"]
    assert "DEROGA DI PROVA" in jobs[0].request.prompt
    assert "vale più del manuale" in jobs[0].request.prompt


def test_a_missing_task_in_a_dr_is_compared_with_the_dr_procedure(tmp_path: Path) -> None:
    """MG141: in un DR il task citato manca e la fonte non ha un task (riga «- -»): si
    confronta con la procedura della D.R., non si dà FONTE_ASSENTE."""
    context = _dr_ctx(tmp_path)
    context.cycle.sources[0] = context.cycle.sources[0].model_copy(update={"task": None})
    context.cycle.operations[0] = op(codes=["70-99-00"])
    jobs, immediate = plan_operation_checks(context, SETTINGS, "s")
    assert immediate == []
    assert [item.document.key for item in jobs[0].locations] == ["DR_PROC_77"]
    assert "I task citati (70-99-00) non sono nel manuale" in jobs[0].request.prompt
    off = SETTINGS.model_copy(update={"compare_without_task": False})
    jobs, immediate = plan_operation_checks(context, off, "s")
    assert jobs == [] and [r.reason for r in immediate] == [Reason.FONTE_ASSENTE]


def test_without_a_dr_procedure_the_prompt_has_no_dr_note() -> None:
    jobs, _ = plan_operation_checks(ctx([op()]), SETTINGS, "s")
    assert "**D.R.**" not in jobs[0].request.prompt


# --- sezione d'ispezione del manuale del motore (I8) ---


def _inspection_ctx(tmp_path: Path, description: str) -> CheckContext:
    """Un'operazione che cita un task SPM (capitolo 70), in un ciclo che cita il manuale del
    motore con la sezione 72-00-01: la sua ispezione è `CIR 72-00-01, INSPECTION 001`."""
    from cycle_validation.kb.memory import IndexedKnowledgeBase
    from cycle_validation.kb.port import DocumentInfo

    spm = tmp_path / "spm.md"
    spm.write_text(
        "<!-- page 1 -->\n70-21-00-110-030 Indicazioni\nLineare: lunghezza 3 volte la larghezza.\n",
        "utf-8",
    )
    engine = tmp_path / "motore.md"
    engine.write_text(
        "<!-- page 1 -->\nCIR 72-00-01, INSPECTION 001\nLineare: lunghezza oltre 4 volte la "
        "larghezza.\nCIR 72-00-01, REPAIR 001\nRaccordare.\n",
        "utf-8",
    )
    kb = IndexedKnowledgeBase(
        "v",
        documents=[
            DocumentInfo(key="SPM_DEMO", path=spm, code="SPM-DEMO", kind="SPM"),
            DocumentInfo(key="MOTORE_DEMO", path=engine, code="MOTORE-DEMO"),
        ],
    )
    cycle = Cycle(
        engine_model="GENX-1B",
        sources=[Source(manual="MOTORE-DEMO", task="72-00-01 REPAIR 001", repair_code="R-01")],
        operations=[op(description, codes=["70-21-00-110-030"])],
    )
    return CheckContext(cycle, kb, StaticMachineRegistry([]), profile("mos"))


def test_an_inspection_gets_the_engine_manual_inspection_section(tmp_path: Path) -> None:
    context = _inspection_ctx(tmp_path, "ISPEZIONE FPI: INDICAZIONE LINEARE OLTRE 4 VOLTE")
    jobs, _ = plan_operation_checks(context, SETTINGS, "s")
    tasks = [item.task for item in jobs[0].locations]
    assert tasks == ["70-21-00-110-030", "72-00-01 INSPECTION 001"]
    assert "sezione d'ispezione del manuale del motore" in jobs[0].request.prompt
    assert "oltre 4 volte" in jobs[0].request.prompt  # il testo arriva al modello


def test_an_operation_that_is_not_an_inspection_gets_no_inspection_section(
    tmp_path: Path,
) -> None:
    jobs, _ = plan_operation_checks(_inspection_ctx(tmp_path, "PULIRE IL PEZZO"), SETTINGS, "s")
    assert [item.task for item in jobs[0].locations] == ["70-21-00-110-030"]
    assert "sezione d'ispezione" not in jobs[0].request.prompt


def test_an_inspection_gets_the_engine_inspection_task_cited_with_its_full_code(
    tmp_path: Path,
) -> None:
    """Stampa MOS del 27-11: la nota della testata cita prima il task SPM della raccordatura,
    poi il task d'ispezione delle pale con il codice completo (gruppo 200). Un'ispezione che
    cita solo il task SPM dei liquidi penetranti riceve anche l'ispezione del motore."""
    from cycle_validation.kb.memory import IndexedKnowledgeBase
    from cycle_validation.kb.port import DocumentInfo

    spm = tmp_path / "spm.md"
    spm.write_text(
        "<!-- page 1 -->\n70-21-00-110-030 Indicazioni\nLineare: lunghezza 3 volte la larghezza.\n"
        "70-11-00-350-002 Raccordatura\nRaccordare.\n",
        "utf-8",
    )
    engine = tmp_path / "motore.md"
    engine.write_text(
        "<!-- page 1 -->\nTASK 72-11-31-200-801\nIspezione delle pale.\nLineare: lunghezza "
        "oltre 4 volte la larghezza.\n",
        "utf-8",
    )
    kb = IndexedKnowledgeBase(
        "v",
        documents=[
            DocumentInfo(key="SPM_DEMO", path=spm, code="SPM-DEMO", kind="SPM"),
            DocumentInfo(key="MOTORE_DEMO", path=engine, code="MOTORE-DEMO"),
        ],
    )
    blending = op("RACCORDARE", codes=["70-11-00-350-002", "72-11-31-200-801"])
    fpi = op("ISPEZIONE FPI: INDICAZIONE LINEARE OLTRE 4 VOLTE", codes=["70-21-00-110-030"])
    fpi = fpi.model_copy(update={"operation_number": "050"})
    cycle = Cycle(
        engine_model="GENX-1B",
        # come la legge il parser oggi: il manuale del motore con il primo task della nota
        sources=[Source(manual="MOTORE-DEMO", task="70-11-00-350-002", repair_code="R-01")],
        operations=[blending, fpi],
    )
    context = CheckContext(cycle, kb, StaticMachineRegistry([]), profile("mos"))
    jobs, _ = plan_operation_checks(context, SETTINGS, "s")
    job = next(job for job in jobs if "FPI" in job.request.prompt)
    assert [item.document.key for item in job.locations] == ["SPM_DEMO", "MOTORE_DEMO"]
    assert "oltre 4 volte" in job.request.prompt
    assert "sezione d'ispezione del manuale del motore" in job.request.prompt


# --- «fuori tema» (I16) ---


def _outcome(output: dict[str, Any]) -> SessionOutcome:
    return SessionOutcome(status=SessionStatus.OK, output=output, usage=ONE_CALL, attempts=1)


def test_out_of_scope_is_not_applicable() -> None:
    job = job_for(op("PRESA IN CARICO DA PERIZIA"))
    assert "`fuori_tema`" in job.request.prompt
    assert "fuori_tema" in judgement_schema()["properties"]["judgement"]["enum"]
    output = answer("fuori_tema", [], "il testo parla solo della raccordatura")
    result, _ = decide_operation(job, _outcome(output), SETTINGS)
    assert (result.reason, result.verdict) == (Reason.FUORI_TEMA, Verdict.NON_APPLICABILE)
    assert "raccordatura" in result.rationale


def test_out_of_scope_is_refused_when_the_description_has_a_rule() -> None:
    """MG45: con un divieto o un limite nella descrizione, «fuori tema» non vale."""
    output = answer("fuori_tema", [], "il testo non parla di questa operazione")
    job = job_for(op("LA RACCORDATURA È PERMESSA / BLENDING IS NOT PERMITTED"))
    result, _ = decide_operation(job, _outcome(output), SETTINGS)
    assert (result.reason, result.verdict) == (Reason.EVIDENZA_NON_TROVATA, Verdict.WARNING)
    assert "limite o un divieto" in result.rationale
    job = job_for(op("PRESA IN CARICO DA PERIZIA"))
    result, _ = decide_operation(job, _outcome(output), SETTINGS)
    assert result.reason is Reason.FUORI_TEMA


def test_a_precaution_does_not_refuse_out_of_scope() -> None:
    """MG100 (30-11): il «non» di una precauzione («non danneggiare») o di una frase che dice
    cosa proteggere («aree che non devono essere verniciate») non è un divieto sulla
    lavorazione: «fuori tema» vale e l'operazione è N/A. Un divieto vero resta WARNING."""
    output = answer("fuori_tema", [], "il testo parla dell'applicazione del lubrificante")
    precautions = [
        "PROTEGGERE LE AREE DELLA PALA CHE NON DEVONO ESSERE VERNICIATE. / MASK THE AREAS OF "
        "THE BLADE THAT ARE NOT TO BE PAINTED.",
        "COLLAUDO VISIVO FINALE. N.B.: PRESTARE ATTENZIONE A NON DANNEGGIARE LA PALA. / CHECK "
        "OF THE DOCUMENTATION. NOTE: PAY ATTENTION IN ORDER TO NOT DAMAGE THE BLADE.",
    ]
    for text in precautions:
        result, _ = decide_operation(job_for(op(text)), _outcome(output), SETTINGS)
        assert result.reason is Reason.FUORI_TEMA, text
    rules = [
        "PROTEGGERE LA ZONA. NON RACCORDARE IL BORDO. / MASK THE AREA. DO NOT BLEND THE EDGE.",
        "N.B.: NON DANNEGGIARE. PROFONDITÀ MASSIMA 0,5 MM / NOTE: DO NOT DAMAGE. MAXIMUM "
        "DEPTH 0.5 MM",
    ]
    for text in rules:
        result, _ = decide_operation(job_for(op(text)), _outcome(output), SETTINGS)
        assert result.reason is Reason.EVIDENZA_NON_TROVATA, text


def test_at_least_against_more_than_is_not_a_contradiction() -> None:
    """Regola dell'utente (P12): «almeno N» contro «più di N» non è un errore."""
    text = "ALMENO 4 VOLTE LA LARGHEZZA / MORE THAN 4 TIMES THE WIDTH"
    assert "«almeno N»" in job_for(op(text)).request.prompt


# --- MG55: il confronto tra le lingue di più operazioni in una sessione --------------------


def _two_ops() -> list[Operation]:
    second = op("PULIRE IL BORDO / CLEAN THE EDGE").model_copy(update={"operation_number": "0020"})
    return [op(BILINGUAL), second]


def _batch_script(items: Any) -> ScriptedSession:
    def reply(request: SessionRequest, attempt: int) -> dict[str, Any]:
        if request.session_id.startswith("lingue-insieme"):
            return {"operations": items}
        if "-lingue" in request.session_id:  # conferme: una sessione per operazione
            return _languages("diverse")
        return answer("coerente", [QUOTE_OK])

    return ScriptedSession(reply)


BATCH_ON = SETTINGS.model_copy(update={"language_batch_size": 8})


def test_the_languages_of_several_operations_go_in_one_session() -> None:
    items = [
        {"operation": "0010", **_languages("diverse")},
        {"operation": "0020", **_languages("uguali", "", "", "nessuna")},
    ]
    session = _batch_script(items)
    stats: dict[str, int] = {}
    results, _ = asyncio.run(check_operations(ctx(_two_ops()), session, BATCH_ON, "s", stats))
    assert stats["lingue"] == 1
    assert [r.reason for r in results] == [Reason.INCOERENZA_LINGUE, Reason.VERIFICATO]
    ids = [r.session_id for r in session.requests]
    assert ids.count("lingue-insieme-01") == 1
    # la differenza si conferma con le sessioni di una sola operazione
    assert "op-000-0010-lingue-conferma-1" in ids
    batch = next(r for r in session.requests if r.session_id == "lingue-insieme-01")
    assert "# Operazione 0010" in batch.prompt and "# Operazione 0020" in batch.prompt


def test_a_mixed_up_or_missing_answer_changes_nothing() -> None:
    # le citazioni della 0010 attribuite alla 0020: il codice non le ritrova nella 0020
    items = [{"operation": "0020", **_languages("diverse")}]
    results, _ = asyncio.run(check_operations(ctx(_two_ops()), _batch_script(items), BATCH_ON, "s"))
    assert [r.reason for r in results] == [Reason.VERIFICATO, Reason.VERIFICATO]


def test_shop_details_give_an_ok_with_what_to_check_by_hand() -> None:
    """MG101 e MG102: se il manuale sostiene la lavorazione principale, i dettagli d'officina
    e i valori che non scrive (provini, P/N, un raggio) non bastano per «non verificabile»: OK
    con la citazione e «Da guardare a mano: ...». Un valore diverso resta `contraddetto`."""
    from cycle_validation.report.legacy_payload import feedback_text

    prompt = job_for(op()).request.prompt
    assert "dettagli dell'officina" in prompt
    assert "raggio massimo 0,5 mm" in prompt and "valore, un limite o un divieto diverso" in prompt
    assert "unchecked" in judgement_schema()["required"]
    output = {
        **answer("coerente", [QUOTE_OK], "Il manuale descrive la pulizia."),
        "unchecked": "provini P/N e raggio massimo 0,5 mm.",
    }
    result, _ = decide_operation(job_for(op()), _outcome(output), SETTINGS)
    assert (result.verdict, result.reason) == (Verdict.CORRETTO, Reason.VERIFICATO)
    assert feedback_text(result) == (
        "No errors found. Trovato in MAN-DEMO-72, pag. 1. Da guardare a mano: provini P/N e "
        "raggio massimo 0,5 mm."
    )
    # senza citazione ritrovata resta WARNING, come sempre
    result, _ = decide_operation(job_for(op()), _outcome({**output, "citations": []}), SETTINGS)
    assert result.reason is Reason.CITAZIONE_NON_VERIFICATA
    # niente da guardare: l'OK di sempre
    plain = {**output, "unchecked": ""}
    result, _ = decide_operation(job_for(op()), _outcome(plain), SETTINGS)
    assert feedback_text(result) == "No errors found. Trovato in MAN-DEMO-72, pag. 1."


@pytest.mark.parametrize(
    ("text", "different"),
    [
        ("Controllare l'area secondo MAN20002 subtask 72-00-00-220-001", True),  # stadio 5, 060
        ("Controllare l'area secondo MAN 20002", True),
        ("Controllare l'area secondo MAN20001", False),
        ("Controllare secondo MAN20001 o MAN20002", False),
        ("Raccordare secondo MAN9999, P/N ABC20002", False),  # un altro tipo di codice
    ],
)
def test_a_manual_that_is_not_the_one_of_the_cycle(text: str, different: bool) -> None:
    """MG225 (scelta dell'utente, 22-12): il manuale di un altro motore copiato nel testo."""
    from cycle_validation.report.legacy_payload import feedback_text

    context = ctx([op(text)])
    sources = [Source(manual="MAN1234"), Source(manual="MAN20001")]
    context = replace(context, cycle=context.cycle.model_copy(update={"sources": sources}))
    session = ScriptedSession(lambda r, a: answer("coerente", [QUOTE_OK]))
    (result,), _ = asyncio.run(check_operations(context, session, SETTINGS, "s"))
    assert (result.reason is Reason.MANUALE_DIVERSO_DALLA_FONTE) is different
    if different:
        assert result.verdict is Verdict.WARNING
        assert feedback_text(result).endswith(
            "Manuale diverso da quello del ciclo. L'operazione cita MAN20002, il ciclo usa "
            "MAN20001: controlla quale è giusto."
        )


def test_a_different_action_is_said_in_both_languages() -> None:
    """MG224 (QA, 22-12): la cella perdeva l'azione inglese."""
    from cycle_validation.report.legacy_payload import feedback_text

    text = "VERIFICARE CHE SIA STATO RIMOSSO IL METALLO / VERIFY THAT THE METAL HAS BEEN BLENDED"
    session = ScriptedSession(lambda r, a: answer("coerente", [QUOTE_OK]))
    (result,), _ = asyncio.run(check_operations(ctx([op(text)]), session, SETTINGS, "s"))
    assert result.reason is Reason.INCOERENZA_LINGUE
    assert "solo in italiano: rimuovere; solo in inglese: raccordare" in feedback_text(result)


def test_a_reference_to_a_note_row_or_a_missing_operation_is_to_be_checked() -> None:
    """MG124: «identificati in op.10» con la 010 riga NOTE (ciclo «errori da kaizen», 060 e
    070); il rimando a un'operazione che c'è e lavora resta com'è."""
    note = Operation(operation_number="010", operation_description="NOTA", note_row=True)
    work = op("Identificare i difetti")
    work = work.model_copy(update={"operation_number": "020"})
    to_note = op("Raccordare i difetti identificati in op.10 / blend defects of OP.10")
    to_note = to_note.model_copy(update={"operation_number": "060"})
    to_missing = op("Controllare come nell'operazione 90").model_copy(
        update={"operation_number": "070"}
    )
    to_work = op("Raccordare i difetti identificati in op. 20").model_copy(
        update={"operation_number": "080"}
    )
    session = ScriptedSession(lambda r, a: answer("coerente", [QUOTE_OK]))
    context = ctx([note, work, to_note, to_missing, to_work])
    results, _ = asyncio.run(check_operations(context, session, SETTINGS, "s"))
    by_number = {context.cycle.operations[r.target.index or 0].operation_number: r for r in results}
    assert by_number["060"].reason is Reason.RIMANDO_DA_GUARDARE
    assert by_number["060"].verdict is Verdict.WARNING
    assert "la 010 è una riga NOTE" in by_number["060"].rationale
    assert by_number["060"].rationale.lower().count("op.10") == 1
    assert "non ha l'operazione 090" in by_number["070"].rationale
    assert by_number["080"].reason is Reason.VERIFICATO
    assert by_number["020"].reason is Reason.VERIFICATO


def test_a_reference_is_added_to_an_error_without_hiding_it() -> None:
    """MG124: un ERRATO resta ERRATO, il rimando si aggiunge in coda."""
    from cycle_validation.checks.base import make_result
    from cycle_validation.checks.operation import CHECK, _with_references
    from cycle_validation.domain.check import Target

    first = op("Pulire").model_copy(update={"operation_number": "020"})
    second = op("Raccordare come in op.50").model_copy(update={"operation_number": "030"})
    context = ctx([first, second])
    wrong = make_result(CHECK, Target.operation(1, second), Reason.INCOERENZA_LINGUE, "Lingue.")
    merged = _with_references(context, [wrong])
    assert merged[0].reason is Reason.INCOERENZA_LINGUE
    assert merged[0].rationale.startswith("Lingue. Inoltre: La descrizione rimanda a «op.50»")


def test_the_code_note_goes_first_after_a_model_warning() -> None:
    """MG181 (QA, 11-12): dopo un avviso del modello («verifiche in disaccordo») la frase del
    codice viene prima, perché la cella ne mostra una sola; l'avviso del modello resta dopo."""
    from cycle_validation.checks.base import make_result
    from cycle_validation.checks.operation import CHECK, _with_points
    from cycle_validation.domain.check import Target

    text = (
        "LIMITI: 1)SONO AMMESSE CRICCHE 2) NON SONO AMMESSE INDICAZIONI PASSANTI / LIMITS: "
        "(1)INDICATIONS LESS THAN 0.015 INCH ARE NOT EVALUATED. (2) NO THROUGH INDICATIONS."
    )
    operation = op(text).model_copy(update={"operation_number": "050"})
    context = ctx([operation])
    doubt = make_result(
        CHECK, Target.operation(0, operation), Reason.GIUDIZIO_INSTABILE, "Disaccordo."
    )
    [merged] = _with_points(context, [doubt])
    assert merged.reason is Reason.LINGUE_DA_GUARDARE
    assert merged.rationale.startswith("Italiano e inglese, punto 1: valori solo in inglese")
    assert merged.rationale.endswith("Il resto del controllo: Disaccordo.")


def test_a_visual_check_of_an_earlier_operation_is_not_applicable() -> None:
    """MG186 (QA, 11-12): «controllo visivo della marcatura eseguita in OP.70» (EJ200 080) non
    ha limiti suoi. Il «non basta» del modello diventa N/A; un ERRATO resta com'è."""
    from cycle_validation.checks.base import make_result
    from cycle_validation.checks.operation import (
        CHECK,
        _with_earlier_check,
        checked_earlier_operation,
    )
    from cycle_validation.domain.check import Target

    marking = op("CONTROLLO VISIVO DELLA MARCATURA ESEGUITA IN OP.70", [])
    assert checked_earlier_operation(marking) == "70"
    english = op(
        "COLLAUDO VISIVO DELLE AREE RACCORDATE EFFETTUATA IN OP.25. / "
        "VISUAL INSPECTION OF THE BLENDED AREAS PERFORMED IN OP.25.",
        [],
    )
    assert checked_earlier_operation(english) == "25"
    for text in (
        "CONTROLLO VISIVO. VERIFICARE CHE SIA STATO RIMOSSO IL METALLO IN OP.10",
        "CONTROLLO VISIVO DELLA MARCATURA ESEGUITA IN OP.70: ALTEZZA MAX 2 MM",
        "CONTROLLO VISIVO DELLA MARCATURA ESEGUITA IN OP.70. NON SONO AMMESSE CRICCHE",
        "ESEGUIRE CONTROLLO VISIVO DELLE AREE RIPARATE",
    ):
        assert checked_earlier_operation(op(text, [])) is None, text
    cited = marking.model_copy(update={"task_codes": ["72-00-00-200-001"]})
    assert checked_earlier_operation(cited) is None

    marking = marking.model_copy(update={"operation_number": "080"})
    context = ctx([marking])
    target = Target.operation(0, marking)
    unsure = make_result(CHECK, target, Reason.EVIDENZA_NON_TROVATA, "Non basta.")
    [merged] = _with_earlier_check(context, [unsure])
    assert merged.reason is Reason.FUORI_TEMA and merged.verdict is Verdict.NON_APPLICABILE
    assert merged.rationale.startswith("Niente da confrontare: controllo visivo del lavoro")
    assert "operazione 70" in merged.rationale
    wrong = make_result(CHECK, target, Reason.INCOERENZA_LINGUE, "Lingue.")
    assert _with_earlier_check(context, [wrong]) == [wrong]


def test_a_reference_to_a_cleaning_section_gives_its_text(tmp_path: Path) -> None:
    """MG122: «RIFERIMENTO ESM 72-00-01, CLEANING 001» senza la parola TASK (090 e 130 del
    ciclo «errori da kaizen»): il modello riceve la pulizia del manuale."""
    context = _inspection_ctx(tmp_path, "SE NECESSARIO PULIRE LA PALA. RIFERIMENTO ESM")
    engine = context.kb.find_manuals("MOTORE-DEMO")[0].path
    engine.write_text(
        engine.read_text("utf-8") + "CIR 72-00-01, CLEANING 001\nPulire con solvente C.\n",
        "utf-8",
    )
    operation = op(
        "SE NECESSARIO PULIRE LA PALA. RIFERIMENTO ESM 72-00-01, CLEANING 001 / IF NECESSARY, "
        "CLEAN THE BLADE. REFER TO 72-00-01,\nCLEANING 001",
        codes=["70-21-00-110-030"],
    )
    context.cycle.operations[0] = operation
    jobs, _ = plan_operation_checks(context, SETTINGS, "s")
    tasks = [item.task for item in jobs[0].locations]
    assert tasks == ["70-21-00-110-030", "72-00-01 CLEANING 001"]
    assert "Pulire con solvente C." in jobs[0].request.prompt


def test_an_operation_with_a_sheet_gets_the_text_of_its_sp_orig_task(tmp_path: Path) -> None:
    """MG127: attacco chimico con la scheda (100 del ciclo «errori da kaizen»): il modello
    riceve anche il task SPM scritto accanto alla scheda, non solo la riparazione."""
    from cycle_validation.domain.cycle import ProcessSheet

    context = _inspection_ctx(tmp_path, "ATTACCO CHIMICO A TAMPONE")
    spm = context.kb.find_manuals("SPM-DEMO")[0].path
    spm.write_text(
        spm.read_text("utf-8") + "70-25-00-110-001 Attacco chimico\nTempo massimo 5 minuti.\n",
        "utf-8",
    )
    operation = op("ATTACCO CHIMICO A TAMPONE", codes=["70-21-00-110-030"]).model_copy(
        update={
            "process_sheet": ProcessSheet(code="SP-0101"),
            "original_task": "70-25-00-110-001",
        }
    )
    context.cycle.operations[0] = operation
    jobs, _ = plan_operation_checks(context, SETTINGS, "s")
    assert [item.task for item in jobs[0].locations] == ["70-21-00-110-030", "70-25-00-110-001"]
    assert "Tempo massimo 5 minuti." in jobs[0].request.prompt


def test_a_technical_error_stays_under_a_code_note() -> None:
    """Code review 11-12: un guasto non sparisce sotto un avviso del codice, perché l'utente
    deve sapere che va rifatto; l'avviso si aggiunge in coda."""
    from cycle_validation.checks.base import make_result
    from cycle_validation.checks.operation import CHECK, _with_references
    from cycle_validation.domain.check import Target

    first = op("Pulire").model_copy(update={"operation_number": "020"})
    second = op("Raccordare come in op.50").model_copy(update={"operation_number": "030"})
    failed = make_result(
        CHECK, Target.operation(1, second), Reason.ERRORE_TECNICO, "Tempo scaduto."
    )
    [merged] = _with_references(ctx([first, second]), [failed])
    assert merged.reason is Reason.ERRORE_TECNICO
    assert merged.rationale.startswith("Tempo scaduto. Inoltre: La descrizione rimanda")


def test_preservation_without_tasks_or_limits_is_a_fixed_na() -> None:
    """MG195: la preservazione secondo la scheda tecnica, N/A senza modello."""
    from cycle_validation.checks.operation import is_preservation

    plain = Operation(
        operation_number="070",
        operation_description=(
            "PRESERVAZIONE DEL COMPONENTE SECONDO SCHEDA TECNICA. / "
            "PRESERVATION OF THE COMPONENT ACCORDING TO TECHNICAL SHEET."
        ),
    )
    with_limit = Operation(
        operation_number="070",
        operation_description="PRESERVAZIONE DEL COMPONENTE, MAX 2 ORE.",
    )
    assert is_preservation(plain)
    assert not is_preservation(with_limit)


def test_a_missing_limit_is_a_warning_only_for_ej200() -> None:
    """MG206 (22-12): dalla risposta del modello all'esito, con il profilo EJ200 e il MOS."""
    output = {**answer("coerente", [QUOTE_OK]), "unchecked": "raggio minimo 6 mm; guanti puliti"}
    session = ScriptedSession(lambda r, a: output)
    for name, expected in (("ej200", Reason.DETTAGLIO_NON_TROVATO), ("mos", Reason.VERIFICATO)):
        warn = profile(name).missing_details_warning
        context = ctx([op("Pulire il supporto, raggio minimo 6 mm")])
        context = replace(
            context, profile=context.profile.model_copy(update={"missing_details_warning": warn})
        )
        results, errors = asyncio.run(check_operations(context, session, SETTINGS, "s"))
        assert not errors and [r.reason for r in results] == [expected]
        assert results[0].usage.sessions == 1


def test_a_cycle_opens_at_most_the_sessions_of_the_limit() -> None:
    """`agent.max_sessions`: le operazioni oltre il limite diventano WARNING, mai OK."""
    session = ScriptedSession(lambda *_: answer("non_verificabile", []))
    operations = [
        op(f"Pulire il supporto {n}").model_copy(update={"operation_number": str(n)})
        for n in range(1, 7)
    ]
    limited = SETTINGS.model_copy(update={"max_sessions": 4})
    results, errors = asyncio.run(check_operations(ctx(operations), session, limited, "s"))
    assert len(session.requests) == 4
    failed = [r for r in results if r.reason is Reason.ERRORE_TECNICO]
    assert len(results) == 6 and len(failed) == 2
    assert all(result.verdict is Verdict.WARNING for result in failed)
    assert any("numero massimo di sessioni" in error.message for error in errors)
    free = ScriptedSession(lambda *_: answer("non_verificabile", []))
    asyncio.run(check_operations(ctx(operations), free, SETTINGS, "s"))
    assert len(free.requests) == 12  # le sei, e la seconda prova di «il manuale non basta»
