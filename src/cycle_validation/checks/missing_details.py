"""I punti della descrizione che i documenti non dicono (MG206, scelta dell'utente del 22-12).

Quando il manuale sostiene la lavorazione ma non scrive un dettaglio, il modello risponde
«coerente» e mette il dettaglio dopo `MANUAL_CHECK`. Nei profili con `missing_details_warning`
un numero, un limite, un materiale o un codice che non si trova dà un WARNING; il resto
(guanti, movimentazione, provini, protezioni) no. Prima dell'avviso il codice cerca il valore
in tutto il testo dei documenti dell'operazione: il modello può averne letto solo una parte."""

import re
from collections.abc import Callable, Sequence
from decimal import Decimal

from cycle_validation.checks.base import CheckContext, make_result
from cycle_validation.domain.check import MANUAL_CHECK, CheckResult, Reason
from cycle_validation.domain.cycle import Operation
from cycle_validation.errors import SourceUnavailableError
from cycle_validation.kb.documents import folded_text
from cycle_validation.kb.port import DocumentInfo
from cycle_validation.text import normalize_code

_UNIT = (
    r"(?:mm|µm|μm|um|micron\w*|min\b|minut\w*|ore\b|h\b|°\s*[cf]?|%|volte|in\b|inch\w*|bar\b|"
    r"psi\b|nm\b)"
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
_MATERIAL_OR_CODE = re.compile(r"\d|\b(?:material[ei]|codic[ei])\b", re.IGNORECASE)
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


def matters(part: str) -> bool:
    """Un numero, un limite, un materiale o un codice; non un dettaglio dell'officina."""
    if has_measure(part):
        return True
    return _MATERIAL_OR_CODE.search(part) is not None and _SHOP.search(part) is None


def _values(text: str) -> set[tuple[Decimal, str]]:
    found = set()
    for number, unit in _VALUE.findall(text):
        name = re.sub(r"\s", "", unit.lower())
        if name in ("µm", "μm", "um") or name.startswith("micron"):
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
    codes = {normalize_code(code) for code in _CODE.findall(_VALUE.sub(" ", part))}
    if not values and not codes:
        return False
    there = set().union(*(_values(text) for text in texts)) if values and texts else set()
    if not values <= there:
        return False
    squashed = [normalize_code(text) for text in texts] if codes else []
    return all(any(code in text for text in squashed) for code in codes)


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
        parts = [part for part in note_parts(note) if matters(part)]
        if parts and not _introduces_the_cycle(index, operation):
            texts = []
            for document in documents(index):
                try:
                    texts.append(folded_text(document.path))
                except SourceUnavailableError:
                    continue
            parts = [part for part in parts if not _written(part, texts)]
        else:
            parts = []
        if not parts:
            out.append(result)
            continue
        text = f"{'; '.join(parts)}."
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
