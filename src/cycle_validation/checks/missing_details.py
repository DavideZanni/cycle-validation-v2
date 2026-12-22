"""I punti della descrizione che i documenti non dicono (MG206, scelta dell'utente del 22-12).

Quando il manuale sostiene la lavorazione ma non scrive un dettaglio, il modello risponde
«coerente» e mette il dettaglio dopo `MANUAL_CHECK`. Nei profili con `missing_details_warning`
un numero, un limite, un materiale o un codice che non si trova dà un WARNING; il resto
(guanti, movimentazione, provini, protezioni) no. Prima dell'avviso il codice cerca il valore
in tutto il testo dei documenti dell'operazione: il modello può averne letto solo una parte."""

import re
from collections.abc import Callable, Sequence
from decimal import ROUND_DOWN, ROUND_HALF_UP, Decimal

from cycle_validation.checks.base import CheckContext, make_result
from cycle_validation.domain.check import (
    COMPUTED,
    MANUAL_CHECK,
    MODEL_NOTE,
    CheckResult,
    Reason,
)
from cycle_validation.domain.cycle import Operation
from cycle_validation.errors import SourceUnavailableError
from cycle_validation.kb.documents import folded_text, page_at, read_lines
from cycle_validation.kb.port import DocumentInfo
from cycle_validation.text import normalize_code

_UNIT = (
    r"(?:mm|µm|μm|um|micron\w*|min\b|minut\w*|ore\b|h\b|°\s*[cf]?|%|volte|in\b|inch\w*|bar\b|"
    r"psi\b|nm\b|ra\b)"
)
# MG199: «limitazione alle aree» non è un limite
_MEASURE = re.compile(
    rf"\d+(?:[.,]\d+)?\s*{_UNIT}|\b(?:limit[ei]\b|(?:massim|minim|toller)\w*)", re.IGNORECASE
)
_VALUE = re.compile(rf"(\d+(?:[.,]\d+)?)\s*({_UNIT})", re.IGNORECASE)
# la nota che parla di cosa manca nel ciclo, non nel manuale (MG199)
_ABOUT_THE_CYCLE = re.compile(
    r"\bnella\s+descrizione\b|\bnel\s+ciclo\b|\bsenza\s+valori\b", re.IGNORECASE
)
_NUMBER = re.compile(r"(?<![\w.,])[.,]\d+|\d+(?:[.,]\d+)?")
# MG209 (QA, 22-12): «materiale …» conta solo con il nome, e il nome è nella descrizione;
# «Materiale o reagente non nominati» e «codice SD» senza numero non dicono niente da cercare
_MATERIAL = re.compile(
    r"^material[ei]\s+(?:(?:di|del|della|per|base)\s+)*(?!(?:o|e|non)\b)([\w-]{4,})", re.IGNORECASE
)
# il nome di un'area del disegno non è un numero
_AREA = re.compile(
    r"\b(?:are[ae]|zon[ae]|superfic\w*)\s+[\"«]?[A-Z]{1,2}-?\d+\b"
    r"(?:\s*(?:[-,/]|ed?\b|and\b)\s*[A-Z]{1,2}-?\d+\b)*",
    re.IGNORECASE,
)
# «Tabella 3», «Fig. 2»: si cercano nelle due lingue
_REFERENCE = re.compile(r"\b(tab|fig)[a-z]*\.?\s*(\d+)\b", re.IGNORECASE)
_TIMES = re.compile(r"(\d+(?:[.,]\d+)?)\s*(?:volte|times|x)\b", re.IGNORECASE)
_DEPTH = re.compile(r"\bprofond|\bdepth|\bdeep", re.IGNORECASE)
_RANGE = re.compile(rf"(\d+(?:[.,]\d+)?)\s*[-÷]\s*(\d+(?:[.,]\d+)?)\s*({_UNIT})", re.IGNORECASE)
_ROUGHNESS = re.compile(r"\bra\s*(\d+(?:[.,]\d+)?)", re.IGNORECASE)
# dettagli dell'officina: un numero qui (scheda, modulo, operazione, timbro) non è un punto tecnico.
# Le schede EJ200 non sono ancora nei dati: il loro avviso aspetta (deciso dall'utente il 22-12)
_SHOP = re.compile(
    r"\b(?:sched[ae]|modul[oi]|check\s*-?\s*list|provin[oi]|timbr\w*|protezion\w*|mascher\w*|"
    r"moviment\w*|op(?:eraz\w*)?\s*\.?\s*\d)",
    re.IGNORECASE,
)
_CODE = re.compile(r"\b(?=[\w/.-]*[A-Za-z])(?=[\w/.-]*\d{2})[\w/.-]{4,}\b")


def has_measure(text: str) -> bool:
    """La nota parla di un numero con la sua unità o di un limite."""
    return _MEASURE.search(text) is not None


def note_parts(text: str) -> list[str]:
    """Le parti della nota del modello (separate da «;») che parlano di cosa manca nel manuale."""
    parts = [part.strip(" .") for part in " ".join(text.split()).split(";")]
    return [part for part in parts if part and not _ABOUT_THE_CYCLE.search(part)]


def _numbers(text: str) -> set[Decimal]:
    return {Decimal(number.replace(",", ".")) for number in _NUMBER.findall(text)}


def matters(part: str, description: str) -> bool:
    """Un numero, un limite, un materiale o un codice che la descrizione scrive (MG209: se no la
    nota parla del manuale); non un dettaglio dell'officina."""
    part = _AREA.sub(" ", part)
    numbers = _numbers(part)
    if numbers and not numbers & _numbers(description):
        return False
    if has_measure(part):
        return True
    if _SHOP.search(part) is not None:
        return False
    material = _MATERIAL.search(part)
    named = material is not None and material[1].lower() in description.lower()
    return bool(numbers) or named


def _values(text: str) -> set[tuple[Decimal, str]]:
    found = set()
    text = _ROUGHNESS.sub(r"\1 ra", _RANGE.sub(r"\1 \3 \2 \3", text))
    for number, unit in _VALUE.findall(text):
        name = re.sub(r"\s", "", unit.lower())
        if name in ("µm", "μm", "um", "ra") or name.startswith("micron"):
            name = "micron"
        elif name.startswith("minut"):
            name = "min"
        elif name.startswith("inch"):
            name = "in"
        found.add((Decimal(number.replace(",", ".")), name))
    return found


def _written(part: str, texts: Sequence[str]) -> bool:
    """I valori e i codici della parte ci sono tutti nei documenti, anche lontano dal passo che
    il modello ha letto. Una parte senza valori né codici non si può cercare: False."""
    values = _values(part)
    rest = _RANGE.sub(" ", _VALUE.sub(" ", part))
    codes = {normalize_code(code) for code in _CODE.findall(rest)}
    references = {(kind.lower(), number) for kind, number in _REFERENCE.findall(rest)}
    if not values and not codes and not references:
        return False
    for kind, number in references:
        name = re.compile(rf"\b{kind}[a-z]*\.?\s*{number}\b", re.IGNORECASE)
        if not any(name.search(text) for text in texts):
            return False
    there = set().union(*(_values(text) for text in texts)) if values and texts else set()
    if not values <= there:
        return False
    squashed = [normalize_code(text) for text in texts] if codes else []
    return all(any(code in text for text in squashed) for code in codes)


def _computed(part: str, note: str, texts: Sequence[str], description: str) -> str | None:
    """MG193: il valore è un conto del manuale. «1,25 volte la profondità» e un difetto di 0,25
    mm fanno 0,31 mm. Il fattore è nella nota e nei documenti («1.25 times»); la misura è una
    profondità scritta nella descrizione o in una riga dei documenti: se bastasse un numero
    qualunque, un valore sbagliato tornerebbe per caso. Restituisce il conto scritto, o None."""
    if not _DEPTH.search(part):
        return None

    def times(text: str) -> set[Decimal]:
        return {Decimal(factor.replace(",", ".")) for factor in _TIMES.findall(text)}

    factors = times(note) & {factor for text in texts for factor in times(text)}
    lines = [line for text in texts for line in text.splitlines() if _DEPTH.search(line)]
    bases = {
        value for text in (*lines, description) for value, unit in _values(text) if unit == "mm"
    }
    wanted = {value for value, unit in _values(part) if unit == "mm"}
    if len(wanted) != 1:
        return None
    value = next(iter(wanted))
    for factor in sorted(factors):
        for base in sorted(bases - {value}):
            product = factor * base
            if factor != 1 and value in (
                product.quantize(value, ROUND_HALF_UP),
                product.quantize(value, ROUND_DOWN),
            ):
                return f"{factor} × {base} mm = {value} mm".replace(".", ",")
    return None


def _in_a_figure(note: str, description: str, documents: Sequence[DocumentInfo]) -> str:
    """MG210: il modello dice che il valore può stare in una figura del documento: quale, e a che
    pagina se si trova la sua didascalia. Le figure non si leggono: si guardano sul PDF."""
    said = {number for kind, number in _REFERENCE.findall(note) if kind.lower() == "fig"}
    said -= {number for kind, number in _REFERENCE.findall(description) if kind.lower() == "fig"}
    if len(said) != 1:
        return ""
    number = said.pop()
    caption = re.compile(rf"^\W*fig(?:ure|ura)?\.?\s*{number}\b", re.IGNORECASE)
    pages = set()
    for document in documents:
        try:
            lines = read_lines(document.path)
            pages |= {
                page_at(document.path, line)
                for line, text in enumerate(lines, start=1)
                if caption.match(text)
            }
        except SourceUnavailableError:
            continue
    where = f", pag. {next(iter(pages))}" if len(pages) == 1 and None not in pages else ""
    return f" Il valore può essere nella figura {number}{where}: guardala sul PDF."


def _introduces_the_cycle(index: int, operation: Operation) -> bool:
    """La prima riga («riparazione secondo …»): i suoi numeri si controllano dopo (MG199)."""
    return index == 0 and not (
        operation.machine_tag or operation.task_codes or operation.process_sheet
    )


def with_missing_details(
    ctx: CheckContext,
    results: list[CheckResult],
    documents: Callable[[int], Sequence[DocumentInfo]],
) -> list[CheckResult]:
    """Il CORRETTO del modello con un punto tecnico non trovato diventa WARNING. `documents`:
    i documenti letti per l'operazione."""
    if not ctx.profile.missing_details_warning:
        return results
    out: list[CheckResult] = []
    for result in results:
        index = result.target.index
        note = result.rationale.partition(MANUAL_CHECK)[2]
        if result.reason is not Reason.VERIFICATO or index is None or not note:
            out.append(result)
            continue
        operation = ctx.cycle.operations[index]
        description = operation.operation_description
        parts = [part for part in note_parts(note) if matters(part, description)]
        sums: list[str] = []
        if parts and not _introduces_the_cycle(index, operation):
            texts = []
            for document in documents(index):
                try:
                    texts.append(folded_text(document.path))
                except SourceUnavailableError:
                    continue
            parts = [part for part in parts if not _written(part, texts)]
            counted = {part: _computed(part, note, texts, description) for part in parts}
            sums = [text for text in counted.values() if text is not None]
            parts = [part for part in parts if counted[part] is None]
        else:
            parts = []
        if sums and not parts:
            head = result.rationale.partition(MANUAL_CHECK)[0]
            text = f"{head}{COMPUTED}{'; '.join(dict.fromkeys(sums))}.{MODEL_NOTE}{note}"
            out.append(result.model_copy(update={"rationale": text}))
            continue
        if not parts:
            out.append(result)
            continue
        text = f"{'; '.join(parts)}.{_in_a_figure(note, description, documents(index))}"
        sheet = operation.process_sheet
        if sheet is not None and sheet.code and not ctx.profile.verify_process_sheet:
            text += f" Può essere nella scheda {sheet.code}, che non si controlla."
        out.append(
            make_result(
                result.check,
                result.target,
                Reason.DETTAGLIO_NON_TROVATO,
                text,
                evidence=result.evidence,
                usage=result.usage,
            )
        )
    return out
