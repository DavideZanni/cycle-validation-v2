"""`get_logger`: come la libreria vera, ogni riga porta davanti l'utente (`[sso: ...] `) e il
logger non propaga alla radice."""

import logging
from contextvars import ContextVar
from typing import Any

current_sso: ContextVar[str] = ContextVar("current_sso", default="-")


class _UserAdapter(logging.LoggerAdapter):  # type: ignore[type-arg]
    def process(self, msg: Any, kwargs: Any) -> tuple[Any, Any]:
        return f"[sso: {current_sso.get()}] {msg}", kwargs


def get_logger(name: str) -> Any:
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
        logger.propagate = False
    return _UserAdapter(logger, {})
