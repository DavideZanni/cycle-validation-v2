"""Modelli di richiesta e di risposta delle rotte di `app_backend.py`: stessi campi e stessi
vincoli della v1, quelli che il frontend usa.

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


class _Session(BaseModel):
    """Una chat come la manda il frontend. MG216: serve solo l'id. Se il salvataggio non riesce il
    frontend non lo dice, quindi un campo vuoto o in più non deve far perdere la chat."""

    model_config = ConfigDict(extra="allow")

    id: str = Field(pattern=SESSION_ID.pattern)
    name: str | None = None
    createdAt: str | int | float | None = None
    updatedAt: str | int | float | None = None
    messages: list[Any] | None = None
    file_key: str | None = None  # il PDF della chat

    def to_save(self, now: str) -> dict[str, Any]:
        """La chat da scrivere, con le date (il frontend le usa per l'elenco) e i messaggi."""
        data = self.model_dump()
        data["name"] = data["name"] or "Chat"
        data["createdAt"] = data["createdAt"] or now
        data["updatedAt"] = data["updatedAt"] or now
        data["messages"] = data["messages"] or []
        return data


class ChatSession(_Session):
    """Sessione civile: `username` del body viene ricevuto ma l'owner è l'SSO verificato."""

    username: str | None = None
    useCase: str = "cv"


class Ej200Session(_Session):
    """Sessione EJ200: `track` e `owner` li imposta il server."""

    useCase: str = "cv_ej200"  # il frontend mostra solo `cv` e `cv_ej200`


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
