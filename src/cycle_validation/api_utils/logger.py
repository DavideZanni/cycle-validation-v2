"""Il log del servizio, come `logger.py` degli altri servizi: ogni riga con ora, livello, modulo
e messaggio, nel log del container (in azienda finisce su CloudWatch Logs).

Senza questo, Gunicorn e uvicorn mostrano solo i loro log: gli avvisi della v2 escono senza ora
e le righe INFO (per esempio «Risultato riusato») non escono proprio.
"""

import logging
from collections.abc import Mapping

FORMAT = "%(asctime)s %(levelname)s %(name)s: %(message)s"
# Il nome del gestore: chiamare `setup_logging` due volte non raddoppia le righe.
HANDLER_NAME = "cycle_validation"
# Librerie che a INFO scrivono troppo (credenziali trovate, connessioni): solo i loro avvisi.
QUIET = ("botocore", "boto3", "urllib3", "redshift_connector")
_LEVELS = ("DEBUG", "INFO", "WARNING", "ERROR")


def get_logger(name: str) -> logging.Logger:
    """Il logger di un modulo (`logger = get_logger(__name__)`), come negli altri servizi."""
    return logging.getLogger(name)


def setup_logging(environ: Mapping[str, str]) -> str:
    """Accende il log del servizio al livello di `LOG_LEVEL` (DEBUG, INFO, WARNING, ERROR;
    se manca o non è valido, INFO). Restituisce il livello usato."""
    raw = (environ.get("LOG_LEVEL") or "").strip().upper()
    level = raw if raw in _LEVELS else "INFO"
    root = logging.getLogger()
    if not any(h.get_name() == HANDLER_NAME for h in root.handlers):
        handler = logging.StreamHandler()
        handler.set_name(HANDLER_NAME)
        handler.setFormatter(logging.Formatter(FORMAT))
        root.addHandler(handler)
    root.setLevel(level)
    for name in QUIET:
        logging.getLogger(name).setLevel(logging.WARNING)
    if raw and raw != level:
        get_logger(__name__).warning("LOG_LEVEL non valido: uso %s", level)
    return level
