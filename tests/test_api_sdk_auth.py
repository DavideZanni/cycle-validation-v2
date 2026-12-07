"""Accesso come la v1: i tre middleware della libreria interna `chatbot_ai_sdk` (permessi,
token, CORS), qui con la libreria finta di `api_support` (risposte C17, C19, C21 della v1)."""

from pathlib import Path
from typing import Any

import pytest
from api_support import CALLS, Env, civil_pdf
from test_api import session_body

from cycle_validation.errors import ConfigError

BASE = "/cycle_validation"


def test_the_three_middlewares_are_set_up_like_the_v1(tmp_path: Path) -> None:
    Env(tmp_path).client.get(f"{BASE}/health")  # Starlette li crea alla prima richiesta
    assert CALLS["auth"] == {
        "public": {f"{BASE}/health"},
        "origins": ["https://frontend.example"],
    }
    assert CALLS["access"] == {
        "keys": {"cv"},  # una chiave sola, come MRB: tutti hanno `cv`
        "paths": None,  # per ora nessuna regola per percorso, come MRB
    }
    from app_backend import create_app

    app = create_app(Env(tmp_path).services)
    names = [middleware.cls.__name__ for middleware in app.user_middleware]
    # il primo è il più esterno: CORS, token, permessi, poi gli errori imprevisti
    assert names == [
        "CORSMiddleware",
        "AuthMiddleware",
        "ServiceAccessMiddleware",
        "BaseHTTPMiddleware",
    ]


def test_without_a_valid_token_it_is_401_and_health_stays_public(tmp_path: Path) -> None:
    client = Env(tmp_path).client
    assert client.get(f"{BASE}/health").status_code == 200
    assert client.get(f"{BASE}/flow/start").status_code == 401


def test_the_user_comes_from_the_token_and_the_sessions_are_theirs(tmp_path: Path) -> None:
    env = Env(tmp_path)
    created = env.client.post(f"{BASE}/sessions", json=session_body(), headers=env.auth("civile"))
    assert created.status_code == 200, created.text
    assert any("ChatSessions/sso-civile/s1.json" in key for key in env.store.list_keys(""))


def test_for_now_every_cv_user_reaches_every_cycle(tmp_path: Path) -> None:
    """Deciso il 7-12: finché libreria e frontend non controllano `cv_ej200`, chi ha `cv` entra
    anche nelle rotte EJ200. Una chiave sola, `cv`, come MRB: tutti gli utenti hanno `cv`;
    chi avesse solo `cv_ej200` (oggi nessuno) resterebbe fuori."""
    env = Env(tmp_path)
    start = f"{BASE}/ej200/flow/start"
    assert env.client.get(start, headers=env.auth("civile")).status_code == 200
    assert env.client.get(start, headers=env.auth("ej200")).status_code == 200
    assert env.client.get(f"{BASE}/flow/start", headers=env.auth("ej200")).status_code == 200
    assert env.client.get(start, headers=env.auth("altro")).status_code == 403
    assert env.client.get(start, headers=env.auth("solo-ej200")).status_code == 403
    assert env.client.get(f"{BASE}/flow/start", headers=env.auth("altro")).status_code == 403


def test_the_new_route_shows_and_accepts_military_cycles_for_now(tmp_path: Path) -> None:
    """Per ora `validation/options` e `validation/upload` aprono il militare a tutti: il
    controllo SSO arriverà dal frontend (il frontend di oggi non le chiama)."""
    env = Env(tmp_path)
    options = env.client.get(f"{BASE}/validation/options", headers=env.auth("civile")).json()
    domains = [option["value"] for option in options["steps"][0]["options"]]
    assert domains == ["civil", "military"]
    files = {"file": ("ciclo.pdf", civil_pdf(), "application/pdf")}
    response = env.client.post(
        f"{BASE}/validation/upload",
        data={"domain": "military"},
        files=files,
        headers=env.auth("civile"),
    )
    assert response.status_code != 403


def test_without_the_library_the_service_does_not_start(tmp_path: Path) -> None:
    try:
        import chatbot_ai_sdk  # type: ignore[import-not-found]  # noqa: F401
    except ImportError:
        with pytest.raises(ConfigError, match="chatbot_ai_sdk"):
            Env(tmp_path, auth_library=None)
    else:
        pytest.skip("la libreria è installata")


def test_the_environment_secret_name_comes_from_cv_env_secret() -> None:
    import app_backend as main

    read: list[str] = []

    class Secrets:
        def get_secret_value(self, SecretId: str) -> dict[str, str]:
            read.append(SecretId)
            return {"SecretString": '{"BUCKETNAME": "b", "SECRET_NAME": "redshift"}'}

    class Boto3:
        @staticmethod
        def client(service: str, region_name: str | None = None) -> Secrets:
            return Secrets()

    env = {"CV_ENV_SECRET": "ambiente", "REGION_NAME": "r", "FRONTEND_URL": "https://f.example"}
    original = main._boto3
    main._boto3 = lambda: Boto3
    try:
        main.create_app_from_env(env, lambda config: _raise(config))
    except _Built as built:
        assert built.config.bucket == "b"
    finally:
        main._boto3 = original
    assert read == ["ambiente"]
    assert env["SECRET_NAME"] == "redshift"  # come nella v1: il secret di Redshift


class _Built(Exception):
    def __init__(self, config: Any) -> None:
        self.config = config


def _raise(config: Any) -> Any:
    raise _Built(config)
