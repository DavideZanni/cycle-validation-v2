"""Controllo `operation_description`: la descrizione dell'operazione è coerente con il
testo di riferimento. È l'unico controllo che usa il modello.

Il codice trova il dove (documenti e righe), l'agente confronta, il codice verifica le
citazioni e assegna l'esito. Un giudizio senza citazione verificata non diventa mai
né CORRETTO né ERRATO. Una contraddizione si rifà `confirm_contradiction` volte: resta
ERRATO solo se la ritrovano tutte (il modello, sullo stesso testo, può oscillare).

Il modello confronta anche la parte italiana e quella inglese tra loro, senza manuale: se una
dice il contrario dell'altra (una negazione o un limite), con le due citazioni ritrovate nel
testo e confermato come gli altri ERRATO, l'operazione è ERRATO INCOERENZA_LINGUE al posto
dell'esito del confronto con il manuale.

Ordine dei passi (`check_operations`): piano delle sessioni (`plan_operation_checks`, con gli
esiti che il codice decide da solo), sessioni del manuale e delle lingue insieme (`_first_round`),
giudizio (`decide_operation`), seconda ricerca dei «fuori tema» non accettati e seconda prova di «il
manuale non basta» (`_second_search`), conferme degli ERRATO (`_confirm`), regole del codice sugli
esiti (`_apply_code_rules`): rimandi, lingue, dettagli mancanti, disegni e marcatura.
"""

import asyncio
import contextvars
import re
from collections import Counter
from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from time import perf_counter

from pydantic import ValidationError

from cycle_validation.agent.prompt import (
    LANGUAGES_SYSTEM_PROMPT,
    Judgement,
    LanguagesJudgement,
    LanguagesVerdict,
    OperationJudgement,
    build_batch_languages_prompt,
    build_languages_prompt,
    build_operation_prompt,
    judgement_schema,
    languages_batch_schema,
    languages_schema,
)
from cycle_validation.agent.runner import run_sessions
from cycle_validation.agent.session import (
    AgentSession,
    SessionOutcome,
    SessionRequest,
    SessionStatus,
)
from cycle_validation.checks.base import CheckContext, evidence_at, make_result
from cycle_validation.checks.dr_recommendation import (
    DR_PROCEDURE_KIND,
    dr_documents,
    dr_number_mismatches,
    dr_tasks,
)
from cycle_validation.checks.figures import Drawings
from cycle_validation.checks.languages import (
    action_mismatches,
    extreme_mismatch,
    has_negation,
    language_parts,
    limit_direction,
    limit_mismatches,
    material_mismatch,
    number_mismatches,
    opposite_phrase,
    point_mismatches,
    strict_difference,
    without_precautions,
)
from cycle_validation.checks.marking import with_marking
from cycle_validation.checks.missing_details import with_missing_details
from cycle_validation.checks.process_sheet import engine_family, treatment_for_family
from cycle_validation.checks.references import other_manual, other_method, wrong_references
from cycle_validation.checks.task_code import code_pattern
from cycle_validation.config import AgentSettings
from cycle_validation.domain.check import (
    MANUAL_CHECK,
    NOTE_SOURCES_LEAD,
    OUT_OF_SCOPE_REFUSED,
    SD_LEAD,
    CheckName,
    CheckResult,
    Evidence,
    Reason,
    Target,
    TargetKind,
    Usage,
    Verdict,
    with_sides,
)
from cycle_validation.domain.cycle import Cycle, Operation
from cycle_validation.domain.report import PipelineError
from cycle_validation.errors import KnowledgeError, SourceUnavailableError
from cycle_validation.kb.documents import PAGE_MARKER, folded_text, read_lines
from cycle_validation.kb.port import DocumentInfo, TaskLocation
from cycle_validation.progress import report as report_progress
from cycle_validation.resolve.civil import (
    cited_documents,
    cited_section,
    context_locations,
    dedupe_locations,
    fit_spm_families,
    inspection_locations,
    is_inspection_task,
    linked_sources,
    locate_task,
    names_document,
    other_issue,
    referenced_locations,
    resolve_operation,
    section_locations,
    sheet_task_locations,
    whole_document,
)
from cycle_validation.text import normalize_code
from cycle_validation.verdict.citations import verify_citation

CHECK = CheckName.OPERATION_DESCRIPTION
STAGE = "operation_description"


@dataclass(frozen=True)
class OperationJob:
    """Una sessione da fare per un'operazione: i testi di riferimento e la richiesta al modello."""

    index: int
    operation: Operation
    locations: tuple[TaskLocation, ...]
    request: SessionRequest

    @property
    def target(self) -> Target:
        return Target.operation(self.index, self.operation)

    @property
    def documents(self) -> list[DocumentInfo]:
        return list({item.document.key: item.document for item in self.locations}.values())


@dataclass(frozen=True)
class LanguageJob:
    """Il confronto tra le due lingue di un'operazione."""

    index: int
    italian: str
    english: str
    request: SessionRequest


# esiti dopo i quali il confronto tra le due lingue non serve: le lingue sono già diverse nei
# numeri, la descrizione non c'è o non è sicura, oppure l'operazione cita un altro DR (è già
# un errore, e il confronto delle lingue ne prenderebbe il posto nella cella)
_NO_LANGUAGE_CHECK = (
    Reason.DR_DIVERSO,
    Reason.INCOERENZA_LINGUE,
    Reason.CAMPO_ASSENTE,
    Reason.ESTRAZIONE_NON_CONFERMATA,
)


def _other_dr(ctx: CheckContext) -> dict[int, str]:
    """Le operazioni che citano un altro DR (MG76): un guasto della conoscenza non le ferma."""
    try:
        return dr_number_mismatches(ctx)
    except SourceUnavailableError:
        return {}


def _up_to_value(phrase: str) -> str:
    """La frase del limite fino al numero e alla sua unità («SUPERIORE A 4X», senza il pezzo di
    parola dopo)."""
    match = re.match(r".*\d\S*", phrase)
    return match.group(0) if match else phrase


def _first_difference(description: str) -> tuple[str, list[tuple[str, str]]] | None:
    """La prima differenza tra le lingue che il codice vede, con le coppie (italiano, inglese):
    un limite al contrario (MG75), «massimo» contro «minimo» (MG81), il materiale base (MG136)
    o un'azione diversa (MG47). None se le lingue sono d'accordo su queste cose."""
    if limits := limit_mismatches(description):
        return "limite", limits
    if extremes := extreme_mismatch(description):
        return "estremo", [extremes]
    if materials := material_mismatch(description):
        return "materiale", [materials]
    if verbs := action_mismatches(description):
        return "azione", verbs
    return None


def _language_difference(operation: Operation) -> str | None:
    """La spiegazione dell'ERRATO per la prima differenza tra le lingue, None se non ce n'è."""
    found = _first_difference(operation.operation_description)
    if found is None:
        return None
    kind, pairs = found
    (italian, english), *_ = pairs
    if kind == "limite":
        # Le frasi per prime: il frontend mostra al massimo una frase di 120 caratteri e
        # prima le tagliava via (prova di un DR, 10-12).
        said = "; ".join(
            f"italiano «{_up_to_value(a)}» contro inglese «{_up_to_value(b)}»" for a, b in pairs
        )
        return f"Limite al contrario: {said}. Una delle due lingue è sbagliata."
    if kind == "estremo":
        return (
            f"La descrizione italiana dice «{italian}» e quella inglese «{english}» sulla stessa "
            "grandezza: una delle due è sbagliata."
        )
    if kind == "materiale":
        return (
            f"La descrizione italiana dice materiale base «{italian}» e quella inglese "
            f"«{english}»: una delle due è sbagliata."
        )
    return (
        "La descrizione italiana e quella inglese chiedono un'azione diversa (solo in "
        f"italiano: {italian}; solo in inglese: {english}): una delle due è sbagliata."
    )


def _last_words(phrase: str, words: int = 3) -> str:
    return " ".join(_up_to_value(phrase).split()[-words:])


def _also_different(operation: Operation) -> str | None:
    """MG178: con i numeri diversi tra le lingue, l'altra differenza che il codice vede, in
    breve: la cella mostra una frase sola (QA, 11-12: «minori di» contro «over» non si vedeva)."""
    description = operation.operation_description
    found = _first_difference(description)
    if found is None:
        # MG181 (QA, 11-12): «rugosità … differenti» contro «maintain … roughness» (MG150) si
        # perdeva dopo i numeri, perché la cella mostra una frase sola
        return opposite_phrase(description)
    kind, ((italian, english), *_) = found
    if kind == "limite":
        return f"limite al contrario («{_last_words(italian)}» contro «{_last_words(english)}»)"
    if kind == "estremo":
        return f"«{italian}» contro «{english}»"
    if kind == "materiale":
        return f"materiale base diverso («{italian}» contro «{english}»)"
    return f"azione diversa ({italian} contro {english})"


def _other_issue_facts(ctx: CheckContext, operation: Operation) -> list[str]:
    """MG231 (scelta dell'utente, 23-12), solo EJ200: l'operazione cita un documento caricato con
    un'altra issue. Lo dice già la riga della fonte: senza saperlo il modello a volte si fermava
    lì («il manuale non basta»)."""
    if ctx.profile.reference_mode != "document":
        return []
    facts: list[str] = []
    for source in ctx.cycle.sources:
        if not names_document(operation.operation_description, source.manual):
            continue
        try:
            other = other_issue(source.manual, ctx.kb)
        except (SourceUnavailableError, KnowledgeError):
            continue  # la riga della fonte dice già il guasto
        if other is not None and other.version is not None:
            facts.append(
                f"Il ciclo cita {source.manual}; il testo che hai è la issue {other.version} dello "
                "stesso documento. La differenza di issue è già segnalata a parte: da sola non è "
                "un motivo per rispondere `non_verificabile` e non va scritta in `unchecked`. "
                "Giudica la descrizione su questo testo; il numero del paragrafo può essere "
                "cambiato, quindi cerca il passo che parla della stessa lavorazione. Se non c'è, "
                "rispondi `non_verificabile` e dillo."
            )
    return facts


def _facts(ctx: CheckContext, operation: Operation) -> list[str]:
    """Fatti che il codice ha già risolto e che l'agente non deve cercare."""
    facts: list[str] = [
        f"Il ciclo cita {source.manual}, {source.section}."
        for source in ctx.cycle.sources
        if source.section
    ]
    facts += _other_issue_facts(ctx, operation)
    try:
        if operation.machine_tag is not None:
            tag = ctx.kb.find_machine_tag(operation.machine_tag)
            if tag is not None and tag.function:
                facts.append(f"Macchina {tag.tag}: {tag.function}")
        if operation.process_sheet is not None:
            sheet = ctx.kb.find_process_sheet(operation.process_sheet.code)
            family = engine_family(ctx.cycle.engine_model, ctx.profile.engine_families)
            treatment = treatment_for_family(sheet.treatment, family) if sheet else None
            if sheet is not None and treatment:
                facts.append(f"Scheda {sheet.code}: {treatment}")
    except SourceUnavailableError:
        pass  # una sorgente che non risponde: restano i fatti trovati fin qui
    return facts


# MG190 (EJ200): al modello solo le pagine dove compaiono i codici dell'operazione, con quella
# prima e quella dopo (i limiti stanno spesso accanto al data module), non la pubblicazione
# intera. Senza i segni di pagina: queste righe prima e dopo il codice.
_PAGES_AROUND = 1
_LINES_AROUND = 60


def code_parts(document: DocumentInfo, codes: Sequence[str]) -> list[TaskLocation]:
    """MG190: le parti del documento con i codici, unite quando si toccano; [] se nessun
    codice è nel documento."""
    if not codes:
        return []
    lines = read_lines(document.path)
    text = folded_text(document.path)
    hits = sorted(
        {
            text.count("\n", 0, match.start()) + 1
            for code in codes
            for match in code_pattern(code).finditer(text)
        }
    )
    if not hits:
        return []
    markers = [n for n, line in enumerate(lines, start=1) if PAGE_MARKER.match(line)]
    spans: list[tuple[int, int]] = []
    for hit in hits:
        if markers:
            page = sum(1 for marker in markers if marker <= hit) - 1  # indice della pagina
            first = max(page - _PAGES_AROUND, 0)
            start = markers[first] if page >= 0 else 1
            after = page + _PAGES_AROUND + 1
            end = markers[after] - 1 if after < len(markers) else len(lines)
        else:
            start, end = max(hit - _LINES_AROUND, 1), min(hit + _LINES_AROUND, len(lines))
        if spans and start <= spans[-1][1] + 1:
            spans[-1] = (spans[-1][0], max(spans[-1][1], end))
        else:
            spans.append((start, end))
    return [
        TaskLocation(
            manual_key=document.key,
            task="",
            document=document,
            line_start=start,
            line_end=end,
        )
        for start, end in spans
    ]


def _locations(
    ctx: CheckContext, operation: Operation, max_lines: int | None = None
) -> tuple[TaskLocation, ...]:
    """I testi di riferimento dell'operazione: i task trovati, la procedura della D.R. e, per
    un'ispezione, la sezione d'ispezione del manuale del motore. I task SPM si allargano alla
    famiglia per ultimi, con le righe che restano entro `max_lines` (MG118)."""
    if ctx.profile.reference_mode == "document":
        documents = cited_documents(ctx.cycle, ctx.kb, ctx.profile.document_order, operation)
        parts = tuple(
            part for document in documents for part in code_parts(document, operation.task_codes)
        )
        return parts or tuple(whole_document(document) for document in documents)
    procedures = dr_documents(ctx.kb, ctx.selectors, ctx.cycle)
    cited = context_locations(
        ctx.cycle,
        operation,
        ctx.kb,
        extra_tasks=dr_tasks(ctx.kb, ctx.selectors),
        extra_documents=procedures,
        families=False,
    )
    extras: tuple[TaskLocation, ...] = ()
    if cited:
        # la procedura della D.R. anche quando i task si trovano: per quel pezzo vale di più
        present = {item.document.key for item in cited}
        extras += tuple(
            whole_document(document) for document in procedures if document.key not in present
        )
    if cited and is_inspection(operation):
        # la sezione d'ispezione del manuale del motore: per i criteri vale più dell'SPM (I8)
        present_lines = {(item.document.key, item.line_start) for item in cited + extras}
        extras += tuple(
            item
            for item in inspection_locations(ctx.cycle, ctx.kb)
            if (item.document.key, item.line_start) not in present_lines
        )
    # MG122: la parte del manuale a cui la descrizione rimanda («RIFERIMENTO ESM <sezione>,
    # CLEANING 001»), se c'è e non è già tra i testi
    present_lines = {(item.document.key, item.line_start) for item in cited + extras}
    extras += tuple(
        item
        for item in dedupe_locations(
            referenced_locations(ctx.cycle, operation, ctx.kb)
            # MG127: il task della scheda (SP.ORIG), con i limiti del processo speciale
            + sheet_task_locations(ctx.cycle, operation, ctx.kb)
        )
        if (item.document.key, item.line_start) not in present_lines
    )
    budget = None if max_lines is None else max_lines - sum(item.n_lines for item in extras)
    return fit_spm_families(cited, budget) + extras


# Operazioni d'ispezione e di controllo, in italiano o in inglese (I8).
_INSPECTION = re.compile(
    r"ispezion\w*|controll[oi]\s+(?:visiv|dimensional|penetrant|non\s+distruttiv)\w*"
    r"|esame\s+visivo|liquidi\s+penetranti|magnetoscop\w*|penetrant\w*|inspect\w*|\bFPI\b",
    re.IGNORECASE,
)


def is_inspection(operation: Operation) -> bool:
    """L'operazione è un'ispezione o un controllo (dalla descrizione)."""
    return _INSPECTION.search(operation.operation_description or "") is not None


# MG177: il collaudo finale con il controllo dei documenti (la checklist di qualità). Non è nei
# manuali: niente da confrontare, N/A dal codice senza modello (il modello a volte diceva «il
# manuale non basta»).
_FINAL_INSPECTION = re.compile(
    r"collaudo\s+finale|final\s+inspection|general\s+visual\s+inspection"
    r"|visual\s+inspection\s+general\w*",
    re.IGNORECASE,
)
_DOCUMENTS = re.compile(r"documenta\w*|documental\w*|checklist", re.IGNORECASE)
FINAL_INSPECTION_NOTE = (
    "Niente da confrontare: collaudo finale e controllo dei documenti, si fa con la checklist "
    "di qualità, non con i manuali."
)


def is_final_inspection(operation: Operation) -> bool:
    """Il collaudo finale con il controllo dei documenti, senza task citati né limiti."""
    text = operation.operation_description or ""
    return (
        not operation.task_codes
        and _FINAL_INSPECTION.search(text) is not None
        and _DOCUMENTS.search(text) is not None
        and not _has_rule(operation)
    )


# MG180: il prelievo e l'identificazione del pezzo (P/N, S/N, difetti segnati con la matita,
# cartella delle foto). Senza limiti, senza task citati e senza elenco dei P/N ammessi non c'è
# niente da confrontare con i manuali: il modello diceva «il manuale non basta» (QA, 11-12).
# Il «se non c'è metallo in rilievo, annullare le op. …» è una condizione del ciclo, non un
# divieto.
_IDENTIFICATION = re.compile(
    # MG199: anche «IDENTIFICAZIONE DEL PARTICOLARE» da sola, all'inizio della descrizione
    r"prelievo\s+ed?\s+identificazione|identification\s+of\s+the\s+(?:blade|part)"
    r"|^\W*(?:D\.T\.\s*[\d-]+\s*)?identificazione\s+del\s+(?:particolare|pezzo|componente)\b",
    re.IGNORECASE,
)
_APPLICABLE_ONLY = re.compile(r"applicabile\s+solo|applicable\s+only", re.IGNORECASE)
_CONDITION = re.compile(r"\b(se|if\s+there)\s+(?:non\b|isn'?t\b|is\s+not\b)", re.IGNORECASE)
IDENTIFICATION_NOTE = (
    "Niente da confrontare: prelievo e identificazione del pezzo, senza limiti né task citati; "
    "non è nei manuali."
)


# MG186: «controllo visivo della marcatura eseguita in OP.70» (EJ200 080, QA 11-12) ricontrolla
# il lavoro di un'altra operazione, senza limiti suoi: il modello diceva «il manuale non basta».
# Solo quel «non basta» diventa N/A: un ERRATO del modello o un errore tra le lingue restano.
_EARLIER_CHECK = re.compile(
    r"\b(?:controllo|collaudo)\s+visiv[oa]\s+(?:del|dello|della|dei|degli|delle)\b[^.]{0,120}?"
    r"\b(?:eseguit|effettuat)\w*\s+(?:in|nella|nell')\s*op(?:erazione)?\.?\s*(?P<n>\d{1,3})\b"
    r"|\bvisual\s+(?:inspection|check)\s+of\s+the\b[^.]{0,120}?"
    r"\b(?:performed|carried\s+out|done)\s+(?:in|at)\s+op(?:eration)?\.?\s*(?P<en>\d{1,3})\b",
    re.IGNORECASE,
)
_OP_REF = re.compile(r"\bop(?:erazione|eration)?\.?\s*\d{1,3}\b", re.IGNORECASE)
EARLIER_CHECK_NOTE = (
    "Niente da confrontare: controllo visivo del lavoro dell'operazione {n}, senza limiti suoi; "
    "il lavoro si controlla sull'operazione {n}."
)


def checked_earlier_operation(operation: Operation) -> str | None:
    """Il numero dell'operazione ricontrollata da un «controllo visivo … eseguito in OP.N»,
    senza task citati, altri numeri, limiti né divieti."""
    text = operation.operation_description or ""
    found = _EARLIER_CHECK.search(text)
    if (
        operation.task_codes
        or found is None
        or re.search(r"\d", _OP_REF.sub(" ", text))
        or _has_rule(operation)
    ):
        return None
    return found["n"] or found["en"]


def _with_earlier_check(ctx: CheckContext, results: list[CheckResult]) -> list[CheckResult]:
    """MG186: il «non basta» del modello su un controllo visivo di un'altra operazione."""
    merged: list[CheckResult] = []
    for result in results:
        index = result.target.index
        number = None
        if index is not None and result.reason is Reason.EVIDENZA_NON_TROVATA:
            number = checked_earlier_operation(ctx.cycle.operations[index])
        if number is None:
            merged.append(result)
            continue
        merged.append(
            make_result(
                CHECK,
                result.target,
                Reason.FUORI_TEMA,
                EARLIER_CHECK_NOTE.format(n=number),
                usage=result.usage,
            )
        )
    return merged


def is_identification(operation: Operation) -> bool:
    """Il prelievo e l'identificazione del pezzo, senza task citati, limiti, divieti né P/N."""
    text = operation.operation_description or ""
    if (
        operation.task_codes
        or _IDENTIFICATION.search(text) is None
        or _APPLICABLE_ONLY.search(text) is not None
    ):
        return False
    return not _has_rule(operation, condition=_CONDITION)


# MG192: la presa in carico del pezzo da perizia («handling of the part to the repair area»).
# Senza limiti e senza task citati non c'è niente da confrontare: oggi lo diceva il modello, con
# una sessione per operazione (QA).
_SURVEY_INTAKE = re.compile(
    r"presa\s+in\s+carico\s+da(?:lla)?\s+perizia"
    # MG201: anche «PRESA IN CARICO» e basta
    r"|^\W*presa\s+in\s+carico\W*$"
    r"|handling\s+of\s+the\s+part\s+to\s+(?:the\s+)?repair\s+area",
    re.IGNORECASE,
)
SURVEY_INTAKE_NOTE = (
    "Niente da confrontare: presa in carico del pezzo, senza limiti né task citati; "
    "non è nei manuali."
)


def is_survey_intake(operation: Operation) -> bool:
    """La presa in carico del pezzo (da perizia), senza task citati, limiti né divieti."""
    text = operation.operation_description or ""
    return (
        not operation.task_codes
        and _SURVEY_INTAKE.search(text) is not None
        and not _has_rule(operation)
    )


# MG195: la preservazione del componente secondo la scheda tecnica (DT). Senza limiti e senza
# task citati il modello diceva sempre N/A, ogni volta con parole diverse (5 cicli MOS, 21-12).
_PRESERVATION = re.compile(r"\bpreserva(?:zione|re)\b|\bpreserv(?:ation|e)\b", re.IGNORECASE)
PRESERVATION_NOTE = (
    "Niente da confrontare: preservazione del componente secondo la scheda tecnica, senza limiti "
    "né task citati; non è nei manuali."
)


def is_preservation(operation: Operation) -> bool:
    """La preservazione del componente, senza task citati, limiti né divieti."""
    text = operation.operation_description or ""
    return (
        not operation.task_codes
        and _PRESERVATION.search(text) is not None
        and not _has_rule(operation)
    )


# MG204 (appunti del cliente, 22-12): togliere protezioni e mascherature alla fine è buona
# pratica d'officina, i documenti di solito non lo scrivono: non è un Warning. Solo se
# l'operazione dice quello e basta, dall'inizio alla fine.
_UNMASKING = re.compile(
    r"^\W*(?:\*[^*]*\*\s*)?(?:eseguire\s+(?:la\s+)?)?(?:rimozione|rimuovere|togliere)\s+"
    r"(?:\w+\s+|\w+'\s*){0,3}?(?:protezion[ei]|mascheratur[ae])"
    r"(?:\s+(?:e|ed|o)\s+(?:\w+\s+)?(?:protezion[ei]|mascheratur[ae]))?"
    r"(?:\s+(?:dal|del)\s+(?:particolare|pezzo|componente))?\W*$",
    re.IGNORECASE,
)
UNMASKING_NOTE = (
    "Niente da confrontare: rimozione delle protezioni e delle mascherature, buona pratica "
    "d'officina senza limiti né task citati."
)


def is_unmasking(operation: Operation) -> bool:
    """La sola rimozione di protezioni e mascherature, senza task citati né limiti."""
    parts = language_parts(operation.operation_description or "")
    text = parts[0] if parts else operation.operation_description or ""
    return (
        not operation.task_codes
        and _UNMASKING.search(text) is not None
        and not _has_rule(operation)
    )


# MG210 (QA, 22-12, scelta dell'utente): mascherare con le protezioni del dettaglio tecnico (DT)
# è lavoro d'officina: il modello diceva «il manuale non basta» senza dire cosa guardare. Solo se
# ogni frase parla di quello: con un'altra lavorazione decide il modello, come prima.
_MASKING = re.compile(r"^\W*(?:mascherare|proteggere)\b", re.IGNORECASE)
# «D.T. 01-01-26» è la data di modifica della stampa, non il dettaglio tecnico
_IN_THE_DT = re.compile(r"\bDT\b|\bdettaglio\s+tecnico\b", re.IGNORECASE)
_AROUND_MASKING = re.compile(
    r"^\W*(?:operazione\s+eventuale\W+)?(?:$|attenzione\W+operazione\s+valida\s+solo\s+per\b"
    r"|operazione\s+eventuale\W*$|in\s+caso\s+di\s+riparazione\b.*\bannullare\s+l\W*operazione"
    r"|utilizzare\s+le\s+protezioni\b|facendo\s+riferimento\s+al\s+DT\b|laddove\s+le\s+protezioni\b|per\s+le\s+aree\s+da\s+riparare\s+vedere\b"
    r"|(?:e|è)\W*\s*richiesta\s+l\W*approvazione\b|firma\s+\w+\W*$)",
    re.IGNORECASE,
)
MASKING_NOTE = (
    "Niente da confrontare: mascheratura con le protezioni del dettaglio tecnico (DT), senza "
    "limiti né task citati; non è nei manuali."
)


def is_masking(operation: Operation) -> bool:
    """La sola mascheratura con le protezioni del DT, senza task, scheda né limiti."""
    text = operation.operation_description or ""
    if operation.task_codes or operation.process_sheet or not _IN_THE_DT.search(text):
        return False
    phrases = [part for part in re.split(r"(?<=[.:;])\s+(?=\S)|\*{3,}", text) if part.strip(" .*:")]
    joined: list[str] = []
    for phrase in phrases:  # «ATTENZIONE: OPERAZIONE VALIDA …» è una frase sola
        if joined and re.search(r"\battenzione\W*$", joined[-1], re.IGNORECASE):
            joined[-1] += f" {phrase}"
        else:
            joined.append(phrase)
    masking = [_MASKING.search(phrase) is not None for phrase in joined]
    return any(masking) and all(
        yes or _AROUND_MASKING.search(phrase) is not None
        for yes, phrase in zip(masking, joined, strict=True)
    )


# MG178: la riga NOTE che dice solo «lavorazione secondo: task …» (le fonti del ciclo). Il
# modello a volte dava «verifiche in disaccordo» (QA, 11-12); i task li controlla il Task Code.
_ACCORDING_TO = re.compile(r"\bsecondo\b|\bi\.\s*a\.\s*w\.|\baccording\s+to\b", re.IGNORECASE)
_NOTE_SOURCES_MAX = 200
NOTE_SOURCES_NOTE = (
    f"{NOTE_SOURCES_LEAD}: niente da confrontare, i task li controlla la colonna Task Code."
)


def is_note_with_sources(cycle: Cycle, operation: Operation) -> bool:
    """La riga NOTE corta che rimanda solo ai task delle fonti del ciclo, senza limiti."""
    text = operation.operation_description or ""
    sources = {normalize_code(source.task) for source in cycle.sources if source.task}
    return (
        operation.note_row
        and bool(operation.task_codes)
        and all(normalize_code(code) in sources for code in operation.task_codes)
        and len(text) <= _NOTE_SOURCES_MAX
        and _ACCORDING_TO.search(text) is not None
        and not _has_rule(operation)
    )


# MG211: «RIPARAZIONE SECONDO SD S00/00000», e basta
_ONLY_THE_SD = re.compile(
    r"^\W*riparazione\s+secondo\s+(?:la\s+)?S\.?D\.?\s*(?:n\.?\s*)?"
    r"(?P<year>[A-Z]?\d{2})\s*[/-]\s*(?P<number>\d{3,6})\W*$",
    re.IGNORECASE,
)


def _sd_result(ctx: CheckContext, target: Target, operation: Operation) -> CheckResult | None:
    """MG211 (scelta dell'utente, 22-12): la riga EJ200 che dice solo secondo quale SD si ripara.
    Il modello diceva «il manuale non basta»: qui si cerca il numero della SD nei documenti
    citati. None se la riga dice altro o se non c'è nessun documento."""
    if ctx.profile.reference_mode != "document" or operation.task_codes:
        return None
    match = _ONLY_THE_SD.match(operation.operation_description or "")
    if match is None:
        return None
    documents = cited_documents(ctx.cycle, ctx.kb, ctx.profile.document_order)
    if not documents:
        return None
    wanted = re.compile(
        rf"(?<![A-Z0-9]){match['year']}\s*[/\-\u2013]?\s*{match['number']}(?!\d)", re.IGNORECASE
    )
    sd = f"{match['year']}/{match['number']}".upper()
    for document in documents:
        for line, text in enumerate(read_lines(document.path), start=1):
            if wanted.search(text):
                return make_result(
                    CHECK,
                    target,
                    Reason.VERIFICATO,
                    f"{SD_LEAD} ({sd}) è scritto nel documento {document.key}.",
                    evidence=[evidence_at(document, line)],
                )
    names = ", ".join(dict.fromkeys(document.key for document in documents))
    return make_result(
        CHECK,
        target,
        Reason.EVIDENZA_NON_TROVATA,
        f"{SD_LEAD} ({sd}) non è scritto in {names}: controlla che sia giusto.",
    )


def _nothing_to_compare(cycle: Cycle, operation: Operation) -> str | None:
    """La nota della riga senza niente da confrontare (N/A prima del modello), None per le altre."""
    if is_note_with_sources(cycle, operation):
        return NOTE_SOURCES_NOTE
    if is_final_inspection(operation):
        return FINAL_INSPECTION_NOTE
    if is_identification(operation):
        return IDENTIFICATION_NOTE
    if is_survey_intake(operation):
        return SURVEY_INTAKE_NOTE
    if is_preservation(operation):
        return PRESERVATION_NOTE
    if is_unmasking(operation):
        return UNMASKING_NOTE
    if is_masking(operation):
        return MASKING_NOTE
    return None


def _has_inspection(locations: Sequence[TaskLocation]) -> bool:
    return any(is_inspection_task(item.task) for item in locations)


def _has_dr_procedure(locations: Sequence[TaskLocation]) -> bool:
    return any((item.document.kind or "").upper() == DR_PROCEDURE_KIND for item in locations)


def _missing_tasks(ctx: CheckContext, operation: Operation) -> list[str]:
    """I task citati, se nessuno è nel manuale (B6: allora niente modello, WARNING subito)."""
    if ctx.profile.reference_mode == "document":
        return []
    if not operation.task_codes or resolve_operation(ctx.cycle, operation, ctx.kb).found:
        return []
    return list(operation.task_codes)


def _source_has_text(ctx: CheckContext, operation: Operation) -> bool:
    """MG125: una fonte collegata all'operazione ha un task (o una sezione) nel manuale. Allora
    (o con la procedura della D.R., MG141) un'operazione con il task mancante si confronta con
    quel testo."""
    for source in linked_sources(ctx.cycle, operation):
        if source.task is None:
            continue
        section = cited_section(source.task)
        if section is not None:
            if section_locations(ctx.kb, source.manual, section):
                return True
        elif locate_task(ctx.kb, [source.manual], source.task) is not None:
            return True
    return False


def plan_operation_checks(
    ctx: CheckContext, settings: AgentSettings, system_prompt: str
) -> tuple[list[OperationJob], list[CheckResult]]:
    """Decide per ogni operazione se serve una sessione e come costruirla. Restituisce le sessioni
    da fare e gli esiti che il codice decide da solo: ogni operazione è in uno dei due elenchi."""
    jobs: list[OperationJob] = []
    immediate: list[CheckResult] = []
    other_dr = _other_dr(ctx)
    for index, operation in enumerate(ctx.cycle.operations):
        planned = _decided_by_code(ctx, index, operation, other_dr) or _plan_operation(
            ctx, index, operation, settings, system_prompt
        )
        if isinstance(planned, OperationJob):
            jobs.append(planned)
        else:
            immediate.append(planned)
    return jobs, immediate


def _decided_by_code(
    ctx: CheckContext, index: int, operation: Operation, other_dr: dict[int, str]
) -> CheckResult | None:
    """L'esito che si vede dal solo ciclo, senza manuale e senza modello. None se serve altro.
    L'ordine conta: la cella mostra una frase sola, quella del primo problema."""
    target = Target.operation(index, operation)
    if not operation.operation_description:
        return make_result(CHECK, target, Reason.CAMPO_ASSENTE, "Descrizione assente.")
    if (CHECK, TargetKind.OPERATION, index) in ctx.unconfirmed:
        # il giudizio verrebbe comunque declassato: non si spende una sessione
        return make_result(
            CHECK,
            target,
            Reason.ESTRAZIONE_NON_CONFERMATA,
            "La descrizione estratta non è confermata dal testo del PDF: "
            "confronto con i documenti non eseguito.",
        )
    if mismatches := number_mismatches(operation.operation_description):
        pairs = ", ".join(f"{a} → {b}" for a, b in mismatches)
        also = _also_different(operation)
        text = (
            f"Numeri diversi (italiano → inglese: {pairs}) e {also}: una delle due lingue "
            "è sbagliata."
            if also
            else f"Italiano e inglese con numeri diversi (italiano → inglese: {pairs}): una "
            "delle due è sbagliata."
        )
        return make_result(CHECK, target, Reason.INCOERENZA_LINGUE, text)
    if index in other_dr:
        return make_result(CHECK, target, Reason.DR_DIVERSO, other_dr[index])
    if difference := _language_difference(operation):
        return make_result(CHECK, target, Reason.INCOERENZA_LINGUE, difference)
    if nothing := _nothing_to_compare(ctx.cycle, operation):
        return make_result(CHECK, target, Reason.FUORI_TEMA, nothing)
    return None


def _plan_operation(
    ctx: CheckContext,
    index: int,
    operation: Operation,
    settings: AgentSettings,
    system_prompt: str,
) -> OperationJob | CheckResult:
    """La sessione che confronta l'operazione con i suoi testi di riferimento, o l'esito se i testi
    non ci sono o non si leggono."""
    target = Target.operation(index, operation)
    try:
        if (sd := _sd_result(ctx, target, operation)) is not None:
            return sd
        locations = _locations(ctx, operation, settings.inline_max_lines)
        missing_tasks = _missing_tasks(ctx, operation)
        # MG141: in un DR anche la procedura della D.R. è un testo con cui confrontare.
        # Calcolato solo se servono: _source_has_text può leggere tutto il manuale.
        compare = (
            missing_tasks
            and settings.compare_without_task
            and (_has_dr_procedure(locations) or _source_has_text(ctx, operation))
        )
    except SourceUnavailableError as exc:
        return make_result(CHECK, target, Reason.ERRORE_TECNICO, f"Controllo non eseguito: {exc}")
    if missing_tasks and (not compare or not locations):
        return make_result(
            CHECK,
            target,
            Reason.FONTE_ASSENTE,
            f"I task citati ({', '.join(missing_tasks)}) non sono nel manuale: "
            "descrizione non confrontata.",
        )
    if not locations:
        return make_result(
            CHECK,
            target,
            Reason.FONTE_ASSENTE,
            "Nessun riferimento dell'operazione è disponibile nella knowledge base: "
            "descrizione non verificata.",
        )
    inline = sum(item.n_lines for item in locations) <= settings.inline_max_lines
    facts = _facts(ctx, operation)
    if missing_tasks:
        # MG125: il task citato manca, si confronta con il testo delle fonti del ciclo
        facts.append(
            f"I task citati ({', '.join(missing_tasks)}) non sono nel manuale: il testo "
            "qui sotto viene dalle fonti del ciclo. Il task code si controlla a parte."
        )
    prompt = build_operation_prompt(
        ctx.cycle,
        operation,
        facts,
        locations,
        inline=inline,
        settings=settings,
        languages=language_parts(operation.operation_description),
        dr_procedure=_has_dr_procedure(locations),
        inspection=_has_inspection(locations),
    )
    request = SessionRequest(
        session_id=f"op-{index:03d}-{operation.operation_number}",
        system_prompt=system_prompt,
        prompt=prompt,
        output_schema=judgement_schema(),
        use_tools=not inline,
        allowed_files=tuple({item.document.path for item in locations}),
        max_turns=settings.inline_max_turns if inline else settings.max_turns,
    )
    return OperationJob(index, operation, locations, request)


def plan_language_checks(
    ctx: CheckContext, settings: AgentSettings, skip: set[int]
) -> list[LanguageJob]:
    """Una sessione corta per ogni operazione scritta in due lingue, tranne quelle in `skip`."""
    jobs: list[LanguageJob] = []
    schema = languages_schema()
    for index, operation in enumerate(ctx.cycle.operations):
        if index in skip or not operation.operation_description:
            continue
        parts = language_parts(operation.operation_description)
        if parts is None:
            continue
        italian, english = parts
        request = SessionRequest(
            session_id=f"op-{index:03d}-{operation.operation_number}-lingue",
            system_prompt=LANGUAGES_SYSTEM_PROMPT,
            prompt=build_languages_prompt(italian, english),
            output_schema=schema,
            use_tools=False,
            max_turns=settings.inline_max_turns,
        )
        jobs.append(LanguageJob(index, italian, english, request))
    return jobs


@dataclass(frozen=True)
class LanguageBatch:
    """MG55: i confronti tra le lingue di più operazioni in una sola sessione."""

    jobs: tuple[LanguageJob, ...]
    numbers: tuple[str, ...]
    request: SessionRequest


def batch_language_jobs(
    ctx: CheckContext, jobs: Sequence[LanguageJob], settings: AgentSettings
) -> list[LanguageBatch]:
    """MG55: i confronti tra le lingue raggruppati, `language_batch_size` per sessione."""
    size = settings.language_batch_size
    batches: list[LanguageBatch] = []
    for start in range(0, len(jobs), size):
        chunk = tuple(jobs[start : start + size])
        numbers = tuple(ctx.cycle.operations[job.index].operation_number for job in chunk)
        items = [(n, job.italian, job.english) for n, job in zip(numbers, chunk, strict=True)]
        request = SessionRequest(
            session_id=f"lingue-insieme-{start // size + 1:02d}",
            system_prompt=LANGUAGES_SYSTEM_PROMPT,
            prompt=build_batch_languages_prompt(items),
            output_schema=languages_batch_schema(),
            use_tools=False,
            max_turns=settings.inline_max_turns,
        )
        batches.append(LanguageBatch(chunk, numbers, request))
    return batches


def split_language_batch(batch: LanguageBatch, outcome: SessionOutcome) -> list[SessionOutcome]:
    """L'esito di ogni operazione del gruppo, come se avesse avuto la sua sessione. Il costo va
    tutto sulla prima (la somma resta giusta). Un'operazione che manca nella risposta, o che
    compare due volte, resta senza giudizio: il confronto non cambia il suo esito."""
    answers: dict[str, list[dict[str, object]]] = {}
    if outcome.status is SessionStatus.OK and outcome.output is not None:
        for item in outcome.output.get("operations") or []:
            if isinstance(item, dict):
                number = str(item.get("operation", "")).strip()
                answers.setdefault(number, []).append(
                    {k: v for k, v in item.items() if k != "operation"}
                )
    split: list[SessionOutcome] = []
    for n, number in enumerate(batch.numbers):
        found = answers.get(number, [])
        usage = outcome.usage if n == 0 else Usage()
        if outcome.status is not SessionStatus.OK:
            split.append(outcome.model_copy(update={"usage": usage}))
        elif len(found) != 1:
            split.append(
                SessionOutcome(status=SessionStatus.INVALID_OUTPUT, usage=usage, error="manca")
            )
        else:
            split.append(SessionOutcome(status=SessionStatus.OK, output=found[0], usage=usage))
    return split


def _plain(text: str) -> str:
    """Testo per ritrovare una citazione: minuscolo, spazi singoli, senza virgolette."""
    for mark in '«»"“”':
        text = text.replace(mark, "")
    return " ".join(text.split()).casefold()


def decide_languages(job: LanguageJob, outcome: SessionOutcome) -> LanguagesJudgement | None:
    """Il giudizio, solo se dice `diverse` e le due citazioni si ritrovano ognuna nella sua
    lingua. Altrimenti None: il confronto non cambia l'esito dell'operazione."""
    if outcome.status is not SessionStatus.OK or outcome.output is None:
        return None
    try:
        judgement = LanguagesJudgement.model_validate(outcome.output)
    except ValidationError:
        return None
    if judgement.languages is not LanguagesVerdict.DIVERSE:
        return None
    italian, english = _plain(judgement.italian_quote), _plain(judgement.english_quote)
    if not italian or not english:
        return None
    if italian not in _plain(job.italian) or english not in _plain(job.english):
        return None
    if not strict_difference(judgement.kind, judgement.italian_quote, judgement.english_quote):
        # il modello dice «diverse», ma nelle parole copiate il codice non ritrova né una
        # negazione in una lingua sola né due limiti al contrario: traduzione libera
        return None
    return judgement


def wider_job(
    ctx: CheckContext, job: OperationJob, settings: AgentSettings, system_prompt: str
) -> OperationJob | None:
    """La seconda ricerca di un «fuori tema» non accettato (MG45): con Grep e Read in tutti i
    documenti citati dal ciclo (più quelli del task e, per DR, quelli del profilo). Nessuna
    se non c'è niente di nuovo da cercare: stessi documenti e la prima aveva già i tool."""
    documents = {location.document.key: location.document for location in job.locations}
    try:
        order = ctx.profile.document_order
        for document in cited_documents(ctx.cycle, ctx.kb, order, job.operation):
            documents.setdefault(document.key, document)
        for document in dr_documents(ctx.kb, ctx.selectors, ctx.cycle):
            documents.setdefault(document.key, document)
        locations = tuple(whole_document(document) for document in documents.values())
    except SourceUnavailableError:
        return None
    if job.request.use_tools and {d.key for d in documents.values()} == {
        location.document.key for location in job.locations
    }:
        return None
    operation = job.operation
    prompt = build_operation_prompt(
        ctx.cycle,
        operation,
        _facts(ctx, operation),
        locations,
        inline=False,
        settings=settings,
        languages=language_parts(operation.operation_description),
        second_search=True,
    )
    request = SessionRequest(
        session_id=f"{job.request.session_id}-ricerca",
        system_prompt=system_prompt,
        prompt=prompt,
        output_schema=job.request.output_schema,
        use_tools=True,
        allowed_files=tuple(location.document.path for location in locations),
        max_turns=settings.max_turns,
    )
    return OperationJob(job.index, operation, locations, request)


def _failure(
    job: OperationJob, outcome: SessionOutcome
) -> tuple[CheckResult, PipelineError | None]:
    """L'esito di una sessione finita senza risposta: passi finiti o errore tecnico (che va anche
    negli errori della pipeline)."""
    if outcome.status is SessionStatus.MAX_TURNS:
        result = make_result(
            CHECK,
            job.target,
            Reason.BUDGET_ESAURITO,
            "La verifica non si è conclusa entro il numero massimo di passi.",
            decided_by="agent",
            usage=outcome.usage,
        )
        return result, None
    result = make_result(
        CHECK,
        job.target,
        Reason.ERRORE_TECNICO,
        "Controllo non eseguito per un errore tecnico: descrizione non verificata.",
        decided_by="agent",
        usage=outcome.usage,
    )
    detail = f"{outcome.status.value} dopo {outcome.attempts} tentativi: {outcome.error}"
    return result, PipelineError(stage=STAGE, target=job.target.label, message=detail)


def _has_rule(operation: Operation, condition: re.Pattern[str] | None = None) -> bool:
    """La descrizione ha una negazione, un divieto o un limite, in una delle due lingue. Il
    «non» delle frasi di precauzione non conta (MG100: «non danneggiare la pala»), né quello
    di una condizione del ciclo, se `condition` la riconosce (MG180: «se non c'è …»)."""
    text = operation.operation_description or ""
    parts = language_parts(text) or (text, text)
    return any(
        has_negation(
            without_precautions(condition.sub(r"\1", part) if condition else part), language
        )
        or limit_direction(part, language) is not None
        for part, language in zip(parts, ("it", "en"), strict=True)
    )


def decide_operation(
    job: OperationJob, outcome: SessionOutcome, settings: AgentSettings
) -> tuple[CheckResult, PipelineError | None]:
    """Dal giudizio dell'agente all'esito: decide il codice, sulle citazioni verificate."""
    if outcome.status is not SessionStatus.OK or outcome.output is None:
        return _failure(job, outcome)
    try:
        judgement = OperationJudgement.model_validate(outcome.output)
    except ValidationError:
        invalid = outcome.model_copy(update={"status": SessionStatus.INVALID_OUTPUT})
        return _failure(job, invalid)

    evidence: list[Evidence] = []
    for citation in judgement.citations:
        try:
            verified = verify_citation(citation, job.documents, settings.citation_window)
        except SourceUnavailableError:
            verified = None
        if verified is not None and verified not in evidence:
            evidence.append(verified)

    rationale = judgement.rationale
    if judgement.judgement is Judgement.FUORI_TEMA and _has_rule(job.operation):
        # MG45: un limite o un divieto nella descrizione vanno controllati, mai N/A
        reason = Reason.EVIDENZA_NON_TROVATA
        rationale = f"{OUT_OF_SCOPE_REFUSED} {judgement.rationale}"
    elif judgement.judgement is Judgement.FUORI_TEMA:
        reason = Reason.FUORI_TEMA
        rationale = f"Niente da confrontare: {judgement.rationale}"
    elif judgement.judgement is Judgement.NON_VERIFICABILE:
        reason = Reason.EVIDENZA_NON_TROVATA
    elif not evidence:
        reason = Reason.CITAZIONE_NON_VERIFICATA
        rationale = (
            f"L'agente ha giudicato la descrizione '{judgement.judgement.value}', ma nessuna "
            f"citazione è stata ritrovata nei documenti. Motivazione: {judgement.rationale}"
        )
    elif judgement.judgement is Judgement.CONTRADDETTO:
        reason = Reason.CONTRADDIZIONE
        rationale = with_sides(judgement.cycle_says, judgement.manual_says, rationale)  # MG211
    else:
        reason = Reason.VERIFICATO
        unchecked = " ".join(judgement.unchecked.split()).rstrip(".")
        if unchecked:
            # MG101: OK con la frase del manuale, e i dettagli da guardare a mano
            rationale = f"{rationale} {MANUAL_CHECK}{unchecked}."
    result = make_result(
        CHECK,
        job.target,
        reason,
        rationale,
        evidence=evidence,
        decided_by="agent",
        usage=outcome.usage,
    )
    return result, None


_DISAGREE = (Reason.VERIFICATO, Reason.EVIDENZA_NON_TROVATA, Reason.CITAZIONE_NON_VERIFICATA)


def confirm_contradiction(first: CheckResult, confirmations: Sequence[CheckResult]) -> CheckResult:
    """Un ERRATO resta tale solo se ogni verifica di conferma ritrova la contraddizione.
    Se una la smentisce: WARNING GIUDIZIO_INSTABILE, da guardare a mano. Se una conferma
    non si è potuta fare (guasto) e nessuna smentisce: WARNING per errore tecnico."""
    usage = first.usage
    for item in confirmations:
        usage = usage + item.usage
    if all(item.reason is Reason.CONTRADDIZIONE for item in confirmations):
        evidence = list(first.evidence)
        for item in confirmations:
            evidence += [proof for proof in item.evidence if proof not in evidence]
        return first.model_copy(update={"usage": usage, "evidence": tuple(evidence)})
    found = 1 + sum(1 for item in confirmations if item.reason is Reason.CONTRADDIZIONE)
    others = " ".join(
        f"Verifica {number}: {item.reason.value}. {item.rationale}"
        for number, item in enumerate(confirmations, start=2)
    )
    disagree = any(item.reason in _DISAGREE for item in confirmations)
    reason = Reason.GIUDIZIO_INSTABILE if disagree else Reason.ERRORE_TECNICO
    lead = (
        f"Giudizio non stabile: contraddizione ritrovata in {found} verifiche su "
        f"{1 + len(confirmations)}, da controllare a mano."
        if disagree
        else "Contraddizione non confermata per un errore tecnico, da controllare a mano."
    )
    rationale = f"{lead} Verifica 1: CONTRADDIZIONE. {first.rationale} {others}"
    return make_result(
        CHECK,
        first.target,
        reason,
        rationale,
        evidence=first.evidence,
        decided_by="agent",
        usage=usage,
    )


def _repeated(request: SessionRequest, repeats: int) -> list[SessionRequest]:
    """Le copie di una sessione per le verifiche di conferma: `<id>-conferma-1`, `-2`, ..."""
    return [
        request.model_copy(update={"session_id": f"{request.session_id}-conferma-{k}"})
        for k in range(1, repeats + 1)
    ]


def _once_more(job: OperationJob) -> OperationJob:
    """MG130: la stessa sessione un'altra volta, `<id>-ripetuta`."""
    request = job.request.model_copy(update={"session_id": f"{job.request.session_id}-ripetuta"})
    return replace(job, request=request)


def _validate(output: dict[str, object]) -> object:
    """Le sessioni del confronto con il manuale e quelle del confronto tra le lingue girano
    insieme: ognuna con il suo schema."""
    if "operations" in output:  # MG55: più operazioni in una sessione
        items = output["operations"]
        if not isinstance(items, list):
            raise ValueError("operations non è una lista")
        for item in items:
            if not isinstance(item, dict):
                raise ValueError("elemento non valido")
            LanguagesJudgement.model_validate({k: v for k, v in item.items() if k != "operation"})
        return output
    if "languages" in output:
        return LanguagesJudgement.model_validate(output)
    return OperationJudgement.model_validate(output)


# fine del tempo della validazione in corso (MG53), orologio del loop: la fissa
# `check_operations`, valida per tutte le sessioni dello stesso ciclo
_DEADLINE: contextvars.ContextVar[float | None] = contextvars.ContextVar(
    "validation_deadline", default=None
)


# le sessioni già aperte dal ciclo in corso, contro `agent.max_sessions`: le conta `_run`
_OPENED: contextvars.ContextVar[Counter[str] | None] = contextvars.ContextVar(
    "opened_sessions", default=None
)
SESSIONS_ERROR = "numero massimo di sessioni del ciclo raggiunto"


def _allowed(requests: Sequence[SessionRequest], settings: AgentSettings) -> int:
    """Quante di queste sessioni si possono ancora aprire; da qui in poi contano come aperte."""
    opened = _OPENED.get()
    if settings.max_sessions is None or opened is None:
        return len(requests)
    allowed = min(len(requests), max(settings.max_sessions - opened["sessioni"], 0))
    opened["sessioni"] += allowed
    if allowed < len(requests):
        report_progress(
            f"   modello: {len(requests) - allowed} sessioni non aperte, {SESSIONS_ERROR}"
        )
    return allowed


async def _run(
    session: AgentSession, requests: Sequence[SessionRequest], settings: AgentSettings
) -> Sequence[SessionOutcome]:
    """Le sessioni `requests` con i limiti della configurazione: le risposte, nello stesso ordine."""
    allowed = _allowed(requests, settings)
    refused = SessionOutcome(status=SessionStatus.ERROR, error=SESSIONS_ERROR, attempts=0)
    done = await run_sessions(
        session,
        requests[:allowed],
        concurrency=settings.concurrency,
        retries=settings.retries,
        backoff_s=settings.retry_backoff_s,
        invalid_output_retries=settings.invalid_output_retries,
        validate=_validate,
        timeout_s=settings.session_timeout_s,
        deadline=_DEADLINE.get(),
    )
    return [*done, *[refused] * (len(requests) - allowed)]


_FIGURES_S = 60.0
_FIGURES_MIN_S = 20.0


def _time_for_figures() -> float:
    """MG217: secondi per guardare i disegni, dopo le sessioni: pochi se il tempo della
    validazione è finito (il backend si ferma a 600 s, le sessioni a 480)."""
    deadline = _DEADLINE.get()
    if deadline is None:
        return _FIGURES_S
    return min(_FIGURES_S, max(deadline - asyncio.get_running_loop().time(), _FIGURES_MIN_S))


# Le tre tornate di sessioni di un ciclo, una dopo l'altra (MG105, `eval tempi`): la prima
# (manuale e lingue insieme), la seconda ricerca dei «fuori tema» (MG45) con la seconda prova di
# «il manuale non basta» (MG130), le conferme degli ERRATO. Ogni tornata aspetta la fine della precedente: il ciclo dura la somma.
FIRST_ROUND = "sessions_first"
SEARCH_ROUND = "sessions_search"
CONFIRM_ROUND = "sessions_confirm"


def _lap(rounds: dict[str, int] | None, name: str, began: float) -> None:
    """Scrive in `rounds` i millisecondi della tornata `name`, partita a `began`."""
    if rounds is not None:
        rounds[name] = round((perf_counter() - began) * 1000)


def _refused_out_of_scope(decided: list[tuple[CheckResult, PipelineError | None]]) -> set[int]:
    """Le operazioni «fuori tema» non accettate (MG45): solo queste rifanno la ricerca."""
    return {
        i
        for i, (result, _) in enumerate(decided)
        if result.reason is Reason.EVIDENZA_NON_TROVATA
        and result.rationale.startswith(OUT_OF_SCOPE_REFUSED)
    }


def _not_enough(
    ctx: CheckContext, decided: list[tuple[CheckResult, PipelineError | None]]
) -> list[int]:
    """MG130: le operazioni con «il manuale non basta» da rifare una volta. Non quelle che il
    codice mette N/A comunque (MG186)."""
    refused = _refused_out_of_scope(decided)
    return [
        i
        for i, (result, _) in enumerate(decided)
        if result.reason is Reason.EVIDENZA_NON_TROVATA
        and i not in refused
        and result.target.index is not None
        and checked_earlier_operation(ctx.cycle.operations[result.target.index]) is None
    ]


async def _second_search(
    ctx: CheckContext,
    session: AgentSession,
    settings: AgentSettings,
    system_prompt: str,
    jobs: list[OperationJob],
    decided: list[tuple[CheckResult, PipelineError | None]],
    stats: dict[str, int],
    rounds: dict[str, int] | None,
) -> list[PipelineError]:
    """I «fuori tema» non accettati (MG45) si rifanno cercando in tutti i documenti del ciclo. Un
    giudizio nuovo (CORRETTO o ERRATO, con citazione verificata) prende il posto del primo e la
    sua sessione diventa quella dell'operazione (le conferme di un ERRATO si rifanno su questa);
    altrimenti resta il primo. Il costo delle due sessioni si somma.

    Nella stessa tornata si rifà, uguale, la sessione di «il manuale non basta» (MG130), con la
    stessa regola: così il ciclo non aspetta una tornata in più."""
    unclear = sorted(_refused_out_of_scope(decided))
    wider = (
        await asyncio.to_thread(
            lambda: [(i, wider_job(ctx, jobs[i], settings, system_prompt)) for i in unclear]
        )
        if unclear
        else []
    )
    pairs = [(i, job) for i, job in wider if job is not None]
    not_enough = _not_enough(ctx, decided) if settings.repeat_not_enough else []
    again = [(i, _once_more(jobs[i])) for i in not_enough]
    if unclear:
        stats["ricerca"] = len(pairs)
    if again:
        stats["rifatte"] = len(again)
    if not pairs and not again:
        return []
    report_progress(
        f"   modello, tornata 2: {len(pairs)} operazioni cercate in tutto il manuale, "
        f"{len(again)} «il manuale non basta» rifatte"
    )
    repeated = {i for i, _ in again}
    pairs += again
    began = perf_counter()
    outcomes = await _run(session, [job.request for _, job in pairs], settings)
    _lap(rounds, SEARCH_ROUND, began)
    errors: list[PipelineError] = []
    for (i, job), outcome in zip(pairs, outcomes, strict=True):
        result, error = decide_operation(job, outcome, settings)
        # MG130: se la prova in più non riesce vale la prima risposta, che c'è già
        if error is not None and i not in repeated:
            errors.append(error)
        first = decided[i][0]
        usage = first.usage + result.usage
        if result.reason in (Reason.VERIFICATO, Reason.CONTRADDIZIONE):
            decided[i] = (result.model_copy(update={"usage": usage}), None)
            jobs[i] = job
        else:
            decided[i] = (first.model_copy(update={"usage": usage}), decided[i][1])
    return errors


async def check_operations(
    ctx: CheckContext,
    session: AgentSession,
    settings: AgentSettings,
    system_prompt: str,
    stats: dict[str, int] | None = None,
    rounds: dict[str, int] | None = None,
) -> tuple[list[CheckResult], list[PipelineError]]:
    """Il controllo delle descrizioni di un ciclo: gli esiti, uno per operazione, e gli errori
    tecnici delle sessioni.

    `stats`, se dato, riceve quante sessioni si sono fatte: "inline" e "search" (con il testo nel
    messaggio o con la ricerca) e, solo se ce ne sono, "lingue", "ricerca", "rifatte" e
    "conferma". `rounds`, se dato, riceve i millisecondi di ogni tornata che c'è stata
    (`FIRST_ROUND`, ...)."""
    stats = {} if stats is None else stats
    _OPENED.set(Counter())
    if settings.validation_timeout_s is not None:
        _DEADLINE.set(asyncio.get_running_loop().time() + settings.validation_timeout_s)
    # La pianificazione interroga la knowledge base (rete, file): fuori dal loop degli eventi,
    # che nel servizio è lo stesso di tutte le altre richieste.
    jobs, results = await asyncio.to_thread(plan_operation_checks, ctx, settings, system_prompt)
    skip = {r.target.index for r in results if r.reason in _NO_LANGUAGE_CHECK}
    language_jobs = plan_language_checks(ctx, settings, {i for i in skip if i is not None})
    outcomes, language_outcomes = await _first_round(
        ctx, session, settings, jobs, language_jobs, len(results), stats, rounds
    )
    decided = [
        decide_operation(job, outcome, settings)
        for job, outcome in zip(jobs, outcomes, strict=True)
    ]
    errors = [error for _, error in decided if error is not None]
    errors += await _second_search(
        ctx, session, settings, system_prompt, jobs, decided, stats, rounds
    )
    different: list[_Different] = []
    language_usage: dict[int, Usage] = {}
    for job, outcome in zip(language_jobs, language_outcomes, strict=True):
        language_usage[job.index] = outcome.usage
        if (judgement := decide_languages(job, outcome)) is not None:
            different.append((job, judgement))
    if settings.confirm_contradiction:
        different, failed = await _confirm(
            session, settings, jobs, decided, different, language_usage, stats, rounds
        )
        errors += failed
    results += [result for result, _ in decided]
    if language_jobs:
        results = _with_languages(results, different, language_usage)
    return await _apply_code_rules(ctx, results, jobs), errors


# un confronto tra le lingue che ha trovato una differenza, con il giudizio del modello
type _Different = tuple[LanguageJob, LanguagesJudgement]


async def _first_round(
    ctx: CheckContext,
    session: AgentSession,
    settings: AgentSettings,
    jobs: list[OperationJob],
    language_jobs: list[LanguageJob],
    n_decided: int,
    stats: dict[str, int],
    rounds: dict[str, int] | None,
) -> tuple[list[SessionOutcome], list[SessionOutcome]]:
    """La prima tornata: le sessioni del manuale e quelle delle lingue insieme, così il ciclo non
    dura di più. Restituisce le risposte per `jobs` e per `language_jobs`, nello stesso ordine."""
    inline = sum(1 for job in jobs if not job.request.use_tools)
    stats["inline"], stats["search"] = inline, len(jobs) - inline
    batches: list[LanguageBatch] = []
    if settings.language_batch_size and language_jobs:
        batches = batch_language_jobs(ctx, language_jobs, settings)
    language_requests = [item.request for item in batches or language_jobs]
    if language_requests:
        stats["lingue"] = len(language_requests)
    report_progress(
        f"   modello, tornata 1: {len(jobs)} operazioni con il manuale "
        f"(nel messaggio {inline}, con la ricerca {len(jobs) - inline}), "
        f"lingue {len(language_requests)}, decise dal codice {n_decided}"
    )
    began = perf_counter()
    every = await _run(session, [job.request for job in jobs] + language_requests, settings)
    _lap(rounds, FIRST_ROUND, began)
    outcomes, language_outcomes = list(every[: len(jobs)]), list(every[len(jobs) :])
    if batches:
        language_outcomes = [
            item
            for batch, outcome in zip(batches, language_outcomes, strict=True)
            for item in split_language_batch(batch, outcome)
        ]
    return outcomes, language_outcomes


async def _confirm(
    session: AgentSession,
    settings: AgentSettings,
    jobs: list[OperationJob],
    decided: list[tuple[CheckResult, PipelineError | None]],
    different: list[_Different],
    language_usage: dict[int, Usage],
    stats: dict[str, int],
    rounds: dict[str, int] | None,
) -> tuple[list[_Different], list[PipelineError]]:
    """L'ultima tornata: ogni ERRATO del modello e ogni differenza tra le lingue si richiedono
    `confirm_contradiction` volte. Aggiorna `decided` e il costo in `language_usage`; restituisce
    le differenze tra le lingue confermate da tutte le prove e gli errori tecnici."""
    repeats = settings.confirm_contradiction
    doubtful = [
        i for i, (result, _) in enumerate(decided) if result.reason is Reason.CONTRADDIZIONE
    ]
    if not doubtful and not different:
        return different, []
    requests = [copy for i in doubtful for copy in _repeated(jobs[i].request, repeats)]
    language_requests = [copy for job, _ in different for copy in _repeated(job.request, repeats)]
    stats["conferma"] = len(requests) + len(language_requests)
    report_progress(
        f"   modello, tornata 3: conferma di {len(doubtful)} ERRATO e {len(different)} "
        f"lingue diverse, {len(requests) + len(language_requests)} sessioni"
    )
    began = perf_counter()
    every = await _run(session, requests + language_requests, settings)
    _lap(rounds, CONFIRM_ROUND, began)
    confirmations, language_confirmations = every[: len(requests)], every[len(requests) :]
    confirmed: list[_Different] = []
    for n, (job, judgement) in enumerate(different):
        again = language_confirmations[n * repeats : (n + 1) * repeats]
        for outcome in again:
            language_usage[job.index] = language_usage[job.index] + outcome.usage
        if all(decide_languages(job, outcome) is not None for outcome in again):
            confirmed.append((job, judgement))
    errors: list[PipelineError] = []
    for n, i in enumerate(doubtful):
        checked = [
            decide_operation(jobs[i], outcome, settings)
            for outcome in confirmations[n * repeats : (n + 1) * repeats]
        ]
        errors += [error for _, error in checked if error is not None]
        decided[i] = (confirm_contradiction(decided[i][0], [r for r, _ in checked]), None)
    return confirmed, errors


async def _apply_code_rules(
    ctx: CheckContext, results: list[CheckResult], jobs: list[OperationJob]
) -> list[CheckResult]:
    """Le regole del codice sugli esiti già decisi, in quest'ordine: una regola guarda il motivo
    lasciato da quella prima. Alla fine gli esiti sono nell'ordine delle operazioni."""
    results = _with_earlier_check(ctx, results)
    results = _with_references(ctx, results)
    results = _with_points(ctx, results)
    results = _with_method(ctx, results)
    results = _with_manual(ctx, results)
    # legge i testi dei documenti: fuori dal loop degli eventi, come la pianificazione
    read = {job.index: job.documents for job in jobs}
    drawings = Drawings(ctx.figures, _time_for_figures()) if ctx.figures is not None else None
    results = await asyncio.to_thread(
        with_missing_details, ctx, results, lambda index: read.get(index, ()), drawings
    )
    if drawings is not None and drawings.states:
        # solo conteggi: dice se in QA i PDF si trovano e si possono leggere
        states = ", ".join(f"{state} {n}" for state, n in sorted(drawings.states.items()))
        measures = ", ".join(f"{name} {n}" for name, n in sorted(drawings.measures.items()))
        report_progress(f"   disegni dei manuali, pagine: {states}; quote: {measures or 'nessuna'}")
    results = await asyncio.to_thread(with_marking, ctx, results)
    return sorted(results, key=lambda item: item.target.index or 0)


def _with_references(ctx: CheckContext, results: list[CheckResult]) -> list[CheckResult]:
    """MG124: un rimando a una riga NOTE o a un'operazione che il ciclo non ha."""
    if ctx.profile.reference_mode == "document":
        return results

    def note(operation: Operation) -> str | None:
        problems = wrong_references(ctx.cycle, operation)
        return f"La descrizione {'; '.join(problems)}." if problems else None

    return _with_note(ctx, results, note, Reason.RIMANDO_DA_GUARDARE)


def _with_points(ctx: CheckContext, results: list[CheckResult]) -> list[CheckResult]:
    """MG149: lo stesso punto dell'elenco dice cose diverse in italiano e in inglese; MG150:
    una lingua dice «diverso» e l'altra «uguale»."""

    def note(operation: Operation) -> str | None:
        description = operation.operation_description or ""
        found = point_mismatches(description)
        opposite = opposite_phrase(description)
        # con i numeri diversi la frase opposta è già detta se non c'è un'altra differenza
        said = number_mismatches(description) and _first_difference(description) is None
        if opposite is not None and not said:  # già detta con i numeri (MG181)
            found.append(opposite)  # MG150
        if not found:
            return None
        return f"Italiano e inglese, {'; '.join(found)}: una delle due può essere sbagliata."

    return _with_note(ctx, results, note, Reason.LINGUE_DA_GUARDARE)


def _with_method(ctx: CheckContext, results: list[CheckResult]) -> list[CheckResult]:
    """MG202: il «METODO n» dell'operazione non è quello della testata, stesso documento."""

    def note(operation: Operation) -> str | None:
        return other_method(ctx.cycle, operation)

    return _with_note(ctx, results, note, Reason.METODO_DIVERSO_DALLA_TESTATA)


def _with_manual(ctx: CheckContext, results: list[CheckResult]) -> list[CheckResult]:
    """MG225: la descrizione cita un manuale diverso da quello del ciclo (MOS e DR)."""
    if ctx.profile.reference_mode == "document":
        return results

    def note(operation: Operation) -> str | None:
        return other_manual(ctx.cycle, operation)

    return _with_note(ctx, results, note, Reason.MANUALE_DIVERSO_DALLA_FONTE)


# Un guasto resta com'è sotto un avviso del codice: l'utente deve sapere che va rifatto, e il
# riquadro dei guasti e lo stato «parziale» lo leggono dal motivo (code review 11-12).
_KEEP_OVER_NOTES = frozenset(
    {Reason.ERRORE_TECNICO, Reason.BUDGET_ESAURITO, Reason.BLOCCATO_A_MONTE}
)


def _with_note(
    ctx: CheckContext,
    results: list[CheckResult],
    note: Callable[[Operation], str | None],
    reason: Reason,
) -> list[CheckResult]:
    """Un avviso del codice sull'operazione. Si aggiunge a un ERRATO o a un guasto; prende il posto di un OK,
    di un «non controllabile» o di un altro avviso (`reason`), che resta scritto dopo. MG181
    (QA, 11-12): dopo un avviso del modello («verifiche in disaccordo») la frase del codice, più
    precisa, si perdeva perché la cella mostra una frase sola."""
    merged: list[CheckResult] = []
    for result in results:
        index = result.target.index
        text = note(ctx.cycle.operations[index]) if index is not None else None
        if text is None:
            merged.append(result)
            continue
        if result.verdict is Verdict.ERRATO or result.reason in _KEEP_OVER_NOTES:
            merged.append(
                result.model_copy(update={"rationale": f"{result.rationale} Inoltre: {text}"})
            )
            continue
        merged.append(
            make_result(
                CHECK,
                result.target,
                reason,
                f"{text} Il resto del controllo: {result.rationale}",
                evidence=result.evidence,
                usage=result.usage,
            )
        )
    return merged


def _with_languages(
    results: list[CheckResult],
    different: list[tuple[LanguageJob, LanguagesJudgement]],
    usage: dict[int, Usage],
) -> list[CheckResult]:
    """Il costo delle sessioni delle lingue va sull'operazione; dove le lingue dicono cose
    diverse (confermato) l'esito diventa ERRATO INCOERENZA_LINGUE."""
    found = {job.index: judgement for job, judgement in different}
    merged: list[CheckResult] = []
    for result in results:
        index = result.target.index
        if index is None or index not in usage:
            merged.append(result)
            continue
        total = result.usage + usage[index]
        judgement = found.get(index)
        if judgement is None:
            merged.append(result.model_copy(update={"usage": total}))
            continue
        merged.append(
            make_result(
                CHECK,
                result.target,
                Reason.INCOERENZA_LINGUE,
                f"Italiano e inglese dicono cose diverse: italiano «{judgement.italian_quote}», "
                f"inglese «{judgement.english_quote}». {judgement.rationale}",
                # le citazioni vengono dal ciclo, ritrovate dal codice nelle due lingue
                evidence=[
                    Evidence(document_key="CICLO (italiano)", quote=judgement.italian_quote),
                    Evidence(document_key="CICLO (inglese)", quote=judgement.english_quote),
                ],
                decided_by="agent",
                usage=total,
            )
        )
    return merged
