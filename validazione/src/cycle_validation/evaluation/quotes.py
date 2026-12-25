"""Diagnosi di `eval rigioca`: perché la regola «limite contro citazione» (`verdict/final_rules.py`) non
scatta su un errore noto. Guarda la descrizione e la riga che il modello ha citato. A schermo vanno
solo sì/no, conteggi e la «forma» del testo: mai codici né parole del manuale."""

import re
from collections.abc import Sequence
from decimal import Decimal

from cycle_validation.checks.languages import (
    has_limit_word,
    language_blocks,
    limit_ways,
    values_in,
)
from cycle_validation.domain.check import CheckName, CheckResult, Verdict
from cycle_validation.domain.cycle import Cycle
from cycle_validation.verdict.final_rules import NUMBER_IN_QUOTE, description_ways


def _correct_description(
    cycle: Cycle, results: Sequence[CheckResult], op: str
) -> CheckResult | None:
    """Il primo CORRETTO della descrizione sull'operazione `op`."""
    for result in results:
        index = result.target.index
        if (
            result.check is CheckName.OPERATION_DESCRIPTION
            and result.verdict is Verdict.CORRETTO
            and result.target.label == op
            and index is not None
            and 0 <= index < len(cycle.operations)
        ):
            return result
    return None


def quote_diagnosis(cycle: Cycle, results: Sequence[CheckResult], op: str) -> str:
    """MG87, perché la regola non scatta: che cosa c'è nella riga citata dal modello per il
    CORRETTO della descrizione su `op`. Solo sì/no e conteggi, mai il testo (va a schermo)."""
    result = _correct_description(cycle, results, op)
    if result is None:
        return "nessun CORRETTO della descrizione"
    assert result.target.index is not None
    described = description_ways(cycle.operations[result.target.index].operation_description)
    limited = {value for value, ways in described.items() if len(ways) == 1}
    quotes = [e.quote for e in result.evidence]
    numbers = set().union(*(values_in(q) for q in quotes)) if quotes else set()
    near = {
        way
        for q in quotes
        for value, ways in limit_ways(q, after=True).items()
        if value in limited
        for way in ways
    }

    common = limited & numbers
    described_way = {way for value in common for way in described[value]}

    def yes(flag: bool) -> str:
        return "sì" if flag else "no"

    return (
        f"citazioni {len(quotes)} · limite letto nella descrizione {yes(bool(limited))} · "
        f"stesso numero nella riga citata {yes(bool(common))} · parole di limite "
        f"nella riga {yes(any(has_limit_word(q) for q in quotes))} · verso letto vicino al "
        f"numero {', '.join(sorted(near)) or 'nessuno'} · verso nella descrizione sullo "
        f"stesso numero {', '.join(sorted(described_way)) or 'nessuno'}"
    )


# Le parole che restano leggibili nella «forma» di un testo: limiti e negazioni, generiche.
_KEPT_WORDS = frozenset([
    "al", "massimo", "massima", "massimi", "massime", "minimo", "minima", "minimi", "minime",
    "max", "min", "maximum", "minimum", "almeno", "at", "most", "least", "non", "not", "no",
    "oltre", "sopra", "sotto", "fino", "up", "to", "less", "more", "than", "above", "below",
    "over", "under", "superiore", "superiori", "inferiore", "inferiori", "exceed", "exceeds",
    "exceeding", "meno", "più", "di", "a", "mm",
])  # fmt: skip
_WORD_OR_DIGIT = re.compile(r"[^\W\d_]+|\d")
# le parole che scambia la copia cieca «limite invertito» (evaluation/blind.py)
_SWAPPED = re.compile(
    r"(?<![\w.])(?:al massimo|almeno|massimo|minimo|at most|at least|maximum|minimum|max|min)"
    r"(?!\w)",
    re.IGNORECASE,
)


# quanto testo si mostra prima e dopo il punto cercato
_SHAPE_WIDTH = 30


def text_shape(text: str, start: int, end: int) -> str:
    """La «forma» del testo intorno a [start, end): lettere → x, cifre → 9; restano leggibili
    solo le parole di limite e di negazione. Niente codici né parole del manuale (va a schermo)."""

    def mask(match: re.Match[str]) -> str:
        word = match.group()
        if word.isdigit():
            return "9"
        return word if word.casefold() in _KEPT_WORDS else "x" * len(word)

    window = text[max(0, start - _SHAPE_WIDTH) : end + _SHAPE_WIDTH]
    return " ".join(_WORD_OR_DIGIT.sub(mask, window).split())


def _shape_at_limit(text: str) -> str:
    match = _SWAPPED.search(text)
    return text_shape(text, match.start(), match.end()) if match else "nessuna parola di limite"


def quote_shapes(cycle: Cycle, results: Sequence[CheckResult], op: str) -> str:
    """MG87, secondo giro (28-11): la forma della descrizione intorno alla prima parola di
    limite, per lingua (è quella che scambia la copia cieca), e della riga citata intorno al
    numero in comune. Così si vede se il limite scambiato sta vicino a un numero."""
    result = _correct_description(cycle, results, op)
    if result is None:
        return "nessun CORRETTO della descrizione"
    assert result.target.index is not None
    description = cycle.operations[result.target.index].operation_description
    blocks = language_blocks(description)
    parts = [("it", blocks[0]), ("en", blocks[1])] if blocks else [("testo", description)]
    shapes = [f"{name} «{_shape_at_limit(text)}»" for name, text in parts]
    described = description_ways(description)
    for number, evidence in enumerate(result.evidence[:2], start=1):
        quote = evidence.quote
        hit = next(
            (
                m
                for m in NUMBER_IN_QUOTE.finditer(quote)
                if Decimal(m.group().replace(",", ".")) in described
            ),
            None,
        )
        shape = text_shape(quote, hit.start(), hit.end()) if hit else _shape_at_limit(quote)
        shapes.append(f"riga {number} «{shape}»")
    return " · ".join(shapes)
