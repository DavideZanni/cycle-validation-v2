"""La RDR letta dal PDF con le stesse funzioni della validazione. Quello che non si legge con
certezza resta vuoto: lo completa la persona."""

import re
from collections.abc import Sequence
from dataclasses import dataclass, field

from cycle_validation.checks.marking import marking_answer
from cycle_validation.errors import IngestError
from cycle_validation.ingest.pdf import PDFIUM_LOCK, open_pdf, page_layout, visual_rows
from cycle_validation.ingest.uploaded import read_uploaded
from cycle_validation.kb.uploaded import identify

from cycle_generation.documents import codes_in
from cycle_generation.errors import GenerationError
from cycle_generation.form import DECISION, FRONT, Page, Part
from cycle_generation.steps import DECISION_TITLE, QUESTIONS, Decision, read_decision

# Una foto copre almeno questa parte della pagina; un logo no
_PICTURE = 0.04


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
    fields: dict[str, str] = field(default_factory=dict)  # i campi del modulo, vuoti se non letti
    parts: tuple[Part, ...] = ()
    pictures: tuple[int, ...] = ()  # pagine con una foto o un disegno
    decision: Decision = field(default_factory=Decision)

    @property
    def shown(self) -> str:
        """Il codice con la issue, come lo scrive la RDR («EJ…R-01»)."""
        return f"{self.code}-{self.issue}" if self.issue else self.code

    def is_own(self, code: str) -> bool:
        """È il numero di questa RDR, anche senza la lettera e la issue in fondo."""
        return _digits(code) == _digits(self.code)

    def other_number_in(self, name: str) -> bool:
        """Il nome del file dice il numero di un'altra RDR: uno dei due è sbagliato."""
        numbers = re.findall(r"EJ-?\d{4,}", name, re.IGNORECASE)
        return bool(numbers) and not any(self.is_own(number) for number in numbers)

    def other_rdrs(self) -> tuple[str, ...]:
        """Le altre RDR citate."""
        found = codes_in("\n".join(self.pages))
        return tuple(c for c in found if re.match(r"EJ\d", c) and not self.is_own(c))

    def find(self, words: Sequence[str]) -> Place | None:
        """Il primo punto con una delle parole, intera. Una parola doppia può andare a capo."""
        pattern = words_pattern(words)
        for number, text in enumerate(self.pages, start=1):
            if match := pattern.search(text):
                start = text.rfind("\n", 0, match.start()) + 1
                end = text.find("\n", match.end())
                line = text[start : end if end >= 0 else len(text)]
                return Place(number, " ".join(line.split()))
        return None


def words_pattern(words: Sequence[str]) -> re.Pattern[str]:
    """Una di queste parole, intera; tra le parole di una frase contano solo gli spazi."""
    options = "|".join(r"\s+".join(map(re.escape, word.split())) for word in words)
    return re.compile(rf"(?<!\w)(?:{options})(?!\w)", re.IGNORECASE)


def _digits(code: str) -> str:
    """Il numero di una RDR senza lettere né issue; un altro codice resta com'è."""
    match = re.match(r"EJ-?(\d+)", code.upper())
    return match[1] if match else code.upper()


def _rows(data: bytes, index: int, text: str) -> list[str]:
    """Le righe come si vedono; se la pagina non si legge così, quelle del testo."""
    try:
        return visual_rows(data, "rdr", index)
    except IngestError:
        return text.split("\n")


def _marked(rows: Sequence[Sequence[str]], pages: Sequence[str]) -> tuple[bool | None, int | None]:
    """La risposta sulla marcatura e la sua pagina. Come nella validazione (MG220): se nel testo
    non c'è, o prima di credere a un «No», si guardano le righe come si vedono nella pagina."""
    found: tuple[bool | None, int | None] = (None, None)
    for number, text in enumerate(pages, start=1):
        answer = marking_answer(text.split("\n"))
        if not answer:
            seen = marking_answer(rows[number - 1])
            answer = answer if seen is None else seen
        if answer:
            return True, number
        if answer is False and found[0] is None:
            found = (False, number)
    return found


def _pictures(data: bytes) -> tuple[int, ...]:
    """Le pagine con una foto: lì ci sono le zone e le misure del difetto, che non sono testo."""
    found = []
    with PDFIUM_LOCK:
        document = open_pdf(data, "rdr")
        try:
            for index in range(len(document)):
                try:
                    covered = page_layout(document, index).images
                except IngestError:
                    continue
                if covered >= _PICTURE:
                    found.append(index + 1)
        finally:
            document.close()
    return tuple(found)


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
    rows = [_rows(data, index, text) for index, text in enumerate(document.pages)]
    marked, page = _marked(rows, document.pages)
    decided = [n for n, lines in enumerate(rows, 1) if DECISION_TITLE.search("\n".join(lines))]
    questions = [n for n in decided if QUESTIONS.search("\n".join(rows[n - 1]))]
    front = Page(data, 0)
    fields = front.values(FRONT)
    asked = Page(data, questions[0] - 1).values(DECISION) if questions else {}
    return Rdr(
        data=data,
        code=identity.code,
        issue=identity.issue,
        pages=document.pages,
        unread=document.unread,
        marked=marked,
        marked_page=page,
        fields=fields | asked,
        parts=front.parts(),
        pictures=_pictures(data),
        decision=read_decision((n, rows[n - 1]) for n in decided if n not in questions),
    )
