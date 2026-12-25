"""Ricerca di un task nel testo del manuale, quando l'indice non lo ha.

L'indice riconosce come titolo di un task solo la forma del suo `regole.json` (oggi il codice
completo, 72-00-01-110-001). Un ciclo può citare un task in un'altra forma (con sezione ATA,
tipo e numero: 72-00-01 REPAIR 002) che nel manuale c'è ma che l'indice non ha registrato.

Qui si applica la stessa regola dell'indice al codice citato: una riga apre il task se, tolti
spazi, `#` del markdown, grassetto e un eventuale `TASK` o `CIR`, **comincia** con quel codice
(un codice dentro una frase non apre nulla; le righe di sommario nemmeno). Dopo la sezione può
esserci una virgola: nei manuali GE il titolo è spesso `CIR 72-00-01, REPAIR 002`. Nei
documenti SPM (pratiche standard) basta la sezione: `70-00-01 Pulizia` apre il task `70-00-01`. Il task finisce alla
riga prima del titolo di un altro task, in una delle due forme, oppure a fine documento. Se il
codice si apre in più punti si tiene il blocco più lungo, come fa l'indice.

Un SUBTASK (`SUBTASK 70-00-01-350-002`) sta dentro un task e l'indice non lo registra: se il
codice non apre un task, si cerca la riga che comincia con `SUBTASK` e quel codice; il subtask
finisce al prossimo SUBTASK o al titolo di un altro task.
"""

import re
from collections.abc import Sequence

from cycle_validation.kb.documents import PAGE_MARKER
from cycle_validation.text import normalize_code, normalize_quote

_PREFIX = re.compile(
    r"^\s*(?:#{1,6}\s*)?[*_]*\s*(?:(?:TASK|CIR)\b[\s:.\-]*)?[*_]*\s*", re.IGNORECASE
)
# Virgola dopo la sezione (`72-00-01, REPAIR 002`): si toglie prima del confronto.
_SECTION_COMMA = re.compile(r"(\d{2}-\d{2}-\d{2})\s*,")
_TOC = re.compile(r"(?:\.\s*){4,}\d+\s*$")


def _is_toc(line: str) -> bool:
    """Una riga d'indice («Titolo ........ 12»). Prima si guarda l'ultimo carattere: costa meno, e una
    riga di soli puntini non fa provare all'espressione tutte le divisioni possibili."""
    return line.rstrip()[-1:].isdigit() and _TOC.search(line) is not None


# Titolo di un task qualsiasi, per capire dove finisce quello cercato.
_ANY_TASK = re.compile(
    _PREFIX.pattern
    + r"(?:\d{2}-\d{2}-\d{2}-\d{3}-\d{3}|\d{2}-\d{2}-\d{2}\s*,?\s*[A-Z]+\s+\d{3})(?![\dA-Za-z])",
    re.IGNORECASE,
)
# Si cercano nel testo solo codici con la forma di un task, nelle due forme sopra: un codice
# di documento (o una parola) non deve diventare un task di una riga.
_TASK_SHAPE = re.compile(r"\d{2}-\d{2}-\d{2}(?:-\d{3}-\d{3}|[A-Z]+\d{3})")
# Sezione ATA (`72-00-01`): da sola, in una riga o all'inizio di un codice di task.
_SECTION_SHAPE = re.compile(r"\d{2}-\d{2}-\d{2}")


def _code_body(wanted: str) -> str:
    """Espressione regolare del codice (già normalizzato, senza spazi) con spazi ammessi tra
    un carattere e l'altro, seguito da qualcosa che non continua il codice."""
    body = r"\s*".join(re.escape(char) for char in wanted.casefold())
    return rf"{body}(?![0-9a-z]|-\d)"


def _clean(line: str) -> str:
    """Spazi compressi, minuscole e niente virgola dopo una sezione."""
    return _SECTION_COMMA.sub(r"\1 ", normalize_quote(line))


def _opens(line: str, pattern: re.Pattern[str]) -> bool:
    """La riga apre il task del `pattern`."""
    if _is_toc(line):
        return False
    prefix = _PREFIX.match(line)
    rest = _clean(line[prefix.end() if prefix else 0 :])
    return pattern.match(rest) is not None


# Titolo SPM con la sola sezione (`70-00-01 Pulizia`), per capire dove finisce un task SPM.
_ANY_SECTION = re.compile(_PREFIX.pattern + r"\d{2}-\d{2}-\d{2}\s+[A-Za-z]", re.IGNORECASE)


# MG155: in un manuale del motore una riga «TASK 70-…» è un rimando alle pratiche standard (il
# seguito di «… Refer to»), non il titolo di un task: non apre e non chiude niente.
_CHAPTER_70_HEADING = re.compile(_PREFIX.pattern + r"70-\d{2}-\d{2}", re.IGNORECASE)


def _opens_other(
    line: str,
    pattern: re.Pattern[str],
    sections: bool = False,
    section: str | None = None,
    standard_practices: bool = True,
) -> bool:
    """La riga apre un altro task. Cercando una sezione intera (`section`), solo un titolo di
    un'altra sezione la chiude: i task della stessa sezione ne fanno parte. Fuori dai documenti
    SPM (`standard_practices` falso) le righe del capitolo 70 sono rimandi."""
    heading = _ANY_TASK.match(line) or (sections and _ANY_SECTION.match(line))
    if not heading or _is_toc(line) or _opens(line, pattern):
        return False
    if not standard_practices and _CHAPTER_70_HEADING.match(line):
        return False
    if section is not None:
        found = _SECTION_SHAPE.search(line)
        return found is None or found.group(0) != section
    return True


# MG128: nei manuali GE sotto «<sezione>, CLEANING 001» il testo sta in task con il codice
# completo della stessa sezione, con il gruppo del tipo: 1xx pulizia, 2xx ispezione e controllo,
# 3xx riparazione. Fanno parte del pezzo: non lo chiudono.
_KIND_GROUP = {"CLEANING": "1", "INSPECTION": "2", "CHECK": "2", "REPAIR": "3"}
_SECTION_KIND = re.compile(r"(?P<section>\d{2}-\d{2}-\d{2}),?(?P<kind>[A-Z]+)\d{3}")
_FULL_HEADING = re.compile(_PREFIX.pattern + r"(?P<code>\d{2}-\d{2}-\d{2}-\d{3}-\d{3})", re.I)


# MG147: «TASK 11-22-33-300-804 (11-22-33, REPAIR 004)»: il codice completo con, tra
# parentesi, la sezione e il tipo a cui appartiene.
_NAMED = re.compile(
    r"(?P<code>\d{2}-\d{2}-\d{2}-\d{3}-\d{3})\s*\(\s*(?P<named>\d{2}-\d{2}-\d{2}\s*,?\s*[A-Za-z]+\s+\d{3})\s*\)"
)


def _named(line: str) -> tuple[str, str] | None:
    """(codice completo, sezione e tipo normalizzati) se la riga li scrive tutti e due."""
    found = _NAMED.search(line)
    if found is None:
        return None
    return normalize_code(found["code"]), normalize_code(found["named"]).replace(",", "")


def _part_of(line: str, wanted: str) -> bool:
    """La riga è il titolo di un task con il codice completo che fa parte del task con la
    sezione `wanted` (stessa sezione, gruppo del suo tipo). MG147: se la riga dice tra
    parentesi a quale task appartiene («(11-22-33, REPAIR 004)») e non è `wanted`, non ne fa
    parte: è un rimando a un altro task (l'elenco «Referenced Procedures»)."""
    shape = _SECTION_KIND.fullmatch(wanted.upper())
    group = _KIND_GROUP.get(shape["kind"]) if shape else None
    heading = _FULL_HEADING.match(line)
    if shape is None or group is None or heading is None:
        return False
    named = _named(line)
    if named is not None and named[1] != wanted.upper().replace(",", ""):
        return False
    code = heading["code"]
    return code.startswith(shape["section"] + "-") and code[9] == group


def find_task_in_text(
    lines: Sequence[str], task: str, *, sections: bool = False, standard_practices: bool = True
) -> tuple[int, int] | None:
    """Righe (iniziale, finale), da 1 e incluse, del task citato; None se non c'è un titolo.
    `sections`: vale anche la sola sezione (documenti SPM). `standard_practices` falso: il
    documento non è un SPM, quindi un codice del capitolo 70 è solo un rimando (MG155)."""
    if not is_task_code(task, sections=sections):
        return None
    wanted = normalize_code(task)
    if not standard_practices and wanted.startswith("70-"):
        return None
    pattern = re.compile(_code_body(wanted))
    section = wanted if _SECTION_SHAPE.fullmatch(wanted) else None
    by_section = _SECTION_KIND.fullmatch(wanted.upper()) is not None
    best: tuple[int, int] | None = None
    index = 0
    while index < len(lines):
        if not _opens(lines[index], pattern):
            index += 1
            continue
        start = index
        end = index + 1
        while end < len(lines) and (
            not _opens_other(lines[end], pattern, sections, section, standard_practices)
            or _part_of(lines[end], wanted)
        ):
            end += 1
        last = _last_line(lines, start, end)
        # MG147: un titolo con la sezione seguito subito da un altro titolo è una voce di un
        # elenco di rimandi, non il task (il suo file può mancare dalla conoscenza)
        listed = by_section and last == start + 1 and end < len(lines)
        if not listed and (best is None or last - start > best[1] - best[0] + 1):
            best = (start + 1, last)
        index = end
    if best is None and _FULL_SHAPE.fullmatch(wanted):
        best = _find_subtask(lines, pattern)
    if best is None and by_section:
        best = _by_full_code(lines, wanted.upper().replace(",", ""), standard_practices)
    return best


def _by_full_code(
    lines: Sequence[str], wanted: str, standard_practices: bool
) -> tuple[int, int] | None:
    """MG147: il manuale scrive il task anche come «TASK <codice completo> (<sezione>, REPAIR
    002)». Se la sezione non apre un task, si passa dal codice completo: vale solo se quel
    codice ha un titolo vero, con del testo prima del titolo dopo."""
    codes = {named[0] for line in lines if (named := _named(line)) and named[1] == wanted}
    for code in sorted(codes):
        found = find_task_in_text(lines, code, standard_practices=standard_practices)
        if found is not None and found[1] > found[0]:
            return found
    return None


_FULL_SHAPE = re.compile(r"\d{2}-\d{2}-\d{2}-\d{3}-\d{3}")
# Riga che apre un subtask: markdown, grassetto, numerazione di elenco («(1)», «A.»), SUBTASK.
_SUBTASK = re.compile(
    r"^\s*(?:#{1,6}\s*)?[*_]*\s*(?:\(?[0-9A-Za-z]{1,3}[.)]\s*)?[*_]*\s*SUB-?TASK\b[\s:.\-]*[*_]*\s*",
    re.IGNORECASE,
)


def _last_line(lines: Sequence[str], start: int, end: int) -> int:
    """L'ultima riga (da 1) del blocco che va dall'indice `start` a `end` escluso, senza le
    righe vuote e i marcatori di pagina in fondo. La prima riga resta sempre."""
    last = end
    while last > start + 1 and (not lines[last - 1].strip() or PAGE_MARKER.match(lines[last - 1])):
        last -= 1
    return last


# MG154 (7-12): un subtask citato porta con sé i subtask che lo seguono nello stesso paragrafo
# («A. Do an inspection…»): lì stanno gli altri limiti (cricche, poi intaccature, ammaccature).
# Ci si ferma alla lettera del paragrafo dopo («B. …»), al titolo di un task o a questo tetto.
_LETTER_PARAGRAPH = re.compile(r"^\s*(?:#{1,6}\s*)?[*_]*\s*[A-Z]\.\s+\S")
SUBTASK_PARAGRAPH_MAX_LINES = 100


def _subtask_end(lines: Sequence[str], start: int) -> int:
    """L'indice dopo l'ultima riga del subtask che comincia in `start` (escluso)."""
    end = start + 1
    while end < len(lines) and not (_SUBTASK.match(lines[end]) or _ANY_TASK.match(lines[end])):
        end += 1
    return end


def _paragraph_end(lines: Sequence[str], start: int, end: int) -> int:
    """Da `end` (fine del subtask citato) aggiunge i subtask dopo dello stesso paragrafo."""
    segment = start
    while end < len(lines) and _SUBTASK.match(lines[end]):
        if any(_LETTER_PARAGRAPH.match(line) for line in lines[segment + 1 : end]):
            break  # prima di questo subtask comincia il paragrafo dopo
        following = _subtask_end(lines, end)
        if following - start > SUBTASK_PARAGRAPH_MAX_LINES:
            break
        segment, end = end, following
    letter = next((k for k in range(segment + 1, end) if _LETTER_PARAGRAPH.match(lines[k])), None)
    return end if letter is None else letter


def _find_subtask(lines: Sequence[str], pattern: re.Pattern[str]) -> tuple[int, int] | None:
    """Righe del subtask del `pattern`: dalla riga `SUBTASK <codice>` al prossimo SUBTASK o
    titolo di task, più i subtask dopo dello stesso paragrafo (MG154)."""
    for index, line in enumerate(lines):
        heading = _SUBTASK.match(line)
        if heading is None or _is_toc(line):
            continue
        if pattern.match(_clean(line[heading.end() :])) is None:
            continue
        end = _paragraph_end(lines, index, _subtask_end(lines, index))
        return (index + 1, _last_line(lines, index, end))
    return None


def is_task_code(task: str, *, sections: bool = False) -> bool:
    """Il codice ha una delle due forme di task che si cercano nel testo (con `sections`,
    anche la sola sezione)."""
    wanted = normalize_code(task)
    if sections and _SECTION_SHAPE.fullmatch(wanted):
        return True
    return _TASK_SHAPE.fullmatch(wanted) is not None


def lines_with(lines: Sequence[str], code: str, limit: int = 3) -> list[int]:
    """Righe (da 1) in cui il codice compare in un punto qualsiasi, con spazi ammessi tra un
    carattere e l'altro e non attaccato ad altre lettere o cifre."""
    wanted = normalize_code(code).casefold()
    if not wanted:
        return []
    pattern = re.compile(rf"(?<![0-9a-z]){_code_body(wanted)}")
    found: list[int] = []
    for number, line in enumerate(lines, start=1):
        if pattern.search(_clean(line)):
            found.append(number)
            if len(found) >= limit:
                break
    return found


# Separatore delle righe in `joined_clean`: `\s` non lo prende, quindi un codice non si
# trova a cavallo di due righe, come in `lines_with`.
_LINE_BREAK = "\x00"


def joined_clean(lines: Sequence[str]) -> str:
    """Le righe pulite come in `lines_with`, in un solo testo (da tenere in cache)."""
    return _LINE_BREAK.join(_clean(line) for line in lines)


def has_code(joined: str, code: str) -> bool:
    """Come `lines_with(...)` non vuoto, sul testo di `joined_clean`: molto più veloce."""
    wanted = normalize_code(code).casefold()
    return bool(wanted) and re.search(rf"(?<![0-9a-z]){_code_body(wanted)}", joined) is not None


def task_section(task: str) -> str | None:
    """La sezione ATA del task (`72-00-01 REPAIR 002` → `72-00-01`), se c'è."""
    match = _SECTION_SHAPE.match(normalize_code(task))
    return match.group(0) if match else None
