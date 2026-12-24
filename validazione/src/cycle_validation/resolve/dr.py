"""Selettori DR (serial number e repair condition) e scelta delle recommendation."""

import json
import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass

from cycle_validation.errors import CycleValidationError
from cycle_validation.kb.port import DrRecommendation
from cycle_validation.text import normalize_code, normalize_quote

# Disposizioni del DR diverse da una riparazione. `Reject`: il pezzo si scarta. `Accept as is`:
# il pezzo si accetta così com'è. In tutti e due i casi un ciclo di riparazione non dovrebbe
# esistere (come nella v1, confermato dall'utente il 22-11-2026).
REJECT_PROCEDURES = ("reject",)
ACCEPT_AS_IS_PROCEDURES = ("accept as is", "use as is")
_INTEGER = re.compile(r"-?[0-9]+")
# Serial number scritto nella stampa: "APPLY ON S/N XXXX0000", anche "S/N:XXXX0000",
# "S / N. XXXX-0000". Almeno 6 caratteri, con almeno una cifra: "S/N DEL PARTICOLARE",
# "S/N ......" e "S/N:" vuoto non contano.
SERIAL_IN_TEXT = re.compile(
    r"\bS\s*/\s*N\b\.?\s*[:#]?\s*(?=[A-Z0-9-]*\d)([A-Z0-9][A-Z0-9-]{4,}[A-Z0-9])\b"
)


# Numero del DR scritto nella stampa: «D.R. CASE #NNNNNNNN», «DR N. NNNNNNNN» (MG76).
CITED_DR = re.compile(
    r"\bD\.?\s?R\.?\s*(?:CASE\s*)?(?:N\s*[°.]?\s*)?#?\s*(\d{6,})\b", re.IGNORECASE
)


# MG166: da dove viene il serial number usato (in `RunMeta.selectors["serial_source"]`)
SERIAL_GIVEN = "frontend"
SERIAL_FROM_PRINT = "stampa"
SERIAL_FROM_DR = "numero del DR"


# MG132: il frontend non fa partire il DR con i campi vuoti. Questi valori al posto del serial
# number o della condition valgono «non indicato» (il serial si cerca nella stampa).
EMPTY_SELECTOR = frozenset({"-", "--", "0", "x", "na", "n/a", "nd", "n.d."})


def selector_given(value: object) -> bool:
    """Il campo è stato riempito con un valore vero (non vuoto e non un segnaposto)."""
    if value is None or value in ([], ()):
        return False
    if isinstance(value, str):
        return value.strip().casefold() not in EMPTY_SELECTOR | {""}
    return True


class SelectorError(CycleValidationError):
    """Selettori DR mancanti, non validi o inviati per un ciclo non DR."""


@dataclass(frozen=True)
class DrSelectors:
    """Serial number e repair condition di un ciclo DR. Tutti e due facoltativi: il serial
    number, se manca, si cerca nella stampa; la condition serve solo quando il serial number
    ha più recommendation."""

    serial_number: str | None = None
    conditions: tuple[int, ...] = ()


def normalize_conditions(value: object) -> list[int]:
    """Accetta un intero, una lista, `"1"`, `"1,2"` o `"[1,2]"`; restituisce `list[int]`."""
    if value is None or isinstance(value, bool):
        raise SelectorError("Repair condition mancante o non valida.")
    if isinstance(value, int):
        return [value]
    if isinstance(value, str):
        text = value.strip()
        if text.startswith("["):
            try:
                return normalize_conditions(json.loads(text))
            except json.JSONDecodeError as exc:
                raise SelectorError(f"Repair condition non valida: {value!r}") from exc
        parts: Sequence[object] = [part for part in text.split(",") if part.strip()]
    elif isinstance(value, (list, tuple)):
        parts = value
    else:
        raise SelectorError(f"Repair condition non valida: {value!r}")
    conditions: list[int] = []
    for part in parts:
        if isinstance(part, int) and not isinstance(part, bool):
            number = part
        elif isinstance(part, str) and _INTEGER.fullmatch(part.strip()):
            number = int(part.strip())
        else:
            raise SelectorError(f"Repair condition non valida: {part!r}")
        if number not in conditions:
            conditions.append(number)
    if not conditions:
        raise SelectorError("Serve almeno una repair condition.")
    return conditions


def parse_selectors(
    *, is_dr: bool, serial_number: object = None, conditions: object = None
) -> DrSelectors | None:
    """Senza DR i selettori sono vietati. Con DR sono facoltativi (22-11-2026): quelli dati
    si controllano, quelli che mancano (o scritti `-`, MG132) restano vuoti."""
    has_serial = isinstance(serial_number, str) and selector_given(serial_number)
    has_conditions = selector_given(conditions)
    if not is_dr:
        if has_serial or has_conditions:
            raise SelectorError("Serial number e repair condition valgono solo per i cicli DR.")
        return None
    serial = serial_number.strip() if isinstance(serial_number, str) and has_serial else None
    parsed = tuple(normalize_conditions(conditions)) if has_conditions else ()
    return DrSelectors(serial, parsed)


def serials_in_text(text: str) -> list[str]:
    """I serial number scritti nella stampa, senza ripetizioni, nell'ordine in cui compaiono."""
    return list(dict.fromkeys(SERIAL_IN_TEXT.findall(text)))


def serial_in_text(text: str, known: Callable[[str], bool] | None = None) -> str | None:
    """Il serial number scritto nella stampa ("APPLY ON S/N ..."), se ce n'è uno solo. Se ce
    ne sono più d'uno (per esempio un altro numero dopo la scritta S/N della testata), vale
    quello che ha recommendation nei dati DR (`known`), se è uno solo."""
    found = serials_in_text(text)
    if len(found) > 1 and known is not None:
        found = [serial for serial in found if known(serial)]
    return found[0] if len(found) == 1 else None


def with_serial_from_text(
    selectors: DrSelectors, text: str, known: Callable[[str], bool] | None = None
) -> DrSelectors:
    """Se il serial number non è stato indicato, lo prende dalla stampa."""
    if selectors.serial_number:
        return selectors
    found = serial_in_text(text, known)
    return DrSelectors(found, selectors.conditions) if found else selectors


def cited_dr_numbers(text: str) -> list[str]:
    """I numeri di DR citati nel testo, nell'ordine."""
    return CITED_DR.findall(text or "")


def same_dr_number(cited: str, reference: str | None) -> bool:
    """Il numero citato è quello del campo `reference` di una recommendation, che può avere
    altre cifre attorno (revisione): basta che uno contenga l'altro, con almeno 6 cifre."""
    digits = re.sub(r"\D", "", reference or "")
    return len(digits) >= 6 and (cited in digits or digits in cited)


def serial_from_dr_number(
    numbers: Sequence[str],
    recommendations: Sequence[DrRecommendation],
    conditions: Sequence[int] = (),
) -> str | None:
    """MG161: il serial number dal numero del DR citato dalle operazioni («D.R. CASE #…»),
    quando la stampa non ha «S/N». Vale il primo numero citato (di solito nella 005), come in
    MG76: le sue recommendation devono essere di un solo serial number, se no non si sceglie.
    MG183: con più serial number e la condition indicata, si tengono i serial che hanno quella
    condition (qualunque sia la recommendation, anche Reject): se ne resta uno, è quello."""
    if not numbers:
        return None
    every, with_condition = dr_number_serials(numbers[0], recommendations, conditions)
    serials = with_condition if len(every) > 1 else every
    return next(iter(serials.values())) if len(serials) == 1 else None


def dr_number_serials(
    number: str, recommendations: Sequence[DrRecommendation], conditions: Sequence[int] = ()
) -> tuple[dict[str, str], dict[str, str]]:
    """I serial number (normalizzato → come scritto) con recommendation del DR `number`, e
    quelli tra loro con la condition indicata (senza condition, gli stessi)."""
    cited = [item for item in recommendations if same_dr_number(number, item.reference)]
    with_condition = match_recommendations(cited, conditions) if conditions else cited
    return _serials(cited), _serials(with_condition)


def _serials(recommendations: Sequence[DrRecommendation]) -> dict[str, str]:
    return {normalize_code(item.serial_number): item.serial_number for item in recommendations}


def with_serial_from_dr_number(
    selectors: DrSelectors,
    numbers: Sequence[str],
    recommendations: Callable[[], Sequence[DrRecommendation]],
) -> DrSelectors:
    """Se il serial number manca ancora, lo prende dal numero del DR (MG161)."""
    if selectors.serial_number or not numbers:
        return selectors
    found = serial_from_dr_number(numbers, recommendations(), selectors.conditions)
    return DrSelectors(found, selectors.conditions) if found else selectors


def match_recommendations(
    recommendations: Sequence[DrRecommendation], conditions: Sequence[int]
) -> list[DrRecommendation]:
    """Una sola recommendation per il serial number vale così com'è; se sono più di una
    restano quelle le cui condition si intersecano con quelle richieste."""
    if len(recommendations) <= 1:
        return list(recommendations)
    wanted = set(conditions)
    return [item for item in recommendations if wanted & set(item.conditions)]


def without_conditions(recommendations: Sequence[DrRecommendation]) -> list[DrRecommendation]:
    """Le recommendation senza condition quando il serial number ne ha più di una: il caso è
    ambiguo (la lista vuota non dice né "tutte" né "nessuna") e va controllato a mano."""
    if len(recommendations) <= 1:
        return []
    return [item for item in recommendations if not item.conditions]


def _procedure(recommendation: DrRecommendation) -> str:
    # "Accept-as-is", "ACCEPT AS IS" e "accept as is." sono la stessa disposizione
    return normalize_quote(recommendation.procedure.replace("-", " ")).rstrip(".")


def is_reject(recommendation: DrRecommendation) -> bool:
    """La recommendation manda a scartare il pezzo."""
    return _procedure(recommendation) in REJECT_PROCEDURES


def is_accept_as_is(recommendation: DrRecommendation) -> bool:
    """La recommendation accetta il pezzo così com'è."""
    return _procedure(recommendation) in ACCEPT_AS_IS_PROCEDURES
