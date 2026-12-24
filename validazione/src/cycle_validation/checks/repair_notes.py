"""Le RN (repair note) di un ciclo EJ200: i rimandi da una RN all'altra e il P/N per cui valgono.

MG258, dagli appunti del cliente (`FUNZIONALITA_FUTURE.md`, 2.1-2.3):

- una RN rimanda ad altre RN: un codice o un P/N può essere scritto lì. Si seguono al massimo
  `MAX_HOPS` salti e si dice il percorso («RN-100 → RN-200»);
- la prima pagina di una RN elenca i pezzi per cui vale («PART NO.»): il P/N scritto nella stampa
  deve essere lì o in una RN a cui rimanda.

Tutto dal codice, senza modello.
"""

import re
from collections.abc import Iterator, Sequence
from dataclasses import dataclass, field
from pathlib import Path

from cycle_validation.domain.check import Reason
from cycle_validation.domain.cycle import Cycle
from cycle_validation.extract.technical_sheet import RN_CODE
from cycle_validation.kb.documents import PAGE_MARKER, read_lines
from cycle_validation.kb.port import DocumentInfo, KnowledgeBase
from cycle_validation.resolve.civil import resolve_document
from cycle_validation.text import normalize_code

# Salti da una RN all'altra (detto dall'utente: «al massimo 2-3»)
MAX_HOPS = 3
# Quante RN si aprono al massimo seguendo i rimandi
MAX_DOCUMENTS = 10

# MG252: un P/N con il finale («AB12345» + «G» + «01») e come la RN ne scrive più di uno
_PART_ENDING = re.compile(r"([A-Z]{1,4}\d{3,7})([A-Z]{1,2})(\d{1,3})")
_SPACE = r"(?:\s|<BR\s*/?>)*"
_NOTE = re.compile(r"\([^()|]*\)")
_ENDING = re.compile(rf"{_SPACE}(?P<letters>[A-Z]{{0,2}})(?P<digits>\d{{1,3}})(?![A-Z0-9])")
_JOIN = re.compile(rf"{_SPACE}(?P<sign>TO\b|THRU\b|THROUGH\b|AND\b|OR\b|[-/,;&+]){_SPACE}")


def code_in_note(code: str) -> re.Pattern[str]:
    """Il codice nel testo, con spazi ammessi dopo i trattini; un codice che nella stampa va a
    capo (finisce con «-») vale come inizio."""
    parts = [re.escape(part) for part in code.rstrip("-").split("-")]
    body = r"-\s*".join(parts) + (r"-\s*[A-Z0-9]+" if code.endswith("-") else "")
    return re.compile(rf"(?<![A-Z0-9]){body}(?![A-Z0-9])", re.IGNORECASE)


def line_with(
    lines: tuple[str, ...], pattern: re.Pattern[str], first: int, last: int
) -> int | None:
    """La prima riga (da 1) tra `first` e `last` con il codice; anche a cavallo di due righe."""
    for number in range(first, last + 1):
        text = lines[number - 1]
        if PAGE_MARKER.match(text):
            continue
        if pattern.search(text):
            return number
        # a cavallo: solo se il codice non sta tutto nella riga dopo
        after = lines[number] if number < last else ""
        if after and pattern.search(f"{text} {after}") and not pattern.search(after):
            return number
    return None


@dataclass(frozen=True)
class Visited:
    """Una RN aperta e come ci si è arrivati."""

    path: tuple[str, ...]  # i codici delle RN dalla prima a questa
    document: DocumentInfo


@dataclass
class RepairNotes:
    """Le RN di una validazione: risolte una volta, con i rimandi."""

    kb: KnowledgeBase
    _resolved: dict[str, tuple[DocumentInfo | None, Reason | None, str]] = field(
        default_factory=dict
    )
    _cited: dict[Path, tuple[str, ...]] = field(default_factory=dict)

    def resolve(self, name: str) -> tuple[DocumentInfo | None, Reason | None, str]:
        """La RN con quel nome (la issue più recente se il nome non la dice), il problema e il
        messaggio."""
        key = normalize_code(name)
        if key not in self._resolved:
            found = resolve_document(name, self.kb, hint=False)
            usable = found.document if found.problem in (None, Reason.DATO_INCERTO) else None
            message = found.message
            if found.document is None and found.problem is Reason.FONTE_ASSENTE:
                message = f"{normalize_code(name)} non è tra i documenti: va caricata."
            self._resolved[key] = (usable, found.problem, message)
        return self._resolved[key]

    def chain(self, name: str) -> Iterator[Visited]:
        """La RN e quelle a cui rimanda, in larghezza, fino a `MAX_HOPS` salti."""
        start, _, _ = self.resolve(name)
        if start is not None:
            yield from self.chain_from(start)

    def chain_from(self, start: DocumentInfo) -> Iterator[Visited]:
        """Come `chain`, da un documento già scelto (la issue citata dal ciclo): lui e le prime RN
        citate, in tutto al massimo `MAX_DOCUMENTS`."""
        queue = [Visited((start.code or start.key,), start)]
        seen = {start.code or start.key}
        while queue:
            item = queue.pop(0)
            yield item
            if len(item.path) > MAX_HOPS:
                continue
            for code in self._codes_in(item.document):
                if len(seen) >= MAX_DOCUMENTS:
                    break
                other, _, _ = self.resolve(code)
                if other is not None and (other.code or other.key) not in seen:
                    seen.add(other.code or other.key)
                    queue.append(Visited((*item.path, other.code or other.key), other))

    def _codes_in(self, document: DocumentInfo) -> tuple[str, ...]:
        """Le RN scritte nel documento, una volta sola: la catena si rifà per ogni P/N. Si ricorda il
        file, non la chiave: la stessa issue può avere due testi, il suo e «testo non caricato»."""
        if document.path not in self._cited:
            text = "\n".join(read_lines(document.path))
            self._cited[document.path] = tuple(dict.fromkeys(RN_CODE.findall(text)))
        return self._cited[document.path]


def is_repair_note(document: DocumentInfo) -> bool:
    """Il documento è una RN: per il tipo dell'ingestion, se no per la forma del codice."""
    if document.kind:
        return normalize_code(document.kind) == "RN"
    return RN_CODE.match(document.code or document.key) is not None


def _listed(text: str, start: str, letters: str, number: str) -> bool:
    """MG252: il finale del P/N è tra quelli scritti dopo `start`: un elenco («G01/G02»,
    «G01, G02», «G01/02») o un intervallo («P01 TO P05»), anche con una nota tra parentesi o un
    a capo della tabella (`<BR>`) in mezzo."""
    rest = _NOTE.sub(" ", text)
    before: int | None = None  # il numero prima di un «TO», con le stesse lettere
    joined = ""  # il segno prima di questo finale
    while match := _ENDING.match(rest):
        own, digits = match["letters"], match["digits"]
        # senza lettere vale solo dopo «/», con lo stesso numero di cifre
        if not own and (joined != "/" or len(digits) != len(number)):
            return False
        if own in ("", letters) and len(digits) == len(number):
            if int(digits) == int(number):
                return True
            if before is not None and before < int(number) < int(digits):
                return True
        rest = rest[match.end() :]
        sign = _JOIN.match(rest)
        joined = sign["sign"] if sign else ""
        is_range = joined in ("TO", "THRU", "THROUGH", "-")
        before = int(digits) if is_range and own == letters else None
        if sign:
            rest = rest[sign.end() :]
            # «AB12345P01 TO AB12345P05»: il codice ripetuto per intero
            rest = rest.removeprefix(start)
    return False


def line_listing(lines: tuple[str, ...], part: str) -> int | None:
    """MG252: la riga (da 1) dove la RN scrive il P/N in un elenco o in un intervallo."""
    split = _PART_ENDING.fullmatch(part.upper())
    if split is None:
        return None
    start, letters, number = split.groups()
    pattern = re.compile(rf"(?<![A-Z0-9-]){re.escape(start)}(?![0-9])")
    for index, line in enumerate(lines):
        text = line.upper()
        if start not in text or PAGE_MARKER.match(line):
            continue
        after = lines[index + 1].upper() if index + 1 < len(lines) else ""
        after = "" if PAGE_MARKER.match(after) else after
        for match in pattern.finditer(text):
            if _listed(f"{text[match.end() :]} {after}", start, letters, number):
                return index + 1
    return None


def line_of_part(document: DocumentInfo, part: str) -> int | None:
    """La riga (da 1) dove il documento scrive il P/N, anche in un elenco o in un intervallo."""
    lines = read_lines(document.path)
    return line_with(lines, code_in_note(part), 1, len(lines)) or line_listing(lines, part)


# --- il P/N della stampa e quelli per cui vale la RN ----------------------------------------------

# Solo la forma con il finale G o P («AB12345G01»): un numero qualsiasi dopo «P/N» può essere un
# provino, una norma o un attrezzo
_PART = r"(?<![A-Z0-9-])[A-Z]{2}\d{4,6}[GP]\d{2}(?![A-Z0-9-])"
_PART_SHAPE = re.compile(_PART)
_AFTER_LABEL = re.compile(
    rf"\bP\.?\s?/\s?N\b\.?(?P<parts>[\s.:]*{_PART}(?:[\s,;/&]*(?:\b(?:E|O|AND|OR)\b\s*)?{_PART})*)"
)
# «MARCARE P/N …», «PROVINI P/N …», «NUOVO P/N …»: non è il pezzo che entra nel ciclo
_OTHER_PART = re.compile(
    r"\b(?:MARC|MARK|ETCH|INCI|PROVIN|SPECIMEN|TEST\s+PIECE|NUOV|NEW\b|DIVENTA|BECOME|ATTREZZ|TOOL)"
)
_BEFORE = 60
_LISTING = re.compile(r"\bPART\s+(?:NO|NUMBER)S?\b", re.IGNORECASE)
_LISTING_LINES = 60


def printed_parts(cycle: Cycle) -> list[str]:
    """MG258 (2.1): i P/N del pezzo scritti nella stampa: nel campo «DISEGNO» della testata o dopo
    «P/N» nel testo di un'operazione. Vuoto se la stampa non ne scrive (di solito)."""
    found = [part.upper() for part in cycle.part_numbers]
    for operation in cycle.operations:
        text = operation.operation_description.upper()
        for match in _AFTER_LABEL.finditer(text):
            if not _OTHER_PART.search(text[max(0, match.start() - _BEFORE) : match.start()]):
                found += _PART_SHAPE.findall(match["parts"])
    return list(dict.fromkeys(found))


def parts_in(text: str) -> list[str]:
    """I P/N con la forma solita in un testo."""
    return list(dict.fromkeys(_PART_SHAPE.findall(text.upper())))


def listed_parts(document: DocumentInfo) -> tuple[int, list[str]] | None:
    """L'elenco «PART NO.» della RN: la riga (da 1) e i P/N. None se non c'è o non si legge:
    allora non si sa per quali pezzi vale."""
    lines = read_lines(document.path)
    for index, line in enumerate(lines):
        if _LISTING.search(line):
            text = "\n".join(lines[index : index + _LISTING_LINES])
            if parts := parts_in(text):
                return index + 1, parts
    return None


def notes_for_other_parts(
    notes: RepairNotes, documents: Sequence[DocumentInfo], parts: Sequence[str]
) -> tuple[DocumentInfo, int, list[str]] | None:
    """MG258 (2.1): nessuna delle RN del ciclo (né quelle a cui rimandano) ha uno dei P/N della
    stampa: la prima RN con l'elenco, la sua riga e i P/N per cui vale. None se va bene o se non
    si può dire (nessun P/N nella stampa, nessun elenco nelle RN)."""
    if not parts or not documents:
        return None
    for document in documents:
        for item in notes.chain_from(document):
            if any(line_of_part(item.document, part) for part in parts):
                return None
    for document in documents:
        if (listed := listed_parts(document)) is not None:
            return document, *listed
    return None
