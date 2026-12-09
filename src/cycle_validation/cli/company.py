"""Comandi per l'azienda: `qa` (prepara la pubblicazione della v2 in QA, Dockerfile e
buildspec) e `macchine` (le macchine attive da Redshift in un file)."""

import json
import os
import re
import shutil
import time
from pathlib import Path
from typing import Annotated, Any

import typer

from cycle_validation.cli.common import (
    app,
    fail,
)
from cycle_validation.config import load_settings
from cycle_validation.errors import CycleValidationError


def _aws_client(service: str, region: str | None) -> Any:
    """Punto di sostituzione per i test."""
    import boto3

    return boto3.client(service, region_name=region)


def _aws_error(error: Exception) -> str:
    """Solo il codice dell'errore AWS: il messaggio può contenere ARN e numero di account."""
    response = getattr(error, "response", None)
    code = response.get("Error", {}).get("Code") if isinstance(response, dict) else None
    return code or type(error).__name__


def _field_names(values: dict[str, Any]) -> str:
    return ", ".join(sorted(key for key in values if not key.startswith("__"))) or "nessuno"


def _redshift_connector() -> Any:
    try:
        import redshift_connector
    except ImportError as error:
        raise CycleValidationError(
            "Per --diretto serve redshift_connector: lancia il comando con "
            "`uv run --with redshift_connector cycle-validation macchine ...`."
        ) from error
    return redshift_connector


def _compare_tables(given: str, v1: str) -> str:
    """Tabella data a mano contro quella della v1, senza dire i nomi."""

    def parts(name: str) -> list[str]:
        return name.replace('"', "").strip().lower().split(".")

    mine, theirs = parts(given), parts(v1)
    if mine == theirs:
        return "uguale a quella della v1"
    if mine[-1] == theirs[-1]:
        return "stesso nome di quella della v1, ma prima del punto è diversa"
    return "diversa da quella della v1"


def _direct_fetch(
    values: dict[str, Any],
    database: str | None,
    query: str,
    host: str | None = None,
    port: int | None = None,
    *,
    ssl: bool = True,
    times: dict[str, float] | None = None,
) -> list[str]:
    """Come la v1 (`RedshiftConnector`): host, porta, utente e password dal secret; `host` e
    `port`, se dati, al posto di quelli del secret (sul PC quelli di DBeaver, MG60)."""
    from cycle_validation.services.redshift import fetch_active_machines, secret_connection

    if not database:
        raise CycleValidationError("Manca il nome del database: indicalo con --database.")
    connect = secret_connection(
        lambda: values, _redshift_connector(), database, host=host, port=port, ssl=ssl
    )
    return fetch_active_machines(connect, query, times)


def _seconds(values: list[float]) -> str:
    """Un tempo, o da-a e media se sono più prove."""
    if len(values) == 1:
        return f"{values[0]:.1f} s"
    return f"{min(values):.1f}-{max(values):.1f} s (media {sum(values) / len(values):.1f} s)"


def _timing_lines(rounds: list[dict[str, float]]) -> list[str]:
    """I tempi delle letture: una riga per prova (se più di una) e il riassunto."""
    lines = []
    if len(rounds) > 1:
        lines = [
            f"Prova {i}: collegamento {r['collegamento']:.1f} s, lettura {r['lettura']:.1f} s."
            for i, r in enumerate(rounds, 1)
        ]
    lines.append(
        f"Tempi{f' su {len(rounds)} prove' if len(rounds) > 1 else ''}: collegamento "
        f"{_seconds([r['collegamento'] for r in rounds])}, lettura "
        f"{_seconds([r['lettura'] for r in rounds])}."
    )
    return lines


_COMPANY_ENV = ("CV_ENV_SECRET",)
PC_ENV = Path("data/pc.env")


def _pc_table(path: Path = PC_ENV) -> str | None:
    """La tabella provata dal PC (`REDSHIFT_TABLE` in `data/pc.env`), se c'è."""
    try:
        # `utf-8-sig`: su Windows alcuni editor mettono il BOM all'inizio del file
        text = path.read_text(encoding="utf-8-sig", errors="ignore")
    except OSError:
        return None
    for line in text.splitlines():
        name, _, value = line.partition("=")
        if name.strip().removeprefix("export ").strip() == "REDSHIFT_TABLE" and value.strip():
            return value.strip()
    return None


def _kept_machines(path: Path) -> dict[str, str]:
    """REDSHIFT_DATABASE e MACHINES_QUERY dal file per il secret scritto prima da `qa`."""
    try:
        old = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    if not isinstance(old, dict):
        return {}
    names = ("REDSHIFT_DATABASE", "MACHINES_QUERY")
    return {name: str(old[name]) for name in names if old.get(name)}


@app.command("qa")
def prepare_qa(
    conoscenza_civile: Annotated[
        str | None, typer.Option(help="current.json della conoscenza civile su S3.")
    ] = None,
    v1: Annotated[Path, typer.Option(help="Cartella della v1.")] = Path("../app_cycle_validation"),
    impostazioni: Annotated[
        Path, typer.Option(help="Impostazioni provate in locale (modello e regioni per il secret).")
    ] = Path("data/settings.yaml"),
    conoscenza_ej200: Annotated[
        str | None, typer.Option(help="current.json della conoscenza EJ200 su S3.")
    ] = None,
    buildspec: Annotated[Path, typer.Option(help="buildspec.yml del repository aziendale.")] = Path(
        "../buildspec.yml"
    ),
    torna_alla_v1: Annotated[
        bool, typer.Option(help="Rimette nel buildspec la cartella della v1 e basta.")
    ] = False,
) -> None:
    """Prepara la v2 per QA sul PC aziendale: Dockerfile dalla v1 (o, senza la v1, da quello già
    scritto) con solo il nome del secret, libreria di accesso in vendor/, le variabili per il
    secret in data/, buildspec sulla v2."""
    from cycle_validation.deploy import (
        SECRET_FILE,
        V1_FOLDER,
        read_v1_image,
        read_v1_wheel,
        read_written,
        render_dockerfile,
        switch_buildspec,
    )
    from cycle_validation.deploy import mentions as lines_with
    from cycle_validation.services.redshift import find_in_v1, machines_query

    try:
        if not buildspec.is_file():
            raise CycleValidationError(f"buildspec non trovato: {buildspec}")
        spec = buildspec.read_text(encoding="utf-8")
        if torna_alla_v1:
            if not v1.is_dir():
                raise CycleValidationError(
                    f"La cartella della v1 non c'è ({v1}): il buildspec resta sulla v2. Per "
                    "tornare indietro si annulla il commit della v2 su develop (COPILOT 6.5)."
                )
            back, count = switch_buildspec(spec, to_v2=False)
            if count:
                buildspec.write_text(back, encoding="utf-8")
            typer.echo(f"buildspec: percorsi rimessi sulla v1: {count}.")
            for line in lines_with(back, V1_FOLDER):
                typer.echo(f"  {line}")
            return
        if not conoscenza_civile:
            raise CycleValidationError("Manca --conoscenza-civile (current.json su S3).")
        if not conoscenza_ej200:
            # i cicli militari sono sempre accesi (deciso il 9-12): senza puntatore il servizio
            # cercherebbe la conoscenza EJ200 nel posto predefinito, che non è quello di prova
            raise CycleValidationError("Manca --conoscenza-ej200 (current.json su S3).")
        from_v1 = (v1 / "Dockerfile").is_file()
        table: str | None = None
        machines: dict[str, str] = {}
        if from_v1:
            image = read_v1_image((v1 / "Dockerfile").read_text(encoding="utf-8"))
            requirements = "\n".join(
                path.read_text(encoding="utf-8") for path in sorted(v1.glob("requirements*.txt"))
            )
            wheel, extras = read_v1_wheel(requirements)
            found = find_in_v1(v1)
            missing = [
                name
                for name, value in (
                    ("secret di ambiente", found.env_secret),
                    ("database", found.database),
                    ("tabella delle macchine", found.table),
                )
                if not value
            ]
            if missing:
                raise CycleValidationError(
                    "Nel codice della v1 non trovo: " + ", ".join(missing) + "."
                )
            env_secret, table = str(found.env_secret), str(found.table)
            machines = {
                "REDSHIFT_DATABASE": str(found.database),
                "MACHINES_QUERY": machines_query(table),
            }
            source = v1 / "vendor" / wheel
        else:
            # senza la v1: dal Dockerfile già scritto; database e query restano quelli del secret
            if not Path("Dockerfile").is_file():
                raise CycleValidationError(
                    f"Non c'è né la v1 ({v1}) né il Dockerfile della v2 scritto prima da `qa`."
                )
            image, wheel, extras, env_secret = read_written(
                Path("Dockerfile").read_text(encoding="utf-8")
            )
            source = Path("vendor") / wheel
            # database e query trovati quando c'era la v1 restano nel file per il secret
            machines = _kept_machines(Path(SECRET_FILE))
        agent = load_settings(impostazioni).agent
        model = {
            "CV_BEDROCK_MODEL_ID": agent.model,
            "CV_BEDROCK_REGION": agent.aws_region,
            "CV_TRANSCRIBE_MODEL_ID": agent.transcribe_model,
        }
        # tutte stringhe: il secret diventa variabili d'ambiente così com'è
        secret = {
            "MACHINES_SOURCE": "diretta",
            **machines,
            "CIVIL_KNOWLEDGE_POINTER": conoscenza_civile,
            "EJ200_KNOWLEDGE_POINTER": conoscenza_ej200,
            **{name: value for name, value in model.items() if value},
        }
        dockerfile = render_dockerfile(image, wheel, extras, {"CV_ENV_SECRET": env_secret})
        if not source.is_file():
            raise CycleValidationError(f"Il .whl della libreria non è in {source.parent}.")
        switched, count = switch_buildspec(spec)
        if not count and f"cd {V1_FOLDER}_v2" not in spec:
            raise CycleValidationError("Nel buildspec non trovo `cd app_cycle_validation`.")
    except (CycleValidationError, OSError) as error:
        raise fail(error) from error
    Path("vendor").mkdir(exist_ok=True)
    if from_v1:
        shutil.copyfile(source, Path("vendor") / wheel)
    Path("Dockerfile").write_text(dockerfile, encoding="utf-8")
    Path(SECRET_FILE).parent.mkdir(parents=True, exist_ok=True)
    Path(SECRET_FILE).write_text(json.dumps(secret, indent=2) + "\n", encoding="utf-8")
    if count:
        buildspec.write_text(switched, encoding="utf-8")
    if from_v1:
        typer.echo(
            f"Dalla v1: base e {len(image.certificates)} istruzioni sui certificati; libreria "
            f"{wheel}{extras} copiata in vendor; secret di ambiente, database e tabella trovati."
        )
    else:
        typer.echo(
            f"Senza la v1: base, {len(image.certificates)} istruzioni sui certificati, libreria "
            f"{wheel}{extras} e nome del secret dal Dockerfile già scritto; database e query "
            + (
                f"tenuti da {SECRET_FILE}."
                if machines
                else "restano quelli del secret (controlla-qa li verifica)."
            )
        )
    typer.echo(
        f"Variabili per il secret di ambiente in {SECRET_FILE} (valori non mostrati): "
        + ", ".join(secret)
        + f". Modello e regioni da {impostazioni}."
    )
    pc_table = _pc_table()
    if pc_table and table:
        # MG108: la tabella della v1 contro quella che dal PC dà le macchine (mai i nomi)
        typer.echo(f"Tabella del PC (data/pc.env): {_compare_tables(pc_table, table)}.")
    typer.echo(f"buildspec: percorsi spostati sulla v2: {count}.")
    for line in lines_with(switched, V1_FOLDER) + lines_with(switched, "ca-certificates"):
        typer.echo(f"  {line}")
    typer.echo("Dockerfile scritto (valori aziendali coperti):")
    shown = dockerfile
    for name in _COMPANY_ENV:
        shown = re.sub(rf'({name}=)"(?:[^"\\]|\\.)*"', r'\1"…"', shown)
    for line in shown.splitlines():
        typer.echo(f"  {line}")


@app.command("macchine")
def export_machines(
    v1: Annotated[
        Path | None,
        typer.Option(help="Cartella della v1: da lì si prendono nome del secret e tabella."),
    ] = None,
    secret: Annotated[str | None, typer.Option(help="Nome o ARN del secret di Redshift.")] = None,
    tabella: Annotated[
        str | None,
        typer.Option(
            help="Tabella delle macchine. Sul PC sta in data/pc.env (REDSHIFT_TABLE).",
            envvar="REDSHIFT_TABLE",
            show_envvar=False,
        ),
    ] = None,
    regione: Annotated[
        str | None, typer.Option(help="Regione del secret. Vuoto = ambiente.")
    ] = None,
    database: Annotated[
        str | None, typer.Option(help="Database di Redshift. Vuoto = dalla v1 o dal secret.")
    ] = None,
    diretto: Annotated[
        bool,
        typer.Option(
            help="Connessione diretta come la v1 (redshift_connector, porta del secret) invece "
            "della Data API."
        ),
    ] = False,
    indirizzo: Annotated[
        str | None,
        typer.Option(
            "--host",
            help="Host di Redshift al posto di quello del secret, con le credenziali del secret "
            "(sul PC quello di DBeaver, MG60). Vuol dire --diretto. Non si stampa mai.",
        ),
    ] = None,
    porta: Annotated[
        int | None,
        typer.Option(help="Porta al posto di quella del secret (con --host o --diretto)."),
    ] = None,
    senza_ssl: Annotated[
        bool,
        typer.Option(
            "--senza-ssl",
            help="Connessione senza SSL, come DBeaver sul PC (solo con --host: l'host di DBeaver "
            "risponde «Server refuses SSL», MG60).",
        ),
    ] = False,
    utente_mio: Annotated[
        bool,
        typer.Option(
            "--utente-mio",
            help="Chiede utente e password (nascosti) al posto di quelli del secret: sul PC le "
            "proprie credenziali di DBeaver (solo con --host). Non si scrivono né si stampano.",
        ),
    ] = False,
    out: Annotated[Path, typer.Option(help="File da scrivere.")] = Path(
        "data/macchine_attive.json"
    ),
    volte: Annotated[
        int,
        typer.Option(
            min=1,
            max=20,
            help="Quante volte collegarsi e leggere (con --host o --diretto): per misurare i "
            "tempi. Il file si scrive con l'ultima lettura.",
        ),
    ] = 1,
) -> None:
    """Scarica da Redshift l'elenco delle macchine attive (come la v1: `work_center_usage_cd =
    'TO'`) e lo scrive in un file JSON da passare a `run --machines`. Stampa solo il numero di
    macchine: niente nomi, host o valori del secret."""
    from cycle_validation.services.redshift import (
        cluster_database,
        data_api_target,
        fetch_with_data_api,
        find_in_v1,
        host_region,
        machines_query,
        secret_database,
    )

    if porta is not None and not (indirizzo or diretto):
        # con la Data API la porta non serve: meglio dirlo che ignorarla
        raise fail(CycleValidationError("--porta vale solo con --host o --diretto."))
    if volte > 1 and not (indirizzo or diretto):
        # la Data API non ha un collegamento da misurare
        raise fail(CycleValidationError("--volte vale solo con --host o --diretto."))
    if senza_ssl and not indirizzo:
        # mai senza SSL verso l'host del secret: solo verso quello dato a mano sul PC
        raise fail(CycleValidationError("--senza-ssl vale solo con --host."))
    if utente_mio and not indirizzo:
        raise fail(CycleValidationError("--utente-mio vale solo con --host."))
    found = find_in_v1(v1) if v1 is not None else None
    if found is not None:
        typer.echo(
            f"Dalla v1: nome del secret {'trovato' if found.secret else 'NON trovato'} nel "
            f"codice, secret di ambiente {'trovato' if found.env_secret else 'NON trovato'}, "
            f"tabella {'trovata' if found.table else 'NON trovata'}, database "
            + (
                f"letto dalla chiave {found.database_key} con {found.database_read}"
                if found.database_key
                else "scritto nel codice"
                if found.database
                else "NON trovato"
            )
            + "."
        )
    secrets = _aws_client("secretsmanager", regione)

    def read(name: str, what: str) -> dict[str, Any]:
        try:
            reply = secrets.get_secret_value(SecretId=name)
            values = json.loads(reply["SecretString"])
        except Exception as error:  # qualunque errore AWS diventa un messaggio corto
            raise fail(CycleValidationError(f"{what} non letto: {_aws_error(error)}.")) from error
        if not isinstance(values, dict):
            raise fail(CycleValidationError(f"{what}: non è un elenco di campi."))
        values["__arn__"] = reply.get("ARN", name)
        return values

    environment: dict[str, Any] = {}
    if (
        found is not None
        and found.env_secret
        and not (secret and (database or (found.database and not found.database_key)))
    ):
        # come la v1: SECRET_NAME (e a volte il database) stanno nel secret di ambiente
        environment = read(found.env_secret, "Secret di ambiente della v1")
    secret = secret or (found.secret if found else None)
    if not secret and environment:
        secret = str(environment.get("SECRET_NAME") or "") or None
        typer.echo(
            "Nel secret di ambiente: SECRET_NAME "
            + ("trovato." if secret else "NON trovato. Campi: " + _field_names(environment))
        )
    if tabella:
        # copiata dalla query di DBeaver: le virgolette non servono
        tabella = tabella.replace('"', "").strip()
    if tabella and found is not None and found.table:
        # solo il confronto: il nome della tabella non si stampa
        typer.echo(f"Tabella data: {_compare_tables(tabella, found.table)}.")
    tabella = tabella or (found.table if found else None)
    if not secret or not tabella:
        raise fail(CycleValidationError("Servono il nome del secret e la tabella delle macchine."))
    began = time.perf_counter()
    values = read(secret, "Secret di Redshift")
    secret_s = time.perf_counter() - began
    arn = str(values.pop("__arn__"))
    if database and found is not None and found.database and not found.database_key:
        # solo il confronto: il nome del database non si stampa
        same = database.strip() == found.database.strip()
        typer.echo(f"Database dato: {'uguale a' if same else 'diverso da'} quello della v1.")
    if not database and found is not None:
        key = found.database_key
        from_key = (
            str(values.get(key) or environment.get(key) or os.environ.get(key) or "") or None
            if key
            else None
        )
        database = from_key or found.database
        if key:
            typer.echo(
                f"Chiave {key} del database: "
                + ("trovata." if from_key else "NON trovata nei due secret né nell'ambiente.")
                + (
                    " Uso il valore predefinito scritto nel codice."
                    if not from_key and database
                    else ""
                )
            )
    database = database or secret_database(values)
    host = str(values.get("host") or "")
    cluster = values.get("dbClusterIdentifier") or (
        host.split(".")[0] if host and "redshift-serverless" not in host else None
    )
    if not database and cluster:
        # la v1 non trova il database nei secret: si usa quello creato con il cluster
        try:
            client = _aws_client("redshift", host_region(host) or regione)
            database = cluster_database(client, str(cluster))
        except Exception as error:
            typer.echo(f"Database del cluster non letto: {_aws_error(error)}.")
        else:
            typer.echo("Database del cluster: " + ("trovato." if database else "NON trovato."))
    if indirizzo:
        # solo il confronto: host e porta non si stampano mai
        same_host = indirizzo.strip().lower() == str(values.get("host") or "").strip().lower()
        same_port = porta is None or str(porta) == str(values.get("port") or 5439)
        typer.echo(
            f"Host dato: {'uguale a' if same_host else 'diverso da'} quello del secret; porta "
            f"{'uguale' if same_port else 'diversa'}" + ("; senza SSL." if senza_ssl else ".")
        )
    if utente_mio:
        # le proprie credenziali (quelle di DBeaver): solo in memoria, a schermo restano nascoste
        values = {
            **values,
            "username": typer.prompt("Utente", hide_input=True),
            "password": typer.prompt("Password", hide_input=True),
        }
        typer.echo("Credenziali: quelle date ora, non quelle del secret.")
    try:
        if diretto or indirizzo:
            kind = "connessione diretta" + (" con l'host dato" if indirizzo else "")
            query = machines_query(tabella)
            rounds: list[dict[str, float]] = []
            for _ in range(volte):
                rounds.append({})
                tags = sorted(
                    set(
                        _direct_fetch(
                            values,
                            database,
                            query,
                            indirizzo,
                            porta,
                            ssl=not senza_ssl,
                            times=rounds[-1],
                        )
                    )
                )
        else:
            region, parameters = data_api_target(values, arn, database)
            client = _aws_client("redshift-data", region or regione)
            began = time.perf_counter()
            tags = sorted(set(fetch_with_data_api(client, parameters, machines_query(tabella))))
            rounds = []
            typer.echo(f"Tempo della Data API: {time.perf_counter() - began:.1f} s.")
            kind = "serverless" if "WorkgroupName" in parameters else "cluster"
    except CycleValidationError as error:
        raise fail(error) from error
    except Exception as error:
        raise fail(CycleValidationError(f"Redshift non letto: {_aws_error(error)}.")) from error
    if not tags:
        raise fail(CycleValidationError("La query non ha restituito nessuna macchina attiva."))
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(tags, indent=0), encoding="utf-8")
    typer.echo(f"Secret di Redshift letto in {secret_s:.1f} s.")
    for line in _timing_lines(rounds) if rounds else []:
        typer.echo(line)
    typer.echo(f"Macchine attive: {len(tags)} (Redshift {kind}). Scritte in {out}.")
