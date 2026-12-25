"""Le celle delle tabelle di una pagina PDF, dalle linee disegnate (MG247).

Il testo di un PDF non dice in quale cella sta una parola: due celle vicine finiscono mescolate.
Le linee della tabella invece lo dicono: ogni carattere sta nel rettangolo formato dalle linee
più vicine. Solo codice, niente modello. Si chiama con `PDFIUM_LOCK` preso.

MG256: della pagina si dicono anche le frasi fuori dalle celle (le note sotto la tabella) e dove
sono immagini, disegni a mano e annotazioni: una firma può essere una figura, non un testo."""

import ctypes
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field
from itertools import pairwise
from typing import Any

import pypdfium2 as pdfium
import pypdfium2.raw as raw
from pydantic import BaseModel, ConfigDict

# Punti PDF (72 = un pollice)
_THIN = 3.0  # un rettangolo più sottile di così è una linea
_SHORT = 6.0  # una linea più corta di così non è il bordo di una cella
_SAME = 1.5  # due linee a questa distanza sono la stessa
_GAP = 4.0  # il buco tra due pezzi della stessa linea
# Le annotazioni che possono essere una firma: testo, linea, poligoni, timbro, tratto a mano, campo
_SIGNS = frozenset({3, 4, 5, 6, 7, 8, 13, 15, 20})
# I segni con cui PDFium scrive il trattino in fondo alla riga (MG255)
END_HYPHENS = "\ufffe\x02"
# Oltre, la pagina è un disegno e non una tabella
_MAX_LINES = 20_000
# Le fasce in cui si cercano le linee (`_Bands`): quanto sono alte e dove finiscono
_BAND = 20.0
_FAR = 20_000.0


class PdfCell(BaseModel):
    """Una cella con del testo: i bordi e le righe di testo, dall'alto in basso."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    left: float
    bottom: float
    right: float
    top: float
    text: str


class PdfMark(BaseModel):
    """Una figura della pagina: immagine, disegno a mano, timbro o campo firma."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    left: float
    bottom: float
    right: float
    top: float


class PdfGrid(BaseModel):
    """Quello che la pagina ha oltre al testo: celle, frasi fuori dalle celle, figure."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    cells: tuple[PdfCell, ...] = ()
    loose: tuple[str, ...] = ()
    marks: tuple[PdfMark, ...] = ()


@dataclass(frozen=True)
class _Line:
    """Una linea orizzontale (`at` è la y) o verticale (`at` è la x), da `start` a `end`."""

    at: float
    start: float
    end: float


@dataclass
class _Run:
    """Caratteri scritti di seguito nella stessa cella."""

    text: str
    left: float
    right: float
    bottom: float
    top: float


@dataclass
class _Box:
    left: float
    bottom: float
    right: float
    top: float
    runs: list[_Run] = field(default_factory=list)

    def holds(self, x: float, y: float) -> bool:
        return self.left <= x <= self.right and self.bottom <= y <= self.top


def _points(path: Any) -> Iterator[tuple[int, float, float]]:
    """I punti di un disegno, nelle coordinate della pagina: tipo del pezzo, x, y."""
    matrices = []
    holder = path
    while holder is not None:
        matrices.append(holder.get_matrix())
        holder = holder.container
    x, y = ctypes.c_float(), ctypes.c_float()
    first: tuple[float, float] | None = None
    for index in range(raw.FPDFPath_CountSegments(path)):
        segment = raw.FPDFPath_GetPathSegment(path, index)
        if not raw.FPDFPathSegment_GetPoint(segment, x, y):
            continue
        point = (x.value, y.value)
        for matrix in matrices:
            point = matrix.on_point(*point)
        kind = raw.FPDFPathSegment_GetType(segment)
        yield kind, *point
        if kind == raw.FPDF_SEGMENT_MOVETO:
            first = point
        if first and raw.FPDFPathSegment_GetClose(segment):
            yield raw.FPDF_SEGMENT_LINETO, *first


def _figures(path: Any) -> list[list[tuple[int, float, float]]]:
    """Le figure di un disegno: un solo disegno può avere i bordi di tutta la tabella."""
    figures: list[list[tuple[int, float, float]]] = []
    for point in _points(path):
        if point[0] == raw.FPDF_SEGMENT_MOVETO or not figures:
            figures.append([])
        figures[-1].append(point)
    return [figure for figure in figures if len(figure) > 1]


def _drawn(page: Any) -> tuple[list[_Line], list[_Line]]:
    """Le linee orizzontali e verticali della pagina: tratti, bordi dei rettangoli disegnati e
    rettangoli sottili pieni (così Word scrive i bordi). Un rettangolo solo colorato, come
    l'evidenziatore, non è un bordo."""
    across: list[_Line] = []
    down: list[_Line] = []
    for path in page.get_objects(filter=[raw.FPDF_PAGEOBJ_PATH]):
        fill, stroke = ctypes.c_int(), ctypes.c_int()
        raw.FPDFPath_GetDrawMode(path, fill, stroke)
        for figure in _figures(path):
            xs, ys = [p[1] for p in figure], [p[2] for p in figure]
            left, right, bottom, top = min(xs), max(xs), min(ys), max(ys)
            if top - bottom <= _THIN or right - left <= _THIN:
                if right - left >= top - bottom:
                    across.append(_Line((bottom + top) / 2, left, right))
                else:
                    down.append(_Line((left + right) / 2, bottom, top))
                continue
            if not stroke.value:
                continue
            for (_, x1, y1), (kind, x2, y2) in pairwise(figure):
                if kind != raw.FPDF_SEGMENT_LINETO:
                    continue
                if abs(y1 - y2) <= _SAME < abs(x1 - x2):
                    across.append(_Line((y1 + y2) / 2, min(x1, x2), max(x1, x2)))
                elif abs(x1 - x2) <= _SAME < abs(y1 - y2):
                    down.append(_Line((x1 + x2) / 2, min(y1, y2), max(y1, y2)))
        if len(across) + len(down) > _MAX_LINES:
            return [], []
    return across, down


def _joined(lines: list[_Line]) -> list[_Line]:
    """I pezzi della stessa linea uniti: Word scrive un pezzo per cella."""
    groups: list[list[_Line]] = []
    for line in sorted(lines, key=lambda item: item.at):
        if groups and line.at - groups[-1][0].at <= _SAME:
            groups[-1].append(line)
        else:
            groups.append([line])
    whole: list[_Line] = []
    for group in groups:
        start, end = 0.0, float("-inf")
        for line in sorted(group, key=lambda item: item.start):
            if line.start - end > _GAP:
                if end - start >= _SHORT:
                    whole.append(_Line(group[0].at, start, end))
                start, end = line.start, line.end
            end = max(end, line.end)
        if end - start >= _SHORT:
            whole.append(_Line(group[0].at, start, end))
    return whole


class _Bands:
    """Le linee divise in fasce: per un punto si guardano solo quelle che gli passano accanto. Un
    disegno tecnico ne ha migliaia, quasi tutte corte."""

    def __init__(self, lines: list[_Line]) -> None:
        self._bands: dict[int, list[_Line]] = {}
        for line in lines:
            first, last = self._band(line.start - _GAP - 1), self._band(line.end + _GAP + 1)
            for band in range(first, last + 1):
                self._bands.setdefault(band, []).append(line)

    @staticmethod
    def _band(place: float) -> int:
        # un file rovinato può avere linee lunghissime
        return int(min(max(place, -_FAR), _FAR) // _BAND)

    def near(self, place: float) -> list[_Line]:
        """Le linee che arrivano almeno a `_GAP` punti da `place`, e poche altre."""
        return self._bands.get(self._band(place), [])


def _box(across: _Bands, down: _Bands, x: float, y: float) -> _Box | None:
    """La cella attorno a un punto; None se da un lato non c'è una linea."""
    sides = [line.at for line in down.near(y) if line.start - _SAME <= y <= line.end + _SAME]
    left = max((at for at in sides if at <= x), default=None)
    right = min((at for at in sides if at > x), default=None)
    if left is None or right is None:
        return None
    # una linea che non arriva ai due lati è una sottolineatura
    ends = [
        line.at for line in across.near(x) if line.start <= left + _GAP and line.end >= right - _GAP
    ]
    bottom = max((at for at in ends if at <= y), default=None)
    top = min((at for at in ends if at > y), default=None)
    return None if bottom is None or top is None else _Box(left, bottom, right, top)


def _text(runs: Iterable[_Run]) -> str:
    """Il testo della cella: le righe dall'alto in basso, i pezzi da sinistra a destra."""
    rows: list[list[_Run]] = []
    for run in sorted(runs, key=lambda r: -(r.top + r.bottom)):
        middle = (run.top + run.bottom) / 2
        if rows and rows[-1][0].bottom <= middle <= rows[-1][0].top:
            rows[-1].append(run)
        else:
            rows.append([run])
    lines = []
    for row in rows:
        row.sort(key=lambda r: r.left)
        line = row[0].text
        for before, run in pairwise(row):
            near = run.left - before.right < 0.15 * (run.top - run.bottom)
            line += ("" if near else " ") + run.text
        lines.append(" ".join(line.split()))
    return "\n".join(lines)


def _is_drawing(path: Any) -> bool:
    """Un disegno con delle curve: una firma a mano, non il bordo di una tabella."""
    return any(kind == raw.FPDF_SEGMENT_BEZIERTO for kind, _, _ in _points(path))


def _place(item: Any) -> tuple[float, float, float, float]:
    """Dov'è una figura nella pagina, anche se sta dentro un gruppo spostato (firma incollata)."""
    box: tuple[float, float, float, float] = item.get_bounds()
    holder = item.container
    while holder is not None:
        box = holder.get_matrix().on_rect(*box)
        holder = holder.container
    return box


def _marks(page: Any) -> tuple[PdfMark, ...]:
    """Immagini, disegni a mano e annotazioni della pagina."""
    boxes: list[tuple[float, float, float, float]] = []
    for item in page.get_objects(filter=[raw.FPDF_PAGEOBJ_IMAGE, raw.FPDF_PAGEOBJ_PATH]):
        if item.type == raw.FPDF_PAGEOBJ_IMAGE or _is_drawing(item):
            boxes.append(_place(item))
    for index in range(raw.FPDFPage_GetAnnotCount(page)):
        note = raw.FPDFPage_GetAnnot(page, index)
        rect = raw.FS_RECTF()
        if raw.FPDFAnnot_GetSubtype(note) in _SIGNS and raw.FPDFAnnot_GetRect(note, rect):
            boxes.append((rect.left, rect.bottom, rect.right, rect.top))
        raw.FPDFPage_CloseAnnot(note)
    return tuple(
        PdfMark(left=min(a, c), bottom=min(b, d), right=max(a, c), top=max(b, d))
        for a, b, c, d in boxes
    )


def page_grid(page: Any, textpage: Any) -> PdfGrid:
    """Le celle con del testo, dall'alto in basso e da sinistra a destra. Vuoto se la pagina non
    ha linee o se PDFium non le legge: chi legge torna al testo."""
    try:
        across, down = _drawn(page)
    except pdfium.PdfiumError:
        return PdfGrid()
    across, down = _joined(across), _joined(down)
    if not across or not down:
        return PdfGrid()
    try:
        marks = _marks(page)
    except pdfium.PdfiumError:
        marks = ()
    boxes, outside = _place_text(textpage, across, down)
    cells = tuple(
        PdfCell(left=b.left, bottom=b.bottom, right=b.right, top=b.top, text=_text(b.runs))
        for b in sorted(boxes, key=lambda b: (-b.top, b.left))
    )
    return PdfGrid(cells=cells, loose=tuple(run.text for run in outside), marks=marks)


def _place_text(
    textpage: Any, across: list[_Line], down: list[_Line]
) -> tuple[list[_Box], list[_Run]]:
    """Ogni carattere nella cella in cui sta, a pezzi di riga (`_Run`), e i pezzi fuori da ogni
    cella."""
    rows, columns = _Bands(across), _Bands(down)
    count = textpage.count_chars()
    full: str = textpage.get_text_range(0, count) if count else ""
    boxes: list[_Box] = []
    outside: list[_Run] = []
    current: _Box | None = None
    spaces, fresh = "", True
    for index, char in enumerate(full[:count]):
        if char.isspace():
            fresh, spaces = fresh or char in "\r\n", " "
            continue
        left, bottom, right, top = textpage.get_charbox(index)
        x, y = (left + right) / 2, (bottom + top) / 2
        if current is None or not current.holds(x, y):
            before = current
            current = next((box for box in boxes if box.holds(x, y)), None)
            if current is None and (current := _box(rows, columns, x, y)) is not None:
                boxes.append(current)
            fresh = fresh or before is not current
        runs = outside if current is None else current.runs
        run = runs[-1] if runs and not fresh else None
        shown = "-" if char in END_HYPHENS else char
        # un salto indietro o su un'altra riga: PDFium non sempre mette il ritorno a capo
        near = run is not None and left - run.right <= 2 * max(top - bottom, run.top - run.bottom)
        if (
            run
            and left >= run.left
            and bottom < run.top
            and top > run.bottom
            and (near or current is not None)
        ):
            run.text += spaces + shown
            run.right, run.top = max(run.right, right), max(run.top, top)
            run.bottom = min(run.bottom, bottom)
        else:
            runs.append(_Run(shown, left, right, bottom, top))
        spaces, fresh = "", char in END_HYPHENS
    return boxes, outside


def table_rows(cells: Iterable[PdfCell]) -> list[tuple[float, float, str]]:
    """MG260: le righe della tabella, dall'alto in basso: bordo sopra, bordo sotto e le celle
    separate da «|». Una cella sola non è una riga di tabella; un codice che va a capo nella cella
    («RN-XX-» e sotto «100») torna intero."""
    rows: list[list[PdfCell]] = []
    for cell in sorted(cells, key=lambda c: (-c.top, c.left)):
        if rows and abs(rows[-1][0].top - cell.top) <= _SAME:
            rows[-1].append(cell)
        else:
            rows.append([cell])
    return [
        (
            row[0].top,
            max(cell.bottom for cell in row),
            f"| {' | '.join(_one_line(c.text) for c in sorted(row, key=lambda c: c.left))} |",
        )
        for row in rows
        if len(row) > 1
    ]


def _one_line(text: str) -> str:
    return text.replace("-\n", "-").replace("\n", " ").replace("|", "/")


def image_area(page: Any) -> float:
    """MG260: i punti quadrati coperti da immagini."""
    return sum(
        abs((box[2] - box[0]) * (box[3] - box[1]))
        for item in page.get_objects(filter=[raw.FPDF_PAGEOBJ_IMAGE])
        if (box := _place(item))
    )
