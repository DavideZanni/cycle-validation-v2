"""Comandi per il servizio prima di QA, sul PC aziendale:

- `controlla-qa` (gratis): il secret di ambiente vero, letto da Secrets Manager con il nome del
  Dockerfile, controllato chiave per chiave; il secret di Redshift (solo i nomi dei campi);
  permissions.json; la conoscenza pubblicata scaricata con il tempo che serve all'avvio; la v2
  che non ha bisogno della v1. A schermo solo nomi delle chiavi, conteggi e tempi.
- `carico` (qualche centesimo per ciclo): il servizio intero sul PC con il secret vero e
  `config/settings.yaml` come in QA, più cicli MOS, DR ed EJ200 mandati insieme alle rotte
  del frontend. A schermo impronta, tipo, esito, conteggi, secondi e costo totale.
"""

import json
import re
import subprocess
import sys
import tempfile
import time
from collections.abc import Callable, Mapping
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from statistics import median
from typing import Annotated, Any

import typer

from cycle_validation.cli.common import PC_SETTINGS, app, aws_error, fail, fingerprint_of
from cycle_validation.config import load_profile, load_settings
from cycle_validation.deploy import SECRET_FILE
from cycle_validation.errors import CycleValidationError
from cycle_validation.ingest.pdf import read_pdf_bytes

DOCKERFILE = Path("Dockerfile")
BUILDSPEC = Path("../buildspec.yml")
# Gunicorn chiude una richiesta dopo 600 s (`--timeout 600` nel Dockerfile).
REQUEST_LIMIT_S = 600
_COPY = re.compile(r"^\s*COPY\s+(?:--\S+\s+)*(.+)$", re.IGNORECASE)


def _boto3() -> Any:
    """boto3, importato solo qui (punto di sostituzione per i test)."""
    import boto3

    return boto3


def _secret_name(dockerfile: Path) -> str:
    from cycle_validation.deploy import read_written

    if not dockerfile.is_file():
        raise CycleValidationError(f"Non c'è {dockerfile}: prima `qa`.")
    return read_written(dockerfile.read_text(encoding="utf-8"))[3]


def _read_secret(client: Any, name: str, what: str) -> dict[str, Any]:
    try:
        values = json.loads(client.get_secret_value(SecretId=name)["SecretString"])
    except Exception as error:
        raise CycleValidationError(f"{what}: non leggibile ({aws_error(error)}).") from error
    if not isinstance(values, dict):
        raise CycleValidationError(f"{what}: non è un oggetto JSON {{NOME: valore}}.")
    return values


def _made_by_buildspec(source: str, buildspec: str) -> bool:
    """Il buildspec (che lavora nella cartella della v2) copia `source` con `cp` o `copy`, sulla
    stessa riga del percorso della v2 o dopo un `cd` nella cartella."""
    from cycle_validation.deploy import V2_FOLDER

    name = source.rstrip("/").split("/")[-1]
    return V2_FOLDER in buildspec and any(
        name in line and re.search(r"\b(cp|copy|Copy-Item)\b", line, re.IGNORECASE)
        for line in buildspec.splitlines()
    )


def without_v1(dockerfile: str, buildspec: str | None, here: Path) -> tuple[list[str], list[str]]:
    """La v2 sta in piedi da sola: buildspec sulla v2, Dockerfile che copia solo file della
    cartella della v2, libreria di accesso in `vendor/`. Ritorna (problemi, note)."""
    from cycle_validation.deploy import _V1_PATH, _WHEEL

    problems: list[str] = []
    notes: list[str] = []
    if buildspec is None:
        notes.append("buildspec non trovato qui accanto: non controllato.")
    elif _V1_PATH.search(buildspec):
        problems.append("Il buildspec usa ancora la cartella della v1: rilancia `qa`.")
    for line in dockerfile.splitlines():
        match = _COPY.match(line)
        if not match:
            continue
        sources = match[1].split()[:-1]
        for source in sources:
            if source.startswith(("..", "/")) or ":" in source:
                problems.append(f"Il Dockerfile copia da fuori della cartella della v2: {source}")
            elif (here / source).exists():
                continue
            elif buildspec is not None and _made_by_buildspec(source, buildspec):
                # il certificato lo copia il buildspec nella cartella della v2, al build
                notes.append(f"{source}: lo mette il buildspec al momento del build.")
            else:
                problems.append(f"Il Dockerfile copia {source}, che qui non c'è.")
    wheel = _WHEEL.search(dockerfile)
    if wheel is None:
        problems.append("Nel Dockerfile non c'è la libreria di accesso (.whl).")
    elif not (here / "vendor" / wheel[1]).is_file():
        problems.append("La libreria di accesso non è in vendor/: rilancia `qa`.")
    else:
        try:
            tracked = subprocess.run(
                ["git", "ls-files", "--error-unmatch", f"vendor/{wheel[1]}"],
                cwd=here,
                capture_output=True,
                check=False,
                timeout=30,
            )
            if tracked.returncode != 0:
                notes.append("La libreria in vendor/ non è ancora in git: entra con Salvare (2.2).")
        except (OSError, subprocess.TimeoutExpired):
            notes.append("git non risponde: non controllato se la libreria in vendor/ è in git.")
    requirements = here / "requirements.txt"
    if requirements.is_file() and re.search(
        r"\.\./|file:", requirements.read_text(encoding="utf-8")
    ):
        problems.append("requirements.txt punta a file fuori dall'immagine.")
    return problems, notes


def _qa_file(path: Path) -> tuple[dict[str, Any] | None, list[str]]:
    """Il file per il secret scritto da `qa` sul PC, se c'è, e una nota se è rovinato."""
    if not path.is_file():
        return None, []
    try:
        values = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        values = None
    if not isinstance(values, dict):
        return None, [f"{SECRET_FILE} non si legge: confronto saltato (lo riscrive `qa`)."]
    return values, []


def _echo_list(title: str, items: list[str]) -> None:
    if items and title:
        typer.echo(title)
    for item in items:
        typer.echo(f"  - {item}")


@app.command("controlla-qa")
def check_qa(
    regione: Annotated[
        str | None, typer.Option(help="Regione del secret. Vuoto = quella dell'ambiente.")
    ] = None,
    dockerfile: Annotated[Path, typer.Option(help="Dockerfile scritto da `qa`.")] = DOCKERFILE,
    buildspec: Annotated[Path, typer.Option(help="buildspec.yml aziendale.")] = BUILDSPEC,
) -> None:
    """Controlla, prima di develop, quello che il servizio troverà in QA. Gratis, a schermo
    solo nomi delle chiavi, conteggi e tempi (mai valori)."""
    from cycle_validation.api.secret_check import as_environment, review_secret

    problems: list[str] = []
    try:
        name = _secret_name(dockerfile)
        text = dockerfile.read_text(encoding="utf-8")
        spec = buildspec.read_text(encoding="utf-8") if buildspec.is_file() else None
        found, notes = without_v1(text, spec, Path.cwd())
        typer.echo("1. La v2 senza la v1: " + ("OK" if not found else "DA SISTEMARE"))
        _echo_list("", found + notes)
        problems += found

        boto3 = _boto3()
        secrets = boto3.client("secretsmanager", region_name=regione)
        values = _read_secret(secrets, name, "Secret di ambiente (CV_ENV_SECRET del Dockerfile)")
    except CycleValidationError as error:
        raise fail(error) from error

    qa_file, unreadable = _qa_file(Path(SECRET_FILE))
    review = review_secret(values, qa_file)
    review.notes.extend(unreadable)
    typer.echo(
        f"2. Secret di ambiente: {len(values)} chiavi; " + ("OK" if review.ok else "DA SISTEMARE")
    )
    _echo_list("", review.problems)
    _echo_list("   Da sapere:", review.notes)
    problems += review.problems
    env = as_environment(values)
    region = env.get("REGION_NAME") or regione

    # 3. secret di Redshift: solo i nomi dei campi
    if redshift_name := env.get("REDSHIFT_SECRET_NAME") or env.get("SECRET_NAME"):
        _check_redshift_secret(secrets, redshift_name, problems)

    s3 = boto3.client("s3", region_name=region)
    # 4. permissions.json: quanti utenti per chiave
    _check_permissions(s3, env, problems)

    # 5. conoscenza: quella che il servizio scarica all'avvio
    _check_knowledge(s3, env, problems)

    # si può tornare a un file di prima?
    _check_old_copies(s3, env)

    # 6. modello: lo stesso provato sul PC? (mai l'id)
    _compare_model(env)

    typer.echo(
        "Dal PC non si vede: i permessi del ruolo del task ECS (lettura dei due secret, S3 "
        "della conoscenza e delle chat, Bedrock nella regione CV_BEDROCK_REGION, rete verso "
        "Redshift). Si vedono nei primi log di QA: «✅ Knowledge loaded in N s»."
    )
    if problems:
        typer.echo(f"Esito: DA SISTEMARE ({len(problems)} punti). Non portare in develop.")
        raise typer.Exit(code=1)
    typer.echo("Esito: PRONTO per develop.")


def _check_redshift_secret(secrets: Any, name: str, problems: list[str]) -> None:
    try:
        fields = _read_secret(secrets, name, "Secret di Redshift")
    except CycleValidationError as error:
        typer.echo(f"3. {error}")
        problems.append(str(error))
        return
    missing = [key for key in ("host", "username", "password") if not fields.get(key)]
    typer.echo(
        f"3. Secret di Redshift: campi {', '.join(sorted(fields))}; "
        + ("OK" if not missing else f"mancano {', '.join(missing)}")
    )
    if missing:
        problems.append(f"Secret di Redshift senza {', '.join(missing)}.")


def _check_permissions(s3: Any, env: Mapping[str, str], problems: list[str]) -> None:
    """Quanti utenti ci sono per chiave. Un file che dal PC non si legge non è un problema del
    servizio: si dice e basta."""
    bucket, key = env.get("AUTH_PERMISSIONS_BUCKET"), env.get("AUTH_PERMISSIONS_KEY")
    if not bucket or not key:
        return
    try:
        permissions = json.loads(s3.get_object(Bucket=bucket, Key=key)["Body"].read())
        counts = {k: len(permissions.get(k) or []) for k in ("cv", "cv_ej200", "all")}
    except Exception as error:
        typer.echo(f"4. permissions.json non letto dal PC ({aws_error(error)}).")
        return
    typer.echo(
        "4. permissions.json: " + ", ".join(f"{k} {n} utenti" for k, n in counts.items()) + "."
    )
    if not counts["cv"] and not counts["all"]:
        problems.append("permissions.json: nessun utente con cv.")


def _check_knowledge(s3: Any, env: Mapping[str, str], problems: list[str]) -> None:
    """Scarica la conoscenza civile come fa il servizio all'avvio, con il tempo che serve, e legge
    il catalogo EJ200 (mai i testi)."""
    from cycle_validation.kb.ej200 import Ej200Catalog
    from cycle_validation.kb.published import PublishedKnowledgeBase
    from cycle_validation.kb.stores import S3ObjectStore

    bucket = env.get("BUCKETNAME")
    civil_pointer = env.get("CIVIL_KNOWLEDGE_POINTER")
    if not bucket or not civil_pointer:
        return
    store = S3ObjectStore(s3, bucket)
    with tempfile.TemporaryDirectory() as workdir:
        try:
            started = time.perf_counter()
            civil = PublishedKnowledgeBase(store, civil_pointer, Path(workdir) / "civil")
            civil.preload()
            stats = civil.stats()
            typer.echo(
                f"5. Conoscenza civile: versione scaricata in "
                f"{time.perf_counter() - started:.1f} s; "
                + ", ".join(f"{k} {v}" for k, v in sorted(stats.items()))
                + "."
            )
        except Exception as error:
            message = str(error) if isinstance(error, CycleValidationError) else aws_error(error)
            typer.echo(f"5. Conoscenza civile NON letta: {message}")
            problems.append("Conoscenza civile non letta: il servizio non partirebbe.")
    ej200_pointer = env.get("EJ200_KNOWLEDGE_POINTER")
    if ej200_pointer:
        try:
            catalog = Ej200Catalog(store, pointer_key=ej200_pointer)
            entries = catalog.entries()
            typer.echo(f"   Conoscenza EJ200: catalogo con {len(entries)} documenti (testi no).")
        except Exception as error:
            message = str(error) if isinstance(error, CycleValidationError) else aws_error(error)
            typer.echo(f"   Conoscenza EJ200 NON letta: {message}")
            problems.append("Conoscenza EJ200 non letta: in QA EJ200 resterebbe spento.")


def _check_old_copies(s3: Any, env: Mapping[str, str]) -> None:
    """Dice se S3 tiene le versioni vecchie dei file (chat, feedback, conoscenza, `current.json`).
    Solo una lettura; mai il nome del bucket."""
    bucket = env.get("BUCKETNAME")
    if not bucket:
        return
    try:
        status = s3.get_bucket_versioning(Bucket=bucket).get("Status")
    except Exception as error:
        typer.echo(f"   Copie vecchie dei file su S3: non si vede dal PC ({aws_error(error)}).")
        return
    typer.echo(
        "   Copie vecchie dei file su S3: "
        + (
            "accese."
            if status == "Enabled"
            else "SPENTE: un file cancellato o sovrascritto non si recupera. Da chiedere a chi "
            "gestisce AWS."
        )
    )


def _compare_model(env: Mapping[str, str]) -> None:
    """Dice se modello e regione del secret sono quelli provati sul PC, senza mostrarli."""
    if not PC_SETTINGS.is_file():
        return
    try:
        agent = load_settings(PC_SETTINGS).agent
    except CycleValidationError:
        return
    same_model = env.get("CV_BEDROCK_MODEL_ID") == agent.model
    same_region = env.get("CV_BEDROCK_REGION") == agent.aws_region
    typer.echo(
        "6. Modello del secret: "
        + ("uguale" if same_model else "DIVERSO da")
        + " quello di data/settings.yaml; regione "
        + ("uguale" if same_region else "DIVERSA")
        + "."
    )


# --- carico -------------------------------------------------------------------------------

CARICO_USER = "carico"
_TOKEN = "carico"


class _LocalUser:
    """Al posto dell'introspezione dell'IdP, solo per `carico`: un utente fisso."""

    async def validate(self, token: str) -> Any:
        from chatbot_ai_sdk.auth import InvalidToken, VerifiedUser

        if token != _TOKEN:
            raise InvalidToken("token sconosciuto")
        return VerifiedUser(sso=CARICO_USER, client_id="carico")


class _AllowAll:
    """permissions.json per `carico`: l'utente fisso vede civile ed EJ200."""

    async def load(self) -> dict[str, list[str]]:
        return {"cv": [CARICO_USER], "cv_ej200": [CARICO_USER]}


class _CostRecorder:
    """Al posto di CloudWatch: tiene il costo delle validazioni."""

    def __init__(self) -> None:
        self.costs: list[float] = []

    def put_metric(self, metric_name: str, value: float = 1, unit: str = "Count") -> None:
        if metric_name == "llmInvokationCost":
            self.costs.append(value)


def _pdfs(paths: list[Path], lista: Path | None) -> list[Path]:
    """I PDF dei percorsi dati e di quelli scritti nel file `--lista` (uno per riga, `#` = nota)."""
    found: list[Path] = []
    if lista is not None:
        for line in lista.read_text(encoding="utf-8-sig").splitlines():
            if line.strip() and not line.lstrip().startswith("#"):
                paths.append(Path(line.strip().strip('"')))
    for path in paths:
        if path.is_dir():
            found += sorted(p for p in path.rglob("*") if p.suffix.lower() == ".pdf")
        elif path.is_file():
            found.append(path)
        else:
            raise CycleValidationError(f"Non trovato: {path}")
    if not found:
        raise CycleValidationError("Nessun PDF da mandare.")
    return found


def _kind(data: bytes, name: str, settings: Any) -> str:
    """mos, dr o ej200 dalla testata (zero token); se non si legge, mos."""
    from cycle_validation.module_kind import DR, EJ200, MOS, detect_module_kind

    try:
        limits = load_profile(MOS, settings.paths.profiles_dir).file_limits
        detected = detect_module_kind(
            read_pdf_bytes(data, name, limits).text, settings.module_check
        )
    except CycleValidationError:
        return MOS
    return detected if detected in (DR, EJ200) else MOS


def _summary(response: Any) -> tuple[str, int, int, str]:
    """(esito, errori, warning, motivo) dalla risposta, senza testo del ciclo."""
    try:
        body = response.json()
    except ValueError:
        return "risposta non JSON", 0, 0, ""
    if response.status_code != 200:
        error = body.get("error") if isinstance(body, dict) else None
        message = error.get("message", "") if isinstance(error, dict) else ""
        return "errore", 0, 0, str(message)[:120]
    if body.get("state") != "succeeded":
        return str(body.get("state")), 0, 0, str(body.get("error") or "")[:120]
    payload = (body.get("result") or {}).get("payload") or {}
    warnings = sum(
        1
        for operation in payload.get("operations") or []
        for key, value in operation.items()
        if key.endswith("Feedback") and str(value).startswith("Warning")
    )
    return "succeeded", int(payload.get("cycle_errors_count") or 0), warnings, ""


def _send(client: Any, pdf: Path, data: bytes, kind: str) -> tuple[Any, float]:
    files = {"file": (pdf.name, data, "application/pdf")}
    headers = {"Authorization": f"Bearer {_TOKEN}"}
    started = time.perf_counter()
    if kind == "ej200":
        response = client.post(
            "/cycle_validation/ej200/upload?session_id=carico", files=files, headers=headers
        )
    else:
        form = {"is_dr": "true" if kind == "dr" else "false"}
        response = client.post(
            "/cycle_validation/upload?session_id=carico", data=form, files=files, headers=headers
        )
    return response, time.perf_counter() - started


def _backend_module() -> Any:
    """`app_backend.py` sta nella cartella della v2, fuori dal pacchetto."""
    here = str(Path.cwd())
    if not Path("app_backend.py").is_file():
        raise CycleValidationError("Lancia `carico` dalla cartella della v2 (app_backend.py).")
    if here not in sys.path:
        sys.path.insert(0, here)
    import app_backend

    return app_backend


def local_environment(
    base: Mapping[str, str], machines: Path, settings: Path, workdir: Path
) -> dict[str, str]:
    """L'ambiente di `carico`: quello del PC più le sole differenze dal container. Le macchine
    dal file (Redshift dal PC non si raggiunge così), la conoscenza in una cartella
    temporanea; tutto il resto (puntatori, modello, tetto) dal secret, come in QA."""
    return {
        **base,
        "MACHINES_SOURCE": "file",
        "MACHINES_FILE": str(machines),
        "REDSHIFT_DATABASE": "",
        "CYCLE_VALIDATION_CONFIG": str(settings),
        "KNOWLEDGE_WORKDIR": str(workdir),
        "ENABLE_CLOUDWATCH_METRICS": "false",
    }


@app.command("carico")
def load_test(
    pdf: Annotated[
        list[Path] | None, typer.Argument(help="PDF o cartelle di PDF (MOS, DR, EJ200).")
    ] = None,
    lista: Annotated[
        Path | None, typer.Option(help="File con un percorso di PDF per riga.")
    ] = None,
    insieme: Annotated[
        int, typer.Option(help="Quanti caricamenti insieme (0 = tutti).", min=0)
    ] = 0,
    macchine: Annotated[
        Path, typer.Option(help="Macchine attive (dal comando `macchine`).")
    ] = Path("data/macchine_attive.json"),
    impostazioni: Annotated[
        Path, typer.Option(help="Impostazioni: quelle dell'immagine, come in QA.")
    ] = Path("config/settings.yaml"),
    dockerfile: Annotated[Path, typer.Option(help="Dockerfile scritto da `qa`.")] = DOCKERFILE,
    regione: Annotated[
        str | None, typer.Option(help="Regione del secret. Vuoto = REGION_NAME o l'ambiente.")
    ] = None,
) -> None:
    """Il servizio intero sul PC con il secret vero, più cicli insieme. Costa come le prove
    dal frontend (qualche centesimo per ciclo)."""
    import os

    from fastapi.testclient import TestClient

    from cycle_validation.api.secret_loader import bootstrap_environment
    from cycle_validation.api.settings import load_app_config

    try:
        files = _pdfs(list(pdf or []), lista)
        name = _secret_name(dockerfile)
        if not macchine.is_file():
            raise CycleValidationError(f"Non c'è {macchine}: prima il comando `macchine`.")
        settings = load_settings(impostazioni)
        backend = _backend_module()
    except CycleValidationError as error:
        raise fail(error) from error
    jobs = []
    for path in files:
        data = path.read_bytes()
        jobs.append((path, data, _kind(data, path.name, settings), fingerprint_of(data)))
    kinds = {kind: sum(1 for job in jobs if job[2] == kind) for kind in ("mos", "dr", "ej200")}
    typer.echo(
        f"Cicli: {len(jobs)} (" + ", ".join(f"{k} {n}" for k, n in kinds.items() if n) + ")."
    )

    recorder = _CostRecorder()
    before = dict(os.environ)
    try:
        with tempfile.TemporaryDirectory() as workdir:
            try:
                env = local_environment(os.environ, macchine, impostazioni, Path(workdir))
                region = regione or (env.get("REGION_NAME") or "").strip() or None
                client = _boto3().client("secretsmanager", region_name=region)
                imported = bootstrap_environment(client, name, env)
                # la libreria di accesso legge os.environ: l'ambiente di prova vale per il processo
                os.environ.update(env)
                config = load_app_config(env)
                started = time.perf_counter()
                services = backend.build_services(config, env)
                application = backend.create_app(
                    services,
                    token_validator=_LocalUser(),
                    permissions=_AllowAll(),
                    cloudwatch=recorder,
                )
            except CycleValidationError as error:
                raise fail(error) from error
            typer.echo(
                f"Secret: {len(imported)} chiavi; tetto {config.max_workers} validazioni insieme."
            )
            with TestClient(application) as http:
                startup = time.perf_counter() - started
                typer.echo(f"Avvio (conoscenza compresa): {startup:.1f} s.")
                broken = getattr(services.runner, "broken", {})
                if broken:
                    typer.echo("Profili spenti all'avvio: " + ", ".join(sorted(broken)) + ".")
                workers = insieme or len(jobs)
                with ThreadPoolExecutor(workers) as pool:
                    results = list(pool.map(lambda job: _send(http, job[0], job[1], job[2]), jobs))
                _wait(lambda: len(recorder.costs) >= sum(r.status_code == 200 for r, _ in results))
    finally:
        os.environ.clear()
        os.environ.update(before)

    _report(jobs, results, recorder.costs, startup, config.max_workers)


def _wait(done: Callable[[], bool], seconds: float = 5.0) -> None:
    """Il costo arriva in un thread a parte: si aspetta un poco che ci sia tutto."""
    deadline = time.monotonic() + seconds
    while not done() and time.monotonic() < deadline:
        time.sleep(0.05)


def _report(
    jobs: list[tuple[Path, bytes, str, str]],
    results: list[tuple[Any, float]],
    costs: list[float],
    startup: float,
    max_workers: int,
) -> None:
    """Una riga per ciclo, i tempi e il costo; codice 1 se qualcosa non è riuscito o è oltre il
    limite di Gunicorn."""
    failures = 0
    for (_, _, kind, fingerprint), (response, seconds) in zip(jobs, results, strict=True):
        state, errors, warnings, reason = _summary(response)
        if state != "succeeded":
            failures += 1
        line = (
            f"  {fingerprint} · {kind:5} · HTTP {response.status_code} · {state} · "
            f"{errors} Error · {warnings} Warning · {seconds:.0f} s"
        )
        typer.echo(line + (f" · {reason}" if reason else ""))
    times = [seconds for _, seconds in results]
    slowest = max(times)
    typer.echo(
        f"Tempi: mediana {median(times):.0f} s, il più lento {slowest:.0f} s "
        f"(limite {REQUEST_LIMIT_S} s); avvio {startup:.1f} s; tetto {max_workers}."
    )
    typer.echo(f"Costo totale: {sum(costs):.2f} $ ({len(costs)} validazioni con costo).")
    if failures or slowest >= REQUEST_LIMIT_S:
        typer.echo(f"Esito: DA GUARDARE ({failures} non riusciti).")
        raise typer.Exit(code=1)
    typer.echo("Esito: OK, tutti riusciti sotto il limite.")
