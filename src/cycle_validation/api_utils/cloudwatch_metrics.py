"""Metrica di costo su CloudWatch, come `cloudWatchMetrics.py` degli altri servizi: il costo del
modello di ogni validazione. Riceve un client già costruito (boto3 non è importato qui)."""

from typing import Any

METRIC_NAMESPACE = "Chatbot/CV"
METRIC_NAME = "llmInvokationCost"


class CloudWatchMetrics:
    """Pubblica il costo LLM di un run. Un errore di metrica non deve far fallire la validazione."""

    def __init__(self, client: Any) -> None:
        self._client = client
        self.failures = 0

    def llm_cost(self, usd: float) -> None:
        try:
            self._client.put_metric_data(
                Namespace=METRIC_NAMESPACE,
                MetricData=[{"MetricName": METRIC_NAME, "Value": float(usd), "Unit": "None"}],
            )
        except Exception:
            self.failures += 1
