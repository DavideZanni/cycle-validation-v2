"""`CloudWatchWrapper`: una metrica alla volta, con il namespace di default."""

from typing import Any

from chatbot_ai_sdk.logging import get_logger

logger = get_logger(__name__)


class CloudWatchWrapper:
    def __init__(self, client: Any, default_namespace: str) -> None:
        self.client = client
        self.default_namespace = default_namespace

    def put_metric(self, metric_name: str, value: float = 1, unit: str = "Count") -> None:
        try:
            self.client.put_metric_data(
                Namespace=self.default_namespace,
                MetricData=[{"MetricName": metric_name, "Value": value, "Unit": unit}],
            )
        except Exception as exc:
            logger.error(f"CloudWatch: invio non riuscito ({type(exc).__name__})")
