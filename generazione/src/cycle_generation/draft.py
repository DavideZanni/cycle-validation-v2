"""La bozza del ciclo: le operazioni in ordine, ognuna con da dove viene e che cosa manca. Quello che
la RDR non dice non si inventa: resta «da completare»."""

from dataclasses import dataclass

from cycle_generation.rdr import Rdr
from cycle_generation.rules import OperationRule, Rules

ALWAYS_BY_HAND = "Firma, tempi e rilascio li mette sempre la persona."


@dataclass(frozen=True)
class DraftOperation:
    """Un'operazione della bozza."""

    number: str
    description: str
    origin: str
    missing: tuple[str, ...] = ()
    quote: str = ""  # la riga della RDR che l'ha fatta proporre

    @property
    def status(self) -> str:
        return f"da completare: {', '.join(self.missing)}" if self.missing else "pronta"


@dataclass(frozen=True)
class Draft:
    """La bozza e le cose da guardare prima di usarla."""

    code: str
    issue: str | None
    operations: tuple[DraftOperation, ...]
    notes: tuple[str, ...]


def _operation(rule: OperationRule, rdr: Rdr, origin: str, quote: str = "") -> DraftOperation:
    text = rule.description.replace("{rdr}", rdr.code)
    return DraftOperation(rule.number, text, origin, rule.missing, quote)


def _name(rule: OperationRule) -> str:
    """«070 FPI»: il testo senza il codice della RDR, per le note."""
    return f"{rule.number} {rule.description.split(' SECONDO RDR')[0].rstrip('.')}"


def make_draft(rdr: Rdr, rules: Rules) -> Draft:
    """La bozza di una RDR."""
    operations = [_operation(rule, rdr, "operazione fissa") for rule in rules.fixed]
    notes: list[str] = []
    if rdr.issue is None:
        notes.append("La issue della RDR non si legge: guardala sul PDF.")
    if rdr.unread:
        pages = ", ".join(map(str, rdr.unread))
        notes.append(f"Pagine della RDR non lette (scansione o pagina rovinata): {pages}.")
    absent = []
    for rule in rules.from_rdr:
        if (place := rdr.find(rule.words)) is None:
            absent.append(_name(rule))
        else:
            operations.append(_operation(rule, rdr, f"RDR, pagina {place.page}", place.line))
    if absent:
        notes.append(
            f"Non proposte, perché la RDR non ne scrive le parole: {'; '.join(absent)}. Controlla."
        )
    if rdr.marked:
        operations.append(_operation(rules.marking, rdr, f"RDR, pagina {rdr.marked_page}"))
    elif rdr.marked is None:
        asked = _operation(rules.marking, rdr, "RDR, risposta non letta")
        missing = ("se la RDR chiede la marcatura", *asked.missing)
        operations.append(
            DraftOperation(asked.number, asked.description, asked.origin, missing, asked.quote)
        )
    else:
        notes.append(f"Niente marcatura: la RDR risponde No (pagina {rdr.marked_page}).")
    notes.append(ALWAYS_BY_HAND)
    operations.sort(key=lambda operation: operation.number)
    return Draft(rdr.code, rdr.issue, tuple(operations), tuple(notes))
