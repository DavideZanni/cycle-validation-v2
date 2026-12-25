"""Esecuzione della pipeline per un profilo: costruisce le dipendenze e lancia il run."""

import asyncio
import hashlib
import re
import threading
import uuid
from collections import Counter, OrderedDict
from collections.abc import Callable, Iterable, Mapping
from concurrent.futures import Future
from dataclasses import replace
from datetime import UTC, datetime
from time import monotonic, perf_counter
from typing import NamedTuple

from chatbot_ai_sdk.logging import get_logger

from cycle_validation import __version__
from cycle_validation.domain.check import Reason, Usage
from cycle_validation.domain.report import Report
from cycle_validation.errors import (
    CycleValidationError,
    KnowledgeError,
    ProfileUnavailableError,
    SourceUnavailableError,
    WrongModuleError,
)
from cycle_validation.kb.port import pinned
from cycle_validation.kb.uploaded import version_of
from cycle_validation.module_kind import DR, switch_to
from cycle_validation.pipeline import (
    Dependencies,
    RunRequest,
    UploadedSheet,
    arun_validation,
)
from cycle_validation.progress import Progress
from cycle_validation.resolve.dr import DrSelectors

logger = get_logger(__name__)

# MG58 (28-11): risultati già calcolati. Quanti se ne tengono e per quanto: le macchine attive
# (registro) possono cambiare durante il giorno, quindi un risultato vale al massimo 6 ore.
REUSE_MAX = 200
REUSE_SECONDS = 6 * 3600


class ResultKey(NamedTuple):
    """Tutto quello che può cambiare un risultato: due richieste con la stessa chiave danno lo
    stesso report."""

    profile: str
    digest: str
    serial: str
    conditions: str
    skip_checks: str
    check_integrity: bool
    knowledge_version: str
    model: str
    prompt_version: str
    tool_version: str
    # i cartellini e i data module caricati: altri file, altro risultato (MG252)
    technical_sheets: str
    data_modules: str


class ResultCache:
    """Gli ultimi risultati, in memoria, per chiave (PDF, profilo, richiesta, conoscenza,
    modello, prompt, versione della v2). Si perdono a ogni riavvio: va bene, è solo un
    risparmio. Si tengono solo i risultati senza errori tecnici."""

    def __init__(self, max_items: int = REUSE_MAX, seconds: float = REUSE_SECONDS) -> None:
        self._items: OrderedDict[ResultKey, tuple[float, Report]] = OrderedDict()
        self._max = max_items
        self._seconds = seconds
        self._lock = threading.Lock()

    def get(self, key: ResultKey) -> Report | None:
        """Il risultato salvato per la chiave, se non è scaduto."""
        with self._lock:
            item = self._items.get(key)
            if item is None:
                return None
            if monotonic() - item[0] > self._seconds:
                del self._items[key]
                return None
            self._items.move_to_end(key)
            return item[1]

    def put(self, key: ResultKey, report: Report) -> None:
        """Salva il risultato; oltre `max_items` toglie il più vecchio."""
        if self._max <= 0:
            return
        with self._lock:
            self._items[key] = (monotonic(), report)
            self._items.move_to_end(key)
            while len(self._items) > self._max:
                self._items.popitem(last=False)


def _digest(request: RunRequest) -> str | None:
    """L'impronta del file (None per un PDF da file), calcolata una volta sola: le prime 8
    cifre riconoscono il caricamento nei log senza il nome del file (che può contenere codici
    veri) e tutta entra nella chiave dei risultati già calcolati."""
    if request.pdf_bytes is None:
        return None
    return hashlib.sha256(request.pdf_bytes).hexdigest()


def _digests(files: Iterable[UploadedSheet]) -> str:
    return ",".join(hashlib.sha256(file.data).hexdigest() for file in files)


_QUOTED = re.compile(r"«[^»]*»")


def _failure(exc: BaseException, request: RunRequest, tag: str) -> str:
    """Il perché di una validazione fallita, per il log. Gli errori previsti hanno il loro
    messaggio (quello che vede l'utente, con l'impronta al posto del nome del file); gli altri
    solo il tipo: il dettaglio lo scrive il gestore degli errori del backend."""
    if isinstance(exc, asyncio.CancelledError):
        return "interrotta (richiesta chiusa dal frontend o servizio fermato)"
    if isinstance(exc, CycleValidationError):
        message = str(exc).replace(request.pdf_name, tag) if request.pdf_name else str(exc)
        # Code review 11-12: nel log niente testo della stampa: né quello tra « », né il
        # dettaglio dopo «(stato): » (l'errore del modello può citare il ciclo).
        safe = _QUOTED.sub("«…»", message)
        head, cut, _ = safe.partition("): ")
        return f"{type(exc).__name__}: {head + ')' if cut else safe}"
    return f"{type(exc).__name__} (errore inatteso)"


def _reusable(report: Report) -> bool:
    """Un risultato con un errore tecnico (rete, servizio) non si riusa: la volta dopo il
    modello potrebbe rispondere."""
    return not report.pipeline_errors and all(
        r.reason is not Reason.ERRORE_TECNICO for r in report.results
    )


class PipelineRunner:
    """`deps_for(profile)` costruisce (o riusa) le dipendenze del profilo. `after_last[profile]`
    si chiama quando finisce l'ultima validazione in corso di quel profilo (MG88: EJ200 cancella
    i suoi testi dal disco)."""

    def __init__(
        self,
        deps_for: Callable[[str], Dependencies],
        cache: ResultCache | None = None,
        after_last: Mapping[str, Callable[[], None]] | None = None,
    ) -> None:
        self._deps_for = deps_for
        self._cache = cache if cache is not None else ResultCache()
        self._after_last = dict(after_last or {})
        self._running: Counter[str] = Counter()
        # profili facoltativi con la conoscenza non valida all'avvio (MG44): profilo → motivo
        self._broken: dict[str, str] = {}
        self._lock = threading.Lock()
        # le validazioni in corso: chi chiede la stessa cosa aspetta la prima e non paga due volte
        self._in_progress: dict[ResultKey, Future[Report | None]] = {}
        self._cleaning = {profile: threading.Lock() for profile in self._after_last}

    def _preload_one(self, profile: str) -> None:
        preload = getattr(self._deps_for(profile).kb, "preload", None)
        if callable(preload):
            preload()

    def preload(self, profiles: Iterable[str], optional: Iterable[str] = ()) -> None:
        """Costruisce le dipendenze dei profili e scarica la loro conoscenza, così la prima
        validazione dopo un riavvio non aspetta S3. Un file non valido ferma qui, con il nome.

        MG44 (27-11 notte): per i profili `optional` (EJ200) una conoscenza non valida non ferma
        il servizio: quel profilo si spegne e MOS e DR partono lo stesso. Si riprova alla prima
        richiesta di quel profilo (la conoscenza può essere stata ripubblicata)."""
        skip = set(optional)
        for profile in profiles:
            try:
                self._preload_one(profile)
            except (KnowledgeError, SourceUnavailableError) as exc:
                if profile not in skip:
                    raise
                with self._lock:
                    self._broken[profile] = type(exc).__name__
                logger.warning("Profilo %s spento: conoscenza non valida all'avvio", profile)

    def _check_available(self, profile: str) -> None:
        """Se il profilo è spento (conoscenza non valida all'avvio) riprova a leggerla:
        `ProfileUnavailableError` se non va ancora. Può scaricare da S3: si chiama in un thread."""
        with self._lock:
            broken = self._broken.get(profile)
        if broken is None:
            return
        try:
            self._preload_one(profile)
        except (KnowledgeError, SourceUnavailableError) as exc:
            raise ProfileUnavailableError(
                f"Profilo '{profile}' spento: la sua conoscenza non è valida "
                f"({type(exc).__name__}). Gli altri profili funzionano."
            ) from exc
        with self._lock:
            self._broken.pop(profile, None)
        logger.warning("Profilo %s di nuovo attivo", profile)

    @property
    def broken(self) -> dict[str, str]:
        """I profili spenti all'avvio (profilo → tipo di errore)."""
        with self._lock:
            return dict(self._broken)

    def _key(
        self, profile: str, request: RunRequest, deps: Dependencies, digest: str | None
    ) -> ResultKey | None:
        """La chiave del risultato: None se la richiesta non si può riusare (PDF da file)."""
        if digest is None:
            return None
        # MG260: con i documenti caricati la conoscenza è quella, non l'ingestionata
        kb = pinned(deps.kb)
        version = version_of(d.data for d in request.documents) if request.documents else kb.version
        selectors = request.selectors
        return ResultKey(
            profile=profile,
            digest=digest,
            serial=repr(selectors.serial_number if selectors else None),
            conditions=repr(list(selectors.conditions) if selectors else None),
            skip_checks=",".join(sorted(str(c) for c in request.skip_checks)),
            check_integrity=request.check_integrity,
            knowledge_version=version,
            model=deps.settings.agent.model,
            prompt_version=deps.prompt_version,
            tool_version=__version__,
            technical_sheets=_digests(request.technical_sheets),
            data_modules=_digests(request.data_modules),
        )

    async def run(self, profile: str, request: RunRequest) -> Report:
        """Valida il ciclo, o ridà il risultato già calcolato per la stessa richiesta.

        Log del caricamento: una riga per passo, tutte con «Ciclo <impronta>:», così si segue
        un caricamento anche quando ce ne sono altri insieme (0/4 inizio … 4/4 fine, oppure
        FALLITA con il motivo)."""
        # profilo spento: lo dice già il gestore degli errori; può riprovare a leggere da S3
        await asyncio.to_thread(self._check_available, profile)
        began = perf_counter()
        digest = await asyncio.to_thread(_digest, request)
        tag = digest[:8] if digest is not None else uuid.uuid4().hex[:8]

        def progress(message: str) -> None:
            logger.info("Ciclo %s: %s", tag, message)

        size = f", {len(request.pdf_bytes) / 1024:.0f} KB" if request.pdf_bytes is not None else ""
        if request.technical_sheets or request.data_modules:
            size += (
                f", cartellini {len(request.technical_sheets)}, "
                f"data module {len(request.data_modules)}"
            )
        if request.documents:
            total = sum(len(document.data) for document in request.documents)
            size += f", documenti {len(request.documents)} ({total / 1024 / 1024:.1f} MB)"
        with self._lock:
            others = sum(self._running.values())
        progress(
            f"0/4 caricamento ricevuto ({profile}{size}); altre validazioni in corso: {others}"
        )
        try:
            return await self._run_right_kind(profile, request, began, progress, digest)
        except BaseException as exc:
            logger.warning(
                "Ciclo %s: FALLITA dopo %.1f s: %s",
                tag,
                perf_counter() - began,
                _failure(exc, request, tag),
            )
            raise

    async def _run_right_kind(
        self,
        profile: str,
        request: RunRequest,
        began: float,
        progress: Progress,
        digest: str | None,
    ) -> Report:
        """`_run`; se la stampa è un MOS e si è scelto DR, o viceversa, continua con il tipo
        giusto invece di far ricominciare. Il report ricorda la scelta (`chosen_profile`)."""
        try:
            return await self._run(profile, request, began, progress, digest)
        except WrongModuleError as exc:
            right = switch_to(profile, exc.detected)
            if right is None:
                raise
            read = exc.read
        progress(f"   scelto {profile}, ma la stampa è {right}: si continua come {right}")
        await asyncio.to_thread(self._check_available, right)
        # serial number e condition valgono solo per un DR: per chi aveva scelto MOS sono vuoti
        selectors = DrSelectors() if right == DR else None
        request = replace(request, selectors=selectors, read=read)
        report = await self._run(right, request, began, progress, digest)
        meta = report.meta.model_copy(update={"chosen_profile": profile})
        return report.model_copy(update={"meta": meta})

    async def _run(
        self,
        profile: str,
        request: RunRequest,
        began: float,
        progress: Progress,
        digest: str | None,
    ) -> Report:
        """`run` senza il log di inizio e di errore: riusa un risultato o valida."""
        deps = self._deps_for(profile)
        key = await asyncio.to_thread(self._key, profile, request, deps, digest)
        saved = self._cache.get(key) if key is not None else None
        first: Future[Report | None] | None = None
        if saved is None and key is not None:
            with self._lock:
                same = self._in_progress.get(key)
                if same is None:
                    first = self._in_progress[key] = Future()
            if same is not None:
                progress("   uguale a una validazione in corso: si aspetta il suo risultato")
                # `shield`: chi aspetta può andarsene, l'altra validazione continua
                saved = await asyncio.shield(asyncio.wrap_future(same))
        if saved is not None:
            # MG58: stesso PDF, stessa richiesta e stessa conoscenza. Stessi esiti; il run è
            # nuovo (id, ora, nome del file) e non costa niente.
            reused = saved.model_copy(
                update={
                    "meta": saved.meta.model_copy(
                        update={
                            "run_id": uuid.uuid4().hex[:12],
                            "started_at": datetime.now(UTC),
                            "pdf_name": request.pdf_name,
                        }
                    ),
                    "usage": Usage(),
                    "timings_ms": {"total": round((perf_counter() - began) * 1000)},
                }
            )
            progress(
                f"4/4 fine: risultato riusato (MG58), run {reused.meta.run_id} uguale a "
                f"{saved.meta.run_id}, stato {saved.status.value}, costo 0 $"
            )
            return reused
        shared: Report | None = None
        try:
            report = await self._validate(profile, request, deps, progress)
            if key is not None and report.meta.knowledge_version == key.knowledge_version:
                shared = report  # vale per chi l'ha chiesta nello stesso momento
                if _reusable(report):
                    self._cache.put(key, report)
            return report
        finally:
            if key is not None and first is not None:
                with self._lock:
                    del self._in_progress[key]
                # None (errore, richiesta annullata): chi aspettava fa la sua validazione
                first.set_result(shared)

    async def _validate(
        self, profile: str, request: RunRequest, deps: Dependencies, progress: Progress
    ) -> Report:
        """La validazione; dopo l'ultima in corso del profilo fa la pulizia (`after_last`)."""
        with self._lock:
            self._running[profile] += 1
        try:
            if profile in self._after_last:
                await asyncio.to_thread(self._wait_cleaning, profile)
            return await arun_validation(request, deps, progress=progress)
        finally:
            with self._lock:
                self._running[profile] -= 1
                last = not self._running[profile]
            if last and profile in self._after_last:
                # in un thread: cancellare i file non deve fermare le altre richieste
                await asyncio.to_thread(self._clean, profile)

    def _wait_cleaning(self, profile: str) -> None:
        """Una validazione che parte mentre si pulisce aspetta la fine, poi riscrive i testi che le
        servono. È già contata in `_running`: da qui in poi nessuna pulizia comincia."""
        with self._cleaning[profile]:
            pass

    def _clean(self, profile: str) -> None:
        """La pulizia dopo l'ultima validazione; niente se intanto ne è partita un'altra."""
        with self._cleaning[profile]:
            with self._lock:
                if self._running[profile]:
                    return
            try:
                self._after_last[profile]()
            except OSError:
                logger.warning("Pulizia dopo il profilo %s non riuscita", profile)
