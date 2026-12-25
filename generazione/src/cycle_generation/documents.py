"""I documenti citati in un testo della RDR (data module, RN, RI, altre RDR) e quelli dati insieme a
lei, da cui si prendono attrezzi, consumabili e procedura."""

import re
from collections.abc import Sequence
from dataclasses import dataclass

from cycle_validation.extract.technical_sheet import DATA_MODULE, RN_CODE
from cycle_validation.ingest.uploaded import read_uploaded
from cycle_validation.kb.ej200 import compact_code
from cycle_validation.kb.uploaded import identify, kind_of

_EF = r"(?<![A-Z0-9])EF-?\d[A-Z0-9]*(?:-\d{1,2})?(?![A-Z0-9])"
_RDR = r"(?<![A-Z0-9])EJ\d{4,}[A-Z]{0,2}(?:-\d{1,2})?(?![A-Z0-9])"
CODE = re.compile(rf"{DATA_MODULE.pattern}|{RN_CODE.pattern}|{_EF}|{_RDR}", re.IGNORECASE)

KINDS = {"DM": "data module", "RN": "Repair Note", "EF": "RI", "RDR": "RDR"}


def codes_in(text: str) -> tuple[str, ...]:
    """I codici scritti nel testo, ognuno una volta, nell'ordine."""
    found = (match[0].rstrip("-").upper() for match in CODE.finditer(text))
    return tuple({compact_code(code): code for code in found}.values())


def kind_name(code: str) -> str:
    """«data module», «Repair Note», «RI» o «RDR»."""
    return KINDS.get(kind_of(code), "documento")


def same_document(one: str, other: str) -> bool:
    """Lo stesso codice, anche se uno dei due scrive la issue («RN-XX-100-05» e «RN-XX-100»)."""
    short, long = sorted((one.upper(), other.upper()), key=len)
    issue = r"(?:-\d{1,2})?" if kind_of(short) in ("RN", "EF", "RDR") else ""
    return re.fullmatch(re.escape(short) + issue, long) is not None


# I paragrafi di un data module (S1000D). DA PROVARE con un data module vero.
_SECTIONS = {
    "tools": r"support equipment|special tools?|tools and equipment",
    "consumables": r"consumables(?:,? materials(?:,? and expendables)?)?|materials",
    "procedure": r"procedure",
}
_OTHER_SECTIONS = (
    r"references|preliminary requirements|required conditions|required persons|spares|safety"
    r"|safety conditions|requirements after job completion|close-?up requirements|table of contents"
    r"|end of data module"
)
_FRAME = re.compile(
    r".*UNCLASSIFIED.*|Effectivity\s*:.*|DMC\s*:.*|Page\s+\d+(?:\s+of\s+\d+)?|Issue\s+no.*"
    r"|none\.?|nil\.?|n/?a",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class Supplied:
    """Un documento dato insieme alla RDR."""

    code: str
    data: bytes
    sections: dict[str, tuple[str, ...]]  # attrezzi, consumabili, procedura; vuote se non trovate

    def recalled(self) -> tuple[str, ...]:
        """I data module che la sua procedura richiama."""
        found = codes_in("\n".join(self.sections["procedure"]))
        return tuple(c for c in found if kind_of(c) == "DM" and not same_document(c, self.code))


def _sections(lines: list[str]) -> dict[str, tuple[str, ...]]:
    """Le righe sotto i titoli che servono, senza la cornice delle pagine. Un altro titolo le chiude."""
    found: dict[str, list[str]] = {name: [] for name in _SECTIONS}
    current: str | None = None
    for line in lines:
        text = " ".join(line.split())
        if not text or _FRAME.fullmatch(text) or CODE.fullmatch(text):
            continue
        title = re.sub(r"^[\d.]+\s+", "", text)
        name = next(
            (n for n, p in _SECTIONS.items() if re.fullmatch(p, title, re.IGNORECASE)), None
        )
        if name or re.fullmatch(_OTHER_SECTIONS, title, re.IGNORECASE):
            current = name
        elif current:
            found[current].append(text)
    return {name: tuple(rows) for name, rows in found.items()}


def read_supplied(files: Sequence[tuple[str, bytes]]) -> tuple[tuple[Supplied, ...], list[str]]:
    """I documenti (nome del file, contenuto) riconosciuti dal loro codice, e i problemi."""
    done: list[Supplied] = []
    problems: list[str] = []
    for (name, data), read in zip(files, read_uploaded([d for _, d in files], None), strict=True):
        identity = None if read.problem else identify(read.pages)
        if identity is None:
            why = read.problem or "il codice nella testata non si legge"
            problems.append(f"Documento non usato, {name}: {why}.")
            continue
        # le righe «| cella | cella |» ripetono quelle sopra
        lines = [
            line for page in read.pages for line in page.split("\n") if not line.startswith("|")
        ]
        done.append(Supplied(identity.code, data, _sections(lines)))
        if read.unread:
            pages = ", ".join(map(str, read.unread))
            problems.append(f"{name}: pagine non lette (scansione o rovinate): {pages}.")
    return tuple(done), problems
