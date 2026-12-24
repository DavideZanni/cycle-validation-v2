import json
from datetime import UTC, datetime
from pathlib import Path

from cycle_validation.checks.base import make_result
from cycle_validation.domain.check import (
    CheckName,
    CheckResult,
    Evidence,
    Reason,
    Target,
    Usage,
)
from cycle_validation.domain.cycle import Cycle, Operation, ProcessSheet, Source
from cycle_validation.domain.report import PipelineError, Report, RunMeta
from cycle_validation.report.builder import build_report, write_outputs
from cycle_validation.report.legacy_payload import (
    DR_STOP_LEAD,
    TECHNICAL_HINT,
    build_legacy_payload,
    feedback_text,
)
from cycle_validation.report.markdown_writer import render_markdown

CYCLE = Cycle(
    cycle_code="C-1",
    engine_model="GENX-1B",
    sources=[Source(manual="M1", task="T1", repair_code="R-01")],
    operations=[
        Operation(
            operation_number="0010",
            operation_description="Pulire",
            repair_code="R-01",
            machine_tag="TM-1",
            task_codes=["T1", "T2"],
            process_sheet=ProcessSheet(code="SP-1", edition="B"),
        ),
        Operation(operation_number="0020", operation_description="Rettificare"),
    ],
)
META = RunMeta(
    run_id="r1",
    started_at=datetime(2026, 11, 13, tzinfo=UTC),
    pdf_name="c.pdf",
    pdf_sha256="ab",
    profile="mos",
    knowledge_version="kb1",
    model="haiku",
    prompt_version="p1",
    tool_version="0.1.0",
)
EVIDENCE = Evidence(document_key="M1", version="Rev. 2", page=3, line=7, quote="testo")


def res(check: CheckName, target: Target, reason: Reason, why: str = "motivo") -> CheckResult:
    evidence = [EVIDENCE] if reason in (Reason.VERIFICATO, Reason.CONTRADDIZIONE) else []
    return make_result(
        check,
        target,
        reason,
        why,
        evidence=evidence,
        decided_by="agent" if evidence else "code",
        usage=Usage(cost_usd=0.5, sessions=1, input_tokens=10),
    )


def op(i: int) -> Target:
    return Target.operation(i, CYCLE.operations[i])


RESULTS = [
    res(CheckName.SOURCE, Target.source(0, CYCLE.sources[0]), Reason.VERIFICATO),
    res(CheckName.TASK_CODE, op(0), Reason.FONTE_ASSENTE, "T2 assente"),
    res(CheckName.MACHINE_TAG, op(0), Reason.MACCHINA_NON_ATTIVA, "TM-1 non attiva"),
    res(CheckName.PROCESS_SHEET, op(0), Reason.CAMPO_ASSENTE, "nessuna scheda"),
    res(CheckName.OPERATION_DESCRIPTION, op(0), Reason.VERIFICATO),
    res(CheckName.OPERATION_DESCRIPTION, op(1), Reason.CONTRADDIZIONE, "valore diverso"),
]


def report(errors: list[PipelineError] | None = None, blocked: bool = False) -> Report:
    return build_report(
        META,
        CYCLE,
        RESULTS,
        timings_ms={"ingest": 5, "total": 50},
        pipeline_errors=errors or [],
        blocked=blocked,
    )


def test_feedback_prefixes() -> None:
    ok = RESULTS[0]
    # MG163: l'OK dice dove ha trovato il dato
    assert feedback_text(ok) == "No errors found. Trovato in M1, pag. 3."
    assert feedback_text(RESULTS[2]) == "Error found: Macchina non attiva. TM-1 non attiva"
    assert feedback_text(RESULTS[1]) == (
        "Warning: [non controllabile] Non è nella conoscenza: controllo non possibile. T2 assente"
    )
    # campo assente: `N/A` esatto (grigio nel frontend, come nella v1)
    assert feedback_text(RESULTS[3]) == "N/A"
    excluded = res(CheckName.PROCESS_SHEET, op(0), Reason.NON_VERIFICATO_PER_PROFILO, "EJ200")
    assert feedback_text(excluded) == "N/A"  # MG164: scheda EJ200, N/A grigio
    blocked = res(CheckName.TASK_CODE, op(0), Reason.BLOCCATO_A_MONTE, "DR")
    assert feedback_text(blocked) == "N/A"
    assert feedback_text(None) == "N/A"


def test_report_counts_status_and_usage() -> None:
    built = report()
    assert built.counts.errato == 2
    assert built.status.value == "completo"
    assert built.usage.sessions == len(RESULTS)
    assert round(built.usage.cost_usd, 2) == 3.0
    assert report(blocked=True).status.value == "bloccato"
    assert report(errors=[PipelineError(stage="s", message="m")]).status.value == "parziale"


def test_payload_has_every_key() -> None:
    payload = build_legacy_payload(report())
    assert payload["cycleCode"] == "C-1"
    assert payload["engineModel"] == "GENX-1B"
    source = payload["sources"][0]
    assert set(source) >= {"repairCode", "manual", "task", "sourceFeedback"}
    assert source["sourceFeedback"] == "No errors found. Trovato in M1, pag. 3."
    first, second = payload["operations"]
    assert set(first) >= {
        "operationNumber",
        "repairCode",
        "operationDescription",
        "targaCResp",
        "taskCodeCited",
        "scheda",
        "operationFeedback",
        "targaCRespFeedback",
        "taskCodeFeedback",
        "schedaFeedback",
    }
    assert first["taskCodeCited"] == "T1, T2"
    assert first["scheda"]["code"] == "SP-1"
    assert first["targaCRespFeedback"].startswith("Error found:")
    assert second["scheda"] is None
    assert second["taskCodeCited"] is None
    assert second["targaCRespFeedback"] == "N/A"
    assert second["operationFeedback"].startswith("Error found:")
    assert payload["cycle_errors_count"] == 2
    assert payload["cycle_errors_count_perc"] == 2 / 5
    shown = [
        text
        for row in [*payload["sources"], *payload["operations"]]
        for name, text in row.items()
        if name.endswith("Feedback") and text.startswith("Warning")
    ]
    assert payload["cycle_warnings_count"] == len(shown)  # MG207: quelli che si vedono
    assert payload["profile"] == {"ingest": 5, "total": 50}
    assert payload["cycle_status"] == "completo"
    assert payload["_pipeline_errors"] == []


def test_payload_pipeline_errors_are_plain_sentences() -> None:
    errors = [
        PipelineError(stage="operation_description", target="0010", message="timeout"),
        PipelineError(
            stage="operation_description",
            target="0020",
            message="error dopo 3 tentativi: tempo massimo della validazione superato",
        ),
        PipelineError(stage="operation_description", target="0030", message="max_turns dopo 1"),
    ]
    payload = build_legacy_payload(report(errors))
    assert payload["_pipeline_errors"] == [
        f"Operazione 0010: timeout. {TECHNICAL_HINT}",
        f"Operazione 0020: il modello non ha risposto in tempo. {TECHNICAL_HINT}",
        f"Operazione 0030: il modello ha finito i passi. {TECHNICAL_HINT}",
    ]


def test_payload_many_pipeline_errors_fit_in_one_line() -> None:
    errors = [
        PipelineError(stage="operation_description", target=f"00{n}0", message="error dopo 3")
        for n in range(1, 6)
    ]
    (line,) = build_legacy_payload(report(errors))["_pipeline_errors"]
    assert line.startswith("Controllo non finito su 5 operazioni (op. 0010, 0020, 0030,")
    assert line.endswith(TECHNICAL_HINT)


def test_many_pipeline_errors_tell_their_real_cause() -> None:
    """Code review 4-12: la frase unica dice la causa vera, e niente «(op. )» vuoto."""
    errors = [
        PipelineError(stage="operation_description", target="", message="invalid_output dopo 2")
        for _ in range(4)
    ]
    (line,) = build_legacy_payload(report(errors))["_pipeline_errors"]
    assert line == (
        f"Controllo non finito 4 volte: la risposta del modello non si legge. {TECHNICAL_HINT}"
    )


def test_dr_stop_stays_visible_with_technical_errors() -> None:
    """Code review 4-12: il riquadro mostra 3 righe; la riga del DR fermo va per prima e i
    guasti tecnici stanno nelle righe che restano."""
    dr = make_result(CheckName.DR_RECOMMENDATION, Target.cycle(), Reason.DR_NON_APPLICABILE, "R")
    errors = [
        PipelineError(stage="operation_description", target=f"00{n}0", message="error dopo 3")
        for n in range(1, 4)
    ]
    built = build_report(
        META, CYCLE, [*RESULTS, dr], timings_ms={}, pipeline_errors=errors, blocked=True
    )
    first, second = build_legacy_payload(built)["_pipeline_errors"]
    assert first == f"{DR_STOP_LEAD} R"
    assert second.startswith("Controllo non finito su 3 operazioni")


def test_payload_adds_cycle_level_check_feedback_when_present() -> None:
    extra = [
        *RESULTS,
        res(CheckName.DR_RECOMMENDATION, Target.cycle(), Reason.DR_NON_APPLICABILE, "Reject"),
    ]
    built = build_report(META, CYCLE, extra, timings_ms={}, pipeline_errors=[], blocked=True)
    payload = build_legacy_payload(built)
    assert payload["drRecommendationFeedback"] == "Riparazione non prevista dal DR: Reject"


def test_dr_choice_is_info_and_not_an_error() -> None:
    """MG137: «Accept as is» o «Reject» è una scelta del DR: Info azzurro, niente «1 error»;
    nel report resta ERRATO."""
    dr = make_result(CheckName.DR_RECOMMENDATION, Target.cycle(), Reason.DR_NON_APPLICABILE, "R")
    built = build_report(META, CYCLE, [dr], timings_ms={}, pipeline_errors=[], blocked=True)
    payload = build_legacy_payload(built)
    assert built.counts.errato == 1
    assert payload["cycle_errors_count"] == 0
    assert payload["cycle_errors_count_perc"] == 0.0
    assert not payload["drRecommendationFeedback"].lower().startswith(("error", "warning"))


def test_payload_shows_the_dr_stop_in_the_pipeline_box() -> None:
    """MG135: come la v1, il ciclo fermato dal DR va anche nel riquadro «Pipeline issues»."""
    dr = make_result(CheckName.DR_RECOMMENDATION, Target.cycle(), Reason.DR_NON_APPLICABILE, "R")
    built = build_report(
        META, CYCLE, [*RESULTS, dr], timings_ms={}, pipeline_errors=[], blocked=True
    )
    (issue,) = build_legacy_payload(built)["_pipeline_errors"]
    assert issue == f"{DR_STOP_LEAD} R"


def _dr_payload(reason: Reason, key: str, serial: str | None = "SN-1") -> dict[str, object]:
    dr = make_result(
        CheckName.DR_RECOMMENDATION,
        Target.cycle(),
        reason,
        "motivo DR",
        evidence=[Evidence(document_key=key, quote="Repair")],
    )
    meta = META.model_copy(update={"selectors": {"serial_number": serial, "conditions": []}})
    built = build_report(
        meta, CYCLE, [*RESULTS, dr], timings_ms={}, pipeline_errors=[], blocked=False
    )
    return build_legacy_payload(built)


def test_dr_outcome_goes_in_the_source_that_cites_the_dr() -> None:
    """Il frontend non legge `drRecommendationFeedback`: l'esito DR va nella riga della fonte
    (colonna Type «DR Case» quando c'è `DRCase`)."""
    payload = _dr_payload(Reason.DR_NON_VERIFICATA, "m1")
    (source,) = payload["sources"]  # type: ignore[misc]
    assert source["DRCase"] == "M1" and source["serialNumber"] == "SN-1"
    assert source["sourceFeedback"] == "Warning: [non controllabile] DR non verificata. Motivo DR"


def test_dr_error_comes_first_and_keeps_the_source_warning() -> None:
    cycle_results = [
        res(CheckName.SOURCE, Target.source(0, CYCLE.sources[0]), Reason.FONTE_ASSENTE, "manca")
    ]
    dr = make_result(
        CheckName.DR_RECOMMENDATION,
        Target.cycle(),
        Reason.DR_NON_APPLICABILE,
        "Reject",
        evidence=[Evidence(document_key="M1")],
    )
    built = build_report(
        META, CYCLE, [*cycle_results, dr], timings_ms={}, pipeline_errors=[], blocked=True
    )
    (source,) = build_legacy_payload(built)["sources"]
    assert source["sourceFeedback"] == (
        "Riparazione non prevista dal DR: Reject"
        " | Warning: [non controllabile] Non è nella conoscenza: controllo non possibile. Manca"
    )


def test_dr_outcome_gets_its_own_row_when_no_source_cites_the_dr() -> None:
    payload = _dr_payload(Reason.DR_NESSUNA_CORRISPONDENZA, "DR-999")
    first, second = payload["sources"]  # type: ignore[misc]
    assert first["DRCase"] == "DR-999" and first["serialNumber"] == "SN-1"
    assert first["sourceFeedback"] == (
        "Error found: Nessuna recommendation DR per questo pezzo. Motivo DR"
    )
    assert "DRCase" not in second and second["sourceFeedback"].startswith("No errors found.")


def test_payload_sheet_has_the_tab_number_the_frontend_shows() -> None:
    first = build_legacy_payload(report())["operations"][0]
    assert first["scheda"]["tabNumber"] == "SP-1" and first["scheda"]["code"] == "SP-1"


def test_civil_sheet_task_is_the_code_after_sp_orig() -> None:
    """Come la v1 (C13): nei cicli civili `scheda.task` è il codice dopo «SP.ORIG.»."""
    cycle = CYCLE.model_copy(
        update={
            "operations": [
                Operation(
                    operation_number="0010",
                    process_sheet=ProcessSheet(code="16", sp_orig="70-11-22-333-444"),
                )
            ]
        }
    )
    built = report().model_copy(update={"cycle": cycle, "results": []})
    (operation,) = build_legacy_payload(built)["operations"]
    assert operation["scheda"]["task"] == "70-11-22-333-444"
    assert operation["scheda"]["class"] is None


def test_markdown_has_one_row_per_operation_and_a_column_per_check() -> None:
    text = render_markdown(report())
    assert "Operazione" in text
    header = next(line for line in text.splitlines() if line.startswith("| Operazione"))
    for column in ("Descrizione", "Task code", "Targa", "Scheda"):
        assert column in header
    rows = [
        line for line in text.splitlines() if line.startswith("| 0010") or line.startswith("| 0020")
    ]
    assert len(rows) == 2
    assert "M1" in text and "Rev. 2" in text and "p. 3" in text  # fonte citata nel dettaglio
    assert "kb1" in text


def test_write_outputs_and_report_json_roundtrip(tmp_path: Path) -> None:
    built = report()
    write_outputs(built, tmp_path)
    for name in ("cycle.json", "report.json", "report.md", "payload.json"):
        assert (tmp_path / name).is_file()
    again = Report.model_validate_json((tmp_path / "report.json").read_text(encoding="utf-8"))
    assert again == built
    payload = json.loads((tmp_path / "payload.json").read_text(encoding="utf-8"))
    assert payload["cycle_errors_count"] == 2


def test_ej200_payload_has_the_columns_of_the_results_table() -> None:
    """Op #, Description + RC, Targa C.Resp, Task Code, Scheda (codice + SP.ORIG.), 4 feedback."""
    from cycle_validation.domain.check import TargetKind, Verdict

    cycle = Cycle(
        engine_model="EJ200",
        repair_code="A3",
        operations=[
            Operation(
                operation_number="030",
                operation_description="LAVAGGIO DEL COMPONENTE SECONDO SCHEDA PROCESSO.",
                repair_code="A3",
                machine_tag="IM0294",
                process_sheet=ProcessSheet(code="PG 300", sp_orig="X1Y22300001Z999ZZ"),
            )
        ],
    )
    sheet = CheckResult(
        check=CheckName.PROCESS_SHEET,
        target=Target(kind=TargetKind.OPERATION, index=0, label="030"),
        verdict=Verdict.NON_APPLICABILE,
        reason=Reason.NON_VERIFICATO_PER_PROFILO,
        rationale="Schede EJ200 non verificate.",
    )
    built = report().model_copy(update={"cycle": cycle, "results": [sheet]})
    (operation,) = build_legacy_payload(built)["operations"]
    assert operation == {
        "operationNumber": "030",
        "repairCode": "A3",
        "operationDescription": "LAVAGGIO DEL COMPONENTE SECONDO SCHEDA PROCESSO.",
        "targaCResp": "IM0294",
        "taskCodeCited": None,
        "scheda": {
            "code": "PG 300",
            "sp_orig": "X1Y22300001Z999ZZ",
            "tabNumber": "PG 300",
            "task": "",
            "class": None,
        },
        "operationFeedback": "N/A",
        "targaCRespFeedback": "N/A",
        "taskCodeFeedback": "N/A",
        "schedaFeedback": "N/A",
    }


def test_payload_description_is_cut_but_the_report_keeps_it_whole() -> None:
    """Scelta dell'utente (3-12): nel frontend la descrizione si ferma a circa 150 caratteri;
    il ciclo del report (e quindi i controlli) ha sempre il testo intero."""
    italiano = "CONTROLLO VISIVO DELLA SUPERFICIE DI TENUTA PER GRAFFI E AMMACCATURE " * 2
    whole = f"{italiano.strip()} / VISUAL CHECK OF THE SEALING SURFACE FOR SCRATCHES AND DENTS"
    cycle = Cycle(
        repair_code="A3",
        operations=[Operation(operation_number="010", operation_description=whole)],
    )
    built = report().model_copy(update={"cycle": cycle, "results": []})
    (operation,) = build_legacy_payload(built)["operations"]
    assert operation["operationDescription"] == f"{italiano.strip()} …"
    assert built.cycle.operations[0].operation_description == whole


def test_warnings_are_split_in_two_kinds() -> None:
    """H15: «da guardare» (un dubbio vero) e «non controllabile» (il programma non ha potuto
    controllare). L'esito resta WARNING."""
    from cycle_validation.domain.check import WarningKind, warning_kind

    assert warning_kind(Reason.FONTE_ASSENTE) is WarningKind.NON_CONTROLLABILE
    assert warning_kind(Reason.EVIDENZA_NON_TROVATA) is WarningKind.NON_CONTROLLABILE
    assert warning_kind(Reason.GIUDIZIO_INSTABILE) is WarningKind.DA_GUARDARE
    assert warning_kind(Reason.SCHEDA_FORSE_MANCANTE) is WarningKind.DA_GUARDARE
    assert warning_kind(Reason.CONTRADDIZIONE) is None
    assert warning_kind(Reason.VERIFICATO) is None
    doubt = res(CheckName.TASK_CODE, op(0), Reason.GIUDIZIO_INSTABILE, "una volta sì")
    assert feedback_text(doubt) == (
        "Warning: [da guardare] Verifiche in disaccordo: controllare a mano. Una volta sì"
    )
    built = build_report(
        META, CYCLE, [*RESULTS, doubt], timings_ms={}, pipeline_errors=[], blocked=False
    )
    counts = built.counts
    assert (counts.warning, counts.warning_da_guardare, counts.warning_non_controllabili) == (
        2,
        1,
        1,
    )


# --- MG163-MG167: testi più utili nel frontend (10-12) -------------------------------------


def test_the_ok_says_where_at_most_two_documents() -> None:
    pages = [Evidence(document_key=f"M{n}", page=n) for n in (1, 2, 3)] + [
        Evidence(document_key="M1", page=1),  # la stessa pagina conta una volta
        Evidence(document_key="M9"),  # senza pagina non si scrive
    ]
    ok = make_result(CheckName.TASK_CODE, op(0), Reason.VERIFICATO, "ok", evidence=pages)
    assert feedback_text(ok) == "No errors found. Trovato in M1, pag. 1; M2, pag. 2 e altri."
    bare = make_result(CheckName.TASK_CODE, op(0), Reason.VERIFICATO, "ok")
    assert feedback_text(bare) == "No errors found."


def _payload_with(results: list[CheckResult], cycle: Cycle = CYCLE, **selectors: object) -> dict:  # type: ignore[type-arg]
    meta = META.model_copy(update={"selectors": selectors}) if selectors else META
    built = build_report(meta, cycle, results, timings_ms={}, pipeline_errors=[], blocked=False)
    return build_legacy_payload(built)


def test_the_same_long_warning_is_written_once_per_column() -> None:
    cycle = CYCLE.model_copy(
        update={
            "operations": [
                Operation(operation_number=f"0{n}0", operation_description="Pulire")
                for n in (1, 2, 3)
            ]
        }
    )
    down = "Redshift non raggiungibile"
    results = [
        make_result(
            CheckName.MACHINE_TAG, Target.operation(i, operation), Reason.ERRORE_TECNICO, down
        )
        for i, operation in enumerate(cycle.operations)
    ]
    first, second, third = (
        row["targaCRespFeedback"] for row in _payload_with(results, cycle)["operations"]
    )
    assert first.startswith("Warning: [non controllabile] Elenco delle macchine attive")
    assert second == third == "Warning: [non controllabile] Come l'operazione 010."


def test_a_short_or_different_warning_is_not_shortened() -> None:
    results = [
        res(CheckName.TASK_CODE, op(0), Reason.FONTE_ASSENTE, "T2 assente"),
        res(CheckName.TASK_CODE, op(1), Reason.FONTE_ASSENTE, "T3 assente"),
    ]
    first, second = (row["taskCodeFeedback"] for row in _payload_with(results)["operations"])
    assert "T2" in first and "T3" in second


def test_the_dr_row_shows_the_cited_dr_number_and_where_the_serial_comes_from() -> None:
    number = "9100" + "0001"
    cycle = CYCLE.model_copy(
        update={
            "sources": [],
            "operations": [
                Operation(
                    operation_number="005", operation_description=f"SECONDO D.R. CASE #{number}."
                )
            ],
        }
    )
    dr = make_result(CheckName.DR_RECOMMENDATION, Target.cycle(), Reason.DR_NON_VERIFICATA, "x")
    (row,) = _payload_with([dr], cycle)["sources"]
    assert row["DRCase"] == number
    found = make_result(
        CheckName.DR_RECOMMENDATION,
        Target.cycle(),
        Reason.VERIFICATO,
        "Repair",
        evidence=[Evidence(document_key=number, quote="Repair")],
    )
    for source, said in (("stampa", "preso dalla stampa"), ("numero del DR", "preso dal DR")):
        (row,) = _payload_with([found], cycle, serial_number="AAAA1CCC", serial_source=source)[
            "sources"
        ]
        assert row["sourceFeedback"].startswith("No errors found.")
        assert f"Serial AAAA1CCC {said}" in row["sourceFeedback"]
    (row,) = _payload_with([found], cycle, serial_number="AAAA1CCC", serial_source="frontend")[
        "sources"
    ]
    assert "Serial" not in row["sourceFeedback"]
