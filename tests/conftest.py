import logging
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
