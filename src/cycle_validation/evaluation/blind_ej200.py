"""Copie cieche EJ200 dentro `prova-ej200` (MG92).

Le stampe EJ200 sono poche e i documenti segreti: per misurare quanti errori trova la v2 su
EJ200 gli errori li mette il programma, come nelle copie cieche dei civili (`blind.py`). Le
stampe EJ200 però sono solo in italiano: restano i tipi che si vedono solo confrontando con
il manuale.

- `numero_manuale`: un numero della descrizione che c'è anche nei documenti citati, cambiato
  con un valore che i documenti non hanno;
- `negazione`: il primo «non» tolto;
- `limite_invertito`: la prima parola di limite scambiata (massimo ↔ minimo, almeno ↔ al
  massimo).

Si cambiano solo operazioni la cui descrizione, nella prova vera appena fatta, è uscita
CORRETTO: la v2 l'ha già confrontata con il manuale e l'ha trovata, quindi una copia sfuggita
è un errore che la v2 non vede, non una fonte che manca. Ogni copia ha la sola operazione
cambiata e si valida come un ciclo (stesse fonti). Niente esce dalla prova: le copie stanno in
memoria, a schermo e nel riepilogo solo i conteggi per tipo (né quali operazioni né quali
valori: chi scrive le migliorie non deve vederli).
"""

import random
from collections import Counter
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from decimal import Decimal

from cycle_validation.domain.check import (
    CheckName,
    TargetKind,
    Verdict,
    WarningKind,
    shown_kind,
)
from cycle_validation.domain.cycle import Cycle, Operation
from cycle_validation.domain.report import Report
from cycle_validation.errors import CycleValidationError
from cycle_validation.evaluation.blind import (
    _ITALIAN_LIMITS,
    _ITALIAN_NOT,
    _LIST_MARKER,
    _alone,
    _format,
    _numbers,
    _replace_first,
    _swap_limit,
    _value,
    _with,
)
from cycle_validation.evaluation.trials import op_key
from cycle_validation.kb.documents import read_lines
from cycle_validation.kb.port import KnowledgeBase
from cycle_validation.resolve.civil import cited_documents

KINDS = ("numero_manuale", "negazione", "limite_invertito")
OUTCOMES = ("trovato", "da guardare", "sfuggito", "non controllato")


@dataclass(frozen=True)
class Ej200Copy:
    """Una copia cieca di una stampa EJ200, solo in memoria."""

    kind: str
    source: str  # impronta della stampa vera
    operation: str
    cycle: Cycle  # la copia, con la sola operazione cambiata


def described_ok(report: Report) -> set[str]:
    """Le operazioni la cui descrizione è uscita CORRETTO (numeri a 3 cifre, `op_key`)."""
    return {
        op_key(result.target.label)
        for result in report.results
        if result.target.kind is TargetKind.OPERATION
        and result.check is CheckName.OPERATION_DESCRIPTION
        and result.verdict is Verdict.CORRETTO
    }


def document_numbers(cycle: Cycle, kb: KnowledgeBase, order: Sequence[str]) -> set[Decimal]:
    """I numeri dei documenti citati: in EJ200 il modello li riceve interi (`reference_mode:
    document`), quindi un valore nuovo deve mancare da tutti."""
    values: set[Decimal] = set()
    for document in cited_documents(cycle, kb, order):
        for line in read_lines(document.path):
            body = _LIST_MARKER.sub("", line)
            values.update(_value(m.group()) for m in _numbers(body))
    return values


def _fresh_value(raw: str, avoid: set[Decimal]) -> str | None:
    """Un valore diverso, che non sia in `avoid`. Più candidati che nei civili: i documenti
    interi hanno molti numeri."""
    value = _value(raw)
    steps = (2, 3, 4, 10, 7) if value else (2, 3, 4, 7, 9)
    candidates = [value * step for step in steps] if value else [Decimal(s) for s in steps]
    candidates += [value + step for step in (1, 5, 7, 11, 13)]
    for candidate in candidates:
        if candidate not in avoid and candidate != value:
            return _format(candidate, raw)
    return None


def _manual_number(
    operation: Operation, manual: set[Decimal], rng: random.Random
) -> Operation | None:
    """Un numero della descrizione che sta anche nel manuale, cambiato in uno che il manuale non
    ha."""
    text = operation.operation_description
    in_manual = sorted({m.group() for m in _numbers(text) if _value(m.group()) in manual})
    if not in_manual:
        return None
    raw = rng.choice(in_manual)
    new = _fresh_value(raw, manual | {_value(m.group()) for m in _numbers(text)})
    if new is None:
        return None
    return _with(operation, operation_description=_replace_first(text, raw, new))


def _negation(operation: Operation) -> Operation | None:
    text = operation.operation_description
    if not _ITALIAN_NOT.search(text):
        return None
    return _with(operation, operation_description=_ITALIAN_NOT.sub("", text, count=1))


def _inverted_limit(operation: Operation) -> Operation | None:
    changed = _swap_limit(operation.operation_description, _ITALIAN_LIMITS)
    return None if changed is None else _with(operation, operation_description=changed)


def mutate(
    operation: Operation, kind: str, manual: set[Decimal], rng: random.Random
) -> Operation | None:
    """L'operazione con un errore del tipo `kind`; None se non si può mettere."""
    if kind == "numero_manuale":
        return _manual_number(operation, manual, rng)
    if kind == "negazione":
        return _negation(operation)
    if kind == "limite_invertito":
        return _inverted_limit(operation)
    raise ValueError(f"tipo di copia cieca EJ200 sconosciuto: {kind}")


def ej200_copies(
    cycles: Sequence[tuple[str, Cycle, set[str]]],
    kb: KnowledgeBase,
    order: Sequence[str],
    *,
    count: int,
    seed: int,
) -> list[Ej200Copy]:
    """Fino a `count` copie dalle stampe `(impronta, ciclo, operazioni CORRETTO)`: una per
    operazione e tipo che si applica, scelte a caso con il seme, a turno tra i tipi."""
    rng = random.Random(seed)
    by_kind: dict[str, list[Ej200Copy]] = {kind: [] for kind in KINDS}
    seen: set[str] = set()
    for name, cycle, ok in cycles:
        try:
            manual = document_numbers(cycle, kb, order)
        except CycleValidationError:
            continue  # documento non leggibile: la stampa si salta
        for operation in cycle.operations:
            if op_key(operation.operation_number) not in ok:
                continue
            for kind in KINDS:
                changed = mutate(operation, kind, manual, rng)
                if changed is None or changed == operation:
                    continue
                copy = _alone(cycle, changed)
                text = copy.model_dump_json()
                if text in seen:
                    continue
                seen.add(text)
                by_kind[kind].append(Ej200Copy(kind, name, operation.operation_number, copy))
    for items in by_kind.values():
        rng.shuffle(items)
    chosen: list[Ej200Copy] = []
    while len(chosen) < count and any(by_kind.values()):
        for kind in KINDS:
            if by_kind[kind] and len(chosen) < count:
                chosen.append(by_kind[kind].pop())
    return chosen


def copy_outcome(report: Report, operation: str) -> str:
    """Che cosa ha detto la v2 sull'operazione cambiata: `trovato` (un ERRATO), `da guardare`
    (WARNING da guardare sulla descrizione), `sfuggito` (descrizione CORRETTO) o `non
    controllato` (il resto: la descrizione non si è confrontata)."""
    wanted = op_key(operation)
    results = [
        result
        for result in report.results
        if result.target.kind is TargetKind.OPERATION and op_key(result.target.label) == wanted
    ]
    if any(result.verdict is Verdict.ERRATO for result in results):
        return "trovato"
    described = [r for r in results if r.check is CheckName.OPERATION_DESCRIPTION]
    if any(result.verdict is Verdict.CORRETTO for result in described):
        return "sfuggito"
    if any(
        result.verdict is Verdict.WARNING and shown_kind(result) is WarningKind.DA_GUARDARE
        for result in described
    ):
        return "da guardare"
    return "non controllato"


@dataclass
class CopiesResult:
    """Il risultato delle copie cieche EJ200, solo conteggi."""

    seed: int
    asked: int
    eligible: int  # operazioni con la descrizione CORRETTO nella prova vera
    outcomes: dict[str, Counter[str]] = field(default_factory=dict)  # tipo → esito → quante
    failed: int = 0  # copie non validate (errore: si conta solo il tipo)
    cost_usd: float = 0.0


def run_copies(
    copies: Sequence[Ej200Copy],
    validate: Callable[[Ej200Copy], Report],
    *,
    seed: int,
    asked: int,
    eligible: int,
) -> CopiesResult:
    """Valida le copie cieche e conta trovate, da guardare, sfuggite."""
    result = CopiesResult(seed, asked, eligible, {kind: Counter() for kind in KINDS})
    for copy in copies:
        try:
            report = validate(copy)
        except Exception:  # il messaggio può contenere testo EJ200: si conta e basta
            result.failed += 1
            continue
        result.outcomes[copy.kind][copy_outcome(report, copy.operation)] += 1
        result.cost_usd += report.usage.cost_usd
    return result


def render_copies(result: CopiesResult) -> list[str]:
    """Solo conteggi per tipo: né operazioni né valori."""
    made = sum(sum(counter.values()) for counter in result.outcomes.values()) + result.failed
    lines = [
        f"Copie cieche (seme {result.seed}): {made} su {result.asked} chieste, da "
        f"{result.eligible} operazioni con la descrizione CORRETTO"
    ]
    total: Counter[str] = Counter()
    for kind in KINDS:
        counter = result.outcomes.get(kind, Counter())
        total.update(counter)
        lines.append(
            f"    {kind}: {sum(counter.values())} · "
            + ", ".join(f"{name} {counter.get(name, 0)}" for name in OUTCOMES)
        )
    done = sum(total.values())
    lines.append(
        f"    Totale: trovati {total.get('trovato', 0)} su {done} · da guardare "
        f"{total.get('da guardare', 0)} · sfuggiti (CORRETTO) {total.get('sfuggito', 0)} · "
        f"non controllati {total.get('non controllato', 0)} · non validate {result.failed} · "
        f"{result.cost_usd:.4f} $"
    )
    if made == 0:
        lines.append(
            "    Nessuna copia: nessuna descrizione CORRETTO con un numero del manuale, un "
            "«non» o un limite."
        )
    return lines
