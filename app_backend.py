"""Backend della Cycle Validation: le rotte FastAPI chiamate dal frontend React.

Stessa forma degli altri backend chatbot:

- accesso con i tre middleware di `chatbot_ai_sdk.auth` (dal più esterno): CORS,
  `AuthMiddleware` (token valido, altrimenti 401), `ServiceAccessMiddleware` (`cv` o `cv_ej200`
  in permissions.json, altrimenti 403; sotto `/cycle_validation/ej200` solo `cv_ej200`);
- logger e metriche CloudWatch di `chatbot_ai_sdk`;
- sessioni e feedback su S3 con `api_utils/ec2_to_s3.py`, come `ec2_to_s3.py` degli altri;
- errori nella forma di FastAPI, `{"detail": ...}`, con gli stessi codici per civili e militari.

Le rotte sono scritte una volta sola (`router`) e montate due volte: su `/cycle_validation` per
i cicli civili e su `/cycle_validation/ej200` per quelli militari (EJ200). Civile o militare lo
decide il server dal percorso (`Track`), mai un campo mandato dal client; il permesso
`cv_ej200` lo controlla il middleware dell'SDK per ogni rotta sotto `/ej200`, anche se nuova.

    POST   /validation                          valida un ciclo
    POST   /sessions                            salva una sessione
    GET    /sessions/{username}                 le sessioni dell'utente
    GET    /sessions/{username}/{session_id}    una sessione dell'utente
    DELETE /sessions/{session_id}               cancella una sessione
    POST   /feedback                            salva un voto
    GET    /cycle_validation/health             pubblica, una sola per tutti e due

`{username}` resta nei percorsi per il frontend ma non sceglie niente: il proprietario è sempre
l'SSO verificato dal token.

Flusso di `POST /validation`:

1. il percorso dà il tipo di ciclo; per il civile `civil_type` (MOS o DR) dà il profilo della
   pipeline (`mos`, `dr`), il militare è sempre `ej200`;
2. si controllano i selettori DR e il file caricato;
3. la pipeline gira, al massimo API_MAX_WORKERS validazioni insieme;
4. il costo del modello va su CloudWatch e la risposta è `ValidationResult`.

Avvio: `gunicorn app_backend:app` (Dockerfile) o `uvicorn app_backend:app` (PC). Gunicorn e
uvicorn leggono `app` all'avvio del container: in quel momento `__getattr__` (in fondo) legge il
secret, valida la configurazione e costruisce l'app, poi la conoscenza si scarica prima della
prima richiesta. Importare il file nei test, invece, non costruisce niente.
"""

import asyncio
import os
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
from fastapi import (
    APIRouter,
    Depends,
    FastAPI,
    File,
    Form,
    HTTPException,
    Path,
    Query,
    Request,
    UploadFile,
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response

from cycle_validation.api.auth import (
    MILITARY_PREFIX,
    PREFIX,
    PUBLIC_PATHS,
    SERVICE_CIVIL,
    SERVICE_EJ200,
    is_military_path,
)
from cycle_validation.api.models import (
    SESSION_ID,
    ChatSession,
    FeedbackRequest,
    FeedbackSaved,
    HealthResponse,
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
    ApiError,
    enforce_dr_policy,
    raise_for,
    read_upload,
    succeeded,
    with_job,
)
from cycle_validation.errors import ConfigError, SelectionError, SourceUnavailableError
from cycle_validation.kb.stores import S3ObjectStore
from cycle_validation.pipeline import RunRequest
from cycle_validation.selection import CIVIL as CIVIL_DOMAIN
from cycle_validation.selection import DR, MILITARY, resolve_profile

logger = get_logger(__name__)

VALIDATION_PATHS = frozenset({f"{PREFIX}/validation", f"{MILITARY_PREFIX}/validation"})
DEFAULT_FILE_NAME = "ciclo.pdf"
INTERNAL_ERROR_DETAIL = "Errore interno."
SESSION_NOT_FOUND_DETAIL = "Sessione non trovata."
MILITARY_DISABLED_DETAIL = "La validazione dei cicli militari è disabilitata."

# CloudWatch: stesso namespace di sempre; il nome del costo resta questo, grafia compresa
# (cambiarlo crea una metrica nuova).
METRIC_NAMESPACE = "Chatbot/CV"
COST_METRIC = "llmInvokationCost"
# Thread del pool di default: ogni validazione apre più sessioni del modello in `to_thread`.
THREADS_PER_VALIDATION = 16
SPARE_THREADS = 8

SessionId = Annotated[str, Path(pattern=SESSION_ID.pattern)]
QuerySessionId = Annotated[str | None, Query(pattern=SESSION_ID.pattern)]
CurrentUser = Annotated[VerifiedUser, Depends(current_user)]
ServicesFactory = Callable[[AppConfig], ApiServices]

# Riferimenti ai task delle metriche: senza, il garbage collector può chiuderli a metà.
_metric_tasks: set[asyncio.Task[None]] = set()


@dataclass(frozen=True)
class Track:
    """Cicli civili o militari: dove stanno le chat e i feedback su S3 e quale scelta vale per
    la pipeline (`domain`). Lo decide il server dal percorso della richiesta."""

    domain: str
    sessions: SessionStore
    feedback: FeedbackStore

    @property
    def military(self) -> bool:
        """True per i cicli militari (EJ200)."""
        return self.domain == MILITARY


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


def _backend(request: Request) -> BackendState:
    """Dipendenza FastAPI: lo stato del backend."""
    backend: BackendState = request.app.state.backend
    return backend


Backend = Annotated[BackendState, Depends(_backend)]


def _track(request: Request, backend: Backend) -> Track:
    """Dipendenza FastAPI: militare sotto `/cycle_validation/ej200`, civile altrimenti. Usa lo
    stesso percorso e la stessa regola di `ServiceAccessMiddleware`."""
    return backend.military if is_military_path(request.scope["path"]) else backend.civil


CurrentTrack = Annotated[Track, Depends(_track)]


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


health_router = APIRouter(prefix=PREFIX)
# Le rotte di civili e militari: montate due volte in `create_app`, con i due prefissi.
router = APIRouter()


# --- Health -------------------------------------------------------------------------------


@health_router.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    """Il servizio è acceso (rotta pubblica, per i controlli di salute)."""
    return HealthResponse(status="ok", code=200)


# --- Validazione --------------------------------------------------------------------------


def _profile_for(track: Track, civil_type: str | None) -> str:
    """Il profilo della pipeline: `mos` o `dr` per il civile, `ej200` per il militare (che non
    accetta `civil_type`). Una scelta incompleta o incoerente è 422."""
    try:
        return resolve_profile(track.domain, civil_type)
    except SelectionError as exc:
        raise ApiError(422, str(exc)) from exc


async def _run_validation(backend: BackendState, profile: str, run: RunRequest) -> ValidationResult:
    """Esegue la pipeline e costruisce la risposta, uguale per civili e militari.

    Errori previsti (file, scelta, selettori, estrazione, conoscenza) → il loro codice HTTP con
    il messaggio per l'utente. Ogni altro errore risale e diventa 500 «Errore interno.»: nessun
    testo del ciclo esce dal servizio.
    """
    try:
        async with backend.validation_slots:
            report = await backend.services.runner.run(profile, run)
    except Exception as exc:
        raise_for(exc)
        raise
    _publish_metric(backend.cloudwatch, COST_METRIC, report.usage.cost_usd, "None")
    finished_at = backend.services.clock().astimezone(UTC)
    return with_job(succeeded(report, run.pdf_name), backend.services.new_id(), finished_at)


@router.post("/validation", response_model=ValidationResult, response_model_exclude_unset=True)
async def validate_cycle(
    backend: Backend,
    track: CurrentTrack,
    file: Annotated[UploadFile, File()],
    civil_type: Annotated[str | None, Form()] = None,
    dr_serial_number: Annotated[str | None, Form()] = None,
    dr_condition: Annotated[str | None, Form()] = None,
    session_id: QuerySessionId = None,
) -> ValidationResult:
    """Valida un ciclo. Civile: `civil_type` MOS o DR, selettori DR facoltativi (solo DR).
    Militare: solo il file. La scelta si controlla prima di leggere il file."""
    profile = _profile_for(track, civil_type)
    if track.military and not backend.services.config.ej200_enabled:
        raise HTTPException(501, MILITARY_DISABLED_DETAIL)
    selectors = enforce_dr_policy(profile == DR, dr_serial_number, dr_condition)
    data = await read_upload(file, backend.services.config.max_upload_bytes)
    run = RunRequest(
        pdf_bytes=data, pdf_name=file.filename or DEFAULT_FILE_NAME, selectors=selectors
    )
    logger.info(f"Validation started: profile={profile}, session={session_id}")
    return await _run_validation(backend, profile, run)


# --- Sessioni -----------------------------------------------------------------------------
# Rotte `def` (non `async def`): boto3 è sincrono e FastAPI le esegue in un thread.


@router.post("/sessions", response_model=SessionSaved)
def save_session(session: ChatSession, track: CurrentTrack, user: CurrentUser) -> SessionSaved:
    """Salva (o sovrascrive) una sessione dell'utente, più la copia completa che la
    cancellazione non tocca."""
    track.sessions.save(user.sso, session.id, session.model_dump())
    return SessionSaved(status="success", session_id=session.id)


@router.get("/sessions/{username}", response_model=SessionList)
def list_sessions(username: str, track: CurrentTrack, user: CurrentUser) -> SessionList:
    """Le sessioni dell'utente, dalla più recente."""
    return SessionList(sessions=track.sessions.list(user.sso))


@router.get("/sessions/{username}/{session_id}", response_model=SessionOne)
def get_session(
    username: str, session_id: SessionId, track: CurrentTrack, user: CurrentUser
) -> SessionOne:
    """Una sessione dell'utente, oppure 404."""
    session = track.sessions.get(user.sso, session_id)
    if session is None:
        raise HTTPException(404, SESSION_NOT_FOUND_DETAIL)
    return SessionOne(session=session)


@router.delete("/sessions/{session_id}", response_model=SessionDeleted)
def delete_session(
    session_id: SessionId, track: CurrentTrack, user: CurrentUser, username: str | None = None
) -> SessionDeleted:
    """Cancella una sessione dell'utente (`?username=` è accettato e ignorato)."""
    track.sessions.delete(user.sso, session_id)
    return SessionDeleted(status="success")


# --- Feedback -----------------------------------------------------------------------------


@router.post("/feedback", response_model=FeedbackSaved)
def save_feedback(
    feedback: FeedbackRequest, backend: Backend, track: CurrentTrack, user: CurrentUser
) -> FeedbackSaved:
    """Salva il voto dell'utente: un oggetto S3 per feedback (nessuna scrittura persa)."""
    feedback_id = feedback.messageId or backend.services.new_id()
    timestamp = feedback.timestamp or backend.services.clock().isoformat()
    record = {
        **feedback.model_dump(),
        "vote": "positive" if feedback.vote == "up" else "negative",
        "timestamp": timestamp,
        "sso": user.sso,
    }
    track.feedback.save(user.sso, timestamp, feedback_id, record)
    return FeedbackSaved(
        status="success", message="Feedback received and saved", feedback_id=feedback_id
    )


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
        await asyncio.to_thread(backend.services.warmup)
        logger.info("✅ Knowledge loaded")
    yield
    logger.info(f"🛑 Worker {os.getpid()} shutdown")


async def _track_validation_metrics(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    """Conteggio e durata delle validazioni su CloudWatch, come le metriche degli altri."""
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
        return JSONResponse({"detail": INTERNAL_ERROR_DETAIL}, status_code=500)


async def _known_error_response(request: Request, exc: Exception) -> Response:
    """Gli errori previsti nella forma di FastAPI (`{"detail": ...}`): `ApiError` con il suo
    codice, una sorgente non raggiungibile (S3, conoscenza) con 503."""
    if isinstance(exc, ApiError):
        return JSONResponse({"detail": exc.message}, status_code=exc.status)
    return JSONResponse({"detail": str(exc)}, status_code=503)


def _track_for(domain: str, services: ApiServices, root: str) -> Track:
    """Il `Track` con le chat e i feedback sotto `root` su S3."""
    return Track(
        domain=domain,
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
        civil=_track_for(CIVIL_DOMAIN, services, CIVIL),
        military=_track_for(MILITARY, services, EJ200),
        cloudwatch=cloudwatch,
        validation_slots=asyncio.Semaphore(services.config.max_workers),
    )

    # Starlette: l'ultimo middleware aggiunto è il più esterno. Una richiesta passa da
    # CORS → token → permessi → metriche → errori imprevisti → rotte.
    frontend = [services.config.frontend_url]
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

    app.add_exception_handler(ApiError, _known_error_response)
    app.add_exception_handler(SourceUnavailableError, _known_error_response)
    app.include_router(health_router)
    app.include_router(router, prefix=PREFIX)
    app.include_router(router, prefix=MILITARY_PREFIX)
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
            boto3.client("redshift-data", region_name=region) if production.redshift else None
        ),
        secrets=(boto3.client("secretsmanager", region_name=region) if production.direct else None),
        redshift_driver=_redshift_connector() if production.direct else None,
    )


def _cloudwatch_from_env(config: AppConfig, environ: Mapping[str, str]) -> CloudWatchWrapper | None:
    """Il `CloudWatchWrapper` dell'SDK se `ENABLE_CLOUDWATCH_METRICS=true`, come gli altri."""
    if (environ.get("ENABLE_CLOUDWATCH_METRICS") or "").strip().lower() != "true":
        return None
    client = _boto3().client("cloudwatch", region_name=config.region or None)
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
        bootstrap_environment(_boto3().client("secretsmanager", region_name=region), secret, env)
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
