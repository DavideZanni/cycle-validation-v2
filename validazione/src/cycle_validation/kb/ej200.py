"""Knowledge base EJ200: catalogo delle pubblicazioni e testo dei documenti, entrambi su S3.

I documenti EJ200 non si cercano per similarità: il codice citato (RN, EF, RDR) si risolve
nel catalogo e il testo è un markdown a righe, con marcatori di pagina, all'oggetto
`<text_prefix><document_id>/<content_hash>.md` dello store. Il catalogo ha un TTL e un errore di lettura non viene
memorizzato come catalogo valido. Le targhe sono i dati TM condivisi con i profili civili.

Con `pointer_key` il catalogo si legge dalla versione indicata da `current.json`
(`<versione>/catalog.json`) e ogni voce ricorda il prefisso dei testi della sua versione:
una validazione che ha già trovato una voce ne legge il testo anche dopo un cambio di versione.
Accanto c'è `uncertainty.json` (facoltativo): le voci scelte tra copie diverse con lo stesso
codice e issue, con il motivo. È un'aggiunta: se non si legge, o cita una voce assente dal
catalogo, quella parte si ignora con un avviso nel log e il catalogo resta usabile.
"""

import json
import math
import re
import shutil
import threading
import time
import uuid
from collections.abc import Callable, Iterable, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Literal, Protocol

from chatbot_ai_sdk.logging import get_logger
from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from cycle_validation.errors import KnowledgeError, SourceUnavailableError
from cycle_validation.kb.documents import digest, file_name, fold_lines, page_of, page_text
from cycle_validation.kb.pointer import read_pointer
from cycle_validation.kb.port import (
    CodeHit,
    DocumentInfo,
    DrRecommendation,
    MachineTagEntry,
    ProcessSheetEntry,
    TaskLocation,
)
from cycle_validation.kb.stores import InMemoryObjectStore, ObjectNotFoundError, ObjectStore
from cycle_validation.kb.structured import StructuredData, StructuredLayout, load_structured
from cycle_validation.recent import Recent
from cycle_validation.text import normalize_code, squash

log = get_logger(__name__)

DEFAULT_CATALOG_KEY = "Manufacturing AI/exports/ej200_publication/catalog.json"
DEFAULT_TEXT_PREFIX = "Manufacturing AI/exports/ej200_publication/text/"
DEFAULT_TTL_S = 300.0
# Dentro la cartella di una versione pubblicata da knowledge-index.
POINTER_CATALOG = "catalog.json"
POINTER_TEXTS = "text/"
POINTER_UNCERTAINTY = "uncertainty.json"
# Campi che imposta questo codice, mai il file del catalogo.
_DERIVED = frozenset({"text_prefix", "uncertain"})


def base_code(code: str, issue: str | None) -> str:
    """Il codice della pubblicazione senza la issue: il catalogo pubblicato scrive
    `"code": "EJ00000X-02", "issue": "02"`, ma le issue della stessa pubblicazione devono
    avere lo stesso codice (`EJ00000X`), altrimenti diventano pubblicazioni diverse."""
    if issue:
        suffix = f"-{normalize_code(issue)}"
        if normalize_code(code).endswith(suffix) and len(code.strip()) > len(suffix):
            return code.strip()[: -len(suffix)].rstrip(" -")
    return code


class CatalogEntry(BaseModel):
    """Una issue di una pubblicazione. `code` raggruppa le issue; `references` sono i nomi
    con cui i cicli la citano (più codici per lo stesso nome = riferimento ambiguo)."""

    model_config = ConfigDict(extra="ignore")

    code: str
    kind: str
    issue: str | None = None
    document_id: str
    content_hash: str
    title: str = ""
    published: bool = True
    partial: bool = False
    references: list[str] = Field(default_factory=list)
    # Lo imposta il catalogo letto da un puntatore, mai il file: dove stanno i testi.
    text_prefix: str | None = None
    # Da `uncertainty.json` della stessa versione, mai dal file del catalogo.
    uncertain: tuple[str, ...] = ()

    @model_validator(mode="after")
    def _code_without_issue(self) -> "CatalogEntry":
        self.code = base_code(self.code, self.issue)
        return self

    @property
    def key(self) -> str:
        return f"{self.code}-{self.issue}" if self.issue else self.code


def parse_catalog(raw: bytes) -> list[CatalogEntry]:
    """Legge il catalogo EJ200 (JSON) nelle sue voci."""
    try:
        loaded = json.loads(raw)
        if isinstance(loaded, dict):
            loaded = loaded.get("publications", loaded.get("documents", []))
        return [
            CatalogEntry.model_validate(
                {k: v for k, v in item.items() if k not in _DERIVED}
                if isinstance(item, dict)
                else item
            )
            for item in loaded
        ]
    except (json.JSONDecodeError, ValidationError, TypeError) as exc:
        raise KnowledgeError(f"Catalogo EJ200 non valido: {type(exc).__name__}") from exc


class _UncertainEntry(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: str
    issue: str | None = None
    document_id: str
    reasons: list[str] = Field(min_length=1)


class _Uncertainty(BaseModel):
    model_config = ConfigDict(extra="forbid")

    format: Literal[1]
    catalog: list[_UncertainEntry] = Field(default_factory=list)


def _entry_key(code: str, issue: str | None, document_id: str) -> tuple[str, str, str]:
    return normalize_code(base_code(code, issue)), issue or "", document_id


def with_uncertainty(entries: list[CatalogEntry], raw: bytes) -> list[CatalogEntry]:
    """Le voci con i motivi di `uncertainty.json`. File non valido: voci invariate; voce
    assente dal catalogo: saltata. In entrambi i casi un avviso nel log."""
    try:
        doubts = _Uncertainty.model_validate_json(raw)
    except ValidationError as exc:
        log.warning("%s EJ200 ignorato: %s", POINTER_UNCERTAINTY, type(exc).__name__)
        return entries
    known = {_entry_key(e.code, e.issue, e.document_id) for e in entries}
    reasons: dict[tuple[str, str, str], set[str]] = {}
    for item in doubts.catalog:
        key = _entry_key(item.code, item.issue, item.document_id)
        if key not in known:
            log.warning(
                "%s: la voce %s issue %s (%s) non è nel catalogo, ignorata.",
                POINTER_UNCERTAINTY,
                item.code,
                item.issue or "n/d",
                item.document_id,
            )
            continue
        reasons.setdefault(key, set()).update(item.reasons)
    return [
        entry.model_copy(update={"uncertain": tuple(sorted(found))})
        if (found := reasons.get(_entry_key(entry.code, entry.issue, entry.document_id)))
        else entry
        for entry in entries
    ]


class Ej200Catalog:
    """Catalogo in cache con TTL. Un errore di lettura non viene memorizzato."""

    def __init__(
        self,
        store: ObjectStore,
        key: str = DEFAULT_CATALOG_KEY,
        ttl_s: float = DEFAULT_TTL_S,
        clock: Callable[[], float] = time.monotonic,
        *,
        pointer_key: str | None = None,
        entries: Sequence[CatalogEntry] | None = None,
    ) -> None:
        """`entries`: un catalogo già in memoria, che non si rilegge mai (MG260)."""
        self._store, self._key, self._ttl, self._clock = store, key, ttl_s, clock
        self._pointer_key = pointer_key
        self._version: str | None = None
        self._entries: list[CatalogEntry] | None = None
        self._by_name: dict[str, list[CatalogEntry]] = {}
        self._by_compact: dict[str, list[CatalogEntry]] = {}
        self._loaded_at = 0.0
        self._lock = threading.Lock()
        if entries is not None:
            self._ttl = math.inf
            self._use(list(entries))

    def _current(self) -> list[CatalogEntry]:
        """Catalogo valido, ricaricato se scaduto. Da chiamare con il lock preso."""
        fresh = self._entries is not None and self._clock() - self._loaded_at < self._ttl
        if not fresh:
            key, version, text_prefix, doubts_key = self._key, None, None, None
            if self._pointer_key is not None:
                try:
                    pointer = read_pointer(self._store, self._pointer_key)
                except KnowledgeError as exc:
                    raise SourceUnavailableError(str(exc)) from exc
                key = pointer.prefix + POINTER_CATALOG
                version, text_prefix = pointer.version, pointer.prefix + POINTER_TEXTS
                doubts_key = pointer.prefix + POINTER_UNCERTAINTY
            try:
                raw = self._store.get_bytes(key)
            except ObjectNotFoundError as exc:
                raise SourceUnavailableError(f"Catalogo EJ200 non trovato: {key}") from exc
            try:
                entries = parse_catalog(raw)
                if doubts_key is not None:
                    entries = self._with_doubts(entries, doubts_key)
            except KnowledgeError as exc:
                raise SourceUnavailableError(str(exc)) from exc
            if text_prefix is not None:
                entries = [
                    entry.model_copy(update={"text_prefix": text_prefix}) for entry in entries
                ]
            if self._entries is None or version != self._version:
                # solo versione e conteggi: i codici EJ200 non vanno nel log
                log.info("Catalogo EJ200 letto: versione %s, %d voci", version or "-", len(entries))
            self._version = version
            self._use(entries)
        assert self._entries is not None
        return self._entries

    def _use(self, entries: list[CatalogEntry]) -> None:
        """Il catalogo in uso, con l'indice per nome (codice e riferimenti) nell'ordine del catalogo:
        una ricerca non riscorre tutte le voci. Si ricostruisce solo a ogni ricarica."""
        by_name: dict[str, list[CatalogEntry]] = {}
        by_compact: dict[str, list[CatalogEntry]] = {}
        for entry in entries:
            names = {normalize_code(entry.code), *map(normalize_code, entry.references)}
            for name in names:
                by_name.setdefault(name, []).append(entry)
            for compact in {compact_code(name) for name in names} - {""}:
                by_compact.setdefault(compact, []).append(entry)
        self._entries, self._by_name, self._by_compact = entries, by_name, by_compact
        self._loaded_at = self._clock()

    def _with_doubts(self, entries: list[CatalogEntry], key: str) -> list[CatalogEntry]:
        try:
            raw = self._store.get_bytes(key)
        except ObjectNotFoundError:
            return entries  # versione senza incertezze (o scritta prima che esistessero)
        return with_uncertainty(entries, raw)

    @property
    def version(self) -> str | None:
        """Versione del puntatore del catalogo in uso; None senza puntatore."""
        if self._pointer_key is None:
            return None
        with self._lock:
            self._current()
            return self._version

    def entries(self) -> list[CatalogEntry]:
        with self._lock:
            return list(self._current())

    def find(self, name: str) -> list[CatalogEntry]:
        """Le voci con questo nome; se non ce ne sono, quelle con lo stesso nome senza spazi,
        trattini, barre e punti (28-11: la prima prova EJ200 sul PC dava la fonte assente su
        tutte le stampe; il ciclo e il catalogo possono scrivere lo stesso codice con
        separatori diversi). Più pubblicazioni con lo stesso nome restano un riferimento
        ambiguo, deciso da chi risolve."""
        with self._lock:
            self._current()
            found = self._by_name.get(normalize_code(name))
            if found:
                return list(found)
            return list(self._by_compact.get(compact_code(name), ()))

    def similar(self, name: str) -> list[CatalogEntry]:
        """MG91: le voci con un codice (o un riferimento) che differisce da `name` di un solo
        carattere, cambiato, tolto o aggiunto. Si guarda anche il nome senza la issue
        attaccata. Si chiama solo quando la fonte non c'è: niente tempo in più sugli altri."""
        wanted = {compact_code(name)}
        if (parts := _CODE_AND_ISSUE.fullmatch(name.strip())) is not None:
            wanted.add(compact_code(parts.group("code")))
        wanted.discard("")
        with self._lock:
            self._current()
            found: list[CatalogEntry] = []
            for have, entries in self._by_compact.items():
                if any(one_edit_apart(have, want) for want in wanted):
                    found.extend(e for e in entries if e not in found)
            return found


class Originals(Protocol):
    """MG217: i PDF originali (`ingest/originals.py`). Con document_id, codice e issue, pagina e
    testo della pagina: le sue immagini o le sue righe, None se il PDF non si trova."""

    def page(
        self, document_id: str, key: str, page: int, text: str
    ) -> list[tuple[bytes, str]] | None: ...

    def rows(self, document_id: str, key: str, page: int, text: str) -> list[str] | None: ...


class Ej200KnowledgeBase:
    """La conoscenza EJ200: catalogo e testi delle pubblicazioni su S3, targhe dalla civile."""

    def __init__(
        self,
        version: str,
        catalog: Ej200Catalog,
        workdir: Path,
        store: ObjectStore,
        layout: StructuredLayout | None = None,
        *,
        text_prefix: str = DEFAULT_TEXT_PREFIX,
        tags: Callable[[], Sequence[MachineTagEntry]] | None = None,
        originals: Originals | None = None,
        hints: bool = True,
    ) -> None:
        """`hints`: se manca un documento propone quello con il codice a un carattere."""
        self._hints = hints
        self._originals = originals
        self._version = version
        self._catalog = catalog
        self._workdir = workdir
        self._store = store
        self._layout = layout or StructuredLayout(sp=None, dr=None)
        self._text_prefix = text_prefix
        self._tag_source = tags  # targhe da un'altra conoscenza (quella civile pubblicata)
        self._lock = threading.Lock()
        self._documents: dict[str, DocumentInfo] = {}
        self._building: dict[str, threading.Lock] = {}
        self._data: StructuredData | None = None
        # MG189: dove si è già cercato un codice, per versione del catalogo
        self._elsewhere: Recent[tuple[str, str], list[CodeHit]] = Recent(_KEPT_CODES)

    @property
    def version(self) -> str:
        return self._catalog.version or self._version

    def preload(self) -> None:
        """Verifica che catalogo e dati TM siano leggibili: altrimenti il run non parte."""
        try:
            self._catalog.entries()
        except SourceUnavailableError as exc:
            raise KnowledgeError(str(exc)) from exc
        if self._tag_source is not None:
            try:
                self._tag_source()
            except SourceUnavailableError as exc:
                raise KnowledgeError(str(exc)) from exc
            return
        with self._lock:
            self._structured()

    def forget(self) -> None:
        """MG88: cancella dal disco i testi EJ200 scritti per le validazioni e li dimentica (alla
        prossima si rileggono da S3). Il servizio la chiama quando nessuna validazione EJ200
        sta leggendo, all'avvio e all'uscita: sul PC non resta niente di EJ200."""
        with self._lock:
            self._documents.clear()
            self._building.clear()
            shutil.rmtree(self._workdir / "ej200", ignore_errors=True)

    def only_with(
        self,
        version: str,
        entries: Sequence[CatalogEntry],
        texts: Mapping[str, str],
        originals: Originals,
    ) -> "Ej200KnowledgeBase":
        """MG260: una conoscenza con i soli documenti dati (`texts`: document_id → testo) e le
        targhe di questa. Ha una cartella sua, da togliere con `discard`: due validazioni insieme
        non vedono mai i documenti l'una dell'altra."""
        store = InMemoryObjectStore(
            {
                f"{DEFAULT_TEXT_PREFIX}{e.document_id}/{e.content_hash}.md": texts[e.document_id]
                for e in entries
            }
        )
        return Ej200KnowledgeBase(
            version,
            Ej200Catalog(store, entries=entries),
            # dentro la cartella che `forget` svuota: niente resta nemmeno dopo un arresto forzato
            self._workdir / "ej200" / "caricati" / uuid.uuid4().hex[:8],
            store,
            tags=self._tags,
            originals=originals,
            hints=False,
        )

    def discard(self) -> None:
        """MG260: toglie la cartella di una conoscenza fatta con `only_with`."""
        with self._lock:
            self._documents.clear()
            shutil.rmtree(self._workdir, ignore_errors=True)

    def catalog_entries(self) -> list[CatalogEntry]:
        """Le voci del catalogo in uso."""
        return self._catalog.entries()

    def _structured(self) -> StructuredData:
        if self._data is None:
            self._data = load_structured(self._store, self._layout)
        return self._data

    def _materialize(self, entry: CatalogEntry, *, full: bool) -> DocumentInfo:
        """Il documento scritto su disco, una volta sola: con il testo (`full`) o con un
        segnaposto."""
        cache_key = f"{entry.key}|{entry.content_hash}|{full}"
        with self._lock:
            cached = self._documents.get(cache_key)
            if cached is not None:
                return cached
            building = self._building.setdefault(cache_key, threading.Lock())
        # Un lock per documento: chi arriva mentre un altro lo sta scrivendo aspetta e riusa
        # il risultato, senza una seconda lettura del testo e senza due scritture dello
        # stesso file. Documenti diversi non si aspettano tra loro.
        with building:
            with self._lock:
                cached = self._documents.get(cache_key)
            if cached is not None:
                return cached
            info = self._write(entry, cache_key, full=full)
            with self._lock:
                self._documents[cache_key] = info
            return info

    def _write(self, entry: CatalogEntry, cache_key: str, *, full: bool) -> DocumentInfo:
        # Una cartella per issue, contenuto e forma (testo o segnaposto): chi sta leggendo il
        # file non se lo vede cambiare quando il catalogo si aggiorna. Il nome resta la chiave.
        path = self._workdir / "ej200" / digest(cache_key) / file_name(entry.key)
        path.parent.mkdir(parents=True, exist_ok=True)
        if full:
            body = self._read_text(entry) or f"{entry.title or entry.code}: nessun testo su S3."
        else:
            body = f"{entry.code} issue {entry.issue or 'n/d'}: testo non caricato."
        path.write_text(f"{body}\n", encoding="utf-8")
        return DocumentInfo(
            key=entry.key,
            path=path,
            version=entry.issue,
            title=entry.title,
            code=entry.code,
            kind=entry.kind,
            published=entry.published,
            partial=entry.partial,
            uncertain=entry.uncertain,
        )

    def _text_or_none(self, entry: CatalogEntry) -> str | None:
        """MG189: il testo per la ricerca in tutto il catalogo; None se S3 non risponde (la
        ricerca è un'aggiunta: una pubblicazione non letta non ferma il controllo)."""
        try:
            return self._read_text(entry)
        except Exception as exc:  # qualunque errore di S3 su una sola voce
            log.warning(
                "Pubblicazione EJ200 non letta nella ricerca dei codici: %s", type(exc).__name__
            )
            return None

    def _read_text(self, entry: CatalogEntry) -> str:
        prefix = entry.text_prefix or self._text_prefix
        key = f"{prefix}{entry.document_id}/{entry.content_hash}.md"
        try:
            data = self._store.get_bytes(key)
        except ObjectNotFoundError:
            return ""
        # un carattere non valido non deve fermare la validazione: diventa «�», il resto si legge
        text = data.decode("utf-8", errors="replace")
        if "\ufffd" in text:
            log.warning("Testo EJ200 %s con caratteri non validi", entry.content_hash[:8])
        return text.rstrip("\n")

    def find_manuals(self, manual: str) -> list[DocumentInfo]:
        entries = self._catalog.find(manual) or self._by_code_and_issue(manual)
        latest = _latest_published(entries)
        return [self._materialize(entry, full=latest.get(entry.code) is entry) for entry in entries]

    def page_views(self, document: DocumentInfo, page: int) -> list[tuple[bytes, str]] | None:
        """MG217: la pagina del PDF originale di un documento già letto, per i suoi disegni."""
        return self._original(document, page, self._originals.page) if self._originals else None

    def page_rows(self, document: DocumentInfo, page: int) -> list[str] | None:
        """MG220: le righe della pagina nel PDF originale, come si vedono."""
        return self._original(document, page, self._originals.rows) if self._originals else None

    def _original[T](
        self, document: DocumentInfo, page: int, read: Callable[[str, str, int, str], T | None]
    ) -> T | None:
        text = page_text(document.path, page)
        for entry in self._catalog.entries():
            if entry.key == document.key:
                found = read(entry.document_id, entry.key, page, text)
                if found is not None:
                    return found
        return None

    def _by_code_and_issue(self, manual: str) -> list[CatalogEntry]:
        """Il ciclo può citare una pubblicazione con la issue attaccata al codice
        (`<codice>-01`) mentre il catalogo ha codice e issue separati: se il nome intero non
        c'è, si prova codice + issue. Solo le voci di quella issue, nessuna supposizione."""
        match = _CODE_AND_ISSUE.fullmatch(manual.strip())
        if match is None:
            return []
        issue = match.group("issue")
        return [
            entry
            for entry in self._catalog.find(match.group("code"))
            if entry.issue is not None and _same_issue(entry.issue, issue)
        ]

    def similar_codes(self, manual: str, limit: int = 3) -> list[str]:
        """MG91: i codici del catalogo a un carattere da quello citato, per dire «forse
        intendevi…» quando la fonte non c'è. Con i soli documenti caricati no: due RN vicine hanno
        spesso un carattere di differenza, e quello che manca si dice già in alto (MG260)."""
        if not self._hints:
            return []
        codes = dict.fromkeys(entry.code for entry in self._catalog.similar(manual))
        return sorted(codes)[:limit]

    def codes_elsewhere(
        self, patterns: dict[str, re.Pattern[str]], skip: set[str]
    ) -> dict[str, list[CodeHit]]:
        """MG189: dove compaiono i codici nell'ultima issue pubblicata di ogni pubblicazione
        del catalogo, tranne quelle con la chiave in `skip` (i documenti citati, già cercati).
        I testi si leggono da S3 in memoria, in parallelo, senza scriverli su disco (MG88).
        Si ricorda solo dove sta ogni codice, per la versione del catalogo; se una
        pubblicazione non si legge, il risultato non si ricorda e si riprova la volta dopo."""
        version = self.version
        known = {
            code: hits
            for code, pattern in patterns.items()
            if (hits := self._elsewhere.get((version, pattern.pattern), None)) is not None
        }
        todo = {code: pattern for code, pattern in patterns.items() if code not in known}
        if todo:
            known |= self._search_catalog(version, todo)
        return {code: [hit for hit in known[code] if hit.key not in skip] for code in patterns}

    def _search_catalog(
        self, version: str, patterns: dict[str, re.Pattern[str]]
    ) -> dict[str, list[CodeHit]]:
        """La ricerca vera di `codes_elsewhere`: legge tutte le pubblicazioni e, se ci sono tutte,
        ricorda dove sta ogni codice."""
        chosen = list(_latest_published(self._catalog.entries()).values())
        started = time.monotonic()
        found: dict[str, list[CodeHit]] = {code: [] for code in patterns}
        unread = 0
        with ThreadPoolExecutor(max_workers=_SEARCH_WORKERS) as pool:
            texts = pool.map(self._text_or_none, chosen)
            for entry, text in zip(chosen, texts, strict=True):
                if text is None:
                    unread += 1
                    continue
                for code, page, written, marking in _hits(text, patterns):
                    found[code].append(
                        CodeHit(
                            key=entry.key,
                            kind=entry.kind,
                            page=page,
                            written=written,
                            marking=marking,
                        )
                    )
        # solo conteggi: i codici EJ200 non vanno nel log
        log.info(
            "Codici cercati in tutto il catalogo EJ200: %d codici, %d pubblicazioni "
            "(%d non lette), trovati %d, %.1f s",
            len(patterns),
            len(chosen),
            unread,
            sum(1 for hits in found.values() if hits),
            time.monotonic() - started,
        )
        if not unread:
            for code, pattern in patterns.items():
                self._elsewhere.put((version, pattern.pattern), found[code])
        return found

    def find_task(self, manual: str, task: str) -> TaskLocation | None:
        return None  # EJ200: i riferimenti sono pubblicazioni intere, non task

    def find_task_in_kind(self, kind: str, task: str) -> TaskLocation | None:
        return None

    def find_machine_tag(self, tag: str) -> MachineTagEntry | None:
        wanted = normalize_code(tag)
        return next((t for t in self._tags() if normalize_code(t.tag) == wanted), None)

    def _tags(self) -> Sequence[MachineTagEntry]:
        if self._tag_source is not None:
            try:
                return self._tag_source()
            except KnowledgeError as exc:
                raise SourceUnavailableError(str(exc)) from exc
        with self._lock:
            try:
                return self._structured().machine_tags
            except KnowledgeError as exc:
                raise SourceUnavailableError(str(exc)) from exc

    def find_process_sheet(self, code: str) -> ProcessSheetEntry | None:
        return None  # le schede EJ200 non si verificano

    def find_dr_recommendations(self, serial_number: str) -> list[DrRecommendation]:
        return []

    def stats(self) -> dict[str, int]:
        entries = self._catalog.entries()
        return {
            "pubblicazioni": len({e.code for e in entries}),
            "issue": len(entries),
            "targhe": len(self._tags()),
        }


_SEARCH_WORKERS = 8
_KEPT_CODES = 5000  # codici di cui si ricorda dove stanno


# MG215: il testo parla di marcatura; non i segni di lavorazione («tool marks»)
_ABOUT_MARKING = re.compile(
    r"\bmarking\b|\bre-?mark|\bmark(?:ed)?\b.{0,40}\b(?:numbers?|no|rdr|p/?n|s/?n|parts?)\b|"
    r"\bvibro|\bengrav|\bmarca(?:re|tura)\b",
    re.IGNORECASE,
)
_NEAR = 3


def _hits(
    text: str, patterns: dict[str, re.Pattern[str]]
) -> list[tuple[str, int | None, str, bool]]:
    """(codice, pagina, codice come lo scrive il testo, vicino si parla di marcatura) per la prima
    volta che ogni codice compare nel testo, normalizzato come i documenti citati (`folded_text`).
    La marcatura si cerca vicino a ogni punto in cui c'è il codice."""
    lines = text.splitlines()
    folded = fold_lines(lines)
    rows = folded.split("\n")

    def near_marking(at: int) -> bool:
        line = folded.count("\n", 0, at)
        near = " ".join(rows[max(line - _NEAR, 0) : line + _NEAR + 1])
        return _ABOUT_MARKING.search(near) is not None

    out: list[tuple[str, int | None, str, bool]] = []
    for code, pattern in patterns.items():
        match = pattern.search(folded)
        if match is None:
            continue
        line = folded.count("\n", 0, match.start())
        page = page_of(lines, line)
        marking = any(near_marking(other.start()) for other in pattern.finditer(folded))
        out.append((code, page, squash(match.group(0)), marking))
    return out


def one_edit_apart(a: str, b: str) -> bool:
    """Due codici uguali tranne un carattere cambiato, tolto o aggiunto: dice se la fonte
    della stampa è un codice cambiato (o scritto male) o una pubblicazione che manca."""
    if a == b or abs(len(a) - len(b)) > 1 or min(len(a), len(b)) < 4:
        return False
    if len(a) == len(b):
        return sum(x != y for x, y in zip(a, b, strict=True)) == 1
    short, long = sorted((a, b), key=len)
    return any(long[:i] + long[i + 1 :] == short for i in range(len(long)))


def compact_code(value: str) -> str:
    """Il codice con solo lettere e cifre: `RN-100`, `RN 100`, `RN/100` → `RN100`."""
    return re.sub(r"[^0-9A-Z]", "", normalize_code(value))


# `<codice>-<issue>`: la issue è l'ultimo pezzo dopo un trattino, corto (01, 2, A).
_CODE_AND_ISSUE = re.compile(r"(?P<code>.+?)\s*[-\u2010-\u2015]\s*(?P<issue>[0-9A-Za-z]{1,3})")


def _same_issue(left: str, right: str) -> bool:
    """`01` e `1` sono la stessa issue; le lettere si confrontano come codici."""
    if left.strip().isdigit() and right.strip().isdigit():
        return int(left) == int(right)
    return normalize_code(left) == normalize_code(right)


def _issue_key(issue: str | None) -> tuple[tuple[int, ...], int, str]:
    """Per ordinare le issue: i loro numeri. Senza numeri le lettere, come le revisioni di un disegno
    (A, B, … Z, AA); una issue con un numero viene dopo una di sole lettere."""
    numbers = tuple(int(n) for n in re.findall(r"\d+", issue or ""))
    letters = "" if numbers else compact_code(issue or "")
    return numbers, len(letters), letters


def _latest_published(entries: Iterable[CatalogEntry]) -> dict[str, CatalogEntry]:
    """Per ogni codice, la voce pubblicata con la issue più alta (a parità, la prima)."""
    latest: dict[str, CatalogEntry] = {}
    for entry in entries:
        if not entry.published:
            continue
        best = latest.get(entry.code)
        if best is None or _issue_key(entry.issue) > _issue_key(best.issue):
            latest[entry.code] = entry
    return latest
