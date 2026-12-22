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
"""

import re
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date

from cycle_validation.ingest.pdf import PdfDocument

# Data module: `E2-A-xx-…`. Va a capo dentro il codice: il pezzo prima del ritorno a capo
# finisce con il trattino e vale come inizio del codice.
_DATA_MODULE = re.compile(r"(?<![A-Z0-9])E2(?:-[A-Z0-9]+){3,}-?", re.IGNORECASE)
# RN: `RN-xx-…` (nella tabella senza revisione)
RN_CODE = re.compile(r"(?<![A-Z0-9-])RN(?:-[A-Z0-9]+){2,5}(?![A-Z0-9])", re.IGNORECASE)
# P/N: lettere, cifre, una o due lettere, cifre (le cifre tra parentesi della stessa cella
# sono altri numeri del pezzo, non il P/N)
_PART_NUMBER = re.compile(r"(?<![A-Z0-9-])[A-Z]{1,4}\d{3,7}[A-Z]{1,2}\d{1,3}(?![A-Z0-9-])")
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
_MAX_DISTANCE = 8
# Le date del cartiglio e del ciclo: gg/mm/aaaa (anche con «.» o «-», anno di due cifre)
_DATE = r"(\d{1,2})[/.-](\d{1,2})[/.-](\d{4}|\d{2})"
DATE = re.compile(rf"(?<![\d/.-]){_DATE}(?![\d/.-]*\d)")
# La revisione del cartiglio: «3 del 30/06/2026» (anche «of»), accanto a «Revision» o in
# un'altra riga (MG198), oppure «Revision: 3 - 30/06/2026»
_REVISION = re.compile(
    rf"(?:\bRev(?:ision|\.)?\s*:?\s*)?(?<![\w/.-])(\d{{1,3}})\s+(?:del|of)\s+{_DATE}"
    rf"|\bRev(?:ision|\.)?\s*:?\s*(\d{{1,3}})\s*[-,]?\s+{_DATE}",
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
_TABLE_HEAD = re.compile(r"\bParticolare\b", re.IGNORECASE)


@dataclass(frozen=True)
class SheetRow:
    """Una riga della tabella del cartellino: un pezzo."""

    page: int
    number: int  # la riga nel cartellino, da 1
    rns: tuple[str, ...]
    part_numbers: tuple[str, ...]
    data_module: str  # finisce con «-» se nella cella va a capo dentro il codice
    method: str | None = None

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

    @property
    def date(self) -> date | None:
        """La data che vale per il ciclo: la revisione se c'è, se no l'emissione (2.4). None
        se la revisione c'è ma non si legge."""
        return self.revision_date or (None if self.revision_unread else self.issue_date)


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


def _table_lines(lines: list[str], first_module: int) -> list[str]:
    """Le righe della pagina fino alla tabella *Revision* (esclusa)."""
    for number in range(first_module + 1, len(lines)):
        if _REVISION_TABLE.search(lines[number]):
            return lines[:number]
    return lines


def _page_rows(lines: list[str], page: int, first_number: int) -> list[SheetRow]:
    modules = _found(_DATA_MODULE, lines)
    if not modules:
        return []
    lines = _table_lines(lines, modules[0].line)
    modules = [item for item in modules if item.line < len(lines)]
    parts: dict[int, dict[str, list[_Found]]] = {
        index: {"rn": [], "pn": [], "method": []} for index in range(len(modules))
    }
    found = {
        "rn": _found(RN_CODE, lines),
        "pn": _found(_PART_NUMBER, lines),
        "method": _found(_METHOD, lines, 1),
    }
    for kind, items in found.items():
        for item in items:
            # al data module più vicino; a pari distanza, a quello sopra
            index = min(
                range(len(modules)),
                key=lambda i: (abs(modules[i].line - item.line), modules[i].line > item.line),
            )
            if abs(modules[index].line - item.line) <= _MAX_DISTANCE:
                parts[index][kind].append(item)
    rows: list[SheetRow] = []
    for index, module in enumerate(modules):
        ordered = {
            kind: [i.value for i in sorted(items, key=lambda i: (i.line, i.column))]
            for kind, items in parts[index].items()
        }
        rows.append(
            SheetRow(
                page=page,
                number=first_number + index,
                rns=tuple(dict.fromkeys(ordered["rn"])),
                part_numbers=tuple(dict.fromkeys(ordered["pn"])),
                data_module=module.value,
                method=ordered["method"][0] if ordered["method"] else None,
            )
        )
    return rows


def _operation(pages: list[list[str]]) -> str | None:
    """Il numero dell'operazione del cartiglio: tre cifre vicino all'etichetta *Operation*,
    il più frequente tra le pagine."""
    votes: Counter[str] = Counter()
    for lines in pages:
        for number, line in enumerate(lines):
            if not _OPERATION_LABEL.search(line):
                continue
            for near in lines[number : number + 3]:
                for match in _THREE_DIGITS.finditer(near):
                    if not _AFTER_CODE.search(near[: match.start()]):
                        votes[match.group(1)] += 1
    return votes.most_common(1)[0][0] if votes else None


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
        if _TABLE_HEAD.search(line) or _DATA_MODULE.search(line):
            return lines[:number]
        if _REVISION_TABLE.search(line) and not any(
            _OPERATION_LABEL.search(after) for after in lines[number + 1 :]
        ):
            return lines[:number]
    return lines


def _most[T](values: Iterable[T]) -> T | None:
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
            number, *day = match.groups()[:4] if match.group(1) else match.groups()[4:]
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


def parse_technical_sheet(document: PdfDocument) -> TechnicalSheet:
    """Il cartellino letto dal testo del PDF: cartiglio e righe, pagina per pagina."""
    pages = [page.text.splitlines() for page in document.pages]
    headers = [_header(lines) for lines in pages]
    rows: list[SheetRow] = []
    for page, lines in zip(document.pages, pages, strict=True):
        rows += _page_rows(lines, page.number, len(rows) + 1)
    revision = _most(item for header in headers for item in _revision(header))
    return TechnicalSheet(
        name=document.name,
        operation=_operation(pages),
        rows=tuple(rows),
        pages=len(pages),
        router=_most(item for header in headers for item in _router(header)),
        description=_most(item for header in headers for item in _description(header)),
        revision=revision[0] if revision else None,
        revision_date=revision[1] if revision else None,
        issue_date=_most(item for header in headers for item in _issue(header)),
        revision_unread=revision is None and any(_revision_unread(header) for header in headers),
        attention_pages=tuple(
            page.number
            for page, lines in zip(document.pages, pages, strict=True)
            if any(_ATTENTION.search(line) for line in lines)
        ),
    )


def line_shape(line: str) -> str:
    """Una riga del cartellino senza il testo: quali codici ci sono, nell'ordine (per
    `leggi-dt --struttura`, da mandare in foto)."""
    marks = [
        (match.start(), label)
        for pattern, label in (
            (_DATA_MODULE, "[DM]"),
            (RN_CODE, "[RN]"),
            (_PART_NUMBER, "[PN]"),
            (_METHOD, "[METODO]"),
            (_OPERATION_LABEL, "[Operation]"),
            (_REVISION_TABLE, "[Revision]"),
            (_REVISION, "[Revision N del data]"),
            (_ROUTER_LABEL, "[Router]"),
            (_DATE_LABEL, "[Date]"),
            (DATE, "[data]"),
            (_ATTENTION, "[ATTENZIONE]"),
        )
        for match in pattern.finditer(line)
    ]
    return " ".join(label for _, label in sorted(marks)) or "-"


def describe_sheet(sheet: TechnicalSheet) -> list[str]:
    """Il cartellino letto, senza codici: per riga quanti RN e P/N, se c'è il data module
    (intero o spezzato) e il metodo (per `leggi-dt`, da mandare in foto)."""

    def yes(value: object) -> str:
        return "sì" if value else "no"

    after = (
        yes(sheet.revision_date > sheet.issue_date)
        if sheet.revision_date and sheet.issue_date
        else "-"
    )
    lines = [
        f"  pagine {sheet.pages}, operazione {sheet.operation or 'non trovata'}, "
        f"righe {len(sheet.rows)}",
        f"  cartiglio: ciclo {yes(sheet.router)}, descrizione {yes(sheet.description)}, "
        f"revisione {'non letta' if sheet.revision_unread else yes(sheet.revision_date)}, emissione {yes(sheet.issue_date)}, revisione "
        f"dopo l'emissione {after}, «ATTENZIONE» "
        + (", ".join(f"pag. {n}" for n in sheet.attention_pages) or "no"),
    ]
    for row in sheet.rows:
        module = "no"
        if row.data_module:
            module = "spezzato" if row.data_module.endswith("-") else "sì"
        pairs = "a coppie" if len(row.rns) > 1 and row.pairs()[0][0] else ""
        if len(row.rns) > 1 and not pairs:
            pairs = "RN e P/N non si accoppiano"
        lines.append(
            f"  riga {row.number} (pag. {row.page}): RN {len(row.rns)}, "
            f"P/N {len(row.part_numbers)}, data module {module}, metodo {row.method or '-'}"
            + (f", {pairs}" if pairs else "")
        )
    return lines
