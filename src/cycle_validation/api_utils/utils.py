"""Funzioni di supporto delle rotte di `app_backend.py`, come `api_utils` della v1: selettori
DR, file caricato, risultato della validazione, codici HTTP degli errori previsti.

Niente rotte qui dentro: le rotte chiamano queste funzioni, che controllano la richiesta e
costruiscono la risposta (o sollevano `ApiError` con il codice HTTP della v1)."""

from datetime import datetime
from typing import Any

from fastapi import UploadFile

from cycle_validation.api.models import ValidationOutput, ValidationResult
from cycle_validation.domain.report import Report
from cycle_validation.errors import (
    ExtractionError,
    IngestError,
    KnowledgeError,
    ProfileUnavailableError,
    SelectionError,
    SourceUnavailableError,
)
from cycle_validation.report.legacy_payload import build_legacy_payload
from cycle_validation.resolve.dr import DrSelectors, SelectorError, parse_selectors

UPLOAD_EXTENSIONS = (".pdf", ".jpg", ".jpeg", ".png")


class ApiError(Exception):
    """Un errore con il suo codice HTTP e un messaggio per il frontend."""

    def __init__(self, status: int, message: str) -> None:
        super().__init__(message)
        self.status = status
        self.message = message


def enforce_dr_policy(
    is_dr: bool, serial_number: str | None, conditions: Any
) -> DrSelectors | None:
    """I selettori DR (serial number e repair condition, facoltativi), oppure 422 con il
    motivo. Per un ciclo non DR devono mancare."""
    try:
        return parse_selectors(is_dr=is_dr, serial_number=serial_number, conditions=conditions)
    except SelectorError as exc:
        raise ApiError(422, str(exc)) from exc


async def read_upload(file: UploadFile, max_bytes: int) -> bytes:
    """Il file caricato: PDF o immagine, non vuoto, entro il tetto. Si legge al massimo un byte
    oltre il tetto: un file enorme non entra mai in memoria."""
    name = file.filename or ""
    if not name.lower().endswith(UPLOAD_EXTENSIONS):
        raise ApiError(415, "Il file deve essere un PDF (.pdf) o un'immagine (.jpg, .jpeg, .png).")
    too_large = file.size is not None and file.size > max_bytes
    data = b"" if too_large else await file.read(max_bytes + 1)
    if too_large or len(data) > max_bytes:
        megabytes = max(max_bytes // (1024 * 1024), 1)
        raise ApiError(413, f"Il file supera il limite di caricamento di {megabytes} MB.")
    if not data:
        raise ApiError(400, "Il file è vuoto.")
    return data


def succeeded(report: Report, file_name: str) -> ValidationResult:
    """Il risultato di una validazione riuscita, con il JSON della v1 per il frontend."""
    return ValidationResult(
        state="succeeded",
        result=ValidationOutput(
            file_name=file_name, payload=build_legacy_payload(report), error=None
        ),
        error=None,
        error_info=None,
    )


def with_job(result: ValidationResult, job_id: str, finished_at: datetime) -> ValidationResult:
    """Ogni risultato porta anche un identificativo e l'ora di fine."""
    return result.model_copy(
        update={"job_id": job_id, "finished_at": finished_at.isoformat()},
    )


def raise_for(exc: Exception) -> None:
    """Traduce gli errori previsti della libreria nei loro codici HTTP, uguali per civili e
    militari; gli altri errori restano (diventano 500)."""
    if isinstance(exc, IngestError):
        raise ApiError(exc.http_status, str(exc)) from exc
    if isinstance(exc, (SelectorError, SelectionError)):
        raise ApiError(422, str(exc)) from exc
    if isinstance(exc, (KnowledgeError, SourceUnavailableError, ProfileUnavailableError)):
        raise ApiError(503, str(exc)) from exc
    if isinstance(exc, ExtractionError):
        raise ApiError(422, str(exc)) from exc
