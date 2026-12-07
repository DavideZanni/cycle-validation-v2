"""Rimandi a un'altra operazione nella descrizione (MG124): «i difetti identificati in op.10»
deve rimandare a un'operazione del ciclo che fa davvero un lavoro, non a una riga NOTE e non a
un numero che il ciclo non ha. Senza modello: si guardano solo i numeri."""

import re

from cycle_validation.domain.cycle import Cycle, Operation

# «op.10», «OP. 10», «operazione 70», «operation 20», «op. n. 30», «operation of 110» (MG146)
_REFERENCE = re.compile(
    r"\bop(?:erazion[ei]|eration)?\.?\s*(?:(?:of|di)\s+)?(?:n[r°]?\.?\s*)?(\d{1,4})\b",
    re.IGNORECASE,
)
# MG151 (7-12): «OP. 45-50 DEL CICLO <codice>», «OP. 45 OF THE ROUTER <codice>»: un'operazione
# di un altro ciclo, che questo ciclo non deve avere. Dopo il numero (o l'intervallo).
_OTHER_CYCLE = re.compile(
    r"^(?:\s*(?:-|/|,|e|and|to|a)\s*\d{1,4})*\s*,?\s*(?:del|dal|nel|of|in|from)\s+"
    r"(?:the\s+)?(?:ciclo|router|cycle)\b",
    re.IGNORECASE,
)
_LEADING_NUMBER = re.compile(r"\d+")


def _number(operation: Operation) -> int | None:
    match = _LEADING_NUMBER.match(operation.operation_number)
    return int(match.group()) if match else None


def wrong_references(cycle: Cycle, operation: Operation) -> list[str]:
    """I rimandi della descrizione che non vanno: a una riga NOTE o a un'operazione che il
    ciclo non ha. Ogni voce è una frase già pronta."""
    by_number: dict[int, Operation] = {}
    for item in cycle.operations:
        number = _number(item)
        if number is not None:
            by_number.setdefault(number, item)
    own = _number(operation)
    problems: list[str] = []
    seen = {own}
    text = operation.operation_description
    for match in _REFERENCE.finditer(text):
        if _OTHER_CYCLE.match(text[match.end() : match.end() + 60]):
            continue
        cited = int(match.group(1))
        if cited in seen:  # la stessa operazione in italiano e in inglese: una volta sola
            continue
        seen.add(cited)
        written = match.group().strip()
        target = by_number.get(cited)
        if target is None:
            problem = f"rimanda a «{written}», ma il ciclo non ha l'operazione {cited:03d}"
        elif target.note_row:
            problem = (
                f"rimanda a «{written}», ma la {target.operation_number} è una riga NOTE, "
                "non un'operazione di lavoro"
            )
        else:
            continue
        problems.append(problem)
    return problems
