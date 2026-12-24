"""La RDR letta dal PDF con le stesse funzioni della validazione. Quello che non si legge con
certezza resta vuoto: lo completa la persona."""

import re
from collections.abc import Sequence
from dataclasses import dataclass

from cycle_validation.checks.marking import marking_answer
from cycle_validation.errors import CycleValidationError, IngestError
from cycle_validation.ingest.pdf import visual_rows
from cycle_validation.ingest.uploaded import read_uploaded
from cycle_validation.kb.uploaded import identify


class GenerationError(CycleValidationError):
    """La bozza non si può fare: il messaggio dice che cosa fare."""


@dataclass(frozen=True)
class Place:
    """Un punto della RDR: la pagina e la riga come è scritta."""

    page: int
    line: str


@dataclass(frozen=True)
class Rdr:
    """Quello che serve della RDR."""

    data: bytes
    code: str
    issue: str | None
    pages: tuple[str, ...]
    unread: tuple[int, ...]  # pagine non lette (scansioni o rovinate), da 1
    marked: bool | None  # «Parts to be marked with RDR No»; None se non si legge
    marked_page: int | None

    def find(self, words: Sequence[str]) -> Place | None:
        """Il primo punto con una delle parole, intera. Una parola doppia può andare a capo."""
        options = "|".join(r"\s+".join(map(re.escape, word.split())) for word in words)
        pattern = re.compile(rf"(?<!\w)(?:{options})(?!\w)", re.IGNORECASE)
        for number, text in enumerate(self.pages, start=1):
            if match := pattern.search(text):
                start = text.rfind("\n", 0, match.start()) + 1
                end = text.find("\n", match.end())
                line = text[start : end if end >= 0 else len(text)]
                return Place(number, " ".join(line.split()))
        return None


def _marked(data: bytes, pages: Sequence[str]) -> tuple[bool | None, int | None]:
    """La risposta sulla marcatura e la sua pagina. Come nella validazione (MG220): se nel testo
    non c'è, o prima di credere a un «No», si guardano le righe come si vedono nella pagina."""
    found: tuple[bool | None, int | None] = (None, None)
    for number, text in enumerate(pages, start=1):
        answer = marking_answer(text.split("\n"))
        if not answer:
            try:
                seen = marking_answer(visual_rows(data, "rdr", number - 1))
            except IngestError:  # una foto, o una pagina rovinata
                seen = None
            answer = answer if seen is None else seen
        if answer:
            return True, number
        if answer is False and found[0] is None:
            found = (False, number)
    return found


def read_rdr(data: bytes) -> Rdr:
    """La RDR da un PDF. Le pagine scansionate restano non lette: qui non c'è il modello."""
    (document,) = read_uploaded([data], None)
    if document.problem:
        raise GenerationError(f"La RDR non si legge: {document.problem}.")
    identity = identify(document.pages)
    if identity is None:
        if document.unread:
            raise GenerationError("La RDR è una scansione: per ora serve un PDF con il testo.")
        raise GenerationError("Il codice nella testata non si legge: controlla che sia una RDR.")
    if identity.kind != "RDR":
        raise GenerationError(f"Questo documento è una {identity.kind}, non una RDR.")
    marked, page = _marked(data, document.pages)
    return Rdr(data, identity.code, identity.issue, document.pages, document.unread, marked, page)
