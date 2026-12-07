"""Scelta iniziale del ciclo da validare.

Primo passo: ciclo civile o militare. Secondo passo, solo per il civile: MOS o DR.
Il ciclo militare è il profilo EJ200. La regola è qui, in una funzione pura; il frontend
sceglie con i suoi pulsanti e manda la scelta con il caricamento (`POST /validation`).
"""

from cycle_validation.errors import SelectionError

CIVIL = "civil"
MILITARY = "military"
MOS = "mos"
DR = "dr"
MILITARY_PROFILE = "ej200"

_DOMAIN_ALIASES = {
    "civil": CIVIL,
    "civile": CIVIL,
    "military": MILITARY,
    "militare": MILITARY,
}
_CIVIL_TYPES = (MOS, DR)


def _clean(value: str | None) -> str:
    return (value or "").strip().casefold()


def resolve_profile(domain: str | None, civil_type: str | None) -> str:
    """Profilo della pipeline per la scelta fatta. Solleva SelectionError se è incompleta
    o incoerente: nessun valore viene indovinato."""
    chosen = _DOMAIN_ALIASES.get(_clean(domain))
    if chosen is None:
        raise SelectionError("Scegli il tipo di ciclo: civile o militare.")
    kind = _clean(civil_type)
    if chosen == MILITARY:
        if kind:
            raise SelectionError("La scelta MOS o DR vale solo per i cicli civili.")
        return MILITARY_PROFILE
    if kind not in _CIVIL_TYPES:
        raise SelectionError("Per un ciclo civile scegli MOS o DR.")
    return kind
