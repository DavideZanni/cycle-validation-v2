"""Le rotte di `app_backend.py`: accesso (middleware veri dell'SDK), le stesse rotte per cicli
civili (`/cycle_validation`) e militari (`/cycle_validation/ej200`), errori uguali per tutti e
due, sessioni, feedback, health, limiti e avvio."""

import json
from pathlib import Path
from typing import Any

import pytest
from api_support import TOKENS, Env, FailingStore, civil_pdf, ej200_pdf, recorded, same_shape

BASE = "/cycle_validation"
MILITARY = f"{BASE}/ej200"
MEMORY = "Manufacturing AI/CycleValidationMemory"


def validate(
    env: Env,
    who: str = "civile",
    file: tuple[str, bytes] | None = None,
    base: str = BASE,
    **form: str | None,
) -> Any:
    """`POST {base}/validation`; sul civile di default un ciclo MOS."""
    name, data = file or ("ciclo.pdf", civil_pdf())
    fields = {"civil_type": "mos", **form} if base == BASE else form
    return env.client.post(
        f"{base}/validation?session_id=s1",
        data={key: value for key, value in fields.items() if value is not None},
        files={"file": (name, data, "application/pdf")},
        headers=env.auth(who),
    )


def validate_military(
    env: Env, who: str = "ej200", data: bytes | None = None, **form: str | None
) -> Any:
    pdf = ej200_pdf() if data is None else data
    return validate(env, who, ("ciclo.pdf", pdf), base=MILITARY, **form)


class Boom:
    """Pipeline che fallisce con un messaggio che non deve uscire dal servizio."""

    async def run(self, profile: str, request: Any) -> Any:
        raise RuntimeError("segreto interno 46,00 mm")


@pytest.fixture
def env(tmp_path: Path) -> Env:
    return Env(tmp_path)


# --- accesso ------------------------------------------------------------------------------


def test_the_three_sdk_middlewares_wrap_the_routes_in_the_standard_order(env: Env) -> None:
    names = [middleware.cls.__name__ for middleware in env.app().user_middleware]
    # il primo è il più esterno: CORS, token, permessi, poi metriche ed errori imprevisti
    assert names[:3] == ["CORSMiddleware", "AuthMiddleware", "ServiceAccessMiddleware"]


def test_health_is_public_and_matches_the_recorded_response(env: Env) -> None:
    response = env.client.get(f"{BASE}/health")
    assert response.status_code == 200
    assert response.json() == recorded("health.json")
    assert env.client.get(f"{MILITARY}/health").status_code == 401  # una sola, pubblica


def test_without_a_valid_token_it_is_401(env: Env) -> None:
    assert env.client.get(f"{BASE}/sessions/x").status_code == 401
    bad = {"Authorization": "Bearer sconosciuto"}
    assert env.client.get(f"{MILITARY}/sessions/x", headers=bad).status_code == 401


def test_a_user_without_cv_or_cv_ej200_is_403(env: Env) -> None:
    for base in (BASE, MILITARY):
        assert env.client.get(f"{base}/sessions/x", headers=env.auth("altro")).status_code == 403


def test_every_military_route_needs_cv_ej200_and_cv_ej200_also_opens_civil(env: Env) -> None:
    """Il permesso lo controlla il middleware per tutto `/ej200`: nessuna rotta può dimenticarlo."""
    civil_only = env.auth("civile")
    for method, path in (
        ("GET", "/sessions/x"),
        ("GET", "/sessions/x/s1"),
        ("POST", "/sessions"),
        ("DELETE", "/sessions/s1"),
        ("POST", "/feedback"),
        ("POST", "/validation"),
    ):
        response = env.client.request(method, f"{MILITARY}{path}", headers=civil_only)
        assert response.status_code == 403, path
    assert validate_military(env, who="ej200").status_code == 200
    assert validate_military(env, who="tutto").status_code == 200
    assert validate(env, who="ej200").status_code == 200


def test_permissions_that_cannot_be_read_are_503(env: Env) -> None:
    env.permissions.available = False
    assert env.client.get(f"{BASE}/sessions/x", headers=env.auth()).status_code == 503


# --- validazione civile -------------------------------------------------------------------


def test_civil_validation_matches_the_recorded_shape_and_sends_metrics(env: Env) -> None:
    # Il client resta aperto fino ai controlli: `RequestDuration` parte dopo la risposta, e con
    # un client chiuso il suo invio può essere annullato prima di arrivare (succedeva su Windows).
    with env.client:
        response = validate(env)
        assert response.status_code == 200, response.text
        body = response.json()
        assert not same_shape(body, recorded("upload_success_civil.json"))
        assert body["state"] == "succeeded" and body["result"]["file_name"] == "ciclo.pdf"
        assert body["job_id"] and body["finished_at"].endswith("+00:00")
        payload = body["result"]["payload"]
        assert payload["cycle_errors_count"] == 3
        assert 0 <= payload["cycle_errors_count_perc"] <= 1
        cost = env.cloudwatch.sent("llmInvokationCost")
        assert len(cost) == 1 and cost[0] > 0
        assert env.cloudwatch.sent("ConversationRequestCount") == [1]
        assert len(env.cloudwatch.sent("RequestDuration")) == 1


def test_file_rejections_keep_their_codes(env: Env) -> None:
    assert validate(env, file=("a.txt", b"x")).status_code == 415
    assert validate(env, file=("a.pdf", b"")).status_code == 400
    junk = validate(env, file=("a.pdf", b"non pdf"))
    assert junk.status_code == 415 and "detail" in junk.json()


@pytest.mark.parametrize(
    "form",
    [
        {"civil_type": None},
        {"civil_type": "navale"},
        {"civil_type": "mos", "dr_serial_number": "SN-DEMO-001", "dr_condition": "1"},
        {"civil_type": "dr", "dr_condition": "uno"},
    ],
)
def test_civil_type_and_dr_selectors_are_checked(env: Env, form: dict[str, Any]) -> None:
    response = validate(env, **form)
    assert response.status_code == 422 and response.json()["detail"]


@pytest.mark.parametrize(
    "form",
    [
        {"civil_type": "dr"},
        {"civil_type": "dr", "dr_serial_number": "SN-DEMO-001"},
        {"civil_type": "dr", "dr_serial_number": "SN-DEMO-001", "dr_condition": "1"},
        {"civil_type": "dr", "dr_serial_number": "SN-DEMO-001", "dr_condition": "1,2"},
        {"civil_type": "dr", "dr_serial_number": "SN-DEMO-001", "dr_condition": "[1,2]"},
    ],
)
def test_dr_selectors_are_optional_and_accept_every_format(env: Env, form: dict[str, str]) -> None:
    response = validate(env, **form)
    assert response.status_code == 200, response.text
    assert response.json()["state"] == "succeeded"


def test_blocked_dr_is_reported_in_the_payload(env: Env) -> None:
    response = validate(env, civil_type="dr", dr_serial_number="SN-DEMO-002", dr_condition="1,2")
    payload = response.json()["result"]["payload"]
    assert payload["drRecommendationFeedback"].startswith("Riparazione non prevista dal DR:")
    assert payload["cycle_status"] == "bloccato"


def test_image_without_a_transcriber_is_415(env: Env) -> None:
    from test_document_ingest import png_bytes

    response = validate(env, file=("foto.PNG", png_bytes()))
    assert response.status_code == 415
    assert "trascrittore" in response.json()["detail"]


# --- validazione militare -----------------------------------------------------------------


def test_military_validation_matches_the_recorded_shape(env: Env) -> None:
    response = validate_military(env)
    assert response.status_code == 200, response.text
    body = response.json()
    assert not same_shape(body, recorded("upload_success_ej200.json"))
    assert body["result"]["payload"]["operations"][0]["schedaFeedback"] == "N/A"


def test_military_rejections(env: Env) -> None:
    from pdf_factory import build_pdf

    assert validate_military(env, data=build_pdf(["Documento qualsiasi " * 10])).status_code == 422
    assert validate_military(env, data=b"x" * 300).status_code == 415
    assert validate_military(env, data=b"").status_code == 400
    assert validate_military(env, civil_type="mos").status_code == 422
    selectors = {"dr_serial_number": "SN-DEMO-001", "dr_condition": "1"}
    assert validate_military(env, **selectors).status_code == 422


def test_military_kill_switch_is_501(tmp_path: Path) -> None:
    assert validate_military(Env(tmp_path, ej200_enabled=False)).status_code == 501


# --- errori uguali per civili e militari ---------------------------------------------------


@pytest.mark.parametrize("base", [BASE, MILITARY])
def test_an_unexpected_error_is_500_and_only_its_type_is_logged(
    tmp_path: Path, caplog: pytest.LogCaptureFixture, base: str
) -> None:
    env = Env(tmp_path, runner=Boom())
    with caplog.at_level("DEBUG", logger="app_backend"):
        response = validate(env) if base == BASE else validate_military(env)
    assert response.status_code == 500
    assert response.json() == {"detail": "Errore interno."}
    assert "RuntimeError" in caplog.text and "segreto" not in caplog.text


@pytest.mark.parametrize("base", [BASE, MILITARY])
def test_knowledge_unavailable_is_503(tmp_path: Path, base: str) -> None:
    from cycle_validation.errors import KnowledgeError

    class Down:
        async def run(self, profile: str, request: Any) -> Any:
            raise KnowledgeError("knowledge base non caricabile")

    env = Env(tmp_path, runner=Down())
    response = validate(env) if base == BASE else validate_military(env)
    assert response.status_code == 503
    assert response.json() == {"detail": "knowledge base non caricabile"}


@pytest.mark.parametrize("base", [BASE, MILITARY])
def test_extraction_failure_is_422_with_its_message(tmp_path: Path, base: str) -> None:
    from cycle_validation.errors import ExtractionError

    class NoOperations:
        async def run(self, profile: str, request: Any) -> Any:
            raise ExtractionError("Il ciclo estratto non contiene operazioni.")

    env = Env(tmp_path, runner=NoOperations())
    response = validate(env) if base == BASE else validate_military(env)
    assert response.status_code == 422
    assert response.json() == {"detail": "Il ciclo estratto non contiene operazioni."}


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


def test_session_lifecycle_uses_the_verified_sso(env: Env) -> None:
    headers = env.auth("civile")
    saved = env.client.post(f"{BASE}/sessions", json=session_body(), headers=headers)
    assert saved.json() == {"status": "success", "session_id": "s1"}
    keys = env.store.list_keys("")
    assert f"{MEMORY}/ChatSessions/sso-civile/s1.json" in keys
    assert f"{MEMORY}/ChatSessionsComplete/sso-civile/s1.json" in keys
    listed = env.client.get(f"{BASE}/sessions/chiunque", headers=headers).json()
    assert [s["id"] for s in listed["sessions"]] == ["s1"]
    one = env.client.get(f"{BASE}/sessions/chiunque/s1", headers=headers).json()
    assert one["session"]["useCase"] == "cv"
    assert env.client.get(f"{BASE}/sessions/x/nope", headers=headers).status_code == 404
    deleted = env.client.delete(f"{BASE}/sessions/s1?username=altro", headers=headers)
    assert deleted.json() == {"status": "success"}
    assert env.client.get(f"{BASE}/sessions/x", headers=headers).json() == {"sessions": []}
    assert f"{MEMORY}/ChatSessionsComplete/sso-civile/s1.json" in env.store.list_keys("")


def test_military_sessions_live_apart_and_follow_the_permission(
    env: Env, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Le chat militari stanno sotto `EJ200/` su S3 (dove sono già le vecchie) e si vedono solo
    dalle rotte `/ej200`, che chiedono `cv_ej200`."""
    headers = env.auth("ej200")
    body = session_body("m1", useCase="cv")  # il `useCase` del client non conta
    assert env.client.post(f"{MILITARY}/sessions", json=body, headers=headers).status_code == 200
    env.client.post(f"{BASE}/sessions", json=session_body("c1"), headers=headers)
    assert f"{MEMORY}/EJ200/ChatSessions/sso-ej/m1.json" in env.store.list_keys("")
    military = env.client.get(f"{MILITARY}/sessions/x", headers=headers).json()["sessions"]
    civil = env.client.get(f"{BASE}/sessions/x", headers=headers).json()["sessions"]
    assert [s["id"] for s in military] == ["m1"] and [s["id"] for s in civil] == ["c1"]
    assert env.client.get(f"{BASE}/sessions/x/m1", headers=headers).status_code == 404

    # lo stesso utente perde `cv_ej200`: le chat militari non si aprono più
    monkeypatch.setitem(TOKENS, "ej200", ("sso-ej", frozenset({"cv"})))
    assert env.client.get(f"{MILITARY}/sessions/x", headers=headers).status_code == 403
    assert env.client.get(f"{MILITARY}/sessions/x/m1", headers=headers).status_code == 403
    assert env.client.get(f"{BASE}/sessions/x/c1", headers=headers).status_code == 200


def test_another_user_never_sees_the_session(env: Env) -> None:
    env.client.post(f"{BASE}/sessions", json=session_body(), headers=env.auth("civile"))
    other = env.auth("ej200")
    assert env.client.get(f"{BASE}/sessions/sso-civile", headers=other).json() == {"sessions": []}
    assert env.client.get(f"{BASE}/sessions/sso-civile/s1", headers=other).status_code == 404


def test_sessions_are_listed_by_updated_at_with_the_legacy_fallback(env: Env) -> None:
    old = session_body("vecchia", updatedAt="2026-11-01T00:00:00Z")
    legacy = {k: v for k, v in session_body("v1").items() if k != "updatedAt"}
    legacy["updated_at"] = "2026-11-20T00:00:00Z"
    for body in (old, legacy, session_body("nuova", updatedAt="2026-12-01T00:00:00Z")):
        env.store.put_bytes(
            f"{MEMORY}/ChatSessions/sso-civile/{body['id']}.json", json.dumps(body).encode()
        )
    listed = env.client.get(f"{BASE}/sessions/x", headers=env.auth("civile")).json()
    assert [s["id"] for s in listed["sessions"]] == ["nuova", "v1", "vecchia"]


@pytest.mark.parametrize("body", [session_body("a b"), {"id": "x"}, {"id": 1}])
def test_a_bad_session_body_is_422(env: Env, body: dict[str, Any]) -> None:
    response = env.client.post(f"{BASE}/sessions", json=body, headers=env.auth("civile"))
    assert response.status_code == 422


def test_a_bad_session_id_is_refused(env: Env) -> None:
    headers = env.auth("civile")
    assert env.client.get(f"{BASE}/sessions/u/bad id!", headers=headers).status_code == 422
    assert env.client.delete(f"{BASE}/sessions/a..b", headers=headers).status_code == 422
    bad_query = env.client.post(
        f"{BASE}/validation?session_id=a/b",
        data={"civil_type": "mos"},
        files={"file": ("ciclo.pdf", civil_pdf(), "application/pdf")},
        headers=headers,
    )
    assert bad_query.status_code == 422


# --- feedback -----------------------------------------------------------------------------


def test_feedback_is_one_object_per_vote_with_the_standard_answer(env: Env) -> None:
    headers = env.auth("civile")
    for message, vote in (("m1", "up"), ("m2", "down")):
        body = {"sessionId": "s1", "cycleId": "c", "vote": vote, "messageId": message}
        response = env.client.post(
            f"{BASE}/feedback", json=body | {"username": "x"}, headers=headers
        )
        assert response.json() == {
            "status": "success",
            "message": "Feedback received and saved",
            "feedback_id": message,
        }
    keys = env.store.list_keys(f"{MEMORY}/Feedback/sso-civile/")
    records = [json.loads(env.store.get_bytes(k)) for k in keys]
    assert sorted(r["vote"] for r in records) == ["negative", "positive"]
    assert {r["sso"] for r in records} == {"sso-civile"} and "username" not in records[0]


def test_military_feedback_is_stored_apart(env: Env) -> None:
    body = {"sessionId": "s1", "vote": "up", "messageId": "m1"}
    response = env.client.post(f"{MILITARY}/feedback", json=body, headers=env.auth("ej200"))
    assert response.status_code == 200
    assert len(env.store.list_keys(f"{MEMORY}/EJ200/Feedback/sso-ej/")) == 1
    assert env.store.list_keys(f"{MEMORY}/Feedback/") == []


@pytest.mark.parametrize(
    "body", [{"sessionId": "s1", "vote": "boh"}, {"vote": "up"}, {"sessionId": "a b", "vote": "up"}]
)
def test_a_bad_feedback_is_422(env: Env, body: dict[str, Any]) -> None:
    assert env.client.post(f"{BASE}/feedback", json=body, headers=env.auth()).status_code == 422


def test_feedback_write_failure_is_503_not_a_success(tmp_path: Path) -> None:
    env = Env(tmp_path, store=FailingStore())
    body = {"sessionId": "s1", "vote": "up"}
    response = env.client.post(f"{BASE}/feedback", json=body, headers=env.auth())
    assert response.status_code == 503 and "detail" in response.json()


# --- limiti e messaggi --------------------------------------------------------------------


def test_an_upload_over_the_service_limit_is_413_before_any_processing(tmp_path: Path) -> None:
    class Recording:
        calls = 0

        async def run(self, profile: str, request: Any) -> Any:
            Recording.calls += 1

    env = Env(tmp_path, runner=Recording(), max_upload_bytes=1000)
    response = validate(env, file=("ciclo.pdf", b"%PDF-1.4 " + b"x" * 2000))
    assert response.status_code == 413 and Recording.calls == 0


def test_an_unexpected_failure_outside_the_validation_is_500_without_its_text(
    tmp_path: Path,
) -> None:
    class BrokenStore(FailingStore):
        def list_keys(self, prefix: str) -> list[str]:
            raise ValueError("contenuto riservato della sessione")

    env = Env(tmp_path, store=BrokenStore())
    response = env.client.get(f"{BASE}/sessions/x", headers=env.auth("civile"))
    assert response.status_code == 500
    assert response.json() == {"detail": "Errore interno."}


def test_simultaneous_validations_are_capped_by_api_max_workers(tmp_path: Path) -> None:
    # Ogni validazione apre più sessioni del modello: senza tetto le quote Bedrock finiscono.
    import asyncio

    import httpx

    class Counting:
        def __init__(self) -> None:
            self.active = 0
            self.peak = 0

        async def run(self, profile: str, request: Any) -> Any:
            self.active += 1
            self.peak = max(self.peak, self.active)
            await asyncio.sleep(0.05)
            self.active -= 1
            raise RuntimeError("basta contare")

    runner = Counting()
    env = Env(tmp_path, runner=runner, max_workers=2)

    async def upload(client: httpx.AsyncClient) -> int:
        files = {"file": ("ciclo.pdf", civil_pdf(), "application/pdf")}
        response = await client.post(
            f"{BASE}/validation", data={"civil_type": "mos"}, files=files, headers=env.auth()
        )
        return response.status_code

    async def main() -> list[int]:
        transport = httpx.ASGITransport(app=env.client.app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            return list(await asyncio.gather(*(upload(client) for _ in range(5))))

    codes = asyncio.run(main())
    assert runner.peak == 2, codes


def test_every_route_declares_its_response_model_and_exists_under_both_prefixes(
    env: Env,
) -> None:
    from fastapi.routing import APIRoute

    from app_backend import router

    routes = [route for route in router.routes if isinstance(route, APIRoute)]
    shared = sorted((route.path, *route.methods) for route in routes)
    assert shared == [
        ("/feedback", "POST"),
        ("/sessions", "POST"),
        ("/sessions/{session_id}", "DELETE"),
        ("/sessions/{username}", "GET"),
        ("/sessions/{username}/{session_id}", "GET"),
        ("/validation", "POST"),
    ]
    assert [route.path for route in routes if route.response_model is None] == []
    for base in (BASE, MILITARY):
        response = env.client.get(f"{base}/sessions/x", headers=env.auth("tutto"))
        assert response.status_code == 200, base


# --- avvio --------------------------------------------------------------------------------


def test_the_knowledge_is_loaded_when_the_service_starts(tmp_path: Path) -> None:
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
