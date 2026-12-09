"""Pubblicazione in azienda: il Dockerfile della v2 costruito da quello della v1.

Il repository personale è pubblico: i valori aziendali (nome del secret di ambiente, database e
tabella delle macchine, id del modello) non ci stanno. Il comando `cycle-validation qa` gira
sul PC aziendale, li legge dalla v1 e da `data/settings.yaml` e scrive il Dockerfile della copia
aziendale della v2:

- base e certificati come la v1 (la riga `FROM` e le istruzioni che parlano di certificati);
- le dipendenze della v2 da `requirements.txt` (versioni `==`) e la libreria di accesso
  `chatbot_ai_sdk` come nei requirements della v1 (stesso `.whl` di `vendor/`, stesse aggiunte,
  per esempio `[auth]`) in un solo `pip install`, poi `pip check`;
- una sola riga `ENV`: il nome del secret di ambiente (`CV_ENV_SECRET`), come la v1. Le altre
  variabili (macchine, puntatori, modello e regione) vanno nel secret: il comando le scrive in
  `data/cv-env-secret.json` (fuori da git) e si copiano a mano in Secrets Manager;
- gunicorn su `app_backend:app`, come il Dockerfile della v2.

Sposta anche `buildspec.yml` sulla cartella della v2 (`cd app_cycle_validation_v2`) e, con
`--torna-alla-v1`, la rimette com'era. Funzioni pure: i file li legge e scrive la CLI.

Senza la cartella della v1 (tolta dall'utente il 9-12) base, certificati, libreria e nome del
secret si prendono dal Dockerfile della v2 già scritto da `qa` (`read_written`): il risultato è
lo stesso.
"""

import json
import re
from dataclasses import dataclass

from cycle_validation.errors import CycleValidationError

V1_FOLDER = "app_cycle_validation"
V2_FOLDER = "app_cycle_validation_v2"
SECRET_FILE = "data/cv-env-secret.json"
_CERTS = re.compile(r"ca-certificates|CA_BUNDLE|SSL_CERT|update-ca-certificates", re.IGNORECASE)
_WHEEL = re.compile(r"(chatbot_ai_sdk-[^\s\[#;]+\.whl)(\[[^\]]+\])?")
# la cartella come pezzo di percorso: `cd app_cycle_validation`, `app_cycle_validation/x.crt`
_V1_PATH = re.compile(rf"(?<![\w-]){V1_FOLDER}(?![\w-])")
_V2_PATH = re.compile(rf"(?<![\w-]){V2_FOLDER}(?![\w-])")
_LONG_NUMBER = re.compile(r"\d{6,}")
_ENV_SECRET = re.compile(r'CV_ENV_SECRET=("(?:[^"\\]|\\.)*"|[^\s"\\]+)')

CMD = (
    'CMD ["gunicorn", "app_backend:app", "--worker-class", '
    '"uvicorn_worker.UvicornWorker", "--workers", "1", "--bind", "0.0.0.0:8000", '
    '"--timeout", "600", "--graceful-timeout", "120", "--keep-alive", "75"]'
)


@dataclass(frozen=True)
class V1Image:
    """Dal Dockerfile della v1: la riga FROM e le istruzioni sui certificati."""

    base: str  # la riga FROM della v1
    certificates: list[str]  # istruzioni della v1 sui certificati, come sono scritte


def instructions(dockerfile: str) -> list[str]:
    """Le istruzioni del Dockerfile, con le righe continuate da `\\` unite (testo originale)."""
    found: list[str] = []
    current: list[str] = []
    for line in dockerfile.splitlines():
        if not current and (not line.strip() or line.lstrip().startswith("#")):
            continue
        current.append(line)
        if not line.rstrip().endswith("\\"):
            found.append("\n".join(current))
            current = []
    if current:
        found.append("\n".join(current))
    return found


def read_v1_image(dockerfile: str) -> V1Image:
    """Legge dal Dockerfile della v1 la base e i certificati da riusare."""
    steps = instructions(dockerfile)
    bases = [step for step in steps if step.split(None, 1)[0].upper() == "FROM"]
    if not bases:
        raise CycleValidationError("Nel Dockerfile della v1 non c'è la riga FROM.")
    if len(bases) > 1:
        raise CycleValidationError(
            "Il Dockerfile della v1 ha più righe FROM (più fasi): da guardare a mano."
        )
    certificates = [step for step in steps if step not in bases and _CERTS.search(step)]
    return V1Image(base=bases[0], certificates=certificates)


def read_v1_wheel(requirements: str) -> tuple[str, str]:
    """Il `.whl` di `chatbot_ai_sdk` scritto nei requirements della v1 e le sue aggiunte."""
    for line in requirements.splitlines():
        if line.lstrip().startswith("#"):
            continue
        match = _WHEEL.search(line)
        if match:
            return match[1], match[2] or ""
    raise CycleValidationError("Nei requirements della v1 non c'è il .whl di chatbot_ai_sdk.")


def read_written(dockerfile: str) -> tuple[V1Image, str, str, str]:
    """Senza la v1: base, certificati, `.whl` (con le aggiunte) e nome del secret di ambiente
    dal Dockerfile della v2 scritto prima da `qa`."""
    wheel = _WHEEL.search(dockerfile)
    secret = _ENV_SECRET.search(dockerfile)
    if wheel is None or secret is None:
        raise CycleValidationError(
            "Nel Dockerfile della v2 non trovo il .whl o CV_ENV_SECRET: senza la v1 serve il "
            "Dockerfile scritto prima da `qa`."
        )
    name = json.loads(secret[1]) if secret[1].startswith('"') else secret[1]
    return read_v1_image(dockerfile), wheel[1], wheel[2] or "", str(name)


def render_dockerfile(image: V1Image, wheel: str, extras: str, env: dict[str, str]) -> str:
    """Il Dockerfile della v2: base e certificati della v1, libreria di accesso, valori aziendali."""
    certificates = "\n".join(image.certificates)
    variables = " \\\n    ".join(f"{name}={json.dumps(value)}" for name, value in env.items())
    parts = [
        "# Generato da `cycle-validation qa` (COPILOT.md): non cambiarlo a mano, rilancia il",
        "# comando. Base e certificati come la v1, libreria di accesso come i requirements della",
        "# v1. Le variabili del servizio stanno nel secret di ambiente (CV_ENV_SECRET).",
        image.base,
        "",
        "ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1",
        "WORKDIR /app",
    ]
    if certificates:
        parts += ["", "# certificati, come la v1", certificates]
    parts += [
        "",
        "# dipendenze: requirements.txt (versioni ==) e la libreria di accesso nello stesso",
        "# comando: pip le mette insieme e si ferma se la libreria chiede una versione diversa",
        "COPY requirements.txt ./",
        "COPY vendor ./vendor",
        "RUN pip install --upgrade pip \\",
        f'    && pip install -r requirements.txt "./vendor/{wheel}{extras}" \\',
        "    && pip check",
        "",
        "COPY app_backend.py ./",
        "COPY src ./src",
        "COPY config ./config",
        "COPY prompts ./prompts",
        "",
        f"ENV {variables}",
        "",
        "EXPOSE 8000",
        "# Un worker per processo, come la v1: le cache sono per processo.",
        CMD,
        "",
    ]
    return "\n".join(parts)


def switch_buildspec(text: str, *, to_v2: bool = True) -> tuple[str, int]:
    """Ogni percorso con la cartella della v1 (`cd app_cycle_validation`, la copia del
    certificato in `app_cycle_validation/`) passa alla v2, o il contrario.
    Restituisce il testo nuovo e quanti percorsi sono cambiati."""
    if to_v2:
        return _V1_PATH.subn(V2_FOLDER, text)
    return _V2_PATH.subn(V1_FOLDER, text)


def mentions(text: str, word: str) -> list[str]:
    """Le righe che contengono `word`, con i numeri lunghi coperti (account, ARN)."""
    return [_LONG_NUMBER.sub("…", line.strip()) for line in text.splitlines() if word in line]
