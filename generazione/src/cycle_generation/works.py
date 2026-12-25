"""I lavori chiesti dalla RDR, nell'ordine in cui li scrive: dai passi della decisione o, se quella
pagina non c'è, dalle parole trovate nel testo. `draft.py` ne fa le operazioni del ciclo."""

import re
from collections.abc import Sequence
from dataclasses import dataclass, replace

from cycle_generation.rdr import Rdr, words_pattern
from cycle_generation.rules import Rules, StepRule
from cycle_generation.steps import Step, sentences

# «no etching», «etching is not required»: la RDR può dire di NON fare il lavoro
_NOT_BEFORE = re.compile(r"\b(?:no|not|without|non|senza)\s+(?:[\w-]+\s+){0,2}$", re.IGNORECASE)
_NOT_AFTER = re.compile(
    r"\bnot\s+(?:be\s+)?(?:required|necessary|needed|permitted|allowed|applicable)\b"
    r"|\bnon\s+(?:è\s+)?(?:richiest|necessari|permess|ammess)",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class Work:
    """Un lavoro chiesto dalla RDR, prima di avere il numero. Senza regola non si sa che cos'è."""

    rule: StepRule | None
    step: Step
    sentences: tuple[str, ...]
    origin: str
    doubts: tuple[str, ...] = ()


def works_of(rdr: Rdr, rules: Rules) -> tuple[list[Work], list[str]]:
    """I lavori chiesti dalla decisione, nell'ordine della RDR, e le note."""
    decision = rdr.decision
    if not decision.pages:
        return _found_by_words(rdr, rules)
    notes: list[str] = []
    steps = decision.steps
    if decision.opening:
        notes.append(f"La decisione comincia con: «{decision.opening}»")
    if not any(step.label.isdigit() for step in steps) and decision.opening:
        steps = (Step("", decision.pages[0], decision.opening), *steps)
        notes.append("La decisione non ha passi numerati: controlla di non perdere niente.")
    works: list[Work] = []
    for step in steps:
        found = _split(step, rules)
        if found or step.label.isdigit():
            works += found or [_work(None, step, sentences(step.text))]
        elif step.label:  # una nota senza un lavoro riconosciuto
            notes.append(f"{step.label} della decisione, da leggere: «{step.text}»")
    if not works:
        notes.append("La decisione non chiede lavorazioni riconosciute: leggila.")
    return works, notes


def _work(
    rule: StepRule | None, step: Step, text: Sequence[str], doubts: tuple[str, ...] = ()
) -> Work:
    name = f"passo {step.label}" if step.label.isdigit() else step.label or "decisione"
    return Work(rule, step, tuple(text), f"RDR, pagina {step.page}, {name}", doubts)


def _split(step: Step, rules: Rules) -> list[Work]:
    """Un passo può avere più lavori: ogni frase va al suo. Le frasi senza parole note vanno con
    quelle prima; quelle all'inizio con il primo lavoro."""
    works: list[Work] = []
    waiting: list[str] = []
    for sentence in sentences(step.text):
        named = {
            match.start(): rule
            for rule in rules.from_rdr
            if (match := words_pattern(rule.words).search(sentence))
        }
        found = [named[start] for start in sorted(named)]
        if works and (not found or found == [works[-1].rule]):
            works[-1] = replace(works[-1], sentences=(*works[-1].sentences, sentence))
            continue
        if not found:
            waiting.append(sentence)
            continue
        works += [
            _work(named[start], step, [*waiting, sentence], _doubts(sentence, start, len(found)))
            for start in sorted(named)
        ]
        waiting = []
    return works


def _doubts(sentence: str, start: int, works: int) -> tuple[str, ...]:
    """Che cosa controllare del lavoro che la frase nomina da `start`."""
    doubts = []
    if works > 1:
        doubts.append("la frase ha più lavori: tenere solo il testo di questo")
    if _NOT_BEFORE.search(sentence[:start]) or _NOT_AFTER.search(sentence[start:]):
        doubts.append("la RDR sembra dire di NON farla: controllare se serve")
    return tuple(doubts)


def _found_by_words(rdr: Rdr, rules: Rules) -> tuple[list[Work], list[str]]:
    """Senza la pagina della decisione: le operazioni solite di cui la RDR scrive le parole."""
    works: list[Work] = []
    absent = []
    for rule in rules.from_rdr:
        if rule.number is None:
            continue
        if (place := rdr.find(rule.words)) is None:
            absent.append(rule.title)
        else:
            step = Step("", place.page, place.line)
            doubt = ("se la RDR la chiede davvero",)
            works.append(Work(rule, step, (place.line,), f"RDR, pagina {place.page}", doubt))
    notes = [
        "La pagina «Decision of approval nominee» non si trova: le operazioni vengono da parole "
        "trovate in tutta la RDR. Controllale una per una."
    ]
    if absent:
        notes.append(f"Non proposte, perché la RDR non ne scrive le parole: {', '.join(absent)}.")
    return works, notes
