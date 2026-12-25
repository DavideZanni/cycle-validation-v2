"""Le rotte di `app_backend.py`: quelle che il frontend usa (le stesse della v1), con l'accesso
dei middleware veri dell'SDK, gli errori nella forma della v1, sessioni, feedback, health,
limiti e avvio."""

import json
from pathlib import Path
from typing import Any

import pytest
from api_support import Env, FailingStore, civil_pdf, ej200_pdf, recorded, same_shape

from cycle_validation.errors import IngestError, SourceUnavailableError

BASE = "/cycle_validation"
MILITARY = f"{BASE}/ej200"
MEMORY = "Manufacturing AI/CycleValidationMemory"


def upload_civil(env: Env, who: str = "civile", **data: Any) -> Any:
    form = {"is_dr": "false", **data}
    files = {"file": ("ciclo.pdf", civil_pdf(), "application/pdf")}
    return env.client.post(
        f"{BASE}/upload?session_id=s1", data=form, files=files, headers=env.auth(who)
    )


def upload_ej200(env: Env, data: bytes | None = None, who: str = "ej200") -> Any:
    files = {"file": ("ciclo.pdf", data if data is not None else ej200_pdf(), "application/pdf")}
    return env.client.post(f"{MILITARY}/upload?session_id=s1", files=files, headers=env.auth(who))


class Boom:
    """Pipeline che fallisce con un messaggio che non deve uscire dal servizio."""

    async def run(self, profile: str, request: Any) -> Any:
        raise RuntimeError("segreto interno 46,00 mm")


@pytest.fixture
def env(tmp_path: Path) -> Env:
    return Env(tmp_path)


# --- le rotte del frontend ----------------------------------------------------------------


def test_the_routes_are_the_ones_the_frontend_calls_and_declare_their_response() -> None:
    from fastapi.routing import APIRoute

    from app_backend import civil, military

    routes = [r for r in (*civil.routes, *military.routes) if isinstance(r, APIRoute)]
    found = sorted((route.path, *route.methods) for route in routes)
    assert found == [
        (f"{BASE}/conversation", "POST"),
        (f"{MILITARY}/feedback", "POST"),
        (f"{MILITARY}/flow/start", "GET"),
        (f"{MILITARY}/sessions", "GET"),
        (f"{MILITARY}/sessions", "POST"),
        (f"{MILITARY}/sessions/{{session_id}}", "DELETE"),
        (f"{MILITARY}/sessions/{{session_id}}", "GET"),
        (f"{MILITARY}/sessions/{{username}}/{{session_id}}", "GET"),
        (f"{MILITARY}/upload", "POST"),
        (f"{MILITARY}/validation", "POST"),
        (f"{BASE}/feedback", "POST"),
        (f"{BASE}/flow/start", "GET"),
        (f"{BASE}/health", "GET"),
        (f"{BASE}/sessions", "POST"),
        (f"{BASE}/sessions/{{session_id}}", "DELETE"),
        (f"{BASE}/sessions/{{username}}", "GET"),
        (f"{BASE}/sessions/{{username}}/{{session_id}}", "GET"),
        (f"{BASE}/upload", "POST"),
        (f"{BASE}/validation", "POST"),
    ]
    assert [route.path for route in routes if route.response_model is None] == []


# --- accesso ------------------------------------------------------------------------------


def test_the_three_sdk_middlewares_wrap_the_routes_in_the_standard_order(env: Env) -> None:
    names = [middleware.cls.__name__ for middleware in env.app().user_middleware]
    # il primo è il più esterno: CORS, token, permessi, poi metriche ed errori imprevisti
    assert names[:3] == ["CORSMiddleware", "AuthMiddleware", "ServiceAccessMiddleware"]


def test_health_is_public_and_matches_the_recorded_response(env: Env) -> None:
    response = env.client.get(f"{BASE}/health")
    assert response.status_code == 200
    assert response.json() == recorded("health.json")


def test_without_a_valid_token_it_is_401(env: Env) -> None:
    assert env.client.get(f"{BASE}/flow/start").status_code == 401
    bad = {"Authorization": "Bearer sconosciuto"}
    assert env.client.get(f"{MILITARY}/flow/start", headers=bad).status_code == 401


def test_a_user_without_cv_or_cv_ej200_is_403(env: Env) -> None:
    for base in (BASE, MILITARY):
        assert env.client.get(f"{base}/flow/start", headers=env.auth("altro")).status_code == 403


def test_every_ej200_route_needs_cv_ej200_and_cv_ej200_also_opens_civil(env: Env) -> None:
    """Il permesso lo controlla il middleware per tutto `/ej200`: nessuna rotta può dimenticarlo."""
    civil_only = env.auth("civile")
    for method, path in (
        ("GET", "/flow/start"),
        ("POST", "/upload"),
        ("POST", "/sessions"),
        ("GET", "/sessions"),
        ("GET", "/sessions/s1"),
        ("DELETE", "/sessions/s1"),
        ("POST", "/feedback"),
        ("POST", "/validation"),
    ):
        response = env.client.request(method, f"{MILITARY}{path}", headers=civil_only)
        assert response.status_code == 403, path
    for who in ("ej200", "tutto"):
        assert env.client.get(f"{MILITARY}/flow/start", headers=env.auth(who)).status_code == 200
    assert env.client.get(f"{BASE}/flow/start", headers=env.auth("ej200")).status_code == 200


def test_permissions_that_cannot_be_read_are_503(env: Env) -> None:
    env.permissions.available = False
    assert env.client.get(f"{BASE}/flow/start", headers=env.auth()).status_code == 503


# --- flusso e conversazione ---------------------------------------------------------------


def test_flow_start_matches_the_recorded_message(env: Env) -> None:
    response = env.client.get(f"{BASE}/flow/start?session_id=abc", headers=env.auth())
    assert response.json() == recorded("flow_start_civil.json")
    bad = env.client.get(f"{BASE}/flow/start?session_id=a b!", headers=env.auth())
    assert bad.status_code == 422 and bad.json()["ok"] is False
    ej200 = env.client.get(f"{MILITARY}/flow/start?session_id=abc", headers=env.auth("ej200"))
    assert "EJ200" in ej200.json()["message"]


@pytest.mark.parametrize(
    ("body", "is_dr", "needs"),
    [
        ({"answer": "sì"}, True, "serial"),
        ({"answer": "yes"}, True, "serial"),
        ({"answer": "no"}, False, "PDF"),
        ({"answer": "0"}, False, "PDF"),
        ({"dr_serial_number": "SN1", "dr_condition": [1, 2]}, True, "PDF"),
        ({"dr_serial_number": "SN1", "dr_condition": "1,2"}, True, "PDF"),
        ({"dr_serial_number": "SN1"}, True, "PDF"),
    ],
)
def test_conversation(env: Env, body: dict[str, Any], is_dr: bool, needs: str) -> None:
    response = env.client.post(f"{BASE}/conversation", json=body, headers=env.auth())
    assert response.status_code == 200
    data = response.json()
    assert not same_shape(data, recorded("conversation.json"))
    assert data["is_dr"] is is_dr and needs.lower() in data["next_message"].lower()


@pytest.mark.parametrize(
    "body",
    [
        {"dr_serial_number": "", "dr_condition": []},
        {"dr_serial_number": None, "dr_condition": None},
        {"dr_serial_number": "   ", "dr_condition": ""},
        {"dr_serial_number": "-", "dr_condition": "-"},
    ],
)
def test_conversation_accepts_the_dr_step_with_empty_fields(env: Env, body: dict[str, Any]) -> None:
    """Il frontend manda il passo DR anche con i due campi vuoti (o `-`, MG132)."""
    response = env.client.post(f"{BASE}/conversation", json=body, headers=env.auth())
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["is_dr"] is True and "pdf" in data["next_message"].lower()


@pytest.mark.parametrize(
    "body", [{"answer": "forse"}, {"answer": "no", "dr_serial_number": "SN1"}, {}]
)
def test_conversation_rejects_bad_requests(env: Env, body: dict[str, Any]) -> None:
    response = env.client.post(f"{BASE}/conversation", json=body, headers=env.auth())
    assert response.status_code == 422 and response.json()["ok"] is False


# --- caricamento civile -------------------------------------------------------------------


def test_civil_upload_matches_the_recorded_shape_and_sends_metrics(env: Env) -> None:
    # Il client resta aperto fino ai controlli: `RequestDuration` parte dopo la risposta, e con
    # un client chiuso il suo invio può essere annullato prima di arrivare (succedeva su Windows).
    with env.client:
        response = upload_civil(env)
        assert response.status_code == 200, response.text
        body = response.json()
        assert not same_shape(body, recorded("upload_success_civil.json"))
        assert body["state"] == "succeeded" and body["result"]["file_name"] == "ciclo.pdf"
        assert "job_id" not in body
        payload = body["result"]["payload"]
        assert payload["cycle_errors_count"] == 3
        assert 0 <= payload["cycle_errors_count_perc"] <= 1
        cost = env.cloudwatch.sent("llmInvokationCost")
        assert len(cost) == 1 and cost[0] > 0
        assert env.cloudwatch.sent("ConversationRequestCount") == [1]
        assert len(env.cloudwatch.sent("RequestDuration")) == 1


def test_upload_rejections_use_the_historic_codes_and_error_shape(env: Env) -> None:
    def send(name: str, data: bytes, form: dict[str, str] | None = None) -> Any:
        return env.client.post(
            f"{BASE}/upload",
            data={"is_dr": "false"} if form is None else form,
            files={"file": (name, data)},
            headers=env.auth("civile"),
        )

    wrong_ext = send("a.txt", b"x")
    assert wrong_ext.status_code == 415
    assert not same_shape(wrong_ext.json(), recorded("error_civil.json"))
    assert send("a.pdf", b"").status_code == 400
    assert send("a.pdf", b"non pdf").status_code == 415
    assert send("a.pdf", b"x", form={}).status_code == 422  # manca is_dr


@pytest.mark.parametrize(
    "data",
    [
        {"is_dr": "false", "dr_serial_number": "SN-DEMO-001", "dr_condition": "1"},
        {"is_dr": "forse"},
        {"is_dr": "true", "dr_condition": "uno"},
    ],
)
def test_dr_selector_policy_is_enforced_by_the_form(env: Env, data: dict[str, str]) -> None:
    assert upload_civil(env, **data).status_code == 422


@pytest.mark.parametrize(
    "data",
    [
        {"is_dr": "true"},
        {"is_dr": "true", "dr_serial_number": "SN-DEMO-001"},
        {"is_dr": "true", "dr_serial_number": "SN-DEMO-001", "dr_condition": "1"},
        {"is_dr": "true", "dr_serial_number": "SN-DEMO-001", "dr_condition": "1,2"},
        {"is_dr": "true", "dr_serial_number": "SN-DEMO-001", "dr_condition": "[1,2]"},
    ],
)
def test_dr_selectors_are_optional_and_accept_every_format(env: Env, data: dict[str, str]) -> None:
    response = upload_civil(env, **data)
    assert response.status_code == 200, response.text
    assert response.json()["state"] == "succeeded"


def test_blocked_dr_is_reported_in_the_payload(env: Env) -> None:
    response = upload_civil(env, is_dr="true", dr_serial_number="SN-DEMO-002", dr_condition="1,2")
    payload = response.json()["result"]["payload"]
    assert payload["drRecommendationFeedback"].startswith("Riparazione non prevista dal DR:")
    assert payload["cycle_status"] == "bloccato"


def test_a_civil_processing_error_is_state_failed_without_its_text(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    """Come la v1: 200 con `state: failed`. Il messaggio di un errore imprevisto può contenere
    testo del ciclo: al client e nel log arriva solo il tipo."""
    env = Env(tmp_path, runner=Boom())
    with caplog.at_level("DEBUG", logger="app_backend"):
        body = upload_civil(env).json()
    assert body["state"] == "failed" and "RuntimeError" in body["error"]
    assert body["error_info"]["type"] == "RuntimeError"
    assert "46,00" not in json.dumps(body, ensure_ascii=False)
    assert "RuntimeError" in caplog.text and "46,00" not in caplog.text


def test_knowledge_unavailable_is_503(tmp_path: Path) -> None:
    from cycle_validation.errors import KnowledgeError

    class Down:
        async def run(self, profile: str, request: Any) -> Any:
            raise KnowledgeError("knowledge base non caricabile")

    env = Env(tmp_path, runner=Down())
    for response in (upload_civil(env), upload_ej200(env)):
        assert response.status_code == 503
        assert response.json()["error"]["message"] == "knowledge base non caricabile"


def test_image_upload_is_accepted_by_extension_and_refused_without_a_transcriber(env: Env) -> None:
    from test_document_ingest import png_bytes

    response = env.client.post(
        f"{BASE}/upload",
        data={"is_dr": "false"},
        files={"file": ("foto.PNG", png_bytes(), "image/png")},
        headers=env.auth("civile"),
    )
    assert response.status_code == 415
    assert "trascrittore" in response.json()["error"]["message"]


# --- caricamento EJ200 --------------------------------------------------------------------


def test_ej200_upload_matches_the_recorded_shape(env: Env) -> None:
    response = upload_ej200(env)
    assert response.status_code == 200, response.text
    body = response.json()
    assert not same_shape(body, recorded("upload_success_ej200.json"))
    assert body["job_id"] and body["finished_at"].endswith("+00:00")
    # campo assente: `N/A` esatto, che il frontend mostra grigio come nella v1
    assert body["result"]["payload"]["operations"][0]["schedaFeedback"] == "N/A"


def test_ej200_rejections(env: Env) -> None:
    from pdf_factory import build_pdf

    assert upload_ej200(env, build_pdf(["Documento qualsiasi " * 10])).status_code == 422
    assert upload_ej200(env, b"x" * 300).status_code == 415
    assert upload_ej200(env, b"").status_code == 400


def test_ej200_kill_switch_is_501(tmp_path: Path) -> None:
    assert upload_ej200(Env(tmp_path, ej200_enabled=False)).status_code == 501


def test_an_unexpected_ej200_error_is_500_and_only_its_type_is_logged(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    env = Env(tmp_path, runner=Boom())
    with caplog.at_level("DEBUG", logger="app_backend"):
        response = upload_ej200(env)
    assert response.status_code == 500
    assert response.json()["error"]["message"] == "Errore interno."
    assert "RuntimeError" in caplog.text and "segreto" not in caplog.text


def test_ej200_extraction_failure_is_422_with_its_message(tmp_path: Path) -> None:
    from cycle_validation.errors import ExtractionError

    class NoOperations:
        async def run(self, profile: str, request: Any) -> Any:
            raise ExtractionError("Il ciclo estratto non contiene operazioni.")

    response = upload_ej200(Env(tmp_path, runner=NoOperations()))
    assert response.status_code == 422
    assert "non contiene operazioni" in response.json()["error"]["message"]


def test_internal_validation_error_is_500_not_a_bad_request(tmp_path: Path) -> None:
    """Un `ValidationError` dentro la validazione è un errore del servizio, non della
    richiesta."""
    from pydantic import BaseModel

    class Strict(BaseModel):
        n: int

    class Broken:
        async def run(self, profile: str, request: Any) -> Any:
            Strict.model_validate({"n": "no"})

    assert upload_ej200(Env(tmp_path, runner=Broken())).status_code == 500


# --- sessioni -----------------------------------------------------------------------------


def session_body(identifier: str = "s1", **extra: Any) -> dict[str, Any]:
    return {
        "id": identifier,
        "name": "Prova",
        "username": "qualcuno",
        "createdAt": "2026-11-13T10:00:00Z",
        "updatedAt": "2026-11-13T11:00:00Z",
        **extra,
    }


def test_civil_session_lifecycle_uses_the_verified_sso(env: Env) -> None:
    """Le risposte sono quelle della v1: il frontend legge `sessions` e `session`."""
    headers = env.auth("civile")
    saved = env.client.post(f"{BASE}/sessions", json=session_body(), headers=headers)
    assert saved.json() == {"status": "success", "session_id": "s1"}
    keys = env.store.list_keys("")
    assert f"{MEMORY}/ChatSessions/sso-civile/s1.json" in keys
    assert f"{MEMORY}/ChatSessionsComplete/sso-civile/s1.json" in keys
    listed = env.client.get(f"{BASE}/sessions/chiunque", headers=headers).json()
    assert list(listed) == ["sessions"] and [s["id"] for s in listed["sessions"]] == ["s1"]
    one = env.client.get(f"{BASE}/sessions/chiunque/s1", headers=headers).json()
    assert one["session"]["useCase"] == "cv"
    assert env.client.get(f"{BASE}/sessions/x/nope", headers=headers).status_code == 404
    deleted = env.client.delete(f"{BASE}/sessions/s1?username=altro", headers=headers)
    assert deleted.json() == {"status": "success"}
    assert env.client.get(f"{BASE}/sessions/x", headers=headers).json() == {"sessions": []}
    assert f"{MEMORY}/ChatSessionsComplete/sso-civile/s1.json" in env.store.list_keys("")


def test_civil_sessions_are_listed_by_updated_at_with_the_v1_fallback(env: Env) -> None:
    """Come la v1: in ordine di `updatedAt`, oppure `updated_at` delle chat vecchie."""
    headers = env.auth("civile")
    old = session_body("vecchia", updatedAt="2026-11-01T00:00:00Z")
    legacy = {k: v for k, v in session_body("v1").items() if k != "updatedAt"}
    legacy["updated_at"] = "2026-11-20T00:00:00Z"
    for body in (old, legacy, session_body("nuova", updatedAt="2026-12-01T00:00:00Z")):
        env.store.put_bytes(
            f"{MEMORY}/ChatSessions/sso-civile/{body['id']}.json", json.dumps(body).encode()
        )
    listed = env.client.get(f"{BASE}/sessions/chiunque", headers=headers).json()["sessions"]
    assert [s["id"] for s in listed] == ["nuova", "v1", "vecchia"]


def test_another_user_never_sees_the_session(env: Env) -> None:
    env.client.post(f"{BASE}/sessions", json=session_body(), headers=env.auth("civile"))
    other = env.auth("tutto")
    assert env.client.get(f"{BASE}/sessions/sso-civile/s1", headers=other).status_code == 404
    assert env.client.get(f"{BASE}/sessions/sso-civile", headers=other).json()["sessions"] == []


def test_ej200_sessions_have_no_username_and_live_apart(env: Env) -> None:
    """Il frontend salva le chat EJ200 senza `username` e le legge da `/ej200/sessions` e
    `/ej200/sessions/{id}`. Stanno sotto `EJ200/` su S3; `track` e `owner` li mette il server."""
    headers = env.auth("ej200")
    body = {k: v for k, v in session_body().items() if k != "username"}
    body |= {"track": "civile", "id": "e1", "file_key": "uploads/e1.pdf"}
    saved = env.client.post(f"{MILITARY}/sessions", json=body, headers=headers)
    assert saved.json() == {"ok": True, "id": "e1"}
    one = env.client.get(f"{MILITARY}/sessions/e1", headers=headers).json()["session"]
    assert one["track"] == "ej200" and one["owner"] == "sso-ej"
    assert one["file_key"] == "uploads/e1.pdf"
    env.client.post(
        f"{MILITARY}/sessions", json=body | {"id": "e2", "updatedAt": "2027-01-01"}, headers=headers
    )
    env.client.post(f"{BASE}/sessions", json=session_body("c1"), headers=headers)
    listed = env.client.get(f"{MILITARY}/sessions", headers=headers).json()["sessions"]
    assert [s["id"] for s in listed] == ["e2", "e1"]
    assert env.client.get(f"{BASE}/sessions/x/e1", headers=headers).status_code == 404
    assert env.client.get(f"{MILITARY}/sessions/nope", headers=headers).status_code == 404
    deleted = env.client.delete(f"{MILITARY}/sessions/e1", headers=headers)
    assert deleted.json() == {"ok": True}
    assert f"{MEMORY}/EJ200/ChatSessionsComplete/sso-ej/e1.json" in env.store.list_keys("")


def test_the_frontend_asks_the_ej200_list_with_the_username(env: Env) -> None:
    """MG218 (F12 in QA, 22-12): `GET /ej200/sessions/<utente>` rispondeva «Sessione non trovata» e la
    barra restava vuota. L'elenco è sempre quello dell'utente verificato."""
    headers = env.auth("ej200")
    env.client.post(f"{MILITARY}/sessions", json=session_body("e1"), headers=headers)
    old = session_body("e0", updatedAt="2026-01-01T00:00:00Z") | {"useCase": "ej200"}
    env.store.put_bytes(
        f"{MEMORY}/EJ200/ChatSessions/sso-ej/e0.json", json.dumps(old).encode("utf-8")
    )
    for name in ("sso-ej", "SSO-EJ", "12345"):
        answer = env.client.get(f"{MILITARY}/sessions/{name}", headers=headers)
        assert answer.status_code == 200
        listed = answer.json()["sessions"]
        assert [s["id"] for s in listed] == ["e1", "e0"] and listed[1]["useCase"] == "cv_ej200"
    one = env.client.get(f"{MILITARY}/sessions/sso-ej/e1", headers=headers)
    assert one.json()["session"]["id"] == "e1"
    other = env.auth("tutto")
    assert env.client.get(f"{MILITARY}/sessions/12345", headers=other).json() == {"sessions": []}
    assert env.client.get(f"{MILITARY}/sessions/sso-ej", headers=other).status_code == 404


def test_a_bad_session_is_422(env: Env) -> None:
    headers = env.auth("tutto")
    for base in (BASE, MILITARY):
        bad_id = env.client.post(f"{base}/sessions", json=session_body("a b"), headers=headers)
        assert bad_id.status_code == 422 and bad_id.json()["ok"] is False
        assert (
            env.client.post(f"{base}/sessions", json={"id": 1}, headers=headers).status_code == 422
        )
    assert env.client.get(f"{BASE}/sessions/u/bad id!", headers=headers).status_code == 422
    assert env.client.get(f"{MILITARY}/sessions/bad id!", headers=headers).status_code == 422


def test_a_chat_with_empty_fields_is_saved_and_found_again(env: Env) -> None:
    """MG216: se il salvataggio è rifiutato il frontend non lo dice e la chat si perde. Basta
    l'id; i campi in più restano, la data c'è sempre."""
    headers = env.auth("tutto")
    body = {"id": "e1", "name": None, "username": None, "messages": None, "nuovo": {"a": 1}}
    for base, listed in ((BASE, "/sessions/x"), (MILITARY, "/sessions")):
        assert env.client.post(f"{base}/sessions", json=body, headers=headers).status_code == 200
        (chat,) = env.client.get(f"{base}{listed}", headers=headers).json()["sessions"]
        assert (chat["name"], chat["messages"], chat["nuovo"]) == ("Chat", [], {"a": 1})
        assert chat["createdAt"].startswith("2026-11-13") and chat["updatedAt"]
        assert chat["useCase"] == ("cv" if base == BASE else "cv_ej200")


def test_the_log_says_when_a_chat_is_saved_or_refused(
    env: Env, monkeypatch: pytest.MonkeyPatch
) -> None:
    """MG216: senza il nome della chat né l'utente."""
    import app_backend

    lines: list[str] = []
    monkeypatch.setattr(app_backend.logger, "info", lines.append)
    monkeypatch.setattr(app_backend.logger, "warning", lines.append)
    headers = env.auth("ej200")
    env.client.post(f"{MILITARY}/sessions", json=session_body(), headers=headers)
    env.client.get(f"{MILITARY}/sessions", headers=headers)
    env.client.post(f"{MILITARY}/sessions", json=session_body("a b"), headers=headers)
    env.client.get(f"{MILITARY}/sessions/nope", headers=headers)
    assert lines == [
        "Chat saved: cv_ej200, session=s1, messages=0, 0 KB",
        "Chats listed: cv_ej200, 1",
        "Chat request refused: cv_ej200, POST, campi id",
        "Chat request refused: cv_ej200, GET, 404",
    ]


# --- feedback -----------------------------------------------------------------------------


def test_civil_feedback_is_one_object_per_feedback(env: Env) -> None:
    headers = env.auth("civile")
    for message, vote in (("m1", "up"), ("m2", "boh")):
        body = {
            "sessionId": "s1",
            "cycleId": "c",
            "vote": vote,
            "feedbackText": "t",
            "messageId": message,
        }
        response = env.client.post(f"{BASE}/feedback", json=body, headers=headers)
        assert response.json() == {"ok": True}
    keys = env.store.list_keys(f"{MEMORY}/Feedback/sso-civile/")
    assert len(keys) == 2
    votes = sorted(json.loads(env.store.get_bytes(k))["vote"] for k in keys)
    assert votes == ["negative", "positive"]


def test_civil_feedback_must_be_an_object(env: Env) -> None:
    response = env.client.post(f"{BASE}/feedback", json=["up"], headers=env.auth("civile"))
    assert response.status_code == 422
    assert "oggetto JSON" in response.json()["error"]["message"]


def test_feedback_write_failure_is_503_not_a_success(tmp_path: Path) -> None:
    env = Env(tmp_path, store=FailingStore())
    response = env.client.post(
        f"{BASE}/feedback", json={"sessionId": "s1", "vote": "up"}, headers=env.auth("civile")
    )
    assert response.status_code == 503 and response.json()["ok"] is False


def test_ej200_feedback_validation(env: Env) -> None:
    headers = env.auth("ej200")

    def send(body: Any) -> int:
        return int(env.client.post(f"{MILITARY}/feedback", json=body, headers=headers).status_code)

    assert send({"sessionId": "s1", "vote": "up", "x": 1}) == 200
    assert send({"sessionId": "s1", "vote": "meh"}) == 422
    assert send({"vote": "up"}) == 422
    assert send({"sessionId": "a b", "vote": "up"}) == 422
    assert len(env.store.list_keys(f"{MEMORY}/EJ200/Feedback/sso-ej/")) == 1


# --- limiti e messaggi ---------------------------------------------------------------------


class Recording:
    def __init__(self) -> None:
        self.calls = 0

    async def run(self, profile: str, request: Any) -> Any:
        self.calls += 1
        raise RuntimeError("non doveva partire")


@pytest.mark.parametrize("route", ["/upload", "/ej200/upload"])
def test_an_upload_over_the_service_limit_is_413_before_any_processing(
    tmp_path: Path, route: str
) -> None:
    runner = Recording()
    env = Env(tmp_path, runner=runner, max_upload_bytes=1000)
    response = env.client.post(
        f"{BASE}{route}",
        data={"is_dr": "false"},
        files={"file": ("ciclo.pdf", b"%PDF-1.4 " + b"x" * 2000)},
        headers=env.auth("tutto"),
    )
    assert response.status_code == 413
    assert runner.calls == 0


def test_an_unexpected_failure_outside_the_upload_is_500_without_its_text(
    tmp_path: Path,
) -> None:
    class BrokenStore(FailingStore):
        def list_keys(self, prefix: str) -> list[str]:
            raise ValueError("contenuto riservato della sessione")

    env = Env(tmp_path, store=BrokenStore())
    response = env.client.get(f"{BASE}/sessions/chiunque", headers=env.auth("civile"))
    assert response.status_code == 500
    assert "riservato" not in response.text
    assert response.json() == {"ok": False, "error": {"code": 500, "message": "Errore interno."}}


def test_a_route_that_does_not_exist_answers_in_the_v1_shape(env: Env) -> None:
    response = env.client.get(f"{BASE}/sessions", headers=env.auth("civile"))
    assert response.status_code == 405 and response.json()["ok"] is False
    missing = env.client.post(f"{BASE}/flow/start", headers=env.auth("civile"))
    assert missing.status_code == 405 and missing.json()["ok"] is False
    unknown = env.client.get(f"{BASE}/altro", headers=env.auth("civile"))
    assert unknown.status_code == 404 and unknown.json()["ok"] is False


def test_simultaneous_validations_are_capped_by_api_max_workers(tmp_path: Path) -> None:
    # Ogni validazione apre più sessioni del modello: senza tetto le quote Bedrock finiscono.
    import asyncio

    import httpx

    class Counting:
        def __init__(self) -> None:
            self.active = 0
            self.peak = 0
            self.together = asyncio.Event()

        async def run(self, profile: str, request: Any) -> Any:
            self.active += 1
            self.peak = max(self.peak, self.active)
            if self.active == 2:
                self.together.set()
            await asyncio.wait_for(self.together.wait(), 5)  # le prime due stanno insieme
            await asyncio.sleep(0.02)  # una terza di troppo avrebbe il tempo di entrare
            self.active -= 1
            raise RuntimeError("basta contare")

    runner = Counting()
    env = Env(tmp_path, runner=runner, max_workers=2)

    async def upload(client: httpx.AsyncClient) -> int:
        files = {"file": ("ciclo.pdf", civil_pdf(), "application/pdf")}
        response = await client.post(
            f"{BASE}/upload", data={"is_dr": "false"}, files=files, headers=env.auth()
        )
        return response.status_code

    async def main() -> list[int]:
        transport = httpx.ASGITransport(app=env.client.app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            return list(await asyncio.gather(*(upload(client) for _ in range(5))))

    codes = asyncio.run(main())
    assert runner.peak == 2, codes


@pytest.mark.parametrize("route", ["ej200/upload", "upload", "validation"])
def test_files_are_read_only_when_the_validation_starts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, route: str
) -> None:
    # chi aspetta il turno non tiene i file in memoria; un file sbagliato si rifiuta comunque subito
    import asyncio

    import httpx
    from starlette.datastructures import UploadFile

    reads: list[str] = []
    read = UploadFile.read

    async def counted(self: UploadFile, size: int = -1) -> bytes:
        reads.append(self.filename or "")
        return await read(self, size)

    monkeypatch.setattr(UploadFile, "read", counted)

    async def main() -> None:
        started, free = asyncio.Event(), asyncio.Event()
        received: list[Any] = []

        class Busy:
            async def run(self, profile: str, request: Any) -> Any:
                received.append(request)
                started.set()
                await free.wait()
                raise RuntimeError("basta così")

        env = Env(tmp_path, runner=Busy(), max_workers=1)
        form = {"upload": {"is_dr": "false"}, "validation": {"civil_type": "MOS"}}.get(route, {})
        transport = httpx.ASGITransport(app=env.client.app, raise_app_exceptions=False)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:

            async def send(name: str, data: bytes) -> httpx.Response:
                files = [("file", (name, data, "application/pdf"))]
                if route.startswith("ej200"):
                    files.append(("dt_files", (f"dt-{name}", b"%PDF dt", "application/pdf")))
                return await client.post(
                    f"{BASE}/{route}", data=form, files=files, headers=env.auth()
                )

            first = asyncio.create_task(send("primo.pdf", b"%PDF uno"))
            await asyncio.wait_for(started.wait(), 5)
            before = list(reads)
            second = asyncio.create_task(send("secondo.pdf", b"%PDF due"))
            assert (await asyncio.wait_for(send("vuoto.pdf", b""), 5)).status_code == 400
            assert (await asyncio.wait_for(send("ciclo.txt", b"x"), 5)).status_code == 415
            assert reads == before and "primo.pdf" in before  # il secondo aspetta senza leggere
            free.set()
            await asyncio.wait_for(asyncio.gather(first, second), 5)
        assert [request.pdf_bytes for request in received] == [b"%PDF uno", b"%PDF due"]
        if route.startswith("ej200"):
            assert [s.data for r in received for s in r.technical_sheets] == [b"%PDF dt"] * 2

    asyncio.run(main())


# --- avvio --------------------------------------------------------------------------------


def test_the_knowledge_is_loaded_when_the_service_starts(tmp_path: Path) -> None:
    # MIGLIORIE B7: l'attesa del download sta all'avvio, non sulla prima validazione
    from fastapi.testclient import TestClient

    calls: list[str] = []
    env = Env(tmp_path, warmup=lambda: calls.append("preload"))
    assert calls == []
    with TestClient(env.app()) as client:
        assert calls == ["preload"]
        assert client.get(f"{BASE}/health").status_code == 200


def test_a_knowledge_that_cannot_be_read_stops_the_service_at_start(tmp_path: Path) -> None:
    from fastapi.testclient import TestClient

    from cycle_validation.errors import KnowledgeError

    def broken() -> None:
        raise KnowledgeError("targhe.json: campo `tag` mancante")

    env = Env(tmp_path, warmup=broken)
    with pytest.raises(KnowledgeError, match="targhe"), TestClient(env.app()):
        pass


def test_the_runner_preloads_the_knowledge_of_each_profile() -> None:
    import dataclasses

    from support import make_deps

    from cycle_validation.api.runner import PipelineRunner

    loaded: list[str] = []

    class Kb:
        def __init__(self, name: str) -> None:
            self.name = name

        def preload(self) -> None:
            loaded.append(self.name)

    deps, _ = make_deps()
    runner = PipelineRunner(lambda profile: dataclasses.replace(deps, kb=Kb(profile)))
    runner.preload(["mos", "dr", "ej200"])
    assert loaded == ["mos", "dr", "ej200"]


def test_a_broken_optional_profile_does_not_stop_the_others() -> None:
    """MG44: una conoscenza EJ200 non valida spegne solo EJ200; si riprova alla prima richiesta
    di EJ200 e, se è stata ripubblicata, il profilo torna attivo."""
    import asyncio
    import dataclasses

    from support import make_deps

    from cycle_validation.api.runner import PipelineRunner
    from cycle_validation.errors import KnowledgeError, ProfileUnavailableError

    state = {"ej200_ok": False}

    class Kb:
        def __init__(self, name: str) -> None:
            self.name = name

        def preload(self) -> None:
            if self.name == "ej200" and not state["ej200_ok"]:
                raise KnowledgeError("catalogo EJ200 non valido")

    deps, _ = make_deps()
    runner = PipelineRunner(lambda profile: dataclasses.replace(deps, kb=Kb(profile)))
    with pytest.raises(KnowledgeError):
        runner.preload(["mos", "ej200"])
    runner.preload(["mos", "dr", "ej200"], optional=["ej200"])
    assert runner.broken == {"ej200": "KnowledgeError"}
    with pytest.raises(ProfileUnavailableError, match="Gli altri profili funzionano"):
        asyncio.run(runner.run("ej200", None))  # type: ignore[arg-type]
    state["ej200_ok"] = True
    runner._check_available("ej200")
    assert runner.broken == {}


@pytest.mark.parametrize("sso", ["", "..", "a/b", "../altro", "a b"])
def test_a_user_that_cannot_be_an_s3_key_is_refused(sso: str) -> None:
    """Code review 11-12: l'SSO entra nelle chiavi S3 delle chat e dei feedback."""
    from chatbot_ai_sdk.auth import VerifiedUser

    from app_backend import ApiError, checked_user

    with pytest.raises(ApiError) as refused:
        checked_user(VerifiedUser(sso=sso, client_id="centralizer"))
    assert refused.value.status == 403
    assert (
        checked_user(VerifiedUser(sso="sso.utente@x", client_id="centralizer")).sso
        == "sso.utente@x"
    )


def test_a_full_queue_is_refused_at_once_only_when_a_limit_is_set(tmp_path: Path) -> None:
    """API_MAX_QUEUE: un posto e un'altra in attesa; la terza riceve 503 subito. Senza, aspettano."""
    import asyncio

    import httpx

    async def codes(max_queue: int | None) -> list[int]:
        free = asyncio.Event()

        class Busy:
            async def run(self, profile: str, request: Any) -> Any:
                await free.wait()
                raise IngestError("un file sbagliato")

        env = Env(tmp_path, runner=Busy(), max_workers=1, max_queue=max_queue)
        transport = httpx.ASGITransport(app=env.client.app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:

            async def upload() -> httpx.Response:
                files = {"file": ("ciclo.pdf", civil_pdf(), "application/pdf")}
                form = {"civil_type": "MOS"}
                url = f"{BASE}/validation"
                return await client.post(url, data=form, files=files, headers=env.auth())

            tasks = [asyncio.create_task(upload()) for _ in range(3)]
            done, _ = await asyncio.wait(tasks, timeout=0.5, return_when="FIRST_COMPLETED")
            assert len(done) == (0 if max_queue is None else 1)
            if done:
                assert "riprova tra poco" in done.pop().result().json()["error"]["message"]
            free.set()
            return sorted(response.status_code for response in await asyncio.gather(*tasks))

    assert asyncio.run(codes(1)) == [422, 422, 503]
    assert asyncio.run(codes(None)) == [422, 422, 422]


@pytest.mark.parametrize(
    ("error", "sent"),
    [(SourceUnavailableError("S3 giù"), [1]), (RuntimeError("x"), [1]), (IngestError("x"), [])],
)
def test_only_our_faults_are_counted_for_the_alarms(
    tmp_path: Path, error: Exception, sent: list[float]
) -> None:
    class Broken:
        async def run(self, profile: str, request: Any) -> Any:
            raise error

    env = Env(tmp_path, runner=Broken())
    files = {"file": ("ciclo.pdf", civil_pdf(), "application/pdf")}
    env.client.post(
        f"{BASE}/upload", data={"is_dr": "false"}, files=files, headers=env.auth("civile")
    )
    assert env.cloudwatch.sent("ValidationWithTechnicalError", 0.2 if not sent else 2) == sent
    assert len(env.cloudwatch.sent("QueueWait")) == 1
