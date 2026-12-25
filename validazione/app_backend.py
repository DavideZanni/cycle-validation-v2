"""Backend della Cycle Validation: le rotte FastAPI chiamate dal frontend React.

Le rotte sono quelle che il frontend usa (le stesse della v1); l'accesso, il log e le metriche
sono quelli degli altri backend chatbot:

- accesso con i tre middleware di `chatbot_ai_sdk.auth` (dal più esterno): CORS,
  `AuthMiddleware` (token valido, altrimenti 401), `ServiceAccessMiddleware` (`cv` o `cv_ej200`
  in permissions.json, altrimenti 403; sotto `/cycle_validation/ej200` solo `cv_ej200`);
- logger e metriche CloudWatch di `chatbot_ai_sdk`;
- sessioni e feedback su S3 con `api_utils/ec2_to_s3.py`, come `ec2_to_s3.py` degli altri;
- errori nella forma della v1, `{"ok": false, "error": {"code", "message"}}`.

Cicli civili, sotto `/cycle_validation`:

    GET    /flow/start                          la prima domanda: è un ciclo DR?
    POST   /conversation                        la risposta (sì/no) o i selettori DR
    POST   /upload                              valida un ciclo (`is_dr` sceglie MOS o DR)
    POST   /sessions                            salva una sessione
    GET    /sessions/{username}                 le sessioni dell'utente
    GET    /sessions/{username}/{session_id}    una sessione dell'utente
    DELETE /sessions/{session_id}               cancella una sessione
    POST   /feedback                            salva un voto
    POST   /validation                          valida un ciclo (`civil_type` MOS o DR)
    GET    /health                              pubblica

Cicli militari (EJ200), sotto `/cycle_validation/ej200`:

    GET    /flow/start                          la prima frase della chat
    POST   /upload                              valida un ciclo (`dt_files`, `dm_files`, `doc_files`: facoltativi)
    POST   /sessions                            salva una sessione
    GET    /sessions                            le sessioni dell'utente
    GET    /sessions/{session_id}               una sessione dell'utente
    GET    /sessions/{username}                 le sessioni dell'utente, come le chiede il frontend
    GET    /sessions/{username}/{session_id}    una sessione dell'utente
    DELETE /sessions/{session_id}               cancella una sessione
    POST   /feedback                            salva un voto
    POST   /validation                          valida un ciclo

`POST /validation` è la rotta unica del collega, per un frontend futuro: il tipo di ciclo lo dà
il percorso, ogni errore è un codice HTTP e la risposta ha sempre `job_id` e `finished_at`. Il
frontend di oggi usa `/upload`.

`{username}` resta nei percorsi per il frontend ma non sceglie niente: il proprietario è sempre
l'SSO verificato dal token.

Avvio: `gunicorn app_backend:app` (Dockerfile) o `uvicorn app_backend:app` (PC). Gunicorn e
uvicorn leggono `app` all'avvio del container: in quel momento `__getattr__` (in fondo) legge il
secret, valida la configurazione e costruisce l'app, poi la conoscenza si scarica prima della
prima richiesta. Importare il file nei test, invece, non costruisce niente.
"""

import asyncio
import os
import re
import sys
import time
from collections.abc import AsyncIterator, Awaitable, Callable, Mapping, MutableMapping
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import UTC
from pathlib import Path as FilePath
from typing import Annotated, Any

# `src/` importabile anche senza installare il pacchetto (nel Docker si installano solo i
# requirements).
_SRC = FilePath(__file__).resolve().parent / "src"
if _SRC.is_dir() and str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from chatbot_ai_sdk.auth import (
    AuthMiddleware,
    AuthSettings,
    IntrospectionValidator,
    S3PermissionsSource,
    ServiceAccessMiddleware,
    VerifiedUser,
    current_user,
)
from chatbot_ai_sdk.auth.middleware import TokenValidator
from chatbot_ai_sdk.auth.permissions import PermissionsSource
from chatbot_ai_sdk.logging import get_logger
from chatbot_ai_sdk.metrics import CloudWatchWrapper
from fastapi import APIRouter, Body, Depends, FastAPI, File, Form, Path, Query, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse, Response
from starlette.exceptions import HTTPException as StarletteHTTPException

from cycle_validation.api.auth import (
    MILITARY_PREFIX,
    PREFIX,
    PUBLIC_PATHS,
    SERVICE_CIVIL,
    SERVICE_EJ200,
)
from cycle_validation.api.models import (
    SESSION_ID,
    ChatSession,
    ConversationRequest,
    DrChoiceResponse,
    Ej200Feedback,
    Ej200Session,
    FlowStartResponse,
    HealthResponse,
    OkResponse,
    SessionDeleted,
    SessionList,
    SessionOne,
    SessionSaved,
    ValidationResult,
)
from cycle_validation.api.production import assemble_services, load_production_config
from cycle_validation.api.secret_loader import bootstrap_environment
from cycle_validation.api.services import ApiServices
from cycle_validation.api.settings import AppConfig, load_app_config
from cycle_validation.api_utils.ec2_to_s3 import (
    CIVIL,
    EJ200,
    FeedbackStore,
    SessionStore,
    s3_client,
)
from cycle_validation.api_utils.utils import (
    HTTP_ERRORS,
    ApiError,
    check_upload,
    check_uploads,
    enforce_dr_policy,
    error_response,
    failed,
    first_error,
    parse_yes_no,
    raise_for,
    read_upload,
    read_uploads,
    succeeded,
    with_job,
)
from cycle_validation.domain.check import CheckName, Reason
from cycle_validation.domain.report import Report
from cycle_validation.errors import ConfigError, SelectionError, SourceUnavailableError
from cycle_validation.kb.stores import S3ObjectStore
from cycle_validation.pipeline import RunRequest
from cycle_validation.selection import CIVIL as CIVIL_DOMAIN
from cycle_validation.selection import DR, MILITARY, MILITARY_PROFILE, MOS, resolve_profile
from cycle_validation.services.aws import aws_client, short_client

logger = get_logger(__name__)

VALIDATION_PATHS = frozenset(
    f"{prefix}/{route}"
    for prefix in (PREFIX, MILITARY_PREFIX)
    for route in ("upload", "validation")
)
DEFAULT_FILE_NAME = "ciclo.pdf"
DR_QUESTION = "Devi validare un ciclo DR (Departure Recommendation)?"
EJ200_START = "Ok. Carica il ciclo EJ200."
INTERNAL_ERROR_DETAIL = "Errore interno."
SESSION_NOT_FOUND_DETAIL = "Sessione non trovata."
BUSY_DETAIL = "Troppe validazioni in corso: riprova tra poco."
MILITARY_DISABLED_DETAIL = "La validazione EJ200 è disabilitata."
# I campi facoltativi non impostati non escono: la forma resta quella della v1.
_OUT: dict[str, Any] = {"response_model_exclude_unset": True}

# CloudWatch: stesso namespace di sempre; il nome del costo resta questo, grafia compresa
# (cambiarlo crea una metrica nuova).
METRIC_NAMESPACE = "Chatbot/CV"
COST_METRIC = "llmInvokationCost"
# Per gli allarmi (DOCUMENTAZIONE 13.6): solo numeri, mai codici. 1 = sì, 0 = no: la media è la
# parte di validazioni con quel guasto.
QUEUE_METRIC = "QueueWait"
TECHNICAL_ERROR_METRIC = "ValidationWithTechnicalError"
MACHINES_METRIC = "MachineRegistryUnavailable"
# Thread del pool di default: ogni validazione apre più sessioni del modello in `to_thread`.
THREADS_PER_VALIDATION = 16
SPARE_THREADS = 8
# Nel log si scrive l'attesa del turno solo da questa durata in su (secondi).
SLOT_WAIT_LOG_S = 1.0
# Le risposte da questa dimensione in su (byte) escono compresse, se il browser lo accetta.
GZIP_MIN_BYTES = 1000

SessionId = Annotated[str, Path(pattern=SESSION_ID.pattern)]
QuerySessionId = Annotated[str | None, Query(pattern=SESSION_ID.pattern)]
# L'SSO entra nelle chiavi S3 delle chat e dei feedback: solo lettere, cifre e `._@-`, non solo
# punti (code review 11-12: il controllo si era perso con i middleware della libreria).
_SSO = re.compile(r"[A-Za-z0-9._@-]+")
USER_NOT_VALID_DETAIL = "Utente non valido."


def checked_user(user: Annotated[VerifiedUser, Depends(current_user)]) -> VerifiedUser:
    """L'utente verificato dalla libreria, con un SSO che si può usare in una chiave S3."""
    sso = user.sso or ""
    if not _SSO.fullmatch(sso) or not sso.strip("."):
        raise ApiError(403, USER_NOT_VALID_DETAIL)
    return user


CurrentUser = Annotated[VerifiedUser, Depends(checked_user)]
ServicesFactory = Callable[[AppConfig], ApiServices]

# Riferimenti ai task delle metriche: senza, il garbage collector può chiuderli a metà.
_metric_tasks: set[asyncio.Task[None]] = set()


@dataclass(frozen=True)
class Track:
    """Cicli civili o militari: dove stanno le chat e i feedback su S3."""

    sessions: SessionStore
    feedback: FeedbackStore


@dataclass
class BackendState:
    """Quello che le rotte leggono da `app.state.backend`, costruito una volta in `create_app`.

    `validation_slots` limita le validazioni contemporanee: le altre aspettano il turno.
    """

    services: ApiServices
    civil: Track
    military: Track
    cloudwatch: CloudWatchWrapper | None
    validation_slots: asyncio.Semaphore
    waiting: int = 0


def _backend(request: Request) -> BackendState:
    """Dipendenza FastAPI: lo stato del backend."""
    backend: BackendState = request.app.state.backend
    return backend


Backend = Annotated[BackendState, Depends(_backend)]


def _publish_metric(
    cloudwatch: CloudWatchWrapper | None, name: str, value: float, unit: str
) -> None:
    """Invia una metrica in un thread, senza aspettarla (CloudWatch è sincrono). Spenta se
    `cloudwatch` è None; un errore di invio lo registra l'SDK, la richiesta non fallisce."""
    if cloudwatch is None:
        return
    task = asyncio.create_task(asyncio.to_thread(cloudwatch.put_metric, name, value, unit))
    _metric_tasks.add(task)
    task.add_done_callback(_metric_tasks.discard)


civil = APIRouter(prefix=PREFIX)
military = APIRouter(prefix=MILITARY_PREFIX)


# --- Health -------------------------------------------------------------------------------


@civil.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    """Il servizio è acceso (rotta pubblica, per i controlli di salute)."""
    return HealthResponse(status="ok", code=200)


# --- Validazione --------------------------------------------------------------------------


# Prepara la richiesta leggendo i file: si chiama solo quando c'è posto.
RunBuilder = Callable[[], Awaitable[RunRequest]]


async def _validate(backend: BackendState, profile: str, build: RunBuilder) -> Report:
    """Una validazione, quando c'è posto sotto il tetto (API_MAX_WORKERS). I file si leggono solo
    allora: chi aspetta il turno li ha su disco (FastAPI), non in memoria. Con la fila piena
    (API_MAX_QUEUE) 503 subito."""
    limit = backend.services.config.max_queue
    if limit is not None and backend.validation_slots.locked() and backend.waiting >= limit:
        logger.warning(f"Validation refused: {backend.waiting} already waiting")
        raise ApiError(503, BUSY_DETAIL)
    waited = time.perf_counter()
    backend.waiting += 1
    try:
        await backend.validation_slots.acquire()
    finally:
        backend.waiting -= 1
    try:
        waited = time.perf_counter() - waited
        _publish_metric(backend.cloudwatch, QUEUE_METRIC, waited, "Seconds")
        if waited >= SLOT_WAIT_LOG_S:
            logger.info(f"⏳ Validation waited {waited:.1f}s for a free slot")
        try:
            return await backend.services.runner.run(profile, await build())
        except Exception as exc:
            if _is_our_fault(exc):
                _publish_metric(backend.cloudwatch, TECHNICAL_ERROR_METRIC, 1, "None")
            raise
    finally:
        backend.validation_slots.release()


def _is_our_fault(exc: Exception) -> bool:
    """Un guasto (S3, modello, errore imprevisto) e non un file o una scelta sbagliati."""
    try:
        raise_for(exc)
        raise exc
    except ApiError as known:
        return known.status >= 500
    except Exception:
        return True


def _result(backend: BackendState, report: Report, file_name: str) -> ValidationResult:
    """Il risultato per il frontend; il costo del modello e i guasti vanno su CloudWatch."""
    failed_checks = {r.check for r in report.results if r.reason is Reason.ERRORE_TECNICO}
    machines_down = CheckName.MACHINE_TAG in failed_checks
    for name, value in (
        (COST_METRIC, report.usage.cost_usd),
        (TECHNICAL_ERROR_METRIC, float(bool(failed_checks))),
        (MACHINES_METRIC, float(machines_down)),
    ):
        _publish_metric(backend.cloudwatch, name, value, "None")
    return succeeded(report, file_name)


async def _validate_or_http(
    backend: BackendState, profile: str, build: RunBuilder, name: str, session_id: str | None
) -> ValidationResult:
    """La validazione delle rotte dove ogni errore è un codice HTTP; la risposta ha anche `job_id`
    e `finished_at`."""
    logger.info(f"Validation started: profile={profile}, session={session_id}")
    try:
        report = await _validate(backend, profile, build)
    except Exception as exc:
        raise_for(exc)
        raise
    finished_at = backend.services.clock().astimezone(UTC)
    return with_job(_result(backend, report, name), backend.services.new_id(), finished_at)


@civil.get("/flow/start", response_model=FlowStartResponse)
async def flow_start(session_id: QuerySessionId = None) -> FlowStartResponse:
    """La prima domanda della chat civile: è un ciclo DR?"""
    return FlowStartResponse(message=DR_QUESTION)


@civil.post("/conversation", response_model=DrChoiceResponse)
async def conversation(body: ConversationRequest) -> DrChoiceResponse:
    """La risposta alla domanda DR (sì/no) o i selettori DR; dice cosa caricare."""
    if body.is_yes is False:
        return DrChoiceResponse(is_dr=False, next_message="Ok. Carica il PDF del ciclo.")
    if body.has_selectors:
        enforce_dr_policy(True, body.dr_serial_number, body.dr_condition)
        return DrChoiceResponse(
            is_dr=True, next_message="Dati DR ricevuti. Carica il PDF del ciclo."
        )
    return DrChoiceResponse(
        is_dr=True,
        next_message=(
            "Ok. Carica il PDF del ciclo DR. Serial number e repair condition sono "
            "facoltativi: se mancano, il serial number si prende dalla stampa."
        ),
    )


@civil.post("/upload", response_model=ValidationResult, **_OUT)
async def upload(
    backend: Backend,
    file: Annotated[UploadFile, File()],
    is_dr: Annotated[str, Form()],
    dr_serial_number: Annotated[str | None, Form()] = None,
    dr_condition: Annotated[str | None, Form()] = None,
    session_id: QuerySessionId = None,
) -> ValidationResult:
    """Valida un ciclo civile: `is_dr` sceglie MOS o DR. Come la v1, gli errori della libreria
    diventano 200 con `state: failed`, tranne quelli di `HTTP_ERRORS` (un codice HTTP)."""
    max_bytes = backend.services.config.max_upload_bytes
    check_upload(file, max_bytes)
    dr = parse_yes_no(is_dr)
    selectors = enforce_dr_policy(dr, dr_serial_number, dr_condition)
    name = file.filename or DEFAULT_FILE_NAME

    async def build() -> RunRequest:
        data = await read_upload(file, max_bytes)
        return RunRequest(pdf_bytes=data, pdf_name=name, selectors=selectors)

    profile = DR if dr else MOS
    logger.info(f"Validation started: profile={profile}, session={session_id}")
    try:
        report = await _validate(backend, profile, build)
    except ApiError:
        raise
    except HTTP_ERRORS as exc:
        raise_for(exc)
        raise
    except Exception as exc:
        logger.warning(f"Validation failed ({type(exc).__name__}): profile={profile}")
        return failed(exc)
    return _result(backend, report, name)


@military.get("/flow/start", response_model=FlowStartResponse)
async def ej200_flow_start(session_id: QuerySessionId = None) -> FlowStartResponse:
    """La prima frase della chat EJ200."""
    return FlowStartResponse(message=EJ200_START)


@military.post("/upload", response_model=ValidationResult, **_OUT)
async def ej200_upload(
    backend: Backend,
    file: Annotated[UploadFile, File()],
    dt_files: Annotated[list[UploadFile] | None, File()] = None,
    dm_files: Annotated[list[UploadFile] | None, File()] = None,
    doc_files: Annotated[list[UploadFile] | None, File()] = None,
    session_id: QuerySessionId = None,
) -> ValidationResult:
    """Valida un ciclo EJ200: ogni errore diventa un codice HTTP (niente `state: failed`); la
    risposta ha anche `job_id` e `finished_at`. `dt_files` (facoltativo, più file): i
    cartellini operativi (DT) del ciclo, restano solo in memoria; `dm_files` (facoltativo,
    più file): i data module, contro i DT nel lavaggio e per i valori della descrizione.
    `doc_files` (facoltativo, più file): RN, RI e RDR; se ce n'è almeno uno la validazione usa solo
    quelli, non i documenti ingestionati (MG260)."""
    if not backend.services.config.ej200_enabled:
        raise ApiError(501, MILITARY_DISABLED_DETAIL)
    max_bytes = backend.services.config.max_upload_bytes
    check_upload(file, max_bytes)
    check_uploads(dt_files, "cartellino", max_bytes)
    check_uploads(dm_files, "data-module", max_bytes)
    check_uploads(doc_files, "documento", max_bytes)
    name = file.filename or DEFAULT_FILE_NAME

    async def build() -> RunRequest:
        return RunRequest(
            pdf_bytes=await read_upload(file, max_bytes),
            pdf_name=name,
            technical_sheets=await read_uploads(dt_files, "cartellino", max_bytes),
            data_modules=await read_uploads(dm_files, "data-module", max_bytes),
            documents=await read_uploads(doc_files, "documento", max_bytes),
        )

    return await _validate_or_http(backend, MILITARY_PROFILE, build, name, session_id)


async def _validation(
    backend: BackendState,
    domain: str,
    file: UploadFile,
    civil_type: str | None,
    dr_serial_number: str | None,
    dr_condition: str | None,
    session_id: str | None,
) -> ValidationResult:
    """`POST /validation`, uguale per civili e militari: la scelta e i selettori si controllano
    prima di leggere il file; ogni errore è un codice HTTP."""
    try:
        profile = resolve_profile(domain, civil_type)
    except SelectionError as exc:
        raise ApiError(422, str(exc)) from exc
    if profile == MILITARY_PROFILE and not backend.services.config.ej200_enabled:
        raise ApiError(501, MILITARY_DISABLED_DETAIL)
    selectors = enforce_dr_policy(profile == DR, dr_serial_number, dr_condition)
    max_bytes = backend.services.config.max_upload_bytes
    check_upload(file, max_bytes)
    name = file.filename or DEFAULT_FILE_NAME

    async def build() -> RunRequest:
        data = await read_upload(file, max_bytes)
        return RunRequest(pdf_bytes=data, pdf_name=name, selectors=selectors)

    return await _validate_or_http(backend, profile, build, name, session_id)


@civil.post("/validation", response_model=ValidationResult, **_OUT)
async def validate_civil(
    backend: Backend,
    file: Annotated[UploadFile, File()],
    civil_type: Annotated[str | None, Form()] = None,
    dr_serial_number: Annotated[str | None, Form()] = None,
    dr_condition: Annotated[str | None, Form()] = None,
    session_id: QuerySessionId = None,
) -> ValidationResult:
    """Valida un ciclo civile: `civil_type` MOS o DR, selettori DR facoltativi (solo DR)."""
    return await _validation(
        backend, CIVIL_DOMAIN, file, civil_type, dr_serial_number, dr_condition, session_id
    )


@military.post("/validation", response_model=ValidationResult, **_OUT)
async def validate_military(
    backend: Backend,
    file: Annotated[UploadFile, File()],
    civil_type: Annotated[str | None, Form()] = None,
    dr_serial_number: Annotated[str | None, Form()] = None,
    dr_condition: Annotated[str | None, Form()] = None,
    session_id: QuerySessionId = None,
) -> ValidationResult:
    """Valida un ciclo militare (EJ200): solo il file; `civil_type` e i selettori DR sono 422."""
    return await _validation(
        backend, MILITARY, file, civil_type, dr_serial_number, dr_condition, session_id
    )


# --- Sessioni -----------------------------------------------------------------------------
# Rotte `def` (non `async def`): boto3 è sincrono e FastAPI le esegue in un thread.


def _found(track: Track, user: VerifiedUser, session_id: str) -> dict[str, Any]:
    """La sessione dell'utente, oppure 404."""
    session = track.sessions.get(user.sso, session_id)
    if session is None:
        raise ApiError(404, SESSION_NOT_FOUND_DETAIL)
    return session


def _now(backend: BackendState) -> str:
    return backend.services.clock().isoformat()


def _save(
    track: Track, name: str, user: VerifiedUser, session_id: str, data: dict[str, Any]
) -> None:
    """Salva la chat e lo scrive nel log (MG216): il frontend non dice se non riesce. Mai il
    contenuto né l'utente."""
    size = track.sessions.save(user.sso, session_id, data)
    logger.info(
        f"Chat saved: {name}, session={session_id}, messages={len(data['messages'])}, "
        f"{size / 1024:.0f} KB"
    )


def _listed(track: Track, name: str, user: VerifiedUser) -> SessionList:
    """Le chat dell'utente, con quante sono nel log (MG216)."""
    sessions = track.sessions.list(user.sso)
    logger.info(f"Chats listed: {name}, {len(sessions)}")
    return SessionList(sessions=sessions)


@civil.post("/sessions", response_model=SessionSaved)
def save_session(session: ChatSession, backend: Backend, user: CurrentUser) -> SessionSaved:
    """Salva (o sovrascrive) una sessione civile dell'utente, più la copia completa che la
    cancellazione non tocca."""
    _save(backend.civil, "cv", user, session.id, session.to_save(_now(backend)))
    return SessionSaved(status="success", session_id=session.id)


@civil.get("/sessions/{username}", response_model=SessionList)
def list_sessions(username: str, backend: Backend, user: CurrentUser) -> SessionList:
    """Le sessioni civili dell'utente, dalla più recente."""
    return _listed(backend.civil, "cv", user)


@civil.get("/sessions/{username}/{session_id}", response_model=SessionOne)
def get_session(
    username: str, session_id: SessionId, backend: Backend, user: CurrentUser
) -> SessionOne:
    """Una sessione civile dell'utente, oppure 404."""
    return SessionOne(session=_found(backend.civil, user, session_id))


@civil.delete("/sessions/{session_id}", response_model=SessionDeleted)
def delete_session(
    session_id: SessionId, backend: Backend, user: CurrentUser, username: str | None = None
) -> SessionDeleted:
    """Cancella una sessione civile dell'utente (`?username=` è accettato e ignorato)."""
    backend.civil.sessions.delete(user.sso, session_id)
    return SessionDeleted(status="success")


@military.post("/sessions", response_model=OkResponse, **_OUT)
def ej200_save_session(session: Ej200Session, backend: Backend, user: CurrentUser) -> OkResponse:
    """Salva (o sovrascrive) una sessione EJ200 dell'utente; `track` e `owner` li mette il
    server."""
    data = {**session.to_save(_now(backend)), "track": "ej200", "owner": user.sso}
    _save(backend.military, "cv_ej200", user, session.id, data)
    return OkResponse(ok=True, id=session.id)


@military.get("/sessions", response_model=SessionList)
def ej200_list_sessions(backend: Backend, user: CurrentUser) -> SessionList:
    """Le sessioni EJ200 dell'utente, dalla più recente."""
    listed = _listed(backend.military, "cv_ej200", user)
    for session in listed.sessions:
        # le chat salvate prima di MG216 senza `useCase` hanno "ej200", che il frontend non mostra
        if session.get("useCase") in (None, "", "ej200"):
            session["useCase"] = "cv_ej200"
    return listed


@military.get("/sessions/{session_id}", response_model=SessionList | SessionOne)
def ej200_get_session(
    session_id: SessionId, backend: Backend, user: CurrentUser
) -> SessionList | SessionOne:
    """Una sessione EJ200 dell'utente, oppure 404. MG218: il frontend chiede l'elenco come nel
    civile, `/sessions/{username}`: con l'utente al posto dell'id (gli id delle chat sono UUID,
    mai solo cifre) risponde l'elenco. Sono sempre e solo le chat dell'utente verificato."""
    if session_id.isdigit() or session_id.casefold() == user.sso.casefold():
        return ej200_list_sessions(backend, user)
    return SessionOne(session=_found(backend.military, user, session_id))


@military.get("/sessions/{username}/{session_id}", response_model=SessionOne)
def ej200_get_user_session(
    username: str, session_id: SessionId, backend: Backend, user: CurrentUser
) -> SessionOne:
    """Come sopra, con l'utente nel percorso come nel civile (ricevuto e ignorato)."""
    return SessionOne(session=_found(backend.military, user, session_id))


@military.delete("/sessions/{session_id}", response_model=OkResponse, **_OUT)
def ej200_delete_session(
    session_id: SessionId, backend: Backend, user: CurrentUser, username: str | None = None
) -> OkResponse:
    """Cancella una sessione EJ200 dell'utente (`?username=` è accettato e ignorato)."""
    backend.military.sessions.delete(user.sso, session_id)
    return OkResponse(ok=True)


# --- Feedback -----------------------------------------------------------------------------


@civil.post("/feedback", response_model=OkResponse, **_OUT)
def save_feedback(body: Annotated[Any, Body()], backend: Backend, user: CurrentUser) -> OkResponse:
    """Salva il voto civile: i campi della v1, con `up` che diventa `positive`. Un oggetto S3
    per feedback (nessuna scrittura persa)."""
    if not isinstance(body, dict):
        raise ApiError(422, "Il feedback deve essere un oggetto JSON.")
    timestamp = str(body.get("timestamp") or backend.services.clock().isoformat())
    record = {
        "sessionId": body.get("sessionId"),
        "cycleId": body.get("cycleId"),
        "vote": "positive" if body.get("vote") == "up" else "negative",
        "feedbackText": body.get("feedbackText"),
        "timestamp": timestamp,
        "messageId": body.get("messageId"),
        "sso": user.sso,
    }
    key = str(body.get("messageId") or backend.services.new_id())
    backend.civil.feedback.save(user.sso, timestamp, key, record)
    return OkResponse(ok=True)


@military.post("/feedback", response_model=OkResponse, **_OUT)
def ej200_save_feedback(feedback: Ej200Feedback, backend: Backend, user: CurrentUser) -> OkResponse:
    """Salva il voto EJ200 dell'utente."""
    record = {**feedback.model_dump(), "sso": user.sso}
    timestamp = str(record.get("timestamp") or backend.services.clock().isoformat())
    backend.military.feedback.save(user.sso, timestamp, backend.services.new_id(), record)
    return OkResponse(ok=True)


# --- Applicazione -------------------------------------------------------------------------


@asynccontextmanager
async def _lifespan(app: FastAPI) -> AsyncIterator[None]:
    """All'avvio, prima delle richieste: pool di thread grande abbastanza e conoscenza scaricata
    (`warmup`); se la conoscenza non si legge, il servizio non parte."""
    backend: BackendState = app.state.backend
    logger.info(f"🚀 Worker {os.getpid()} started")
    # Il client S3 nasce in `build_services`, prima dell'app: qui è già pronto.
    logger.info("✅ S3 client initialized")
    if backend.cloudwatch is not None:
        logger.info("✅ Backend resources initialized: CloudWatch")
    # Bedrock e la lettura dei PDF passano da `asyncio.to_thread`: il pool di default (5-32)
    # è piccolo per API_MAX_WORKERS validazioni con più sessioni del modello ciascuna.
    max_workers = backend.services.config.max_workers
    threads = THREADS_PER_VALIDATION * max_workers + SPARE_THREADS
    asyncio.get_running_loop().set_default_executor(ThreadPoolExecutor(threads))
    logger.info(f"✅ Thread pool ready: {threads} threads for {max_workers} validations")
    if backend.services.warmup is not None:
        logger.info("🔄 Loading knowledge...")
        started = time.perf_counter()
        await asyncio.to_thread(backend.services.warmup)
        logger.info(f"✅ Knowledge loaded in {time.perf_counter() - started:.1f}s")
    yield
    logger.info(f"🛑 Worker {os.getpid()} shutdown")


async def _track_validation_metrics(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    """Conteggio e durata delle validazioni (`VALIDATION_PATHS`) su CloudWatch, come le metriche
    degli altri backend."""
    if request.url.path not in VALIDATION_PATHS:
        return await call_next(request)
    cloudwatch = _backend(request).cloudwatch
    _publish_metric(cloudwatch, "ConversationRequestCount", 1, "Count")
    started = time.perf_counter()
    response = await call_next(request)
    _publish_metric(cloudwatch, "RequestDuration", time.perf_counter() - started, "Seconds")
    return response


async def _hide_unexpected_errors(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    """Un errore imprevisto diventa 500 «Errore interno.» con le intestazioni CORS (sta dentro
    CORS). Nel log solo il tipo: il messaggio può contenere testo del ciclo o dei manuali."""
    try:
        return await call_next(request)
    except Exception as exc:
        logger.error(f"Unexpected error ({type(exc).__name__}) on {request.url.path}")
        return error_response(500, INTERNAL_ERROR_DETAIL)


def _log_refused_session(request: Request, exc: Exception) -> None:
    """MG216: una chat rifiutata lascia una riga nel log, con il motivo e i nomi dei campi: il
    frontend non mostra niente. Mai il percorso, che può avere il nome dell'utente."""
    if "/sessions" not in request.url.path:
        return
    track = "cv_ej200" if request.url.path.startswith(MILITARY_PREFIX) else "cv"
    why = type(exc).__name__
    if isinstance(exc, RequestValidationError):
        why = "campi " + ", ".join(
            dict.fromkeys(str(error["loc"][1]) for error in exc.errors() if len(error["loc"]) > 1)
        )
    elif isinstance(exc, ApiError):
        why = str(exc.status)
    elif isinstance(exc, StarletteHTTPException):
        why = str(exc.status_code)
    logger.warning(f"Chat request refused: {track}, {request.method}, {why}")


async def _known_error_response(request: Request, exc: Exception) -> JSONResponse:
    """Gli errori previsti nella forma della v1 (`{"ok": false, "error": ...}`): `ApiError` con
    il suo codice, una sorgente non raggiungibile (S3, conoscenza) con 503, una richiesta
    sbagliata con 422 e il primo errore, un percorso o un metodo sbagliato con il suo codice."""
    _log_refused_session(request, exc)
    if isinstance(exc, ApiError):
        return error_response(exc.status, exc.message)
    if isinstance(exc, SourceUnavailableError):
        return error_response(503, str(exc))
    if isinstance(exc, RequestValidationError):
        return error_response(422, first_error(exc.errors()))
    assert isinstance(exc, StarletteHTTPException)
    return error_response(exc.status_code, str(exc.detail))


def _track_for(services: ApiServices, root: str) -> Track:
    """Il `Track` con le chat e i feedback sotto `root` su S3."""
    return Track(
        sessions=SessionStore(services.store, root),
        feedback=FeedbackStore(services.store, root),
    )


def create_app(
    services: ApiServices,
    *,
    token_validator: TokenValidator | None = None,
    permissions: PermissionsSource | None = None,
    cloudwatch: CloudWatchWrapper | None = None,
) -> FastAPI:
    """L'applicazione FastAPI con i middleware di accesso e le rotte.

    Args:
        services: configurazione, archivio S3 e pipeline (vedi `build_services`).
        token_validator: controllo del token; di default `IntrospectionValidator` (AUTH_*).
        permissions: permissions.json; di default `S3PermissionsSource` (AUTH_PERMISSIONS_*).
        cloudwatch: metriche; None = spente.
    """
    permissions = permissions or S3PermissionsSource.from_env()
    token_validator = token_validator or IntrospectionValidator(AuthSettings.from_env())
    app = FastAPI(
        title="Cycle Validation",
        lifespan=_lifespan,
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )
    app.state.backend = BackendState(
        services=services,
        civil=_track_for(services, CIVIL),
        military=_track_for(services, EJ200),
        cloudwatch=cloudwatch,
        validation_slots=asyncio.Semaphore(services.config.max_workers),
    )

    # Starlette: l'ultimo middleware aggiunto è il più esterno. Una richiesta passa da
    # CORS → token → permessi → metriche → errori imprevisti → compressione → rotte.
    frontend = [services.config.frontend_url]
    # Le risposte JSON grandi (i risultati con tutti i controlli) viaggiano compresse.
    app.add_middleware(GZipMiddleware, minimum_size=GZIP_MIN_BYTES)
    app.middleware("http")(_hide_unexpected_errors)
    app.middleware("http")(_track_validation_metrics)
    app.add_middleware(
        ServiceAccessMiddleware,
        service_keys={SERVICE_CIVIL, SERVICE_EJ200},
        path_service_keys={MILITARY_PREFIX: {SERVICE_EJ200}},
        permissions=permissions,
    )
    app.add_middleware(
        AuthMiddleware,
        validator=token_validator,
        public_paths=set(PUBLIC_PATHS),
        allowed_origins=frontend,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=frontend,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    for error in (ApiError, SourceUnavailableError, RequestValidationError, StarletteHTTPException):
        app.add_exception_handler(error, _known_error_response)
    app.include_router(civil)
    app.include_router(military)
    return app


# --- Montaggio dall'ambiente --------------------------------------------------------------


def _boto3() -> Any:
    """boto3, importato solo qui: i test e i comandi senza AWS non ne hanno bisogno."""
    try:
        import boto3
    except ImportError as exc:
        raise ConfigError(
            "boto3 non è installato: serve per S3. Installa con `uv sync --extra aws` "
            "(nel Docker è nei requirements)."
        ) from exc
    return boto3


def _redshift_connector() -> Any:
    """Il driver di Redshift, solo con `MACHINES_SOURCE=diretta`."""
    try:
        import redshift_connector
    except ImportError as exc:
        raise ConfigError(
            "MACHINES_SOURCE=diretta: serve redshift_connector. Installa con "
            "`uv sync --extra redshift` (nel Docker è nei requirements)."
        ) from exc
    return redshift_connector


def build_services(config: AppConfig, environ: Mapping[str, str] | None = None) -> ApiServices:
    """I servizi di produzione con i client boto3: S3, conoscenza pubblicata, EJ200, macchine
    attive (Redshift o file). Prima valida tutto, poi crea i client."""
    production = load_production_config(os.environ if environ is None else environ)
    boto3 = _boto3()
    region = config.region or None
    return assemble_services(
        config,
        production,
        store=S3ObjectStore(s3_client(boto3, region), config.bucket),
        redshift_data=(
            short_client(boto3, "redshift-data", region) if production.redshift else None
        ),
        secrets=aws_client(boto3, "secretsmanager", region) if production.direct else None,
        redshift_driver=_redshift_connector() if production.direct else None,
    )


def _cloudwatch_from_env(config: AppConfig, environ: Mapping[str, str]) -> CloudWatchWrapper | None:
    """Il `CloudWatchWrapper` dell'SDK se `ENABLE_CLOUDWATCH_METRICS=true`, come gli altri."""
    if (environ.get("ENABLE_CLOUDWATCH_METRICS") or "").strip().lower() != "true":
        return None
    client = short_client(_boto3(), "cloudwatch", config.region or None)
    return CloudWatchWrapper(client, default_namespace=METRIC_NAMESPACE)


def create_app_from_env(
    environ: MutableMapping[str, str] | None = None, factory: ServicesFactory | None = None
) -> FastAPI:
    """Legge il secret di ambiente (`CV_ENV_SECRET`, altrimenti `SECRET_NAME`), valida la
    configurazione con messaggi chiari, poi costruisce i servizi e l'app."""
    env: MutableMapping[str, str] = os.environ if environ is None else environ
    secret = (env.get("CV_ENV_SECRET") or env.get("SECRET_NAME") or "").strip()
    if secret:
        region = (env.get("REGION_NAME") or "").strip() or None
        bootstrap_environment(aws_client(_boto3(), "secretsmanager", region), secret, env)
    config = load_app_config(env)
    services = (factory or (lambda c: build_services(c, env)))(config)
    return create_app(services, cloudwatch=_cloudwatch_from_env(config, env))


def __getattr__(name: str) -> FastAPI:
    """`app_backend:app` per Gunicorn e uvicorn, che lo leggono all'avvio del container: l'app
    si costruisce allora, una volta, e resta."""
    if name != "app":
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    app = create_app_from_env()
    globals()["app"] = app
    return app
