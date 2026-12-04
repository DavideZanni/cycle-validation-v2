"""Modelli di richiesta e di risposta: stessi campi e stessi vincoli della v1.

Ogni rotta di `app_backend.py` dichiara il suo modello di risposta (`response_model`): FastAPI
controlla quello che esce e la forma resta quella che il frontend si aspetta. I campi
facoltativi delle risposte che non sono stati impostati non escono (`response_model_exclude_
unset`): così una risposta civile non ha `job_id` e una sessione salvata ha `id`."""

import re
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from cycle_validation.resolve.dr import selector_given

SESSION_ID = re.compile(r"^[A-Za-z0-9_-]{1,128}$")
YES = {"sì", "si", "yes", "true", "1", "y", "s"}
NO = {"no", "false", "0", "n"}


class ConversationRequest(BaseModel):
    """`answer` sì/no, oppure i selettori DR del passaggio successivo."""

    model_config = ConfigDict(extra="ignore")

    answer: str | None = None
    dr_serial_number: str | None = None
    dr_condition: Any = None

    @field_validator("answer")
    @classmethod
    def _known_answer(cls, value: str | None) -> str | None:
        if value is not None and value.strip().casefold() not in YES | NO:
            raise ValueError("La risposta deve essere sì o no.")
        return value

    @property
    def is_yes(self) -> bool | None:
        """Sì → True, no → False, nessuna risposta → None."""
        if self.answer is None:
            return None
        return self.answer.strip().casefold() in YES

    @property
    def has_selectors(self) -> bool:
        """Almeno uno dei selettori DR ha un valore (un segnaposto come `-` non conta, MG132)."""
        return selector_given(self.dr_serial_number) or selector_given(self.dr_condition)

    @model_validator(mode="after")
    def _selectors_need_dr(self) -> "ConversationRequest":
        if self.is_yes is False and self.has_selectors:
            raise ValueError("Con risposta no i selettori DR non sono ammessi.")
        # Serial number e condition sono facoltativi: il passo DR può arrivare con i due campi
        # vuoti (il frontend li manda anche così, se si toglie l'obbligo). Serve però che ci
        # siano almeno i nomi dei campi, altrimenti la richiesta non dice niente.
        dr_step = {"dr_serial_number", "dr_condition"} & self.model_fields_set
        if self.answer is None and not self.has_selectors and not dr_step:
            raise ValueError("Serve una risposta oppure i campi DR (anche vuoti).")
        return self


class ChatSession(BaseModel):
    """Sessione civile: `username` del body viene ricevuto ma l'owner è l'SSO verificato."""

    model_config = ConfigDict(extra="allow")

    id: str = Field(pattern=SESSION_ID.pattern)
    name: str
    username: str
    createdAt: str
    updatedAt: str
    useCase: str = "cv"
    messages: list[Any] = Field(default_factory=list)
    file_key: str | None = None


class Ej200Session(BaseModel):
    """Sessione EJ200: campi extra (`username`, `track`, ...) ignorati; li imposta il server."""

    model_config = ConfigDict(extra="ignore")

    id: str = Field(pattern=SESSION_ID.pattern)
    name: str
    createdAt: str
    updatedAt: str
    useCase: str = "ej200"
    messages: list[Any] = Field(default_factory=list)
    file_key: str | None = None  # il PDF della chat, come nel civile


class Ej200Feedback(BaseModel):
    """Il voto (su/giù) dell'utente su una validazione EJ200."""

    model_config = ConfigDict(extra="allow")

    sessionId: str = Field(pattern=SESSION_ID.pattern)
    vote: Literal["up", "down"]


# --- Risposte -----------------------------------------------------------------------------


class _Response(BaseModel):
    """Una risposta: niente campi in più di quelli dichiarati."""

    model_config = ConfigDict(extra="forbid")


class HealthResponse(_Response):
    """`/health`: sempre `{"status": "ok", "code": 200}`."""

    status: Literal["ok"]
    code: int


class FlowStartResponse(_Response):
    """La prima domanda del flusso (civile: è un DR?; EJ200: carica il ciclo)."""

    message: str


class DrChoiceResponse(_Response):
    """La risposta alla domanda DR: se è un DR e cosa chiedere dopo."""

    is_dr: bool
    next_message: str


class OkResponse(_Response):
    """Sessione EJ200 salvata (con il suo `id`) o cancellata, feedback salvato."""

    ok: bool
    id: str | None = None


class SessionSaved(_Response):
    """Chat civile salvata: come la v1 (`save_session`)."""

    status: Literal["success"]
    session_id: str


class SessionDeleted(_Response):
    """Chat civile cancellata: come la v1 (`delete_session`)."""

    status: Literal["success"]


class SessionList(_Response):
    """Le chat (civili o EJ200) dell'utente: come la v1, il frontend legge `sessions`."""

    sessions: list[dict[str, Any]]


class SessionOne(_Response):
    """Una chat (civile o EJ200): come la v1 (`get_single_session`)."""

    session: dict[str, Any]


class ValidationOutput(_Response):
    """Il risultato per il frontend: il nome del file e il JSON della v1 (`payload`)."""

    file_name: str
    payload: dict[str, Any] | None
    error: Any = None


class ValidationResult(_Response):
    """La risposta di una validazione, come `ValidationResult` della v1. Le rotte militari
    aggiungono `job_id` e `finished_at`."""

    state: Literal["succeeded", "failed"]
    result: ValidationOutput | None = None
    error: str | None = None
    error_info: dict[str, Any] | None = None
    job_id: str | None = None
    finished_at: str | None = None


class Choice(_Response):
    """Una scelta di un passo (per esempio MOS); `enabled` falso: si vede ma non si sceglie."""

    value: str
    label: str
    enabled: bool


class ChoiceStep(_Response):
    """Un passo delle scelte iniziali; `when` dice dopo quale scelta compare."""

    id: str
    label: str
    options: list[Choice]
    when: dict[str, str] | None = None


class ValidationOptions(_Response):
    """L'albero delle scelte iniziali (civile MOS o DR, militare) per il frontend."""

    steps: list[ChoiceStep]
