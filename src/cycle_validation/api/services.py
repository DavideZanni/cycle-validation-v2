"""Quello che serve alle rotte di `app_backend.py`: configurazione, archivio, validazione,
metriche, orologio. In azienda li monta `production.py`; i test ne passano di finti."""

import uuid
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any, Protocol

from cycle_validation.api.settings import AppConfig
from cycle_validation.domain.report import Report
from cycle_validation.kb.stores import WritableObjectStore
from cycle_validation.pipeline import RunRequest


class ValidationRunner(Protocol):
    """Chi esegue una validazione per l'API (in produzione `PipelineRunner`)."""

    async def run(self, profile: str, request: RunRequest) -> Report:
        """Valida il ciclo con il profilo (`mos`, `dr`, `ej200`) e dà il report."""
        ...


class MetricsSink(Protocol):
    """Dove vanno le metriche del servizio (CloudWatch in produzione)."""

    def llm_cost(self, usd: float) -> None:
        """Registra il costo in dollari del modello per una validazione."""
        ...


class NullMetrics:
    """Metriche spente (test e PC)."""

    def llm_cost(self, usd: float) -> None:
        return None


@dataclass
class ApiServices:
    """Tutto quello che serve all'API."""

    config: AppConfig
    store: WritableObjectStore
    runner: ValidationRunner
    metrics: MetricsSink = field(default_factory=NullMetrics)
    clock: Callable[[], datetime] = lambda: datetime.now(UTC)
    new_id: Callable[[], str] = lambda: uuid.uuid4().hex
    # Chiamata una volta all'avvio, prima delle richieste: di solito `runner.preload(profili)`.
    # Se solleva, il servizio non parte e l'errore dice quale file.
    warmup: Callable[[], None] | None = None
    # La libreria `chatbot_ai_sdk.auth` per `auth: sdk` (None = si importa; i test ne passano
    # una finta).
    auth_library: Any = None
