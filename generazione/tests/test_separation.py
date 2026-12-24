"""I due progetti restano separati: la generazione usa la validazione, mai il contrario."""

import re
from pathlib import Path

VALIDATION = Path(__file__).parents[2] / "validazione"


def test_the_validation_never_uses_the_generation() -> None:
    files = [
        VALIDATION / "app_backend.py",
        *(VALIDATION / "src").rglob("*.py"),
        *(VALIDATION / "tests").rglob("*.py"),
    ]
    assert len(files) > 100, "la validazione non è dove dovrebbe"
    guilty = [str(path) for path in files if "cycle_generation" in path.read_text("utf-8")]
    assert not guilty


def test_the_validation_does_not_install_the_generation() -> None:
    for name in ("pyproject.toml", "requirements.txt", "Dockerfile"):
        text = (VALIDATION / name).read_text("utf-8")
        assert not re.search(r"cycle.generation|generazione", text), name
