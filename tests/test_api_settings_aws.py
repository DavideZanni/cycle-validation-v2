import json
from typing import Any

import pytest

from cycle_validation.api.secret_loader import bootstrap_environment
from cycle_validation.api.settings import load_app_config
from cycle_validation.errors import ConfigError
from cycle_validation.kb.pointer import DEFAULT_CIVIL_POINTER, DEFAULT_EJ200_POINTER

ENV = {"BUCKETNAME": "b", "REGION_NAME": "eu-south-1", "FRONTEND_URL": "https://fe.example"}


def test_valid_environment_with_defaults() -> None:
    config = load_app_config(ENV)
    assert (config.bucket, config.region) == ("b", "eu-south-1")
    assert config.ej200_enabled
    assert config.ej200_catalog_key.endswith("ej200_publication/catalog.json")


def test_every_problem_is_listed_with_the_variable_name() -> None:
    with pytest.raises(ConfigError) as info:
        load_app_config({"API_MAX_WORKERS": "molti", "EJ200_VALIDATION_ENABLED": "forse"})
    text = str(info.value)
    for name in (
        "BUCKETNAME",
        "REGION_NAME",
        "FRONTEND_URL",
        "API_MAX_WORKERS",
        "EJ200_VALIDATION_ENABLED",
    ):
        assert name in text


def test_flags_and_numbers_are_parsed() -> None:
    config = load_app_config(
        ENV
        | {
            "EJ200_VALIDATION_ENABLED": "false",
            "API_MAX_WORKERS": "4",
        }
    )
    assert not config.ej200_enabled
    assert config.max_workers == 4


def test_upload_limit_must_be_at_least_one_mb() -> None:
    with pytest.raises(ConfigError, match="API_MAX_UPLOAD_MB"):
        load_app_config(ENV | {"API_MAX_UPLOAD_MB": "0"})


def test_bootstrap_imports_missing_variables_only_and_never_returns_values() -> None:
    class Secrets:
        def get_secret_value(self, SecretId: str) -> dict[str, str]:
            return {"SecretString": json.dumps({"NUOVA": "v1", "ESISTENTE": "v2"})}

    environ = {"ESISTENTE": "originale"}
    names = bootstrap_environment(Secrets(), "nome-secret", environ)
    assert names == ["NUOVA"] and environ == {"ESISTENTE": "originale", "NUOVA": "v1"}


def test_bootstrap_skips_null_and_nested_values_and_turns_numbers_into_text() -> None:
    class Secrets:
        def get_secret_value(self, SecretId: str) -> dict[str, str]:
            values = {"VUOTA": None, "OGGETTO": {"a": 1}, "NUMERO": 6, "SI": True}
            return {"SecretString": json.dumps(values)}

    environ: dict[str, str] = {}
    names = bootstrap_environment(Secrets(), "nome-secret", environ)
    assert names == ["NUMERO", "SI"] and environ == {"NUMERO": "6", "SI": "True"}


def test_bootstrap_errors_do_not_leak_content() -> None:
    class Broken:
        def get_secret_value(self, **_: Any) -> Any:
            raise PermissionError("AccessDenied sul secret")

    with pytest.raises(ConfigError, match="nome-secret"):
        bootstrap_environment(Broken(), "nome-secret", {})

    class NotObject:
        def get_secret_value(self, **_: Any) -> dict[str, str]:
            return {"SecretString": "[1, 2]"}

    with pytest.raises(ConfigError, match="oggetto JSON"):
        bootstrap_environment(NotObject(), "s", {})


def test_app_from_env_validates_first_then_needs_the_machines_source() -> None:
    from app_backend import create_app_from_env

    with pytest.raises(ConfigError, match="BUCKETNAME"):
        create_app_from_env({})
    with pytest.raises(ConfigError, match="MACHINES_FILE"):
        create_app_from_env(dict(ENV))


def test_app_from_env_uses_the_given_factory(tmp_path: Any, monkeypatch: Any) -> None:
    from api_support import AUTH_ENV, Env

    from app_backend import create_app_from_env

    for name, value in AUTH_ENV.items():
        monkeypatch.setenv(name, value)
    env = Env(tmp_path)
    app = create_app_from_env(dict(ENV), lambda config: env.services)
    assert app.title == "Cycle Validation"


def test_cloudwatch_is_the_sdk_wrapper_and_only_when_enabled(
    tmp_path: Any, monkeypatch: Any
) -> None:
    """Come gli altri backend: `ENABLE_CLOUDWATCH_METRICS=true` accende il `CloudWatchWrapper`
    dell'SDK, con il namespace della Cycle Validation."""
    import types

    from api_support import AUTH_ENV, Env
    from chatbot_ai_sdk.metrics import CloudWatchWrapper

    import app_backend

    for name, value in AUTH_ENV.items():
        monkeypatch.setenv(name, value)
    made: list[str] = []
    fake = types.SimpleNamespace(
        client=lambda service, region_name=None, config=None: made.append(service)
    )
    monkeypatch.setattr(app_backend, "_boto3", lambda: fake)
    env = Env(tmp_path)
    off = app_backend.create_app_from_env(dict(ENV), lambda config: env.services)
    assert off.state.backend.cloudwatch is None and made == []
    on_env = dict(ENV, ENABLE_CLOUDWATCH_METRICS="true")
    on = app_backend.create_app_from_env(on_env, lambda config: env.services)
    assert isinstance(on.state.backend.cloudwatch, CloudWatchWrapper)
    assert on.state.backend.cloudwatch.default_namespace == "Chatbot/CV"
    assert made == ["cloudwatch"]


def test_upload_limit_defaults_to_50_mb_and_reads_megabytes_from_the_environment() -> None:
    base = {"BUCKETNAME": "b", "REGION_NAME": "r", "FRONTEND_URL": "https://f.example"}
    assert load_app_config(base).max_upload_bytes == 50 * 1024 * 1024
    assert load_app_config({**base, "API_MAX_UPLOAD_MB": "8"}).max_upload_bytes == 8 * 1024 * 1024


def test_zero_simultaneous_validations_would_block_the_service() -> None:
    with pytest.raises(ConfigError, match="API_MAX_WORKERS"):
        load_app_config({**ENV, "API_MAX_WORKERS": "0"})


def test_knowledge_pointers_have_standard_keys_and_can_be_turned_off() -> None:
    config = load_app_config(ENV)
    assert config.civil_knowledge_pointer == DEFAULT_CIVIL_POINTER
    assert config.ej200_knowledge_pointer == DEFAULT_EJ200_POINTER

    changed = load_app_config(
        ENV | {"CIVIL_KNOWLEDGE_POINTER": " altro/current.json ", "EJ200_KNOWLEDGE_POINTER": ""}
    )
    assert changed.civil_knowledge_pointer == "altro/current.json"
    assert changed.ej200_knowledge_pointer is None  # vuoto = catalogo a chiave fissa


def test_app_backend_builds_the_app_only_when_gunicorn_asks_for_it(
    monkeypatch: Any,
) -> None:
    """`gunicorn app_backend:app`: importare il file non costruisce niente; `app` si costruisce
    alla prima richiesta e poi resta la stessa."""
    import app_backend

    made: list[object] = []

    def fake() -> object:
        made.append(object())
        return made[-1]

    monkeypatch.delitem(vars(app_backend), "app", raising=False)
    monkeypatch.setattr(app_backend, "create_app_from_env", fake)
    assert made == []
    first = app_backend.app
    assert app_backend.app is first and made == [first]
    vars(app_backend).pop("app")  # la finta non resta per gli altri test
