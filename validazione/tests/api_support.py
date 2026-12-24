"""Servizi API di test: i middleware veri di `chatbot_ai_sdk` con token e permessi finti,
store in memoria, pipeline con sessione finta."""

import json
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from chatbot_ai_sdk.auth import InvalidToken, PermissionsUnavailable, VerifiedUser
from ej200_fixtures import judge, make_kb, pvrm320_pages
from fakes import ScriptedSession
from fastapi.testclient import TestClient
from pdf_factory import build_pdf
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
# La configurazione dei middleware veri dell'SDK (`AuthSettings.from_env`,
# `S3PermissionsSource.from_env`): all'avvio nessuna chiamata di rete.
AUTH_ENV = {
    "AUTH_INTROSPECT_URL": "https://idp.example/introspect",
    "AUTH_CLIENT_ID": "cv",
    "AUTH_CLIENT_SECRET": "segreto",
    "AUTH_EXPECTED_CLIENT_ID": "centralizer",
    "AUTH_SSO_CLAIM": "sso",
    "AUTH_PERMISSIONS_BUCKET": "b",
    "AUTH_PERMISSIONS_KEY": "permissions.json",
}
# token -> (sso, chiavi di permissions.json in cui compare); i test possono aggiungerne
TOKENS: dict[str, tuple[str, frozenset[str]]] = {
    "civile": ("sso-civile", frozenset({"cv"})),
    "ej200": ("sso-ej", frozenset({"cv_ej200"})),
    "tutto": ("sso-all", frozenset({"all"})),
    "altro": ("sso-altro", frozenset({"altro"})),
}


class FakeValidator:
    """Al posto dell'introspezione dell'IdP: un token di `TOKENS` è valido, gli altri no."""

    async def validate(self, token: str) -> VerifiedUser:
        if token not in TOKENS:
            raise InvalidToken("token sconosciuto")
        return VerifiedUser(sso=TOKENS[token][0], client_id="centralizer")


class FakePermissions:
    """permissions.json costruito da `TOKENS`; `available=False` simula S3 irraggiungibile."""

    def __init__(self) -> None:
        self.available = True

    async def load(self) -> dict[str, list[str]]:
        if not self.available:
            raise PermissionsUnavailable("S3 giù")
        permissions: dict[str, list[str]] = {}
        for sso, keys in TOKENS.values():
            for key in keys:
                permissions.setdefault(key, []).append(sso)
        return permissions


class RecordingCloudWatch:
    """Al posto del `CloudWatchWrapper` dell'SDK: tiene le metriche inviate."""

    def __init__(self) -> None:
        self.metrics: list[tuple[str, float, str]] = []

    def put_metric(self, metric_name: str, value: float = 1, unit: str = "Count") -> None:
        self.metrics.append((metric_name, value, unit))

    def sent(self, name: str, wait_s: float = 2.0) -> list[float]:
        """I valori inviati per `name`. L'invio gira in un thread senza essere aspettato: si
        attende un poco che arrivi."""
        deadline = time.monotonic() + wait_s
        while time.monotonic() < deadline:
            values = [value for metric, value, _ in self.metrics if metric == name]
            if values:
                return values
            time.sleep(0.01)
        return []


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
        self.cloudwatch = RecordingCloudWatch()
        self.permissions = FakePermissions()
        self.session = ScriptedSession(scripted_judge)
        runner_override = changes.pop("runner", None)
        warmup = changes.pop("warmup", None)

        self.deps_for = lambda profile: (
            ej200_deps(tmp_path) if profile == "ej200" else civil_deps(profile, tmp_path)
        )
        self.services = ApiServices(
            config=config(**changes),
            store=self.store,
            runner=runner_override or PipelineRunner(self.deps_for),
            clock=lambda: datetime(2026, 11, 13, 12, 0, tzinfo=UTC),
            new_id=iter(f"id{n}" for n in range(1000)).__next__,
            warmup=warmup,
        )
        self.client = TestClient(self.app(), raise_server_exceptions=False)

    def app(self) -> Any:
        """L'app con i middleware veri dell'SDK, token e permessi finti."""
        return create_app(
            self.services,
            token_validator=FakeValidator(),
            permissions=self.permissions,
            cloudwatch=self.cloudwatch,  # type: ignore[arg-type]
        )

    def auth(self, who: str = "tutto") -> dict[str, str]:
        """Il token dell'utente, in `Authorization` come durante la transizione."""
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
