"""Funzioni di supporto delle rotte di `app_backend.py`, come `api_utils` della v1: selettori
DR, risposta sì/no, file caricato, risultato della validazione, errori e traceback.

Niente rotte qui dentro: le rotte chiamano queste funzioni, che controllano la richiesta e
costruiscono la risposta (o sollevano `ApiError` con il codice HTTP della v1)."""

import traceback
from collections.abc import Sequence
from datetime import datetime
from typing import Any

from fastapi import Request, UploadFile
from fastapi.responses import JSONResponse

from cycle_validation.api.auth import valid_user
from cycle_validation.api.models import SESSION_ID, ValidationOutput, ValidationResult
from cycle_validation.domain.report import Report
from cycle_validation.errors import (
    CycleValidationError,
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
# Errori che la v1 traduce in un codice HTTP anche sulle rotte civili; gli altri lì diventano
# 200 con `state: failed`.
HTTP_ERRORS = (IngestError, SelectorError, KnowledgeError, ProfileUnavailableError)


class ApiError(Exception):
    """Un errore con il suo codice HTTP e un messaggio per il frontend."""

    def __init__(self, status: int, message: str) -> None:
        super().__init__(message)
        self.status = status
        self.message = message


def error_response(status: int, message: str, **extra: Any) -> JSONResponse:
    """La forma degli errori della v1: `{"ok": false, "error": {"code", "message", ...}}`."""
    return JSONResponse(
        {"ok": False, "error": {"code": status, "message": message, **extra}}, status
    )


def first_error(errors: Sequence[Any]) -> str:
    """Il primo errore di validazione della richiesta, come testo: dove e perché."""
    first = errors[0] if errors else {}
    where = ".".join(str(part) for part in first.get("loc", ()))
    return f"Richiesta non valida ({where}): {first.get('msg', '')}".strip()


def sso(request: Request) -> str:
    """L'utente verificato dalla libreria di accesso (`current_user`, messo in `create_app`).
    403 se non può stare in un percorso S3: finisce in quello delle sessioni e dei feedback."""
    user = str(getattr(request.app.state.current_user(request), "sso", "") or "").strip()
    if not valid_user(user):
        raise ApiError(403, "Utente non valido.")
    return user


def check_session_id(value: str | None) -> None:
    """Lo stesso vincolo delle sessioni: l'id finisce nel percorso S3."""
    if value is not None and not SESSION_ID.match(value):
        raise ApiError(422, "session_id non valido: ammessi lettere, cifre, - e _ (1-128).")


def enforce_dr_policy(
    is_dr: bool, serial_number: str | None, conditions: Any
) -> DrSelectors | None:
    """I selettori DR (serial number e repair condition, facoltativi), oppure 422 con il
    motivo. Per un ciclo non DR devono mancare."""
    try:
        return parse_selectors(is_dr=is_dr, serial_number=serial_number, conditions=conditions)
    except SelectorError as exc:
        raise ApiError(422, str(exc)) from exc


def parse_yes_no(value: str) -> bool:
    """`is_dr` del modulo di caricamento: true/false, sì/no, 1/0."""
    lowered = value.strip().casefold()
    if lowered in ("true", "1", "yes", "sì", "si"):
        return True
    if lowered in ("false", "0", "no"):
        return False
    raise ApiError(422, "is_dr deve essere true o false.")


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
    """Le risposte militari portano anche un identificativo e l'ora di fine."""
    return result.model_copy(
        update={"job_id": job_id, "finished_at": finished_at.isoformat()},
    )


def public_message(exc: BaseException) -> str:
    """Il messaggio degli errori previsti è scritto per chi usa lo strumento. Quello di ogni
    altra eccezione può riportare il valore che l'ha causata (testo del ciclo, di un manuale,
    di una sessione): al client va solo il tipo."""
    if isinstance(exc, CycleValidationError):
        return str(exc)
    return f"Errore interno ({type(exc).__name__})."


def frames(exc: BaseException) -> str:
    """La catena delle eccezioni come tipo e posizioni nel codice: né i messaggi né le righe di
    sorgente, che possono contenere dati."""
    lines: list[str] = []
    seen: set[int] = set()
    current: BaseException | None = exc
    while current is not None and id(current) not in seen:
        seen.add(id(current))
        lines.append(type(current).__name__)
        for frame in traceback.extract_tb(current.__traceback__):
            lines.append(f"  {frame.filename}:{frame.lineno} in {frame.name}")
        current = current.__cause__ or current.__context__
    return "\n".join(lines)


def failed(exc: Exception, include_traceback: bool) -> ValidationResult:
    """Una validazione non riuscita, come la v1: 200 con `state: failed`."""
    message = public_message(exc)
    info: dict[str, Any] = {"type": type(exc).__name__, "message": message}
    if include_traceback:
        info["traceback"] = frames(exc)
    return ValidationResult(state="failed", result=None, error=message, error_info=info)


def raise_for(exc: Exception) -> None:
    """Traduce gli errori della libreria nei codici HTTP della v1 (gli altri restano)."""
    if isinstance(exc, IngestError):
        raise ApiError(exc.http_status, str(exc)) from exc
    if isinstance(exc, (SelectorError, SelectionError)):
        raise ApiError(422, str(exc)) from exc
    if isinstance(exc, (KnowledgeError, SourceUnavailableError, ProfileUnavailableError)):
        raise ApiError(503, str(exc)) from exc
    if isinstance(exc, ExtractionError):
        raise ApiError(422, str(exc)) from exc
