"""I passi di riparazione scritti nella decisione della RDR («Decision of approval nominee»)."""

import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass

DECISION_TITLE = re.compile(r"Decision\s+of\s+approval\s+nominee", re.IGNORECASE)
# la pagina della decisione con le domande e le firme: non ha passi
QUESTIONS = re.compile(
    r"Effects\s+on\s+important\s+parameters|Parts\s+to\s+be\s+marked", re.IGNORECASE
)
# righe della cornice di ogni pagina
_FRAME = re.compile(
    r"NATO\b.*|.*RDR Excel Template.*|Version\s*:.*|.*RDR No\.?\s*:?.*Submission No.*|EUROJET"
    r"|Re-Use / Deviation|Report \(RDR\)|.*Decision of approval nominee.*|Page\s+\d+\s+of\s+\d+"
    r"|.*Designated\s*:.*|.*may release with approval only.*",
    re.IGNORECASE,
)
_NUMBERED = re.compile(r"(?:step\s*)?(\d{1,2})\s*[).:-]\s+(?=\S)", re.IGNORECASE)
_REMARK = re.compile(r"(?:REMARK|NOTE|CAUTION|WARNING)S?\b\s*\d*\s*[:.-]\s*", re.IGNORECASE)
# un punto dopo una di queste non chiude la frase («i.a.w.», «S.P.», «max. 2»)
_ABBREVIATION = re.compile(
    r"(?:\b(?:[A-Za-z]\.){1,}[A-Za-z]|\b(?:No|Nos|ref|refs|para|fig|figs|max|min|approx|acc|qt|qty"
    r"|incl|excl|ca|vs|iaw|SP|dwg|item))\.$",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class Step:
    """Un passo della decisione: «1», «2», «REMARK», o vuoto se la RDR non li numera."""

    label: str
    page: int
    text: str


@dataclass(frozen=True)
class Decision:
    """La decisione: il testo prima dei passi e i passi, nell'ordine della RDR."""

    pages: tuple[int, ...] = ()
    opening: str = ""
    steps: tuple[Step, ...] = ()


def _glue(before: str, line: str) -> str:
    """La riga dopo, unita: un codice spezzato sul trattino torna intero."""
    if not before:
        return line
    joined = re.search(r"\w-$", before) and re.match(r"[A-Z0-9]", line)
    return before + ("" if joined else " ") + line


def sentences(text: str) -> list[str]:
    """Le frasi del testo; i punti delle abbreviazioni non dividono."""
    found: list[str] = []
    start = 0
    for match in re.finditer(r"(?<=[.;!?])\s+(?=\S)", text):
        if _ABBREVIATION.search(text[start : match.start()]):
            continue
        found.append(text[start : match.start()])
        start = match.end()
    return [part for part in (*found, text[start:]) if part.strip()]


def read_decision(pages: Iterable[tuple[int, Sequence[str]]]) -> Decision:
    """I passi dalle pagine della decisione (numero, righe). Un passo comincia con il numero che
    viene dopo quello di prima: «2.» in mezzo a una frase non ne apre uno nuovo."""
    opening = ""
    steps: list[Step] = []
    used: list[int] = []
    last = 0
    for number, rows in pages:
        used.append(number)
        for row in rows:
            line = " ".join(row.split())
            if not line or _FRAME.fullmatch(line):
                continue
            numbered = _NUMBERED.match(line)
            if numbered and int(numbered[1]) == last + 1:
                last += 1
                steps.append(Step(numbered[1], number, line[numbered.end() :]))
            elif remark := _REMARK.match(line):
                label = re.split(r"[\s:.-]", remark[0])[0].upper()
                steps.append(Step(label, number, line[remark.end() :]))
            elif steps:
                before = steps[-1]
                steps[-1] = Step(before.label, before.page, _glue(before.text, line))
            else:
                opening = _glue(opening, line)
    return Decision(tuple(used), opening, tuple(steps))
