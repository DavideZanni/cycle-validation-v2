"""Il secret di ambiente, come `load_secrets` della v1: le variabili del servizio lette da
Secrets Manager. Riceve un client già costruito (boto3 non è importato qui). Nessun valore di
secret viene mai scritto nei log o negli errori."""

import json
import os
from collections.abc import MutableMapping
from typing import Any

from cycle_validation.errors import ConfigError


def bootstrap_environment(
    client: Any, secret_name: str, environ: MutableMapping[str, str] | None = None
) -> list[str]:
    """Legge un secret JSON `{NOME: valore}` e lo porta nell'ambiente, senza sovrascrivere
    le variabili già impostate. Restituisce i NOMI importati (mai i valori)."""
    target = os.environ if environ is None else environ
    try:
        raw = client.get_secret_value(SecretId=secret_name)["SecretString"]
        values = json.loads(raw)
    except Exception as exc:
        raise ConfigError(
            f"Secret '{secret_name}' non leggibile o non valido ({type(exc).__name__})."
        ) from exc
    if not isinstance(values, dict):
        raise ConfigError(f"Secret '{secret_name}': atteso un oggetto JSON {{NOME: valore}}.")
    imported: list[str] = []
    for name, value in values.items():
        # Un valore vuoto (`null`) non diventa la parola "None": la chiave resta non impostata
        # e la configurazione dice che manca. Numeri e sì/no diventano testo ("6", "True").
        if value is None or isinstance(value, (dict, list)):
            continue
        if name not in target:
            target[str(name)] = str(value)
            imported.append(str(name))
    return imported
