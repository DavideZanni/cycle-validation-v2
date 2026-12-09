"""Le dipendenze hanno versioni fisse (==) e `requirements.txt`, che il Docker installa, è
quello di `uv.lock`. Se uno dei tre file cambia da solo, qui si vede subito.

Per rifare `requirements.txt` dopo un cambio di dipendenze: il comando di DOCUMENTAZIONE,
«Dipendenze» (una riga `nome==versione` per pacchetto, senza hash né commenti)."""

import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).parents[1]
PIN = re.compile(r"^([A-Za-z0-9_.-]+)(?:\[[^\]]+\])?==([^;\s]+)")
EXTRAS = ("aws", "redshift", "server")  # quelle che servono al servizio nel Docker


def _name(text: str) -> str:
    return re.sub(r"[-_.]+", "-", text).lower()


def _pyproject() -> dict[str, list[str]]:
    data = tomllib.loads((ROOT / "pyproject.toml").read_text("utf-8"))
    project = data["project"]
    return {
        "runtime": project["dependencies"]
        + [dep for extra in EXTRAS for dep in project["optional-dependencies"][extra]],
        "dev": data["dependency-groups"]["dev"],
    }


def _locked() -> dict[str, str]:
    lock = tomllib.loads((ROOT / "uv.lock").read_text("utf-8"))
    return {_name(package["name"]): package["version"] for package in lock["package"]}


def _requirements() -> dict[str, str]:
    found: dict[str, str] = {}
    for line in (ROOT / "requirements.txt").read_text("utf-8").splitlines():
        match = PIN.match(line)
        if match:
            found[_name(match[1])] = match[2]
    return found


def test_every_dependency_has_an_exact_version() -> None:
    for group, deps in _pyproject().items():
        loose = [dep for dep in deps if not PIN.match(dep)]
        assert loose == [], f"{group}: versioni non fisse"


def test_the_requirements_are_the_locked_versions() -> None:
    locked, required = _locked(), _requirements()
    assert required, "requirements.txt vuoto"
    assert {name: v for name, v in required.items() if locked.get(name) != v} == {}
    for dep in _pyproject()["runtime"]:
        match = PIN.match(dep)
        assert match is not None
        assert required.get(_name(match[1])) == match[2], dep
    # pulito: solo `nome==versione`, niente hash né commenti
    lines = (ROOT / "requirements.txt").read_text("utf-8").splitlines()
    assert all(PIN.match(line) for line in lines if line.strip())
    # niente condizioni sempre vere nel Docker (Linux): `uv export` le scrive, si tolgono
    assert not [line for line in lines if "!= 'emscripten'" in line]


WORKER = '"--worker-class", "uvicorn_worker.UvicornWorker"'
QA_MARK = "Generato da `cycle-validation qa`"


def _worker_ok(dockerfile: str) -> bool:
    """Il Dockerfile personale deve avere il worker nuovo. Sul PC il `Dockerfile` è quello
    aziendale scritto da `qa` (l'Aggiornare non lo tocca): lì vale `CMD` di `deploy.py`, che
    `qa` copia alla prossima volta."""
    return QA_MARK in dockerfile or WORKER in dockerfile


def test_the_gunicorn_worker_comes_from_the_requirements() -> None:
    """I due Dockerfile avviano Gunicorn con i worker del pacchetto uvicorn-worker
    (`uvicorn.workers` dentro uvicorn è segnato come superato): il pacchetto deve esserci."""
    from cycle_validation.deploy import CMD

    assert WORKER in CMD
    assert _worker_ok((ROOT / "Dockerfile").read_text("utf-8"))
    assert "uvicorn-worker" in _requirements()


def test_the_worker_check_skips_the_dockerfile_written_by_qa() -> None:
    """Il caso del PC: il Dockerfile aziendale di prima, con il worker vecchio, non fa fallire;
    un Dockerfile personale con il worker vecchio sì."""
    from cycle_validation.deploy import CMD

    old = CMD.replace("uvicorn_worker.UvicornWorker", "uvicorn.workers.UvicornWorker")
    assert _worker_ok(f"# {QA_MARK} (COPILOT.md): non cambiarlo a mano\n{old}")
    assert not _worker_ok(f"FROM python\n{old}")
