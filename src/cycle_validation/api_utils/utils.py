"""Funzioni di supporto delle rotte di `app_backend.py`, come `api_utils` della v1: selettori
DR, risposta sì/no, file caricato, risultato della validazione, errori nella forma della v1.

Niente rotte qui dentro: le rotte chiamano queste funzioni, che controllano la richiesta e
costruiscono la risposta (o sollevano `ApiError` con il codice HTTP della v1)."""

from collections.abc import Sequence
from datetime import datetime
from typing import Any

from fastapi import UploadFile
from fastapi.responses import JSONResponse

from cycle_validation.api.models import ValidationOutput, ValidationResult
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
from cycle_validation.pipeline import UploadedSheet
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


async def read_upload(file: UploadFile, max_bytes: int, *, any_type: bool = False) -> bytes:
    """Il file caricato: PDF o immagine, non vuoto, entro il tetto. Si legge al massimo un byte
    oltre il tetto: un file enorme non entra mai in memoria. Con `any_type` (i cartellini) tipo e
    file vuoto non fermano la richiesta: li dice la validazione in una nota."""
    name = file.filename or ""
    if not any_type and not name.lower().endswith(UPLOAD_EXTENSIONS):
        raise ApiError(415, "Il file deve essere un PDF (.pdf) o un'immagine (.jpg, .jpeg, .png).")
    too_large = file.size is not None and file.size > max_bytes
    data = b"" if too_large else await file.read(max_bytes + 1)
    if too_large or len(data) > max_bytes:
        megabytes = max(max_bytes // (1024 * 1024), 1)
        raise ApiError(413, f"Il file supera il limite di caricamento di {megabytes} MB.")
    if not data and not any_type:
        raise ApiError(400, "Il file è vuoto.")
    return data


# MG260: i file facoltativi caricati insieme al ciclo (DT, data module, RN, RI, RDR), ogni campo
MAX_FILES = 80
MAX_FILES_MB = 300


async def read_uploads(
    files: Sequence[UploadFile] | None, kind: str, max_bytes: int
) -> tuple[UploadedSheet, ...]:
    """I file di un campo facoltativo, in memoria. Un file vuoto o di un altro tipo non ferma la
    richiesta (lo dice una nota); troppi file, o troppo pesanti in tutto, sì: 413."""
    given = files or []
    if len(given) > MAX_FILES:
        raise ApiError(413, f"Troppi file ({kind}): {len(given)}, il massimo è {MAX_FILES}.")
    found: list[UploadedSheet] = []
    total = 0
    for number, item in enumerate(given, 1):
        data = await read_upload(item, max_bytes, any_type=True)
        total += len(data)
        if total > MAX_FILES_MB * 1024 * 1024:
            raise ApiError(413, f"I file ({kind}) superano in tutto {MAX_FILES_MB} MB.")
        found.append(UploadedSheet(item.filename or f"{kind}-{number}.pdf", data))
    return tuple(found)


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


def failed(exc: Exception) -> ValidationResult:
    """Una validazione civile non riuscita, come la v1: 200 con `state: failed`, il tipo e il
    messaggio per l'utente (mai il testo di un errore imprevisto)."""
    message = public_message(exc)
    info: dict[str, Any] = {"type": type(exc).__name__, "message": message}
    return ValidationResult(state="failed", result=None, error=message, error_info=info)


def raise_for(exc: Exception) -> None:
    """Traduce gli errori previsti della libreria nei codici HTTP della v1; gli altri errori
    restano (diventano 500, o `state: failed` sul caricamento civile)."""
    if isinstance(exc, IngestError):
        raise ApiError(exc.http_status, str(exc)) from exc
    if isinstance(exc, (SelectorError, SelectionError)):
        raise ApiError(422, str(exc)) from exc
    if isinstance(exc, (KnowledgeError, SourceUnavailableError, ProfileUnavailableError)):
        raise ApiError(503, str(exc)) from exc
    if isinstance(exc, ExtractionError):
        raise ApiError(422, str(exc)) from exc
