"""Controllo `dr_recommendation`: il serial number ha una recommendation di riparazione.

È un controllo bloccante: se fallisce, gli altri controlli del ciclo non partono.

Le regole (confermate dall'utente il 22-11-2026, come nella v1):

- `Repair`: la riparazione si fa. CORRETTO, e i task e la procedura del DR fanno da
  riferimento per le operazioni.
- `Reject` (il pezzo si scarta) o `Accept as is` (il pezzo va bene così): un ciclo di
  riparazione non dovrebbe esistere. ERRATO e ciclo bloccato.
- `Repair` e `Accept as is` per condition diverse richieste insieme: si salta la parte
  `Accept as is` e si prosegue con la `Repair`.

Serial number e condition sono facoltativi. Senza serial number (né dato né scritto nella
stampa), o senza la condition quando serve per scegliere, WARNING `DR_NON_VERIFICATA`: gli
altri controlli proseguono e la recommendation si guarda a mano.
"""

import re
from dataclasses import dataclass, field, replace

from cycle_validation.checks.base import CheckContext, guarded, make_result
from cycle_validation.checks.uncertainty import describe
from cycle_validation.domain.check import CheckName, CheckResult, Evidence, Reason, Target
from cycle_validation.domain.cycle import Cycle
from cycle_validation.kb.port import (
    DocumentInfo,
    DrRecommendation,
    KnowledgeBase,
    dr_recommendations,
)
from cycle_validation.resolve.civil import resolve_document
from cycle_validation.resolve.dr import (
    DrSelectors,
    cited_dr_numbers,
    is_accept_as_is,
    is_reject,
    match_recommendations,
    same_dr_number,
    without_conditions,
)
from cycle_validation.text import normalize_code

CHECK = CheckName.DR_RECOMMENDATION


def _label(recommendation: DrRecommendation) -> str:
    return recommendation.reference or recommendation.serial_number


def _is_repair(recommendation: DrRecommendation) -> bool:
    return not is_reject(recommendation) and not is_accept_as_is(recommendation)


def _show(item: DrRecommendation) -> str:
    return f"{_label(item)} ({item.procedure}, condition {list(item.conditions)})"


@dataclass(frozen=True)
class _Decision:
    reason: Reason
    text: str
    shown: list[DrRecommendation] = field(default_factory=list)
    # recommendation di riparazione che fanno da riferimento per le operazioni
    context: list[DrRecommendation] = field(default_factory=list)


def _decide(kb: KnowledgeBase, selectors: DrSelectors | None) -> _Decision:
    if selectors is None or not selectors.serial_number:
        return _Decision(
            Reason.DR_NON_VERIFICATA,
            "Serial number non indicato e non scritto nella stampa: recommendation DR non "
            "verificata, da guardare a mano. Gli altri controlli proseguono senza la "
            "procedura DR come riferimento.",
        )
    serial = selectors.serial_number
    found = kb.find_dr_recommendations(serial)
    if not found:
        return _Decision(
            Reason.DR_NESSUNA_CORRISPONDENZA,
            f"Nessuna recommendation per il serial number {serial}.",
        )
    unclear = without_conditions(found)
    if unclear:
        names = ", ".join(_label(item) for item in unclear)
        return _Decision(
            Reason.RIFERIMENTO_AMBIGUO,
            f"Il serial number {serial} ha {len(found)} recommendation e {names} non indica le "
            "repair condition: non si può scegliere quella giusta, va controllato a mano.",
            unclear,
        )
    if not selectors.conditions and len(found) > 1:
        return _without_condition(serial, found)
    conditions = ", ".join(str(value) for value in selectors.conditions)
    matched = match_recommendations(found, selectors.conditions)
    if not matched:
        return _Decision(
            Reason.DR_NESSUNA_CORRISPONDENZA,
            f"Il serial number {serial} ha {len(found)} recommendation, nessuna per le repair "
            f"condition {conditions}.{_repair_hint(found)}",
        )
    return _with_matches(serial, matched, found)


def _repair_hint(found: list[DrRecommendation]) -> str:
    """MG134: le condition dello stesso serial number che prevedono la riparazione, per
    capire subito se la condition indicata è quella giusta."""
    values = sorted(
        {str(value) for item in found if _is_repair(item) for value in item.conditions},
        key=lambda value: (len(value), value),
    )
    if not values:
        return " Nessuna condition di questo serial number prevede la riparazione."
    listed = values[0] if len(values) == 1 else f"{', '.join(values[:-1])} o {values[-1]}"
    return f" La riparazione è prevista con la condition {listed}."


def _not_applicable(item: DrRecommendation, found: list[DrRecommendation]) -> str:
    what = "va scartato" if is_reject(item) else "si accetta così com'è"
    return (
        f"La recommendation {_label(item)} prevede '{item.procedure}': il pezzo {what}, "
        f"quindi un ciclo di riparazione non dovrebbe esistere.{_repair_hint(found)}"
    )


def _with_matches(
    serial: str, matched: list[DrRecommendation], found: list[DrRecommendation]
) -> _Decision:
    rejected = next((item for item in matched if is_reject(item)), None)
    if rejected is not None:
        return _Decision(Reason.DR_NON_APPLICABILE, _not_applicable(rejected, found), matched)
    repairs = [item for item in matched if _is_repair(item)]
    if not repairs:
        return _Decision(Reason.DR_NON_APPLICABILE, _not_applicable(matched[0], found), matched)
    names = ", ".join(_label(item) for item in repairs)
    text = f"Recommendation di riparazione per il serial number {serial}: {names}."
    accepted = [item for item in matched if is_accept_as_is(item)]
    if accepted:
        others = ", ".join(_show(item) for item in accepted)
        text += f" Saltata la parte senza riparazione: {others}."
    return _Decision(Reason.VERIFICATO, text, matched, repairs)


def _without_condition(serial: str, found: list[DrRecommendation]) -> _Decision:
    """Più recommendation e nessuna condition indicata."""
    repairs = [item for item in found if _is_repair(item)]
    listing = "; ".join(_show(item) for item in found)
    if len(repairs) == len(found):
        names = ", ".join(_label(item) for item in repairs)
        return _Decision(
            Reason.VERIFICATO,
            f"Condition non indicata: il serial number {serial} ha {len(found)} recommendation, "
            f"tutte di riparazione ({names}). Valgono tutte come riferimento.",
            found,
            repairs,
        )
    if not repairs:
        return _Decision(Reason.DR_NON_APPLICABILE, _not_applicable(found[0], found), found)
    return _Decision(
        Reason.DR_NON_VERIFICATA,
        f"Condition non indicata e il serial number {serial} ha recommendation diverse: "
        f"{listing}. Non si sa se il pezzo va riparato: da guardare a mano (oppure indicare "
        "la condition). Gli altri controlli proseguono con le recommendation di riparazione "
        "come riferimento.",
        found,
        repairs,
    )


def applicable_recommendations(
    kb: KnowledgeBase, selectors: DrSelectors | None
) -> list[DrRecommendation]:
    """Recommendation di riparazione che fanno da riferimento per le operazioni. Vuota se il
    controllo DR non passa."""
    return _decide(kb, selectors).context


def dr_tasks(kb: KnowledgeBase, selectors: DrSelectors | None) -> list[tuple[str | None, str]]:
    """Coppie (manuale, task) indicate dalle recommendation: contesto per le operazioni.
    Manuale `None` quando la DR non ne ha uno affidabile (l'indice toglie quello
    contraddetto dai task): il task si cerca allora nei manuali citati dal ciclo."""
    return [
        (item.manual, task)
        for item in applicable_recommendations(kb, selectors)
        for task in item.tasks
    ]


# Tipo del documento della procedura DR nel manifest dell'indice.
DR_PROCEDURE_KIND = "DR_PROC"


def dr_documents(
    kb: KnowledgeBase, selectors: DrSelectors | None, cycle: Cycle | None = None
) -> list[DocumentInfo]:
    """Procedure DR indicate dalle recommendation applicabili, intere: il contesto quando
    nessun task si trova (la procedura spesso non ha task con codice). La procedura si cerca
    con il manuale della recommendation e, se manca, con il codice del DR (`reference`):
    l'indice lascia il manuale vuoto quando i task non lo indicano. Solo documenti di tipo
    procedura DR: un manuale intero sarebbe troppo grande e poco mirato.

    MG50 (27-11 notte): senza recommendation (DR senza serial) la procedura si cerca con il
    numero del DR scritto nella stampa («D.R. CASE #...»), dato `cycle`: l'indice chiama la
    procedura con lo stesso numero (P14: `reference` viene dal nome del file del DR)."""
    out: dict[str, DocumentInfo] = {}
    names = [[item.manual, item.reference] for item in applicable_recommendations(kb, selectors)]
    if not names and cycle is not None:
        names = [[number] for number in dict.fromkeys(cycle_dr_numbers(cycle))]
    for candidates in names:
        for name in candidates:
            if not name or not name.strip():
                continue
            document = resolve_document(name, kb).document
            if document is not None and (document.kind or "").upper() == DR_PROCEDURE_KIND:
                out.setdefault(document.key, document)
                break
    return list(out.values())


def cycle_dr_numbers(cycle: Cycle) -> list[str]:
    """I numeri di DR citati dalle operazioni del ciclo, nell'ordine delle operazioni."""
    return [
        number
        for operation in cycle.operations
        for number in cited_dr_numbers(operation.operation_description)
    ]


def _digits(text: str | None) -> str:
    return re.sub(r"\D", "", text or "")


def dr_number_mismatches(ctx: CheckContext) -> dict[int, str]:
    """Operazioni (indice → spiegazione) che citano un DR diverso da quello del ciclo (MG76,
    27-11 notte). Il DR del ciclo è quello delle recommendation trovate con il serial (campo
    `reference`, P14) oppure, senza, il primo citato nella stampa (di solito nella 005).
    Sulle 14 stampe della v1: 895167b9 030, nessun falso errore."""
    cited = [
        (index, cited_dr_numbers(operation.operation_description))
        for index, operation in enumerate(ctx.cycle.operations)
    ]
    cited = [(index, numbers) for index, numbers in cited if numbers]
    if not cited:
        return {}
    known = {
        _digits(item.reference)
        for item in applicable_recommendations(ctx.kb, ctx.selectors)
        if _digits(item.reference)
    }

    def same(number: str) -> bool:
        # `reference` può avere altre cifre attorno (revisione): basta che uno contenga l'altro
        return any(number in item or item in number for item in known)

    source = "delle recommendation del serial number"
    if not any(same(number) for _, numbers in cited for number in numbers):
        # le recommendation parlano d'altro (o mancano): vale il primo DR citato nella stampa
        known = {cited[0][1][0]}
        source = "citato per primo nella stampa"
    out: dict[int, str] = {}
    for index, numbers in cited:
        other = [number for number in numbers if not same(number)]
        if other:
            out[index] = (
                f"L'operazione cita il DR {', '.join(dict.fromkeys(other))}, diverso da quello "
                f"del ciclo ({', '.join(sorted(known))}, {source})."
            )
    return out


def _serials_of_cited_dr(ctx: CheckContext) -> tuple[int, int] | None:
    """MG162: quanti serial number hanno recommendation del primo DR citato dalle operazioni,
    e quanti di questi con la condition indicata (MG183). None se il ciclo non cita un DR."""
    numbers = cycle_dr_numbers(ctx.cycle)
    if not numbers:
        return None
    cited = [
        item for item in dr_recommendations(ctx.kb) if same_dr_number(numbers[0], item.reference)
    ]
    conditions = ctx.selectors.conditions if ctx.selectors is not None else ()
    with_condition = match_recommendations(cited, conditions) if conditions else cited
    return (
        len({normalize_code(item.serial_number) for item in cited}),
        len({normalize_code(item.serial_number) for item in with_condition}),
    )


def _missing_serial_text(ctx: CheckContext) -> str | None:
    """MG162: senza serial, il motivo detto con i dati del DR citato: più pezzi (va scritto
    il serial) o nessuno (il DR non è nei dati). MG183: con la condition, quanti pezzi hanno
    quella condition."""
    counts = _serials_of_cited_dr(ctx)
    if counts is None:
        return None
    count, with_condition = counts
    if count > 1:
        conditions = ctx.selectors.conditions if ctx.selectors is not None else ()
        named = ", ".join(str(value) for value in conditions)
        if not conditions:
            which = ""
        elif with_condition == 0:
            which = f", nessuno con la condition {named}"
        else:
            which = f", {with_condition} con la condition {named}"
        return (
            f"Serial number non indicato: il DR citato ha recommendation per {count} serial "
            f"number diversi{which}, scrivi quello del pezzo. Recommendation DR non "
            "verificata; gli altri controlli proseguono senza la procedura DR come riferimento."
        )
    if count == 0:
        return (
            "Serial number non indicato e non scritto nella stampa; il DR citato non ha "
            "recommendation nei dati DR. Recommendation DR non verificata, da guardare a mano; "
            "gli altri controlli proseguono senza la procedura DR come riferimento."
        )
    return None


def _check(ctx: CheckContext, target: Target) -> CheckResult:
    decision = _decide(ctx.kb, ctx.selectors)
    no_serial = ctx.selectors is None or not ctx.selectors.serial_number
    if no_serial and (text := _missing_serial_text(ctx)) is not None:
        decision = replace(decision, text=text)
    # Controllo bloccante: un dubbio sui dati dell'indice non ferma il ciclo, si scrive.
    doubts = describe(sorted({reason for item in decision.shown for reason in item.uncertain}))
    evidence = [
        Evidence(document_key=_label(item), quote=f"{item.procedure} (condition {item.conditions})")
        for item in decision.shown
    ]
    return make_result(CHECK, target, decision.reason, decision.text + doubts, evidence=evidence)


def check_dr_recommendation(ctx: CheckContext) -> list[CheckResult]:
    """Il controllo della recommendation DR (una riga per il ciclo)."""
    target = Target.cycle()
    return [guarded(CHECK, target, lambda: _check(ctx, target))]
