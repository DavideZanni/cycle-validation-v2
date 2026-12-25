"""Orchestrazione degli stadi: ingest → extract → integrity → check → consolidate → report."""

import asyncio
import uuid
from collections import Counter
from collections.abc import Callable, Collection, Iterable, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from pathlib import Path
from time import perf_counter
from typing import Any

from cycle_validation import __version__
from cycle_validation.agent.session import AgentSession
from cycle_validation.checks.base import CheckContext
from cycle_validation.checks.dr_recommendation import check_dr_recommendation, cycle_dr_numbers
from cycle_validation.checks.languages import italian_only
from cycle_validation.checks.machine_tag import check_machine_tags
from cycle_validation.checks.operation import check_operations
from cycle_validation.checks.process_sheet import check_process_sheets
from cycle_validation.checks.source import check_sources, source_kind
from cycle_validation.checks.task_code import check_task_codes
from cycle_validation.checks.technical_sheet import (
    check_technical_sheets,
    figures_in_the_sheets,
    is_washing,
    missing_sheets,
)
from cycle_validation.config import FileLimits, ModuleCheckSettings, ProfileConfig, Settings
from cycle_validation.domain.check import (
    CheckName,
    CheckResult,
    Reason,
    TargetKind,
    Usage,
    Verdict,
)
from cycle_validation.domain.cycle import Cycle
from cycle_validation.domain.report import (
    DOCUMENT_STAGE,
    SHEET_STAGE,
    PipelineError,
    Report,
    RunMeta,
)
from cycle_validation.errors import (
    CycleValidationError,
    ExtractionError,
    OutOfTimeError,
    ProfileUnavailableError,
    WrongModuleError,
)
from cycle_validation.extract.base import CycleExtractor
from cycle_validation.extract.data_module import DataModule, parse_data_module
from cycle_validation.extract.integrity import IntegrityOutcome, check_extraction_integrity
from cycle_validation.extract.pvrm320_report import is_pvrm320_report
from cycle_validation.extract.technical_sheet import TechnicalSheet, parse_technical_sheet
from cycle_validation.ingest.document import read_document, read_document_bytes
from cycle_validation.ingest.figures import FigureReader
from cycle_validation.ingest.pdf import PdfDocument, check_required_text
from cycle_validation.ingest.transcribe import PacedTranscriber, PageTranscriber
from cycle_validation.ingest.uploaded import read_uploaded
from cycle_validation.kb.ej200 import Ej200KnowledgeBase
from cycle_validation.kb.port import KnowledgeBase, dr_recommendations, pinned
from cycle_validation.kb.uploaded import (
    UploadedKnowledge,
    cited_documents_of,
    marking_codes_of,
    uploaded_knowledge,
)
from cycle_validation.module_kind import check_is_a_cycle, check_module_kind
from cycle_validation.progress import Progress, reporting
from cycle_validation.progress import report as report_progress
from cycle_validation.report.builder import build_report, write_outputs
from cycle_validation.resolve.dr import (
    SERIAL_FROM_DR,
    SERIAL_FROM_PRINT,
    SERIAL_GIVEN,
    DrSelectors,
    SelectorError,
    with_serial_from_dr_number,
    with_serial_from_text,
)
from cycle_validation.services.machines import MachineRegistry
from cycle_validation.sorting import sort_files
from cycle_validation.verdict.consolidate import (
    apply_integrity,
    blocked_results,
    is_blocking_failure,
)
from cycle_validation.verdict.final_rules import apply_final_rules

SyncCheck = Callable[[CheckContext], list[CheckResult]]

SYNC_CHECKS: dict[CheckName, SyncCheck] = {
    CheckName.DR_RECOMMENDATION: check_dr_recommendation,
    CheckName.SOURCE: check_sources,
    CheckName.TASK_CODE: check_task_codes,
    CheckName.MACHINE_TAG: check_machine_tags,
    CheckName.PROCESS_SHEET: check_process_sheets,
    CheckName.TECHNICAL_SHEET: check_technical_sheets,
}
# I cartellini caricati: PDF (o foto) fino a 20 MB e 60 pagine, anche con poco testo
SHEET_LIMITS = FileLimits(max_bytes=20 * 1024 * 1024, max_pages=60, min_chars=20, read_cells=True)


@dataclass(frozen=True)
class UploadedSheet:
    """Un file caricato insieme al ciclo (DT, data module o documento). DT e data module restano
    in memoria; il testo dei documenti sta su disco durante la validazione, poi si cancella
    (`kb/uploaded.py`)."""

    name: str
    data: bytes


@dataclass(frozen=True)
class RunRequest:
    """Il PDF arriva da file (CLI) oppure in memoria (API)."""

    pdf_path: Path | None = None
    pdf_bytes: bytes | None = None
    pdf_name: str = "ciclo.pdf"
    selectors: DrSelectors | None = None
    skip_checks: frozenset[CheckName] = field(default_factory=frozenset)
    # False per le copie cieche delle prove: il ciclo viene da un file con un errore messo
    # apposta, quindi il valore cambiato non può comparire nel PDF originale. Il controllo di
    # integrità lo segnerebbe «non confermato» e ogni ERRATO diventerebbe WARNING (24-11).
    check_integrity: bool = True
    # I cartellini operativi (DT) caricati con il ciclo: nel lavaggio si controllano le righe,
    # nelle riparazioni solo l'intestazione (MG233)
    technical_sheets: tuple[UploadedSheet, ...] = ()
    # I data module (DM) caricati con il ciclo: metodo e motore del DT nel lavaggio (MG239), i valori che
    # gli altri documenti non scrivono in tutti i cicli (MG261)
    data_modules: tuple[UploadedSheet, ...] = ()
    # MG260: RN, RI, RDR e altri documenti caricati con il ciclo EJ200. Se ce n'è almeno uno, la
    # validazione usa solo quelli e non la conoscenza ingestionata
    documents: tuple[UploadedSheet, ...] = ()
    # Il ciclo già letto e il consumo, quando si riparte con il tipo giusto (MOS o DR)
    read: tuple[PdfDocument, Usage] | None = None


@dataclass(frozen=True)
class Dependencies:
    """Tutto quello che serve a una validazione: impostazioni, profilo, conoscenza, macchine, lettura, modello."""

    settings: Settings
    profile: ProfileConfig
    kb: KnowledgeBase
    machines: MachineRegistry
    extractor: CycleExtractor
    session: AgentSession
    system_prompt: str
    prompt_version: str
    # Per immagini e PDF senza testo. None = solo PDF con testo (PDFium).
    transcriber: PageTranscriber | None = None
    # Per i disegni dei manuali EJ200 (MG217). None = si legge solo il testo.
    figures: FigureReader | None = None
    # MG260: per le pagine scansionate dei documenti caricati. None = solo le pagine con il testo
    manual_transcriber: PageTranscriber | None = None


def _ms(start: float) -> int:
    return round((perf_counter() - start) * 1000)


def _no_progress(message: str) -> None:
    return None


def _verdicts(results: Iterable[CheckResult]) -> str:
    """«CORRETTO 12, WARNING 3, ERRATO 1, NON_APPLICABILE 2»: gli esiti in ordine fisso."""
    counts = Counter(result.verdict for result in results)
    return ", ".join(f"{verdict.value} {counts[verdict]}" for verdict in Verdict)


def _where(result: CheckResult) -> str:
    """Il numero di operazione; «ciclo» o «fonte» per il resto (il codice della fonte no)."""
    target = result.target
    if target.kind is TargetKind.OPERATION:
        return f"op. {target.label}"
    return "fonte" if target.kind is TargetKind.SOURCE else "ciclo"


def _errati(results: Iterable[CheckResult]) -> str:
    """Dove sono gli ERRATO: controllo e numero di operazione."""
    seen = [f"{r.check.value} {_where(r)}" for r in results if r.verdict is Verdict.ERRATO]
    return "; ".join(dict.fromkeys(seen))


def _where_verdict(results: Iterable[CheckResult], verdict: Verdict) -> str:
    """Dove sono gli esiti di un tipo, per controllo: «machine_tag 010, 020; source fonte»."""
    by_check: dict[str, list[str]] = {}
    for result in results:
        if result.verdict is verdict:
            place = _where(result).removeprefix("op. ")
            by_check.setdefault(result.check.value, []).append(place)
    return "; ".join(
        f"{check} {', '.join(dict.fromkeys(places))}" for check, places in by_check.items()
    )


def _read(
    request: RunRequest,
    profile: ProfileConfig,
    transcriber: PageTranscriber | None,
    module_check: ModuleCheckSettings,
    concurrency: int = 1,
) -> tuple[PdfDocument, Usage]:
    """Il ciclo letto e controllato (tipo di modulo, testo richiesto dal profilo) e il consumo
    della trascrizione, se è una scansione."""
    # Il testo richiesto dal profilo si controlla dopo il tipo di modulo: a chi carica un
    # ciclo di un altro tipo va detto quale ha caricato, non quale parola manca.
    limits = profile.file_limits.model_copy(update={"required_text": []})
    if request.read is not None:
        pdf, usage = request.read
    elif request.pdf_bytes is not None:
        pdf, usage = read_document_bytes(
            request.pdf_bytes, request.pdf_name, limits, transcriber, concurrency=concurrency
        )
    elif request.pdf_path is not None:
        pdf, usage = read_document(request.pdf_path, limits, transcriber, concurrency=concurrency)
    else:
        raise ExtractionError("Nessun PDF indicato.")
    try:
        check_module_kind(pdf.text, profile.name, module_check)
    except WrongModuleError as error:
        error.read = (pdf, usage)
        raise
    check_is_a_cycle(pdf)
    check_required_text(pdf, profile.file_limits)
    return pdf, usage


def _check_selectors(profile: ProfileConfig, selectors: DrSelectors | None) -> DrSelectors | None:
    """Un ciclo DR può arrivare senza serial number e condition: si parte vuoti."""
    if not profile.requires_selectors and selectors is not None:
        raise SelectorError(f"Il profilo {profile.name} non ammette selettori DR.")
    if profile.requires_selectors and selectors is None:
        return DrSelectors()
    return selectors


def _selector_fields(selectors: DrSelectors) -> dict[str, Any]:
    """Serial number e condition come stanno nel ciclo (`dr_record`) e nei metadati del run."""
    return {"serial_number": selectors.serial_number, "conditions": list(selectors.conditions)}


def _timed_check(check: CheckName, ctx: CheckContext) -> list[CheckResult]:
    """Un controllo del codice, con una riga di log quando finisce."""
    began = perf_counter()
    results = SYNC_CHECKS[check](ctx)
    wrong = _where_verdict(results, Verdict.ERRATO)
    report_progress(
        f"   controllo {check.value} finito: {len(results)} righe, {_verdicts(results)}, "
        f"{perf_counter() - began:.1f} s" + (f"; ERRATO in {wrong}" if wrong else "")
    )
    return results


async def _run_sync(checks: Collection[CheckName], ctx: CheckContext) -> list[CheckResult]:
    """I controlli del codice, insieme e fuori dal loop degli eventi: gli esiti nell'ordine di
    `checks`."""
    batches = await asyncio.gather(
        *(asyncio.to_thread(_timed_check, check, ctx) for check in checks)
    )
    return [item for batch in batches for item in batch]


def _italian_only(cycle: Cycle) -> Cycle:
    """MG93: le descrizioni con la sola parte italiana (variante `solo_italiano`)."""
    operations = [
        operation.model_copy(
            update={"operation_description": italian_only(operation.operation_description)}
        )
        for operation in cycle.operations
    ]
    return cycle.model_copy(update={"operations": operations})


def _same_number(left: str, right: str) -> bool:
    """`020` e `20` sono la stessa operazione."""
    if left.isdigit() and right.isdigit():
        return int(left) == int(right)
    return left.strip().upper() == right.strip().upper()


_SHEET_UNREAD = {
    400: "file vuoto",
    413: "file troppo grande",
    415: "non è un PDF né un'immagine (JPEG, PNG)",
    422: "PDF senza testo o illeggibile",
}


def _read_upload(
    item: UploadedSheet,
    label: str,
    transcriber: PageTranscriber | None,
    concurrency: int,
) -> tuple[PdfDocument | PipelineError, Usage]:
    """Un file caricato con il ciclo, con `concurrency` pagine scansionate insieme; la nota per
    l'utente se non si legge."""
    try:
        return read_document_bytes(
            item.data, item.name, SHEET_LIMITS, transcriber, concurrency=concurrency
        )
    except OutOfTimeError:
        why = "il tempo per le pagine scansionate è finito"
    except CycleValidationError as error:
        # mai il messaggio: ha il nome del file, che può avere codici
        why = _SHEET_UNREAD.get(getattr(error, "http_status", 0), type(error).__name__)
    return PipelineError(stage=SHEET_STAGE, message=f"{label} non letto: {why}."), Usage()


_FILES_TOGETHER = 4


def _read_uploads(
    items: Sequence[UploadedSheet],
    kind: str,
    transcriber: PageTranscriber | None,
    concurrency: int,
) -> list[tuple[str, PdfDocument | PipelineError, Usage]]:
    """I file letti insieme, a gruppi di `_FILES_TOGETHER`, nell'ordine in cui sono arrivati: come si
    chiama nelle note («Cartellino 2 di 3»), il documento o la nota, il consumo."""
    labels = [f"{kind} {position} di {len(items)}" for position in range(1, len(items) + 1)]
    if not items:
        return []

    def read(item: UploadedSheet, label: str) -> tuple[PdfDocument | PipelineError, Usage]:
        return _read_upload(item, label, transcriber, concurrency)

    with ThreadPoolExecutor(min(len(items), _FILES_TOGETHER), "file-caricati") as pool:
        found = list(pool.map(read, items, labels))
    return [(label, *result) for label, result in zip(labels, found, strict=True)]


def _read_modules(
    items: tuple[UploadedSheet, ...],
    cycle: Cycle,
    sheets: dict[int, tuple[TechnicalSheet, ...]],
    transcriber: PageTranscriber | None,
    concurrency: int = 1,
) -> tuple[tuple[DataModule, ...], list[PipelineError], Usage]:
    """MG239: i data module letti. Uno che né il ciclo né un DT citano diventa una nota."""
    modules: list[DataModule] = []
    notes: list[PipelineError] = []
    usage = Usage()
    rows = [row for found in sheets.values() for sheet in found for row in sheet.rows]
    cited = [code for row in rows for code in row.modules]  # anche il secondo della cella (MG252)
    cited += [code for operation in cycle.operations for code in operation.task_codes]
    for label, document, used in _read_uploads(items, "Data module", transcriber, concurrency):
        if isinstance(document, PipelineError):
            notes.append(document)
            continue
        usage = usage + used
        module = parse_data_module(document)
        why = ""
        if module.code is None:
            why = "il codice (DMC) non si legge"
        elif not any(map(module.is_cited, cited)):
            why = "non lo citano né il ciclo né un DT caricato"
        if why:
            notes.append(PipelineError(stage=SHEET_STAGE, message=f"{label}: {why}."))
        modules.append(module)
    return tuple(modules), notes, usage


def _read_sheets(
    sheets: tuple[UploadedSheet, ...],
    cycle: Cycle,
    transcriber: PageTranscriber | None,
    concurrency: int = 1,
) -> tuple[dict[int, tuple[TechnicalSheet, ...]], list[PipelineError], Usage]:
    """I cartellini letti e collegati alle operazioni dal numero del cartiglio. Quello che non
    si collega diventa una nota (con la posizione del file, mai il nome: può avere codici)."""
    by_index: dict[int, list[TechnicalSheet]] = {}
    notes: list[PipelineError] = []
    usage = Usage()
    read = _read_uploads(sheets, "Cartellino", transcriber, concurrency)
    for item, (label, document, used) in zip(sheets, read, strict=True):
        if isinstance(document, PipelineError):
            notes.append(document)
            continue
        usage = usage + used
        if is_pvrm320_report(document):
            text = f"{label}: è la stampa di un ciclo, non un DT."
            notes.append(PipelineError(stage=SHEET_STAGE, message=text))
            continue
        sheet = replace(parse_technical_sheet(document), data=item.data)
        if sheet.operation is None:
            notes.append(
                PipelineError(
                    stage=SHEET_STAGE,
                    message=f"{label}: numero dell'operazione non trovato nel cartiglio.",
                )
            )
            continue
        indices = [
            index
            for index, operation in enumerate(cycle.operations)
            if _same_number(operation.operation_number, sheet.operation)
        ]
        if not indices:
            notes.append(
                PipelineError(
                    stage=SHEET_STAGE,
                    message=f"{label}: l'operazione {sheet.operation} non è nel ciclo.",
                )
            )
        for index in indices:
            by_index.setdefault(index, []).append(sheet)
    return {index: tuple(found) for index, found in by_index.items()}, notes, usage


_MIN_SECONDS = 120.0  # quanto resta comunque alle sessioni del modello


def _with_less_time(settings: Settings, spent: float) -> Settings:
    """Il tempo già passato dall'inizio (lettura, trascrizione, documenti caricati) si toglie da quello
    delle sessioni: tutta la richiesta deve finire prima che chi ha chiamato smetta di aspettare."""
    limit = settings.agent.validation_timeout_s
    if limit is None:
        return settings
    left = max(limit - spent, min(limit, _MIN_SECONDS))
    agent = settings.agent.model_copy(update={"validation_timeout_s": left})
    return settings.model_copy(update={"agent": agent})


def _with_paced_transcribers(deps: Dependencies, began: float) -> Dependencies:
    """Le dipendenze di una richiesta partita a `began`: le pagine scansionate di tutti i suoi file
    vanno al modello a gruppi, e solo finché resta il tempo per i controlli."""
    limit = deps.settings.agent.validation_timeout_s
    until = None if limit is None else began + max(limit - _MIN_SECONDS, limit / 2)
    together = deps.settings.agent.transcribe_concurrency
    cycle, manual = deps.transcriber, deps.manual_transcriber
    return replace(
        deps,
        transcriber=cycle and PacedTranscriber(cycle, together, until),
        manual_transcriber=manual
        and PacedTranscriber(manual, _documents_together(together), until),
    )


def _documents_together(concurrency: int) -> int:
    """Le pagine di RN, RI e RDR insieme: sono di più, e di più file."""
    return min(2 * concurrency, 16)


def _discard_when_ready(building: asyncio.Future[UploadedKnowledge]) -> None:
    if not building.cancelled() and building.exception() is None:
        building.result().kb.discard()


async def _with_documents(
    request: RunRequest,
    deps: Dependencies,
    cycle: Cycle,
    sheets: dict[int, tuple[TechnicalSheet, ...]],
    modules: tuple[DataModule, ...],
    progress: Progress,
    after: list[Callable[[], None]],
) -> tuple[Dependencies, list[PipelineError], Usage]:
    """MG260: le dipendenze con la conoscenza fatta dai soli documenti caricati, le note per l'utente
    e il consumo. In `after` la pulizia della cartella temporanea."""
    if not isinstance(deps.kb, Ej200KnowledgeBase):
        note = f"Documenti caricati ({len(request.documents)}) non usati: servono solo per EJ200."
        return deps, [PipelineError(stage=DOCUMENT_STAGE, message=note)], Usage()
    mark = perf_counter()
    read = await asyncio.to_thread(
        read_uploaded,
        [item.data for item in request.documents],
        deps.manual_transcriber,
        concurrency=_documents_together(deps.settings.agent.transcribe_concurrency),
    )
    sheet_notes = [
        name for found in sheets.values() for s in found for row in s.rows for name in row.rns
    ]
    cited = cited_documents_of(cycle, sheet_notes)
    marking = [c for c in marking_codes_of(cycle) if not any(m.is_cited(c) for m in modules)]
    building = asyncio.ensure_future(
        asyncio.to_thread(uploaded_knowledge, deps.kb, read, cited, marking)
    )
    try:
        known = await asyncio.shield(building)
    except asyncio.CancelledError:
        # il thread finisce lo stesso: la sua cartella con i testi si toglie appena ha finito
        building.add_done_callback(_discard_when_ready)
        raise
    after.append(known.kb.discard)
    for line in known.log:
        progress(f"   documento {line}")
    said = await asyncio.to_thread(known.notes)
    progress(
        f"   documenti caricati {len(read)}, usati {len(known.kb.catalog_entries())}, mancanti "
        f"{len(known.missing())}, {perf_counter() - mark:.1f} s: la validazione usa solo questi"
    )
    figures = deps.figures.with_views(known.kb.page_views) if deps.figures else None
    notes = [PipelineError(stage=DOCUMENT_STAGE, message=text) for text in said]
    usage = sum((document.usage for document in read), Usage())
    return replace(deps, kb=known.kb, figures=figures), notes, usage


async def arun_validation(
    request: RunRequest,
    deps: Dependencies,
    run_dir: Path | None = None,
    progress: Progress = _no_progress,
) -> Report:
    """Una validazione completa: lettura, controlli, regole finali, report. `progress` riceve
    una riga per ogni passo (log del caricamento), anche dalle sessioni del modello e dai
    controlli (`progress.report`)."""
    after: list[Callable[[], None]] = []
    with reporting(progress):
        try:
            return await _arun_validation(request, deps, run_dir, progress, after)
        finally:
            for clean in after:
                clean()


async def _arun_validation(
    request: RunRequest,
    deps: Dependencies,
    run_dir: Path | None,
    progress: Progress,
    after: list[Callable[[], None]],
) -> Report:
    """I passi di `arun_validation`: lettura (1/4), estrazione (2/4), controlli (3/4), regole finali
    e report (4/4). In `after` le pulizie da fare alla fine, comunque vada."""
    started = datetime.now(UTC)
    began = perf_counter()
    timings: dict[str, int] = {}
    profile = deps.profile
    if not profile.enabled:
        raise ProfileUnavailableError(
            f"Il profilo {profile.name} non è attivo: {profile.disabled_reason or 'disabilitato'}."
        )
    selectors = _check_selectors(profile, request.selectors)
    # Conoscenza che si aggiorna da sola (puntatore): la versione si fissa qui e vale per
    # tutta la validazione, anche se a metà ne viene pubblicata una nuova.
    deps = replace(deps, kb=await asyncio.to_thread(pinned, deps.kb))
    deps = _with_paced_transcribers(deps, began)

    progress(f"1/4 lettura del file ({profile.name})")
    mark = perf_counter()
    pdf, ingest_usage = await asyncio.to_thread(
        _read,
        request,
        profile,
        deps.transcriber,
        deps.settings.module_check,
        deps.settings.agent.transcribe_concurrency,
    )
    timings["ingest"] = _ms(mark)
    transcribed = (
        f", {ingest_usage.sessions} pagine trascritte dal modello" if ingest_usage.sessions else ""
    )
    progress(
        f"1/4 letto: pagine {len(pdf.pages)}, caratteri {pdf.n_chars}{transcribed}, "
        f"tipo di modulo giusto, {timings['ingest'] / 1000:.1f} s"
    )

    progress("2/4 estrazione delle operazioni")
    mark = perf_counter()
    cycle, extraction_usage = await deps.extractor.extract(pdf)
    if not cycle.operations:
        raise ExtractionError("Il ciclo estratto non contiene operazioni.")
    serial_source: str | None = None  # MG166: da dove viene il serial (frontend, stampa, DR)
    if selectors is not None:
        selectors, serial_source = _find_serial(selectors, deps.kb, cycle, pdf.text)
        record = {**(cycle.dr_record or {}), **_selector_fields(selectors)}
        cycle = cycle.model_copy(update={"dr_record": record})
    if deps.settings.agent.italian_only:
        cycle = _italian_only(cycle)
    timings["extract"] = _ms(mark)
    progress(
        f"2/4 estratte {len(cycle.operations)} operazioni, {timings['extract'] / 1000:.1f} s"
        + (
            f" (DR: serial {'sì' if selectors.serial_number else 'no'}, condition "
            f"{len(selectors.conditions)})"
            if selectors is not None
            else ""
        )
    )

    integrity = (
        check_extraction_integrity(cycle, pdf)
        if request.check_integrity
        else IntegrityOutcome((), frozenset())
    )
    washing = is_washing(cycle.cycle_description, profile.washing_words)
    attached = await _read_attachments(request, deps, cycle, washing, progress, after)
    deps = replace(attached.deps, settings=_with_less_time(deps.settings, perf_counter() - began))
    ctx = CheckContext(
        cycle,
        deps.kb,
        deps.machines,
        profile,
        selectors,
        integrity.unconfirmed,
        washing=washing,
        technical_sheets=attached.sheets,
        data_modules=attached.modules,
        figures=deps.figures,
    )
    active = [check for check in profile.checks if check not in request.skip_checks]
    if integrity.unconfirmed:
        progress(
            f"   integrità: {len(integrity.unconfirmed)} valori estratti non ritrovati nel PDF"
        )
    progress(f"3/4 controlli: {', '.join(c.value for c in active) or 'nessuno'}")
    session_modes: dict[str, int] = {}
    mark = perf_counter()
    results, errors, blocked = await _run_checks(
        ctx, deps, active, session_modes, timings, progress
    )
    errors = [*attached.notes, *errors]
    timings["checks"] = _ms(mark)
    progress(f"3/4 controlli finiti: {_verdicts(results)}, {timings['checks'] / 1000:.1f} s")
    if errors:
        progress(_faults_line(errors))

    results = apply_integrity(results, integrity.unconfirmed)
    results = apply_final_rules(cycle, results, deps.settings.agent.final_rules)
    if attached.sheets:
        results = figures_in_the_sheets(ctx, results)
    timings["total"] = _ms(began)
    meta = RunMeta(
        run_id=uuid.uuid4().hex[:12],
        started_at=started,
        pdf_name=pdf.name,
        pdf_sha256=pdf.sha256,
        profile=profile.name,
        selectors=(
            {**_selector_fields(selectors), "serial_source": serial_source}
            if selectors is not None
            else {}
        ),
        source_kinds=[source_kind(cycle, source, deps.kb) for source in cycle.sources],
        knowledge_version=deps.kb.version,
        model=deps.settings.agent.model,
        prompt_version=deps.prompt_version,
        tool_version=__version__,
    )
    report = build_report(
        meta,
        cycle,
        [*integrity.results, *results],
        timings_ms=timings,
        pipeline_errors=errors,
        blocked=blocked,
        extra_usage=extraction_usage + ingest_usage + attached.usage,
        session_modes=session_modes,
    )
    progress(_last_line(report))
    if run_dir is not None:
        await asyncio.to_thread(write_outputs, report, run_dir)
    return report


def _find_serial(
    selectors: DrSelectors, kb: KnowledgeBase, cycle: Cycle, text: str
) -> tuple[DrSelectors, str | None]:
    """Il serial number del ciclo DR e da dove viene, dal più sicuro: scritto dall'utente; dalla
    stampa («APPLY ON S/N ...»; se sono più di uno, quello che ha una recommendation); dalle
    recommendation del DR citato (MG161)."""
    given = selectors.serial_number
    selectors = with_serial_from_text(
        selectors, text, lambda serial: bool(kb.find_dr_recommendations(serial))
    )
    from_text = selectors.serial_number
    selectors = with_serial_from_dr_number(
        selectors, cycle_dr_numbers(cycle), lambda: dr_recommendations(kb)
    )
    if given:
        return selectors, SERIAL_GIVEN
    if from_text:
        return selectors, SERIAL_FROM_PRINT
    return selectors, SERIAL_FROM_DR if selectors.serial_number else None


@dataclass(frozen=True)
class _Attachments:
    """I file caricati insieme al ciclo, letti: i DT per operazione, i data module, le note per
    l'utente, il consumo e le dipendenze con la conoscenza da usare (MG260)."""

    deps: Dependencies
    sheets: dict[int, tuple[TechnicalSheet, ...]]
    modules: tuple[DataModule, ...]
    notes: list[PipelineError]
    usage: Usage


async def _read_attachments(
    request: RunRequest,
    deps: Dependencies,
    cycle: Cycle,
    washing: bool,
    progress: Progress,
    after: list[Callable[[], None]],
) -> _Attachments:
    """Legge i file in ordine: i DT, i data module (contano quelli citati dal ciclo o dai DT), i
    documenti (contano quelli che ciclo e DT citano). Prima ogni file va al suo posto."""
    if request.technical_sheets or request.data_modules or request.documents:
        boxes = await asyncio.to_thread(
            sort_files,
            request.technical_sheets,
            request.data_modules,
            request.documents,
            cited_documents_of(cycle),
        )
        request = replace(
            request,
            technical_sheets=boxes.sheets,
            data_modules=boxes.modules,
            documents=boxes.documents,
        )
        if boxes.moved or boxes.twice:
            progress(
                f"   file caricati: {boxes.moved} spostati nel riquadro giusto, "
                f"{boxes.twice} caricati due volte"
            )
    concurrency = deps.settings.agent.transcribe_concurrency
    sheets: dict[int, tuple[TechnicalSheet, ...]] = {}
    modules: tuple[DataModule, ...] = ()
    notes: list[PipelineError] = []
    usage = Usage()
    if washing or request.technical_sheets:
        sheets, notes, usage = await asyncio.to_thread(
            _read_sheets, request.technical_sheets, cycle, deps.transcriber, concurrency
        )
        linked = ", ".join(cycle.operations[index].operation_number for index in sorted(sheets))
        progress(
            f"   ciclo di {'lavaggio' if washing else 'riparazione'}: cartellini "
            f"{len(request.technical_sheets)}, collegati alle "
            f"operazioni {linked or 'nessuna'}, righe "
            f"{sum(len(s.rows) for found in sheets.values() for s in found)}"
        )
    if request.data_modules:
        modules, module_notes, module_usage = await asyncio.to_thread(
            _read_modules, request.data_modules, cycle, sheets, deps.transcriber, concurrency
        )
        notes += module_notes
        usage = usage + module_usage
        progress(f"   data module {len(request.data_modules)}, letti {len(modules)}")
    if request.documents:
        deps, document_notes, document_usage = await _with_documents(
            request, deps, cycle, sheets, modules, progress, after
        )
        notes = [*document_notes, *notes]
        usage = usage + document_usage
    return _Attachments(deps, sheets, modules, notes, usage)


async def _run_checks(
    ctx: CheckContext,
    deps: Dependencies,
    active: list[CheckName],
    session_modes: dict[str, int],
    timings: dict[str, int],
    progress: Progress,
) -> tuple[list[CheckResult], list[PipelineError], bool]:
    """I controlli attivi: prima quelli che possono fermare il ciclo, poi gli altri insieme.
    Restituisce gli esiti, i guasti tecnici e se il ciclo è stato fermato."""
    profile = ctx.profile
    missing = missing_sheets(ctx) if ctx.washing and profile.stop_without_sheets else []
    blocking = [CheckName.TECHNICAL_SHEET] if missing else profile.blocking_checks
    first = [c for c in active if c in blocking and c in SYNC_CHECKS]
    rest = [c for c in active if c not in first]
    results = await _run_sync(first, ctx)
    cause = next(
        (
            item
            for item in results
            if (item.reason is Reason.CARTELLINO_MANCANTE if missing else is_blocking_failure(item))
        ),
        None,
    )
    if cause is not None:
        errors: list[PipelineError] = []
        if missing:
            text = f"Validazione fermata: DT da caricare con il ciclo, operazioni {', '.join(missing)}."
            errors.append(PipelineError(stage=SHEET_STAGE, message=text))
        progress(f"3/4 bloccato dal controllo {cause.check.value} ({cause.reason.value})")
        return [*results, *blocked_results(ctx.cycle, rest, cause)], errors, True

    # I controlli deterministici (knowledge base, registro macchine) e le sessioni
    # dell'agente non dipendono gli uni dalle altre: procedono insieme.
    sync_task = asyncio.ensure_future(_run_sync([c for c in rest if c in SYNC_CHECKS], ctx))
    operation_task: asyncio.Future[tuple[list[CheckResult], list[PipelineError]]] | None = None
    if CheckName.OPERATION_DESCRIPTION in rest:
        operation_task = asyncio.ensure_future(
            check_operations(
                ctx,
                deps.session,
                deps.settings.agent,
                deps.system_prompt,
                session_modes,
                timings,
            )
        )
    try:
        results = [*results, *await sync_task]
        if operation_task is None:
            return results, [], False
        described, errors = await operation_task
        return [*results, *described], errors, False
    except BaseException:
        # il run è fallito: le sessioni ancora in corso non devono continuare a spendere
        tasks = [task for task in (sync_task, operation_task) if task is not None]
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        raise


def _faults_line(errors: list[PipelineError]) -> str:
    """La riga di log con quanti guasti tecnici ci sono, di che passo e in quali operazioni."""
    stages = Counter(error.stage for error in errors)
    where = ", ".join(dict.fromkeys(error.target for error in errors if error.target))
    return (
        f"   guasti tecnici: {len(errors)} ("
        + ", ".join(f"{stage} {n}" for stage, n in stages.items())
        + (f"; operazioni {where}" if where else "")
        + ")"
    )


def _last_line(report: Report) -> str:
    """La riga di log con cui finisce una validazione."""
    errati = _errati(report.results)
    warnings = _where_verdict(report.results, Verdict.WARNING)
    return (
        f"4/4 fine: run {report.meta.run_id}, stato {report.status.value}, "
        f"esiti {_verdicts(report.results)}"
        + (f"; ERRATO in {errati}" if errati else "")
        + (f"; WARNING in {warnings}" if warnings else "")
        + f"; sessioni del modello {report.usage.sessions}, costo {report.usage.cost_usd:.3f} $, "
        f"{report.timings_ms['total'] / 1000:.1f} s"
    )


def run_validation(request: RunRequest, deps: Dependencies, run_dir: Path | None = None) -> Report:
    """Versione sincrona per CLI e script."""
    return asyncio.run(arun_validation(request, deps, run_dir))
