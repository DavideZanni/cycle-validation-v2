"""Report di un run: metadati, ciclo, esiti, conteggi, tempi, consumi, diagnostica."""

from datetime import datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from cycle_validation.domain.check import CheckResult, Usage
from cycle_validation.domain.cycle import Cycle


class CycleStatus(StrEnum):
    """Lo stato della validazione: completa, bloccata da un controllo, parziale (guasti)."""

    COMPLETO = "completo"
    BLOCCATO = "bloccato"
    PARZIALE = "parziale"


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


# Le note sui cartellini operativi caricati (lavaggio, 15-12): non sono guasti, il frontend
# le mostra com'è nel riquadro in alto (senza nomi di file né codici)
SHEET_STAGE = "cartellino"
# MG260: lo stesso per i documenti (RN, RI, RDR) caricati con il ciclo
DOCUMENT_STAGE = "documento"
NOTE_STAGES = (DOCUMENT_STAGE, SHEET_STAGE)


class PipelineError(_Strict):
    """Guasto tecnico non bloccante. Non contiene testo del ciclo né dei documenti."""

    stage: str
    target: str = ""
    message: str


class RunMeta(_Strict):
    """I dati della validazione: quando, quale PDF, profilo, conoscenza, modello, prompt."""

    run_id: str
    started_at: datetime
    pdf_name: str
    pdf_sha256: str
    profile: str
    # il tipo scelto dall'utente, se era sbagliato e si è continuato con quello giusto
    chosen_profile: str | None = None
    selectors: dict[str, Any] = Field(default_factory=dict)
    # MG185: la sigla del tipo di ogni fonte, nello stesso ordine (None se non si sa)
    source_kinds: list[str | None] = Field(default_factory=list)
    knowledge_version: str
    model: str
    prompt_version: str
    tool_version: str


class Counts(_Strict):
    """Quanti esiti per tipo, per l'intestazione del report."""

    total: int = 0
    corretto: int = 0
    warning: int = 0
    # i WARNING divisi per tipo (H15): «da guardare» + «non controllabili» = `warning`
    warning_da_guardare: int = 0
    warning_non_controllabili: int = 0
    errato: int = 0
    non_applicabile: int = 0
    errors_ratio: float = 0.0


class Report(_Strict):
    """Il risultato di una validazione: ciclo, esiti, conteggi, tempi, costi, guasti."""

    meta: RunMeta
    status: CycleStatus
    cycle: Cycle
    results: list[CheckResult]
    counts: Counts
    timings_ms: dict[str, int] = Field(default_factory=dict)
    usage: Usage = Field(default_factory=Usage)
    pipeline_errors: list[PipelineError] = Field(default_factory=list)
    session_modes: dict[str, int] = Field(default_factory=dict)
