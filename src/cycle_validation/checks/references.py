"""Rimandi a un'altra operazione nella descrizione (MG124): «i difetti identificati in op.10»
deve rimandare a un'operazione del ciclo che fa davvero un lavoro, non a una riga NOTE e non a
un numero che il ciclo non ha. Senza modello: si guardano solo i numeri."""

import re

from cycle_validation.domain.cycle import Cycle, Operation
from cycle_validation.text import normalize_code, without_issue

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
# MG202 (QA, 22-12): «EF000A0000-07 METODO 2», il metodo da seguire in quel documento
_CODE_METHOD = re.compile(
    r"\b(?P<code>(?=[A-Z-]*\d)[A-Z0-9]+(?:-[A-Z0-9]+)*)[\s,]+MET(?:H)?OD[OI]?\s+(?P<n>\d{1,2})\b",
    re.IGNORECASE,
)
_METHOD = re.compile(r"\bMET(?:H)?OD[OI]?\s+(\d{1,2})\b", re.IGNORECASE)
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


def other_method(cycle: Cycle, operation: Operation) -> str | None:
    """MG202: la testata dice «<documento> METODO 2» e l'operazione «METODO 1» dello stesso
    documento (la issue non conta). None se il metodo è lo stesso, se l'operazione nomina anche
    quello della testata o se è di un'altra riparazione (la testata letta è una sola)."""
    if normalize_code(operation.repair_code or "") != normalize_code(cycle.repair_code or ""):
        return None
    header = {
        without_issue(match["code"]): match["n"]
        for match in _CODE_METHOD.finditer(cycle.operation_type or "")
    }
    text = operation.operation_description or ""
    named = set(_METHOD.findall(text))
    for match in _CODE_METHOD.finditer(text):
        expected = header.get(without_issue(match["code"]))
        if expected is not None and expected not in named:
            return f"L'operazione dice METODO {match['n']}, la testata METODO {expected}."
    return None


_MANUAL = re.compile(r"\b(?P<letters>[A-Z]{2,4})[\s-]?(?P<digits>\d{5,8})\b", re.IGNORECASE)


def other_manual(cycle: Cycle, operation: Operation) -> str | None:
    """MG225: l'operazione cita un manuale del motore che non è tra le fonti del ciclo, al posto di
    quello del ciclo. «Dello stesso tipo» = stesse lettere e stesso numero di cifre di una fonte.
    None se l'operazione nomina anche quello del ciclo."""
    sources = {
        (match["letters"].upper(), match["digits"])
        for source in cycle.sources
        if (match := _MANUAL.fullmatch(source.manual.strip()))
    }
    named = [
        (match["letters"].upper(), match["digits"])
        for match in _MANUAL.finditer(operation.operation_description or "")
    ]
    for letters, digits in named:
        if (letters, digits) in sources:
            continue
        same = [s for s in sorted(sources) if s[0] == letters and len(s[1]) == len(digits)]
        if same and not set(same) & set(named):
            of_the_cycle = " e ".join("".join(source) for source in same)
            return (
                f"L'operazione cita {letters}{digits}, il ciclo usa {of_the_cycle}: "
                "controlla quale è giusto."
            )
    return None
