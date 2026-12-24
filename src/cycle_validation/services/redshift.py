"""Macchine attive da un database SQL (in azienda Redshift).

Il modulo non apre connessioni da solo: riceve una funzione `connect()` che restituisce una
connessione DB-API (psycopg2, redshift_connector, o sqlite3 nei test). Le credenziali
restano a chi costruisce la connessione (per esempio da Secrets Manager).

La query reale sta in configurazione: la regola nota è `work_center_usage_cd = 'TO'`.

In alternativa `fetch_with_data_api` usa la Redshift Data API con un client boto3
`redshift-data`: nessun driver da installare, credenziali dal ruolo AWS.
"""

import ast
import contextlib
import logging
import re
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from cycle_validation.errors import CycleValidationError, SourceUnavailableError, aws_error_code
from cycle_validation.services.machines import LazyMachineRegistry

log = logging.getLogger(__name__)

DEFAULT_TTL_S = 900.0
# Dopo un errore di lettura, quanto aspettare prima di riprovare (vedi LazyMachineRegistry).
RETRY_AFTER_S = 60.0
_FAILED = {"FAILED", "ABORTED"}
DEFAULT_QUERY = "SELECT DISTINCT work_center_cd FROM work_centers WHERE work_center_usage_cd = 'TO'"


def fetch_active_machines(
    connect: Callable[[], Any],
    query: str = DEFAULT_QUERY,
    times: dict[str, float] | None = None,
) -> list[str]:
    """Esegue la query e restituisce le targhe della prima colonna. Se `times` è dato, ci
    scrive i secondi del collegamento (secret e connessione) e della lettura (query)."""
    try:
        began = time.perf_counter()
        connection = connect()
        connected = time.perf_counter()
        if times is not None:
            times["collegamento"] = connected - began
        try:
            cursor = connection.cursor()
            try:
                cursor.execute(query)
                tags = [str(row[0]).strip() for row in cursor.fetchall() if row[0] is not None]
            finally:
                cursor.close()
        finally:
            connection.close()
        if times is not None:
            times["lettura"] = time.perf_counter() - connected
        return tags
    except Exception as exc:
        notes = "".join(f"; {note}" for note in getattr(exc, "__notes__", ()))
        raise SourceUnavailableError(
            f"Registro macchine non raggiungibile ({connection_failure(exc)}{notes})."
        ) from exc


# Codici SQLSTATE che dicono «il server ha risposto ma non fa entrare».
_REFUSED = {"28000": "utente o password", "28P01": "password"}
# Codici dopo l'accesso riuscito: il problema è nel database, non nella rete né nell'utente.
_AFTER_LOGIN = {
    "3D000": "database non trovato",
    "42P01": "tabella non trovata in questo database",
    "42501": "l'utente non ha il permesso sulla tabella",
}


def connection_failure(exc: BaseException) -> str:
    """La causa di un errore di connessione, senza host, utente né testo del server: dal PC
    serve sapere se la rete non arriva, se il certificato non va o se il server rifiuta
    l'accesso (MG60). `redshift_connector` mette nel primo argomento il messaggio del server
    (un dizionario con il codice in `C`) o una frase fissa, nel secondo l'errore di rete."""
    name = type(exc).__name__
    args = getattr(exc, "args", ())
    first = args[0] if args else None
    if isinstance(first, dict):
        code = str(first.get("C") or "?")
        if code in _REFUSED:
            return f"{name}, il server rifiuta l'accesso: {_REFUSED[code]} (codice {code})"
        if code in _AFTER_LOGIN:
            return f"{name}, {_AFTER_LOGIN[code]} (codice {code})"
        return f"{name}, il server risponde con il codice {code}"
    cause = next((a for a in args[1:] if isinstance(a, BaseException)), None) or exc.__cause__
    if first in ("communication error", "connection time out") and cause is not None:
        return f"{name}, {first}: {type(cause).__name__}"
    if first == "Server refuses SSL":
        # redshift_connector lo dice per ogni risposta diversa da «S», anche per nessuna
        # risposta: il server accetta la connessione e la chiude subito (Redshift in pausa o
        # spento, visto in QA di sabato 12-12) oppure non usa SSL (l'host di DBeaver)
        return f"{name}, {first}: chiude subito (Redshift in pausa o spento) o è senza SSL"
    if first == "connection time out":
        return f"{name}, {first}"
    # errore AWS: per esempio il secret di Redshift non leggibile
    aws_code = aws_error_code(exc)
    return f"{name}: {aws_code}" if aws_code else name


def redshift_machine_registry(
    connect: Callable[[], Any],
    query: str = DEFAULT_QUERY,
    *,
    ttl_s: float | None = DEFAULT_TTL_S,
    clock: Callable[[], float] = time.monotonic,
) -> LazyMachineRegistry:
    """Registro che interroga il database alla prima domanda e rinnova l'elenco ogni `ttl_s`
    secondi: in un servizio che resta acceso una macchina attivata o dismessa dopo l'avvio
    non deve produrre un esito su dati vecchi."""
    return LazyMachineRegistry(
        lambda: fetch_active_machines(connect, query), ttl_s, clock, RETRY_AFTER_S
    )


def secret_connection(
    read_secret: Callable[[], Mapping[str, Any]],
    driver: Any,
    database: str,
    *,
    timeout_s: int = 20,
    host: str | None = None,
    port: int | None = None,
    ssl: bool = True,
) -> Callable[[], Any]:
    """Come la v1 (`RedshiftConnector`): a ogni lettura dell'elenco rilegge il secret (una
    password ruotata funziona senza riavvio) e apre una connessione con host, porta, utente e
    password del secret. `host` e `port`, se dati, prendono il posto di quelli del secret: sul PC
    l'indirizzo che si raggiunge (quello di DBeaver, MG60). `ssl=False` solo con `host` (lo
    controlla chi chiama): l'host di DBeaver sul PC non accetta SSL. `driver` è il modulo
    `redshift_connector`."""

    def connect() -> Any:
        values = read_secret()
        address = (host or "").strip() or str(values.get("host") or "").strip()
        if not address:
            raise SourceUnavailableError("Nel secret di Redshift manca host.")
        used = port or int(values.get("port") or 5439)
        origin = "data a parte" if port else "dal secret" if values.get("port") else "di serie"
        try:
            return driver.connect(
                host=address,
                port=used,
                database=database,
                user=str(values.get("username") or ""),
                password=str(values.get("password") or ""),
                timeout=timeout_s,
                ssl=ssl,
            )
        except Exception as exc:
            # nel log del guasto: porta e SSL (la v1 usa la 5439 e l'SSL di serie), mai host
            exc.add_note(f"porta {used} {origin}, {'con' if ssl else 'senza'} SSL")
            raise

    return connect


def _first_column(record: list[dict[str, Any]]) -> str | None:
    if not record or record[0].get("isNull"):
        return None
    value = next(iter(record[0].values()), None)
    return None if value is None else str(value).strip() or None


def _cancel(client: Any, statement: str) -> None:
    """Ferma una query che nessuno aspetta più. Se non si può (il permesso manca) pazienza: finisce
    da sola, e l'errore da dire è il tempo superato."""
    try:
        client.cancel_statement(Id=statement)
    except Exception as exc:
        log.warning("Query delle macchine attive non fermata (%s).", type(exc).__name__)


def fetch_with_data_api(
    client: Any,
    parameters: dict[str, str],
    query: str,
    *,
    poll_s: float = 0.5,
    timeout_s: float = 60.0,
    sleep: Callable[[float], None] = time.sleep,
    clock: Callable[[], float] = time.monotonic,
) -> list[str]:
    """Esegue la query con la Data API, aspetta la fine e legge tutte le pagine. `timeout_s` conta
    anche il tempo delle chiamate; allo scadere la query si ferma.
    `parameters`: Database e WorkgroupName, oppure ClusterIdentifier con DbUser o SecretArn."""
    end = clock() + timeout_s
    step = "ExecuteStatement"
    try:
        statement = client.execute_statement(**parameters, Sql=query)["Id"]
        step = "DescribeStatement"
        while True:
            status = client.describe_statement(Id=statement)
            state = status.get("Status")
            if state == "FINISHED":
                break
            if state in _FAILED:
                # solo lo stato: il testo dell'errore di Redshift può nominare schema,
                # tabella o cluster, e finirebbe nel log e nelle celle delle targhe
                raise SourceUnavailableError(f"Query delle macchine attive {state}.")
            if clock() >= end:
                _cancel(client, statement)
                raise SourceUnavailableError(
                    f"Query delle macchine attive oltre il tempo massimo ({timeout_s:.0f} s)."
                )
            sleep(poll_s)
        tags: list[str] = []
        token: str | None = None
        step = "GetStatementResult"
        while True:
            page = client.get_statement_result(
                Id=statement, **({"NextToken": token} if token else {})
            )
            tags += [tag for record in page.get("Records", []) if (tag := _first_column(record))]
            token = page.get("NextToken")
            if not token:
                return tags
    except SourceUnavailableError:
        raise
    except Exception as exc:
        code = aws_error_code(exc)
        kind = f"{type(exc).__name__}: {code}" if code else type(exc).__name__
        raise SourceUnavailableError(
            f"Registro macchine non raggiungibile ({kind}, {step})."
        ) from exc


def data_api_registry(
    client: Any,
    parameters: dict[str, str],
    query: str = DEFAULT_QUERY,
    *,
    ttl_s: float | None = DEFAULT_TTL_S,
    clock: Callable[[], float] = time.monotonic,
) -> LazyMachineRegistry:
    """Come `redshift_machine_registry`, ma con la Data API."""
    return LazyMachineRegistry(
        lambda: fetch_with_data_api(client, parameters, query), ttl_s, clock, RETRY_AFTER_S
    )


# --- elenco delle macchine attive per le prove sul PC ------------------------------------------
# La v1 legge Redshift con `redshift_connector` e le credenziali di un secret (`SECRET_NAME`
# in `config.py`). Per le prove sul PC la v2 prende dalla v1 il nome del secret e la tabella,
# legge host e database dal secret e fa la query con la Data API (HTTPS: niente porta 5439).

_SECRET_NAME = re.compile(
    r"""SECRET_NAME\s*[:=]\s*(?:[\w.]+\(\s*["']\w+["']\s*,\s*)?["']([^"']+)["']"""
)
# la v1 legge all'avvio un secret «di ambiente» che mette le sue chiavi (SECRET_NAME compreso)
# nelle variabili d'ambiente: `load_secrets("<nome>")` in app_backend.py
_LOAD_SECRETS = re.compile(r"""load_secrets\(\s*["']([^"']+)["']""")
# MG108: la tabella è quella del primo `FROM` dopo il `SELECT`, nella stringa Python che contiene
# `work_center_usage_cd` (la query). Prima si cercava nel testo del file: nella v1 la parola c'è
# prima in un messaggio, e il `FROM` trovato era una riga `from ... import` di Python. Le stringhe
# si leggono con `ast`, così una query spezzata in più pezzi («"...from s.t as t "» a capo
# «f"where ..."», o con `+`) è una sola stringa; i messaggi e i commenti non hanno `SELECT`.
_QUERY_TABLE = re.compile(
    r'\bselect\b.*?\bfrom\s+("?[A-Za-z_]\w*"?(?:\s*\.\s*"?[A-Za-z_]\w*"?){0,2})',
    re.IGNORECASE | re.DOTALL,
)
_USAGE = re.compile(r"\bwork_center_usage_cd\b", re.IGNORECASE)
_TABLE = re.compile(r"^[A-Za-z_][\w]*(?:\.[A-Za-z_][\w]*){0,2}$")
_SKIP = {".venv", "venv", "node_modules", "__pycache__", ".git"}
# il database della connessione: nella v1 `RedshiftConnector(database=REDSHIFT_DBNAME)`, con
# `..., REDSHIFT_DBNAME = get_db_credentials()` definita in un altro file. Si segue il valore
# nel codice (assegnazioni, tuple restituite da una funzione) fino a un testo scritto nel codice
# o a una chiave letta da un secret o dall'ambiente (`x["K"]`, `.get("K")`, `getenv("K")`).
_DB_ARGS = {"database", "dbname", "db_name"}


@dataclass(frozen=True)
class V1Redshift:
    """Come la v1 legge le macchine: secret, tabella, secret d'ambiente."""

    secret: str | None
    table: str | None
    env_secret: str | None = None
    database: str | None = None
    database_key: str | None = None
    # come la v1 legge la chiave: "[...]" (deve esserci), ".get()" o ".getenv()" (può mancare)
    database_read: str | None = None


def find_in_v1(folder: Path) -> V1Redshift:
    """Nome del secret e tabella delle macchine, cercati nei file Python della v1."""
    secret: str | None = None
    table: str | None = None
    env_secret: str | None = None
    trees: list[ast.Module] = []
    for path in sorted(folder.rglob("*.py")):
        if _SKIP & set(path.parts):
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        if secret is None and (match := _SECRET_NAME.search(text)) is not None:
            secret = match[1]
        if env_secret is None and (match := _LOAD_SECRETS.search(text)) is not None:
            env_secret = match[1]
        with contextlib.suppress(SyntaxError, ValueError):
            tree = ast.parse(text)
            trees.append(tree)
            if table is None:
                table = _table_in(tree)
    database, database_key, database_read = _database_in(trees)
    return V1Redshift(secret, table, env_secret, database, database_key, database_read)


def _table_in(tree: ast.Module) -> str | None:
    """La tabella della query delle macchine attive in un file della v1, se c'è (MG108): la
    prima stringa (nell'ordine del file) con `work_center_usage_cd` e `SELECT ... FROM`."""
    found: list[tuple[int, int, str]] = []
    for node in ast.walk(tree):
        text = _joined(node)
        if text is None or _USAGE.search(text) is None:
            continue
        if (match := _QUERY_TABLE.search(text)) is not None:
            table = re.sub(r'[\s"]', "", match[1])
            found.append((getattr(node, "lineno", 0), getattr(node, "col_offset", 0), table))
    return min(found)[2] if found else None


def _joined(node: ast.AST) -> str | None:
    """Il testo di una stringa del codice: f-string con «{}» al posto dei valori, pezzi uniti
    con `+` messi insieme (i pezzi uno dopo l'altro sono già una stringa sola per Python)."""
    if isinstance(node, ast.Constant):
        return node.value if isinstance(node.value, str) else None
    if isinstance(node, ast.JoinedStr):
        return "".join(_text(part) or "{}" for part in node.values)
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        left, right = _joined(node.left), _joined(node.right)
        if left is not None and right is not None:
            return left + right
    return None


# testo nel codice, chiave, come la v1 legge la chiave
type _Found = tuple[str | None, str | None, str | None]


def _database_in(trees: list[ast.Module]) -> _Found:
    """(testo nel codice, chiave, come la v1 legge la chiave): la chiave, se c'è, vale più del
    testo (che è il suo valore predefinito, come in `.get("K", "predefinito")`)."""
    functions = {
        node.name: node
        for tree in trees
        for node in ast.walk(tree)
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef)
    }
    for tree in trees:
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            for keyword in node.keywords:
                if keyword.arg in _DB_ARGS:
                    found = _resolve(keyword.value, tree, functions, 0)
                    if found[:2] != (None, None):
                        return found
    return None, None, None


def _text(node: ast.AST | None) -> str | None:
    return node.value if isinstance(node, ast.Constant) and isinstance(node.value, str) else None


def _call_name(call: ast.Call) -> str:
    """Il nome della funzione chiamata: `f(...)` e `x.f(...)` danno `f`."""
    func = call.func
    return func.attr if isinstance(func, ast.Attribute) else getattr(func, "id", "")


def _resolve(node: ast.AST, scope: ast.AST, functions: dict[str, Any], depth: int) -> _Found:
    """Segue un'espressione del codice della v1 fino al suo valore: (testo scritto nel codice,
    chiave letta da un secret o dall'ambiente, come si legge la chiave). `scope` è il file o la
    funzione in cui sta, `functions` le funzioni della v1 per nome; oltre `depth` 6 si smette."""
    if depth > 6:
        return None, None, None
    if (literal := _text(node)) is not None:
        return literal, None, None
    if isinstance(node, ast.Subscript) and (key := _text(node.slice)) is not None:
        # `credentials["database"]` con `credentials = {..., "database": "..."}` (la v1)
        if isinstance(node.value, ast.Name):
            entry = _dict_entry(node.value.id, key, scope)
            if entry is not None:
                return _resolve(entry, scope, functions, depth + 1)
        return None, key, "[...]"
    if isinstance(node, ast.Call) and node.args and (key := _text(node.args[0])) is not None:
        name = _call_name(node)
        if name in {"get", "getenv"}:
            return (_text(node.args[1]) if len(node.args) > 1 else None), key, f".{name}()"
    if isinstance(node, ast.Name):
        return _resolve_name(node.id, scope, functions, depth)
    return None, None, None


def _resolve_name(name: str, scope: ast.AST, functions: dict[str, Any], depth: int) -> _Found:
    """Il valore di una variabile: la prima assegnazione trovata, anche dentro una tupla."""
    for assign in ast.walk(scope):
        if isinstance(assign, ast.Assign):
            targets, value = assign.targets, assign.value
        elif isinstance(assign, ast.AnnAssign) and assign.value is not None:
            targets, value = [assign.target], assign.value
        else:
            continue
        for target in targets:
            if isinstance(target, ast.Name) and target.id == name:
                return _resolve(value, scope, functions, depth + 1)
            if isinstance(target, ast.Tuple):
                names = [getattr(item, "id", None) for item in target.elts]
                if name in names:
                    return _from_tuple(value, names.index(name), scope, functions, depth)
    return None, None, None


def _dict_entry(name: str, key: str, scope: ast.AST) -> ast.AST | None:
    """Il valore di `key` nel dizionario scritto assegnato a `name`, se c'è."""
    for node in ast.walk(scope):
        if (
            isinstance(node, ast.Assign)
            and any(isinstance(t, ast.Name) and t.id == name for t in node.targets)
            and isinstance(node.value, ast.Dict)
        ):
            for item_key, value in zip(node.value.keys, node.value.values, strict=True):
                if _text(item_key) == key:
                    return value
    return None


def _from_tuple(
    value: ast.AST, index: int, scope: ast.AST, functions: dict[str, Any], depth: int
) -> _Found:
    """L'elemento `index` di una tupla scritta o restituita da una funzione della v1."""
    if isinstance(value, ast.Tuple) and index < len(value.elts):
        return _resolve(value.elts[index], scope, functions, depth + 1)
    if isinstance(value, ast.Call):
        function = functions.get(_call_name(value))
        if function is not None:
            for node in ast.walk(function):
                if isinstance(node, ast.Return) and node.value is not None:
                    found = _from_tuple(node.value, index, function, functions, depth + 1)
                    if found[:2] != (None, None):
                        return found
    return None, None, None


def cluster_database(client: Any, cluster: str) -> str | None:
    """Il database creato con il cluster (`DBName` di `describe_clusters`): quello da usare
    quando la v1 non ne trova uno nei secret."""
    clusters = client.describe_clusters(ClusterIdentifier=cluster).get("Clusters") or []
    name = clusters[0].get("DBName") if clusters else None
    return str(name) if name else None


def secret_database(values: Mapping[str, Any]) -> str | None:
    """Il database scritto nel secret, se c'è (i nomi dei campi cambiano da secret a secret)."""
    return next(
        (
            str(values[key])
            for key in ("dbname", "database", "db_name", "dbName")
            if values.get(key)
        ),
        None,
    )


def host_region(host: str) -> str | None:
    """La regione AWS scritta nel nome dell'host Redshift."""
    match = re.search(r"\.([a-z]{2}(?:-[a-z]+)+-\d)\.redshift", host)
    return match[1] if match else None


def machines_query(table: str) -> str:
    """La query delle macchine attive, sulla tabella indicata."""
    if not _TABLE.fullmatch(table):
        raise CycleValidationError("Nome della tabella delle macchine non valido.")
    return f"SELECT DISTINCT work_center_cd FROM {table} WHERE work_center_usage_cd = 'TO'"


def data_api_target(
    values: Mapping[str, Any], secret_arn: str, database: str | None = None
) -> tuple[str | None, dict[str, str]]:
    """Regione e parametri della Data API dai campi del secret della v1 (host e database).
    `database` vale più del secret (la v1 può averlo nel codice o nel secret di ambiente).
    I valori non si stampano mai: nell'errore ci sono solo i nomi dei campi."""
    host = str(values.get("host") or values.get("hostname") or "")
    database = database or secret_database(values)
    fields = ", ".join(sorted(values)) or "nessuno"
    if not host:
        raise CycleValidationError(f"Nel secret manca host. Campi presenti: {fields}.")
    if not database:
        raise CycleValidationError(
            f"Manca il nome del database: non è nel secret (campi presenti: {fields}) né "
            "nel codice della v1. Indicalo con --database."
        )
    parameters = {"Database": database, "SecretArn": secret_arn}
    if "redshift-serverless" in host:
        parameters["WorkgroupName"] = host.split(".")[0]
    else:
        cluster = values.get("dbClusterIdentifier") or host.split(".")[0]
        parameters["ClusterIdentifier"] = str(cluster)
    return host_region(host), parameters
