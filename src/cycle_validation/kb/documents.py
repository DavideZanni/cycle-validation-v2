"""Documenti di riferimento come file di testo a righe.

Una riga di file per riga di testo; `<!-- page N -->` segna l'inizio della pagina N.
Le righe si contano da 1, come fanno Read e Grep.
"""

import bisect
import hashlib
import re
from functools import lru_cache
from pathlib import Path

from cycle_validation.errors import SourceUnavailableError
from cycle_validation.text import normalize_quote

PAGE_MARKER = re.compile(r"^<!--\s*page\s+(\d+)\s*-->\s*$")
_UNSAFE = re.compile(r"[^A-Za-z0-9_.-]+")


def digest(*identity: str) -> str:
    """Impronta breve di un'identità, per nomi di file e cartelle."""
    return hashlib.sha256(repr(identity).encode("utf-8")).hexdigest()[:10]


def file_name(label: str) -> str:
    """Nome di file per `label`. Se ripulirlo dai caratteri non ammessi lo cambia, il nome
    porta anche l'impronta dell'originale: due nomi che si ripuliscono allo stesso modo non
    finiscono nello stesso file, uno sopra l'altro. L'agente cita i documenti per nome di
    file, quindi i nomi già puliti restano quelli che sono."""
    readable = _UNSAFE.sub("_", label).strip("_")[:80]
    if readable == label:
        return f"{label}.md"
    return f"{readable or 'x'}-{digest(label)}.md"


type Stamp = tuple[int, int]


def stamp_of(path: Path) -> Stamp:
    """Ora di modifica e peso: su Windows due scritture vicine possono avere la stessa ora."""
    stat = path.stat()
    return stat.st_mtime_ns, stat.st_size


@lru_cache(maxsize=256)
def _cached_lines(path: str, stamp: Stamp) -> tuple[str, ...]:
    return tuple(Path(path).read_text(encoding="utf-8").splitlines())


# Un codice di task completo nel testo, con gli stessi confini della ricerca dei fratelli.
_FULL_TASK_CODE = re.compile(r"(?<![\dA-Za-z-])(\d{2}-\d{2}-\d{2}-\d{3}-\d{3})(?![\dA-Za-z]|-\d)")


@lru_cache(maxsize=512)
def _cached_codes(path: str, stamp: Stamp) -> frozenset[str]:
    return frozenset(_FULL_TASK_CODE.findall("\n".join(_cached_lines(path, stamp))))


def full_task_codes(path: Path) -> frozenset[str]:
    """I codici di task completi scritti nel documento, in cache finché il file non cambia:
    con 2900 documenti la ricerca dei codici sbagliati non rilegge gli SPM a ogni codice."""
    try:
        return _cached_codes(str(path), stamp_of(path))
    except (OSError, UnicodeDecodeError) as exc:
        raise SourceUnavailableError(f"Documento non leggibile: {path.name} ({exc})") from exc


def read_lines(path: Path) -> tuple[str, ...]:
    """Righe del documento, in cache finché il file non cambia."""
    try:
        return _cached_lines(str(path), stamp_of(path))
    except (OSError, UnicodeDecodeError) as exc:
        raise SourceUnavailableError(f"Documento non leggibile: {path.name} ({exc})") from exc


@lru_cache(maxsize=64)
def _cached_folded(path: str, stamp: Stamp) -> str:
    lines = _cached_lines(path, stamp)
    return "\n".join("" if PAGE_MARKER.match(line) else normalize_quote(line) for line in lines)


def folded_text(path: Path) -> str:
    """Testo normalizzato per le ricerche esatte (minuscole, trattini e spazi unificati), con
    le stesse righe del file e i marcatori di pagina svuotati. In cache finché il file non cambia."""
    try:
        return _cached_folded(str(path), stamp_of(path))
    except (OSError, UnicodeDecodeError) as exc:
        raise SourceUnavailableError(f"Documento non leggibile: {path.name} ({exc})") from exc


# MG191: il titolo del paragrafo, per dire il punto del documento oltre alla pagina. Un titolo
# markdown («## 2.1 Raccordatura») o un paragrafo numerato («2.1 RACCORDATURA», «PAR. 2.1
# Raccordatura»: numero senza zero davanti, poi una parola maiuscola di almeno 3 lettere).
_HEADING = re.compile(
    r"^\s*(?:#{1,6}\s+(?P<md>\S.*?)|(?P<par>(?:PAR\.?\s*)?[1-9]\d?(?:\.\d{1,2})+\.?\s+"
    r"[A-Z][A-Za-z\u00c0-\u00ff']{2,}.*?))\s*#*\s*$"
)
_HEADING_MAX = 50


@lru_cache(maxsize=64)
def _cached_headings(path: str, stamp: Stamp) -> tuple[tuple[int, ...], tuple[str, ...]]:
    numbers: list[int] = []
    titles: list[str] = []
    for number, line in enumerate(_cached_lines(path, stamp), start=1):
        match = _HEADING.match(line)
        if match is None:
            continue
        title = " ".join((match["md"] or match["par"]).replace("*", "").split())
        if title:
            numbers.append(number)
            titles.append(title)
    return tuple(numbers), tuple(titles)


def heading_at(path: Path, line: int) -> str:
    """MG191: il titolo del paragrafo che contiene la riga (l'ultimo prima di lei, o lei
    stessa), accorciato; vuoto se il documento non ha titoli prima."""
    try:
        numbers, titles = _cached_headings(str(path), stamp_of(path))
    except (OSError, UnicodeDecodeError) as exc:
        raise SourceUnavailableError(f"Documento non leggibile: {path.name} ({exc})") from exc
    at = bisect.bisect_right(numbers, line) - 1
    if at < 0:
        return ""
    title = titles[at]
    return title if len(title) <= _HEADING_MAX else title[: _HEADING_MAX - 1].rstrip() + "…"


# MG210: il passo numerato di una procedura («2. Refer to…», «(2) …», «STEP 2 …»); mai una riga
# di tabella, che ha numeri suoi, né un paragrafo («2.1 …»)
_STEP = re.compile(
    r"^\s*[*_]*(?:(?:step|passo)\s+(\d{1,2})\b|\((\d{1,2})\)\s|(\d{1,2})[.)][*_]*\s+\S)",
    re.IGNORECASE,
)
_STEP_REACH = 15


def step_at(path: Path, line: int) -> str:
    """Il passo che contiene la riga: l'ultimo numero di passo prima di lei (o suo), nello stesso
    paragrafo e a poche righe. Vuoto se il documento non numera i passi o la riga è una tabella."""
    lines = read_lines(path)
    if not 1 <= line <= len(lines) or lines[line - 1].lstrip().startswith("|"):
        return ""
    for text in reversed(lines[max(line - _STEP_REACH, 0) : line]):
        if match := _STEP.match(text):
            return next(group for group in match.groups() if group)
        if _HEADING.match(text) or text.lstrip().startswith("|"):
            return ""
    return ""


def page_at(path: Path, line: int) -> int | None:
    """Pagina a cui appartiene la riga, secondo l'ultimo marcatore che la precede."""
    lines = read_lines(path)
    for index in range(min(line, len(lines)) - 1, -1, -1):
        match = PAGE_MARKER.match(lines[index])
        if match:
            return int(match.group(1))
    return None


def page_text(path: Path, page: int) -> str:
    """Il testo della pagina `page`, tra il suo marcatore e quello dopo."""
    inside = False
    found: list[str] = []
    for line in read_lines(path):
        if marker := PAGE_MARKER.match(line):
            inside = int(marker.group(1)) == page
        elif inside:
            found.append(line)
    return "\n".join(found)


def numbered_lines(path: Path, start: int, end: int) -> list[str]:
    """Righe da `start` a `end` incluse, ciascuna preceduta dal proprio numero."""
    lines = read_lines(path)
    first = max(start, 1)
    last = min(end, len(lines))
    return [f"{number}: {lines[number - 1]}" for number in range(first, last + 1)]
