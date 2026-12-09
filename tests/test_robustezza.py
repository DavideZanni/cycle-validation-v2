"""Robustezza del servizio come gira in QA: l'ambiente ha solo `CV_ENV_SECRET`, tutto il resto
arriva dal secret (chiavi della v1, chiavi della v2, accesso dell'SDK, nome del secret di
Redshift). AWS, Redshift e il modello sono finti; il resto è il codice vero: lettura del
secret, configurazione, conoscenza pubblicata, middleware dell'SDK, rotte, tetto delle
validazioni.

Si controlla: avvio, tutte le rotte del frontend, MOS, DR ed EJ200, molti caricamenti insieme,
Redshift giù, conoscenza EJ200 rotta, secret sbagliato."""

import dataclasses
import io
import json
import os
import sys
import threading
import types
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from pathlib import Path
from typing import Any

import pytest
from api_support import TOKENS, FakeValidator, civil_pdf, ej200_pdf
from ej200_fixtures import catalog_entries, judge
from fakes import ScriptedSession
from fastapi.testclient import TestClient
from kb_fixtures import EXAMPLE_DIR
from support import scripted_judge
from test_kb_published import EJ200, POINTER, publish_ej200, publish_example

import app_backend
from cycle_validation.agent.session import SessionRequest
from cycle_validation.errors import ConfigError
from cycle_validation.extract.llm import cycle_schema
from cycle_validation.kb.stores import InMemoryObjectStore

BASE = "/cycle_validation"
MILITARY = f"{BASE}/ej200"
ENV_SECRET = "cv/ambiente-qa"
REDSHIFT_SECRET = "cv/redshift-qa"
CLIENT_SECRET = "valore-da-non-mostrare"
PERMISSIONS_KEY = "auth/permissions.json"

# Il secret di ambiente come andrà in Secrets Manager: chiavi della v1 + chiavi della v2.
QA_SECRET: dict[str, Any] = {
    "BUCKETNAME": "bucket-finto",
    "REGION_NAME": "eu-south-1",
    "FRONTEND_URL": "https://frontend.example",
    "ENABLE_CLOUDWATCH_METRICS": "false",
    "SECRET_NAME": REDSHIFT_SECRET,
    "MACHINES_SOURCE": "diretta",
    "REDSHIFT_DATABASE": "dwh",
    "MACHINES_QUERY": "SELECT tag FROM macchine",
    "CIVIL_KNOWLEDGE_POINTER": POINTER,
    "EJ200_KNOWLEDGE_POINTER": EJ200 + "current.json",
    "CV_BEDROCK_MODEL_ID": "modello-finto",
    "CV_BEDROCK_REGION": "eu-west-1",
    "API_MAX_WORKERS": 2,
    "AUTH_INTROSPECT_URL": "https://idp.example/introspect",
    "AUTH_CLIENT_ID": "cv",
    "AUTH_CLIENT_SECRET": CLIENT_SECRET,
    "AUTH_EXPECTED_CLIENT_ID": "centralizer",
    "AUTH_SSO_CLAIM": "sso",
    "AUTH_PERMISSIONS_BUCKET": "bucket-permessi",
    "AUTH_PERMISSIONS_KEY": PERMISSIONS_KEY,
}
REDSHIFT = {"host": "h.example", "port": 5439, "username": "u", "password": "p"}


class FakeS3:
    """S3 sopra uno store in memoria (conoscenza, chat, feedback, permissions.json)."""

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
    def __init__(self, secrets: dict[str, Any]) -> None:
        self.secrets = secrets

    def get_secret_value(self, SecretId: str) -> dict[str, str]:
        if SecretId not in self.secrets:
            raise PermissionError(f"AccessDenied {SecretId}")
        return {"SecretString": json.dumps(self.secrets[SecretId])}


class FakeRedshift:
    """`redshift_connector` finto; `down=True` simula Redshift irraggiungibile."""

    def __init__(self) -> None:
        self.down = False
        self.connections = 0

    def connect(self, **_: Any) -> Any:
        if self.down:
            raise OSError("connessione rifiutata")
        self.connections += 1

        class Cursor:
            def execute(self, sql: str) -> None:
                pass

            def fetchall(self) -> list[tuple[str]]:
                return [("TM-1001",), ("TM-2002",)]

            def close(self) -> None:
                pass

        class Connection:
            def cursor(self) -> Cursor:
                return Cursor()

            def close(self) -> None:
                pass

        return Connection()


class CountingRunner:
    """Avvolge il runner vero e conta quante validazioni girano insieme."""

    def __init__(self, runner: Any) -> None:
        self.runner = runner
        self.running = 0
        self.peak = 0
        self.lock = threading.Lock()

    def __getattr__(self, name: str) -> Any:
        return getattr(self.runner, name)

    async def run(self, profile: str, request: Any) -> Any:
        with self.lock:
            self.running += 1
            self.peak = max(self.peak, self.running)
        try:
            return await self.runner.run(profile, request)
        finally:
            with self.lock:
                self.running -= 1


EXAMPLE_CYCLE = json.loads((EXAMPLE_DIR / "ciclo.json").read_text(encoding="utf-8"))


def _civil_model(request: SessionRequest, attempt: int) -> dict[str, Any]:
    """Il modello finto dei cicli civili: legge il PDF (dà il ciclo dell'esempio) e giudica."""
    if request.output_schema == cycle_schema():
        return EXAMPLE_CYCLE
    return scripted_judge(request, attempt)


def _session(settings: Any, transcripts: Path | None) -> ScriptedSession:
    # EJ200 ha la sua sessione senza transcript (MG88): lì risponde il giudice EJ200.
    return ScriptedSession(judge if transcripts is None else _civil_model)


def _permissions() -> bytes:
    permissions: dict[str, list[str]] = {}
    for sso, keys in TOKENS.values():
        for key in keys:
            permissions.setdefault(key, []).append(sso)
    return json.dumps(permissions).encode()


class Qa:
    """L'avvio come nel container di QA, con AWS finto."""

    def __init__(self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, **changes: Any) -> None:
        self.store = InMemoryObjectStore()
        publish_example(self.store, "r1")
        if changes.pop("ej200_published", True):
            publish_ej200(self.store, "e1", catalog_entries())
        self.store.put_bytes(PERMISSIONS_KEY, _permissions())
        secret = {**QA_SECRET, "KNOWLEDGE_WORKDIR": str(tmp_path / "k"), **changes}
        self.secrets = FakeSecrets({ENV_SECRET: secret, REDSHIFT_SECRET: REDSHIFT})
        self.redshift = FakeRedshift()

        def client(name: str, region_name: str | None = None, config: Any = None) -> Any:
            clients = {"s3": FakeS3(self.store), "secretsmanager": self.secrets}
            return clients.get(name, object())

        monkeypatch.setitem(sys.modules, "boto3", types.SimpleNamespace(client=client))
        monkeypatch.setattr(app_backend, "_redshift_connector", lambda: self.redshift)
        monkeypatch.setattr(
            app_backend,
            "assemble_services",
            partial(app_backend.assemble_services, session_factory=_session),
        )
        # Il token si controlla con l'IdP: qui il validatore finto, i permessi sono quelli
        # veri dell'SDK letti da S3 (finto).
        monkeypatch.setattr(app_backend, "IntrospectionValidator", lambda _: FakeValidator())
        os.environ["CV_ENV_SECRET"] = ENV_SECRET

    def app(self) -> Any:
        return app_backend.create_app_from_env()


@pytest.fixture(autouse=True)
def only_the_secret_name() -> Iterator[None]:
    """In QA il container ha solo CV_ENV_SECRET: si parte da un ambiente senza le chiavi del
    servizio e alla fine si rimette quello di prima."""
    before = dict(os.environ)
    for name in [*QA_SECRET, "CV_ENV_SECRET", "MACHINES_FILE", "KNOWLEDGE_WORKDIR"]:
        os.environ.pop(name, None)
    yield
    os.environ.clear()
    os.environ.update(before)


def _auth(who: str = "tutto") -> dict[str, str]:
    return {"Authorization": f"Bearer {who}"}


def _upload(client: TestClient, kind: str, data: bytes | None = None) -> Any:
    if kind == "ej200":
        files = {"file": ("ciclo.pdf", data or ej200_pdf(), "application/pdf")}
        return client.post(f"{MILITARY}/upload?session_id=s1", files=files, headers=_auth())
    files = {"file": ("ciclo.pdf", data or civil_pdf(), "application/pdf")}
    form = {"is_dr": "true" if kind == "dr" else "false"}
    return client.post(
        f"{BASE}/upload?session_id=s1", data=form, files=files, headers=_auth("civile")
    )


def _distinct(pdf: bytes, n: int) -> bytes:
    """Lo stesso PDF con un commento in fondo: byte diversi, così il risultato non si riusa."""
    return pdf + f"\n% copia {n}\n".encode()


# --- avvio e rotte --------------------------------------------------------------------------


def test_qa_start_from_the_secret_alone_then_every_frontend_route(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    qa = Qa(monkeypatch, tmp_path)
    app = qa.app()
    assert os.environ["FRONTEND_URL"] == "https://frontend.example"
    assert os.environ["API_MAX_WORKERS"] == "2"  # un numero nel JSON diventa testo

    with TestClient(app) as client:
        assert client.get(f"{BASE}/health").json()["status"] == "ok"
        assert client.get(f"{BASE}/flow/start", headers=_auth()).status_code == 200
        assert client.get(f"{MILITARY}/flow/start", headers=_auth()).status_code == 200
        talk = client.post(f"{BASE}/conversation", json={"answer": "no"}, headers=_auth())
        assert talk.status_code == 200

        for kind in ("mos", "dr", "ej200"):
            response = _upload(client, kind)
            assert response.status_code == 200, (kind, response.text)
            assert response.json()["state"] == "succeeded", (kind, response.json())

        chat = {"id": "s1", "name": "prova", "createdAt": "x", "updatedAt": "x", "messages": []}
        saved = client.post(f"{MILITARY}/sessions", json=chat, headers=_auth())
        assert saved.status_code == 200 and saved.json()["ok"] is True
        listed = client.get(f"{MILITARY}/sessions", headers=_auth())
        assert listed.status_code == 200 and "s1" in listed.text
        assert client.post(f"{BASE}/feedback", json={"voto": 1}, headers=_auth()).json() == {
            "ok": True
        }
    # Redshift letto una volta sola: l'elenco resta in memoria fino al TTL
    assert qa.redshift.connections == 1


def test_big_results_travel_compressed(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    with TestClient(Qa(monkeypatch, tmp_path).app()) as client:
        response = _upload(client, "mos")
        assert response.headers.get("content-encoding") == "gzip"
        assert response.json()["state"] == "succeeded"  # il client la scompatta
        small = client.get(f"{BASE}/health")
        assert "content-encoding" not in small.headers


# --- carico ---------------------------------------------------------------------------------


def test_many_mixed_uploads_together_all_succeed_under_the_ceiling(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    monkeypatch.setattr(app_backend, "SLOT_WAIT_LOG_S", 0.0)  # ogni attesa nel log
    app = Qa(monkeypatch, tmp_path).app()
    counting = CountingRunner(app.state.backend.services.runner)
    app.state.backend.services = dataclasses.replace(app.state.backend.services, runner=counting)
    jobs = []
    for n in range(4):
        jobs += [
            ("mos", _distinct(civil_pdf(), n)),
            ("dr", _distinct(civil_pdf(), 100 + n)),
            ("ej200", _distinct(ej200_pdf(), n)),
        ]
    with TestClient(app) as client, ThreadPoolExecutor(len(jobs)) as pool:
        responses = list(pool.map(lambda job: _upload(client, *job), jobs))

    states = [
        (kind, r.status_code, r.json().get("state"))
        for (kind, _), r in zip(jobs, responses, strict=True)
    ]
    assert all(code == 200 and state == "succeeded" for _, code, state in states), states
    assert 1 <= counting.peak <= 2  # API_MAX_WORKERS del secret
    assert counting.running == 0
    assert "Knowledge loaded in" in caplog.text
    assert "for a free slot" in caplog.text


# --- guasti ---------------------------------------------------------------------------------


def test_redshift_down_gives_a_warning_not_an_error_and_the_service_goes_on(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    qa = Qa(monkeypatch, tmp_path)
    qa.redshift.down = True
    with TestClient(qa.app()) as client:
        response = _upload(client, "mos")
        assert response.status_code == 200
        body = response.json()
        assert body["state"] == "succeeded", body
        operations = body["result"]["payload"]["operations"]
        tagged = [op for op in operations if op["targaCResp"] == "TM-1001"]
        assert tagged and all(op["targaCRespFeedback"].startswith("Warning") for op in tagged)
        assert client.get(f"{BASE}/health").status_code == 200


def test_broken_ej200_knowledge_leaves_mos_and_dr_working(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    with TestClient(Qa(monkeypatch, tmp_path, ej200_published=False).app()) as client:
        assert _upload(client, "mos").json()["state"] == "succeeded"
        assert _upload(client, "dr").json()["state"] == "succeeded"
        ej200 = _upload(client, "ej200")
        assert ej200.status_code == 503
        assert ej200.json()["ok"] is False


@pytest.mark.parametrize(
    ("changes", "named"),
    [
        ({"FRONTEND_URL": None}, "FRONTEND_URL"),
        ({"BUCKETNAME": ""}, "BUCKETNAME"),
        ({"MACHINES_SOURCE": "diretta", "REDSHIFT_DATABASE": None}, "REDSHIFT_DATABASE"),
        ({"API_MAX_WORKERS": "sei"}, "API_MAX_WORKERS"),
    ],
)
def test_a_wrong_secret_stops_the_start_with_the_key_name_and_no_values(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, changes: dict[str, Any], named: str
) -> None:
    qa = Qa(monkeypatch, tmp_path, **changes)
    with pytest.raises(ConfigError, match=named) as error:
        qa.app()
    assert CLIENT_SECRET not in str(error.value)
    assert "None" not in str(error.value)


def test_an_unreadable_secret_names_the_secret_not_its_content(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    Qa(monkeypatch, tmp_path)
    os.environ["CV_ENV_SECRET"] = "cv/inesistente"
    with pytest.raises(ConfigError, match="cv/inesistente"):
        app_backend.create_app_from_env()
