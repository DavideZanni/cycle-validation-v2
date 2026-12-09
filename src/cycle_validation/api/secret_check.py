"""Il controllo del secret di ambiente prima di QA (`cycle-validation controlla-qa`).

Funzioni pure: ricevono il contenuto del secret già letto e dicono cosa non va, solo con i
NOMI delle chiavi. Nessun valore esce mai: né nei problemi, né negli avvisi."""

import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

from cycle_validation.api.production import load_production_config
from cycle_validation.api.settings import load_app_config
from cycle_validation.errors import ConfigError

# Le chiavi senza le quali il servizio in QA non parte o non lavora come deve.
REQUIRED = (
    # della v1
    "BUCKETNAME",
    "REGION_NAME",
    "FRONTEND_URL",
    # accesso (libreria dell'SDK)
    "AUTH_INTROSPECT_URL",
    "AUTH_CLIENT_ID",
    "AUTH_CLIENT_SECRET",
    "AUTH_EXPECTED_CLIENT_ID",
    "AUTH_SSO_CLAIM",
    "AUTH_PERMISSIONS_BUCKET",
    "AUTH_PERMISSIONS_KEY",
    # della v2
    "CIVIL_KNOWLEDGE_POINTER",
    "EJ200_KNOWLEDGE_POINTER",
    "MACHINES_SOURCE",
    "REDSHIFT_DATABASE",
    "CV_BEDROCK_MODEL_ID",
    "CV_BEDROCK_REGION",
)
# Basta una delle due.
ONE_OF = (
    ("SECRET_NAME", "REDSHIFT_SECRET_NAME"),
    ("MACHINES_QUERY", "REDSHIFT_TABLE"),
)
# Valgono solo sul PC: nel container non servono o lo rompono.
PC_ONLY = {
    "MACHINES_FILE": "il file delle macchine non è nell'immagine",
    "AWS_PROFILE": "nel container le credenziali sono quelle del ruolo del task",
    "AWS_ACCESS_KEY_ID": "nel container le credenziali sono quelle del ruolo del task",
    "AWS_SECRET_ACCESS_KEY": "nel container le credenziali sono quelle del ruolo del task",
    "AWS_SESSION_TOKEN": "nel container le credenziali sono quelle del ruolo del task",
    "REDSHIFT_HOST": "è l'host di DBeaver, dal container si usa quello del secret di Redshift",
    "REDSHIFT_PORT": "è la porta di DBeaver, dal container si usa quella del secret di Redshift",
    "REDSHIFT_SSL": "dal container la connessione è con SSL, come la v1",
}
_LOCAL = re.compile(r"^https?://(localhost|127\.0\.0\.1)", re.IGNORECASE)


@dataclass
class SecretReview:
    """Cosa non va (`problems`: il servizio non parte o sbaglia) e cosa guardare (`notes`)."""

    problems: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.problems


def as_environment(values: Mapping[str, Any]) -> dict[str, str]:
    """Il secret come lo vede il servizio (`bootstrap_environment`): i valori vuoti (`null`) e
    gli oggetti non entrano, numeri e sì/no diventano testo."""
    return {
        str(name): str(value)
        for name, value in values.items()
        if value is not None and not isinstance(value, (dict, list))
    }


def review_secret(
    values: Mapping[str, Any], qa_file: Mapping[str, Any] | None = None
) -> SecretReview:
    """Controlla il secret di ambiente di QA. `qa_file` è `data/cv-env-secret.json` scritto da
    `qa`: le sue chiavi devono essere nel secret con lo stesso valore."""
    review = SecretReview()
    problems, notes = review.problems, review.notes

    def empty(name: str) -> bool:
        value = values.get(name)
        return value is None or (isinstance(value, str) and not value.strip())

    for name, value in values.items():
        if isinstance(value, (dict, list)):
            problems.append(f"{name}: è un oggetto o una lista, deve essere un testo.")
    missing = [name for name in REQUIRED if name not in values]
    blank = [name for name in REQUIRED if name in values and empty(name)]
    if missing:
        problems.append("Mancano: " + ", ".join(missing) + ".")
    if blank:
        problems.append("Vuote: " + ", ".join(blank) + ".")
    for names in ONE_OF:
        if all(empty(name) for name in names):
            problems.append(f"Serve {' o '.join(names)}.")
    for name, why in PC_ONLY.items():
        if name in values:
            problems.append(f"{name}: da togliere, vale solo sul PC ({why}).")

    env = as_environment(values)
    source = env.get("MACHINES_SOURCE", "").strip()
    if source and source != "diretta":
        problems.append(
            f"MACHINES_SOURCE è '{source}': in QA deve essere 'diretta' (Redshift come la v1)."
        )
    config_file = env.get("CYCLE_VALIDATION_CONFIG", "").replace("\\", "/").strip()
    if config_file.startswith("data/") or "/data/" in config_file:
        problems.append(
            "CYCLE_VALIDATION_CONFIG punta a data/, che non è nell'immagine: da togliere "
            "(nel container vale config/settings.yaml)."
        )
    if _LOCAL.match(env.get("FRONTEND_URL", "")):
        problems.append("FRONTEND_URL è quella del PC (localhost): in QA è il frontend di QA.")
    for name in ("CIVIL_KNOWLEDGE_POINTER", "EJ200_KNOWLEDGE_POINTER"):
        pointer = env.get(name, "").strip()
        if pointer and not pointer.endswith("current.json"):
            problems.append(f"{name}: deve finire con current.json.")
    if env.get("EJ200_VALIDATION_ENABLED", "").strip().casefold() in {"0", "false", "no", "off"}:
        notes.append(
            "EJ200_VALIDATION_ENABLED spenta: i cicli EJ200 in QA rispondono «disabilitata»."
        )
    if env.get("ENABLE_CLOUDWATCH_METRICS", "").strip().casefold() != "true":
        notes.append("ENABLE_CLOUDWATCH_METRICS non è true: niente metriche su CloudWatch.")

    for check in (load_app_config, load_production_config):
        try:
            check(env)
        except ConfigError as error:
            # i messaggi della configurazione danno i nomi; i valori sono solo numeri o sì/no
            text = str(error)
            if text not in problems:
                problems.append(text)

    if qa_file:
        absent = [name for name in qa_file if name not in values]
        different = [
            name
            for name, value in qa_file.items()
            if name in values and str(values[name]) != str(value)
        ]
        if absent:
            problems.append(
                "Scritte da `qa` in data/cv-env-secret.json ma non nel secret: "
                + ", ".join(absent)
                + "."
            )
        if different:
            notes.append(
                "Diverse da data/cv-env-secret.json (vince il secret): "
                + ", ".join(different)
                + "."
            )
    return review
