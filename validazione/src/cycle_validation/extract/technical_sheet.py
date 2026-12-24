"""Il cartellino operativo (DT) EJ200 caricato dall'utente: operazione e righe della tabella.

Com'è fatto (mostrato dall'utente il 15-12): in alto il cartiglio, uguale su ogni pagina, con
il numero dell'operazione (campo *Operation*); poi una tabella con una riga per pezzo:
*Particolare (RN)*, *P/N*, *Q.tà*, *Scheda applicabile* (scheda, data module `E2-…`, metodo) e
la foto; in fondo la tabella *Revision*, che cita anche RN e P/N e non è una riga.

Dal cartiglio si leggono anche (17-12, `FUNZIONALITA_FUTURE.md` 2.4, 2.5, 2.8): il ciclo
(*Router*), la descrizione dell'operazione, la revisione («3 del gg/mm/aaaa»), la data di
emissione (*Date*) e le pagine con la scritta «ATTENZIONE». Etichette su una riga e valori
sulla riga sotto, nello stesso ordine; ogni valore si prende da tutte le pagine (il cartiglio
è uguale su ognuna) e vale il più frequente.

Il testo viene da PDFium con le righe rimesse nell'ordine della pagina: le celle di una riga
della tabella finiscono su righe di testo vicine, non sempre nello stesso ordine. Per questo
ogni riga della tabella si riconosce dal suo data module (uno per riga) e RN, P/N e metodo
vanno al data module più vicino. Niente modello: solo il codice.

MG234 (23-12, primo DT vero di un ciclo di lavaggio): il cartiglio può essere in italiano («Numero
Ciclo», «Descrizione operazione», «Operazione», «Data emissione») e in fondo alla pagina c'è la
tabella «Modifiche»: la data più recente scritta lì è quella del DT, e gli RN che cita non sono
righe. Un pezzo può avere due schede: «PG100 seguita da PG115», oppure «è consentito utilizzare
PG200». È sempre una riga sola: conta la prima.

MG247 (23-12, i DT di cinque lavaggi veri): se il PDF ha le linee della tabella, le righe si
leggono dalle celle (`_grid_rows`): è la lettura più sicura e vede anche le righe senza data
module. Il testo resta per le scansioni e per le pagine dove le celle non tornano.

MG256 (23-12): anche il cartiglio si legge dalle celle (`_box_values`): in italiano il valore sta
nella cella sotto l'etichetta, in inglese nella stessa cella. È l'unico modo per vedere le firme:
una casella vuota nel testo non si vede. Il testo resta la riserva, un valore alla volta.
"""

import re
from collections import Counter
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, field, replace
from datetime import date
from itertools import groupby, pairwise
from pathlib import Path

from cycle_validation.ingest.pdf import PdfDocument, PdfPage
from cycle_validation.ingest.table_cells import PdfCell, PdfMark

# Data module: `E2-A-xx-…`. Va a capo dentro il codice: il pezzo prima del ritorno a capo
# finisce con il trattino e vale come inizio del codice.
DATA_MODULE = re.compile(r"(?<![A-Z0-9])E2(?:-[A-Z0-9]+){3,}-?", re.IGNORECASE)
# RN: `RN-xx-…` (nella tabella senza revisione)
RN_CODE = re.compile(r"(?<![A-Z0-9-])RN(?:-[A-Z0-9]+){2,5}(?![A-Z0-9])", re.IGNORECASE)
# P/N: lettere, cifre, una o due lettere, cifre (le cifre tra parentesi della stessa cella
# sono altri numeri del pezzo, non il P/N)
# MG234: viti, dadi e cuscinetti hanno altre forme: `AB1234-567`, `AB` e sei cifre
PART_NUMBER = re.compile(
    r"(?<![A-Z0-9-])(?!PG)(?:[A-Z]{1,4}\d{3,7}[A-Z]{1,2}\d{1,3}|[A-Z]{1,4}\d{2,6}-\d{3,6}|[A-Z]{2}\d{6})"
    r"(?![A-Z0-9-])"
)
# MG256: nella cella dei P/N vale anche una sigla di un'altra forma (norme, numeri di catalogo),
# fuori dalle parentesi, se quella di prima non trova niente
_OTHER_PART = re.compile(
    r"(?<![\w-])(?!PG\s?\d|RN-)(?=(?:[A-Z./-]*\d){3})[A-Z0-9][A-Z0-9./-]{3,}[A-Z0-9](?![\w-])"
)
_IN_BRACKETS = re.compile(r"\([^()]*(?:\)|$)")
# Un RN scritto con uno spazio al posto di un trattino, solo nella cella dell'RN
_LOOSE_RN = re.compile(r"(?<![A-Z0-9-])RN[\s-]+([A-Z]{2})[\s-]+(\d{3})[\s-]+(\d{3,5})(?!\d)", re.I)
# Sotto i P/N della cella: «(1234 01 668)» e «(12340 003)», gli U.I.N. e S.I.N. (la parentesi in
# fondo a volte manca)
_UIN = re.compile(r"\(\s*\d{3,}(?:\s+\d{2,3}(?:/\d{2,3})?[A-Z]?)+(?![\w-])")
# La scheda sopra il data module: «PG100», «PG 100»
SHEET_CODE = re.compile(r"(?<![A-Z0-9-])PG\s?(\d{2,4})(?![A-Z0-9])", re.IGNORECASE)
# Tra due schede dello stesso pezzo: una dopo l'altra, oppure una al posto dell'altra
_SECOND_SHEET = re.compile(
    r"\b(?:(?P<then>SEGUIT[OA]|A\s+SEGUIRE)|CONSENTIT[OA]|IN\s+ALTERNATIVA|OPPURE)\b", re.IGNORECASE
)
# MG263: «LAVAGGIO ALTERNATIVO» in cima alla cella: la riga ripete il pezzo di sopra
_ALTERNATIVE_ROW = re.compile(r"\bALTERNATIV[OAIE]\b", re.IGNORECASE)
_METHOD = re.compile(r"\bMETODO\s+([A-Z0-9])\b", re.IGNORECASE)
# La tabella *Revision* in fondo alla pagina: da qui le righe non sono pezzi
_REVISION_TABLE = re.compile(
    r"^\s*Revision\s*$|\bApprover\b.*\bDescription\b|\bDate\b\s+\bApprover\b", re.IGNORECASE
)
# Il numero dell'operazione: tre cifre da sole, sulla riga dell'etichetta *Operation* o subito
# sotto (non *Operation Description*, non *Operation Category*)
_OPERATION_LABEL = re.compile(r"\bOperation\b(?!\s+(?:Description|Category))", re.IGNORECASE)
_THREE_DIGITS = re.compile(r"(?<![\w/.,-])(\d{3})(?![\w/.,-])")
# «PG 100» nella descrizione dell'operazione: un numero dopo una sigla non è l'operazione
_AFTER_CODE = re.compile(r"[A-Z]{1,4}\s*$")
# Più lontano di così da un data module, un codice non è della riga
_MAX_DISTANCE = 12
# MG247, in punti della pagina: quanto i bordi di una colonna possono spostarsi tra la testata e
# le righe, e quanto due celle devono stare alla stessa altezza per essere della stessa riga
_COLUMN_SHIFT = 12.0
_BESIDE = 4.0
# Le date del cartiglio e del ciclo: gg/mm/aaaa (anche con «.» o «-», anno di due cifre)
_DATE = r"(\d{1,2})[/.-](\d{1,2})[/.-](\d{4}|\d{2})"
DATE = re.compile(rf"(?<![\d/.-]){_DATE}(?![\d/.-]*\d)")
# La revisione del cartiglio: «3 del 30/06/2026» (anche «of»), accanto a «Revision» o in
# un'altra riga (MG198), oppure «Revision: 3 - 30/06/2026»
_REVISION = re.compile(
    rf"(?:\bRev(?:ision|\.)?\s*:?\s*)?(?<![\w/.-])(\d{{1,3}})\s+(?:del|of)\s+{_DATE}"
    rf"|\bRev(?:ision|\.)?\s*:?\s*(\d{{1,3}})\s*[-,]?\s+{_DATE}"
    # MG248: la prima revisione ha un trattino al posto del numero: «- del 25/05/2026»
    rf"|(?<![\w/.-])(?:-\s*(?:del\s+|of\s+)?|del\s+){_DATE}",
    re.IGNORECASE,
)
# «Revision» nel cartiglio con un numero diverso da 0, o senza numero: una revisione c'è
_REVISION_LABEL = re.compile(r"\bRevision\b\s*:?\s*(\d{1,3})?(?![\d/.-])", re.IGNORECASE)
_ROUTER_LABEL = re.compile(r"\bRouter\b", re.IGNORECASE)
_DESCRIPTION_LABEL = re.compile(r"\bOperation\s+Description\b", re.IGNORECASE)
_DATE_LABEL = re.compile(r"\bDate\b", re.IGNORECASE)
# Un codice del ciclo: lettere, cifre e trattini, con almeno una cifra
_CODE = re.compile(r"(?<![\w-])(?=[A-Z0-9./-]*\d)[A-Z0-9][A-Z0-9./-]{3,}(?![\w-])")
# «ATTENZIONE» scritto in maiuscolo (anche in inglese): un avviso del DT da guardare
_ATTENTION = re.compile(r"\b(?:ATTENZIONE|ATTENTION)\b")
# Dove finisce il cartiglio: la testata della tabella dei pezzi
_TABLE_HEAD = re.compile(
    r"\bParticolare\b.*\bP/N\b|^\s*Particolare\s*(?:\(RN\)\s*)?$", re.IGNORECASE
)
# Il cartiglio in italiano (MG234)
_CYCLE_NUMBER_IT = re.compile(r"\bNumero\s+Ciclo\b", re.IGNORECASE)
_DESCRIPTION_IT = re.compile(r"\bDescrizione\s+operazione\b", re.IGNORECASE)
_ISSUE_IT = re.compile(r"\bData\s+emissione\b", re.IGNORECASE)
# MG239: «Motore Versione Tipo …» e sotto «XX200 MK101 CLEANING …»
_ENGINE_IT = re.compile(r"\bMotore\s+Versione\b", re.IGNORECASE)
_ENGINE_VALUE = re.compile(
    r"(?<![\w-])([A-Z]{1,4}\d{2,4})\s+(?:MK\s?)?(\d{1,4})(?![\w-])", re.IGNORECASE
)
# «Descrizione operazione Operazione»: vale la seconda, l'altra è della descrizione
_OPERATION_IT = re.compile(
    r"\bOperazione\b(?!\s+Operazione\b)(?<!Descrizione Operazione)", re.IGNORECASE
)
_AFTER_SHEET = re.compile(r"\bPG\s*$", re.IGNORECASE)
# La tabella «Modifiche»: il titolo, o una riga che dice cosa è cambiato
_CHANGES_TITLE = re.compile(r"^\s*Modifiche\b", re.IGNORECASE)
_CHANGES_LINE = re.compile(
    r"\bAGG(?:\.\s?TO|TO|IORNAT[OA]|IORNAMENTO)\b|\bINTRODUZIONE\b|\bNUOVA\s+EDIZIONE\b",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class SheetRow:
    """Una riga della tabella del cartellino: un pezzo."""

    page: int
    number: int  # la riga nel cartellino, da 1
    rns: tuple[str, ...]
    part_numbers: tuple[str, ...]
    data_module: str  # finisce con «-» se nella cella va a capo dentro il codice
    method: str | None = None
    sheet: str | None = None  # la scheda, «PG100»
    followed_by: tuple[str, ...] = ()  # «PG100 seguita da PG115»
    alternatives: tuple[str, ...] = ()  # «è consentito utilizzare PG200»
    other_modules: tuple[str, ...] = ()  # MG250: i data module dopo il primo, nella stessa cella
    alternative: bool = False  # MG263: lo stesso pezzo della riga sopra, con un altro lavaggio

    @property
    def modules(self) -> tuple[str, ...]:
        """Tutti i data module della cella, nell'ordine (nessuno se è scritta a parole)."""
        return tuple(code for code in (self.data_module, *self.other_modules) if code)

    def pairs(self) -> list[tuple[str, tuple[str, ...]]]:
        """Gli RN con i loro P/N. Due RN e due P/N vanno a coppie, nell'ordine (deciso
        dall'utente il 15-12: come la tabella *Revision*); un RN solo vale per tutti i P/N;
        altrimenti ogni P/N si cerca in tutti gli RN della riga (`""` = in uno qualsiasi)."""
        if len(self.rns) == 1:
            return [(self.rns[0], self.part_numbers)]
        if len(self.rns) == len(self.part_numbers):
            return [(rn, (pn,)) for rn, pn in zip(self.rns, self.part_numbers, strict=True)]
        return [("", self.part_numbers)]


@dataclass(frozen=True)
class TechnicalSheet:
    """Un cartellino letto: il file, l'operazione del cartiglio e le righe."""

    name: str
    operation: str | None
    rows: tuple[SheetRow, ...]
    pages: int
    router: str | None = None  # il codice del ciclo (*Router*)
    description: str | None = None  # *Operation Description*
    revision: str | None = None  # il numero della revisione
    revision_date: date | None = None
    issue_date: date | None = None  # *Date*: l'emissione
    attention_pages: tuple[int, ...] = ()  # le pagine con la scritta «ATTENZIONE»
    # il cartiglio ha la casella *Revision* (non 0) ma la data non si legge: la data che vale
    # per il ciclo non si sa (MG198)
    revision_unread: bool = False
    # MG234: la data più recente della tabella «Modifiche» (DT in italiano)
    modified_date: date | None = None
    # tutti gli RN della tabella dei pezzi, anche quelli lontani da un data module
    rns: tuple[str, ...] = ()
    engine: str | None = None  # MG239: motore e versione del cartiglio in italiano
    engine_version: str | None = None
    # MG248: le date della tabella *Revision* in fondo (DT in inglese)
    table_dates: tuple[date, ...] = ()
    # MG247: le pagine lette dalle celle della tabella; le altre dal testo
    cell_pages: tuple[int, ...] = ()
    # MG256: le firme del cartiglio (l'etichetta e se c'è un nome o una figura). Vuoto = le caselle
    # non si leggono, e allora non si dice niente
    signatures: tuple[tuple[str, bool], ...] = ()
    # MG257: il testo di tutte le pagine; per i disegni il file (solo in memoria), la sua impronta e
    # le pagine con una figura
    text: str = field(default="", repr=False)
    data: bytes = field(default=b"", repr=False, compare=False)
    sha256: str = ""
    picture_pages: tuple[int, ...] = ()

    @property
    def row_rns(self) -> tuple[str, ...]:
        """Gli RN dei pezzi. Se tutte le pagine sono lette dalle celle sono quelli delle righe: un
        RN nominato in una nota o nella cella della scheda non è di un pezzo."""
        if self.rows and len(self.cell_pages) == self.pages:
            return tuple(dict.fromkeys(rn for row in self.rows for rn in row.rns))
        return self.rns

    @property
    def unsigned(self) -> tuple[str, ...]:
        """Le caselle delle firme vuote."""
        return tuple(label for label, signed in self.signatures if not signed)

    @property
    def date(self) -> date | None:
        """La data che vale per il ciclo: la revisione o l'ultima modifica se c'è, se no
        l'emissione (2.4). None se la revisione c'è ma non si legge."""
        changed = self.revision_date or self.modified_date
        return changed or (None if self.revision_unread else self.issue_date)

    @property
    def date_kind(self) -> str:
        """Che data è `date`."""
        if self.revision_date:
            return "revisione"
        return "ultima modifica" if self.modified_date else "emissione"


@dataclass(frozen=True)
class _Found:
    line: int
    column: int
    value: str


def _found(pattern: re.Pattern[str], lines: list[str], group: int = 0) -> list[_Found]:
    return [
        _Found(number, match.start(), match.group(group).upper())
        for number, line in enumerate(lines)
        for match in pattern.finditer(line)
    ]


def _changes_start(lines: list[str]) -> int | None:
    """Dove comincia la tabella «Modifiche»: il titolo, o la prima riga con una data o con
    «aggiornato» dopo l'ultimo data module (una nota in mezzo alla tabella non la taglia)."""
    title = next((n for n, line in enumerate(lines) if _CHANGES_TITLE.search(line)), None)
    first = len(_header(lines))
    modules = [n for n, line in enumerate(lines[:title]) if DATA_MODULE.search(line)]
    if modules:
        first = max(first, modules[-1] + 1)
    for number in range(first, len(lines) if title is None else title):
        if _CHANGES_LINE.search(lines[number]) or DATE.search(lines[number]):
            return number
    return title


def _table_lines(lines: list[str], italian: bool) -> list[str]:
    """Le righe della pagina fino alla tabella *Revision* o «Modifiche» (esclusa)."""
    if italian:
        return lines[: _changes_start(lines)]
    # una tabella senza data module comincia dove finisce il cartiglio (MG247)
    first = next((n for n, line in enumerate(lines) if DATA_MODULE.search(line)), None)
    start = len(_header(lines)) if first is None else first + 1
    for number in range(start, len(lines)):
        if _REVISION_TABLE.search(lines[number]):
            return lines[:number]
    return lines


def _between(items: list[_Found], after: _Found | None, before: _Found) -> list[_Found]:
    """Quello che nel testo sta tra due codici (dall'inizio, se manca il primo)."""
    start = (after.line, after.column) if after else (-1, -1)
    return [i for i in items if start < (i.line, i.column) < (before.line, before.column)]


def _second_sheet(
    modules: list[_Found], index: int, first: int, found: dict[str, list[_Found]]
) -> _Found | None:
    """MG234: la parola che lega il data module `index` alla riga cominciata da `first`
    («seguita da», «è consentito»); None se è un altro pezzo: la riga prima ha già RN e P/N e
    dopo la parola c'è un altro P/N."""
    words = _between(found["second"], modules[index - 1], modules[index])
    if not words:
        return None
    word = words[-1]
    before = modules[first - 1] if first else None
    complete = all(_between(found[kind], before, word) for kind in ("rn", "pn"))
    return None if complete and _between(found["pn"], word, modules[index]) else word


def _share(items: list[_Found], rows: list[list[_Found]]) -> list[list[_Found]]:
    """MG235: i codici divisi tra le righe della tabella, nell'ordine in cui sono scritti: ogni
    riga ne ha almeno uno (se bastano) e la distanza dai suoi data module è la più piccola. Vale
    sia per il testo scritto riga per riga sia per quello scritto cella per cella."""
    lines = [[module.line for module in row] for row in rows]
    near = [
        item
        for item in sorted(items, key=lambda i: (i.line, i.column))
        if min(abs(line - item.line) for row in lines for line in row) <= _MAX_DISTANCE
    ]
    least = 1 if len(near) >= len(rows) else 0
    # per ogni numero di codici già dati: la distanza totale e dove comincia ogni riga
    best: dict[int, tuple[int, tuple[int, ...]]] = {0: (0, ())}
    for row in lines:
        after: dict[int, tuple[int, tuple[int, ...]]] = {}
        for start, (total, cuts) in best.items():
            cost = total
            for end in range(start, len(near) + 1):
                if end > start:
                    cost += min(abs(line - near[end - 1].line) for line in row)
                # a pari distanza il codice va alla riga sopra: vince il taglio più avanti
                if end - start >= least and (end not in after or cost <= after[end][0]):
                    after[end] = (cost, (*cuts, start))
        best = after
    cuts = (*best[len(near)][1], len(near))
    return [near[first:last] for first, last in pairwise(cuts)]


def _cells(items: list[_Found], ends: list[_Found]) -> list[list[_Found]]:
    """MG237: le celle dei P/N. Dentro una cella i P/N vengono prima degli U.I.N.: un P/N scritto
    dopo un U.I.N. è già del pezzo sotto."""
    cells: list[list[_Found]] = []
    ended = True
    marks = [(i.line, i.column, i) for i in items] + [(e.line, e.column, None) for e in ends]
    for _, _, item in sorted(marks, key=lambda mark: mark[:2]):
        if item is None:
            ended = True
        elif ended:
            cells.append([item])
            ended = False
        else:
            cells[-1].append(item)
    return cells


def _sheets_above(modules: list[_Found], codes: list[_Found]) -> list[str | None]:
    """Per ogni data module la scheda scritta poco sopra (`PG<numero>`), None se manca."""
    sheets: list[str | None] = []
    for index, module in enumerate(modules):
        above = _between(codes, modules[index - 1] if index else None, module)
        near = above and module.line - above[-1].line <= _MAX_DISTANCE
        sheets.append(f"PG{above[-1].value}" if near else None)
    return sheets


def _row_starts(
    modules: list[_Found], sheets: list[str | None], found: dict[str, list[_Found]]
) -> tuple[list[int], dict[int, dict[bool, list[str]]]]:
    """Il data module con cui comincia la riga di ognuno: due schede sono una riga sola. Poi le
    schede in più di ogni riga: `True` quelle da fare dopo, `False` quelle in alternativa."""
    starts: list[int] = []
    others: dict[int, dict[bool, list[str]]] = {}
    for index in range(len(modules)):
        word = _second_sheet(modules, index, starts[-1], found) if index else None
        starts.append(starts[-1] if word else index)
        if word and (code := sheets[index]):
            then = word.value.startswith(("SEGUIT", "A "))
            others.setdefault(starts[-1], {True: [], False: []})[then].append(code)
    return starts, others


def _methods(modules: list[_Found], starts: list[int], found: list[_Found]) -> dict[int, str]:
    """Il metodo di ogni riga. In una riga può mancare: ognuno va al data module più vicino."""
    methods: dict[int, str] = {}
    for item in found:
        index = min(
            range(len(modules)),
            key=lambda i: (abs(modules[i].line - item.line), modules[i].line > item.line),
        )
        if abs(modules[index].line - item.line) <= _MAX_DISTANCE:
            methods.setdefault(starts[index], item.value)
    return methods


def _page_rows(lines: list[str], page: int, first_number: int) -> list[SheetRow]:
    """Le righe della pagina, dalle sue linee senza la tabella *Revision* o «Modifiche»."""
    modules = _found(DATA_MODULE, lines)
    if not modules:
        return []
    found = {
        "rn": _found(RN_CODE, lines),
        "pn": _found(PART_NUMBER, lines),
        "method": _found(_METHOD, lines, 1),
        "sheet": _found(SHEET_CODE, lines, 1),
        "second": _found(_SECOND_SHEET, lines),
    }
    sheets = _sheets_above(modules, found["sheet"])
    starts, others = _row_starts(modules, sheets, found)
    firsts = list(dict.fromkeys(starts))
    groups = [[m for m, first in zip(modules, starts, strict=True) if first == i] for i in firsts]
    shared = {kind: _share(found[kind], groups) for kind in ("rn", "pn")}
    # una cella di P/N per riga: la divisione è quella del DT, senza guardare le distanze
    cells = _cells([item for part in shared["pn"] for item in part], _found(_UIN, lines))
    if len(cells) == len(groups):
        shared["pn"] = cells
    methods = _methods(modules, starts, found["method"])
    rows: list[SheetRow] = []
    for index, rns, part_numbers in zip(firsts, shared["rn"], shared["pn"], strict=True):
        second = others.get(index, {True: [], False: []})
        rows.append(
            SheetRow(
                page=page,
                number=first_number + len(rows),
                rns=tuple(dict.fromkeys(item.value for item in rns)),
                part_numbers=tuple(dict.fromkeys(item.value for item in part_numbers)),
                data_module=modules[index].value,
                method=methods.get(index),
                sheet=sheets[index],
                followed_by=tuple(dict.fromkeys(second[True])),
                alternatives=tuple(dict.fromkeys(second[False])),
                other_modules=tuple(
                    dict.fromkeys(
                        module.value
                        for module, first in zip(modules, starts, strict=True)
                        if first == index and module.value != modules[index].value
                    )
                ),
            )
        )
    return rows


# L'ultima riga del cartiglio, e il titolo della tabella in fondo
_TITLE_BOX = re.compile(
    r"(?:Foglio|Sheet|Autore|Controllato|Compiler|Checker|Approver\s+\w)\b", re.I
)
_FOOT = re.compile(r"\s*(?:Revision|Modifiche)\s*", re.I)
# Una frase di almeno tante parole è una nota, non una riga della tabella
_NOTE_WORDS = 5


@dataclass(frozen=True)
class _Columns:
    """La testata della tabella dei pezzi: le celle delle tre colonne che si leggono."""

    rn: PdfCell
    part: PdfCell
    sheet: PdfCell


def _columns(cells: tuple[PdfCell, ...]) -> _Columns | None:
    """MG247: la testata «Particolare (RN) | P/N | Q.tà | Scheda applicabile | Immagine»."""

    def head(pattern: str, near: PdfCell | None = None) -> PdfCell | None:
        return next(
            (
                cell
                for cell in cells
                if re.match(pattern, cell.text, re.IGNORECASE)
                and (near is None or (cell.left > near.left and _overlap(cell, near) > 0))
            ),
            None,
        )

    rn = head(r"Particolare\b")
    part, sheet = (head(r"P/N\b", rn), head(r"Scheda\b", rn)) if rn else (None, None)
    return _Columns(rn, part, sheet) if rn and part and sheet else None


def _overlap(one: PdfCell, other: PdfCell) -> float:
    """Quanto due celle stanno alla stessa altezza della pagina."""
    return min(one.top, other.top) - max(one.bottom, other.bottom)


def _below_head(cells: tuple[PdfCell, ...], columns: _Columns) -> list[PdfCell]:
    """Le celle tra la testata della tabella e la tabella in fondo («Revision», «Modifiche»), se
    in questa pagina ci sono: il cartiglio e il fondo possono avere i bordi delle colonne."""
    top = columns.rn.bottom + _BESIDE if columns.rn in cells else float("inf")
    if top == float("inf") and (title := [c for c in cells if _TITLE_BOX.match(c.text)]):
        top = min(cell.bottom for cell in title) + _BESIDE
    below = [cell for cell in cells if cell.top <= top]
    foot = max((c.top for c in below if _FOOT.fullmatch(c.text)), default=float("-inf"))
    return [cell for cell in below if cell.bottom >= foot - _BESIDE]


def _in_column(cells: list[PdfCell], head: PdfCell) -> list[PdfCell]:
    """Le celle della colonna, dall'alto in basso: i bordi sono quelli della testata (a volte
    spostati di poco). Le tabelle in fondo alla pagina hanno altri bordi."""
    return [
        cell
        for cell in cells
        if abs(cell.left - head.left) <= _COLUMN_SHIFT
        and abs(cell.right - head.right) <= _COLUMN_SHIFT
    ]


def _notes(page: PdfPage, table: list[PdfCell], columns: _Columns) -> list[str]:
    """Le frasi che non sono righe: fuori dalle celle (sotto la tabella) o in una cella larga come
    la tabella. Una cella larga con RN e P/N può essere una riga letta male: non è una nota."""
    wide = [
        _joined(cell.text)
        for cell in table
        if cell.left <= columns.rn.left + _COLUMN_SHIFT and cell.right >= columns.sheet.left
    ]
    wide = [text for text in wide if not (RN_CODE.search(text) and PART_NUMBER.search(text))]
    return [
        text.upper()
        for text in (*map(_joined, page.loose), *wide)
        if len(text.split()) >= _NOTE_WORDS
    ]


def _joined(text: str) -> str:
    """Il testo della cella con i codici che vanno a capo dopo un trattino rimessi insieme."""
    return re.sub(r"(?<=[A-Z0-9]-)\n(?=[A-Z0-9])", "", text)


def _codes(pattern: re.Pattern[str], text: str, group: int = 0) -> tuple[str, ...]:
    return tuple(dict.fromkeys(match.group(group).upper() for match in pattern.finditer(text)))


def _grid_row(
    page: int, number: int, rn_text: str, part_text: str, sheet_text: str, before: SheetRow | None
) -> SheetRow | None:
    """Un pezzo dalle sue tre celle; None se non hanno codici."""
    rns = _codes(RN_CODE, rn_text) or tuple(
        dict.fromkeys(f"RN-{'-'.join(m.groups())}".upper() for m in _LOOSE_RN.finditer(rn_text))
    )
    part_numbers = _codes(PART_NUMBER, part_text) or _codes(
        _OTHER_PART, _IN_BRACKETS.sub(" ", part_text)
    )
    modules = _codes(DATA_MODULE, sheet_text)
    sheets = [(match.start(), f"PG{match.group(1)}") for match in SHEET_CODE.finditer(sheet_text)]
    if not (rns or part_numbers or modules or sheets):
        return None
    if not rn_text.strip() and before is not None:
        rns = before.rns  # la cella continua dalla riga o dalla pagina sopra
    method = _METHOD.search(sheet_text)
    others: dict[bool, list[str]] = {True: [], False: []}
    for (start, _), (end, code) in pairwise(sheets):
        words = [m for m in _SECOND_SHEET.finditer(sheet_text[start:end])]
        others[bool(words) and words[-1].group("then") is not None].append(code)
    first = sheets[0][1] if sheets else None
    codes = [start for start, _ in sheets] + [m.start() for m in DATA_MODULE.finditer(sheet_text)]
    said = _ALTERNATIVE_ROW.search(sheet_text, 0, min(codes, default=len(sheet_text)))
    same_part = before is not None and bool(set(part_numbers) & set(before.part_numbers))
    return SheetRow(
        page=page,
        number=number,
        rns=rns,
        part_numbers=part_numbers,
        data_module=modules[0] if modules else "",
        method=method.group(1).upper() if method else None,
        sheet=first,
        followed_by=tuple(dict.fromkeys(code for code in others[True] if code != first)),
        alternatives=tuple(dict.fromkeys(code for code in others[False] if code != first)),
        other_modules=modules[1:],
        alternative=said is not None and same_part,
    )


def _grid_rows(
    page: PdfPage, lines: list[str], columns: _Columns, before: list[SheetRow]
) -> list[SheetRow] | None:
    """MG247: le righe della pagina dalle celle della tabella: una per cella dei P/N, con l'RN e
    la scheda che stanno alla stessa altezza (una cella può valere per più righe). None se le
    celle non hanno tutti i P/N e i data module del testo: allora si legge il testo."""
    table = _below_head(page.cells, columns)
    rn_cells, part_cells, sheet_cells = (
        _in_column(table, head) for head in (columns.rn, columns.part, columns.sheet)
    )
    # una riga senza P/N: la sua cella della scheda non è accanto a nessuna cella dei P/N
    alone = [c for c in sheet_cells if not any(_overlap(c, part) > _BESIDE for part in part_cells)]
    rows: list[SheetRow] = []
    for own in sorted([*part_cells, *alone], key=lambda cell: -cell.top):
        texts = [
            "\n".join(_joined(cell.text) for cell in cells if _overlap(cell, own) > _BESIDE)
            for cells in (rn_cells, part_cells, sheet_cells)
        ]
        last = rows[-1] if rows else before[-1] if before else None
        row = _grid_row(
            page.number, len(before) + len(rows) + 1, texts[0], texts[1], texts[2], last
        )
        if row is not None:
            rows.append(row)
    text = "\n".join(lines)
    in_cells = "\n".join(_joined(cell.text) for cell in (*rn_cells, *part_cells, *sheet_cells))
    lost = set(_codes(PART_NUMBER, text)) - set(_codes(PART_NUMBER, in_cells))
    notes = _notes(page, table, columns)
    in_notes = [code for note in notes for code in DATA_MODULE.findall(note)]
    count = len(DATA_MODULE.findall(text)) - len(in_notes)
    whole = all(any(code in note for note in notes) for code in lost)
    return rows if whole and count == len(DATA_MODULE.findall(in_cells)) else None


def _operation(pages: list[list[str]]) -> str | None:
    """Il numero dell'operazione del cartiglio: tre cifre vicino all'etichetta *Operation*,
    il più frequente tra le pagine."""
    return _most(
        match.group(1)
        for lines in pages
        for number, line in enumerate(lines)
        if _OPERATION_LABEL.search(line)
        for near in lines[number : number + 3]
        for match in _THREE_DIGITS.finditer(near)
        if not _AFTER_CODE.search(near[: match.start()])
    )


def _operation_it(headers: list[list[str]]) -> str | None:
    """MG234: l'operazione del cartiglio in italiano: l'ultima cella della riga dei valori."""
    votes: list[str] = []
    for header in headers:
        for number, line in enumerate(header):
            if not _OPERATION_IT.search(line):
                continue
            for near in header[number : number + 4]:
                found = [
                    match.group(1)
                    for match in _THREE_DIGITS.finditer(near)
                    if not _AFTER_SHEET.search(near[: match.start()])
                ]
                if found:
                    votes.append(found[-1])
                    break
    return _most(votes)


def to_date(day: str, month: str, year: str) -> date | None:
    """Una data dai suoi pezzi; None se non esiste (31/02)."""
    try:
        return date(int(year) + (2000 if len(year) == 2 else 0), int(month), int(day))
    except ValueError:
        return None


def dates_in(text: str) -> list[date]:
    """Le date scritte in un testo (gg/mm/aaaa)."""
    return [d for m in DATE.finditer(text) if (d := to_date(*m.groups())) is not None]


def _header(lines: list[str]) -> list[str]:
    """Le righe del cartiglio: fino alla tabella dei pezzi (o alla tabella *Revision*). La
    parola «Revision» da sola su una riga è del cartiglio se dopo c'è ancora *Operation*."""
    for number, line in enumerate(lines):
        if _TABLE_HEAD.search(line) or DATA_MODULE.search(line):
            return lines[:number]
        if _REVISION_TABLE.search(line) and not any(
            _OPERATION_LABEL.search(after) for after in lines[number + 1 :]
        ):
            return lines[:number]
    return lines


def _most[T](values: Iterable[T]) -> T | None:
    """Il valore più frequente (a parità, il primo visto); None se non ce ne sono."""
    votes = Counter(values)
    return votes.most_common(1)[0][0] if votes else None


def _below(header: list[str], label: re.Pattern[str]) -> Iterable[tuple[str, str]]:
    """Per ogni etichetta: il resto della sua riga e la riga sotto."""
    for number, line in enumerate(header):
        match = label.search(line)
        if match:
            after = line[match.end() :]
            yield after, header[number + 1] if number + 1 < len(header) else ""


def _router(header: list[str]) -> Iterable[str]:
    for after, below in _below(header, _ROUTER_LABEL):
        found = _CODE.search(after.upper()) or _CODE.search(below.upper())
        if found:
            yield found.group(0)


def _description(header: list[str]) -> Iterable[str]:
    for after, below in _below(header, _DESCRIPTION_LABEL):
        value = after.split(":", 1)[1] if ":" in after else below
        value = " ".join(value.split())
        if value:
            yield value


def _revision(header: list[str]) -> Iterable[tuple[str, date]]:
    for line in header:
        for match in _REVISION.finditer(line):
            groups = match.groups()
            start = next((i for i in (0, 4) if groups[i]), None)
            number, *day = ("-", *groups[8:]) if start is None else groups[start : start + 4]
            when = to_date(*day)
            if when is not None:
                yield number, when


def _revision_unread(header: list[str]) -> bool:
    return any(
        match.group(1) is None or int(match.group(1)) != 0
        for line in header
        for match in _REVISION_LABEL.finditer(line)
    )


def _issue(header: list[str]) -> Iterable[date]:
    """*Date* del cartiglio: la data sulla riga dell'etichetta o l'ultima di una delle due righe
    sotto (la colonna *Date* è l'ultima), mai quella della revisione."""
    for number, line in enumerate(header):
        if not _DATE_LABEL.search(line):
            continue
        for near in header[number : number + 3]:
            found = dates_in(_REVISION.sub(" ", near))
            if found:
                yield found[-1]
                break


def _values_it(header: list[str], label: re.Pattern[str]) -> Iterable[str]:
    """MG234: il resto della riga dell'etichetta e le tre righe sotto, una alla volta."""
    for number, line in enumerate(header):
        if (match := label.search(line)) is not None:
            yield line[match.end() :]
            yield from header[number + 1 : number + 4]
            return


def _router_it(header: list[str]) -> str | None:
    """Il numero del ciclo: il codice con più trattini, sulla prima riga che ne ha uno. Accanto
    ci sono il motore e la versione, che non hanno trattini."""
    for value in _values_it(header, _CYCLE_NUMBER_IT):
        codes: list[str] = [c for c in _CODE.findall(DATE.sub(" ", value.upper())) if "-" in c]
        if codes:
            return max(codes, key=lambda code: code.count("-"))
    return None


def _description_it(header: list[str]) -> str | None:
    for value in _values_it(header, _DESCRIPTION_IT):
        text = re.sub(r"\s\d{3}\s*$", "", DATE.sub(" ", _OPERATION_IT.sub(" ", value)))
        if re.search(r"[A-Za-z]{3}", text):
            return " ".join(text.split())
    return None


def _issue_it(header: list[str]) -> date | None:
    return next((day for v in _values_it(header, _ISSUE_IT) for day in dates_in(v)), None)


def _engine_it(header: list[str]) -> tuple[str, str] | None:
    """Motore e versione: i valori sulla riga sotto le etichette."""
    for number, line in enumerate(header):
        if _ENGINE_IT.search(line):
            for after in header[number + 1 : number + 3]:
                if value := _ENGINE_VALUE.search(after):
                    return value[1].upper(), value[2]
    return None


# MG256: le etichette del cartiglio. In italiano il valore è nella cella sotto, in inglese nella
# stessa cella dopo l'etichetta
_BOXES_IT = {
    "router": r"Numero\s+Ciclo",
    "description": r"Descrizione\s+operazione",
    "operation": r"Operazione",
    "issue": r"Data\s+emissione",
    "engine": r"Motore",
    "version": r"Versione",
    "Autore": r"Autore",
    "Controllato": r"Controllato",
}
_BOXES_EN = {
    "router": r"Router(?!\s+Description)",
    "description": r"Operation\s+Description",
    "operation": r"Operation(?!\s+(?:Description|Category))",
    "issue": r"Date",
    "revision": r"Revision",
    "engine": r"Engine",
    "Compiler": r"Compiler",
    "Checker": r"Checker",
    "Approver": r"Approver",
}
_PICTURE = 70.0  # punti (2,5 cm): più piccola è una firma o un timbro
_SIGNATURES = ("Autore", "Controllato", "Compiler", "Checker", "Approver")


def _marked(
    marks: tuple[PdfMark, ...], left: float, bottom: float, right: float, top: float
) -> bool:
    """Una figura con il centro nella casella, o che la copre per buona parte: è una firma."""
    for mark in marks:
        wide = min(mark.right, right) - max(mark.left, left)
        tall = min(mark.top, top) - max(mark.bottom, bottom)
        x, y = (mark.left + mark.right) / 2, (mark.bottom + mark.top) / 2
        if (left <= x <= right and bottom <= y <= top) or (
            wide > 0.3 * (right - left) and tall > 0.5 * (top - bottom)
        ):
            return True
    return False


def _value_below(
    cells: tuple[PdfCell, ...], label: PdfCell
) -> tuple[str, tuple[float, float, float, float]] | None:
    """Il valore della casella sotto l'etichetta e dov'è. Una casella vuota non è tra le celle:
    l'altezza è quella dei valori accanto. None se la riga dei valori non si trova."""
    row = [cell for cell in cells if abs(cell.top - label.bottom) <= _BESIDE]
    if not row:
        return None
    own = next((c for c in row if c.left < (label.left + label.right) / 2 < c.right), None)
    bottom = own.bottom if own else max(cell.bottom for cell in row)
    return own.text if own else "", (label.left, bottom, label.right, label.bottom)


def _label(label: str) -> re.Pattern[str]:
    return re.compile(rf"{label}(?:\s*:)?(?=\s|$)", re.IGNORECASE)


def _label_cell(cells: tuple[PdfCell, ...], label: str, *, alone: bool) -> PdfCell | None:
    """La cella dell'etichetta. `alone`: ha solo l'etichetta (il cartiglio in italiano)."""
    pattern = _label(label)
    return next(
        (c for c in cells if (pattern.fullmatch(c.text) if alone else pattern.match(c.text))), None
    )


def _after_label(text: str, label: str) -> str:
    return _label(label).sub("", text, count=1).strip()


def _box_values(page: PdfPage, italian: bool) -> dict[str, str]:
    """I valori del cartiglio dalle sue celle, per etichetta. Per le firme: il nome, «firma» se
    c'è solo una figura, vuoto se non c'è niente; un'etichetta che non si legge non c'è."""
    head = _columns(page.cells)
    cells = tuple(
        cell for cell in page.cells if head is None or cell.bottom >= head.rn.top - _BESIDE
    )
    labels = _BOXES_IT if italian else _BOXES_EN
    found = {
        name: cell
        for name, label in labels.items()
        if (cell := _label_cell(cells, label, alone=italian))
    }
    inside = {name: _after_label(cell.text, labels[name]) for name, cell in found.items()}
    # in inglese il valore è nella cella dell'etichetta; se sono tutte vuote è in quella sotto
    below = italian or not any(inside.values())
    values: dict[str, str] = {}
    for name, cell in found.items():
        text, box = inside[name], (cell.left, cell.bottom, cell.right, cell.top)
        if below:
            if (under := _value_below(cells, cell)) is None:
                continue
            text, box = under
        if name in _SIGNATURES and not re.search(r"[^\W\d_]", text):
            text = "firma" if _marked(page.marks, *box) else ""
        values[name] = text
    return values


def _from_boxes(sheet: TechnicalSheet, boxes: list[dict[str, str]]) -> TechnicalSheet:
    """I valori letti dalle celle al posto di quelli del testo, dove si leggono."""

    def best[T](name: str, read: Callable[[str], T | None]) -> T | None:
        return _most(found for box in boxes if (found := read(box.get(name, ""))) is not None)

    def code(text: str) -> str | None:
        found = _CODE.findall(DATE.sub(" ", _joined(text).upper()))
        return found[0] if len(found) == 1 else None

    def three_digits(text: str) -> str | None:
        return text if re.fullmatch(r"\d{3}", text) else None

    def words(text: str) -> str | None:
        return " ".join(text.split()) if re.search(r"[A-Za-z]{3}", text) else None

    def engine(text: str) -> str | None:
        found = re.fullmatch(r"([A-Z]{1,4}\d{2,4})", text.strip().upper())
        return found[1] if found else None

    def version(text: str) -> str | None:
        found = re.fullmatch(r"(?:MK\s?)?(\d{1,4})", text.strip().upper())
        return found[1] if found else None

    def day(text: str) -> date | None:
        return next(iter(dates_in(text)), None)

    revision = best("revision", lambda text: next(iter(_revision([" ".join(text.split())])), None))
    motor, mark = best("engine", engine), best("version", version)
    names = [name for name in _SIGNATURES if any(name in box for box in boxes)]
    return replace(
        sheet,
        operation=best("operation", three_digits) or sheet.operation,
        router=best("router", code) or sheet.router,
        description=best("description", words) or sheet.description,
        issue_date=best("issue", day) or sheet.issue_date,
        revision=revision[0] if revision else sheet.revision,
        revision_date=revision[1] if revision else sheet.revision_date,
        revision_unread=sheet.revision_unread and revision is None,
        engine=motor if motor and mark else sheet.engine,
        engine_version=mark if motor and mark else sheet.engine_version,
        # il cartiglio è uguale su ogni pagina: basta la firma su una
        signatures=tuple((name, any(box.get(name) for box in boxes)) for name in names),
    )


def _parse_italian(
    document: PdfDocument, pages: list[list[str]], headers: list[list[str]]
) -> TechnicalSheet:
    """MG234: cartiglio in italiano e tabella «Modifiche»."""
    changes = [lines[start:] for lines in pages if (start := _changes_start(lines)) is not None]
    dates = [day for lines in changes for line in lines for day in dates_in(line)]
    engine = _most(filter(None, map(_engine_it, headers)))
    return TechnicalSheet(
        name=document.name,
        operation=_operation_it(headers),
        rows=(),
        pages=len(pages),
        router=_most(filter(None, map(_router_it, headers))),
        description=_most(filter(None, map(_description_it, headers))),
        issue_date=_most(filter(None, map(_issue_it, headers))),
        modified_date=max(dates, default=None),
        # le modifiche ci sono ma senza una data che si legge: non vale l'emissione
        revision_unread=not dates
        and any(re.search(r"\bAGG", line, re.IGNORECASE) for lines in changes for line in lines),
        engine=engine[0] if engine else None,
        engine_version=engine[1] if engine else None,
    )


def parse_technical_sheet(document: PdfDocument) -> TechnicalSheet:
    """Il cartellino letto dal testo del PDF: cartiglio e righe, pagina per pagina."""
    pages = [page.text.splitlines() for page in document.pages]
    headers = [_header(lines) for lines in pages]
    italian = any(
        label.search(line)
        for header in headers
        for line in header
        for label in (_CYCLE_NUMBER_IT, _DESCRIPTION_IT, _ISSUE_IT)
    )
    tables = [_table_lines(lines, italian) for lines in pages]
    rows: list[SheetRow] = []
    columns: _Columns | None = None
    cell_pages: list[int] = []
    for page, lines in zip(document.pages, tables, strict=True):
        columns = _columns(page.cells) or columns
        found = _grid_rows(page, lines, columns, rows) if columns else None
        if found is not None:
            cell_pages.append(page.number)
        rows += _page_rows(lines, page.number, len(rows) + 1) if found is None else found
    sheet = (_parse_italian if italian else _parse_english)(document, pages, headers)
    sheet = _from_boxes(sheet, [_box_values(page, italian) for page in document.pages])
    return replace(
        sheet,
        rows=tuple(rows),
        cell_pages=tuple(cell_pages),
        text=document.text,
        sha256=document.sha256,
        picture_pages=tuple(page.number for page in document.pages if _has_picture(page)),
        rns=_all_rns(rows, tables),
        attention_pages=tuple(
            page.number
            for page, lines in zip(document.pages, pages, strict=True)
            if any(_ATTENTION.search(line) for line in lines)
        ),
    )


def _has_picture(page: PdfPage) -> bool:
    """La pagina ha una foto o un disegno, non solo le firme. Senza le celle non si sa: sì."""
    return not page.cells or any(
        mark.right - mark.left > _PICTURE and mark.top - mark.bottom > _PICTURE
        for mark in page.marks
    )


def _all_rns(rows: list[SheetRow], tables: list[list[str]]) -> tuple[str, ...]:
    """Tutti gli RN del DT: quelli delle righe e quelli nominati nel testo. Un codice che va a
    capo («RN-XX-100-») nel testo è solo un pezzo: vale quello intero della riga."""
    in_rows = [rn for row in rows for rn in row.rns]
    in_text = [
        match.group(0).upper()
        for lines in tables
        for line in lines
        for match in RN_CODE.finditer(line)
        if not line[match.end() :].startswith("-")
    ]
    return tuple(dict.fromkeys([*in_rows, *in_text]))


def _parse_english(
    document: PdfDocument, pages: list[list[str]], headers: list[list[str]]
) -> TechnicalSheet:
    """Il cartiglio in inglese, con la revisione."""
    revision = _most(item for header in headers for item in _revision(header))
    return TechnicalSheet(
        name=document.name,
        operation=_operation(pages),
        rows=(),
        pages=len(pages),
        router=_most(item for header in headers for item in _router(header)),
        description=_most(item for header in headers for item in _description(header)),
        revision=revision[0] if revision else None,
        revision_date=revision[1] if revision else None,
        issue_date=_most(item for header in headers for item in _issue(header)),
        revision_unread=revision is None and any(_revision_unread(header) for header in headers),
        table_dates=tuple(
            dict.fromkeys(
                day
                for lines in pages
                for line in lines[len(_table_lines(lines, italian=False)) :]
                for day in dates_in(line)
            )
        ),
    )


def line_shape(line: str) -> str:
    """Una riga del cartellino senza il testo: quali codici ci sono, nell'ordine (per
    `leggi-dt --struttura`, da mandare in foto)."""
    marks = [
        (match.start(), label)
        for pattern, label in (
            (DATA_MODULE, "[DM]"),
            (RN_CODE, "[RN]"),
            (PART_NUMBER, "[PN]"),
            (_UIN, "[UIN]"),
            (_METHOD, "[METODO]"),
            (_OPERATION_LABEL, "[Operation]"),
            (_REVISION_TABLE, "[Revision]"),
            (_REVISION, "[Revision N del data]"),
            (_ROUTER_LABEL, "[Router]"),
            (_DATE_LABEL, "[Date]"),
            (DATE, "[data]"),
            (_ATTENTION, "[ATTENZIONE]"),
            (SHEET_CODE, "[PG]"),
            (_SECOND_SHEET, "[seconda scheda]"),
            (_CYCLE_NUMBER_IT, "[Numero Ciclo]"),
            (_DESCRIPTION_IT, "[Descrizione operazione]"),
            (_ISSUE_IT, "[Data emissione]"),
            (_OPERATION_IT, "[Operazione]"),
            (_CHANGES_TITLE, "[Modifiche]"),
            (_CHANGES_LINE, "[aggiornato]"),
        )
        for match in pattern.finditer(line)
    ]
    return " ".join(label for _, label in sorted(marks)) or "-"


def describe_sheet(sheet: TechnicalSheet) -> list[str]:
    """Il cartellino letto, senza codici: per riga quanti RN e P/N, se c'è il data module
    (intero o spezzato) e il metodo (per `leggi-dt`, da mandare in foto). Le righe vicine
    che cambiano solo nei P/N stanno in una riga sola, con «|» tra una pagina e l'altra (MG237)."""
    return [*_describe_box(sheet), *_describe_rows(sheet)]


def _describe_box(sheet: TechnicalSheet) -> list[str]:
    """Le pagine e il cartiglio: che cosa si è letto, senza dire i valori."""

    def yes(value: object) -> str:
        return "sì" if value else "no"

    after = (
        yes(sheet.revision_date > sheet.issue_date)
        if sheet.revision_date and sheet.issue_date
        else "-"
    )
    signed = "non lette"
    if sheet.signatures:
        signed = f"{len(sheet.signatures) - len(sheet.unsigned)} su {len(sheet.signatures)}"
        signed += f" (manca {', '.join(sheet.unsigned)})" if sheet.unsigned else ""
    return [
        f"  pagine {sheet.pages}, operazione {sheet.operation or 'non trovata'}, "
        f"righe {len(sheet.rows)}, celle lette in {len(sheet.cell_pages)} pagine su {sheet.pages}",
        f"  cartiglio: ciclo {yes(sheet.router)}, descrizione {yes(sheet.description)}, "
        f"revisione {'non letta' if sheet.revision_unread else yes(sheet.revision_date)}, "
        + ("ultima modifica sì, " if sheet.modified_date else "")
        + f"emissione {yes(sheet.issue_date)}, revisione "
        f"dopo l'emissione {after}, «ATTENZIONE» "
        + (", ".join(f"pag. {n}" for n in sheet.attention_pages) or "no")
        + f", firme {signed}",
    ]


def _describe_rows(sheet: TechnicalSheet) -> list[str]:
    """Le righe dei pezzi, le vicine uguali unite in una."""
    told: list[tuple[SheetRow, str, str]] = []
    for row in sheet.rows:
        module = "no"
        if row.data_module:
            module = "spezzato" if row.data_module.endswith("-") else "sì"
        pairs = "a coppie" if len(row.rns) > 1 and row.pairs()[0][0] else ""
        if len(row.rns) > 1 and not pairs:
            pairs = "RN e P/N non si accoppiano"
        rest = (
            f"data module {module}, metodo {row.method or '-'}, "
            f"scheda {'sì' if row.sheet else 'no'}"
            + (f" (poi {len(row.followed_by)})" if row.followed_by else "")
            + (f" (alternative {len(row.alternatives)})" if row.alternatives else "")
            + (f", {pairs}" if pairs else "")
        )
        told.append((row, f"RN {len(row.rns)}", rest))
    lines: list[str] = []
    for (rns, rest), same in groupby(told, key=lambda t: t[1:]):
        rows = [row for row, _, _ in same]
        first, last = rows[0], rows[-1]
        where = f"riga {first.number}" if first is last else f"righe {first.number}-{last.number}"
        pages = str(first.page) if first.page == last.page else f"{first.page}-{last.page}"
        counts = " | ".join(
            " ".join(str(len(row.part_numbers)) for row in in_page)
            for _, in_page in groupby(rows, key=lambda row: row.page)
        )
        lines.append(f"  {where} (pag. {pages}): {rns}, P/N {counts}, {rest}")
    return lines


def sheet_files(paths: Sequence[Path]) -> list[Path]:
    """I cartellini dati al comando: un file, o tutti i PDF di una cartella in ordine di nome."""
    return [
        found
        for path in paths
        for found in (
            sorted(p for p in path.iterdir() if p.suffix.lower() == ".pdf")
            if path.is_dir()
            else [path]
        )
    ]
