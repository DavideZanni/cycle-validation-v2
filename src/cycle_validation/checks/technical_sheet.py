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
  successiva all'emissione, descrizione senza parole in comune e scritte «ATTENZIONE»:
  Warning da guardare;
- nei cicli di riparazione (MG233, 23-12) solo l'intestazione, e solo dei DT caricati: le righe
  non si guardano e un DT che manca non si segnala;
- tutto dal codice, senza modello.
"""

import re
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import date
from functools import partial

from cycle_validation.checks.base import CheckContext, evidence_at, guarded, make_result
from cycle_validation.domain.check import CheckName, CheckResult, Evidence, Reason, Target
from cycle_validation.domain.cycle import Cycle, Operation
from cycle_validation.extract.technical_sheet import RN_CODE, SheetRow, TechnicalSheet, dates_in
from cycle_validation.kb.documents import PAGE_MARKER, page_at, read_lines
from cycle_validation.kb.port import DocumentInfo, KnowledgeBase
from cycle_validation.resolve.civil import resolve_document
from cycle_validation.text import normalize_code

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
    Reason.PN_ASSENTE_NELL_RN,
    Reason.DATA_MODULE_ASSENTE_NELL_RN,
    Reason.DT_REVISIONE_DA_GUARDARE,
    Reason.DT_DESCRIZIONE_DA_GUARDARE,
    Reason.DT_ATTENZIONE,
    Reason.RIFERIMENTO_AMBIGUO,
    Reason.FONTE_ASSENTE,
    Reason.CARTELLINO_NON_LETTO,
)
WASHING_OK = "Lavaggio: controllati solo cartellino, RN e data module."
# MG233: l'OK del DT in un ciclo di riparazione, con che cosa si è confrontato
HEADER_OK = "Intestazione del DT uguale al ciclo:"
# Le parole che contano per confrontare due descrizioni: almeno 4 lettere
_WORD = re.compile(r"[A-Z]{4,}")
# Una data nella descrizione è quella del DT solo se viene poco dopo la parola DT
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


@dataclass
class _Outcome:
    problems: list[_Problem] = field(default_factory=list)
    evidence: list[Evidence] = field(default_factory=list)
    hops: list[str] = field(default_factory=list)


def _via(path: tuple[str, ...]) -> str:
    return f" (trovato in {' → '.join(path)})" if len(path) > 1 else ""


def _find_part_number(rns: _Rns, names: list[str], part: str) -> tuple[_Visited, int] | None:
    pattern = _code_pattern(part)
    for name in names:
        for item in rns.chain(name):
            lines = read_lines(item.document.path)
            line = _line_with(lines, pattern, 1, len(lines))
            if line is not None:
                return item, line
    return None


@dataclass(frozen=True)
class _ModuleSearch:
    found: tuple[_Visited, int] | None
    elsewhere: bool  # il data module è negli RN, ma non sotto «Cleaning Procedure»
    sections: int  # quante sezioni «Cleaning Procedure» hanno gli RN aperti


def _find_data_module(rns: _Rns, names: list[str], module: str) -> _ModuleSearch:
    """Il data module sotto «Cleaning Procedure»; se non c'è, se è altrove negli RN."""
    pattern = _code_pattern(module)
    elsewhere = False
    count = 0
    for name in names:
        for item in rns.chain(name):
            lines = read_lines(item.document.path)
            sections = cleaning_sections(lines)
            count += len(sections)
            for first, last in sections:
                line = _line_with(lines, pattern, first, last)
                if line is not None:
                    return _ModuleSearch((item, line), elsewhere, count)
            elsewhere = elsewhere or _line_with(lines, pattern, 1, len(lines)) is not None
    return _ModuleSearch(None, elsewhere, count)


def _check_row(rns: _Rns, row: SheetRow, outcome: _Outcome) -> None:
    where = f"Riga {row.number} (pag. {row.page})"
    if not row.rns or not row.part_numbers:
        missing = "l'RN" if not row.rns else "il P/N"
        outcome.problems.append(
            _Problem(Reason.CARTELLINO_NON_LETTO, f"{where}: {missing} non letto.")
        )
        return
    readable: list[str] = []
    for rn in row.rns:
        document, problem, message = rns.resolve(rn)
        if document is None:
            reason = problem if problem is Reason.RIFERIMENTO_AMBIGUO else Reason.FONTE_ASSENTE
            outcome.problems.append(_Problem(reason, f"{where}: {message}"))
        else:
            readable.append(rn)
    if not readable:
        return
    for rn, parts in row.pairs():
        names = [rn] if rn else readable
        if rn and rn not in readable:
            continue
        for part in parts:
            found = _find_part_number(rns, names, part)
            if found is None:
                outcome.problems.append(
                    _Problem(
                        Reason.PN_ASSENTE_NELL_RN,
                        f"{where}: il P/N {part} non è nell'RN {' / '.join(names)}.",
                    )
                )
            else:
                outcome.evidence.append(evidence_at(found[0].document, found[1]))
                if via := _via(found[0].path):
                    outcome.hops.append(f"P/N {part}{via}")
    search = _find_data_module(rns, readable, row.data_module)
    found_module = search.found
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
            )
        else:
            message = f"il data module {module} non è nell'RN {rn_names}"
        outcome.problems.append(
            _Problem(Reason.DATA_MODULE_ASSENTE_NELL_RN, f"{where}: {message}.")
        )
    else:
        outcome.evidence.append(evidence_at(found_module[0].document, found_module[1]))
        if via := _via(found_module[0].path):
            outcome.hops.append(f"data module{via}")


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
) -> list[str]:
    """Il cartiglio del DT contro il ciclo; dice che cosa ha potuto confrontare."""
    compared: list[str] = []
    cycle_code = ctx.cycle.cycle_code
    if sheet.router and cycle_code:
        compared.append("ciclo")
        if normalize_code(sheet.router) != normalize_code(cycle_code):
            outcome.problems.append(
                _Problem(
                    Reason.DT_ALTRO_CICLO,
                    f"{label} è del ciclo {sheet.router}, la stampa è del ciclo {cycle_code}.",
                )
            )
    revision, issue = sheet.revision_date, sheet.issue_date
    if revision and issue and sheet.revision != "0" and revision <= issue:
        outcome.problems.append(
            _Problem(
                Reason.DT_REVISIONE_DA_GUARDARE,
                f"{label}: la revisione {sheet.revision} del {_day(revision)} non è successiva "
                f"all'emissione del {_day(issue)}.",
            )
        )
    written = _written_dates(operation)
    if written and sheet.revision_unread:
        outcome.problems.append(
            _Problem(
                Reason.DT_REVISIONE_DA_GUARDARE,
                f"{label}: la data della revisione non si legge, nel ciclo la data del DT è "
                f"{', '.join(map(_day, written))}.",
            )
        )
    if sheet.date and written:
        compared.append("data")
        if sheet.date not in written:
            kind = "revisione" if sheet.revision_date else "emissione"
            outcome.problems.append(
                _Problem(
                    Reason.DT_DATA_DIVERSA,
                    f"Nell'operazione la data del DT è {', '.join(map(_day, written))}, "
                    f"{label[0].lower()}{label[1:]} è del {_day(sheet.date)} ({kind}).",
                )
            )
    if sheet.description and _words(operation.operation_description):
        compared.append("descrizione")
        if not _words(sheet.description) & _words(operation.operation_description):
            outcome.problems.append(
                _Problem(
                    Reason.DT_DESCRIZIONE_DA_GUARDARE,
                    f"{label}: la descrizione dell'operazione non ha parole in comune con quella "
                    "del ciclo.",
                )
            )
    if sheet.attention_pages:
        pages = ", ".join(str(page) for page in sheet.attention_pages)
        outcome.problems.append(
            _Problem(
                Reason.DT_ATTENZIONE,
                f"{label} ha scritte «ATTENZIONE» (pag. {pages}): da guardare.",
            )
        )
    return compared


def _decide(
    ctx: CheckContext,
    rns: _Rns,
    target: Target,
    operation: Operation,
    sheets: tuple[TechnicalSheet, ...],
) -> CheckResult:
    if not sheets:
        return make_result(
            CHECK,
            target,
            Reason.CARTELLINO_MANCANTE,
            "Manca il cartellino operativo (DT) di questa operazione: caricalo insieme al ciclo.",
        )
    outcome = _Outcome()
    compared: list[str] = []
    for number, sheet in enumerate(sheets, 1):
        label = f"Il DT {number} di {len(sheets)}" if len(sheets) > 1 else "Il DT"
        compared += _check_header(ctx, operation, sheet, label, outcome)
    if not ctx.washing:
        return _header_only(target, outcome, list(dict.fromkeys(compared)))
    rows = [row for sheet in sheets for row in sheet.rows]
    if not rows:
        outcome.problems.append(
            _Problem(
                Reason.CARTELLINO_NON_LETTO,
                "Il cartellino caricato non ha righe lette (RN, P/N, data module): controllare "
                "a mano.",
            )
        )
    for row in rows:
        _check_row(rns, row, outcome)
    evidence = list(dict.fromkeys(outcome.evidence))
    hops = f" Rimandi seguiti: {'; '.join(outcome.hops)}." if outcome.hops else ""
    if not outcome.problems:
        header = (
            f" Cartiglio uguale al ciclo: {', '.join(dict.fromkeys(compared))}." if compared else ""
        )
        return make_result(
            CHECK,
            target,
            Reason.VERIFICATO,
            f"{WASHING_OK} {len(rows)} righe: P/N e data module trovati negli RN.{header}{hops}",
            evidence=evidence,
        )
    reason, text = _worst(outcome)
    return make_result(CHECK, target, reason, text + hops, evidence=evidence)


def _worst(outcome: _Outcome) -> tuple[Reason, str]:
    """Il motivo più grave e tutti i problemi, prima i suoi."""
    reason = next(r for r in _PRIORITY if any(p.reason is r for p in outcome.problems))
    first = [p.text for p in outcome.problems if p.reason is reason]
    rest = [p.text for p in outcome.problems if p.reason is not reason]
    return reason, " ".join([*first, *rest])


def _header_only(target: Target, outcome: _Outcome, compared: list[str]) -> CheckResult:
    """MG233: il DT di un ciclo di riparazione, solo l'intestazione."""
    if outcome.problems:
        return make_result(CHECK, target, *_worst(outcome))
    if not compared:
        text = "Del DT caricato non si legge l'intestazione: controllare a mano."
        return make_result(CHECK, target, Reason.CARTELLINO_NON_LETTO, text)
    text = f"{HEADER_OK} {', '.join(compared)}. Il contenuto del DT non si controlla."
    return make_result(CHECK, target, Reason.VERIFICATO, text)


def _one(
    ctx: CheckContext, rns: _Rns, index: int, target: Target, operation: Operation
) -> CheckResult:
    return _decide(ctx, rns, target, operation, ctx.technical_sheets.get(index, ()))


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
        elif sheet.issue_date in written:
            which = "quella dell'emissione"
        else:
            which = "un'altra"
        lines.append(
            f"  contro il ciclo: codice del ciclo uguale {same}; data scritta nella "
            f"{operation.operation_number}: {which}"
        )
    return lines


def _page(found: tuple[_Visited, int]) -> str:
    item, line = found
    hops = f", rimandi seguiti {len(item.path) - 1}" if len(item.path) > 1 else ""
    return f"pag. {page_at(item.document.path, line)}{hops}"


def diagnose_sheet(kb: KnowledgeBase, sheet: TechnicalSheet) -> list[str]:
    """Le righe del cartellino contro gli RN, senza codici (per `prova-ej200 --diagnosi --dt`,
    da mandare in foto): per RN se è nella conoscenza, pagine, sezioni «Cleaning Procedure» e
    rimandi; dove si trovano P/N e data module."""
    rns = _Rns(kb)
    lines: list[str] = []
    for row in sheet.rows:
        where = f"  riga {row.number} (pag. {row.page})"
        if not row.rns or not row.part_numbers:
            lines.append(f"{where}: RN o P/N non letti nel cartellino")
            continue
        parts: list[str] = []
        readable: list[str] = []
        for number, rn in enumerate(row.rns, 1):
            document, problem, _ = rns.resolve(rn)
            if document is None:
                parts.append(
                    f"RN {number} non nella conoscenza ({problem.value if problem else '-'})"
                )
                continue
            readable.append(rn)
            text = read_lines(document.path)
            own = document.code or document.key
            others = {
                cited.code or cited.key
                for code in dict.fromkeys(RN_CODE.findall("\n".join(text)))
                if (cited := rns.resolve(code)[0]) is not None
            } - {own}
            parts.append(
                f"RN {number}: righe {len(text)}, pagine {page_at(document.path, len(text))}, "
                f"sezioni Cleaning {len(cleaning_sections(text))}, rimanda ad altri RN {len(others)}"
            )
        for rn, part_numbers in row.pairs():
            names = [rn] if rn else readable
            if not names or (rn and rn not in readable):
                continue
            for part in part_numbers:
                found = _find_part_number(rns, names, part)
                position = row.part_numbers.index(part) + 1
                parts.append(f"P/N {position} {_page(found) if found else 'non trovato'}")
        if readable:
            search = _find_data_module(rns, readable, row.data_module)
            if search.found is not None:
                parts.append(f"data module sotto Cleaning {_page(search.found)}")
            elif not search.sections:
                parts.append("data module: nessun titolo Cleaning negli RN")
            else:
                parts.append(
                    "data module altrove, non sotto Cleaning"
                    if search.elsewhere
                    else "data module non trovato"
                )
        lines.append(f"{where}: " + "; ".join(parts))
    return lines
