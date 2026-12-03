"""Metrica di costo su CloudWatch, come `cloudWatchMetrics.py` degli altri servizi: il costo del
modello di ogni validazione. Riceve un client già costruito (boto3 non è importato qui)."""

from typing import Any

from cycle_validation.api_utils.logger import get_logger

logger = get_logger(__name__)

METRIC_NAMESPACE = "Chatbot/CV"
# Il nome resta questo, grafia compresa: cambiarlo crea una metrica nuova su CloudWatch.
METRIC_NAME = "llmInvokationCost"


class CloudWatchMetrics:
    """Pubblica il costo LLM di un run. Un errore di metrica non deve far fallire la validazione:
    si conta (`failures`) e si scrive nel log solo il tipo di errore."""

    def __init__(self, client: Any) -> None:
        self._client = client
        self.failures = 0

    def llm_cost(self, usd: float) -> None:
        """Invia il costo in dollari di una validazione."""
        try:
            self._client.put_metric_data(
                Namespace=METRIC_NAMESPACE,
                MetricData=[{"MetricName": METRIC_NAME, "Value": float(usd), "Unit": "None"}],
            )
        except Exception as exc:
            self.failures += 1
            logger.warning("Metrica di costo non inviata (%s)", type(exc).__name__)
