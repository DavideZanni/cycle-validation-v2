"""Il servizio web della Cycle Validation v2 per il frontend: stesse rotte, stessi modelli e
stessa forma degli errori della v1 (`app_cycle_validation/app_backend.py`).

Avvio: `gunicorn app_backend:app` (Dockerfile) o `uvicorn app_backend:app` (PC). Il file sta
accanto al Dockerfile e a `requirements.txt`. Qui ci sono solo le rotte e l'avvio; il resto è in
`src/cycle_validation/`: le parti del servizio in `api/` e gli aiuti in `api_utils/` (come gli
altri servizi; gli elenchi sono nei loro `__init__.py`), la validazione in `pipeline.py`.

Parti del file: le rotte delle sessioni e del feedback (`_sessions_router`), l'applicazione con
le rotte di validazione e la traduzione degli errori (`create_app`), il montaggio dall'ambiente
(`build_services`, `create_app_from_env`) e `app`.

`app` si costruisce al primo uso (`__getattr__` in fondo): l'avvio legge il secret di
ambiente, valida la configurazione e scarica la conoscenza; importare il file nei test non
costruisce niente.
"""

import asyncio
import logging
import os
import sys
from collections.abc import AsyncIterator, Awaitable, Callable, Mapping, MutableMapping
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager
from datetime import UTC
from pathlib import Path as FilePath
from typing import Annotated, Any

# Come la v1: `src/` importabile anche senza installare il pacchetto (nel Docker si installano
# solo i requirements).
_SRC = FilePath(__file__).resolve().parent / "src"
if _SRC.is_dir() and str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from fastapi import APIRouter, Body, FastAPI, File, Form, Path, Query, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel, ValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

from cycle_validation.api.auth import PREFIX, IdentityMiddleware, install_sdk_auth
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
    ValidationOptions,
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
from cycle_validation.api_utils.logger import setup_logging
from cycle_validation.api_utils.utils import (
    HTTP_ERRORS,
    ApiError,
    check_session_id,
    enforce_dr_policy,
    error_response,
    failed,
    first_error,
    frames,
    identity,
    military_allowed,
    parse_yes_no,
    public_message,
    raise_for,
    read_upload,
    succeeded,
    with_job,
)
from cycle_validation.domain.report import Report
from cycle_validation.errors import ConfigError, SelectionError, SourceUnavailableError
from cycle_validation.kb.stores import S3ObjectStore
from cycle_validation.pipeline import RunRequest
from cycle_validation.selection import MILITARY_PROFILE, resolve_profile, selection_options

logger = logging.getLogger("cycle_validation.api")

DR_QUESTION = "Devi validare un ciclo DR (Departure Recommendation)?"
EJ200_START = "Ok. Carica il ciclo EJ200."
# I campi facoltativi non impostati non escono: la forma resta quella della v1.
_OUT: dict[str, Any] = {"response_model_exclude_unset": True}

SessionId = Annotated[str, Path(pattern=SESSION_ID.pattern)]
ServicesFactory = Callable[[AppConfig], ApiServices]


# --- Sessioni e feedback (civili e EJ200) -------------------------------------------------


def _parsed[M: BaseModel](model: type[M], body: Any) -> M:
    """Il body della richiesta nel suo modello; se non va, 422 con il primo errore. Solo qui:
    un `ValidationError` dentro la validazione è un errore del servizio (500), non della
    richiesta."""
    try:
        return model.model_validate(body)
    except ValidationError as exc:
        raise ApiError(422, first_error(exc.errors())) from None


def _sessions_router(
    store: SessionStore, feedback: FeedbackStore, *, ej200: bool, services: ApiServices
) -> APIRouter:
    """Le rotte delle sessioni e del feedback: le stesse per civile ed EJ200, con i percorsi e
    i modelli di ciascuno. Il proprietario è sempre l'SSO verificato, mai il body."""
    router = APIRouter()
    # rotte con `def` (non `async def`): S3 con boto3 è sincrono e FastAPI le esegue in un
    # thread, così una lettura lenta non ferma le altre richieste e le validazioni in corso
    base = "/ej200/sessions" if ej200 else "/sessions"
    model = Ej200Session if ej200 else ChatSession

    def found(request: Request, session_id: str) -> dict[str, Any]:
        """La sessione dell'utente, oppure 404."""
        session = store.get(identity(request).sso, session_id)
        if session is None:
            raise ApiError(404, "Sessione non trovata.")
        return session

    @router.post(base, response_model=OkResponse if ej200 else SessionSaved, **_OUT)
    def save_session(
        request: Request, session: Annotated[Any, Body()]
    ) -> OkResponse | SessionSaved:
        """Salva (o sovrascrive) una sessione della chat dell'utente. Civile: la risposta
        della v1."""
        data = _parsed(model, session).model_dump()
        sso = identity(request).sso
        if ej200:
            data["track"] = "ej200"
            data["owner"] = sso
        store.save(sso, data["id"], data)
        if ej200:
            return OkResponse(ok=True, id=data["id"])
        return SessionSaved(status="success", session_id=data["id"])

    @router.get(base, response_model=SessionList)
    def list_own_sessions(request: Request) -> SessionList:
        """Le sessioni EJ200 dell'utente, in `sessions`: il frontend legge
        `response.data.sessions` come per il civile (che le elenca con `{username}`, sotto)."""
        if not ej200:
            raise ApiError(404, "Percorso non trovato.")
        return SessionList(sessions=store.list(identity(request).sso))

    if not ej200:

        @router.get(f"{base}/{{username}}", response_model=SessionList)
        def list_sessions(request: Request, username: str) -> SessionList:
            """Le sessioni civili dell'utente, in `sessions` come la v1: il frontend legge
            `response.data.sessions`. `{username}` c'è per il frontend ma non sceglie il
            proprietario: conta solo l'SSO verificato."""
            return SessionList(sessions=store.list(identity(request).sso))

        @router.get(f"{base}/{{username}}/{{session_id}}", response_model=SessionOne)
        def get_civil(request: Request, username: str, session_id: SessionId) -> SessionOne:
            """Una sessione civile dell'utente, in `session` come la v1 (`{username}` come
            sopra)."""
            return SessionOne(session=found(request, session_id))

    else:

        @router.get(f"{base}/{{session_id}}", response_model=SessionOne)
        def get_ej200(request: Request, session_id: SessionId) -> SessionOne:
            """Una sessione EJ200 dell'utente, in `session`: il frontend legge
            `response.data.session`."""
            return SessionOne(session=found(request, session_id))

    @router.delete(
        f"{base}/{{session_id}}", response_model=OkResponse if ej200 else SessionDeleted, **_OUT
    )
    def delete_session(
        request: Request, session_id: SessionId, username: str | None = None
    ) -> OkResponse | SessionDeleted:
        """Cancella una sessione dell'utente. `?username=` è accettato e ignorato, come
        `{username}` sopra. Civile: la risposta della v1."""
        store.delete(identity(request).sso, session_id)
        return OkResponse(ok=True) if ej200 else SessionDeleted(status="success")

    @router.post("/ej200/feedback" if ej200 else "/feedback", response_model=OkResponse, **_OUT)
    def save_feedback(request: Request, body: Annotated[Any, Body()]) -> OkResponse:
        """Salva il voto dell'utente su una risposta. EJ200: il modello `Ej200Feedback`;
        civile: i campi della v1, con il voto `up` che diventa `positive`."""
        sso = identity(request).sso
        now = services.clock().isoformat()
        if ej200:
            record = _parsed(Ej200Feedback, body).model_dump()
            key = services.new_id()
            timestamp = str(record.get("timestamp") or now)
        else:
            if not isinstance(body, dict):
                raise ApiError(422, "Il feedback deve essere un oggetto JSON.")
            record = {
                "sessionId": body.get("sessionId"),
                "cycleId": body.get("cycleId"),
                "vote": "positive" if body.get("vote") == "up" else "negative",
                "feedbackText": body.get("feedbackText"),
                "timestamp": body.get("timestamp") or now,
                "messageId": body.get("messageId"),
            }
            key = str(body.get("messageId") or services.new_id())
            timestamp = str(record["timestamp"])
        record["sso"] = sso
        feedback.save(sso, timestamp, key, record)  # un errore di scrittura risale
        return OkResponse(ok=True)

    return router


# --- L'applicazione -----------------------------------------------------------------------


def create_app(services: ApiServices) -> FastAPI:
    """L'applicazione FastAPI con le rotte del frontend (le stesse della v1)."""

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        """All'avvio, prima delle richieste, il `warmup` (scarica la conoscenza)."""
        # le chiamate a Bedrock e le letture dei documenti passano da `asyncio.to_thread`: il
        # gruppo di thread predefinito (5-32) è piccolo per API_MAX_WORKERS validazioni con
        # fino a 12 sessioni ciascuna, e il tempo in coda conterebbe nel tempo della sessione
        loop = asyncio.get_running_loop()
        loop.set_default_executor(ThreadPoolExecutor(16 * services.config.max_workers + 8))
        if services.warmup is not None:
            await asyncio.to_thread(services.warmup)
        yield

    app = FastAPI(
        title="Cycle Validation",
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
        lifespan=lifespan,
    )
    router = APIRouter(prefix=PREFIX)
    # Tetto alle validazioni contemporanee (API_MAX_WORKERS): ognuna apre più sessioni del
    # modello. Le richieste oltre il tetto aspettano il loro turno.
    gate = asyncio.Semaphore(services.config.max_workers)

    async def validate(profile: str, request: RunRequest) -> Report:
        """Una validazione, quando c'è posto sotto il tetto."""
        async with gate:
            return await services.runner.run(profile, request)

    async def result_of(report: Report, file_name: str) -> ValidationResult:
        """Il risultato per il frontend; il costo va nelle metriche (CloudWatch è sincrono:
        in un thread, perché una rete lenta non fermi il servizio)."""
        await asyncio.to_thread(services.metrics.llm_cost, report.usage.cost_usd)
        return succeeded(report, file_name)

    def job(result: ValidationResult) -> ValidationResult:
        """Il risultato militare, con `job_id` e `finished_at`."""
        return with_job(result, services.new_id(), services.clock().astimezone(UTC))

    @router.get("/health", response_model=HealthResponse)
    async def health() -> HealthResponse:
        """Il servizio è acceso: per i controlli di salute e la prova dopo l'avvio."""
        return HealthResponse(status="ok", code=200)

    @router.get("/flow/start", response_model=FlowStartResponse)
    async def flow_start(session_id: str | None = Query(None)) -> FlowStartResponse:
        """La prima domanda della chat civile: è un ciclo DR?"""
        check_session_id(session_id)
        return FlowStartResponse(message=DR_QUESTION)

    @router.post("/conversation", response_model=DrChoiceResponse)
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

    @router.post("/upload", response_model=ValidationResult, **_OUT)
    async def upload(
        file: Annotated[UploadFile, File()],
        is_dr: Annotated[str, Form()],
        dr_serial_number: Annotated[str | None, Form()] = None,
        dr_condition: Annotated[str | None, Form()] = None,
        session_id: str | None = Query(None),
    ) -> ValidationResult:
        """Caricamento civile della v1: `is_dr` sceglie MOS o DR. Gli errori della libreria
        diventano 200 con `state: failed`, tranne quelli di `HTTP_ERRORS`."""
        check_session_id(session_id)
        data = await read_upload(file, services.config.max_upload_bytes)
        dr = parse_yes_no(is_dr)
        selectors = enforce_dr_policy(dr, dr_serial_number, dr_condition)
        run = RunRequest(pdf_bytes=data, pdf_name=file.filename or "ciclo.pdf", selectors=selectors)
        try:
            report = await validate("dr" if dr else "mos", run)
        except HTTP_ERRORS as exc:
            raise_for(exc)
            raise
        except Exception as exc:  # come la v1: 200 con state: failed
            return failed(exc, services.config.include_traceback)
        return await result_of(report, run.pdf_name)

    @router.get("/validation/options", response_model=ValidationOptions, **_OUT)
    async def validation_options(request: Request) -> ValidationOptions:
        """Le scelte iniziali per il frontend; militare solo a chi ha EJ200 nell'SSO."""
        return ValidationOptions.model_validate(
            selection_options(
                military_enabled=services.config.ej200_enabled,
                military_allowed=military_allowed(request),
            )
        )

    @router.post("/validation/upload", response_model=ValidationResult, **_OUT)
    async def validation_upload(
        request: Request,
        file: Annotated[UploadFile, File()],
        domain: Annotated[str | None, Form()] = None,
        civil_type: Annotated[str | None, Form()] = None,
        dr_serial_number: Annotated[str | None, Form()] = None,
        dr_condition: Annotated[str | None, Form()] = None,
        session_id: str | None = Query(None),
    ) -> ValidationResult:
        """Caricamento con la scelta iniziale: civile (MOS o DR) oppure militare (EJ200).
        La scelta e i selettori si controllano prima di leggere il file."""
        check_session_id(session_id)
        try:
            profile = resolve_profile(domain, civil_type)
        except SelectionError as exc:
            raise ApiError(422, str(exc)) from exc
        selectors = enforce_dr_policy(profile == "dr", dr_serial_number, dr_condition)
        military = profile == MILITARY_PROFILE
        # gli errori non previsti di un ciclo militare si nascondono come su EJ200
        request.state.military = military
        if military and not military_allowed(request):
            raise ApiError(403, "Permesso insufficiente per i cicli militari.")
        if military and not services.config.ej200_enabled:
            raise ApiError(501, "La validazione dei cicli militari è disabilitata.")
        data = await read_upload(file, services.config.max_upload_bytes)
        run = RunRequest(pdf_bytes=data, pdf_name=file.filename or "ciclo.pdf", selectors=selectors)
        try:
            report = await validate(profile, run)
        except Exception as exc:
            if military or isinstance(exc, HTTP_ERRORS):
                raise_for(exc)
                raise
            return failed(exc, services.config.include_traceback)  # come il civile della v1
        result = await result_of(report, run.pdf_name)
        return job(result) if military else result

    router.include_router(
        _sessions_router(
            SessionStore(services.store, CIVIL),
            FeedbackStore(services.store, CIVIL),
            ej200=False,
            services=services,
        )
    )

    @router.get("/ej200/flow/start", response_model=FlowStartResponse)
    async def ej200_flow_start(session_id: str | None = Query(None)) -> FlowStartResponse:
        """La prima frase della chat EJ200."""
        check_session_id(session_id)
        return FlowStartResponse(message=EJ200_START)

    @router.post("/ej200/upload", response_model=ValidationResult, **_OUT)
    async def ej200_upload(
        file: Annotated[UploadFile, File()], session_id: str | None = Query(None)
    ) -> ValidationResult:
        """Caricamento EJ200: ogni errore diventa un codice HTTP (niente `state: failed`)."""
        if not services.config.ej200_enabled:
            raise ApiError(501, "La validazione EJ200 è disabilitata.")
        check_session_id(session_id)
        data = await read_upload(file, services.config.max_upload_bytes)
        run = RunRequest(pdf_bytes=data, pdf_name=file.filename or "ciclo.pdf")
        try:
            report = await validate("ej200", run)
        except Exception as exc:
            raise_for(exc)
            raise
        return job(await result_of(report, run.pdf_name))

    router.include_router(
        _sessions_router(
            SessionStore(services.store, EJ200),
            FeedbackStore(services.store, EJ200),
            ej200=True,
            services=services,
        )
    )
    app.include_router(router)

    # Prima di autenticazione e CORS: le risposte di errore passano anche dal CORS.
    @app.middleware("http")
    async def unexpected(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        """Un errore non previsto: 500. Su EJ200 e sui cicli militari, o senza traceback, solo
        «Errore interno.»; altrimenti il tipo e le posizioni nel codice, mai i messaggi
        (`frames`). Qui e non con un exception handler: Starlette, dopo quello di
        `Exception`, rilancia l'errore e il server ne scrive il messaggio nel log, che può
        contenere testo del ciclo o dei manuali. Nel log solo il tipo."""
        try:
            return await call_next(request)
        except Exception as exc:
            logger.error("Errore interno (%s) su %s", type(exc).__name__, request.url.path)
            hidden = (
                request.url.path.startswith(f"{PREFIX}/ej200")
                or getattr(request.state, "military", False)
                or not services.config.include_traceback
            )
            if hidden:
                return error_response(500, "Errore interno.")
            return error_response(500, public_message(exc), traceback=frames(exc))

    if services.config.auth == "sdk":
        install_sdk_auth(app, services.config.frontend_url, services.auth_library)
    else:
        app.add_middleware(
            IdentityMiddleware,
            user_header=services.config.user_header,
            services_header=services.config.services_header,
        )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[services.config.frontend_url],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Ogni errore esce nella forma della v1 (`error_response`): `{"ok": false, "error": ...}`.
    @app.exception_handler(ApiError)
    async def api_error(request: Request, exc: ApiError) -> JSONResponse:
        return error_response(exc.status, exc.message)

    @app.exception_handler(SourceUnavailableError)
    async def unavailable(request: Request, exc: SourceUnavailableError) -> JSONResponse:
        return error_response(503, str(exc))

    @app.exception_handler(RequestValidationError)
    async def invalid(request: Request, exc: RequestValidationError) -> JSONResponse:
        return error_response(422, first_error(exc.errors()))

    @app.exception_handler(StarletteHTTPException)
    async def http_error(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        return error_response(exc.status_code, str(exc.detail))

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
    """Il driver di Redshift della v1, solo con `MACHINES_SOURCE=diretta`."""
    try:
        import redshift_connector
    except ImportError as exc:
        raise ConfigError(
            "MACHINES_SOURCE=diretta: serve redshift_connector. Installa con "
            "`uv sync --extra redshift` (nel Docker è nei requirements)."
        ) from exc
    return redshift_connector


def build_services(config: AppConfig, environ: Mapping[str, str] | None = None) -> ApiServices:
    """I servizi di produzione dall'ambiente, con i client boto3: S3, conoscenza pubblicata,
    EJ200, macchine attive (Redshift come la v1, Data API o file), CloudWatch. Prima valida
    tutto, poi crea i client."""
    production = load_production_config(os.environ if environ is None else environ)
    boto3 = _boto3()
    region = config.region or None
    return assemble_services(
        config,
        production,
        store=S3ObjectStore(s3_client(boto3, region), config.bucket),
        cloudwatch=(
            boto3.client("cloudwatch", region_name=region)
            if production.cloudwatch_metrics
            else None
        ),
        redshift_data=(
            boto3.client("redshift-data", region_name=region) if production.redshift else None
        ),
        secrets=(boto3.client("secretsmanager", region_name=region) if production.direct else None),
        redshift_driver=_redshift_connector() if production.direct else None,
    )


def create_app_from_env(
    environ: MutableMapping[str, str] | None = None, factory: ServicesFactory | None = None
) -> FastAPI:
    """Legge il secret di ambiente (se c'è), valida la configurazione con messaggi chiari, poi
    costruisce l'app. Come la v1 (`load_secrets("<secret di ambiente>")`): il nome del secret
    arriva da `CV_ENV_SECRET`; dopo, `SECRET_NAME` vuol dire quello che vuol dire nella v1 (il
    secret di Redshift). Senza `CV_ENV_SECRET` vale ancora il vecchio `SECRET_NAME`."""
    env: MutableMapping[str, str] = os.environ if environ is None else environ
    setup_logging(env)
    secret = (env.get("CV_ENV_SECRET") or env.get("SECRET_NAME") or "").strip()
    if secret:
        region = (env.get("REGION_NAME") or "").strip() or None
        bootstrap_environment(_boto3().client("secretsmanager", region_name=region), secret, env)
    config = load_app_config(env)
    return create_app((factory or (lambda c: build_services(c, env)))(config))


def __getattr__(name: str) -> FastAPI:
    """`app_backend:app` per Gunicorn e uvicorn: l'app si costruisce al primo uso e resta."""
    if name != "app":
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    app = create_app_from_env()
    globals()["app"] = app
    return app
