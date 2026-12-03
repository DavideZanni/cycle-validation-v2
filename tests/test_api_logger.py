"""Il log del servizio (`api_utils/logger.py`): un gestore solo, livello da `LOG_LEVEL`."""

import logging

import pytest

from cycle_validation.api_utils.logger import HANDLER_NAME, setup_logging


@pytest.fixture
def clean_root() -> logging.Logger:
    """Il logger radice; `conftest.py` lo rimette com'era dopo ogni test."""
    return logging.getLogger()


def _ours(root: logging.Logger) -> list[logging.Handler]:
    return [h for h in root.handlers if h.get_name() == HANDLER_NAME]


def test_the_log_is_switched_on_once_at_info(clean_root: logging.Logger) -> None:
    assert setup_logging({}) == "INFO"
    assert setup_logging({}) == "INFO"
    assert len(_ours(clean_root)) == 1
    assert clean_root.level == logging.INFO
    assert logging.getLogger("botocore").level == logging.WARNING


def test_the_level_comes_from_log_level(clean_root: logging.Logger) -> None:
    assert setup_logging({"LOG_LEVEL": " warning "}) == "WARNING"
    assert clean_root.level == logging.WARNING


def test_a_wrong_level_falls_back_to_info(
    clean_root: logging.Logger, caplog: pytest.LogCaptureFixture
) -> None:
    assert setup_logging({"LOG_LEVEL": "tanto"}) == "INFO"
    assert "LOG_LEVEL non valido" in caplog.text


def test_each_line_has_time_level_and_module(clean_root: logging.Logger) -> None:
    setup_logging({})
    formatter = _ours(clean_root)[0].formatter
    assert formatter is not None
    record = logging.LogRecord("cycle_validation.prova", logging.INFO, "", 0, "ciao", None, None)
    line = formatter.format(record)
    assert line.endswith("INFO cycle_validation.prova: ciao")
