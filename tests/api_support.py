"""Servizi API di test: autenticazione statica, store in memoria, pipeline con sessione finta."""

import json
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from ej200_fixtures import judge, make_kb, pvrm320_pages
from fakes import ScriptedSession
from fastapi.testclient import TestClient
from pdf_factory import build_pdf
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response
from support import example_cycle, make_deps, scripted_judge

from app_backend import create_app
from cycle_validation.api.runner import PipelineRunner
from cycle_validation.api.services import ApiServices
from cycle_validation.api.settings import AppConfig
from cycle_validation.extract.pvrm320 import Pvrm320LayoutExtractor
from cycle_validation.kb.stores import InMemoryObjectStore
from cycle_validation.pipeline import Dependencies
from cycle_validation.services.machines import StaticMachineRegistry

CONTRACT = Path(__file__).parent / "contract"
# token -> (sso, servizi in permissions.json); i test possono aggiungerne
TOKENS: dict[str, tuple[str, frozenset[str]]] = {
    "civile": ("sso-civile", frozenset({"cv"})),
    "ej200": ("sso-ej", frozenset({"cv", "cv_ej200"})),  # chi ha EJ200 ha anche `cv`
    "solo-ej200": ("sso-solo-ej", frozenset({"cv_ej200"})),  # oggi non esiste
    "tutto": ("sso-all", frozenset({"all"})),
    "altro": ("sso-altro", frozenset({"altro"})),
}
CALLS: dict[str, Any] = {}


# --- La libreria di accesso, finta, con lo stesso comportamento visto nella v1 (risposte C17,
# C19, C21): 401 senza token valido, 403 senza il servizio, `current_user(request).sso`.


@dataclass(frozen=True)
class VerifiedUser:
    sso: str


class AuthMiddleware(BaseHTTPMiddleware):
    def __init__(
        self, app: Any, validator: Any, public_paths: set[str], allowed_origins: list[str]
    ) -> None:
        super().__init__(app)
        CALLS["auth"] = {"public": public_paths, "origins": allowed_origins}
        self.public = public_paths

    async def dispatch(
        self, request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        if request.method == "OPTIONS" or request.url.path in self.public:
            return await call_next(request)
        token = request.headers.get("Authorization", "").removeprefix("Bearer ")
        if token not in TOKENS:
            return JSONResponse({"detail": "token"}, 401)
        request.state.user = VerifiedUser(TOKENS[token][0])
        request.state.services = TOKENS[token][1]
        return await call_next(request)


class ServiceAccessMiddleware(BaseHTTPMiddleware):
    def __init__(
        self,
        app: Any,
        service_keys: set[str],
        permissions: Any,
        path_service_keys: dict[str, set[str]] | None = None,
    ) -> None:
        super().__init__(app)
        CALLS["access"] = {"keys": service_keys, "paths": path_service_keys}
        self.keys, self.paths = service_keys, path_service_keys or {}

    async def dispatch(
        self, request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        granted = getattr(request.state, "services", None)
        if granted is None:
            return await call_next(request)
        needed = next(
            (keys for path, keys in self.paths.items() if request.url.path.startswith(path)),
            self.keys,
        )
        if not granted & (needed | {"all"}):
            return JSONResponse({"detail": "permesso"}, 403)
        return await call_next(request)


def current_user(request: Request) -> VerifiedUser:
    user: VerifiedUser = request.state.user
    return user


LIBRARY = SimpleNamespace(
    AuthMiddleware=AuthMiddleware,
    ServiceAccessMiddleware=ServiceAccessMiddleware,
    IntrospectionValidator=lambda settings: object(),
    AuthSettings=SimpleNamespace(from_env=lambda: object()),
    S3PermissionsSource=SimpleNamespace(from_env=lambda: object()),
    current_user=current_user,
)


class RecordingMetrics:
    def __init__(self) -> None:
        self.costs: list[float] = []

    def llm_cost(self, usd: float) -> None:
        self.costs.append(usd)


class FailingStore(InMemoryObjectStore):
    def put_bytes(self, key: str, data: bytes) -> None:
        from cycle_validation.errors import SourceUnavailableError

        raise SourceUnavailableError("scrittura non riuscita")


def config(**changes: Any) -> AppConfig:
    base = AppConfig(bucket="b", region="eu-south-1", frontend_url="https://frontend.example")
    return AppConfig(**{**base.__dict__, **changes})


def civil_deps(profile: str, tmp_path: Path, script: Any = scripted_judge) -> Dependencies:
    return make_deps(profile, script=script)[0]


def ej200_deps(tmp_path: Path) -> Dependencies:
    deps, _ = make_deps("ej200", script=judge)
    kb, _ = make_kb(tmp_path / "work")
    return Dependencies(
        **{
            **deps.__dict__,
            "kb": kb,
            "machines": StaticMachineRegistry(["TM-1001", "TM-2002"]),
            "extractor": Pvrm320LayoutExtractor(),
        }
    )


class Env:
    def __init__(self, tmp_path: Path, **changes: Any) -> None:
        self.store = changes.pop("store", InMemoryObjectStore())
        self.metrics = RecordingMetrics()
        self.session = ScriptedSession(scripted_judge)
        runner_override = changes.pop("runner", None)
        warmup = changes.pop("warmup", None)
        auth_library = changes.pop("auth_library", LIBRARY)
        self.deps_for = lambda profile: (
            ej200_deps(tmp_path) if profile == "ej200" else civil_deps(profile, tmp_path)
        )
        self.services = ApiServices(
            config=config(**changes),
            store=self.store,
            runner=runner_override or PipelineRunner(self.deps_for),
            metrics=self.metrics,
            clock=lambda: datetime(2026, 11, 13, 12, 0, tzinfo=UTC),
            new_id=iter(f"id{n}" for n in range(1000)).__next__,
            warmup=warmup,
            auth_library=auth_library,
        )
        self.client = TestClient(create_app(self.services), raise_server_exceptions=False)

    def auth(self, who: str = "tutto") -> dict[str, str]:
        """Il token dell'utente: la libreria finta lo legge da `Authorization`."""
        return {"Authorization": f"Bearer {who}"}


def civil_pdf() -> bytes:
    from pdf_factory import synthetic_cycle_pdf

    return synthetic_cycle_pdf(example_cycle())


def ej200_pdf() -> bytes:
    return build_pdf(pvrm320_pages())


def recorded(name: str) -> Any:
    return json.loads((CONTRACT / name).read_text(encoding="utf-8"))


def same_shape(actual: Any, expected: Any, path: str = "$") -> list[str]:
    """Differenze di forma: chiavi mancanti o tipi diversi. I valori non contano."""
    problems: list[str] = []
    if isinstance(expected, dict):
        if not isinstance(actual, dict):
            return [f"{path}: atteso oggetto"]
        for key, value in expected.items():
            if key not in actual:
                problems.append(f"{path}.{key}: chiave mancante")
            else:
                problems += same_shape(actual[key], value, f"{path}.{key}")
    elif isinstance(expected, list):
        if not isinstance(actual, list):
            return [f"{path}: attesa lista"]
    elif (
        expected is not None
        and actual is not None
        and type(actual) is not type(expected)
        and not (isinstance(expected, (int, float)) and isinstance(actual, (int, float)))
    ):
        problems.append(f"{path}: tipo {type(actual).__name__} invece di {type(expected).__name__}")
    return problems
