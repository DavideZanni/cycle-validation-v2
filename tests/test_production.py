"""Montaggio di produzione: dall'ambiente ai servizi, con client AWS finti."""

import io
import json
import sys
import types
from pathlib import Path
from typing import Any

import pytest
from api_support import AUTH_ENV
from ej200_fixtures import catalog_entries
from fakes import ScriptedSession
from fastapi.testclient import TestClient
from support import scripted_judge
from test_kb_published import EJ200, POINTER, publish_ej200, publish_example

from cycle_validation.api.production import (
    ProductionConfig,
    assemble_services,
    load_production_config,
    machines_source,
)
from cycle_validation.api.settings import AppConfig, load_app_config
from cycle_validation.config import load_settings
from cycle_validation.errors import ConfigError, KnowledgeError, SourceUnavailableError
from cycle_validation.kb.stores import InMemoryObjectStore
from cycle_validation.services.redshift import fetch_with_data_api

SETTINGS = Path("config/settings.yaml")
ENV = {"BUCKETNAME": "b", "REGION_NAME": "eu-south-1", "FRONTEND_URL": "https://fe.example"}


def _machines(tmp_path: Path) -> Path:
    path = tmp_path / "macchine.json"
    path.write_text(json.dumps(["TM-1001", "TM-2002"]), encoding="utf-8")
    return path


def _app_config(**changes: Any) -> AppConfig:
    base = load_app_config(
        {
            **ENV,
            "CIVIL_KNOWLEDGE_POINTER": POINTER,
            "EJ200_KNOWLEDGE_POINTER": EJ200 + "current.json",
        }
    )
    return AppConfig(**{**base.__dict__, **changes})


def _published() -> InMemoryObjectStore:
    store = InMemoryObjectStore()
    publish_example(store, "r1")
    publish_ej200(store, "e1", catalog_entries())
    return store


def _session(settings: Any, transcripts: Path | None) -> ScriptedSession:
    return ScriptedSession(scripted_judge)


# ------------------------------------------------------------ configurazione


def test_defaults_with_a_machines_file(tmp_path: Path) -> None:
    production = load_production_config({"MACHINES_FILE": str(_machines(tmp_path))})

    assert production.settings_file == Path("config/settings.yaml")
    assert production.machines_file == _machines(tmp_path)
    assert production.redshift is None
    assert production.knowledge_workdir.name == "knowledge"


def test_model_and_region_from_the_environment_win_over_the_file(tmp_path: Path) -> None:
    production = load_production_config(
        {
            "MACHINES_FILE": str(_machines(tmp_path)),
            "CV_BEDROCK_MODEL_ID": " modello-finto ",
            "CV_BEDROCK_REGION": "eu-finta-1",
            "CV_TRANSCRIBE_MODEL_ID": "",  # vuota: resta quella del file
        }
    )
    file = load_settings(SETTINGS)
    settings = production.apply(file)

    assert settings.agent.model == "modello-finto"
    assert settings.agent.aws_region == "eu-finta-1"
    assert settings.agent.transcribe_model == file.agent.transcribe_model
    assert settings.agent.effort == file.agent.effort  # il resto dal file
    assert file.agent.model == "haiku"  # il file non cambia
    assert ProductionConfig().apply(file) is file


def test_an_empty_variable_covers_the_one_of_the_secret(tmp_path: Path) -> None:
    # sul PC: il secret ha REDSHIFT_DATABASE, il launch.json la copre con "" (DOCUMENTAZIONE 13.7)
    production = load_production_config(
        {
            "MACHINES_SOURCE": "file",
            "MACHINES_FILE": str(_machines(tmp_path)),
            "REDSHIFT_DATABASE": "",
        }
    )
    assert production.machines_file == _machines(tmp_path) and production.direct is None


def test_redshift_serverless_needs_only_database_and_workgroup() -> None:
    production = load_production_config(
        {"REDSHIFT_DATABASE": "dwh", "REDSHIFT_WORKGROUP": "wg", "MACHINES_QUERY": "SELECT 1"}
    )
    assert production.redshift is not None
    assert production.redshift.parameters() == {"Database": "dwh", "WorkgroupName": "wg"}
    assert production.redshift.query == "SELECT 1"


def test_redshift_cluster_needs_a_user_or_a_secret() -> None:
    with pytest.raises(ConfigError, match="REDSHIFT_DB_USER"):
        load_production_config({"REDSHIFT_DATABASE": "dwh", "REDSHIFT_CLUSTER_ID": "c1"})
    production = load_production_config(
        {"REDSHIFT_DATABASE": "dwh", "REDSHIFT_CLUSTER_ID": "c1", "REDSHIFT_SECRET_ARN": "arn:x"}
    )
    assert production.redshift is not None
    assert production.redshift.parameters() == {
        "Database": "dwh",
        "ClusterIdentifier": "c1",
        "SecretArn": "arn:x",
    }


@pytest.mark.parametrize(
    ("environ", "message"),
    [
        ({}, "MACHINES_FILE"),
        ({"MACHINES_FILE": "m.json", "REDSHIFT_DATABASE": "dwh"}, "una sola"),
        ({"REDSHIFT_DATABASE": "dwh"}, "REDSHIFT_WORKGROUP"),
        (
            {"REDSHIFT_DATABASE": "dwh", "REDSHIFT_WORKGROUP": "w", "REDSHIFT_CLUSTER_ID": "c"},
            "REDSHIFT_WORKGROUP",
        ),
        (
            {"REDSHIFT_DATABASE": "d", "REDSHIFT_WORKGROUP": "w", "MACHINES_TTL_S": "x"},
            "MACHINES_TTL_S",
        ),
        ({"MACHINES_SOURCE": "diretta", "SECRET_NAME": "rs"}, "REDSHIFT_DATABASE"),
        ({"MACHINES_SOURCE": "diretta", "REDSHIFT_DATABASE": "d"}, "REDSHIFT_SECRET_NAME"),
        ({"MACHINES_SOURCE": "forse"}, "MACHINES_SOURCE: usa"),
        ({"MACHINES_SOURCE": "file"}, "serve MACHINES_FILE"),
        ({"MACHINES_SOURCE": "nessuna", "MACHINES_FILE": "m.json"}, "una sola"),
    ],
)
def test_wrong_machine_settings_are_named(environ: dict[str, str], message: str) -> None:
    with pytest.raises(ConfigError, match=message):
        load_production_config(environ)


def test_direct_like_the_v1_uses_the_v1_secret_name() -> None:
    production = load_production_config(
        {"MACHINES_SOURCE": "diretta", "REDSHIFT_DATABASE": "dwh", "SECRET_NAME": "rs"}
    )
    assert production.direct is not None
    assert (production.direct.database, production.direct.secret_name) == ("dwh", "rs")
    assert production.redshift is None and production.machines_file is None
    chosen = load_production_config(
        {
            "MACHINES_SOURCE": "Diretta",
            "REDSHIFT_DATABASE": "dwh",
            "SECRET_NAME": "rs",
            "REDSHIFT_SECRET_NAME": "altro",
        }
    )
    assert chosen.direct is not None and chosen.direct.secret_name == "altro"


# ------------------------------------------------------------ montaggio


def _assemble(tmp_path: Path, config: AppConfig | None = None, **changes: Any) -> Any:
    production = ProductionConfig(
        settings_file=SETTINGS,
        knowledge_workdir=tmp_path / "knowledge",
        machines_file=_machines(tmp_path),
    )
    return assemble_services(
        config or _app_config(),
        production,
        store=changes.pop("store", None) or _published(),
        session_factory=changes.pop("session_factory", _session),
        **changes,
    )


def test_services_read_the_published_knowledge(tmp_path: Path) -> None:
    services = _assemble(tmp_path)
    services.warmup()

    deps_for = services.runner._deps_for
    assert deps_for("mos").kb.version == "r1"
    assert deps_for("dr").kb is deps_for("mos").kb
    assert deps_for("ej200").kb.version == "e1"
    assert deps_for("ej200").kb.find_machine_tag("TM-1001") is not None
    assert deps_for("mos").machines.is_active("TM-1001")
    assert deps_for("mos") is deps_for("mos")  # costruite una volta sola
    assert (tmp_path / "knowledge" / "civil" / "r1").is_dir()


def test_the_drawings_are_read_only_for_ej200_and_can_be_turned_off(tmp_path: Path) -> None:
    deps_for = _assemble(tmp_path).runner._deps_for
    assert deps_for("ej200").figures is not None and deps_for("mos").figures is None
    off = _assemble(tmp_path, _app_config(ej200_originals=())).runner._deps_for
    assert off("ej200").figures is None


def test_military_cycles_off_means_no_ej200_knowledge(tmp_path: Path) -> None:
    store = InMemoryObjectStore()
    publish_example(store, "r1")  # nessun EJ200 pubblicato: il servizio parte lo stesso
    services = _assemble(tmp_path, _app_config(ej200_enabled=False), store=store)
    services.warmup()
    with pytest.raises(ConfigError, match="ej200"):
        services.runner._deps_for("ej200")


def test_a_broken_civil_publication_stops_the_start(tmp_path: Path) -> None:
    services = _assemble(tmp_path, store=InMemoryObjectStore())  # niente pubblicato
    with pytest.raises(KnowledgeError, match=r"current.json"):
        services.warmup()


def test_a_broken_ej200_publication_turns_off_only_ej200(tmp_path: Path) -> None:
    """MG44 (27-11 notte): prima fermava tutto il servizio, anche MOS e DR."""
    store = InMemoryObjectStore()
    publish_example(store, "r1")
    services = _assemble(tmp_path, store=store)  # EJ200 acceso ma non pubblicato
    services.warmup()
    assert services.runner.broken == {"ej200": "KnowledgeError"}


def test_published_civil_knowledge_is_required(tmp_path: Path) -> None:
    with pytest.raises(ConfigError, match="CIVIL_KNOWLEDGE_POINTER"):
        _assemble(tmp_path, _app_config(civil_knowledge_pointer=None))


def test_no_machines_for_local_tests_makes_every_tag_not_verifiable(tmp_path: Path) -> None:
    production = ProductionConfig(
        settings_file=SETTINGS, knowledge_workdir=tmp_path / "k", no_machines=True
    )
    services = assemble_services(
        _app_config(ej200_enabled=False),
        production,
        store=_published(),
        session_factory=_session,
    )
    with pytest.raises(SourceUnavailableError, match="non verificabile"):
        services.runner._deps_for("mos").machines.is_active("TM-1001")


class Secrets:
    def __init__(self) -> None:
        self.reads: list[str] = []

    def get_secret_value(self, SecretId: str) -> dict[str, str]:
        self.reads.append(SecretId)
        return {"SecretString": json.dumps({"host": "h.example", "username": "u", "password": "p"})}


class Driver:
    def __init__(self, rows: list[tuple[str]]) -> None:
        self.rows = rows
        self.calls: list[dict[str, Any]] = []

    def connect(self, **kwargs: Any) -> Any:
        self.calls.append(kwargs)
        rows = self.rows

        class Cursor:
            def execute(self, sql: str) -> None:
                pass

            def fetchall(self) -> list[tuple[str]]:
                return rows

            def close(self) -> None:
                pass

        class Connection:
            def cursor(self) -> Cursor:
                return Cursor()

            def close(self) -> None:
                pass

        return Connection()


def test_direct_reads_the_secret_and_connects_like_the_v1(tmp_path: Path) -> None:
    production = ProductionConfig(
        settings_file=SETTINGS,
        knowledge_workdir=tmp_path / "k",
        direct=load_production_config(
            {"MACHINES_SOURCE": "diretta", "REDSHIFT_DATABASE": "dwh", "SECRET_NAME": "rs"}
        ).direct,
    )
    secrets, driver = Secrets(), Driver([("TM-1001",)])
    services = assemble_services(
        _app_config(ej200_enabled=False),
        production,
        store=_published(),
        session_factory=_session,
        secrets=secrets,
        redshift_driver=driver,
    )
    machines = services.runner._deps_for("mos").machines
    assert machines.is_active("TM-1001") and not machines.is_active("TM-2002")
    assert secrets.reads == ["rs"]  # una lettura: l'elenco resta in memoria fino al TTL
    assert driver.calls == [
        {
            "host": "h.example",
            "port": 5439,
            "database": "dwh",
            "user": "u",
            "password": "p",
            "timeout": 20,
            "ssl": True,
        }
    ]
    with pytest.raises(ConfigError, match="redshift_connector"):
        assemble_services(
            _app_config(ej200_enabled=False),
            production,
            store=_published(),
            session_factory=_session,
        )


def test_direct_on_the_pc_uses_the_given_host_with_the_secret_credentials(tmp_path: Path) -> None:
    """MG60: sul PC l'host del secret non si raggiunge; REDSHIFT_HOST e REDSHIFT_PORT (quelli di
    DBeaver) prendono il suo posto, utente e password restano quelli del secret."""
    environ = {
        "MACHINES_SOURCE": "diretta",
        "REDSHIFT_DATABASE": "dwh",
        "SECRET_NAME": "rs",
        "REDSHIFT_HOST": "pc.example",
        "REDSHIFT_PORT": "5440",
    }
    production = ProductionConfig(
        settings_file=SETTINGS,
        knowledge_workdir=tmp_path / "k",
        direct=load_production_config(environ).direct,
    )
    driver = Driver([("TM-1001",)])
    services = assemble_services(
        _app_config(ej200_enabled=False),
        production,
        store=_published(),
        session_factory=_session,
        secrets=Secrets(),
        redshift_driver=driver,
    )
    assert services.runner._deps_for("mos").machines.is_active("TM-1001")
    assert {k: driver.calls[0][k] for k in ("host", "port", "user", "password")} == {
        "host": "pc.example",
        "port": 5440,
        "user": "u",
        "password": "p",
    }
    assert driver.calls[0]["ssl"] is True
    with pytest.raises(ConfigError, match="REDSHIFT_PORT"):
        load_production_config({**environ, "REDSHIFT_PORT": "cinque"})


def test_the_table_from_the_pc_file_gives_the_v1_query() -> None:
    """Sul PC la tabella sta in `data/pc.env` (`REDSHIFT_TABLE`): senza `MACHINES_QUERY` la
    query è quella della v1 su quella tabella; `MACHINES_QUERY`, se c'è, vince."""
    environ = {"MACHINES_SOURCE": "diretta", "REDSHIFT_DATABASE": "dwh", "SECRET_NAME": "rs"}
    direct = load_production_config({**environ, "REDSHIFT_TABLE": '"schema_x"."tab_y"'}).direct
    assert direct is not None
    assert "FROM schema_x.tab_y WHERE work_center_usage_cd = 'TO'" in direct.query
    given = {**environ, "REDSHIFT_TABLE": "schema_x.tab_y", "MACHINES_QUERY": "SELECT 1"}
    direct = load_production_config(given).direct
    assert direct is not None and direct.query == "SELECT 1"
    # un nome non valido va nell'elenco dei problemi, con il nome della variabile
    with pytest.raises(ConfigError, match="REDSHIFT_TABLE"):
        load_production_config({**environ, "REDSHIFT_TABLE": "schema.tab-y"})


def test_redshift_ssl_is_on_unless_turned_off() -> None:
    """MG60: l'host di DBeaver sul PC non accetta SSL; il 12-12 in QA nemmeno quello del
    secret («Server refuses SSL»). Di serie SSL acceso; REDSHIFT_SSL=no lo spegne per tutti e
    due, e il log dell'avvio lo dice."""
    environ = {"MACHINES_SOURCE": "diretta", "REDSHIFT_DATABASE": "dwh", "SECRET_NAME": "rs"}
    on_pc = {**environ, "REDSHIFT_HOST": "pc.example", "REDSHIFT_SSL": "No"}
    direct = load_production_config(on_pc).direct
    assert direct is not None and direct.ssl is False
    production = load_production_config(environ)
    assert production.direct is not None and production.direct.ssl is True
    in_qa = load_production_config({**environ, "REDSHIFT_SSL": "no"})
    assert in_qa.direct is not None and in_qa.direct.ssl is False
    assert machines_source(in_qa) == (
        "Redshift diretto (secret della v1, host del secret, senza SSL)"
    )
    with pytest.raises(ConfigError, match="REDSHIFT_SSL: atteso si o no"):
        load_production_config({**on_pc, "REDSHIFT_SSL": "spento"})


def test_direct_failure_is_a_source_problem(tmp_path: Path) -> None:
    class Down(Driver):
        def connect(self, **kwargs: Any) -> Any:
            raise OSError("timeout")

    production = ProductionConfig(
        settings_file=SETTINGS,
        knowledge_workdir=tmp_path / "k",
        direct=load_production_config(
            {"MACHINES_SOURCE": "diretta", "REDSHIFT_DATABASE": "dwh", "SECRET_NAME": "rs"}
        ).direct,
    )
    services = assemble_services(
        _app_config(ej200_enabled=False),
        production,
        store=_published(),
        session_factory=_session,
        secrets=Secrets(),
        redshift_driver=Down([]),
    )
    with pytest.raises(SourceUnavailableError, match="OSError"):
        services.runner._deps_for("mos").machines.is_active("TM-1001")


# ------------------------------------------------------------ Redshift Data API


class DataApi:
    def __init__(self, states: list[str], pages: list[dict[str, Any]]) -> None:
        self.states = states
        self.pages = pages
        self.executed: dict[str, Any] = {}
        self.cancelled: list[str] = []

    def execute_statement(self, **kwargs: Any) -> dict[str, Any]:
        self.executed = kwargs
        return {"Id": "q1"}

    def describe_statement(self, Id: str) -> dict[str, Any]:
        state = self.states.pop(0) if len(self.states) > 1 else self.states[0]
        return {"Status": state, "Error": "tabella inesistente"}

    def cancel_statement(self, Id: str) -> None:
        self.cancelled.append(Id)

    def get_statement_result(self, Id: str, NextToken: str | None = None) -> dict[str, Any]:
        return self.pages[int(NextToken or 0)]


def test_data_api_reads_every_page_of_the_first_column() -> None:
    client = DataApi(
        ["SUBMITTED", "STARTED", "FINISHED"],
        [
            {"Records": [[{"stringValue": "TM-1001 "}], [{"isNull": True}]], "NextToken": "1"},
            {"Records": [[{"stringValue": "TM-2002"}, {"longValue": 3}]]},
        ],
    )
    tags = fetch_with_data_api(
        client, {"Database": "dwh", "WorkgroupName": "wg"}, "SELECT", sleep=lambda s: None
    )
    assert tags == ["TM-1001", "TM-2002"]
    assert client.executed == {"Database": "dwh", "WorkgroupName": "wg", "Sql": "SELECT"}


def test_data_api_failure_is_a_source_problem() -> None:
    client = DataApi(["FAILED"], [])
    with pytest.raises(SourceUnavailableError, match="FAILED"):
        fetch_with_data_api(client, {"Database": "d"}, "SELECT", sleep=lambda s: None)


class Ticking:
    """Un orologio finto: ogni lettura di stato costa `per_call` secondi, oltre alle attese."""

    def __init__(self, per_call: float) -> None:
        self.now = 0.0
        self.per_call = per_call

    def sleep(self, seconds: float) -> None:
        self.now += seconds + self.per_call

    def __call__(self) -> float:
        return self.now


def test_data_api_gives_up_after_the_timeout_counting_slow_calls_and_stops_the_query() -> None:
    client = DataApi(["STARTED"], [])
    clock = Ticking(per_call=20)
    with pytest.raises(SourceUnavailableError, match="tempo"):
        fetch_with_data_api(
            client, {"Database": "d"}, "SELECT", sleep=clock.sleep, clock=clock, timeout_s=60
        )
    assert clock.now <= 82  # prima contava solo le attese: 120 giri da 20 secondi
    assert client.cancelled == ["q1"]


def test_a_query_that_cannot_be_cancelled_still_says_the_time_is_over() -> None:
    class NotAllowed(DataApi):
        def cancel_statement(self, Id: str) -> None:
            raise RuntimeError("AccessDenied")

    clock = Ticking(per_call=0)
    with pytest.raises(SourceUnavailableError, match="tempo"):
        fetch_with_data_api(
            NotAllowed(["STARTED"], []), {}, "SELECT", sleep=clock.sleep, clock=clock, timeout_s=1
        )


# ------------------------------------------------------------ dall'ambiente, boto3 finto


class FakeS3:
    def __init__(self, store: InMemoryObjectStore) -> None:
        self.store = store

    def get_object(self, Bucket: str, Key: str) -> dict[str, Any]:
        try:
            data = self.store.get_bytes(Key)
        except KeyError as exc:
            error = Exception("NoSuchKey")
            error.response = {"Error": {"Code": "NoSuchKey"}}  # type: ignore[attr-defined]
            raise error from exc
        return {"Body": io.BytesIO(data)}

    def put_object(self, Bucket: str, Key: str, Body: bytes) -> None:
        self.store.put_bytes(Key, Body)

    def delete_object(self, Bucket: str, Key: str) -> None:
        self.store.delete(Key)

    def list_objects_v2(self, Bucket: str, Prefix: str) -> dict[str, Any]:
        return {"Contents": [{"Key": key} for key in self.store.list_keys(Prefix)]}


class FakeSecrets:
    def get_secret_value(self, SecretId: str) -> dict[str, Any]:
        return {"SecretString": json.dumps({"FRONTEND_URL": "https://dal-secret.example"})}


def _fake_boto3(monkeypatch: pytest.MonkeyPatch, store: InMemoryObjectStore) -> list[str]:
    made: list[str] = []

    def client(name: str, region_name: str | None = None, config: Any = None) -> Any:
        made.append(name)
        return {"s3": FakeS3(store), "secretsmanager": FakeSecrets()}.get(name, object())

    monkeypatch.setitem(sys.modules, "boto3", types.SimpleNamespace(client=client))
    return made


def test_the_service_starts_from_the_environment_alone(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from app_backend import create_app_from_env

    made = _fake_boto3(monkeypatch, _published())
    # l'accesso è quello vero dell'SDK: basta la sua configurazione (nessuna rete all'avvio)
    for name, value in AUTH_ENV.items():
        monkeypatch.setenv(name, value)
    environ = {
        "BUCKETNAME": "b",
        "REGION_NAME": "eu-south-1",
        "SECRET_NAME": "cv/prod",
        "CIVIL_KNOWLEDGE_POINTER": POINTER,
        "EJ200_KNOWLEDGE_POINTER": EJ200 + "current.json",
        "MACHINES_FILE": str(_machines(tmp_path)),
        "KNOWLEDGE_WORKDIR": str(tmp_path / "k"),
    }
    app = create_app_from_env(environ)

    assert environ["FRONTEND_URL"] == "https://dal-secret.example"
    assert "cloudwatch" not in made
    with TestClient(app) as client:  # l'avvio scarica la conoscenza
        assert client.get("/cycle_validation/health").json()["status"] == "ok"
    assert (tmp_path / "k" / "civil" / "r1").is_dir()


def test_missing_boto3_is_explained(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from app_backend import build_services

    monkeypatch.setitem(sys.modules, "boto3", None)
    with pytest.raises(ConfigError, match="--extra aws"):
        build_services(_app_config(), {"MACHINES_FILE": str(_machines(tmp_path))})


def test_ej200_texts_never_stay_on_disk_and_no_transcripts(tmp_path: Path) -> None:
    """MG88: EJ200 dal frontend in locale come `prova-ej200`. Testi rimasti da un arresto
    forzato cancellati all'avvio, sessioni EJ200 senza transcript, pulizia dopo l'ultima
    validazione EJ200."""
    left = tmp_path / "knowledge" / "ej200" / "ej200" / "vecchio" / "testo.txt"
    left.parent.mkdir(parents=True)
    left.write_text("rimasto", encoding="utf-8")
    folders: list[Path | None] = []

    def session(settings: Any, transcripts: Path | None) -> ScriptedSession:
        folders.append(transcripts)
        return ScriptedSession(scripted_judge)

    services = _assemble(tmp_path, session_factory=session)
    assert not left.exists()
    assert None in folders and len(folders) == 2  # una per il civile, una senza transcript
    assert "ej200" in services.runner._after_last
    assert (
        services.runner._deps_for("ej200").session is not services.runner._deps_for("mos").session
    )


def test_the_startup_log_says_where_the_machines_come_from_without_names(tmp_path: Path) -> None:
    """12-12: in QA le targhe davano «Redshift non raggiungibile»; all'avvio il log dice da
    dove si leggono le macchine, senza host né nomi dei secret (si fotografa)."""
    direct = load_production_config(
        {"MACHINES_SOURCE": "diretta", "REDSHIFT_DATABASE": "dwh", "SECRET_NAME": "rs-nome"}
    )
    assert machines_source(direct) == "Redshift diretto (secret della v1, host del secret)"
    assert "rs-nome" not in machines_source(direct)
    from_file = load_production_config({"MACHINES_FILE": str(_machines(tmp_path))})
    assert machines_source(from_file) == "file"
