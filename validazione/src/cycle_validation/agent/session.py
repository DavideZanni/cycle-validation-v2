"""Porta verso il modello: una richiesta, un esito. Tutto il resto del codice dipende
da questa interfaccia, non dall'SDK del modello, e si testa senza rete."""

from enum import StrEnum
from pathlib import Path
from typing import Any, Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field

from cycle_validation.domain.check import Usage


class SessionStatus(StrEnum):
    """Come è finita una sessione: risposta, passi finiti, errore, risposta fuori schema."""

    OK = "ok"
    MAX_TURNS = "max_turns"
    ERROR = "error"
    INVALID_OUTPUT = "invalid_output"


class SessionRequest(BaseModel):
    """Una sessione isolata. `allowed_files` sono i soli file che l'agente può aprire."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    session_id: str
    system_prompt: str
    prompt: str
    output_schema: dict[str, Any]
    use_tools: bool = False
    allowed_files: tuple[Path, ...] = ()
    max_turns: int = 3
    # Ragionamento del modello per questa richiesta. None = quello delle impostazioni.
    effort: Literal["low", "medium", "high"] | None = None
    # Secondi di attesa per ogni risposta del modello. None = quelli di un controllo.
    timeout_s: float | None = None


class SessionOutcome(BaseModel):
    """L'esito di una sessione: la risposta (se c'è), l'errore, i costi, i tentativi."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    status: SessionStatus
    output: dict[str, Any] | None = None
    error: str = ""
    usage: Usage = Field(default_factory=Usage)
    attempts: int = 1


class AgentSession(Protocol):
    """La porta verso il modello: una richiesta, un esito (`direct_session.py`, finti nei test)."""

    async def run(self, request: SessionRequest) -> SessionOutcome: ...
