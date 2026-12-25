"""Errori del dominio. Ogni errore porta un messaggio leggibile da chi usa lo strumento."""

from typing import Any


class CycleValidationError(Exception):
    """Base di tutti gli errori previsti."""


class ConfigError(CycleValidationError):
    """Configurazione assente o non valida."""


class IngestError(CycleValidationError):
    """Il file caricato non è un PDF utilizzabile."""

    def __init__(self, message: str, http_status: int = 422) -> None:
        super().__init__(message)
        self.http_status = http_status


class OutOfTimeError(IngestError):
    """Il tempo per trascrivere le pagine scansionate di una validazione è finito."""


class WrongModuleError(IngestError):
    """Il file caricato è un ciclo di tipo diverso da quello scelto (MOS, DR, militare).
    `detected`: il tipo letto; `read`: il file già letto e il consumo, per non rileggerlo."""

    def __init__(self, message: str, detected: str = "") -> None:
        super().__init__(message)
        self.detected = detected
        self.read: Any = None


class ExtractionError(CycleValidationError):
    """Il ciclo non è stato estratto o non contiene operazioni."""


class KnowledgeError(CycleValidationError):
    """La knowledge base non è caricabile: il run non può partire."""


class SourceUnavailableError(CycleValidationError):
    """Una sorgente non risponde durante un controllo: l'esito diventa un warning."""


class CheckDisabledError(SourceUnavailableError):
    """La sorgente è spenta per configurazione (per esempio `MACHINES_SOURCE=nessuna` sul PC):
    il controllo non si fa e l'esito è N/A, non un warning."""


class SelectionError(CycleValidationError):
    """La scelta iniziale (civile o militare, MOS o DR) è mancante o incoerente."""


class ProfileUnavailableError(CycleValidationError):
    """Il profilo richiesto esiste ma non è ancora attivo."""


def aws_error_code(error: BaseException) -> str | None:
    """Il codice di un errore AWS (`ClientError.response`), None se non lo è. Solo il codice, mai il
    messaggio: può contenere ARN, numero di account o parti della richiesta."""
    response: Any = getattr(error, "response", None)
    code = response.get("Error", {}).get("Code") if isinstance(response, dict) else None
    return str(code) if code else None
