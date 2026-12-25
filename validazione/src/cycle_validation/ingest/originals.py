"""Il PDF originale di una pubblicazione EJ200 su S3, per guardarne un disegno (MG217).

Il catalogo dice solo il nome del documento (`document_id`), non dove sta il PDF. Si cerca per
nome tra i PDF delle cartelle date e si accetta solo se la pagina ha lo stesso testo di quella
della conoscenza: un PDF sbagliato non si guarda mai. Tutto in memoria, niente su disco (MG88)."""

import re
import threading
import time
from collections.abc import Callable, Sequence

from cycle_validation.errors import IngestError, SourceUnavailableError
from cycle_validation.ingest.document import page_views
from cycle_validation.ingest.pdf import PDFIUM_LOCK, broken_page, open_pdf, visual_rows
from cycle_validation.kb.stores import ObjectNotFoundError, ObjectStore
from cycle_validation.recent import Recent

# Le copie lette dall'ingestion in QA, poi gli originali per tipo (RDR, RN, EF = RI)
DEFAULT_ORIGINALS = (
    "Manufacturing AI/ingestion-v2-test-qa/",
    "Manufacturing AI/raw/RDR",
    "Manufacturing AI/raw/RN/",
    "Manufacturing AI/raw/EF/",
)
DEFAULT_TTL_S = 600.0

Views = list[tuple[bytes, str]]

_HASH = re.compile(r"-[0-9a-f]{8,}$")
_REVISION = re.compile(r"_rev(\d+)$", re.IGNORECASE)
_CUT = 80  # l'ingestion taglia qui il nome nel document_id
_NOT_ALNUM = re.compile(r"[^a-z0-9]+")
_WORD = re.compile(r"[a-z0-9]{4,}")
_MIN_WORDS = 8  # sotto, il testo non basta per riconoscere la pagina
_SAME_PAGE = 0.5  # parole della conoscenza che devono esserci nella pagina del PDF
_NEARBY = (0, -1, 1, -2, 2)  # il numero di pagina può essere spostato di poco
_MAX_CANDIDATES = 4
_KEPT_PAGES = 500  # righe di pagine tenute in memoria


def _squeezed(name: str) -> str:
    return _NOT_ALNUM.sub("", name.lower())


def _revision(stem: str) -> int:
    match = _REVISION.search(stem)
    return int(match[1]) if match else -1


class OriginalPdfs:
    """Cerca il PDF originale e ne disegna una pagina. L'elenco dei file si ricorda per un po'."""

    def __init__(
        self,
        store: ObjectStore,
        prefixes: Sequence[str] = DEFAULT_ORIGINALS,
        ttl_s: float = DEFAULT_TTL_S,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._store, self._prefixes, self._ttl, self._clock = store, tuple(prefixes), ttl_s, clock
        self._listed: dict[str, tuple[float, list[tuple[str, str]]]] = {}
        self._rows: Recent[tuple[str, int, str], list[str]] = Recent(_KEPT_PAGES)
        self._lock = threading.Lock()

    def page(self, document_id: str, key: str, page: int, text: str) -> Views | None:
        """Le immagini della pagina `page` (da 1) del documento; `key` è codice e issue, `text` il
        testo della pagina nella conoscenza. None se il PDF non si trova o non è quello.
        SourceUnavailableError se S3 non risponde o non lascia leggere."""
        return self._read(document_id, key, page, text, page_views)

    def rows(self, document_id: str, key: str, page: int, text: str) -> list[str] | None:
        """Come `page`, ma le righe di testo come si vedono sulla pagina."""
        asked = (document_id, page, text)
        found = self._rows.get(asked, None)
        if found is None:
            found = self._read(document_id, key, page, text, visual_rows)
            if found is not None:
                self._rows.put(asked, found)  # la chiedono sia la descrizione sia i codici
        return found

    def _read[T](
        self, document_id: str, key: str, page: int, text: str, read: Callable[[bytes, str, int], T]
    ) -> T | None:
        """Quello che `read` ricava dalla pagina del PDF originale: prova i candidati in ordine e
        controlla che la pagina abbia lo stesso testo. None se nessuno va; l'errore di S3 solo se
        nessun prefisso ha dato una risposta."""
        failed: SourceUnavailableError | None = None
        for prefix in self._prefixes:
            try:
                for pdf_key, exact in self._candidates(prefix, document_id, key):
                    try:
                        data = self._store.get_bytes(pdf_key)
                    except ObjectNotFoundError:
                        continue
                    try:
                        index = _page_index(data, page, text, exact)
                        if index is not None:
                            return read(data, "originale", index)
                    except IngestError:
                        continue  # non è un PDF leggibile
            except SourceUnavailableError as exc:
                failed = exc
        if failed is not None:
            raise failed
        return None

    def _candidates(self, prefix: str, document_id: str, key: str) -> list[tuple[str, bool]]:
        """I PDF con lo stesso nome del documento (l'ingestion toglie `_revN` e legge la revisione
        più alta), poi quelli con il nome tagliato o con codice e issue nel nome."""
        readable = _HASH.sub("", document_id)
        name, code = _squeezed(readable), _squeezed(key)
        cut = len(readable) >= _CUT
        same, similar = [], []
        for pdf_key, stem in self._files(prefix):
            if stem == name:
                same.append((pdf_key, True))
            elif (cut and stem.startswith(name)) or (len(code) >= 6 and code in stem):
                similar.append((pdf_key, False))
        return [*same, *similar][:_MAX_CANDIDATES]

    def _files(self, prefix: str) -> list[tuple[str, str]]:
        """I PDF di un prefisso con il nome senza revisione, i più recenti prima; l'elenco vale
        `ttl`."""
        with self._lock:
            listed = self._listed.get(prefix)
            if listed is None or self._clock() - listed[0] >= self._ttl:
                stems = [
                    (key, key.rsplit("/", 1)[-1][: -len(".pdf")])
                    for key in self._store.list_keys(prefix)
                    if key.lower().endswith(".pdf")
                ]
                stems.sort(key=lambda item: _revision(item[1]), reverse=True)
                files = [(key, _squeezed(_REVISION.sub("", stem))) for key, stem in stems]
                listed = self._listed[prefix] = (self._clock(), files)
            return listed[1]


def _page_index(data: bytes, page: int, text: str, exact: bool) -> int | None:
    """La pagina del PDF con lo stesso testo di quella della conoscenza. Una scansione, o una
    pagina con poche parole, si riconosce solo dal nome del file uguale."""
    wanted = set(_WORD.findall(text.lower()))
    with PDFIUM_LOCK:
        document = open_pdf(data, "originale")
        try:
            pages = [page - 1 + step for step in _NEARBY if 0 <= page - 1 + step < len(document)]
            there = {index: _words(document, index) for index in pages}
        finally:
            document.close()
    if len(wanted) >= _MIN_WORDS:
        for index in pages:
            if len(wanted & there[index]) >= _SAME_PAGE * len(wanted):
                return index
    unreadable = len(wanted) < _MIN_WORDS or len(there.get(page - 1, ())) < _MIN_WORDS
    return page - 1 if exact and unreadable and page - 1 in there else None


def _words(document: object, index: int) -> set[str]:
    with broken_page(index):
        page = document[index]  # type: ignore[index]
    try:
        with broken_page(index):
            text_page = page.get_textpage()
        try:
            return set(_WORD.findall(text_page.get_text_bounded().lower()))
        finally:
            text_page.close()
    finally:
        page.close()
