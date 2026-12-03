import logging
import os
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest
from pdf_factory import build_pdf

REPO_ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def _root_log_restored() -> Iterator[None]:
    """L'avvio dell'app accende il log (`api_utils/logger.py`): dopo ogni test si torna come prima."""
    root = logging.getLogger()
    handlers, level = list(root.handlers), root.level
    yield
    root.handlers[:] = handlers
    root.setLevel(level)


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
