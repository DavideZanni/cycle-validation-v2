"""I due progetti restano separati: la generazione usa la validazione, mai il contrario."""

import re
from pathlib import Path

import cycle_validation

# non dal nome della cartella: sul PC aziendale è un altro
VALIDATION = Path(cycle_validation.__file__).parents[2]


def test_the_validation_never_uses_the_generation() -> None:
    files = [
        VALIDATION / "app_backend.py",
        *(VALIDATION / "src").rglob("*.py"),
        *(VALIDATION / "tests").rglob("*.py"),
    ]
    assert len(files) > 100, "la validazione non è dove dovrebbe"
    uses = re.compile(
        r"^\s*(import|from)\s+cycle_generation|import_module\(.cycle_generation", re.M
    )
    guilty = [str(path) for path in files if uses.search(path.read_text("utf-8"))]
    assert not guilty


def test_the_validation_does_not_install_the_generation() -> None:
    for name in ("pyproject.toml", "requirements.txt", "Dockerfile"):
        text = (VALIDATION / name).read_text("utf-8")
        assert not re.search(r"cycle.generation|generazione", text), name
