"""I file caricati con il ciclo, ognuno al suo posto anche se messo nel riquadro sbagliato.

Il frontend ha un riquadro per i cartellini (DT), uno per i data module (DM) e uno per i documenti
(RN, RI, RDR). Un file nel riquadro sbagliato non serviva a niente: qui si guarda che cos'è e si
sposta. Si sposta solo quello che si riconosce dalla testata; nel dubbio resta dove l'ha messo
l'utente. Lo stesso file caricato due volte conta una volta."""

import hashlib
import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from typing import Protocol

from cycle_validation.config import FileLimits
from cycle_validation.errors import IngestError
from cycle_validation.extract.technical_sheet import parse_technical_sheet
from cycle_validation.ingest.pdf import read_pdf_bytes
from cycle_validation.kb.ej200 import compact_code
from cycle_validation.kb.uploaded import Cited, identify
from cycle_validation.text import without_issue

SHEET, MODULE, DOCUMENT = "DT", "DM", "documento"
# Un file più grande non è né un DT né un data module: resta dov'è, senza leggerlo
_LIMITS = FileLimits(max_bytes=20 * 1024 * 1024, max_pages=60, min_chars=20)
_HEAD_LINES = 25  # il codice di un documento sta in testa alla prima pagina (`kb/uploaded.py`)
# Le parole del cartiglio di un DT: se il resto non si legge, il file resta dov'è (nomina delle RN)
_SHEET_WORDS = re.compile(r"TECHNICAL DATA SHEET|\bROUTER\b|\bCARTELLINO\b|SCHEDA TECNICA", re.I)


class _File(Protocol):
    @property
    def data(self) -> bytes: ...


@dataclass(frozen=True)
class Sorted[T: _File]:
    """I file al loro posto; `moved` e `twice`: quanti spostati e quanti doppioni tolti."""

    sheets: tuple[T, ...]
    modules: tuple[T, ...]
    documents: tuple[T, ...]
    moved: int
    twice: int


@dataclass(frozen=True)
class _Kind:
    """Che cos'è un file; di un documento il codice, di un DT gli RN che nomina."""

    name: str = ""
    code: str = ""
    names: tuple[str, ...] = ()


def _plain(code: str) -> str:
    return compact_code(without_issue(code))


def what_is(data: bytes, cited: Sequence[Cited] = ()) -> _Kind:
    """DT, DM o documento, dalla testata; vuoto se non si capisce o è una scansione."""
    try:
        pdf = read_pdf_bytes(data, "", _LIMITS)
    except IngestError:
        return _Kind()
    sheet = parse_technical_sheet(pdf)
    if sheet.router:  # solo il cartiglio di un DT ha il codice del ciclo
        return _Kind(SHEET, names=sheet.rns) if sheet.operation else _Kind()
    pages = [page.text for page in pdf.pages]
    identity = identify(pages, cited)
    if identity is None:
        return _Kind()
    head = "\n".join(pages[0].splitlines()[:_HEAD_LINES])
    if _SHEET_WORDS.search(head) or compact_code(identity.code) not in compact_code(head):
        return _Kind()  # il codice è solo citato: non è il suo
    if identity.kind == "DM":
        return _Kind(MODULE)
    return _Kind(DOCUMENT, identity.code) if identity.kind in ("RN", "EF", "RDR") else _Kind()


def sort_files[T: _File](
    sheets: Iterable[T], modules: Iterable[T], documents: Iterable[T], cited: Sequence[Cited] = ()
) -> Sorted[T]:
    """Ogni file nella lista giusta. Tra i documenti si cercano solo i DT: un data module lì può
    essere voluto (le marcature). Un documento si sposta solo se lo citano il ciclo o un DT: con un
    documento caricato la validazione non usa più quelli ingestionati (MG260)."""
    files = [(box, file) for box, group in ((SHEET, sheets), (MODULE, modules)) for file in group]
    files += [(DOCUMENT, file) for file in documents]
    kinds = [what_is(file.data, cited) for _, file in files]
    known = {_plain(item.name) for item in cited}
    known |= {_plain(name) for kind in kinds for name in kind.names}
    lists: dict[str, dict[str, T]] = {SHEET: {}, MODULE: {}, DOCUMENT: {}}
    moved = twice = 0
    for (box, file), kind in zip(files, kinds, strict=True):
        place = kind.name or box
        if (box == DOCUMENT and place == MODULE) or (
            box != DOCUMENT and place == DOCUMENT and _plain(kind.code) not in known
        ):
            place = box
        moved += place != box
        mark = hashlib.sha256(file.data).hexdigest()
        twice += mark in lists[place]
        lists[place].setdefault(mark, file)
    found = [tuple(lists[place].values()) for place in (SHEET, MODULE, DOCUMENT)]
    return Sorted(found[0], found[1], found[2], moved, twice)
