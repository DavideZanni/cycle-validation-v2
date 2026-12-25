"""Quanto la bozza somiglia al ciclo scritto da una persona per la stessa RDR. Solo conteggi, titoli di
`operazioni.yaml` e numeri di operazione: mai testi né codici."""

import re
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass

from cycle_validation.config import FileLimits
from cycle_validation.domain.cycle import Cycle
from cycle_validation.extract.pvrm320 import parse_pvrm320
from cycle_validation.ingest.pdf import read_pdf_bytes

from cycle_generation.documents import codes_in, kind_name, same_document
from cycle_generation.draft import Draft
from cycle_generation.rdr import words_pattern
from cycle_generation.rules import Rules


@dataclass(frozen=True)
class Counts:
    """Le voci uguali e quelle che ha uno solo dei due."""

    same: int
    missing: tuple[str, ...]  # le ha solo il ciclo vero
    extra: tuple[str, ...]  # le ha solo la bozza


@dataclass(frozen=True)
class Comparison:
    """Il confronto tra una bozza e il suo ciclo vero."""

    drafted: int
    written: int
    operations: Counts
    same_order: bool
    same_number: int  # operazioni uguali anche nel numero
    unknown_drafted: tuple[str, ...]  # numeri delle operazioni che non si riconoscono
    unknown_written: tuple[str, ...]
    documents: Counts

    def lines(self) -> list[str]:
        """Il confronto da mostrare: niente codici, dei documenti solo quanti sono."""
        found, papers = self.operations, self.documents
        return [
            f"Operazioni: {self.drafted} nella bozza, {self.written} nel ciclo vero.",
            f"Uguali {found.same}, mancanti {_named(found.missing)}, di troppo {_named(found.extra)}.",
            f"Stesso ordine: {'sì' if self.same_order else 'no'}. "
            f"Stesso numero: {self.same_number} su {found.same}.",
            f"Non riconosciute: nella bozza {_named(self.unknown_drafted)}, nel ciclo vero "
            f"{_named(self.unknown_written)}.",
            f"Documenti citati nelle operazioni: uguali {papers.same}, mancanti "
            f"{len(papers.missing)}, di troppo {len(papers.extra)}.",
        ]


def _named(items: Sequence[str]) -> str:
    return f"{len(items)} ({', '.join(items)})" if items else "0"


def read_written(data: bytes) -> Cycle:
    """Il ciclo vero dalla sua stampa, con il lettore della validazione."""
    return parse_pvrm320(read_pdf_bytes(data, "ciclo", FileLimits()))


def compare(draft: Draft, cycle: Cycle, rules: Rules) -> Comparison:
    """La bozza contro il ciclo vero. Un'operazione è uguale se è lo stesso lavoro, anche con altre
    parole o un altro numero."""
    drafted = [(operation.number, _known(operation.title, rules)) for operation in draft.operations]
    written = [
        (operation.operation_number, _recognised(operation.operation_description, rules))
        for operation in cycle.operations
    ]
    ours = [title for _, title in drafted if title]
    theirs = [title for _, title in written if title]
    counts = _counts(ours, theirs)
    common = Counter(ours) & Counter(theirs)
    codes = [code for operation in draft.operations for code in operation.codes]
    cited = [c for o in cycle.operations for c in codes_in(o.operation_description)]
    return Comparison(
        drafted=len(drafted),
        written=len(written),
        operations=counts,
        same_order=_shared(ours, common) == _shared(theirs, common),
        same_number=len(
            {(_number(n), title) for n, title in drafted if title}
            & {(_number(n), title) for n, title in written if title}
        ),
        unknown_drafted=tuple(number for number, title in drafted if not title),
        unknown_written=tuple(number for number, title in written if not title),
        documents=_same_documents(codes, [code for code in cited if kind_name(code) != "RDR"]),
    )


def _number(text: str) -> int:
    """«0050» e «050» sono la stessa operazione."""
    return int(re.sub(r"\D", "", text) or 0)


def _counts(ours: list[str], theirs: list[str]) -> Counts:
    one, other = Counter(ours), Counter(theirs)
    return Counts(
        (one & other).total(),
        tuple((other - one).elements()),
        tuple((one - other).elements()),
    )


def _shared(titles: list[str], common: Counter[str]) -> list[str]:
    """Le operazioni che hanno tutti e due, nell'ordine di `titles`."""
    left = common.copy()
    shared = []
    for title in titles:
        if left[title] > 0:
            left[title] -= 1
            shared.append(title)
    return shared


def _same_documents(ours: list[str], theirs: list[str]) -> Counts:
    """I documenti citati, ognuno una volta; con o senza la issue è lo stesso documento."""
    left, right = list(dict.fromkeys(ours)), list(dict.fromkeys(theirs))
    missing = tuple(c for c in right if not any(same_document(c, o) for o in left))
    extra = tuple(c for c in left if not any(same_document(c, o) for o in right))
    return Counts(len(right) - len(missing), missing, extra)


def _known(title: str, rules: Rules) -> str | None:
    """Il titolo, se è di `operazioni.yaml`; un passo della RDR non riconosciuto non lo è."""
    return title if any(rule.title == title for rule in rules.every) else None


def _recognised(text: str, rules: Rules) -> str | None:
    """Che operazione è: quella di cui il testo scrive per prima una parola. «Collaudo visivo della
    raccordatura» è un collaudo."""
    found = [
        (match.start(), -len(match[0]), rule.title)
        for rule in rules.every
        if (match := words_pattern((rule.title, *rule.words)).search(text))
    ]
    return min(found)[2] if found else None
