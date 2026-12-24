"""I documenti (RN, RI, RDR…) caricati a mano insieme al ciclo: dal PDF al testo (MG260).

Come l'ingestion, ma al momento della validazione e solo in memoria: una pagina con il testo si
legge con PDFium (0 $), una pagina scansionata la trascrive il modello. Si decide **pagina per
pagina**: un PDF può averne dei due tipi. Le righe delle tabelle si ricostruiscono dalle linee.
Una pagina che non si riesce a leggere in tempo resta fuori e si dice; il resto si usa.

Mai nomi di file nei messaggi: possono avere codici veri.
"""

import hashlib
import io
import threading
import time
from collections import OrderedDict
from collections.abc import Callable, Sequence
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass, field, replace

from PIL import Image

from cycle_validation.config import FileLimits
from cycle_validation.domain.check import Usage
from cycle_validation.errors import IngestError
from cycle_validation.ingest.document import page_image, read_document_bytes
from cycle_validation.ingest.pdf import PDFIUM_LOCK, is_pdf, open_pdf, page_layout
from cycle_validation.ingest.transcribe import PageTranscriber

MAX_PAGES = 2000  # di un documento
MAX_SCANNED = 150  # pagine scansionate in tutto, per una validazione
READ_SECONDS = 240.0  # tempo massimo per leggere tutti i documenti (Gunicorn ferma a 600 s)
# Una pagina è una scansione se non ha testo o se un'immagine la copre e il testo è troppo poco per
# essere tutto: (quanta parte coperta, meno di quanti caratteri)
_SCANNED = ((0.0, 1), (0.1, 50), (0.5, 400))
_REMEMBERED = 40
_REMEMBERED_SECONDS = 3600.0
_IMAGE_LIMITS = FileLimits(max_bytes=50 * 1024 * 1024, min_chars=1)

_UNREAD = {
    400: "file vuoto",
    413: "file troppo grande",
    415: "non è un PDF",
    422: "PDF rovinato o protetto",
    502: "il modello non ha risposto",
}


@dataclass(frozen=True)
class ReadDocument:
    """Un documento caricato e letto. `problem`: perché non si è letto (allora non ha pagine)."""

    sha256: str
    data: bytes = field(repr=False)
    pages: tuple[str, ...] = field(default=(), repr=False)
    unread: tuple[int, ...] = ()  # le pagine rimaste fuori, da 1
    scanned: int = 0
    seconds: float = 0.0
    usage: Usage = field(default_factory=Usage)
    problem: str = ""


class _Remembered:
    """I documenti già letti, per impronta: chi rilancia lo stesso ciclo non li rilegge. Solo quelli
    letti per intero, per poco tempo e solo in memoria."""

    def __init__(self) -> None:
        self._items: OrderedDict[str, tuple[float, tuple[str, ...], int]] = OrderedDict()
        self._lock = threading.Lock()

    def get(self, sha256: str) -> tuple[tuple[str, ...], int] | None:
        """Le pagine e quante erano scansioni, se il documento è stato letto da poco."""
        with self._lock:
            item = self._items.get(sha256)
            if item is None or time.monotonic() - item[0] > _REMEMBERED_SECONDS:
                self._items.pop(sha256, None)
                return None
            self._items.move_to_end(sha256)
            return item[1], item[2]

    def put(self, sha256: str, pages: tuple[str, ...], scanned: int) -> None:
        """Ricorda le pagine; oltre il massimo toglie il documento più vecchio."""
        with self._lock:
            self._items[sha256] = (time.monotonic(), pages, scanned)
            self._items.move_to_end(sha256)
            while len(self._items) > _REMEMBERED:
                self._items.popitem(last=False)

    def clear(self) -> None:
        """Dimentica tutto (test)."""
        with self._lock:
            self._items.clear()


REMEMBERED = _Remembered()


@dataclass
class _Open:
    """Un documento mentre si legge: le pagine con il testo e quelle affidate al modello."""

    sha256: str
    data: bytes
    pages: list[str] = field(default_factory=list)
    asked: dict[int, "Future[tuple[str, Usage]]"] = field(default_factory=dict)
    unread: list[int] = field(default_factory=list)
    seconds: float = 0.0


def _is_blank(image: bytes) -> bool:
    """Una pagina tutta chiara: non si chiede al modello di leggerla."""
    with Image.open(io.BytesIO(image)) as opened:
        darkest = opened.convert("L").getextrema()[0]
    return isinstance(darkest, int | float) and darkest > 200


def _read_scan(data: bytes, index: int, transcriber: PageTranscriber) -> tuple[str, Usage]:
    image, media_type = page_image(data, "documento", index)
    return ("", Usage()) if _is_blank(image) else transcriber.transcribe(image, media_type)


def _why(error: IngestError) -> str:
    return _UNREAD.get(error.http_status, "file non leggibile")


def read_uploaded(
    files: Sequence[bytes],
    transcriber: PageTranscriber | None,
    *,
    concurrency: int = 4,
    seconds: float = READ_SECONDS,
    clock: Callable[[], float] = time.monotonic,
) -> list[ReadDocument]:
    """I documenti letti, nell'ordine dato; uno che non si legge ha `problem` e non ferma gli altri.
    Senza trascrittore le pagine scansionate restano non lette."""
    end = clock() + seconds
    scans_left = MAX_SCANNED
    done: list[ReadDocument | _Open] = []
    pool = ThreadPoolExecutor(max_workers=concurrency, thread_name_prefix="documenti")
    try:
        for data in files:
            sha256 = hashlib.sha256(data).hexdigest()
            if (known := REMEMBERED.get(sha256)) is not None:
                done.append(ReadDocument(sha256, data, known[0], scanned=known[1]))
                continue
            began = clock()
            try:
                if data and not is_pdf(data):
                    done.append(_read_image(sha256, data, transcriber))
                    continue
                item = _Open(sha256, data)
                for index, needs_model in _text_pages(item, end, clock):
                    if not needs_model:
                        continue
                    if transcriber is None or scans_left <= 0:
                        if not _is_blank(page_image(data, "documento", index)[0]):
                            item.unread.append(index + 1)
                        continue
                    scans_left -= 1
                    item.asked[index] = pool.submit(_read_scan, data, index, transcriber)
                item.seconds = clock() - began
                done.append(item)
            except IngestError as error:
                done.append(ReadDocument(sha256, data, problem=_why(error)))
        return [_finished(item, end, clock) if isinstance(item, _Open) else item for item in done]
    finally:
        pool.shutdown(wait=False, cancel_futures=True)


def _read_image(sha256: str, data: bytes, transcriber: PageTranscriber | None) -> ReadDocument:
    """Una foto: una pagina sola, letta dal modello. Ogni altro file non è un documento."""
    document, usage = read_document_bytes(data, "documento", _IMAGE_LIMITS, transcriber)
    return ReadDocument(
        sha256, data, tuple(page.text for page in document.pages), scanned=1, usage=usage
    )


def _text_pages(item: _Open, end: float, clock: Callable[[], float]) -> list[tuple[int, bool]]:
    """Legge il testo di ogni pagina; per ognuna dice se serve il modello. Il lock di PDFium si
    prende una pagina alla volta: le altre validazioni non aspettano tutto il documento."""
    if not item.data:
        raise IngestError("vuoto", 400)
    with PDFIUM_LOCK:
        document = open_pdf(item.data, "documento")
        count = len(document)
    found: list[tuple[int, bool]] = []
    try:
        if count > MAX_PAGES:
            raise IngestError("troppe pagine", 413)
        for index in range(count):
            if clock() > end:
                item.pages.extend("" for _ in range(index, count))
                item.unread.extend(range(index + 1, count + 1))
                break
            try:
                with PDFIUM_LOCK:
                    layout = page_layout(document, index)
            except IngestError:  # una pagina rovinata: si dice, le altre valgono
                item.pages.append("")
                item.unread.append(index + 1)
                continue
            chars = len("".join(layout.text.split()))
            item.pages.append(layout.text)
            scanned = any(layout.images >= part and chars < few for part, few in _SCANNED)
            found.append((index, scanned))
    finally:
        with PDFIUM_LOCK:
            document.close()
    return found


def _finished(item: _Open, end: float, clock: Callable[[], float]) -> ReadDocument:
    """Aspetta le pagine affidate al modello, fino al tempo massimo."""
    usage = Usage()
    scanned = 0
    for index, asked in item.asked.items():
        try:
            text, used = asked.result(timeout=max(end - clock(), 0.0))
        except (IngestError, TimeoutError):
            item.unread.append(index + 1)
            continue
        usage = usage + used
        scanned += used.sessions
        # il testo che c'era (la testata) resta: è scritto dal PDF, non letto dal modello
        item.pages[index] = "\n".join(part for part in (item.pages[index], text.strip()) if part)
    pages = tuple(item.pages)
    result = ReadDocument(
        item.sha256,
        item.data,
        pages,
        tuple(sorted(item.unread)),
        scanned,
        item.seconds,
        usage,
    )
    if not any(page.strip() for page in pages):
        return replace(result, pages=(), problem="non ha testo e non si è potuto trascrivere")
    if not item.unread:
        REMEMBERED.put(item.sha256, pages, scanned)
    return result


def as_text(pages: Sequence[str]) -> str:
    """La forma dell'ingestion: un testo solo con `<!-- page N -->` prima di ogni pagina."""
    return "\n".join(f"<!-- page {number} -->\n{page}" for number, page in enumerate(pages, 1))
