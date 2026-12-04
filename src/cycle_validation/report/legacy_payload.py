"""Payload nel formato che il frontend riceve oggi: feedback a prefisso, stessi nomi di campo.

Come il frontend legge i testi (risposta di Copilot sul codice del frontend, 22-11-2026):

- bollino: `N/A` grigio se il testo è vuoto o è esattamente `N/A`; `Error`, `Warning`, `OK` se
  comincia con `error`, `warning`, `no error`; `Info` azzurro per ogni altro testo;
- «Completed with Errors» se `cycle_errors_count > 0` o `_pipeline_errors` non è vuoto;
  «Validation Passed» se tutti e due sono vuoti;
- non legge `drRecommendationFeedback` né `cycle_status`: l'esito DR va in una riga di
  `sources` (colonna *Type* «DR Case» quando la riga ha `DRCase`);
- della scheda mostra `tabNumber`, `task`, `class` (come li riempie la v1: `_scheda`);
- riquadro «Pipeline issues» (risposta di Copilot, 4-12-2026): di ogni elemento mostra il
  testo, o di un oggetto solo `message`; al massimo 3 righe, poi «+N more — see raw JSON».
"""

from typing import Any

from cycle_validation.domain.check import (
    MANUAL_CHECK,
    CheckName,
    CheckResult,
    Reason,
    TargetKind,
    Verdict,
    WarningKind,
    shown_kind,
)
from cycle_validation.domain.cycle import Source
from cycle_validation.domain.report import PipelineError, Report
from cycle_validation.report.messages import detail, fit, message, short_description
from cycle_validation.text import normalize_code

# Esiti che la v1 mostra come `N/A` grigio senza testo: il campo non c'è, oppure il controllo
# non è partito perché il DR ha fermato il ciclo (il motivo sta nella riga DR delle fonti).
# Gli altri N/A tengono il motivo e il frontend li mostra come `Info`, come fa la v1 con
# «N/A, non verificato per EJ200».
_PLAIN_NA = (Reason.CAMPO_ASSENTE, Reason.BLOCCATO_A_MONTE)

# Esiti DR che fermano il ciclo e il testo che li annuncia nel riquadro in alto (MG135)
_DR_STOPS = (Reason.DR_NON_APPLICABILE, Reason.DR_NESSUNA_CORRISPONDENZA)
DR_STOP_LEAD = "Validazione fermata dal DR: le operazioni non si controllano."

# MG139: i guasti tecnici nel riquadro in alto come frasi, con il numero dell'operazione (il
# frontend di un oggetto mostra solo `message`, e al massimo 3 righe). Il motivo viene dalla
# prima parola di `message` (lo stato della sessione); `target` non ha testo del ciclo.
_TECHNICAL_CAUSES = {
    "error": "il modello non ha risposto",
    "max_turns": "il modello ha finito i passi",
    "invalid_output": "la risposta del modello non si legge",
}
TECHNICAL_HINT = "Rifare la validazione o guardare a mano."
_BOX_LINES = 3


def _technical_cause(error: PipelineError) -> str:
    status = error.message.split(" ", 1)[0]
    cause = _TECHNICAL_CAUSES.get(status, error.message)
    if status == "error" and "tempo" in error.message:
        cause += " in tempo"
    return cause


def technical_lines(errors: list[PipelineError], room: int = _BOX_LINES) -> list[str]:
    """I guasti tecnici per il riquadro «Pipeline issues»: una frase per operazione, o una
    sola frase con tutte le operazioni se sono più delle righe libere nel riquadro (`room`)."""
    if len(errors) <= room:
        return [
            f"{f'Operazione {error.target}' if error.target else 'Validazione'}: "
            f"{_technical_cause(error)}. {TECHNICAL_HINT}"
            for error in errors
        ]
    causes = {_technical_cause(error) for error in errors}
    cause = causes.pop() if len(causes) == 1 else "guasti tecnici diversi"
    targets = [error.target for error in errors if error.target]
    if len(targets) == len(errors):
        lead = f"Controllo non finito su {len(errors)} operazioni (op. {', '.join(targets)})"
    else:
        lead = f"Controllo non finito {len(errors)} volte"
    return [f"{lead}: {cause}. {TECHNICAL_HINT}"]


# MG137: il DR che dice «Accept as is» o «Reject» è una scelta, non un errore del ciclo: nel
# frontend è un testo senza prefisso (Info azzurro) e non conta negli errori. Nel report resta
# ERRATO, come nella v1.
DR_CHOICE_LEAD = "Riparazione non prevista dal DR:"

# Dal più grave al meno grave, per scegliere quale testo mostrare per primo in una cella.
_SEVERITY = {Verdict.ERRATO: 0, Verdict.WARNING: 1, Verdict.CORRETTO: 2, Verdict.NON_APPLICABILE: 3}


def _dr_choice(result: CheckResult | None) -> bool:
    """Il DR ha deciso che il pezzo non si ripara («Accept as is» o «Reject»)."""
    return (
        result is not None
        and result.check is CheckName.DR_RECOMMENDATION
        and result.verdict is Verdict.ERRATO
        and result.reason is Reason.DR_NON_APPLICABILE
    )


def feedback_text(result: CheckResult | None) -> str:
    """Traduce un esito tipizzato nelle stringhe a prefisso del sistema attuale, con il
    messaggio corto (`messages.message`): il testo intero resta nel report."""
    if result is None or result.reason in _PLAIN_NA:
        return "N/A"
    if _dr_choice(result):
        return f"{DR_CHOICE_LEAD} {detail(result)}"
    match result.verdict:
        case Verdict.CORRETTO:
            # MG101: l'OK con i dettagli che il manuale non nomina
            note = result.rationale.partition(MANUAL_CHECK)[2]
            return f"No errors found. {MANUAL_CHECK}{fit(note)}" if note else "No errors found."
        case Verdict.ERRATO:
            return f"Error found: {message(result)}"
        case Verdict.WARNING:
            # H15: «Warning:» resta all'inizio, come lo legge il frontend; il tipo subito dopo
            # MG99: il fuori tema non accettato è un dubbio da guardare, non un manuale che manca;
            # MG91: anche la fonte EJ200 a un carattere da un codice del catalogo
            if shown_kind(result) is WarningKind.NON_CONTROLLABILE:
                return f"Warning: [non controllabile] {message(result)}"
            return f"Warning: [da guardare] {message(result)}"
        case Verdict.NON_APPLICABILE:
            return f"N/A - {message(result)}"


def _merged(first: CheckResult, second: CheckResult | None) -> str:
    """Testo del più grave dei due; l'altro si aggiunge se dice qualcosa da guardare."""
    if second is not None and _SEVERITY[second.verdict] < _SEVERITY[first.verdict]:
        first, second = second, first
    text = feedback_text(first)
    if (
        second is not None
        and second.verdict in (Verdict.ERRATO, Verdict.WARNING)
        and second.reason not in _PLAIN_NA
    ):
        text += f" | {feedback_text(second)}"
    return text


def _index(report: Report) -> dict[tuple[CheckName, TargetKind, int | None], CheckResult]:
    return {(item.check, item.target.kind, item.target.index): item for item in report.results}


def _dr_source_index(sources: list[Source], dr: CheckResult) -> int | None:
    """La fonte del ciclo che cita il DR della recommendation, se c'è."""
    keys = {normalize_code(item.document_key) for item in dr.evidence if item.document_key}
    for index, source in enumerate(sources):
        manual = normalize_code(source.manual)
        if any(key and (key == manual or key in manual) for key in keys):
            return index
    return None


def _scheda(operation_sheet: Any, ej200: bool) -> dict[str, Any] | None:
    """La scheda con i campi che il frontend mostra, riempiti come nella v1 (risposta di
    Copilot C13): `tabNumber` è il codice; `task` è il codice dopo «SP.ORIG.» della riga
    SCHEDA nei cicli civili, vuoto negli EJ200 (lì è un task code dell'operazione); `class`
    è la lettera dopo quel codice (MG133), vuota se non c'è."""
    if operation_sheet is None:
        return None
    sheet: dict[str, Any] = operation_sheet.model_dump(exclude_none=True)
    sheet.setdefault("tabNumber", sheet.get("code"))
    sheet.setdefault("task", None if ej200 else sheet.get("sp_orig"))
    sheet.setdefault("class", None)
    return sheet


def build_legacy_payload(report: Report) -> dict[str, Any]:
    """Il JSON per il frontend, nel formato della v1: una riga per operazione."""
    found = _index(report)
    cycle = report.cycle

    def result(check: CheckName, kind: TargetKind, index: int | None) -> CheckResult | None:
        return found.get((check, kind, index))

    def feedback(check: CheckName, kind: TargetKind, index: int | None) -> str:
        return feedback_text(result(check, kind, index))

    sources: list[dict[str, Any]] = [
        {
            "repairCode": source.repair_code,
            "manual": source.manual,
            "task": source.task,
            "section": source.section,
            "sourceFeedback": feedback(CheckName.SOURCE, TargetKind.SOURCE, index),
        }
        for index, source in enumerate(cycle.sources)
    ]
    dr = result(CheckName.DR_RECOMMENDATION, TargetKind.CYCLE, None)
    if dr is not None:
        serial = report.meta.selectors.get("serial_number")
        at = _dr_source_index(cycle.sources, dr)
        if at is None:
            reference = next((item.document_key for item in dr.evidence), None) or "DR"
            sources.insert(
                0,
                {
                    "repairCode": cycle.repair_code,
                    "DRCase": reference,
                    "manual": reference,
                    "serialNumber": serial,
                    "task": None,
                    "section": None,
                    "sourceFeedback": feedback_text(dr),
                },
            )
        else:
            row = sources[at]
            row["DRCase"] = row["manual"]
            row["serialNumber"] = serial
            row["sourceFeedback"] = _merged(dr, result(CheckName.SOURCE, TargetKind.SOURCE, at))

    ej200 = "EJ200" in normalize_code(cycle.engine_model or "")
    operations: list[dict[str, Any]] = []
    for index, operation in enumerate(cycle.operations):
        kind = TargetKind.OPERATION
        operations.append(
            {
                "operationNumber": operation.operation_number,
                "repairCode": operation.repair_code,
                "operationDescription": short_description(operation.operation_description),
                "targaCResp": operation.machine_tag,
                "taskCodeCited": ", ".join(operation.task_codes) or None,
                "scheda": _scheda(operation.process_sheet, ej200),
                "operationFeedback": feedback(CheckName.OPERATION_DESCRIPTION, kind, index),
                "targaCRespFeedback": feedback(CheckName.MACHINE_TAG, kind, index),
                "taskCodeFeedback": feedback(CheckName.TASK_CODE, kind, index),
                "schedaFeedback": feedback(CheckName.PROCESS_SHEET, kind, index),
            }
        )
    errors = report.counts.errato - (1 if _dr_choice(dr) else 0)
    applicable = report.counts.total - report.counts.non_applicabile
    payload: dict[str, Any] = {
        "cycleCode": cycle.cycle_code,
        "cycleDescription": cycle.cycle_description,
        "engineModel": cycle.engine_model,
        "operationType": cycle.operation_type,
        "repairCode": cycle.repair_code,
        "sources": sources,
        "operations": operations,
        "cycle_errors_count": errors,
        "cycle_errors_count_perc": errors / applicable if applicable else 0.0,
        "profile": dict(report.timings_ms),
        "cycle_status": report.status.value,
    }
    box: list[str] = []
    if dr is not None:
        payload["drRecommendationFeedback"] = feedback_text(dr)
        if dr.verdict is Verdict.ERRATO and dr.reason in _DR_STOPS:
            # MG135: come la v1, il ciclo fermato dal DR si vede anche nel riquadro
            # «Pipeline issues» in alto (un testo, come quello della v1); MG137: con un testo
            # neutro. Il riquadro resta perché senza la testata direbbe «Validation Passed».
            # Va per prima: il riquadro mostra solo le prime righe.
            told = detail(dr) if _dr_choice(dr) else message(dr)
            box.append(f"{DR_STOP_LEAD} {told}")
    box += technical_lines(report.pipeline_errors, _BOX_LINES - len(box))
    payload["_pipeline_errors"] = box
    return payload
