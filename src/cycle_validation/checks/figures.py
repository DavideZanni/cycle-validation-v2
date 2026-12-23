"""I valori del ciclo cercati nei disegni del manuale (MG217, scelta dell'utente del 22-12).

Parte solo quando un valore non è nel testo dei documenti. Il modello ha trascritto il disegno
senza sapere cosa si cerca (`ingest/figures.py`); qui il codice confronta grandezza, numero, unità
e verso del limite. Uguale = il punto è trovato, con figura e pagina; diverso o non leggibile =
resta l'avviso, che dice cosa c'è scritto."""

import re
import threading
import time
from collections import Counter
from collections.abc import Callable, Iterable, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from decimal import Decimal

from cycle_validation.domain.check import Evidence, Usage
from cycle_validation.errors import SourceUnavailableError
from cycle_validation.extract.technical_sheet import TechnicalSheet
from cycle_validation.ingest.document import page_views
from cycle_validation.ingest.figures import FigureLine, FigureReader
from cycle_validation.kb.documents import PAGE_MARKER, page_at, read_lines
from cycle_validation.kb.port import DocumentInfo

MAX_PAGES = 3  # pagine guardate per operazione
WORKERS = 4
_LINE_MAX = 70
_INSTEAD_MAX = 3

_DIMENSIONS = {
    "diametro": r"\bdiametr\w*|\bdia\b|\bdiameter|[ø⌀]",
    # prima di «raggio»: «raggio degli spigoli» è una grandezza sola
    "spigoli": r"\b(?:raggi\w*\s+(?:(?:degli|dello|di|sugli|su)\s+)?)?spigol\w*|\bsmuss\w*"
    r"|\bchamfer\w*|\bbreak\s+edges?|\bedge\s+(?:break|radi(?:us|i))\b",
    "raggio": r"\braggi\w*|\bradi(?:us|i)\b",
    "rugosità": r"\brugosit\w*|\broughness",
    "lunghezza": r"\blunghezz\w*|\blength",
    "larghezza": r"\blarghezz\w*|\bwidth",
    "profondità": r"\bprofondit\w*|\bdepth",
    "spessore": r"\bspessor\w*|\bthickness",
    "altezza": r"\baltezz\w*|\bheight",
    "distanza": r"\bdistanz\w*|\bdistance",
}
_NAMES = tuple(_DIMENSIONS)
_NAMED = re.compile(
    "|".join(f"(?P<d{at}>{pattern})" for at, pattern in enumerate(_DIMENSIONS.values())),
    re.IGNORECASE,
)
_NUMBER = r"(?:\d+(?:[.,]\d+)?|(?<![\w.,])[.,]\d+)"
_UNIT = r"(?:mm\b|µm|μm|um\b|micron\w*|ra\b|inch\w*|in\b|\")"
# un numero, o un intervallo, con la sua unità se c'è
_MEASURE = re.compile(
    rf"(?P<first>{_NUMBER})\s*(?P<one>{_UNIT})?"
    rf"(?:\s*(?:[-÷–]|\ba\b|\bto\b)\s*(?P<second>{_NUMBER})\s*(?P<two>{_UNIT})?)?",
    re.IGNORECASE,
)
# «0,1/0,6» è un intervallo (così nei disegni EJ200); «1/2» senza virgole no
_SLASH = re.compile(r"(\d*[.,]\d+)\s*/\s*(?=\d*[.,]\d)")
_RA_FIRST = re.compile(rf"\bra\s*({_NUMBER})(?!\s*ra\b)", re.IGNORECASE)
# numeri che non sono una misura: rimandi, angoli, quantità («3 x …»)
_NOT_A_MEASURE = re.compile(
    r"\b(?:tab(?:ella|le)?|fig(?:ur[ae]|ure)?|op(?:eraz\w*)?|pag(?:ina|e)?|passo|step|par|nr?|no)"
    r"\b\.?\s*\d+(?:[.,]\d+)?\b|\d+(?:[.,]\d+)?\s*(?:°|gradi\b|deg\b)|(?<![\d.,])\d+\s*[x×]\s",
    re.IGNORECASE,
)
# una riga del disegno che non è una quota: «tolleranza: posizione ø0,2 B C»
_FORM = re.compile(r"\W*(?:altro|tolleranz)", re.IGNORECASE)
_CLAUSE = re.compile(r";|\.(?!\d)")
_TOGETHER = re.compile(r"\s*(?:[,/]|\be\b|\bed\b|\bo\b)\s*", re.IGNORECASE)
_LIMIT = re.compile(r"\b(min|max|mas)", re.IGNORECASE)
# MG222: in «min 0,75 max 6,5» il max è del numero dopo
_LIMIT_AFTER = re.compile(r"\s*\(?(min|max|mas)\w*\.?(?!\w)(?!\s*[.:=]?\s*[.,]?\d)", re.IGNORECASE)
_NAME_AFTER = re.compile(r"\s*(?:d[ie]l?\s+)?", re.IGNORECASE)
_FIGURE = re.compile(r"\bfig(?:ur[aei]|ures?|s)?\.?\s*(\d+)", re.IGNORECASE)
_CAPTION = re.compile(r"^\W*fig(?:ur[ae]|ure)?\.?\s*(\d+)\b", re.IGNORECASE)

Measure = tuple[Decimal, str]


@dataclass(frozen=True)
class Wanted:
    """Un valore: la grandezza, il numero con l'unità (due per un intervallo), min o max."""

    dimension: str
    values: frozenset[Measure]
    limit: str = ""


@dataclass
class Seen:
    """Che cosa dicono i disegni di un punto della nota."""

    found: bool = False
    text: str = ""  # «figura 2, pag. 6: spigoli 0,1-0,6 mm», oppure cosa c'è scritto al suo posto
    looked: str = ""  # dove si è guardato; vuoto se non si è letto niente


def _unit_of(raw: str) -> str:
    unit = raw.lower()
    if unit in ("µm", "μm", "um", "ra") or unit.startswith("micron"):
        return "micron"
    return "in" if unit.startswith("in") or unit == '"' else unit


def _named(text: str) -> list[tuple[str, int, int]]:
    return [
        (_NAMES[int((match.lastgroup or "d0")[1:])], match.start(), match.end())
        for match in _NAMED.finditer(text)
    ]


def _dimensions(names: list[tuple[str, int, int]], clause: str, start: int, end: int) -> list[str]:
    """Le grandezze di una misura: quella appena prima (con quelle unite: «lunghezza e larghezza
    5 mm»), oppure quella subito dopo («6 mm di raggio»)."""
    before = [name for name in names if name[2] <= start]
    if not before:
        gap = _NAME_AFTER.match(clause, end)
        follows = gap.end() if gap else end
        return [name[0] for name in names if name[1] == follows]
    found = [before[-1][0]]
    for earlier, later in zip(before[-2::-1], before[::-1], strict=False):
        if _TOGETHER.fullmatch(clause[earlier[2] : later[1]]) is None:
            break
        found.append(earlier[0])
    return found


def _read_values(text: str, *, drawing: bool = False) -> list[Wanted]:
    """Grandezze e valori di un testo, frase per frase. Un numero senza unità è in mm (in Ra per la
    rugosità); nel ciclo conta solo se ha la virgola, nel disegno sempre."""
    found: list[Wanted] = []
    if drawing and _FORM.match(text):
        return []
    for raw in [text] if drawing else _CLAUSE.split(text):
        clause = _RA_FIRST.sub(r"\1 ra", _SLASH.sub(r"\1-", _NOT_A_MEASURE.sub(" ", raw)))
        names = _named(clause)
        since = 0
        for match in _MEASURE.finditer(clause):
            written = (match["two"] or match["one"] or "").lower()
            numbers = [number for number in (match["first"], match["second"]) if number]
            if not drawing and written == "in":
                written = ""  # «8,17 in tre posizioni»
            limit = _LIMIT.findall(clause[since : match.start()])
            since = match.end()
            if after := _LIMIT_AFTER.match(clause, match.end()):
                since = after.end()
                limit = [after[1]]
            if not written and not drawing and not any(c in n for n in numbers for c in ".,"):
                continue
            dimensions = (
                ["rugosità"]
                if written == "ra"
                else _dimensions(names, clause, match.start(), match.end())
            )
            for dimension in dict.fromkeys(dimensions):
                unit = _unit_of(written) or ("micron" if dimension == "rugosità" else "mm")
                values = frozenset((Decimal(n.replace(",", ".")), unit) for n in numbers)
                bound = "" if not limit else ("min" if limit[-1].lower() == "min" else "max")
                found.append(Wanted(dimension, values, bound))
    return found


def _numbers(values: Iterable[Wanted]) -> set[Decimal]:
    return {number for item in values for number, _unit in item.values}


def wanted_values(part: str, description: str) -> list[Wanted]:
    """I valori del ciclo da cercare nel disegno per un punto della nota; [] se il punto dice anche
    altro (un numero o una grandezza che il ciclo non ha): quello un disegno non lo chiude."""
    cycle = _read_values(description)
    said = _read_values(part)
    wanted: list[Wanted] = []
    for item in said:
        numbers = {number for number, _unit in item.values}
        wanted += [
            have
            for have in cycle
            if have.dimension == item.dimension and numbers & _numbers([have])
        ]
    every = {
        Decimal(number.replace(",", "."))
        for number in re.findall(_NUMBER, _NOT_A_MEASURE.sub(" ", part))
    }
    names = {name for name, _, _ in _named(part)}
    if not said and not names:  # un valore senza grandezza: la dice il ciclo
        wanted = [have for have in cycle if every & _numbers([have])]
    for name in names - {item.dimension for item in said}:  # «rugosità non nel testo»
        found = [have for have in cycle if have.dimension == name]
        if not found:
            return []
        wanted += found
    if not every <= _numbers(wanted):
        return []
    return list(dict.fromkeys(wanted))


def _matches(item: Wanted, line: FigureLine) -> bool:
    """La riga del disegno ha la stessa grandezza e gli stessi numeri, con la stessa unità, e non
    il limite opposto."""
    return any(
        (have.dimension == item.dimension or _edge_as_radius(item, have))
        and item.values <= have.values
        and len({item.limit, have.limit} - {""}) < 2
        for have in _read_values(line.text, drawing=True)
    )


def _edge_as_radius(item: Wanted, have: Wanted) -> bool:
    """Uno spigolo da rompere è disegnato spesso come raggio («R 0,1-0,6»): vale solo per un
    intervallo, che è difficile sia un'altra quota."""
    return {item.dimension, have.dimension} == {"spigoli", "raggio"} and len(item.values) == 2


def _about(item: Wanted, line: FigureLine) -> bool:
    return any(have.dimension == item.dimension for have in _read_values(line.text, drawing=True))


def _captions(document: DocumentInfo) -> dict[str, list[int]]:
    """Le pagine di ogni figura: quelle con la didascalia, se no quelle che la nominano."""
    captions: dict[str, list[int]] = {}
    mentions: dict[str, list[int]] = {}
    for number, line in enumerate(read_lines(document.path), start=1):
        if PAGE_MARKER.match(line) or not (cited := _FIGURE.findall(line)):
            continue
        page = page_at(document.path, number)
        if page is None:
            continue
        if caption := _CAPTION.match(line):
            captions.setdefault(caption[1], []).append(page)
        for figure in cited:
            mentions.setdefault(figure, []).append(page)
    return {figure: captions.get(figure, pages) for figure, pages in mentions.items()}


def pages_to_look(
    note: str,
    description: str,
    documents: Sequence[DocumentInfo],
    evidence: Sequence[Evidence],
) -> tuple[str | None, list[tuple[DocumentInfo, int]]]:
    """La figura citata dalla nota (None se non ne cita una sola) e le pagine da guardare, prima
    quelle vicine al passo letto dal modello. Le figure citate dal ciclo sono quelle del DT."""
    cited = set(_FIGURE.findall(note)) - set(_FIGURE.findall(description))
    figure = next(iter(cited)) if len(cited) == 1 else None
    read = {item.document_key: item.page for item in evidence if item.page is not None}
    found: list[tuple[int, int, DocumentInfo, int]] = []
    for order, document in enumerate(documents):
        try:
            captions = _captions(document)
        except SourceUnavailableError:
            continue
        near = read.get(document.key)
        if near is None and read:
            order += len(documents)  # il modello ha letto un altro documento
        pages = {
            page for name, some in captions.items() if name in (cited or captions) for page in some
        }
        if not pages and near is not None:
            pages = {near}
        found += [(abs(page - near) if near else 0, order, document, page) for page in pages]
    found.sort(key=lambda item: (item[1] >= len(documents), item[0], item[1], item[3]))
    return figure, [(document, page) for _, _, document, page in found[:MAX_PAGES]]


def _place(document: DocumentInfo, page: int, figure: str | None, several: bool) -> str:
    where = f"figura {figure}, pag. {page}" if figure else f"disegno di pag. {page}"
    return f"{where} di {document.key}" if several else where


def _short(line: str) -> str:
    name, _, rest = line.partition(":")
    text = f"{name.strip().lower()} {' '.join(rest.split())}".strip(" .")
    return text if len(text) <= _LINE_MAX else f"{text[: _LINE_MAX - 1].rstrip()}…"


class Drawings:
    """I disegni guardati per una validazione, con un tempo massimo per tutti."""

    def __init__(self, reader: FigureReader, seconds: float) -> None:
        self._reader = reader
        self._until = time.monotonic() + seconds
        self.states: Counter[str] = Counter()
        self.measures: Counter[str] = Counter()  # quote lette, per grandezza
        self._lock = threading.Lock()

    def _late(self) -> bool:
        return time.monotonic() >= self._until

    def look(
        self,
        parts: Sequence[str],
        note: str,
        description: str,
        documents: Sequence[DocumentInfo],
        evidence: Sequence[Evidence],
        sheets: Sequence[TechnicalSheet] = (),
    ) -> tuple[list[Seen], Usage]:
        """Per ogni punto della nota, che cosa dicono i disegni: prima quelli del manuale, poi quelli
        del DT dell'operazione (MG257), solo per i valori che mancano ancora."""
        wanted = [wanted_values(part, description) for part in parts]
        seen = [Seen() for _ in parts]
        usage = Usage()
        if not any(wanted):
            return seen, usage
        figure, pages = pages_to_look(note, description, documents, evidence)
        several = len(documents) > 1
        looked: list[str] = []
        cited: list[tuple[str, FigureLine]] = []
        others: list[tuple[str, FigureLine]] = []  # le altre figure delle stesse pagine
        for document, page in pages:
            reading = self._reader.read(document, page, late=self._late)
            with self._lock:
                self.states[reading.state] += 1
            usage += reading.usage
            if reading.state != "letta":
                continue
            looked.append(_place(document, page, figure, several))
            with self._lock:
                self.measures.update(_dimension(line) for line in reading.lines)
            for line in reading.lines:
                where = _place(document, page, line.figure, several)
                (cited if figure in (None, line.figure) or line.figure is None else others).append(
                    (where, line)
                )
        for item, needed in zip(seen, wanted, strict=True):
            if needed and looked:
                item.looked = ", ".join(looked)
                _compare(item, needed, cited, others)
        for sheet in sheets:
            for page in sheet.picture_pages[:MAX_PAGES]:
                left = [
                    pair for pair in zip(seen, wanted, strict=True) if pair[1] and not pair[0].found
                ]
                if left:
                    usage += self._look_at_sheet(sheet, page, left)
        return seen, usage

    def _look_at_sheet(
        self, sheet: TechnicalSheet, page: int, left: Sequence[tuple[Seen, list[Wanted]]]
    ) -> Usage:
        """MG257: la pagina di un DT con un disegno. Un valore diverso qui non si dice: il disegno
        del DT può essere di un'altra parte del pezzo."""
        reading = self._reader.look(
            ("DT", sheet.sha256, page),
            lambda: page_views(sheet.data, "cartellino", page - 1),
            late=self._late,
        )
        with self._lock:
            self.states[f"DT {reading.state}"] += 1
        if reading.state != "letta":
            return reading.usage
        where = f"DT, pag. {page}"
        lines = [
            (f"figura {x.figure} del {where}" if x.figure else where, x) for x in reading.lines
        ]
        for item, needed in left:
            found = Seen()
            _compare(found, needed, lines, ())
            if found.found:
                item.found, item.text = True, found.text
            else:
                item.looked = ", ".join(filter(None, (item.looked, where)))
        return reading.usage


def _dimension(line: FigureLine) -> str:
    values = _read_values(line.text, drawing=True)
    return values[0].dimension if values else "altro"


def _compare(
    item: Seen,
    needed: Sequence[Wanted],
    cited: Sequence[tuple[str, FigureLine]],
    others: Sequence[tuple[str, FigureLine]],
) -> None:
    """Prima la figura citata, poi le altre della stessa pagina: quale figura guardare lo suppone
    il modello, e la cella scrive quella vera. «Si legge altro» solo dalla figura citata."""
    matched: list[str] = []
    instead: list[str] = []
    for value in needed:
        hits = [
            f"{where}: {_short(line.text)}"
            for where, line in (*cited, *others)
            if _matches(value, line)
        ]
        if hits:
            matched.append(hits[0])
        else:
            near = [f"{where}: {_short(line.text)}" for where, line in cited if _about(value, line)]
            instead += near[:_INSTEAD_MAX]
    item.found = len(matched) == len(needed)
    item.text = "; ".join(dict.fromkeys(matched if item.found else instead))


def in_parallel[T, R](work: Callable[[T], R], items: Sequence[T]) -> list[R]:
    """Le operazioni guardate insieme: ogni pagina è una chiamata al modello di qualche secondo."""
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        return list(pool.map(work, items))
