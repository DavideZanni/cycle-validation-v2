"""Il cartellino operativo (DT) EJ200 caricato dall'utente: operazione e righe della tabella.

Com'è fatto (mostrato dall'utente il 15-12): in alto il cartiglio, uguale su ogni pagina, con
il numero dell'operazione (campo *Operation*); poi una tabella con una riga per pezzo:
*Particolare (RN)*, *P/N*, *Q.tà*, *Scheda applicabile* (scheda, data module `E2-…`, metodo) e
la foto; in fondo la tabella *Revision*, che cita anche RN e P/N e non è una riga.

Il testo viene da PDFium con le righe rimesse nell'ordine della pagina: le celle di una riga
della tabella finiscono su righe di testo vicine, non sempre nello stesso ordine. Per questo
ogni riga della tabella si riconosce dal suo data module (uno per riga) e RN, P/N e metodo
vanno al data module più vicino. Niente modello: solo il codice.
"""

import re
from collections import Counter
from dataclasses import dataclass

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


def parse_technical_sheet(document: PdfDocument) -> TechnicalSheet:
    """Il cartellino letto dal testo del PDF: operazione e righe, pagina per pagina."""
    pages = [page.text.splitlines() for page in document.pages]
    rows: list[SheetRow] = []
    for page, lines in zip(document.pages, pages, strict=True):
        rows += _page_rows(lines, page.number, len(rows) + 1)
    return TechnicalSheet(
        name=document.name, operation=_operation(pages), rows=tuple(rows), pages=len(pages)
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
        )
        for match in pattern.finditer(line)
    ]
    return " ".join(label for _, label in sorted(marks)) or "-"


def describe_sheet(sheet: TechnicalSheet) -> list[str]:
    """Il cartellino letto, senza codici: per riga quanti RN e P/N, se c'è il data module
    (intero o spezzato) e il metodo (per `leggi-dt`, da mandare in foto)."""
    lines = [
        f"  pagine {sheet.pages}, operazione {sheet.operation or 'non trovata'}, "
        f"righe {len(sheet.rows)}"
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
