"""Stadio 1: PDF → pagine di testo con PDFium. Deterministico, nessuna chiamata al modello."""

import hashlib
import re
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from itertools import pairwise
from pathlib import Path
from typing import Any

import pypdfium2 as pdfium
from pydantic import BaseModel, ConfigDict

from cycle_validation.config import FileLimits
from cycle_validation.errors import IngestError
from cycle_validation.ingest.table_cells import (
    END_HYPHENS,
    PdfCell,
    PdfGrid,
    PdfMark,
    image_area,
    page_grid,
    table_rows,
)
from cycle_validation.text import squash

_HEADER = b"%PDF-"
_HEADER_WINDOW = 1024
# PDFium non è thread-safe, nemmeno su documenti diversi, e l'ingest gira in un thread per
# richiesta: ogni chiamata alla libreria passa da questo lock.
PDFIUM_LOCK = threading.RLock()


class NoTextLayerError(IngestError):
    """Il PDF non ha testo estraibile: è una scansione. Si può trascrivere con un modello."""


class PdfPage(BaseModel):
    """Una pagina del PDF: numero e testo."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    number: int
    text: str
    # True se le righe sono state rimesse nell'ordine in cui si vedono (stampa modificata)
    reordered: bool = False
    # MG247: le celle delle tabelle, solo se il limite `read_cells` le chiede
    cells: tuple[PdfCell, ...] = ()
    # MG256: con lo stesso limite, le frasi fuori dalle celle e le figure della pagina
    loose: tuple[str, ...] = ()
    marks: tuple[PdfMark, ...] = ()


class PdfDocument(BaseModel):
    """Il PDF letto: nome, impronta, pagine e testo."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    name: str
    sha256: str
    size_bytes: int
    pages: tuple[PdfPage, ...]

    @classmethod
    def of(cls, data: bytes, name: str, pages: tuple[PdfPage, ...]) -> "PdfDocument":
        """Il documento letto da `data`: impronta e peso sono quelli del file."""
        return cls(
            name=name, sha256=hashlib.sha256(data).hexdigest(), size_bytes=len(data), pages=pages
        )

    @property
    def text(self) -> str:
        return "\n".join(page.text for page in self.pages)

    @property
    def n_chars(self) -> int:
        return sum(len(page.text) for page in self.pages)


@dataclass
class Segment:
    """Una riga del testo come PDFium la scrive, con la sua posizione sulla pagina."""

    text: str
    bottom: float
    left: float
    right: float
    height: float
    char_width: float


def with_hyphens(text: str) -> str:
    """Il testo con i trattini e i ritorni a capo di fine riga, come si vedono sulla pagina.
    MG255: un trattino in fondo alla riga («RN-XX-» e sotto «100») PDFium lo cambia in uno di
    `END_HYPHENS` e toglie il ritorno a capo: le due righe diventano una e il codice si spezza."""
    return re.sub(rf"[{END_HYPHENS}]\r?\n?", "-\n", text)


def _segments(textpage: Any) -> list[Segment]:
    """Le righe come le scrive PDFium, con la loro posizione sulla pagina. Un trattino di fine
    riga chiude il pezzo, perché PDFium in quel punto toglie il ritorno a capo."""
    count = textpage.count_chars()
    full: str = textpage.get_text_range(0, count) if count else ""
    segments: list[Segment] = []
    start = 0
    for end in range(len(full) + 1):
        hyphen = end < len(full) and full[end] in END_HYPHENS
        if end < len(full) and full[end] not in "\r\n" and not hyphen:
            continue
        end += hyphen  # il trattino è l'ultimo carattere della riga
        boxes = [
            textpage.get_charbox(i) for i in range(start, min(end, count)) if not full[i].isspace()
        ]
        if boxes:
            widths = [box[2] - box[0] for box in boxes]
            segments.append(
                Segment(
                    text=with_hyphens(full[start:end]).rstrip(),
                    bottom=boxes[0][1],
                    left=boxes[0][0],
                    right=boxes[-1][2],
                    height=max(box[3] - box[1] for box in boxes),
                    char_width=sorted(widths)[len(widths) // 2] or 1.0,
                )
            )
        start = end if hyphen else end + 1
    return segments


def _pieces(textpage: Any) -> list[Segment]:
    """Come `_segments`, ma si spezza anche dove il testo salta lungo la riga: PDFium unisce due
    celle lontane quando nel PDF sono scritte una dopo l'altra."""
    count = textpage.count_chars()
    full: str = textpage.get_text_range(0, count) if count else ""
    pieces: list[Segment] = []
    spaces = ""
    fresh = True
    for i, char in enumerate(full[:count]):
        if char.isspace():
            fresh, spaces = fresh or char in "\r\n", " "
            continue
        left, bottom, right, top = textpage.get_charbox(i)
        height = max(top - bottom, 1.0)
        last = pieces[-1] if pieces else None
        shown = "-" if char in END_HYPHENS else char
        if last is None or fresh or not -height <= left - last.right <= 2 * last.height:
            pieces.append(Segment(shown, bottom, left, right, height, max(right - left, 1.0)))
        else:
            last.text += spaces + shown
            last.right, last.height = right, max(last.height, height)
        fresh, spaces = char in END_HYPHENS, ""
    return pieces


def _tolerance(segments: list[Segment]) -> float:
    """Quanto possono differire le altezze di due pezzi della stessa riga."""
    return max(2.0, 0.4 * sorted(s.height for s in segments)[len(segments) // 2])


def _rows(segments: list[Segment]) -> list[list[Segment]]:
    """Segmenti raggruppati per riga visiva, dall'alto in basso (y del PDF che scende)."""
    tolerance = _tolerance(segments)
    rows: list[list[Segment]] = []
    for segment in sorted(segments, key=lambda s: -s.bottom):
        if rows and abs(rows[-1][0].bottom - segment.bottom) <= tolerance:
            rows[-1].append(segment)
        else:
            rows.append([segment])
    return rows


def _in_reading_order(segments: list[Segment]) -> bool:
    """Le righe nel PDF sono scritte dall'alto in basso, come si leggono?"""
    if len(segments) < 2:
        return True
    tolerance = _tolerance(segments)
    return all(later.bottom <= earlier.bottom + tolerance for earlier, later in pairwise(segments))


# Una riga stampata non arriva a 200 colonne. In un PDF rovinato la posizione può essere assurda: senza
# questo tetto la riga diventa di milioni di spazi e la lettura si ferma per un minuto
_MAX_GAP = 500


def _merged_row(row: list[Segment]) -> str:
    """I pezzi della stessa riga, da sinistra a destra, con gli spazi che li separano."""
    pieces = sorted(row, key=lambda s: s.left)
    text = pieces[0].text
    for before, piece in pairwise(pieces):
        gap = round((piece.left - before.right) / max(before.char_width, 1.0))
        text += " " * min(max(gap, 1), _MAX_GAP) + piece.text.lstrip()
    return text


def page_pieces(data: bytes, name: str, index: int) -> list[Segment]:
    """I pezzi di testo della pagina `index`, ognuno con la sua posizione."""
    with PDFIUM_LOCK:
        document = open_pdf(data, name)
        try:
            with broken_page(index):
                page = document[index]
            try:
                with broken_page(index):
                    textpage = page.get_textpage()
                try:
                    return _pieces(textpage)
                finally:
                    textpage.close()
            finally:
                page.close()
        finally:
            document.close()


def visual_rows(data: bytes, name: str, index: int) -> list[str]:
    """Le righe della pagina `index` come si vedono: etichetta e valore vicini, anche se nel PDF
    sono scritti lontani (i moduli fatti con Excel)."""
    segments = page_pieces(data, name, index)
    return [_merged_row(row) for row in _rows(segments)] if segments else []


@contextmanager
def broken_page(index: int) -> Iterator[None]:
    """Un PDF si apre anche con una pagina rovinata: l'errore di PDFium su quella pagina diventa un
    messaggio per l'utente, non un errore interno."""
    try:
        yield
    except pdfium.PdfiumError as exc:
        raise IngestError(
            f"La pagina {index + 1} del PDF è rovinata. Salvalo di nuovo e ricaricalo."
        ) from exc


def _read_page(document: Any, index: int, *, reorder: bool, cells: bool) -> PdfPage:
    """Una pagina: il testo e, con `cells`, le celle disegnate. Se le righe nel PDF non sono nell'ordine in cui si vedono (una
    stampa modificata a mano mette in fondo le righe toccate), si rimettono in ordine di
    posizione, unendo i pezzi della stessa riga. Altrimenti il testo resta quello di PDFium."""
    with broken_page(index):
        page = document[index]
        textpage = page.get_textpage()
    try:
        raw = with_hyphens(textpage.get_text_bounded())
        segments = _segments(textpage)
        reordered = reorder and not _in_reading_order(segments)
        if reordered:
            raw = "\n".join(_merged_row(row) for row in _rows(segments))
        grid = page_grid(page, textpage) if cells else PdfGrid()
    finally:
        textpage.close()
        page.close()
    lines = raw.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    return PdfPage(
        number=index + 1,
        text="\n".join(line.rstrip() for line in lines).strip(),
        reordered=reordered,
        cells=grid.cells,
        loose=grid.loose,
        marks=grid.marks,
    )


@dataclass(frozen=True)
class PageLayout:
    """Una pagina di un documento caricato con il ciclo (MG260)."""

    text: str
    # quanta parte della pagina è coperta da immagini, da 0 a 1 (una scansione: quasi tutta)
    images: float


def page_layout(document: Any, index: int) -> PageLayout:
    """MG260: il testo della pagina come si vede e, dopo le righe da cui viene, ogni riga di tabella
    con le celle separate («| RN-XX-100 | AB1 |»): nel testo semplice le colonne si mescolano. Da
    chiamare con `PDFIUM_LOCK` preso."""
    with broken_page(index):
        page = document[index]
        textpage = page.get_textpage()
    try:
        segments = _segments(textpage)
        in_order = _in_reading_order(segments)
        rows = [[s] for s in segments] if in_order else _rows(segments)
        lines = [(row[0].bottom, _merged_row(row)) for row in rows]
        for top, bottom, text in reversed(table_rows(page_grid(page, textpage).cells)):
            inside = [n for n, (at, _) in enumerate(lines) if bottom - 1 <= at <= top + 1]
            if inside:
                lines.insert(inside[-1] + 1, (bottom, text))
        width, height = page.get_size()
        covered = image_area(page) / max(width * height, 1.0)
    finally:
        textpage.close()
        page.close()
    return PageLayout("\n".join(text for _, text in lines).strip(), min(covered, 1.0))


def is_pdf(data: bytes) -> bool:
    """La firma `%PDF-` è nel primo kilobyte."""
    return _HEADER in data[:_HEADER_WINDOW]


def check_size(data: bytes, name: str, limits: FileLimits) -> None:
    """Il file non supera la dimensione massima del profilo."""
    if limits.max_bytes is not None and len(data) > limits.max_bytes:
        megabytes = limits.max_bytes / (1024 * 1024)
        raise IngestError(f"Il file {name} supera il limite di {megabytes:.0f} MB.", 413)


def open_pdf(data: bytes, name: str) -> Any:
    """Il documento PDFium. Da chiamare con `PDFIUM_LOCK` preso."""
    try:
        return pdfium.PdfDocument(data)
    except pdfium.PdfiumError as exc:
        why = (
            "è protetto da password. Toglila e ricaricalo."
            if "password" in str(exc).lower()
            else "è rovinato o incompleto. Salvalo di nuovo e ricaricalo."
        )
        raise IngestError(f"Il PDF {name} non è leggibile: {why}") from exc


def read_pdf_bytes(
    data: bytes, name: str, limits: FileLimits, *, reorder: bool = True
) -> PdfDocument:
    """Valida e legge un PDF già in memoria. Solleva IngestError con il codice HTTP adatto."""
    if not data:
        raise IngestError(f"Il file {name} è vuoto.", http_status=400)
    if limits.require_pdf_header and not is_pdf(data):
        raise IngestError(f"Il file {name} non è un PDF.", http_status=415)
    check_size(data, name, limits)
    with PDFIUM_LOCK:
        document = open_pdf(data, name)
        try:
            n_pages = len(document)
            if limits.max_pages is not None and n_pages > limits.max_pages:
                raise IngestError(
                    f"Il PDF {name} ha {n_pages} pagine: il limite è {limits.max_pages}."
                )
            pages = tuple(
                _read_page(document, index, reorder=reorder, cells=limits.read_cells)
                for index in range(n_pages)
            )
        finally:
            document.close()
    result = PdfDocument.of(data, name, pages)
    if result.n_chars < limits.min_chars:
        raise NoTextLayerError(
            f"Il PDF {name} contiene meno di {limits.min_chars} caratteri di testo "
            "(è una scansione?). Senza trascrittore l'OCR non è disponibile."
        )
    check_required_text(result, limits)
    return result


def check_required_text(document: PdfDocument, limits: FileLimits) -> None:
    """Il testo contiene le parole obbligatorie del profilo (per EJ200: «EJ200»). MG205: o una
    delle forme accettate (una PVRM340, un ciclo «EJ…»): una stampa giusta non si rifiuta perché
    la sua testata non scrive la parola."""
    if any(re.search(pattern, document.text) for pattern in limits.accepted_patterns):
        return
    haystack = squash(document.text)
    missing = [marker for marker in limits.required_text if squash(marker) not in haystack]
    if missing:
        raise IngestError(
            f"Il documento {document.name} non è del tipo atteso: manca il testo "
            f"{', '.join(missing)}. Controlla di aver caricato la stampa del ciclo."
        )


def read_pdf(path: Path, limits: FileLimits, *, reorder: bool = True) -> PdfDocument:
    """Legge un PDF dal disco, con i controlli del profilo."""
    try:
        data = path.read_bytes()
    except OSError as exc:
        raise IngestError(f"Impossibile leggere {path}: {exc}", http_status=400) from exc
    return read_pdf_bytes(data, path.name, limits, reorder=reorder)
