"""Modelli di richiesta e di risposta delle rotte di `app_backend.py`.

Ogni rotta dichiara il suo modello di risposta (`response_model`): FastAPI controlla quello che
esce e la forma resta quella che il frontend si aspetta. I campi facoltativi delle risposte che
non sono stati impostati non escono (`response_model_exclude_unset`)."""

import re
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

SESSION_ID = re.compile(r"^[A-Za-z0-9_-]{1,128}$")


class ChatSession(BaseModel):
    """Una chat: `username` del body viene ricevuto ma il proprietario è l'SSO verificato."""

    model_config = ConfigDict(extra="allow")

    id: str = Field(pattern=SESSION_ID.pattern)
    name: str
    username: str
    createdAt: str
    updatedAt: str
    useCase: str = "cv"
    messages: list[Any] = Field(default_factory=list)
    file_key: str | None = None


class FeedbackRequest(BaseModel):
    """Il voto (su/giù) dell'utente su una validazione, civile o militare. `username` del body
    viene ignorato: il proprietario è l'SSO verificato."""

    model_config = ConfigDict(extra="ignore")

    sessionId: str = Field(pattern=SESSION_ID.pattern)
    vote: Literal["up", "down"]
    cycleId: str | None = None
    messageId: str | None = None
    feedbackText: str | None = None
    timestamp: str | None = None


# --- Risposte -----------------------------------------------------------------------------


class _Response(BaseModel):
    """Una risposta: niente campi in più di quelli dichiarati."""

    model_config = ConfigDict(extra="forbid")


class HealthResponse(_Response):
    """`/health`: sempre `{"status": "ok", "code": 200}`."""

    status: Literal["ok"]
    code: int


class SessionSaved(_Response):
    """Chat salvata: come gli altri backend."""

    status: Literal["success"]
    session_id: str


class SessionDeleted(_Response):
    """Chat cancellata: come gli altri backend."""

    status: Literal["success"]


class FeedbackSaved(_Response):
    """Feedback salvato: la stessa risposta degli altri backend chatbot."""

    status: Literal["success"]
    message: str
    feedback_id: str


class SessionList(_Response):
    """Le chat dell'utente: il frontend legge `sessions`."""

    sessions: list[dict[str, Any]]


class SessionOne(_Response):
    """Una chat: il frontend legge `session`."""

    session: dict[str, Any]


class ValidationOutput(_Response):
    """Il risultato per il frontend: il nome del file e il JSON della v1 (`payload`)."""

    file_name: str
    payload: dict[str, Any] | None
    error: Any = None


class ValidationResult(_Response):
    """La risposta di una validazione riuscita, come `ValidationResult` della v1, con `job_id`
    e `finished_at`. Gli errori non passano da qui: escono come codici HTTP (`{"detail"}`);
    `error` ed `error_info` restano `null` per la forma che il frontend conosce."""

    state: Literal["succeeded"]
    result: ValidationOutput | None = None
    error: str | None = None
    error_info: dict[str, Any] | None = None
    job_id: str | None = None
    finished_at: str | None = None
