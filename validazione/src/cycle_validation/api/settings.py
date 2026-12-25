"""Impostazioni del servizio, lette dall'ambiente e validate all'avvio con messaggi chiari.

Un valore che manca o è sbagliato ferma l'avvio: i problemi sono elencati tutti insieme, con il nome
della variabile.
"""

from collections.abc import Mapping
from dataclasses import dataclass

from cycle_validation.errors import ConfigError
from cycle_validation.ingest.originals import DEFAULT_ORIGINALS
from cycle_validation.kb.ej200 import DEFAULT_CATALOG_KEY as DEFAULT_EJ200_CATALOG_KEY
from cycle_validation.kb.pointer import DEFAULT_CIVIL_POINTER, DEFAULT_EJ200_POINTER

_TRUE = {"1", "true", "yes", "on", "si", "sì"}
# «spento» in una variabile di ambiente; anche vuota
FALSE_VALUES = {"0", "false", "no", "off", ""}
_REQUIRED = ("BUCKETNAME", "REGION_NAME", "FRONTEND_URL")


@dataclass(frozen=True)
class AppConfig:
    """La configurazione dell'API: bucket, regione, frontend, EJ200, conoscenza."""

    bucket: str
    region: str
    frontend_url: str
    ej200_enabled: bool = True
    ej200_catalog_key: str = DEFAULT_EJ200_CATALOG_KEY
    # `current.json` pubblicati da knowledge-index (None = non usato, chiavi fisse).
    civil_knowledge_pointer: str | None = DEFAULT_CIVIL_POINTER
    ej200_knowledge_pointer: str | None = DEFAULT_EJ200_POINTER
    # Dove stanno i PDF originali EJ200, per leggerne i disegni (MG217). Vuoto = non si leggono.
    ej200_originals: tuple[str, ...] = DEFAULT_ORIGINALS
    # Validazioni contemporanee (API_MAX_WORKERS); le altre aspettano il loro turno.
    max_workers: int = 6
    # Quante possono aspettare (API_MAX_QUEUE): oltre, 503 «riprova tra poco». None = senza massimo.
    max_queue: int | None = None
    # Tetto del file caricato, per ogni rotta: i limiti del profilo (EJ200: 20 MB) valgono
    # dopo, e i profili civili non ne hanno uno proprio.
    max_upload_bytes: int = 50 * 1024 * 1024


def _flag(environ: Mapping[str, str], name: str, default: bool, problems: list[str]) -> bool:
    raw = environ.get(name)
    if raw is None:
        return default
    value = raw.strip().casefold()
    if value in _TRUE:
        return True
    if value in FALSE_VALUES:
        return False
    problems.append(f"{name}: valore booleano non valido ({raw!r}); usa true o false.")
    return default


def _number[T: (int, float)](
    environ: Mapping[str, str], name: str, kind: type[T], default: T, problems: list[str]
) -> T:
    raw = environ.get(name)
    if raw is None or not raw.strip():
        return default
    try:
        return kind(raw.strip())
    except ValueError:
        problems.append(f"{name}: atteso un numero ({kind.__name__}), trovato {raw!r}.")
        return default


def _optional(environ: Mapping[str, str], name: str, default: str) -> str | None:
    """Assente = valore standard; presente ma vuota = non usata."""
    raw = environ.get(name)
    if raw is None:
        return default
    return raw.strip() or None


def _list(environ: Mapping[str, str], name: str, default: tuple[str, ...]) -> tuple[str, ...]:
    """Valori separati da «;». Assente = valore standard; presente ma vuota = nessuno."""
    raw = environ.get(name)
    if raw is None:
        return default
    return tuple(item.strip() for item in raw.split(";") if item.strip())


def load_app_config(environ: Mapping[str, str]) -> AppConfig:
    """Raccoglie tutti i problemi e li riporta insieme, senza stampare valori di secret."""
    problems = [
        f"{name}: variabile obbligatoria mancante."
        for name in _REQUIRED
        if not environ.get(name, "").strip()
    ]
    config = AppConfig(
        bucket=environ.get("BUCKETNAME", "").strip(),
        region=environ.get("REGION_NAME", "").strip(),
        frontend_url=environ.get("FRONTEND_URL", "").strip(),
        ej200_enabled=_flag(environ, "EJ200_VALIDATION_ENABLED", True, problems),
        ej200_catalog_key=environ.get("EJ200_CATALOG_KEY", DEFAULT_EJ200_CATALOG_KEY).strip(),
        civil_knowledge_pointer=_optional(
            environ, "CIVIL_KNOWLEDGE_POINTER", DEFAULT_CIVIL_POINTER
        ),
        ej200_knowledge_pointer=_optional(
            environ, "EJ200_KNOWLEDGE_POINTER", DEFAULT_EJ200_POINTER
        ),
        ej200_originals=_list(environ, "EJ200_ORIGINALS", DEFAULT_ORIGINALS),
        max_workers=_number(environ, "API_MAX_WORKERS", int, 6, problems),
        max_queue=_number(environ, "API_MAX_QUEUE", int, 0, problems) or None,
        max_upload_bytes=_number(environ, "API_MAX_UPLOAD_MB", int, 50, problems) * 1024 * 1024,
    )
    # ENVIRONMENT, INPUT_TOKENS_COST e OUTPUT_TOKENS_COST del secret della v1 non servono: il
    # costo del modello viene dai prezzi in `settings.yaml` (agent.direct_*_price)
    if config.max_workers < 1:
        problems.append("API_MAX_WORKERS: almeno 1, altrimenti nessuna validazione parte.")
    if (config.max_queue or 0) < 0:
        problems.append("API_MAX_QUEUE: almeno 1; vuota o 0 = nessun massimo.")
    if config.max_upload_bytes < 1024 * 1024:
        problems.append("API_MAX_UPLOAD_MB: almeno 1, altrimenti ogni file è rifiutato.")
    if problems:
        raise ConfigError("Configurazione del servizio non valida:\n  - " + "\n  - ".join(problems))
    return config
