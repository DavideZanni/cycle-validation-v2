"""La bozza del ciclo: le operazioni in ordine, ognuna con da dove viene e che cosa manca. Quello che
la RDR non dice non si inventa: resta «da completare»."""

import re
from collections.abc import Sequence
from dataclasses import dataclass, field, replace

from cycle_generation.documents import Supplied, codes_in, kind_name, same_document
from cycle_generation.italian import Phrases, load_phrases
from cycle_generation.rdr import Rdr
from cycle_generation.rules import FixedRule, Rules, StepRule
from cycle_generation.tables import Table
from cycle_generation.works import Work, works_of

ALWAYS_BY_HAND = "Targhe, firma, tempi, revisione e rilascio li mette sempre la persona."
EVENTUAL = "***** OPERAZIONE EVENTUALE *****"
TO_TRANSLATE = "traduzione del testo fra «»"
_CONDITION = re.compile(r"\W*(?:only\s+)?(?:if|in case|when|where)\b", re.IGNORECASE)


@dataclass(frozen=True)
class DraftOperation:
    """Un'operazione della bozza."""

    number: str
    title: str
    description: str
    origin: str
    missing: tuple[str, ...] = ()
    quote: str = ""  # il testo della RDR da cui viene
    codes: tuple[str, ...] = ()  # i documenti che cita, tranne le RDR
    sheet: str = ""
    dt: tuple[str, ...] = ()  # perché serve il DT; vuoto se non serve
    tools: str = ""
    consumables: str = ""
    eventual: bool = False


@dataclass(frozen=True)
class CitedDocument:
    """Un documento da avere sotto mano: chi lo cita e se è stato dato con la RDR."""

    code: str
    kind: str
    where: str
    given: bool


@dataclass(frozen=True)
class Draft:
    """La bozza e le cose da guardare prima di usarla."""

    code: str
    issue: str | None
    operations: tuple[DraftOperation, ...]
    notes: tuple[str, ...]
    documents: tuple[CitedDocument, ...] = ()


@dataclass(frozen=True)
class Extras:
    """Quello che si può dare insieme alla RDR: tabella di correlazione e documenti citati."""

    table: Table | None = None
    documents: tuple[Supplied, ...] = ()
    phrases: Phrases = field(default_factory=load_phrases)


def make_draft(rdr: Rdr, rules: Rules, extras: Extras | None = None) -> Draft:
    """La bozza di una RDR."""
    extras = extras or Extras()
    notes = _reading_notes(rdr)
    works, said = works_of(rdr, rules)
    notes += said
    middle = [_operation(work, rdr, extras) for work in works]
    if rdr.marked is not False:
        middle.append(_marking(rdr, rules.marking))
    else:
        notes.append(f"Niente marcatura: la RDR risponde No (pagina {rdr.marked_page}).")
    before = [_fixed(rule, rdr) for rule in rules.before]
    after = [_fixed(rule, rdr) for rule in rules.after]
    numbered = _numbered(before, middle, after)
    if numbered is None:
        numbered = [
            replace(operation, number=f"{10 * at:03}" if at else "005")
            for at, operation in enumerate([*before, *middle, *after])
        ]
        notes.append(
            "Con l'ordine della RDR i numeri soliti non vanno bene: le operazioni sono rinumerate "
            "di 10 in 10."
        )
    worked = numbered[len(before) : len(before) + len(middle)]
    values = {"worked": _listed([o.number for o in worked]), "checklist": _checklist(numbered)}
    done = [_filled(operation, values, rules.dt_over) for operation in numbered]
    notes.append(ALWAYS_BY_HAND)
    documents = _cited(rdr, done, extras.documents)
    return Draft(rdr.code, rdr.issue, tuple(done), tuple(notes), documents)


def _cited(
    rdr: Rdr, operations: Sequence[DraftOperation], given: tuple[Supplied, ...]
) -> tuple[CitedDocument, ...]:
    """I documenti delle operazioni, quelli del resto della RDR e quelli richiamati dai data module."""
    where: dict[str, list[str]] = {}
    for operation in operations:
        for code in operation.codes:
            where.setdefault(code, []).append(f"op. {operation.number}")
    for number, text in enumerate(rdr.pages, start=1):
        for code in codes_in(text):
            if not rdr.is_own(code) and code not in where:
                where[code] = [f"RDR, pagina {number}"]
    for document in given:
        for code in document.recalled():
            where.setdefault(code, []).append(f"richiamato da {document.code}")
    return tuple(
        CitedDocument(
            code,
            kind_name(code),
            ", ".join(dict.fromkeys(places)),
            any(same_document(code, document.code) for document in given),
        )
        for code, places in where.items()
    )


def _reading_notes(rdr: Rdr) -> list[str]:
    """Quello che nella RDR non si legge, o che cambia il lavoro oltre alle operazioni."""
    notes: list[str] = []
    if rdr.issue is None:
        notes.append("La issue della RDR non si legge: guardala sul PDF.")
    if rdr.unread:
        pages = ", ".join(map(str, rdr.unread))
        notes.append(f"Pagine della RDR non lette (scansione o pagina rovinata): {pages}.")
    if rdr.pictures:
        notes.append(
            f"Foto nella RDR, pagine {', '.join(map(str, rdr.pictures))}: le zone e le misure dei "
            "difetti scritte nelle foto non si leggono. Vanno nel DT."
        )
    if len(rdr.parts) > 1:
        notes.append("La RDR riguarda più P/N: controlla se serve un ciclo per ognuno.")
    if rdr.fields.get("Da scrivere nella log card", "").upper().startswith("YES"):
        notes.append("La RDR va scritta nella log card del pezzo.")
    if others := rdr.other_rdrs():
        notes.append(f"La RDR rimanda ad altre RDR, da leggere: {', '.join(others)}.")
    return notes


def _operation(work: Work, rdr: Rdr, extras: Extras) -> DraftOperation:
    """L'operazione di un lavoro. Le frasi che non si sanno tradurre restano in inglese, fra «»."""
    rule = work.rule
    missing = list(work.doubts)
    eventual = _CONDITION.match(work.sentences[0]) is not None
    texts: list[str] = [EVENTUAL + "\n"] if eventual else []
    italian = [extras.phrases.translate(sentence) for sentence in work.sentences]
    if rule is not None and None in italian:
        texts.append(_with_rdr(rule.description, rdr))
    texts += [
        done or f"TESTO DELLA RDR: «{sentence}»"
        for sentence, done in zip(work.sentences, italian, strict=True)
    ]
    if rule is None:
        missing.append("che operazione è")
    if None in italian:
        missing.append(TO_TRANSLATE)
    quote = " ".join(work.sentences)
    codes = tuple(c for c in codes_in(quote) if kind_name(c) != "RDR")
    dt = [rule.dt] if rule and rule.dt else []
    if (rule is None or rule.zones) and rdr.pictures:
        texts.append("PER LE ZONE VEDERE IL DT.")
        pages = ", ".join(map(str, rdr.pictures))
        dt.append(f"le zone sono nelle foto della RDR (pagine {pages})")
    sheet, wanted = _sheet(rule, codes, extras.table)
    missing += wanted
    tools, consumables, wanted = _from_documents(codes, extras.documents)
    missing += [*(rule.missing if rule else ()), *wanted]
    return DraftOperation(
        number=(rule.number or "") if rule else "",
        title=rule.title if rule else f"PASSO {work.step.label} DELLA RDR",
        description=" ".join(texts).replace("\n ", "\n"),
        origin=work.origin,
        missing=tuple(missing),
        quote=quote,
        codes=codes,
        sheet=sheet,
        dt=tuple(dt),
        tools=tools,
        consumables=consumables,
        eventual=eventual,
    )


def _sheet(
    rule: StepRule | None, codes: tuple[str, ...], table: Table | None
) -> tuple[str, list[str]]:
    """Scheda e impianto dalla tabella di correlazione, e che cosa resta da fare."""
    if rule is None or not rule.table:
        return "", []
    if table is None:
        return "", ["scheda e impianto (dalla tabella di correlazione)"]
    rows = table.find(codes)
    if not rows:
        return "", ["scheda e impianto: il codice non è nella tabella, sceglie lo specialista"]
    if len(rows) == 1:
        return rows[0], ["conferma di scheda e impianto"]
    return "\n".join(f"{n}) {row}" for n, row in enumerate(rows, 1)), [
        f"scegliere tra le {len(rows)} righe della tabella"
    ]


def _from_documents(
    codes: tuple[str, ...], documents: tuple[Supplied, ...]
) -> tuple[str, str, list[str]]:
    """Attrezzi e consumabili dai documenti dati, e i documenti ancora da leggere."""
    tools: list[str] = []
    consumables: list[str] = []
    missing: list[str] = []
    for code in codes:
        found = next((d for d in documents if same_document(code, d.code)), None)
        if found is None:
            missing.append(f"leggere {kind_name(code)} {code}")
            continue
        tools += found.sections["tools"]
        consumables += found.sections["consumables"]
        if recalled := found.recalled():
            missing.append(f"{code} richiama anche {', '.join(recalled)}: serve un'operazione?")
    return "\n".join(tools), "\n".join(consumables), missing


def _marking(rdr: Rdr, rule: FixedRule) -> DraftOperation:
    missing = rule.missing
    origin = f"RDR, pagina {rdr.marked_page}, «Parts to be marked with RDR No.: Yes»"
    if rdr.marked is None:
        missing = ("se la RDR chiede la marcatura", *missing)
        origin = "RDR, risposta sulla marcatura non letta"
    text = _with_rdr(rule.description, rdr)
    return DraftOperation(rule.number, rule.title, text, origin, missing)


def _fixed(rule: FixedRule, rdr: Rdr) -> DraftOperation:
    missing = list(rule.missing)
    if "{part}" in rule.description and not (rdr.parts and rdr.parts[0].description):
        missing.append("nome del pezzo")
    dt = (rule.dt,) if rule.dt else ()
    text = _with_rdr(rule.description, rdr)
    return DraftOperation(rule.number, rule.title, text, "operazione fissa", tuple(missing), dt=dt)


def _with_rdr(text: str, rdr: Rdr) -> str:
    """Il testo di `operazioni.yaml` con il pezzo, la RDR e la SD al loro posto."""
    part = rdr.parts[0].description.upper() if rdr.parts else ""
    sd = rdr.fields.get("Submission No.", "")
    return (
        text.replace("{part}", part or "DEL PARTICOLARE")
        .replace("{rdr}", rdr.shown)
        .replace("{number}", rdr.code)
        .replace("{sd}", f" (RIF. SD {sd})" if sd else "")
    )


def _numbered(
    before: list[DraftOperation], middle: list[DraftOperation], after: list[DraftOperation]
) -> list[DraftOperation] | None:
    """I numeri soliti dove ci sono; le altre operazioni stanno in mezzo, nell'ordine della RDR. None
    se i numeri soliti non sono in ordine o non c'è posto."""
    done = list(before)
    waiting: list[DraftOperation] = []
    for operation in [*middle, after[0]]:
        if not operation.number:
            waiting.append(operation)
            continue
        low, high = int(done[-1].number), int(operation.number)
        size = next((n for n in (10, 5) if low + n * len(waiting) < high), None)
        size = size or (high - low) // (len(waiting) + 1)
        if high <= low or size < 1:
            return None
        done += [replace(o, number=f"{low + size * n:03}") for n, o in enumerate(waiting, 1)]
        done.append(operation)
        waiting = []
    return [*done, *after[1:]]


def _checklist(operations: Sequence[DraftOperation]) -> str:
    """Le operazioni da spuntare: tutte tranne la nota iniziale e il collaudo finale stesso."""
    return "\n".join(
        f"[  ] {o.number} {o.title}{' (EVENTUALE)' if o.eventual else ''}" for o in operations[1:-1]
    )


def _listed(numbers: list[str]) -> str:
    """«050, 070 E 075»."""
    return " E ".join(filter(None, [", ".join(numbers[:-1]), numbers[-1] if numbers else ""]))


def _filled(operation: DraftOperation, values: dict[str, str], dt_over: int) -> DraftOperation:
    """L'operazione con gli elenchi delle altre ({worked}, {checklist}) e il DT se il testo è lungo."""
    text = operation.description
    if not operation.quote:  # il testo preso dalla RDR resta com'è
        if not values["worked"]:
            text = text.replace(" ESEGUITE IN OP. {worked}", "")
        for name, value in values.items():
            text = text.replace(f"{{{name}}}", value)
    dt = operation.dt
    if len(text) > dt_over:
        dt = (*dt, "il testo è lungo")
    return replace(operation, description=text, dt=dt)
