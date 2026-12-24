import logging
import os
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest
from pdf_factory import build_pdf

REPO_ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def _sdk_logs_in_caplog(caplog: pytest.LogCaptureFixture) -> Iterator[None]:
    """I logger dell'SDK (`chatbot_ai_sdk.get_logger`) non propagano alla radice: per i test si
    aggiunge loro il gestore di `caplog`, e si toglie alla fine."""
    loggers = [
        logging.getLogger(name)
        for name in list(logging.root.manager.loggerDict)
        if name.startswith(("cycle_validation", "app_backend"))
    ]
    for logger in loggers:
        logger.addHandler(caplog.handler)
    yield
    for logger in loggers:
        logger.removeHandler(caplog.handler)


async def _no_wait(seconds: float) -> None:
    return None


@pytest.fixture(autouse=True)
def _no_retry_wait(monkeypatch: pytest.MonkeyPatch) -> None:
    """Nei test i nuovi tentativi delle sessioni non aspettano (2, 4 s...): stessi risultati,
    secondi risparmiati. `test_runner.py` controlla le attese passando la sua `sleep`."""
    from cycle_validation.agent import runner

    defaults = runner.run_sessions.__kwdefaults__
    assert defaults is not None
    monkeypatch.setitem(defaults, "sleep", _no_wait)


# Sul PC il blocco di `data/pc.env` mette questi valori nel terminale: i test non li devono vedere.
_PC_ENV_PREFIXES = ("REDSHIFT_", "MACHINES_", "CV_")


@pytest.fixture(autouse=True)
def _no_pc_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """Ogni test parte senza le impostazioni delle macchine e di Redshift del terminale."""
    for name in list(os.environ):
        if name.startswith(_PC_ENV_PREFIXES) or name == "SECRET_NAME":
            monkeypatch.delenv(name)


@pytest.fixture
def repo_root() -> Path:
    return REPO_ROOT


@pytest.fixture
def make_pdf(tmp_path: Path) -> Callable[..., Path]:
    def _make(pages: list[str], name: str = "ciclo.pdf") -> Path:
        path = tmp_path / name
        path.write_bytes(build_pdf(pages))
        return path

    return _make
