import json
from typing import Any

import pytest

from cycle_validation.api_utils.ec2_to_s3 import CIVIL, EJ200, FeedbackStore, SessionStore
from cycle_validation.errors import SourceUnavailableError
from cycle_validation.kb.stores import InMemoryObjectStore, S3ObjectStore


def session(identifier: str, updated: str) -> dict[str, Any]:
    return {"id": identifier, "name": identifier, "updatedAt": updated, "messages": []}


def test_save_writes_active_and_complete_copy_at_the_documented_keys() -> None:
    store = InMemoryObjectStore()
    SessionStore(store, CIVIL).save("sso1", "s1", session("s1", "2026-01-01"))
    assert store.list_keys("") == [
        "Manufacturing AI/CycleValidationMemory/ChatSessions/sso1/s1.json",
        "Manufacturing AI/CycleValidationMemory/ChatSessionsComplete/sso1/s1.json",
    ]


def test_ej200_keys_live_under_their_own_prefix() -> None:
    store = InMemoryObjectStore()
    SessionStore(store, EJ200).save("sso1", "s1", session("s1", "x"))
    assert all("/EJ200/" in key for key in store.list_keys(""))


def test_delete_keeps_the_complete_copy() -> None:
    store = InMemoryObjectStore()
    sessions = SessionStore(store, CIVIL)
    sessions.save("sso1", "s1", session("s1", "x"))
    sessions.delete("sso1", "s1")
    assert sessions.get("sso1", "s1") is None
    assert len(store.list_keys("Manufacturing AI/CycleValidationMemory/ChatSessionsComplete/")) == 1


def test_list_is_per_owner_and_sorted_by_update() -> None:
    sessions = SessionStore(InMemoryObjectStore(), CIVIL)
    sessions.save("a", "old", session("old", "2026-01-01"))
    sessions.save("a", "new", session("new", "2026-02-01"))
    sessions.save("b", "other", session("other", "2026-03-01"))
    assert [s["id"] for s in sessions.list("a")] == ["new", "old"]
    assert sessions.get("a", "missing") is None


def test_one_object_per_feedback() -> None:
    store = InMemoryObjectStore()
    feedback = FeedbackStore(store, CIVIL)
    one = feedback.save("sso", "2026-11-13T10:00:00Z", "m1", {"vote": "up"})
    two = feedback.save("sso", "2026-11-13T10:00:01Z", "m2", {"vote": "down"})
    assert (
        one != two
        and len(store.list_keys("Manufacturing AI/CycleValidationMemory/Feedback/sso/")) == 2
    )
    assert json.loads(store.get_bytes(one)) == {"vote": "up"}


def test_write_failure_is_raised_not_swallowed() -> None:
    class Down:
        def put_object(self, **_: Any) -> None:
            raise TimeoutError

    with pytest.raises(SourceUnavailableError):
        FeedbackStore(S3ObjectStore(Down(), "b"), CIVIL).save("sso", "t", "i", {})


def test_the_s3_client_has_the_timeouts_of_the_other_services() -> None:
    from cycle_validation.api_utils.ec2_to_s3 import s3_client

    calls: list[tuple[str, dict[str, Any]]] = []

    class FakeBoto3:
        def client(self, service: str, **kwargs: Any) -> str:
            calls.append((service, kwargs))
            return "client"

    assert s3_client(FakeBoto3(), "eu-south-1") == "client"
    service, kwargs = calls[0]
    config = kwargs["config"]
    assert (service, kwargs["region_name"]) == ("s3", "eu-south-1")
    assert (config.connect_timeout, config.read_timeout) == (5, 20)
    assert config.retries == {"max_attempts": 3}


# --- MG216: una chat non deve sparire senza dirlo


class _Picky(InMemoryObjectStore):
    """S3 che non lascia scrivere o leggere le chiavi con un certo testo dentro."""

    def __init__(self, *refused: str) -> None:
        super().__init__()
        self.refused = refused

    def _check(self, key: str) -> None:
        if any(text in key for text in self.refused):
            raise SourceUnavailableError("S3 non raggiungibile (ClientError).")

    def put_bytes(self, key: str, data: bytes) -> None:
        self._check(key)
        super().put_bytes(key, data)

    def get_bytes(self, key: str) -> bytes:
        self._check(key)
        return super().get_bytes(key)


def test_a_broken_chat_does_not_hide_the_others() -> None:
    store = InMemoryObjectStore()
    sessions = SessionStore(store, EJ200)
    sessions.save("sso1", "buona", session("buona", "2026-01-01"))
    store.put(f"{EJ200}/ChatSessions/sso1/rotta.json", "{non è json")
    store.put(f"{EJ200}/ChatSessions/sso1/lista.json", "[]")
    assert [item["id"] for item in sessions.list("sso1")] == ["buona"]


def test_a_chat_that_cannot_be_read_is_skipped_but_s3_down_is_an_error() -> None:
    store = _Picky()
    sessions = SessionStore(store, CIVIL)
    for name in ("a", "b"):
        sessions.save("sso1", name, session(name, "2026-01-01"))
    store.refused = ("/a.json",)
    assert [item["id"] for item in sessions.list("sso1")] == ["b"]
    store.refused = ("ChatSessions/",)
    with pytest.raises(SourceUnavailableError):
        sessions.list("sso1")


def test_the_chat_is_saved_even_without_the_complete_copy() -> None:
    sessions = SessionStore(_Picky("ChatSessionsComplete/"), CIVIL)
    assert sessions.save("sso1", "s1", session("s1", "2026-01-01")) > 0
    assert sessions.get("sso1", "s1") is not None
    with pytest.raises(SourceUnavailableError):  # la chat vera non scritta resta un errore
        SessionStore(_Picky("ChatSessions/"), CIVIL).save("sso1", "s1", {})
