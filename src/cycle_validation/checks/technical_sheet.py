"""Controllo `technical_sheet`: nel ciclo di lavaggio EJ200, le righe del cartellino contro gli RN.

Regole dette dall'utente il 15-12 (`DOCUMENTAZIONE.md` 6.7):

- un ciclo è di lavaggio quando la sua descrizione dice «CLEANING» (parole nel profilo);
- per ogni riga del cartellino dell'operazione: l'RN si prende dalla conoscenza su S3 (la
  revisione più recente); nell'RN deve esserci il **P/N** della riga (se manca: Error) e il
  **data module** della riga sotto «Cleaning Procedure» (se manca: Warning);
- due RN e due P/N nella stessa riga vanno a coppie (`SheetRow.pairs`);
- un RN che non ha il P/N o il data module ma rimanda a un altro RN: si segue il rimando, al
  massimo `MAX_HOPS` salti, e si dice il percorso;
- dal cartiglio del DT (17-12, 2.4, 2.5, 2.8): il ciclo (*Router*) deve essere quello della
  stampa (se no Error); la data del DT (revisione, se no emissione) deve essere uguale a quella
  scritta nell'operazione, quando l'operazione ne scrive una (D4: se no Error); revisione non
  successiva all'emissione e descrizione senza parole in comune: Warning da guardare; le scritte
  «ATTENZIONE» si dicono nell'OK;
- il DT contro l'operazione (MG234, 23-12): gli RN della voce «Task» devono essere nel DT (se no
  Error); la scheda del DT deve essere quella dell'operazione (se no Error). Una
  scheda che il testo dell'operazione nomina va bene; «PG100 seguita da PG115»: conta la prima;
- MG251 (23-12): un RN del DT che l'operazione non cita, e una scheda nominata nel testo
  dell'operazione che nel DT non c'è: Warning;
- una casella delle firme del DT vuota (MG256): Error; va bene un nome o una figura. Se le
  caselle non si leggono non si dice niente;
- un valore con l'unità sotto «Cleaning Procedure» dell'RN che né il DT né l'operazione scrivono
  (MG257): Warning;
- un'operazione che non cita un DT (prelievo, controllo finale) non lo deve avere;
- il file del data module caricato (MG239, 23-12), per le righe che lo citano: deve avere il
  «METODO» del DT, se ne scrive (MG242), e lo stesso motore e versione (se no Warning); se non è
  caricato, niente;
- nei cicli di riparazione (MG233, 23-12) solo l'intestazione, e solo dei DT caricati: le righe
  non si guardano e un DT che manca non si segnala;
- tutto dal codice, senza modello.
"""

import re
from collections import Counter
from collections.abc import Iterator, Sequence
from dataclasses import dataclass, field
from datetime import date
from functools import partial

from cycle_validation.checks.base import CheckContext, evidence_at, guarded, make_result
from cycle_validation.checks.missing_details import values_not_in
from cycle_validation.domain.check import CheckName, CheckResult, Evidence, Reason, Target
from cycle_validation.domain.cycle import Cycle, Operation
from cycle_validation.extract.data_module import DataModule
from cycle_validation.extract.technical_sheet import (
    DATA_MODULE,
    PART_NUMBER,
    RN_CODE,
    SHEET_CODE,
    SheetRow,
    TechnicalSheet,
    dates_in,
)
from cycle_validation.kb.documents import PAGE_MARKER, page_at, read_lines
from cycle_validation.kb.port import DocumentInfo, KnowledgeBase
from cycle_validation.resolve.civil import resolve_document
from cycle_validation.text import normalize_code, sheet_key, without_issue

CHECK = CheckName.TECHNICAL_SHEET
# Salti da un RN all'altro (detto dall'utente: «al massimo 2-3»)
MAX_HOPS = 3
# Quanti RN si aprono al massimo seguendo i rimandi di una riga
_MAX_DOCUMENTS = 10
# L'inizio della sezione del lavaggio dentro l'RN: «Cleaning», «1 Cleaning Procedure», anche con
# il testo sulla stessa riga («Cleaning Procedure: clean in accordance with SP …»)
_CLEANING = re.compile(r"^(?:(\d+)(?:\.\d+)*\.?\s+)?cleaning(?:\s+procedures?\b.*|\s*:.*)?$", re.I)
_NUMBERED = re.compile(r"^(\d+)(?:\.\d+)*\.?\s+[A-Za-z]")
# Il titolo che la chiude: fino a tre parole con la maiuscola e «Procedure» («2 Examination
# Procedure», «REPAIR PROCEDURE: …»); «refer to procedure» no (parole minuscole)
_PROCEDURE = re.compile(
    r"^(?:\d+(?:\.\d+)*\.?\s+)?(?:[A-Z][A-Za-z/-]*\s+){1,3}(?i:procedures?)\b(?:\s*:.*|\s+.*)?$"
)
_NUMBER_ONLY = re.compile(r"^\d+(?:\.\d+)*\.?$")
_HEADING_MAX = 60
_SECTION_MAX = 80
# Dalla più grave: il motivo dell'esito è il primo che compare
_PRIORITY = (
    Reason.DT_ALTRO_CICLO,
    Reason.DT_DATA_DIVERSA,
    Reason.RN_DEL_CICLO_ASSENTE_NEL_DT,
    Reason.SCHEDA_DIVERSA_DAL_DT,
    Reason.PN_ASSENTE_NELL_RN,
    Reason.DT_SENZA_FIRMA,
    Reason.DATA_MODULE_ASSENTE_NELL_RN,
    Reason.DATA_MODULE_DA_GUARDARE,
    Reason.RN_DEL_DT_ASSENTE_NEL_CICLO,
    Reason.SCHEDA_DEL_CICLO_ASSENTE_NEL_DT,
    Reason.VALORE_RN_ASSENTE_NEL_DT,
    Reason.DT_REVISIONE_DA_GUARDARE,
    Reason.DT_DESCRIZIONE_DA_GUARDARE,
    Reason.RIFERIMENTO_AMBIGUO,
    Reason.FONTE_ASSENTE,
    Reason.CARTELLINO_NON_LETTO,
)
WASHING_OK = "Lavaggio: controllati cartellino, RN e data module."
HOPS = "Rimandi seguiti:"
# MG233: l'OK del DT in un ciclo di riparazione, con che cosa si è confrontato
HEADER_OK = "Intestazione del DT uguale al ciclo:"
# Le parole che contano per confrontare due descrizioni: almeno 4 lettere
_WORD = re.compile(r"[A-Z]{4,}")
# Una data nella descrizione è quella del DT solo se viene poco dopo la parola DT
_CITES_SHEET = re.compile(r"\bD\.\s?T\b|\bDT\b|\bCARTELLINO\b|\bDETTAGLIO TECNICO\b", re.IGNORECASE)
# MG234: «Task.....: RN-…» sotto l'operazione, anche con più RN di seguito
_TASK_RNS = re.compile(
    rf"\bTASK\b[\s.]*:((?:[\s,;&/]*(?:E\s+)?(?:{RN_CODE.pattern}))+)", re.IGNORECASE
)
# MG252: un P/N con il finale («AB12345» + «G» + «01») e come l'RN ne scrive più di uno
_PART_ENDING = re.compile(r"([A-Z]{1,4}\d{3,7})([A-Z]{1,2})(\d{1,3})")
_SPACE = r"(?:\s|<BR\s*/?>)*"
_NOTE = re.compile(r"\([^()|]*\)")
_ENDING = re.compile(rf"{_SPACE}(?P<letters>[A-Z]{{0,2}})(?P<digits>\d{{1,3}})(?![A-Z0-9])")
_JOIN = re.compile(rf"{_SPACE}(?P<sign>TO\b|THRU\b|THROUGH\b|AND\b|OR\b|[-/,;&+]){_SPACE}")
_NEAR_SHEET = re.compile(r"\b(?:D\.?T\b\.?|CARTELLINO|DETTAGLIO TECNICO).{0,40}", re.IGNORECASE)


def is_washing(cycle_description: str | None, words: list[str]) -> bool:
    """Il ciclo è di lavaggio: la descrizione ha una delle parole del profilo (D3, 15-12)."""
    text = f" {normalize_code(cycle_description or '')} "
    return any(normalize_code(word) in text for word in words if word.strip())


def _lead(line: str) -> str:
    """L'inizio della riga senza i segni del markdown (`##`, `**`, `|` delle tabelle): la prima
    cella, con il numero del paragrafo se sta in una cella da solo."""
    cells = [cell.strip(" #*_\t") for cell in line.split("|")]
    cells = [cell for cell in cells if cell]
    if not cells:
        return ""
    if _NUMBER_ONLY.match(cells[0]) and len(cells) > 1:
        return f"{cells[0]} {cells[1]}"
    return cells[0]


def _heading(line: str) -> str:
    """L'inizio della riga, se è corto come un titolo."""
    text = _lead(line)
    return text if len(text) <= _HEADING_MAX else ""


def cleaning_sections(lines: tuple[str, ...]) -> list[tuple[int, int]]:
    """Le righe (da 1, incluse) delle sezioni «Cleaning Procedure» dell'RN: dal titolo al
    titolo dopo (un'altra «… Procedure» o un numero più alto), al massimo `_SECTION_MAX`."""
    sections: list[tuple[int, int]] = []
    for index, line in enumerate(lines):
        start = _CLEANING.match(_lead(line))
        if start is None:
            continue
        number = int(start.group(1)) if start.group(1) else None
        end = min(index + _SECTION_MAX, len(lines))
        for after in range(index + 1, end):
            lead = _lead(lines[after])
            title = _heading(lines[after])
            numbered = _NUMBERED.match(title)
            if (
                _PROCEDURE.match(lead)
                or _CLEANING.match(lead)
                or (
                    numbered is not None
                    and number is not None
                    and int(numbered.group(1)) > number
                    and not title.endswith(".")
                )
            ):
                end = after
                break
        sections.append((index + 1, end))
    return sections


def _code_pattern(code: str) -> re.Pattern[str]:
    """Il codice nel testo, con spazi ammessi dopo i trattini; un codice che nel cartellino
    va a capo (finisce con «-») vale come inizio."""
    parts = [re.escape(part) for part in code.rstrip("-").split("-")]
    body = r"-\s*".join(parts) + (r"-\s*[A-Z0-9]+" if code.endswith("-") else "")
    return re.compile(rf"(?<![A-Z0-9]){body}(?![A-Z0-9])", re.IGNORECASE)


def _line_with(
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
class _Visited:
    path: tuple[str, ...]  # i codici degli RN dal primo a questo
    document: DocumentInfo


@dataclass
class _Rns:
    """Gli RN di una validazione: risolti una volta, con i rimandi."""

    kb: KnowledgeBase
    _resolved: dict[str, tuple[DocumentInfo | None, Reason | None, str]] = field(
        default_factory=dict
    )

    def resolve(self, name: str) -> tuple[DocumentInfo | None, Reason | None, str]:
        key = normalize_code(name)
        if key not in self._resolved:
            found = resolve_document(name, self.kb)
            usable = found.document if found.problem in (None, Reason.DATO_INCERTO) else None
            self._resolved[key] = (usable, found.problem, found.message)
        return self._resolved[key]

    def chain(self, name: str) -> Iterator[_Visited]:
        """L'RN e quelli a cui rimanda, in larghezza, fino a `MAX_HOPS` salti."""
        start, _, _ = self.resolve(name)
        if start is None:
            return
        queue = [_Visited((start.code or start.key,), start)]
        seen = {start.code or start.key}
        while queue and len(seen) <= _MAX_DOCUMENTS:
            item = queue.pop(0)
            yield item
            if len(item.path) > MAX_HOPS:
                continue
            for code in dict.fromkeys(RN_CODE.findall("\n".join(read_lines(item.document.path)))):
                other, _, _ = self.resolve(code)
                if other is not None and (other.code or other.key) not in seen:
                    seen.add(other.code or other.key)
                    queue.append(_Visited((*item.path, other.code or other.key), other))


@dataclass(frozen=True)
class _Problem:
    reason: Reason
    text: str
    row: SheetRow | None = None  # la riga del cartellino, se il problema è di una riga


@dataclass
class _Outcome:
    problems: list[_Problem] = field(default_factory=list)
    evidence: list[Evidence] = field(default_factory=list)
    hops: list[str] = field(default_factory=list)
    # cosa si è confrontato con il ciclo, e cosa di questo non torna
    compared: list[str] = field(default_factory=list)
    different: set[str] = field(default_factory=set)
    notes: list[str] = field(default_factory=list)  # si dicono nell'OK

    def equal(self) -> list[str]:
        """Le cose confrontate che tornano, una volta sola."""
        return [item for item in dict.fromkeys(self.compared) if item not in self.different]


def spans(numbers: Sequence[int]) -> str:
    """«1-28, 30»."""
    ranges: list[list[int]] = []
    for number in numbers:
        if ranges and number == ranges[-1][1] + 1:
            ranges[-1][1] = number
        else:
            ranges.append([number, number])
    return ", ".join(str(a) if a == b else f"{a}-{b}" for a, b in ranges)


def _numbers(rows: list[SheetRow]) -> str:
    """«Riga 3 (pag. 1)», «Righe 1-28, 30»."""
    if len(rows) == 1:
        return f"Riga {rows[0].number} (pag. {rows[0].page})"
    return f"Righe {spans(sorted({row.number for row in rows}))}"


def _texts(problems: list[_Problem]) -> list[str]:
    """I testi, una volta sola: le righe con lo stesso problema insieme."""
    rows: dict[str, list[SheetRow]] = {}
    for problem in problems:
        rows.setdefault(problem.text, []).extend([problem.row] if problem.row else [])
    return [f"{_numbers(found)}: {text}" if found else text for text, found in rows.items()]


def _via(path: tuple[str, ...]) -> str:
    return f" (trovato in {' → '.join(path)})" if len(path) > 1 else ""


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


def _line_listing(lines: tuple[str, ...], part: str) -> int | None:
    """MG252: la riga (da 1) dove l'RN scrive il P/N in un elenco o in un intervallo."""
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


def _find_part_number(rns: _Rns, names: list[str], part: str) -> tuple[_Visited, int] | None:
    pattern = _code_pattern(part)
    for name in names:
        for item in rns.chain(name):
            lines = read_lines(item.document.path)
            line = _line_with(lines, pattern, 1, len(lines)) or _line_listing(lines, part)
            if line is not None:
                return item, line
    return None


@dataclass(frozen=True)
class _ModuleSearch:
    found: tuple[_Visited, int] | None
    elsewhere: bool  # il data module è negli RN, ma non sotto «Cleaning Procedure»
    sections: int  # quante sezioni «Cleaning Procedure» hanno gli RN aperti
    # MG236: i data module scritti lì e l'RN che li scrive (il primo RN che ne ha)
    written: tuple[str, ...] = ()
    written_in: str = ""
    # MG257: le righe della sezione del data module, se si vede dove finisce
    section: tuple[int, int] | None = None


def _find_data_module(rns: _Rns, names: list[str], module: str) -> _ModuleSearch:
    """Il data module sotto «Cleaning Procedure»; se non c'è, se è altrove negli RN."""
    pattern = _code_pattern(module)
    elsewhere = False
    count = 0
    written: tuple[str, ...] = ()
    written_in = ""
    for name in names:
        for item in rns.chain(name):
            lines = read_lines(item.document.path)
            sections = cleaning_sections(lines)
            count += len(sections)
            for first, last in sections:
                line = _line_with(lines, pattern, first, last)
                if line is not None:
                    closed = last < min(first - 1 + _SECTION_MAX, len(lines))
                    section = (first, last) if closed else None
                    return _ModuleSearch((item, line), elsewhere, count, section=section)
                if not written:
                    text = "\n".join(lines[first - 1 : last])
                    written = tuple(
                        dict.fromkeys(code.upper() for code in DATA_MODULE.findall(text))
                    )
                    written_in = item.path[-1] if written else ""
            elsewhere = elsewhere or _line_with(lines, pattern, 1, len(lines)) is not None
    return _ModuleSearch(None, elsewhere, count, written, written_in)


def is_plain(row: SheetRow) -> bool:
    """MG247: una riga con il solo pezzo, senza RN né scheda («imbustare il particolare», nei DT
    di preservazione): con gli RN non c'è niente da confrontare."""
    return not (row.rns or row.sheet or row.data_module)


_VALUES_MAX = 3  # quanti valori della RN si scrivono nella cella


def _check_rn_values(search: _ModuleSearch, row: SheetRow, told: str, outcome: _Outcome) -> None:
    """MG257 (appunti del cliente): un valore con l'unità scritto sotto «Cleaning Procedure» della RN
    (tempi, temperature, misure) deve essere nel DT, o nel testo dell'operazione. `told`: tutti e
    due i testi. Un avviso solo, e solo se si vede dove finisce la sezione."""
    if search.found is None or search.section is None:
        return
    document = search.found[0].document
    lines = read_lines(document.path)[search.section[0] - 1 : search.section[1]]
    text = "\n".join(line for line in lines if not PAGE_MARKER.match(line))
    if missing := values_not_in(text, [told]):
        shown = ", ".join(missing[:_VALUES_MAX]) + (" e altri" if missing[_VALUES_MAX:] else "")
        message = (
            f"per il lavaggio l'RN {search.found[0].path[-1]} scrive {shown}: nel DT e "
            "nell'operazione non c'è."
        )
        outcome.problems.append(_Problem(Reason.VALORE_RN_ASSENTE_NEL_DT, message, row))


def _check_row(rns: _Rns, row: SheetRow, outcome: _Outcome, told: str = "") -> None:
    if is_plain(row):
        return
    if not row.rns or not row.part_numbers:
        missing = "l'RN" if not row.rns else "il P/N"
        outcome.problems.append(_Problem(Reason.CARTELLINO_NON_LETTO, f"{missing} non letto.", row))
        return
    readable: list[str] = []
    for rn in row.rns:
        document, problem, message = rns.resolve(rn)
        if document is None:
            reason = problem if problem is Reason.RIFERIMENTO_AMBIGUO else Reason.FONTE_ASSENTE
            outcome.problems.append(_Problem(reason, message, row))
        else:
            readable.append(rn)
    if not readable:
        return
    # MG246: manca una RN della riga, quello che non si trova può essere lì: basta il suo Warning
    incomplete = len(readable) < len(row.rns)
    for rn, parts in row.pairs():
        names = [rn] if rn else readable
        if rn and rn not in readable:
            continue
        for part in parts:
            found = _find_part_number(rns, names, part)
            if found is None and not rn and incomplete:
                continue
            if found is None:
                outcome.problems.append(
                    _Problem(
                        Reason.PN_ASSENTE_NELL_RN,
                        f"il P/N {part} non è nell'RN {' / '.join(names)}.",
                        row,
                    )
                )
            else:
                outcome.evidence.append(evidence_at(found[0].document, found[1]))
                if via := _via(found[0].path):
                    outcome.hops.append(f"P/N {part}{via}")
    if not row.data_module:  # MG247: la scheda è scritta a parole («eseguire sabbiatura …»)
        return
    # solo il primo della cella: gli altri sono della scheda dopo o di quella in alternativa, che
    # l'RN di solito non scrive
    search = _find_data_module(rns, readable, row.data_module)
    found_module = search.found
    if found_module is None and incomplete:
        return
    if found_module is None:
        module, rn_names = row.data_module.rstrip("-"), " / ".join(readable)
        if not search.sections:
            message = (
                f"il data module {module} non si controlla: nel testo dell'RN {rn_names} "
                "non si trova il titolo «Cleaning Procedure»"
            )
        elif search.elsewhere:
            message = (
                f"il data module {module} è nell'RN {rn_names} ma non sotto «Cleaning Procedure»"
                + (f", dove c'è {', '.join(search.written)}" if search.written else "")
            )
        elif search.written:
            message = (
                f"il DT scrive {module}, l'RN {search.written_in} scrive "
                f"{', '.join(search.written)}"
            )
        else:
            message = f"il data module {module} non è nell'RN {rn_names}"
        outcome.problems.append(_Problem(Reason.DATA_MODULE_ASSENTE_NELL_RN, f"{message}.", row))
    else:
        outcome.evidence.append(evidence_at(found_module[0].document, found_module[1]))
        if via := _via(found_module[0].path):
            outcome.hops.append(f"data module{via}")
        if told:
            _check_rn_values(search, row, told, outcome)


def _check_module_files(
    modules: tuple[DataModule, ...], sheets: tuple[TechnicalSheet, ...], outcome: _Outcome
) -> None:
    """MG239: i data module caricati contro le righe del DT che li citano."""
    good: list[str] = []
    for module in modules:
        fine = True
        cited = False
        for sheet in sheets:
            rows = [row for row in sheet.rows if any(map(module.is_cited, row.modules))]
            cited = cited or bool(rows)
            for row in rows:
                # MG242: i data module veri non scrivono metodi: allora non si confronta. Il
                # metodo della cella è quello del primo data module
                if (
                    row.method
                    and module.is_cited(row.data_module)
                    and module.methods
                    and row.method.upper() not in module.methods
                ):
                    fine = False
                    text = (
                        f"il DT scrive METODO {row.method}, nel file del data module {module.code} "
                        f"ci sono solo i metodi {', '.join(sorted(module.methods))}."
                    )
                    outcome.problems.append(_Problem(Reason.DATA_MODULE_DA_GUARDARE, text, row))
            if rows and (different := other_engine(module, sheet)):
                fine = False
                outcome.problems.append(_Problem(Reason.DATA_MODULE_DA_GUARDARE, different))
        if cited and fine:
            good.append(module.code or "")
    if good:
        outcome.notes.append(f"File del data module controllato: {', '.join(good)}.")


def other_engine(module: DataModule, sheet: TechnicalSheet) -> str:
    """Il motore o la versione del data module, se non sono quelli del DT."""
    if not (sheet.engine and sheet.engine_version and module.engine and module.versions):
        return ""
    if sheet.engine == module.engine and sheet.engine_version in module.versions:
        return ""
    return (
        f"Il file del data module {module.code} è per {module.engine} "
        f"{', '.join(sorted(module.versions))}, il DT per {sheet.engine} {sheet.engine_version}."
    )


def _words(text: str) -> set[str]:
    return set(_WORD.findall(text.upper()))


def _written_dates(operation: Operation) -> list[date]:
    """La data del DT scritta nel ciclo: la riga «D.T. gg-mm-aa» sopra l'operazione (MG198),
    se no le date accanto a «DT» nella descrizione."""
    if operation.technical_sheet_date is not None:
        return [operation.technical_sheet_date]
    near = _NEAR_SHEET.findall(operation.operation_description)
    return list(dict.fromkeys(day for text in near for day in dates_in(text)))


def _day(when: date) -> str:
    return when.strftime("%d/%m/%Y")


def _check_header(
    ctx: CheckContext, operation: Operation, sheet: TechnicalSheet, label: str, outcome: _Outcome
) -> None:
    """Il cartiglio del DT contro il ciclo; segna che cosa ha potuto confrontare."""
    cycle_code = ctx.cycle.cycle_code
    if sheet.router and cycle_code:
        outcome.compared.append("ciclo")
        if normalize_code(sheet.router) != normalize_code(cycle_code):
            outcome.different.add("ciclo")
            outcome.problems.append(
                _Problem(
                    Reason.DT_ALTRO_CICLO,
                    f"{label} è del ciclo {sheet.router}, la stampa è del ciclo {cycle_code}.",
                )
            )
    revision, issue = sheet.revision_date, sheet.issue_date
    if revision and issue and sheet.revision not in ("0", "-") and revision <= issue:
        outcome.problems.append(
            _Problem(
                Reason.DT_REVISIONE_DA_GUARDARE,
                f"{label}: la revisione {sheet.revision} del {_day(revision)} non è successiva "
                f"all'emissione del {_day(issue)}.",
            )
        )
    written = _written_dates(operation)
    if sheet.revision_unread and issue in written:
        # MG243: la stampa ha la data dell'emissione: va bene, e l'OK dice che cosa non si legge
        outcome.compared.append("data")
        outcome.notes.append(
            f"{label}: la data della revisione non si legge, quella della stampa è l'emissione."
        )
    elif written and sheet.revision_unread:
        outcome.problems.append(
            _Problem(
                Reason.DT_REVISIONE_DA_GUARDARE,
                f"{label}: la data della revisione non si legge, nel ciclo la data del DT è "
                f"{', '.join(map(_day, written))}.",
            )
        )
    if sheet.date and written:
        outcome.compared.append("data")
        if sheet.date not in written:
            outcome.different.add("data")
            text = (
                f"Nell'operazione la data del DT è {', '.join(map(_day, written))}, "
                f"{label[0].lower()}{label[1:]} è del {_day(sheet.date)} ({sheet.date_kind})."
            )
            if set(written) & set(sheet.table_dates):  # MG248
                text += (
                    " La data della stampa è nella tabella «Revision» in fondo al DT: "
                    "la casella in alto non è aggiornata."
                )
            outcome.problems.append(_Problem(Reason.DT_DATA_DIVERSA, text))
    if sheet.description and _words(operation.operation_description):
        outcome.compared.append("descrizione")
        if not _words(sheet.description) & _words(operation.operation_description):
            outcome.different.add("descrizione")
            outcome.problems.append(
                _Problem(
                    Reason.DT_DESCRIZIONE_DA_GUARDARE,
                    f"{label}: la descrizione dell'operazione non ha parole in comune con quella "
                    "del ciclo.",
                )
            )
    if sheet.unsigned:
        outcome.problems.append(
            _Problem(
                Reason.DT_SENZA_FIRMA,
                f"{label}: manca la firma in {', '.join(f'«{box}»' for box in sheet.unsigned)}.",
            )
        )
    elif sheet.signatures:
        outcome.notes.append(f"{label}: firme presenti.")
    if sheet.attention_pages:
        pages = ", ".join(str(page) for page in sheet.attention_pages)
        outcome.notes.append(f"{label} ha scritte «ATTENZIONE» (pag. {pages}).")


def cites_sheet(operation: Operation) -> bool:
    """L'operazione ha un DT: la data «D.T.» sopra il numero o il DT nominato nel testo."""
    return operation.technical_sheet_date is not None or bool(
        _CITES_SHEET.search(operation.operation_description)
    )


def task_rns(operation: Operation) -> list[str]:
    """MG234: gli RN della voce «Task» sotto l'operazione."""
    lists = _TASK_RNS.findall(operation.operation_description)
    return list(dict.fromkeys(code.upper() for text in lists for code in RN_CODE.findall(text)))


def _check_task_rns(
    operation: Operation, sheets: tuple[TechnicalSheet, ...], outcome: _Outcome
) -> None:
    """Gli RN dell'operazione devono essere nel DT (Error); quelli in più del DT si guardano
    (MG251: Warning)."""
    cited = task_rns(operation)
    in_sheets = {without_issue(rn) for sheet in sheets for rn in sheet.rns}
    # MG256: in più sono solo gli RN dei pezzi, non uno nominato in una nota
    in_rows = {without_issue(rn) for sheet in sheets for rn in sheet.row_rns}
    rows = [row for sheet in sheets for row in sheet.rows]
    if not cited or not (in_sheets or (rows and all(map(is_plain, rows)))):
        return
    outcome.compared.append("RN")
    missing = [rn for rn in cited if without_issue(rn) not in in_sheets]
    if missing:
        outcome.different.add("RN")
        one = len(missing) == 1
        outcome.problems.append(
            _Problem(
                Reason.RN_DEL_CICLO_ASSENTE_NEL_DT,
                f"{'La RN' if one else 'Le RN'} {', '.join(missing)} dell'operazione (voce «Task») "
                f"non {'è' if one else 'sono'} nel DT."
                + "".join(
                    f" Nel DT c'è {near}: cambia una sola cifra."
                    for rn in missing
                    if (near := _one_digit_off(rn, in_sheets, cited))
                ),
            )
        )
    # quelli nominati nel testo, e quelli già detti sopra per una cifra, non sono in più
    in_print = {without_issue(rn) for rn in RN_CODE.findall(operation.operation_description)}
    told = {_one_digit_off(rn, in_sheets, cited) for rn in missing}
    if extra := sorted(in_rows - in_print - told):
        outcome.different.add("RN")
        one = len(extra) == 1
        outcome.problems.append(
            _Problem(
                Reason.RN_DEL_DT_ASSENTE_NEL_CICLO,
                f"{'La RN' if one else 'Le RN'} {', '.join(extra)} del DT non "
                f"{'è' if one else 'sono'} nell'operazione.",
            )
        )


def _one_digit_off(rn: str, in_sheets: set[str], cited: list[str]) -> str:
    """MG249: l'RN del DT uguale a questo tranne una cifra, se l'operazione non lo cita già:
    quasi sempre è un errore di battitura."""
    own, others = without_issue(rn), {without_issue(code) for code in cited}
    near = [
        code
        for code in sorted(in_sheets - others)
        if len(code) == len(own)
        and sum(a != b for a, b in zip(own, code, strict=True)) == 1
        and own.rsplit("-", 1)[-1] == code.rsplit("-", 1)[-1]
    ]
    return near[0] if len(near) == 1 else ""


def _check_process_sheet(operation: Operation, rows: list[SheetRow], outcome: _Outcome) -> None:
    """La scheda di ogni riga del DT contro quella dell'operazione. Senza la riga SCHEDA valgono
    le schede nominate nel testo; se non ce n'è nessuna non si confronta."""
    own = operation.process_sheet.code if operation.process_sheet else None
    named = [f"PG{code}" for code in SHEET_CODE.findall(operation.operation_description)]
    allowed = {sheet_key(code) for code in [own, *named] if code}
    with_sheet = [row for row in rows if row.sheet]
    if not allowed or not with_sheet:
        return
    outcome.compared.append("scheda")
    in_cycle = own or ", ".join(dict.fromkeys(named))
    for row in with_sheet:
        if sheet_key(row.sheet or "") not in allowed:
            outcome.different.add("scheda")
            text = f"la scheda nel DT è {row.sheet}, nell'operazione è {in_cycle}."
            outcome.problems.append(_Problem(Reason.SCHEDA_DIVERSA_DAL_DT, text, row))
    _check_named_sheets(own, named, with_sheet, outcome)
    unread = [row for row in rows if not row.sheet and row.data_module]
    if unread:
        outcome.notes.append(f"{_numbers(unread)}: scheda non letta nel DT.")


def _check_named_sheets(
    own: str | None, named: list[str], rows: list[SheetRow], outcome: _Outcome
) -> None:
    """MG251: le schede nominate nel testo dell'operazione devono essere nel DT, in una riga
    qualsiasi, anche come seconda o in alternativa (se no Warning)."""
    in_sheet = {
        sheet_key(code)
        for row in rows
        for code in (row.sheet, *row.followed_by, *row.alternatives)
        if code
    }
    if "scheda" in outcome.different:  # l'Error della riga ha già detto la scheda del ciclo
        in_sheet |= {sheet_key(own)} if own else set(map(sheet_key, named))
    if missing := [code for code in dict.fromkeys(named) if sheet_key(code) not in in_sheet]:
        outcome.different.add("scheda")
        one = len(missing) == 1
        text = (
            f"{'La scheda' if one else 'Le schede'} {', '.join(missing)} "
            f"{'nominata' if one else 'nominate'} nel testo dell'operazione non "
            f"{'è' if one else 'sono'} nel DT."
        )
        outcome.problems.append(_Problem(Reason.SCHEDA_DEL_CICLO_ASSENTE_NEL_DT, text))


def _note_second_sheets(rows: list[SheetRow], outcome: _Outcome) -> None:
    """La seconda scheda di un pezzo si dice nell'OK."""
    found = [
        _Problem(
            Reason.VERIFICATO,
            f"{row.sheet or 'scheda'} seguita da {', '.join(row.followed_by)}.",
            row,
        )
        for row in rows
        if row.followed_by
    ]
    found += [
        _Problem(
            Reason.VERIFICATO,
            f"{row.sheet or 'scheda'}, in alternativa {', '.join(row.alternatives)}.",
            row,
        )
        for row in rows
        if row.alternatives
    ]
    outcome.notes += _texts(found)


def _decide(
    ctx: CheckContext,
    rns: _Rns,
    target: Target,
    operation: Operation,
    sheets: tuple[TechnicalSheet, ...],
) -> CheckResult:
    if not sheets:
        # MG234: se la stampa dice quali operazioni hanno un DT, alle altre non serve
        if not cites_sheet(operation) and any(map(cites_sheet, ctx.cycle.operations)):
            text = "Nella stampa questa operazione non ha un DT."
            return make_result(CHECK, target, Reason.CAMPO_ASSENTE, text)
        return make_result(
            CHECK,
            target,
            Reason.CARTELLINO_MANCANTE,
            "Manca il cartellino operativo (DT) di questa operazione: caricalo insieme al ciclo.",
        )
    outcome = _Outcome()
    for number, sheet in enumerate(sheets, 1):
        label = f"Il DT {number} di {len(sheets)}" if len(sheets) > 1 else "Il DT"
        _check_header(ctx, operation, sheet, label, outcome)
    if not ctx.washing:
        return _header_only(target, outcome)
    rows = [row for sheet in sheets for row in sheet.rows]
    if not rows:
        outcome.problems.append(
            _Problem(
                Reason.CARTELLINO_NON_LETTO,
                "Il cartellino caricato non ha righe lette (RN, P/N, data module): controllare "
                "a mano.",
            )
        )
    else:
        _check_task_rns(operation, sheets, outcome)
        _check_process_sheet(operation, rows, outcome)
        _note_second_sheets(rows, outcome)
    told = "\n".join([operation.operation_description, *(sheet.text for sheet in sheets)])
    for row in rows:
        _check_row(rns, row, outcome, told)
    _check_module_files(ctx.data_modules, sheets, outcome)
    evidence = list(dict.fromkeys(outcome.evidence))
    equal = outcome.equal()
    header = f" DT uguale al ciclo: {', '.join(equal)}." if equal else ""
    hops = f" {HOPS} {'; '.join(outcome.hops)}." if outcome.hops else ""
    plain = [row for row in rows if is_plain(row)]
    if not outcome.problems and len(plain) == len(rows) and not equal:
        text = "Del DT non si leggono l'intestazione, gli RN e le schede: controllare a mano."
        return make_result(CHECK, target, Reason.CARTELLINO_NON_LETTO, text)
    if not outcome.problems:
        notes = "".join(f" {note}" for note in outcome.notes)
        checked = len(rows) - len(plain)
        said = f" {checked} righe: P/N e data module trovati negli RN." if checked else ""
        if plain:
            said += f" {_numbers(plain)}: senza RN né scheda, i P/N non si confrontano."
        if bare := [row for row in rows if not row.data_module and not is_plain(row)]:
            said += f" {_numbers(bare)}: nel DT non c'è il data module."
        return make_result(
            CHECK,
            target,
            Reason.VERIFICATO,
            f"{WASHING_OK}{said}{header}{notes}{hops}",
            evidence=evidence,
        )
    reason, text = _worst(outcome)
    return make_result(CHECK, target, reason, text + header + hops, evidence=evidence)


def _worst(outcome: _Outcome) -> tuple[Reason, str]:
    """Il motivo più grave e tutti i problemi, prima i suoi."""
    reason = next(r for r in _PRIORITY if any(p.reason is r for p in outcome.problems))
    first = _texts([p for p in outcome.problems if p.reason is reason])
    rest = _texts([p for p in outcome.problems if p.reason is not reason])
    return reason, " ".join([*first, *rest])


def _header_only(target: Target, outcome: _Outcome) -> CheckResult:
    """MG233: il DT di un ciclo di riparazione, solo l'intestazione."""
    if outcome.problems:
        return make_result(CHECK, target, *_worst(outcome))
    equal = outcome.equal()
    if not equal:
        text = "Del DT caricato non si legge l'intestazione: controllare a mano."
        return make_result(CHECK, target, Reason.CARTELLINO_NON_LETTO, text)
    notes = "".join(f" {note}" for note in outcome.notes)
    text = f"{HEADER_OK} {', '.join(equal)}. Il contenuto del DT non si controlla.{notes}"
    return make_result(CHECK, target, Reason.VERIFICATO, text)


def _one(
    ctx: CheckContext, rns: _Rns, index: int, target: Target, operation: Operation
) -> CheckResult:
    return _decide(ctx, rns, target, operation, ctx.technical_sheets.get(index, ()))


def missing_sheets(ctx: CheckContext) -> list[str]:
    """MG257: le operazioni di un lavaggio che hanno bisogno di un DT e non ce l'hanno."""
    some = any(map(cites_sheet, ctx.cycle.operations))
    return [
        operation.operation_number
        for index, operation in enumerate(ctx.cycle.operations)
        if not ctx.technical_sheets.get(index) and (cites_sheet(operation) or not some)
    ]


_CYCLE_FIGURE = re.compile(r"\bFigura (\d+) contro figura|\bcita la figura (\d+),", re.IGNORECASE)


def figures_in_the_sheets(ctx: CheckContext, results: list[CheckResult]) -> list[CheckResult]:
    """MG257: la figura citata dal ciclo è scritta nel DT caricato dell'operazione: è quella, e non
    c'è niente da guardare. Vale anche per le altre operazioni con la stessa figura."""

    def figure(result: CheckResult) -> str | None:
        if result.reason not in (Reason.FIGURA_DIVERSA, Reason.GIA_SEGNALATO):
            return None
        said = _CYCLE_FIGURE.search(result.rationale)
        return (said[1] or said[2]) if said else None

    def in_a_sheet(result: CheckResult, number: str) -> bool:
        named = re.compile(rf"\bfig(?:ur[ae]|\.)?\s*{number}\b", re.IGNORECASE)
        sheets = ctx.technical_sheets.get(result.target.index or 0, ())
        return any(named.search(sheet.text) for sheet in sheets)

    known = {number for r in results if (number := figure(r)) and in_a_sheet(r, number)}
    return [
        make_result(
            result.check,
            result.target,
            Reason.VERIFICATO,
            f"La figura {number} è nel DT caricato. (Prima: {result.rationale})",
            evidence=result.evidence,
            usage=result.usage,
        )
        if (number := figure(result)) in known
        else result
        for result in results
    ]


def check_technical_sheets(ctx: CheckContext) -> list[CheckResult]:
    """Un esito per operazione nei cicli di lavaggio; negli altri solo per le operazioni con un
    DT caricato (MG233)."""
    rns = _Rns(ctx.kb)
    results: list[CheckResult] = []
    for index, operation in enumerate(ctx.cycle.operations):
        if not ctx.washing and index not in ctx.technical_sheets:
            continue
        target = Target.operation(index, operation)
        results.append(guarded(CHECK, target, partial(_one, ctx, rns, index, target, operation)))
    return results


def _compare_rows(operation: Operation, sheet: TechnicalSheet) -> list[str]:
    """MG234: quanti RN dell'operazione sono nel DT e in quante righe la scheda torna."""
    outcome = _Outcome()
    _check_task_rns(operation, (sheet,), outcome)
    _check_process_sheet(operation, list(sheet.rows), outcome)
    parts: list[str] = []
    if "RN" in outcome.compared:
        in_sheet = {without_issue(rn) for rn in sheet.rns}
        cited = task_rns(operation)
        found = sum(without_issue(rn) in in_sheet for rn in cited)
        parts.append(f"RN dell'operazione nel DT {found} su {len(cited)}")
        written = {without_issue(rn) for rn in RN_CODE.findall(operation.operation_description)}
        if extra := len({without_issue(rn) for rn in sheet.row_rns} - written):
            parts.append(f"RN del DT non nell'operazione {extra}")
    if "scheda" in outcome.compared:
        wrong = sum(p.reason is Reason.SCHEDA_DIVERSA_DAL_DT for p in outcome.problems)
        read = sum(row.sheet is not None for row in sheet.rows)
        parts.append(f"scheda uguale in {read - wrong} righe su {len(sheet.rows)}")
    if any(p.reason is Reason.SCHEDA_DEL_CICLO_ASSENTE_NEL_DT for p in outcome.problems):
        parts.append("una scheda del testo non è nel DT")
    return [f"  contro l'operazione: {'; '.join(parts)}"] if parts else []


def compare_with_cycle(cycle: Cycle, sheet: TechnicalSheet) -> list[str]:
    """Il DT contro la stampa, senza codici né date (per `prova-ej200 --diagnosi --dt`): se il
    ciclo è lo stesso e quale data del DT scrive la stampa."""
    number = (sheet.operation or "").lstrip("0")
    found = [op for op in cycle.operations if (op.operation_number or "").lstrip("0") == number]
    if not number or not found:
        return ["  contro il ciclo: l'operazione del DT non è nella stampa"]
    same = "non letto"
    if sheet.router and cycle.cycle_code:
        equal = normalize_code(sheet.router) == normalize_code(cycle.cycle_code)
        same = "sì" if equal else "no"
    lines: list[str] = []
    for operation in found:
        written = _written_dates(operation)
        if not written:
            which = "nessuna"
        elif sheet.revision_date in written:
            which = "quella della revisione"
        elif sheet.modified_date in written:
            which = "quella dell'ultima modifica"
        elif sheet.issue_date in written:
            which = "quella dell'emissione"
        elif set(written) & set(sheet.table_dates):
            which = "quella della tabella Revision in fondo, non della casella in alto"
        else:
            which = "un'altra"
        lines.append(
            f"  contro il ciclo: codice del ciclo uguale {same}; data scritta nella "
            f"{operation.operation_number}: {which}"
        )
        lines += _compare_rows(operation, sheet)
    return lines


def _page(found: tuple[_Visited, int]) -> str:
    item, line = found
    hops = f", rimandi seguiti {len(item.path) - 1}" if len(item.path) > 1 else ""
    return f"pag. {page_at(item.document.path, line)}{hops}"


def _tally(found: dict[str, int], missing: dict[str, str], total: int) -> str:
    """«35 su 36 (pag. 1 / pag. 2); non trovato: riga 5 P/N 2»: quanti ci sono, e quali no."""
    where = f" ({' / '.join(found)})" if found else ""
    return "; ".join(
        [f"{sum(found.values())} su {total}{where}", *(f"{w}: {n}" for w, n in missing.items())]
    )


def diagnose_sheet(kb: KnowledgeBase, sheet: TechnicalSheet) -> list[str]:
    """Le righe del cartellino contro gli RN, senza codici (per `prova-ej200 --diagnosi --dt`,
    da mandare in foto). Una riga per RN, con tutti i suoi pezzi (MG237): se è nella conoscenza,
    pagine, sezioni «Cleaning Procedure» e rimandi; dove si trovano P/N e data module."""
    rns = _Rns(kb)
    by_rns: dict[tuple[str, ...], list[SheetRow]] = {}
    for row in sheet.rows:
        if not is_plain(row):
            by_rns.setdefault(row.rns if row.part_numbers else (), []).append(row)
    told: dict[str, list[int]] = {}
    for cited, rows in by_rns.items():
        said = _diagnose_rows(rns, cited, rows) if cited else "RN o P/N non letti nel cartellino"
        told.setdefault(said, []).extend(row.number for row in rows)
    if plain := [row.number for row in sheet.rows if is_plain(row)]:
        told["senza RN né scheda, solo il pezzo"] = plain
    return [
        f"  {'riga' if len(numbers) == 1 else 'righe'} {spans(sorted(numbers))}: {said}"
        for said, numbers in told.items()
    ]


def _shape(text: str) -> str:
    """Un pezzo di testo senza numeri né parole: «G99/99 xxx»."""
    return re.sub(r"[A-Za-z]{3,}", "xxx", re.sub(r"\d", "9", text)).strip()


def _similar_part(texts: list[str], part: str) -> str:
    """MG244: che cosa c'è negli RN al posto di un P/N che manca, senza dire i codici."""
    text = "\n".join(texts).upper()
    if re.sub(r"\W", "", part) in re.sub(r"\W", "", text):
        return "c'è, scritto con altri segni"
    base = re.match(r"(.*\d)[A-Z]{1,2}\d{1,3}$|(.*)-\d+$", part)
    start = next((group for group in base.groups() if group), "") if base else ""
    if start and (match := re.search(rf"(?<![A-Z0-9]){re.escape(start)}([^\n]{{0,16}})", text)):
        ending = _shape(part[len(start) :])
        return f"c'è con un altro finale «{_shape(match[1])}» (nel DT «{ending}»)"
    for other in set(PART_NUMBER.findall(text)):
        if len(other) == len(part) and sum(a != b for a, b in zip(other, part, strict=True)) == 1:
            return "ce n'è uno con un carattere diverso"
    return "niente di simile"


def _similar_module(module: str, written: tuple[str, ...]) -> str:
    """MG244: in che cosa cambia il data module scritto nell'RN (solo i pezzi diversi)."""
    if not written:
        return "nessun data module sotto Cleaning"
    own = module.upper().rstrip("-").split("-")

    def changes(code: str) -> list[str]:
        other = code.rstrip("-").split("-")
        pairs = list(zip(own, other, strict=False))
        return [f"{a} nel DT, {b} nella RN" for a, b in pairs if a != b]

    nearest = min(map(changes, written), key=len)
    if not nearest:
        return "uguale all'inizio, cambia la lunghezza"
    if len(nearest) > 2:
        return f"un altro data module, {len(nearest)} pezzi diversi"
    return "; ".join(nearest)


def _diagnose_rows(rns: _Rns, cited: tuple[str, ...], rows: list[SheetRow]) -> str:
    """Un RN (o una coppia) e i pezzi che lo citano."""
    parts: list[str] = []
    readable: list[str] = []
    for number, rn in enumerate(cited, 1):
        label = f"RN {number}" if len(cited) > 1 else "RN"
        document, problem, _ = rns.resolve(rn)
        if document is None:
            parts.append(f"{label} non nella conoscenza ({problem.value if problem else '-'})")
            continue
        readable.append(rn)
        text = read_lines(document.path)
        own = document.code or document.key
        # gli altri RN nominati nel testo: quelli nella conoscenza e quelli che non ci sono
        others: set[str] = set()
        absent: set[str] = set()
        for code in dict.fromkeys(RN_CODE.findall("\n".join(text))):
            other = rns.resolve(code)[0]
            if other is not None:
                others.add(other.code or other.key)
            elif without_issue(code.upper()) != without_issue(rn.upper()):
                absent.add(without_issue(code.upper()))
        others -= {own}
        parts.append(
            f"{label} di {page_at(document.path, len(text))} pagine, "
            f"sezioni Cleaning {len(cleaning_sections(text))}, rimanda ad altri RN {len(others)}"
            + (f" (più {len(absent)} non nella conoscenza)" if absent else "")
        )
    if not readable:
        return "; ".join(parts)
    # dove stanno (per posto) e quali mancano (per motivo)
    parts_in: Counter[str] = Counter()
    parts_out: dict[str, list[str]] = {}
    out_total = 0
    modules_in: Counter[str] = Counter()
    modules_out: dict[str, list[int]] = {}
    for row in rows:
        for rn, wanted in row.pairs():
            names = [rn] if rn else readable
            if rn and rn not in readable:
                continue
            for part in wanted:
                found = _find_part_number(rns, names, part)
                position = row.part_numbers.index(part) + 1
                if found:
                    parts_in[_page(found)] += 1
                    continue
                out_total += 1
                texts = [
                    "\n".join(read_lines(i.document.path)) for n in names for i in rns.chain(n)
                ]
                why = "non trovato, " + (
                    "manca una RN della riga"
                    if not rn and len(readable) < len(cited)
                    else _similar_part(texts, part)
                )
                parts_out.setdefault(why, []).append(f"riga {row.number} P/N {position}")
        if not row.data_module:
            continue
        search = _find_data_module(rns, readable, row.data_module)
        if search.found is not None:
            modules_in[_page(search.found)] += 1
            continue
        if not search.sections:
            why = "nessun titolo Cleaning negli RN"
        elif search.elsewhere:
            why = "altrove, non sotto Cleaning"
        else:
            why = f"non trovato, {_similar_module(row.data_module, search.written)}"
        modules_out.setdefault(why, []).append(row.number)
    lost = {why: ", ".join(found) for why, found in parts_out.items()}
    away = {why: f"righe {spans(numbers)}" for why, numbers in modules_out.items()}
    parts.append(f"P/N {_tally(parts_in, lost, parts_in.total() + out_total)}")
    parts.append(
        f"data module sotto Cleaning {_tally(modules_in, away, sum(bool(r.data_module) for r in rows))}"
    )
    return "; ".join(parts)
