"""Elenco delle macchine attive da Redshift per le prove sul PC (comando `macchine`)."""

import json
from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner

from cycle_validation import cli
from cycle_validation.errors import CycleValidationError
from cycle_validation.services.redshift import data_api_target, find_in_v1, machines_query

V1_CONFIG = 'import os\n# Redshift Configuration\nSECRET_NAME = os.getenv("SECRET_NAME", "nome/del-secret")\n'
V1_QUERY = (
    "def verify_active_TM(tags):\n"
    '    sql = """SELECT work_center_cd\n'
    "             FROM schema_x.tabella_y\n"
    '             WHERE work_center_usage_cd = \'TO\'"""\n'
)


def _v1(tmp_path: Path) -> Path:
    (tmp_path / "config.py").write_text(V1_CONFIG, encoding="utf-8")
    (tmp_path / "tools").mkdir()
    (tmp_path / "tools" / "machines.py").write_text(V1_QUERY, encoding="utf-8")
    return tmp_path


def test_secret_name_and_table_come_from_the_v1_code(tmp_path: Path) -> None:
    found = find_in_v1(_v1(tmp_path))
    assert found.secret == "nome/del-secret"
    assert found.table == "schema_x.tabella_y"


# MG108: come nella v1 (risposta di Copilot del 4-12), con nomi inventati: la parola compare
# prima in un messaggio, ci sono righe `from ... import`, la query è spezzata in più stringhe
V1_REAL_LAYOUT = (
    "from functools import lru_cache\n"
    "from typing import Optional\n"
    "INACTIVE = \"Error found: machine code '{}' not present among active machines "
    "(work_center_usage_cd='TO').\"\n"
    "@lru_cache(maxsize=512)\n"
    "def verify_active_TM(tm_code: str) -> Optional[bool]:\n"
    '    tm_code_sql = tm_code.strip().replace("\'", "\'\'")\n'
    "    query = (\n"
    '        "select t.work_center_cd "\n'
    '        "from schema_x.tabella_y as t "\n'
    "        \"where t.work_center_usage_cd = 'TO' \"\n"
    "        f\"and t.work_center_cd = '{tm_code_sql}'\"\n"
    "    )\n"
)


@pytest.mark.parametrize(
    "layout",
    [
        V1_REAL_LAYOUT,
        V1_REAL_LAYOUT.replace('"from schema_x', 'f"from schema_x'),
        (
            "from typing import Any\n"
            'query = f"""\n'
            "    select t.work_center_cd\n"
            "    from schema_x.tabella_y t\n"
            "    where t.work_center_usage_cd = 'TO'\n"
            "      and t.work_center_cd = '{tm}'\n"
            '"""\n'
        ),
        # dalla code review del 4-12: altri modi di scrivere la stessa query
        'q = \'SELECT X FROM "schema_x"."tabella_y" WHERE WORK_CENTER_USAGE_CD = 1\'\n',
        "q = 'select a.x from schema_x.tabella_y a join s.u b on a.id = b.id"
        " where a.work_center_usage_cd = 1'\n",
        "q = 'select x from schema_x.tabella_y where id in (select id from s.k)"
        " and work_center_usage_cd = 1'\n",
        "q = 'select x from schema_x.tabella_y ' \\\n    'where work_center_usage_cd = 1'\n",
        "q = 'select x from schema_x.tabella_y ' + 'where work_center_usage_cd = 1'\n",
        (
            '"""Legge i dati from Redshift where serve."""\n'
            "q1 = 'select * from s.altra where id = 1'\n"
            "log = 'manca work_center_usage_cd'\n"
            "q2 = 'select work_center_usage_cd from schema_x.tabella_y"
            " where work_center_usage_cd = 1'\n"
        ),
    ],
)
def test_table_is_the_one_of_the_query_not_an_import(tmp_path: Path, layout: str) -> None:
    (tmp_path / "main_validation.py").write_text(layout, encoding="utf-8")
    assert find_in_v1(tmp_path).table == "schema_x.tabella_y"


def test_no_query_means_no_table(tmp_path: Path) -> None:
    text = "from typing import Any\nMSG = 'not among active machines (work_center_usage_cd)'\n"
    (tmp_path / "main_validation.py").write_text(text, encoding="utf-8")
    assert find_in_v1(tmp_path).table is None


def test_query_is_the_v1_rule_and_refuses_odd_table_names() -> None:
    assert machines_query("s.t") == (
        "SELECT DISTINCT work_center_cd FROM s.t WHERE work_center_usage_cd = 'TO'"
    )
    with pytest.raises(CycleValidationError):
        machines_query("t; DROP TABLE x")


def test_cluster_and_region_come_from_the_secret_host() -> None:
    values = {"host": "mio-cluster.abc.eu-west-1.redshift.amazonaws.com", "dbname": "db"}
    region, parameters = data_api_target(values, "arn:secret")
    assert region == "eu-west-1"
    assert parameters == {
        "Database": "db",
        "SecretArn": "arn:secret",
        "ClusterIdentifier": "mio-cluster",
    }


def test_serverless_host_gives_the_workgroup() -> None:
    values = {"host": "wg.123.eu-south-1.redshift-serverless.amazonaws.com", "database": "db"}
    _, parameters = data_api_target(values, "arn")
    assert parameters["WorkgroupName"] == "wg"


def test_missing_fields_are_named_without_values() -> None:
    with pytest.raises(CycleValidationError) as error:
        data_api_target({"username": "u", "password": "segretissima"}, "arn")
    assert "password, username" in str(error.value)
    assert "segretissima" not in str(error.value)


class FakeSecrets:
    def get_secret_value(self, SecretId: str) -> dict[str, str]:
        assert SecretId == "nome/del-secret"
        values = {"host": "c1.x.eu-south-1.redshift.amazonaws.com", "dbname": "db", "password": "p"}
        return {"SecretString": json.dumps(values), "ARN": "arn:secret"}


class FakeDataApi:
    def __init__(self) -> None:
        self.sql = ""

    def execute_statement(self, **kwargs: Any) -> dict[str, str]:
        self.sql = kwargs["Sql"]
        assert kwargs["ClusterIdentifier"] == "c1"
        return {"Id": "q1"}

    def describe_statement(self, Id: str) -> dict[str, str]:
        return {"Status": "FINISHED"}

    def get_statement_result(self, Id: str, **_: Any) -> dict[str, Any]:
        rows = ["TM-2", "TM-1", "TM-2"]
        return {"Records": [[{"stringValue": tag}] for tag in rows]}


def test_macchine_writes_the_active_machines_and_prints_only_the_count(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    data_api = FakeDataApi()
    clients: dict[str, Any] = {"secretsmanager": FakeSecrets(), "redshift-data": data_api}
    monkeypatch.setattr(cli.company, "_aws_client", lambda service, region: clients[service])
    out = tmp_path / "data" / "macchine_attive.json"
    result = CliRunner().invoke(
        cli.app, ["macchine", "--v1", str(_v1(tmp_path)), "--out", str(out)]
    )
    assert result.exit_code == 0, result.output
    assert json.loads(out.read_text(encoding="utf-8")) == ["TM-1", "TM-2"]
    assert "tabella_y" in data_api.sql
    assert "Macchine attive: 2 (Redshift cluster)" in result.output
    assert "c1" not in result.output and "nome/del-secret" not in result.output


def test_macchine_prints_only_the_aws_error_code(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    class Denied(Exception):
        def __init__(self, message: str) -> None:
            super().__init__(message)
            self.response = {"Error": {"Code": "AccessDeniedException", "Message": message}}

    class NoSecrets:
        def get_secret_value(self, SecretId: str) -> None:
            raise Denied("arn:aws:iam::123:x")

    monkeypatch.setattr(cli.company, "_aws_client", lambda service, region: NoSecrets())
    result = CliRunner().invoke(cli.app, ["macchine", "--v1", str(_v1(tmp_path))])
    assert result.exit_code != 0
    assert "AccessDeniedException" in result.output
    assert "123" not in result.output


def test_the_redshift_secret_name_can_come_from_the_v1_environment_secret(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Come la v1: `SECRET_NAME = os.getenv("SECRET_NAME")` senza valore nel codice, e
    `load_secrets("<ambiente>")` all'avvio mette SECRET_NAME nelle variabili d'ambiente."""
    (tmp_path / "config.py").write_text('SECRET_NAME = os.getenv("SECRET_NAME")\n', "utf-8")
    (tmp_path / "app_backend.py").write_text('load_secrets("ambiente/v1")\n', "utf-8")
    (tmp_path / "machines.py").write_text(V1_QUERY, encoding="utf-8")
    found = find_in_v1(tmp_path)
    assert (found.secret, found.env_secret) == (None, "ambiente/v1")

    class Secrets:
        def get_secret_value(self, SecretId: str) -> dict[str, str]:
            if SecretId == "ambiente/v1":
                values = {"SECRET_NAME": "nome/del-secret", "ALTRO": "x"}
                return {"SecretString": json.dumps(values), "ARN": "arn:env"}
            return FakeSecrets().get_secret_value(SecretId)

    clients: dict[str, Any] = {"secretsmanager": Secrets(), "redshift-data": FakeDataApi()}
    monkeypatch.setattr(cli.company, "_aws_client", lambda service, region: clients[service])
    out = tmp_path / "m.json"
    result = CliRunner().invoke(cli.app, ["macchine", "--v1", str(tmp_path), "--out", str(out)])
    assert result.exit_code == 0, result.output
    assert "Nel secret di ambiente: SECRET_NAME trovato." in result.output
    assert json.loads(out.read_text(encoding="utf-8")) == ["TM-1", "TM-2"]
    assert "nome/del-secret" not in result.output


def test_the_database_can_be_written_in_the_v1_connection(tmp_path: Path) -> None:
    (tmp_path / "tm.py").write_text(
        "import redshift_connector\n"
        "conn = redshift_connector.connect(host=h, database='db_v1', port=5439)\n",
        "utf-8",
    )
    found = find_in_v1(tmp_path)
    assert (found.database, found.database_key) == ("db_v1", None)


def test_the_database_can_be_a_key_read_by_the_v1(tmp_path: Path) -> None:
    (tmp_path / "tm.py").write_text(
        "import redshift_connector\n"
        'conn = redshift_connector.connect(host=h, database=os.getenv("REDSHIFT_DB"))\n',
        "utf-8",
    )
    assert find_in_v1(tmp_path).database_key == "REDSHIFT_DB"
    (tmp_path / "tm.py").write_text(
        "import redshift_connector\nc = redshift_connector.connect(database=config.DB_NAME)\n",
        "utf-8",
    )
    assert find_in_v1(tmp_path).database_key is None  # attributo di un modulo: non si segue


def test_a_missing_database_asks_for_the_option() -> None:
    values = {"host": "c.x.eu-west-1.redshift.amazonaws.com", "password": "segretissima"}
    with pytest.raises(CycleValidationError) as error:
        data_api_target(values, "arn")
    assert "--database" in str(error.value) and "segretissima" not in str(error.value)
    _, parameters = data_api_target(values, "arn", "db")
    assert parameters["Database"] == "db"


def test_secret_without_database_takes_it_from_the_v1_environment_secret(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Come al PC aziendale: il secret di Redshift ha dbClusterIdentifier, host, porta e
    credenziali ma non il database, che la v1 legge da una chiave del secret di ambiente."""
    (tmp_path / "app_backend.py").write_text('load_secrets("ambiente/v1")\n', "utf-8")
    (tmp_path / "machines.py").write_text(
        V1_QUERY
        + 'import redshift_connector\nc = redshift_connector.connect(database=os.getenv("RS_DB"))\n',
        "utf-8",
    )

    class Secrets:
        def get_secret_value(self, SecretId: str) -> dict[str, str]:
            if SecretId == "ambiente/v1":
                values = {"SECRET_NAME": "nome/del-secret", "RS_DB": "db"}
            else:
                values = {
                    "dbClusterIdentifier": "c1",
                    "engine": "redshift",
                    "host": "c1.x.eu-south-1.redshift.amazonaws.com",
                    "password": "p",
                    "port": "5439",
                    "username": "u",
                }
            return {"SecretString": json.dumps(values), "ARN": "arn:" + SecretId}

    data_api = FakeDataApi()
    clients: dict[str, Any] = {"secretsmanager": Secrets(), "redshift-data": data_api}
    monkeypatch.setattr(cli.company, "_aws_client", lambda service, region: clients[service])
    out = tmp_path / "m.json"
    result = CliRunner().invoke(cli.app, ["macchine", "--v1", str(tmp_path), "--out", str(out)])
    assert result.exit_code == 0, result.output
    assert "database letto dalla chiave RS_DB con .getenv()" in result.output
    assert "Chiave RS_DB del database: trovata." in result.output
    assert json.loads(out.read_text(encoding="utf-8")) == ["TM-1", "TM-2"]


def test_the_database_is_followed_through_a_credentials_function(tmp_path: Path) -> None:
    """Come la v1: la connessione riceve `self.database`, che viene da
    `RedshiftConnector(database=REDSHIFT_DBNAME)` e da `get_db_credentials()` in un altro file."""
    (tmp_path / "config").mkdir()
    (tmp_path / "config" / "credentials.py").write_text(
        "def get_db_credentials():\n"
        "    secret = load(SECRET_NAME)\n"
        "    dbname = secret.get('db_x', 'predefinito')\n"
        "    return secret['host'], secret['username'], secret['password'], dbname\n",
        "utf-8",
    )
    (tmp_path / "tm.py").write_text(
        "import redshift_connector\n"
        "class RedshiftConnector:\n"
        "    def extract_data(self):\n"
        "        with redshift_connector.connect(host=self.host, database=self.database):\n"
        "            pass\n"
        "def verify_active_TM(tags):\n"
        "    H, U, P, REDSHIFT_DBNAME = get_db_credentials()\n"
        "    redshift = RedshiftConnector(host=H, port=5439, database=REDSHIFT_DBNAME)\n",
        "utf-8",
    )
    found = find_in_v1(tmp_path)
    assert (found.database, found.database_key) == ("predefinito", "db_x")


def test_without_the_key_the_database_comes_from_the_cluster(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Prova del 22-11: la v1 legge la chiave `database`, che non c'è in nessun secret."""
    (tmp_path / "app_backend.py").write_text('load_secrets("ambiente/v1")\n', "utf-8")
    (tmp_path / "machines.py").write_text(
        V1_QUERY
        + "import redshift_connector\n"
        + "c = redshift_connector.connect(database=secret.get('database'))\n",
        "utf-8",
    )

    class Secrets:
        def get_secret_value(self, SecretId: str) -> dict[str, str]:
            if SecretId == "ambiente/v1":
                values = {"SECRET_NAME": "nome/del-secret"}
            else:
                values = {
                    "dbClusterIdentifier": "c1",
                    "host": "c1.x.eu-south-1.redshift.amazonaws.com",
                }
            return {"SecretString": json.dumps(values), "ARN": "arn:" + SecretId}

    class Redshift:
        def describe_clusters(self, ClusterIdentifier: str) -> dict[str, Any]:
            assert ClusterIdentifier == "c1"
            return {"Clusters": [{"DBName": "db_cluster"}]}

    class DataApi(FakeDataApi):
        def execute_statement(self, **kwargs: Any) -> dict[str, str]:
            assert kwargs["Database"] == "db_cluster"
            return super().execute_statement(**kwargs)

    clients: dict[str, Any] = {
        "secretsmanager": Secrets(),
        "redshift": Redshift(),
        "redshift-data": DataApi(),
    }
    monkeypatch.setattr(cli.company, "_aws_client", lambda service, region: clients[service])
    out = tmp_path / "m.json"
    result = CliRunner().invoke(cli.app, ["macchine", "--v1", str(tmp_path), "--out", str(out)])
    assert result.exit_code == 0, result.output
    assert "database letto dalla chiave database con .get()" in result.output
    assert "Database del cluster: trovato." in result.output
    assert "db_cluster" not in result.output


def test_the_database_written_in_the_credentials_dictionary_is_found(tmp_path: Path) -> None:
    """Come la v1 (foto del 22-11): `credentials = {..., 'database': '<nome>'}` e la funzione
    restituisce `credentials['database']`."""
    (tmp_path / "credentials.py").write_text(
        "def get_db_credentials():\n"
        "    secret = json.loads(raw)\n"
        "    credentials = {'host': secret['host'], 'database': 'db_scritto'}\n"
        "    return credentials['host'], credentials['database']\n",
        "utf-8",
    )
    (tmp_path / "tm.py").write_text(
        "import redshift_connector\n"
        "H, REDSHIFT_DBNAME = get_db_credentials()\n"
        "c = redshift_connector.connect(host=H, database=REDSHIFT_DBNAME)\n",
        "utf-8",
    )
    found = find_in_v1(tmp_path)
    assert (found.database, found.database_key) == ("db_scritto", None)


def test_data_api_errors_say_the_aws_code_and_the_step() -> None:
    from cycle_validation.errors import SourceUnavailableError
    from cycle_validation.services.redshift import fetch_with_data_api

    class Denied(Exception):
        def __init__(self, message: str) -> None:
            super().__init__(message)
            self.response = {"Error": {"Code": "AccessDeniedException", "Message": message}}

    class Client:
        def execute_statement(self, **_: Any) -> None:
            raise Denied("arn:aws:iam::123:x")

    with pytest.raises(SourceUnavailableError) as error:
        fetch_with_data_api(Client(), {"Database": "d"}, "SELECT 1")
    assert "AccessDeniedException, ExecuteStatement" in str(error.value)
    assert "123" not in str(error.value)


def test_direct_connection_like_the_v1(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    seen: dict[str, Any] = {}

    class Cursor:
        def execute(self, sql: str) -> None:
            seen["sql"] = sql

        def fetchall(self) -> list[tuple[str]]:
            return [("TM-2",), ("TM-1",)]

        def close(self) -> None:
            pass

    class Connection:
        def cursor(self) -> Cursor:
            return Cursor()

        def close(self) -> None:
            pass

    class Connector:
        @staticmethod
        def connect(**kwargs: Any) -> Connection:
            seen.update(kwargs)
            return Connection()

    monkeypatch.setattr(cli.company, "_redshift_connector", lambda: Connector)
    monkeypatch.setattr(cli.company, "_aws_client", lambda service, region: FakeSecrets())
    out = tmp_path / "m.json"
    result = CliRunner().invoke(
        cli.app, ["macchine", "--v1", str(_v1(tmp_path)), "--out", str(out), "--diretto"]
    )
    assert result.exit_code == 0, result.output
    assert json.loads(out.read_text(encoding="utf-8")) == ["TM-1", "TM-2"]
    assert (seen["database"], seen["port"]) == ("db", 5439)
    assert "Macchine attive: 2 (Redshift connessione diretta)" in result.output


@pytest.mark.parametrize("senza_ssl", [False, True])
def test_macchine_with_the_dbeaver_host_connects_directly_and_never_prints_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, senza_ssl: bool
) -> None:
    """MG60: `--host` (quello di DBeaver, che il PC raggiunge) al posto dell'host del secret,
    con utente e password del secret. A schermo solo il confronto e il numero. SSL acceso, o
    spento con `--senza-ssl` (l'host di DBeaver risponde «Server refuses SSL»)."""
    calls: list[dict[str, Any]] = []

    class Driver:
        def connect(self, **kwargs: Any) -> Any:
            calls.append(kwargs)

            class Cursor:
                def execute(self, sql: str) -> None:
                    pass

                def fetchall(self) -> list[tuple[str]]:
                    return [("TM-2",), ("TM-1",)]

                def close(self) -> None:
                    pass

            class Connection:
                def cursor(self) -> Cursor:
                    return Cursor()

                def close(self) -> None:
                    pass

            return Connection()

    monkeypatch.setattr(cli.company, "_aws_client", lambda service, region: FakeSecrets())
    monkeypatch.setattr(cli.company, "_redshift_connector", lambda: Driver())
    out = tmp_path / "m.json"
    result = CliRunner().invoke(
        cli.app,
        [
            "macchine",
            "--v1",
            str(_v1(tmp_path)),
            "--host",
            "pc.example",
            "--porta",
            "5440",
            "--out",
            str(out),
            *(["--senza-ssl"] if senza_ssl else []),
        ],
    )
    assert result.exit_code == 0, result.output
    assert (calls[0]["host"], calls[0]["port"], calls[0]["password"]) == ("pc.example", 5440, "p")
    assert calls[0]["ssl"] is not senza_ssl
    ending = "; senza SSL." if senza_ssl else "."
    assert f"Host dato: diverso da quello del secret; porta diversa{ending}" in result.output
    assert "Macchine attive: 2 (Redshift connessione diretta con l'host dato)" in result.output
    assert "pc.example" not in result.output and "c1.x" not in result.output
    assert json.loads(out.read_text(encoding="utf-8")) == ["TM-1", "TM-2"]


def test_the_given_host_is_used_without_spaces() -> None:
    """Un host copiato con uno spazio (per esempio da DBeaver) si usa lo stesso."""
    from cycle_validation.services.redshift import secret_connection

    seen: dict[str, Any] = {}

    class Driver:
        def connect(self, **kwargs: Any) -> None:
            seen.update(kwargs)

    secret = {"host": "dal-secret.example", "port": 5439, "username": "u", "password": "p"}
    secret_connection(lambda: secret, Driver(), "db", host="  pc.example \n")()
    assert (seen["host"], seen["port"]) == ("pc.example", 5439)
    secret_connection(lambda: secret, Driver(), "db", host="   ")()
    assert seen["host"] == "dal-secret.example"


def test_porta_alone_is_refused_instead_of_ignored(tmp_path: Path) -> None:
    """Senza --host o --diretto si usa la Data API, che non ha porta: lo si dice subito."""
    result = CliRunner().invoke(
        cli.app, ["macchine", "--v1", str(_v1(tmp_path)), "--porta", "5440"]
    )
    assert result.exit_code == 1
    assert "--porta vale solo con --host o --diretto." in result.output


def test_senza_ssl_is_refused_without_the_given_host(tmp_path: Path) -> None:
    """Verso l'host del secret (quello di QA e produzione) mai senza SSL."""
    result = CliRunner().invoke(
        cli.app, ["macchine", "--v1", str(_v1(tmp_path)), "--diretto", "--senza-ssl"]
    )
    assert result.exit_code == 1
    assert "--senza-ssl vale solo con --host." in result.output


def test_utente_mio_asks_hidden_credentials_and_never_prints_them(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """MG60: le credenziali di DBeaver sono personali e diverse da quelle del secret: con
    `--utente-mio` si chiedono a schermo (nascoste) e vanno solo alla connessione."""
    calls: list[dict[str, Any]] = []

    class Driver:
        def connect(self, **kwargs: Any) -> Any:
            calls.append(kwargs)

            class Cursor:
                def execute(self, sql: str) -> None:
                    pass

                def fetchall(self) -> list[tuple[str]]:
                    return [("TM-1",)]

                def close(self) -> None:
                    pass

            class Connection:
                def cursor(self) -> Cursor:
                    return Cursor()

                def close(self) -> None:
                    pass

            return Connection()

    monkeypatch.setattr(cli.company, "_aws_client", lambda service, region: FakeSecrets())
    monkeypatch.setattr(cli.company, "_redshift_connector", lambda: Driver())
    out = tmp_path / "m.json"
    v1 = str(_v1(tmp_path))
    args = ["macchine", "--v1", v1, "--host", "pc.example", "--senza-ssl"]
    result = CliRunner().invoke(
        cli.app, [*args, "--utente-mio", "--out", str(out)], input="mio-utente\nmia-password\n"
    )
    assert result.exit_code == 0, result.output
    assert (calls[0]["user"], calls[0]["password"], calls[0]["ssl"]) == (
        "mio-utente",
        "mia-password",
        False,
    )
    assert "Credenziali: quelle date ora, non quelle del secret." in result.output
    assert "mio-utente" not in result.output and "mia-password" not in result.output
    refused = CliRunner().invoke(cli.app, ["macchine", "--v1", v1, "--utente-mio"])
    assert refused.exit_code == 1
    assert "--utente-mio vale solo con --host." in refused.output


@pytest.mark.parametrize(("given", "said"), [("db_v1", "uguale a"), ("db_pc", "diverso da")])
def test_the_given_database_is_compared_with_the_v1_one_never_printed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, given: str, said: str
) -> None:
    """MG60: sul PC si passa il database di DBeaver; a schermo solo se è quello della v1."""
    (tmp_path / "config.py").write_text(V1_CONFIG, encoding="utf-8")
    (tmp_path / "tm.py").write_text(
        V1_QUERY
        + "import redshift_connector\n"
        + "conn = redshift_connector.connect(host=h, database='db_v1', port=5439)\n",
        "utf-8",
    )
    seen: dict[str, Any] = {}

    class Driver:
        def connect(self, **kwargs: Any) -> Any:
            seen.update(kwargs)
            raise OSError("fermo qui")

    monkeypatch.setattr(cli.company, "_aws_client", lambda service, region: FakeSecrets())
    monkeypatch.setattr(cli.company, "_redshift_connector", lambda: Driver())
    result = CliRunner().invoke(
        cli.app, ["macchine", "--v1", str(tmp_path), "--host", "pc.example", "--database", given]
    )
    assert f"Database dato: {said} quello della v1." in result.output
    assert seen["database"] == given
    assert "db_v1" not in result.output and "db_pc" not in result.output


@pytest.mark.parametrize(
    ("given", "said"),
    [
        ('"Schema_X"."tabella_y"', "uguale a quella della v1"),
        ("altro.tabella_y", "stesso nome di quella della v1, ma prima del punto è diversa"),
        ("altro.altra", "diversa da quella della v1"),
    ],
)
def test_the_given_table_is_compared_with_the_v1_one_never_printed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, given: str, said: str
) -> None:
    """MG60: sul PC si passa la tabella della query di DBeaver; a schermo solo il confronto."""
    seen: dict[str, Any] = {}

    class Driver:
        def connect(self, **kwargs: Any) -> Any:
            raise OSError("fermo qui")

    monkeypatch.setattr(cli.company, "_aws_client", lambda service, region: FakeSecrets())
    monkeypatch.setattr(cli.company, "_redshift_connector", lambda: Driver())
    import cycle_validation.services.redshift as redshift

    real = redshift.machines_query
    monkeypatch.setattr(redshift, "machines_query", lambda t: real(seen.setdefault("t", t)))
    result = CliRunner().invoke(
        cli.app,
        ["macchine", "--v1", str(_v1(tmp_path)), "--host", "pc.example", "--tabella", given],
    )
    assert f"Tabella data: {said}." in result.output
    assert '"' not in seen["t"]
    assert "tabella_y" not in result.output and "altra" not in result.output


def test_the_table_can_come_from_the_pc_file_variable(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Sul PC la tabella sta in data/pc.env: il blocco la mette in REDSHIFT_TABLE."""

    class Driver:
        def connect(self, **kwargs: Any) -> Any:
            raise OSError("fermo qui")

    monkeypatch.setattr(cli.company, "_aws_client", lambda service, region: FakeSecrets())
    monkeypatch.setattr(cli.company, "_redshift_connector", lambda: Driver())
    monkeypatch.setenv("REDSHIFT_TABLE", "altro.tabella_y")
    result = CliRunner().invoke(
        cli.app, ["macchine", "--v1", str(_v1(tmp_path)), "--host", "pc.example"]
    )
    assert "Tabella data: stesso nome di quella della v1, ma prima del punto" in result.output
    assert "altro" not in result.output


class _TwoMachines:
    """Un driver finto: due macchine, e conta i collegamenti."""

    def __init__(self) -> None:
        self.connections = 0

    def connect(self, **kwargs: Any) -> Any:
        self.connections += 1

        class Cursor:
            def execute(self, sql: str) -> None:
                pass

            def fetchall(self) -> list[tuple[str]]:
                return [("TM-2",), ("TM-1",)]

            def close(self) -> None:
                pass

        class Connection:
            def cursor(self) -> Cursor:
                return Cursor()

            def close(self) -> None:
                pass

        return Connection()


def test_volte_measures_each_connection_and_sums_up(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Per misurare: `--volte 3` si collega e legge tre volte; una riga per prova e il
    riassunto (da-a e media). Il file si scrive una volta, con l'ultima lettura."""
    driver = _TwoMachines()
    monkeypatch.setattr(cli.company, "_aws_client", lambda service, region: FakeSecrets())
    monkeypatch.setattr(cli.company, "_redshift_connector", lambda: driver)
    out = tmp_path / "m.json"
    args = ["macchine", "--v1", str(_v1(tmp_path)), "--host", "pc.example", "--out", str(out)]
    result = CliRunner().invoke(cli.app, [*args, "--volte", "3"])
    assert result.exit_code == 0, result.output
    assert driver.connections == 3
    assert "Secret di Redshift letto in" in result.output
    for i in (1, 2, 3):
        assert f"Prova {i}: collegamento " in result.output
    assert "Tempi su 3 prove: collegamento " in result.output and "(media " in result.output
    assert "Macchine attive: 2" in result.output
    once = CliRunner().invoke(cli.app, args)
    assert "Prova 1" not in once.output
    assert "Tempi: collegamento " in once.output and "lettura " in once.output


def test_volte_needs_a_direct_connection(tmp_path: Path) -> None:
    result = CliRunner().invoke(cli.app, ["macchine", "--v1", str(_v1(tmp_path)), "--volte", "2"])
    assert result.exit_code != 0
    assert "--volte vale solo con --host o --diretto" in result.output
