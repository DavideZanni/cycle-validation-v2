import sqlite3
from typing import Any

import pytest

from cycle_validation.errors import SourceUnavailableError
from cycle_validation.services.redshift import (
    connection_failure,
    fetch_active_machines,
    redshift_machine_registry,
    secret_connection,
)

QUERY = "SELECT work_center_cd FROM work_centers WHERE work_center_usage_cd = 'TO'"


def connect_factory(rows: list[tuple[Any, ...]]) -> Any:
    calls = {"n": 0}

    def connect() -> sqlite3.Connection:
        calls["n"] += 1
        db = sqlite3.connect(":memory:")
        db.execute("CREATE TABLE work_centers (work_center_cd TEXT, work_center_usage_cd TEXT)")
        db.executemany("INSERT INTO work_centers VALUES (?, ?)", rows)
        return db

    connect.calls = calls  # type: ignore[attr-defined]
    return connect


ROWS = [("TM-1001", "TO"), ("TM-2002", "TO"), ("TM-3003", "XX"), (None, "TO")]


def test_only_usage_to_machines_are_returned() -> None:
    assert fetch_active_machines(connect_factory(ROWS), QUERY) == ["TM-1001", "TM-2002"]


def test_registry_loads_once_and_answers_exactly() -> None:
    connect = connect_factory(ROWS)
    registry = redshift_machine_registry(connect, QUERY)
    assert registry.is_active(" tm-1001")
    assert not registry.is_active("TM-3003")
    assert connect.calls["n"] == 1


def test_unreachable_database_is_source_unavailable_and_retried() -> None:
    state = {"up": False}

    def connect() -> sqlite3.Connection:
        if not state["up"]:
            raise ConnectionError("giù")
        return connect_factory(ROWS)()

    now = [0.0]
    registry = redshift_machine_registry(connect, QUERY, clock=lambda: now[0])
    with pytest.raises(SourceUnavailableError):
        registry.is_active("TM-1001")
    state["up"] = True
    # si riprova dopo la pausa (RETRY_AFTER_S), non a ogni targa
    with pytest.raises(SourceUnavailableError):
        registry.is_active("TM-1001")
    now[0] = 61.0
    assert registry.is_active("TM-1001")


def test_bad_query_is_source_unavailable() -> None:
    with pytest.raises(SourceUnavailableError):
        fetch_active_machines(connect_factory(ROWS), "SELECT * FROM niente")


def test_an_empty_active_list_is_a_technical_failure_not_all_machines_inactive() -> None:
    # una query che non restituisce nessuna macchina (tabella sbagliata, permessi) non prova
    # che tutte le macchine sono inattive: l'esito deve restare un warning tecnico
    registry = redshift_machine_registry(connect_factory([("TM-3003", "XX")]), QUERY)
    with pytest.raises(SourceUnavailableError):
        registry.is_active("TM-1001")


def test_the_active_list_is_refreshed_after_its_time_to_live() -> None:
    rows = [("TM-1001", "TO")]
    now = {"t": 0.0}
    registry = redshift_machine_registry(
        connect_factory(rows), QUERY, ttl_s=60.0, clock=lambda: now["t"]
    )
    assert not registry.is_active("TM-2002")
    rows.append(("TM-2002", "TO"))
    now["t"] = 59.0
    assert not registry.is_active("TM-2002")  # ancora in cache
    now["t"] = 61.0
    assert registry.is_active("TM-2002")


class InterfaceError(Exception):
    """Come quella di redshift_connector: il primo argomento è il messaggio del server o una
    frase fissa, il secondo l'errore di rete."""


SERVER = {"S": "FATAL", "C": "28000", "M": 'password authentication failed for user "utente-x"'}


@pytest.mark.parametrize(
    ("exc", "expected"),
    [
        (InterfaceError(SERVER), "il server rifiuta l'accesso: utente o password (codice 28000)"),
        (InterfaceError({"C": "XX000"}), "il server risponde con il codice XX000"),
        (InterfaceError({"C": "42P01"}), "tabella non trovata in questo database (codice 42P01)"),
        (
            InterfaceError("communication error", ConnectionResetError("host-x")),
            "communication error: ConnectionResetError",
        ),
        (
            InterfaceError("Server refuses SSL"),
            "Server refuses SSL: chiude subito (Redshift in pausa o spento) o è senza SSL",
        ),
    ],
)
def test_the_connection_failure_says_why_without_host_or_user(
    exc: Exception, expected: str
) -> None:
    def connect() -> Any:
        raise exc

    with pytest.raises(SourceUnavailableError) as raised:
        fetch_active_machines(connect, QUERY)
    message = str(raised.value)
    assert f"(InterfaceError, {expected})." in message
    assert "utente-x" not in message and "host-x" not in message


def test_an_unknown_failure_shows_only_its_type() -> None:
    assert connection_failure(InterfaceError("Unable to determine ip for host host-x")) == (
        "InterfaceError"
    )


def test_an_aws_failure_shows_only_its_code() -> None:
    """Il secret di Redshift non leggibile dal servizio: il codice AWS, mai il messaggio."""

    class ClientError(Exception):
        def __init__(self, message: str) -> None:
            super().__init__(message)
            self.response = {"Error": {"Code": "AccessDeniedException", "Message": message}}

    assert connection_failure(ClientError("arn:aws:conto-x")) == (
        "ClientError: AccessDeniedException"
    )


def test_the_failure_says_port_and_ssl_without_host() -> None:
    """12-12: in QA «Server refuses SSL»; la v1 usa la porta 5439 e l'SSL di serie. Il motivo
    dice porta e SSL usati, mai l'host."""

    class Driver:
        @staticmethod
        def connect(**kwargs: Any) -> Any:
            raise InterfaceError("Server refuses SSL")

    connect = secret_connection(
        lambda: {"host": "host-x", "port": "5440", "username": "utente-x"}, Driver, "dwh"
    )
    with pytest.raises(SourceUnavailableError) as raised:
        fetch_active_machines(connect, QUERY)
    message = str(raised.value)
    assert "Server refuses SSL: chiude subito" in message
    assert "; porta 5440 dal secret, con SSL)." in message
    assert "host-x" not in message and "utente-x" not in message
