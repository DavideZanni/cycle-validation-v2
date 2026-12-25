"""I blocchi di `docs/COPILOT.md` portano sul PC e salvano tutto quello che serve ai test.

Il 24-11-2026 `eval/errori-noti.yaml` non arrivava sul PC: il blocco Aggiornare copiava solo
alcune cartelle, e tre test fallivano.
"""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]
COPILOT = ROOT / "docs" / "COPILOT.md"
# Quello che il codice e i test leggono dal repository (oltre a docs/).
NEEDED = (
    "app_backend.py",
    "requirements.txt",
    "src",
    "tests",
    "prompts",
    "config",
    "examples",
    "eval/varianti",
    "eval/errori-noti.yaml",
    "eval/campagna.yaml",
    "pyproject.toml",
    "uv.lock",
)
# Sul PC c'è già e Aggiornare non lo copia (7-12): `uv.lock` lo rifà `uv` con la libreria vera
# di `vendor/` (quello del repository ha l'impronta della finta). `app_backend.py` invece si copia
# di nuovo (9-12): ha le rotte che il frontend usa.
PC_OWN = ("uv.lock",)


def _block(title: str) -> str:
    if not COPILOT.is_file():
        pytest.skip("docs/COPILOT.md non c'è")
    text = COPILOT.read_text("utf-8")
    start = text.index(title)
    code = re.search(r"```powershell\n(.*?)```", text[start:], re.S)
    assert code is not None, title
    return code.group(1).replace("\\", "/")


def test_the_update_block_copies_everything_the_tests_need() -> None:
    block = _block("### 2.1 Aggiornare")
    for path in NEEDED:
        if path in PC_OWN:
            assert f"$da/{path}" not in block, f"Aggiornare copia {path}, che è del PC"
        else:
            assert path in block, f"Aggiornare non copia {path}"


def test_the_save_block_commits_everything_the_tests_need() -> None:
    block = _block("### 2.2 Salvare")
    for path in NEEDED:
        assert path in block, f"Salvare non mette in git {path}"


def test_the_update_block_checks_files_that_exist() -> None:
    """Aggiornare controlla un file del download prima di copiare: se il file non c'è più nel
    repository (per esempio dopo uno spostamento) il blocco si ferma sempre con «FERMO»."""
    block = _block("### 2.1 Aggiornare")
    checked = re.findall(r'Test-Path "\$da/([^"]+)"', block)
    assert checked, "il blocco non controlla più nessun file"
    for path in checked:
        assert (ROOT / path).is_file(), f"Aggiornare controlla {path}, che non c'è"


def test_the_push_check_allows_everything_the_save_block_commits() -> None:
    """Il 1-12 Salvare metteva nel commit `.python-version`, ma il controllo del push non lo
    ammetteva: «FERMO» a ogni salvataggio dopo un Aggiornare."""
    save = _block("### 2.2 Salvare")
    text = COPILOT.read_text("utf-8")
    push = re.search(r"```powershell\n(.*?)```", text[text.index("**Blocco 2: push**") :], re.S)
    assert push is not None
    allowed = re.search(r"-notmatch '([^']+)'", push.group(1))
    assert allowed is not None, "il blocco del push non controlla più i file"
    added = re.search(r"^git add (.+)$", save, re.M)
    assert added is not None
    for path in [*added.group(1).split(), "vendor"]:
        in_repo = path[3:] if path.startswith("../") else f"app_cycle_validation_v2/{path}"
        assert re.search(allowed.group(1), in_repo) or re.search(
            allowed.group(1), f"{in_repo}/file.py"
        ), f"Salvare mette in git {path}, ma il push lo ferma"
    # il 23-12 lo stesso con un documento nuovo ammesso dal `.gitignore`
    for name in re.findall(r"^!(docs/\S+\.md)$", (ROOT / ".gitignore").read_text("utf-8"), re.M):
        assert re.search(allowed.group(1), f"app_cycle_validation_v2/{name}"), name


def test_the_commit_message_says_what_changes() -> None:
    """Chiesto dall'utente il 23-12: niente «v2: aggiornamento dal repository personale»."""
    message = re.search(r'git commit -m "([^"]+)"', _block("### 2.2 Salvare"))
    assert message is not None
    assert not re.search(r"personale|v2: aggiornamento", message[1], re.I), message[1]


def test_no_block_starts_a_line_with_else() -> None:
    """Il 23-12 il push si è fermato su `elseif` scritto a capo: incollato nel terminale, un
    `if` già chiuso parte da solo e la riga dopo diventa un comando che non esiste."""
    if not COPILOT.is_file():
        pytest.skip("docs/COPILOT.md non c'è")
    blocks = re.findall(r"```powershell\n(.*?)```", COPILOT.read_text("utf-8"), re.S)
    assert blocks
    for block in blocks:
        assert not re.search(r"^(else|elseif|catch|finally)\b", block, re.M | re.I), block


def test_the_generation_push_allows_all_its_files() -> None:
    generation = ROOT.parent / "generazione"
    if not generation.is_dir():
        pytest.skip("la generazione sta solo nel repository personale")
    text = COPILOT.read_text("utf-8")
    block = text[text.index("### 2.6 La generazione") :]
    allowed = re.search(r"-notmatch '([^']+)'", block)
    assert allowed is not None, "il push della generazione non controlla più i file"
    tops = [generation / name for name in ("src", "tests", "config", "docs", "esempi")]
    files = [path for top in tops for path in top.rglob("*") if path.is_file()]
    files += [generation / name for name in ("pyproject.toml", "uv.lock", ".gitattributes")]
    for path in files:
        assert path.is_file(), path
        in_repo = f"app_cycle_generation/{path.relative_to(generation).as_posix()}"
        assert re.search(allowed.group(1), in_repo), f"il push ferma {path.name}"
