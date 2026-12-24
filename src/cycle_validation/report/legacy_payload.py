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

import re
from typing import Any

from cycle_validation.checks.dr_recommendation import cycle_dr_numbers
from cycle_validation.checks.task_code import dashed_like_others, written_like_the_document
from cycle_validation.checks.technical_sheet import HEADER_OK, HOPS
from cycle_validation.domain.check import (
    COMPUTED,
    FOLLOWED,
    FROM_FIGURE,
    IN_BOTH,
    IN_MODULE,
    IN_SHEET,
    MANUAL_CHECK,
    MARKING_ASKED,
    MARKING_CODES,
    MODEL_NOTE,
    SD_LEAD,
    CheckName,
    CheckResult,
    Reason,
    TargetKind,
    Verdict,
    WarningKind,
    shown_kind,
)
from cycle_validation.domain.cycle import Cycle, Source
from cycle_validation.domain.report import NOTE_STAGES, PipelineError, Report
from cycle_validation.report.messages import (
    MACHINE_WITHOUT_DATA,
    detail,
    manual_note,
    message,
    short_description,
)
from cycle_validation.resolve.dr import SERIAL_FROM_DR, SERIAL_FROM_PRINT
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
    sola frase con tutte le operazioni se sono più delle righe libere nel riquadro (`room`).
    Le note sui documenti (MG260) e sui cartellini caricati vanno prima, come sono."""
    notes = [e.message for stage in NOTE_STAGES for e in errors if e.stage == stage][:room]
    errors = [error for error in errors if error.stage not in NOTE_STAGES]
    room -= len(notes)
    if not errors:
        return notes
    if room <= 0:
        return notes
    return notes + _technical(errors, room)


def _technical(errors: list[PipelineError], room: int) -> list[str]:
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


# MG163: nell'OK, dove si è trovato il dato (al massimo due documenti)
_WHERE_MAX = 2


def where_found(result: CheckResult, *, headings: bool = False) -> str:
    """MG163: «Trovato in <documento>, pag. N.» dalle prove con la pagina, o vuoto. MG191: con
    `headings` (cicli EJ200) il titolo del paragrafo, se il documento ne ha («pag. 4,
    «2.1 Raccordatura»») e il passo numerato (MG210): nei civili il punto lo dice già il task."""
    places = list(
        dict.fromkeys(
            f"{item.document_key}, pag. {item.page}"
            + (f", «{item.heading}»" if headings and item.heading else "")
            + (f", passo {item.step}" if headings and item.step else "")
            for item in result.evidence
            if item.document_key and item.page is not None
        )
    )
    if not places:
        return ""
    more = " e altri" if len(places) > _WHERE_MAX else ""
    return f"Trovato in {'; '.join(places[:_WHERE_MAX])}{more}."


def _where_to_look(result: CheckResult, text: str, *, headings: bool) -> str:
    """MG259 (1.4): nel Warning sulla descrizione, il primo punto del manuale letto, con la pagina
    (e nei cicli EJ200 il paragrafo e il passo), se il testo della cella non dice già una pagina."""
    first = next((item for item in result.evidence if item.page is not None), None)
    if (
        first is None
        or result.check is not CheckName.OPERATION_DESCRIPTION
        or "pag. " in text
        or result.rationale.startswith(SD_LEAD)
    ):
        return ""
    alone = result.model_copy(update={"evidence": (first,)})
    return f" {where_found(alone, headings=headings).replace('Trovato in', 'Da guardare in', 1)}"


def _introduces_the_cycle(cycle: Cycle, index: int | None) -> bool:
    """MG199: la prima riga di un ciclo EJ200 («riparazione secondo …»), senza targa, codici né
    scheda: presenta il ciclo, i suoi numeri si controllano nelle operazioni dopo."""
    if index != 0:
        return False
    first = cycle.operations[0]
    return not (first.machine_tag or first.task_codes or first.process_sheet)


LIMITS_IN_CODES = (
    "I suoi codici (colonna Task Code) non sono nei documenti citati: i limiti possono stare lì."
)


def _limits_in_other_codes(operation: CheckResult | None, codes: CheckResult | None) -> bool:
    """MG200: «il manuale non basta» di un'operazione EJ200 con i codici in un documento che il
    ciclo non cita (la marcatura): è lì che si guarda."""
    return (
        operation is not None
        and codes is not None
        and operation.reason in (Reason.EVIDENZA_NON_TROVATA, Reason.DETTAGLIO_NON_TROVATO)
        and codes.reason is Reason.CODICE_IN_ALTRO_DOCUMENTO
    )


# MG209: un conto del manuale; MG257: scritto nel DT; MG261: nel data module; MG217: in un disegno
_FOUND_ELSEWHERE = (COMPUTED, IN_SHEET, IN_MODULE, IN_BOTH, FROM_FIGURE)


def feedback_text(
    result: CheckResult | None, *, headings: bool = False, with_note: bool = True
) -> str:
    """Traduce un esito tipizzato nelle stringhe a prefisso del sistema attuale, con il
    messaggio corto (`messages.message`): il testo intero resta nel report. `headings`: nei
    cicli EJ200 «Trovato in» dice anche il paragrafo (MG191). `with_note`: nell'OK la nota
    «Da guardare a mano»."""
    if result is None or result.reason in _PLAIN_NA:
        return "N/A"
    if (
        result.reason is Reason.NON_VERIFICATO_PER_PROFILO
        and result.check is CheckName.PROCESS_SHEET
    ):
        return "N/A"  # MG164: EJ200, le schede non si controllano: N/A grigio, senza testo
    if _dr_choice(result):
        return f"{DR_CHOICE_LEAD} {detail(result)}"
    match result.verdict:
        case Verdict.CORRETTO:
            return " ".join(["No errors found.", *_ok_parts(result, headings, with_note)])
        case Verdict.ERRATO:
            return f"Error found: {message(result, steps=headings)}"
        case Verdict.WARNING:
            return _warning_text(result, headings)
        case Verdict.NON_APPLICABILE:
            return f"N/A - {message(result)}"


def _ok_parts(result: CheckResult, headings: bool, with_note: bool) -> list[str]:
    """Quello che un OK dice dopo «No errors found.»: dove si è trovato il dato (MG163) e i
    dettagli che il manuale non nomina (MG101)."""
    if result.rationale.startswith(MARKING_ASKED):  # MG232
        return [result.rationale.partition(MARKING_CODES)[0]]
    if result.rationale.startswith(HEADER_OK):  # MG233: il DT di una riparazione
        return [result.rationale]
    parts: list[str] = []
    if result.check is CheckName.TECHNICAL_SHEET:
        # lavaggio: cosa si è controllato, e le note del DT (MG234)
        parts.append(result.rationale.partition(HOPS)[0].strip())
    if where := where_found(result, headings=headings):
        parts.append(where)
    hops = result.rationale.partition(FOLLOWED)[2]
    if hops and result.check is CheckName.TASK_CODE:
        parts.append(f"{FOLLOWED.strip()} {hops}")  # MG258
    if with_note:
        unchecked = result.rationale.partition(MANUAL_CHECK)[2].partition(MODEL_NOTE)[0]
        if note := manual_note(unchecked):
            parts.append(f"{MANUAL_CHECK}{note}")  # MG195: solo numeri e limiti
        found = result.rationale.partition(MODEL_NOTE)[0]
        for lead in _FOUND_ELSEWHERE:
            if said := found.partition(lead)[2]:
                for other in _FOUND_ELSEWHERE:
                    said = said.partition(f" {other}")[0]
                parts.append(f"{lead}{said}")
    return parts


def _warning_text(result: CheckResult, headings: bool) -> str:
    """H15: «Warning:» resta all'inizio, come lo legge il frontend; il tipo subito dopo. MG99: il
    fuori tema non accettato è un dubbio da guardare, non un manuale che manca; MG91: anche la
    fonte EJ200 a un carattere da un codice del catalogo."""
    if shown_kind(result) is WarningKind.NON_CONTROLLABILE:
        text = f"Warning: [non controllabile] {message(result)}"
        return text + _where_to_look(result, text, headings=headings)
    text = f"Warning: [da guardare] {message(result)}"
    if result.reason is Reason.DETTAGLIO_NON_TROVATO:
        # MG206: il resto della descrizione è stato trovato, e dove
        where = where_found(result, headings=headings)
        return text + (f" Il resto: {where[0].lower()}{where[1:]}" if where else "")
    return text + _where_to_look(result, text, headings=headings)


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


def _dr_source_index(sources: list[Source], dr: CheckResult) -> int | None:
    """La fonte del ciclo che cita il DR della recommendation, se c'è."""
    keys = {normalize_code(item.document_key) for item in dr.evidence if item.document_key}
    for index, source in enumerate(sources):
        manual = normalize_code(source.manual)
        if any(key and (key == manual or key in manual) for key in keys):
            return index
    return None


# Tipi che non si scrivono: la procedura del DR ha già «DR Case» nella colonna Type
_KIND_NOT_SHOWN = frozenset({"DR_PROC"})


# MG208 (chiesto dall'utente il 22-12): il tipo per esteso, anche se il codice comincia con la sigla
_KIND_NAMES = {
    "EF": "Repair Instruction (RI)",
    "RI": "Repair Instruction (RI)",
    "RN": "Repair Note (RN)",
    "OEM": "Manuale OEM",
    "DM": "Data Module",
}


def with_kind(manual: str, kind: str | None) -> str:
    """MG185: «RDR · codice» nella colonna Reference (il frontend scrive sempre «Manual» nella
    colonna Type e non si può cambiare). Senza sigla, o se il codice comincia già con lei, il
    codice com'è. MG208: RI, RN, manuale OEM e data module con il nome per esteso."""
    if kind in _KIND_NAMES:
        return f"{_KIND_NAMES[kind]} · {manual}"
    if not kind or kind in _KIND_NOT_SHOWN or normalize_code(manual).startswith(kind):
        return manual
    return f"{kind} · {manual}"


def _scheda(operation_sheet: Any, ej200: bool) -> dict[str, Any] | None:
    """La scheda con i campi che il frontend mostra, riempiti come nella v1 (risposta di
    Copilot C13): `tabNumber` è il codice; `task` è il codice dopo «SP.ORIG.» della riga
    SCHEDA nei cicli civili, vuoto negli EJ200 (lì è un task code dell'operazione); `class`
    è la lettera dopo quel codice (MG133), vuota se non c'è. `task` mancante è `""`, non
    null: con null il frontend scrive «–» sotto il codice, con `""` niente (risposta di Copilot
    del 21-12, `SchedaCell`)."""
    if operation_sheet is None:
        return None
    sheet: dict[str, Any] = operation_sheet.model_dump(exclude_none=True)
    sheet.setdefault("tabNumber", sheet.get("code"))
    sheet.setdefault("task", "" if ej200 else sheet.get("sp_orig") or "")
    sheet.setdefault("class", None)
    return sheet


def _serial_note(serial: object, source: object) -> str:
    """MG166: da dove viene il serial, se non l'ha scritto l'utente."""
    if not serial:
        return ""
    if source == SERIAL_FROM_PRINT:
        return f" Serial {serial} preso dalla stampa (S/N)."
    if source == SERIAL_FROM_DR:
        return f" Serial {serial} preso dal DR citato (un solo pezzo)."
    return ""


# MG167: le colonne delle operazioni e il prefisso del Warning, che resta per il bollino
_OPERATION_FEEDBACK = (
    "operationFeedback",
    "targaCRespFeedback",
    "taskCodeFeedback",
    "schedaFeedback",
)
_WARNING_PREFIX = re.compile(r"^Warning: \[[^\]]+\]")
_REPEAT_MIN = 60


def _shorten_repeats(operations: list[dict[str, Any]]) -> None:
    """MG167: lo stesso Warning lungo nella stessa colonna (macchine non raggiungibili,
    manuale non caricato) si scrive intero la prima volta; dopo «Come l'operazione 010.»."""
    for key in _OPERATION_FEEDBACK:
        first: dict[str, str] = {}
        for index, row in enumerate(operations):
            text = row[key]
            prefix = _WARNING_PREFIX.match(text)
            if prefix is None or len(text) < _REPEAT_MIN:
                continue
            if MACHINE_WITHOUT_DATA in text:
                continue  # MG212: macchine diverse, ognuna con il suo motivo per intero
            if text in first:
                row[key] = f"{prefix.group(0)} Come l'operazione {first[text]}."
            else:
                first[text] = row["operationNumber"] or str(index + 1)


class _Answers:
    """Gli esiti di un report letti per controllo e per riga."""

    def __init__(self, report: Report) -> None:
        self._found = {(r.check, r.target.kind, r.target.index): r for r in report.results}
        self._cycle = report.cycle
        self.ej200 = "EJ200" in normalize_code(report.cycle.engine_model or "")

    def result(
        self, check: CheckName, kind: TargetKind, index: int | None = None
    ) -> CheckResult | None:
        """L'esito di una cella, se c'è."""
        return self._found.get((check, kind, index))

    def text(self, check: CheckName, kind: TargetKind, index: int) -> str:
        """Il testo di una cella, come lo legge il frontend."""
        first = kind is TargetKind.OPERATION and _introduces_the_cycle(self._cycle, index)
        result = self.result(check, kind, index)
        text = feedback_text(result, headings=self.ej200, with_note=not (self.ej200 and first))
        if check is CheckName.OPERATION_DESCRIPTION and _limits_in_other_codes(
            result, self.result(CheckName.TASK_CODE, kind, index)
        ):
            text += f" {LIMITS_IN_CODES}"
        return text


def _source_rows(report: Report, answers: _Answers, dr: CheckResult | None) -> list[dict[str, Any]]:
    """Le righe delle fonti. L'esito del DR va sulla fonte che lo cita, se c'è, se no su una riga
    in più, la prima."""
    cycle, kinds = report.cycle, report.meta.source_kinds
    rows: list[dict[str, Any]] = [
        {
            "repairCode": source.repair_code,
            "manual": with_kind(source.manual, kinds[index] if index < len(kinds) else None),
            "task": source.task,
            "section": source.section,
            "sourceFeedback": answers.text(CheckName.SOURCE, TargetKind.SOURCE, index),
        }
        for index, source in enumerate(cycle.sources)
    ]
    if dr is None:
        return rows
    serial = report.meta.selectors.get("serial_number")
    serial_note = _serial_note(serial, report.meta.selectors.get("serial_source"))
    at = _dr_source_index(cycle.sources, dr)
    if at is not None:
        row = rows[at]
        # la riga del DR ha già «DR Case» nella colonna Type: il codice senza sigla
        row["DRCase"] = row["manual"] = cycle.sources[at].manual
        row["serialNumber"] = serial
        source = answers.result(CheckName.SOURCE, TargetKind.SOURCE, at)
        row["sourceFeedback"] = _merged(dr, source) + serial_note
        return rows
    # MG166: senza recommendation, il numero del DR citato dalla stampa invece di «DR»
    reference = next((item.document_key for item in dr.evidence), None) or next(
        iter(cycle_dr_numbers(cycle)), "DR"
    )
    first = {
        "repairCode": cycle.repair_code,
        "DRCase": reference,
        "manual": reference,
        "serialNumber": serial,
        "task": None,
        "section": None,
        "sourceFeedback": feedback_text(dr) + serial_note,
    }
    return [first, *rows]


# Il file era dell'altro tipo civile e si è continuato con quello giusto: tipo scelto → testo.
# Senza prefisso: nel frontend è una riga Info, non un errore del ciclo.
_KIND_CHANGED = {
    "dr": "Avevi scelto DR, ma la stampa è di un ciclo MOS: controllata come MOS, senza il controllo "
    "del DR. Serial number e condition non servono.",
    "mos": "Avevi scelto MOS, ma la stampa è di un ciclo DR: controllata come DR, con il serial number "
    "della stampa se c'è. Per indicare serial number e condition ricaricala scegliendo DR.",
}


def _kind_rows(report: Report) -> list[dict[str, Any]]:
    """La riga che dice che il tipo scelto non era quello della stampa, prima delle fonti."""
    text = _KIND_CHANGED.get(report.meta.chosen_profile or "")
    if text is None:
        return []
    row = dict.fromkeys(("repairCode", "manual", "task", "section"))
    return [{**row, "manual": "Tipo di ciclo", "sourceFeedback": text}]


def _codes_shown(cycle: Cycle, answers: _Answers) -> list[list[str]]:
    """I codici di ogni operazione come si mostrano. EJ200: come li scrive il documento, per
    ritrovarli copiandoli (MG187); quelli non trovati con i trattini dei trovati che hanno la
    stessa forma (MG188)."""
    if not answers.ej200:
        return [list(operation.task_codes) for operation in cycle.operations]
    shown: list[list[str]] = []
    for index, operation in enumerate(cycle.operations):
        checked = answers.result(CheckName.TASK_CODE, TargetKind.OPERATION, index)
        evidence = checked.evidence if checked is not None else ()
        shown.append([written_like_the_document(code, evidence) for code in operation.task_codes])
    written = [code for codes in shown for code in codes]
    return [[dashed_like_others(code, written) for code in codes] for codes in shown]


def _operation_rows(report: Report, answers: _Answers) -> list[dict[str, Any]]:
    """Le righe delle operazioni; `technicalDetail` (la colonna «Dettaglio tecnico (DT)») solo se
    il report ha quel controllo (MG233)."""
    kind = TargetKind.OPERATION
    with_sheets = any(item.check is CheckName.TECHNICAL_SHEET for item in report.results)
    rows: list[dict[str, Any]] = []
    codes = _codes_shown(report.cycle, answers)
    for index, operation in enumerate(report.cycle.operations):
        row = {
            "operationNumber": operation.operation_number,
            "repairCode": operation.repair_code,
            "operationDescription": short_description(operation.operation_description),
            "targaCResp": operation.machine_tag,
            "taskCodeCited": ", ".join(codes[index]) or None,
            "scheda": _scheda(operation.process_sheet, answers.ej200),
            "operationFeedback": answers.text(CheckName.OPERATION_DESCRIPTION, kind, index),
            "targaCRespFeedback": answers.text(CheckName.MACHINE_TAG, kind, index),
            "taskCodeFeedback": answers.text(CheckName.TASK_CODE, kind, index),
            "schedaFeedback": answers.text(CheckName.PROCESS_SHEET, kind, index),
        }
        if with_sheets:
            row["technicalDetail"] = answers.text(CheckName.TECHNICAL_SHEET, kind, index)
        rows.append(row)
    _shorten_repeats(rows)
    return rows


def _pipeline_box(report: Report, dr: CheckResult | None) -> list[str]:
    """Il riquadro «Pipeline issues». MG135: come la v1, il ciclo fermato dal DR si vede anche qui
    (MG137: con un testo neutro), se no la testata direbbe «Validation Passed». Va per prima: il
    riquadro mostra solo le prime righe."""
    box: list[str] = []
    if dr is not None and dr.verdict is Verdict.ERRATO and dr.reason in _DR_STOPS:
        box.append(f"{DR_STOP_LEAD} {detail(dr) if _dr_choice(dr) else message(dr)}")
    return box + technical_lines(report.pipeline_errors, _BOX_LINES - len(box))


def build_legacy_payload(report: Report) -> dict[str, Any]:
    """Il JSON per il frontend, nel formato della v1: una riga per operazione."""
    cycle = report.cycle
    answers = _Answers(report)
    dr = answers.result(CheckName.DR_RECOMMENDATION, TargetKind.CYCLE)
    sources = [*_kind_rows(report), *_source_rows(report, answers, dr)]
    operations = _operation_rows(report, answers)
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
        # MG207: per la testata «Completed with Warnings» del frontend
        "cycle_warnings_count": sum(
            str(text).startswith("Warning")
            for row in [*sources, *operations]
            for name, text in row.items()
            if name.endswith("Feedback")
        ),
        "cycle_errors_count_perc": errors / applicable if applicable else 0.0,
        "profile": dict(report.timings_ms),
        "cycle_status": report.status.value,
    }
    if dr is not None:
        payload["drRecommendationFeedback"] = feedback_text(dr)
    payload["_pipeline_errors"] = _pipeline_box(report, dr)
    return payload
