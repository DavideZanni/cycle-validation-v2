"""Pubblicazione in QA: il Dockerfile della v2 costruito sul PC da quello della v1 (`qa`)."""

import json
import shutil
from pathlib import Path

import pytest
from typer.testing import CliRunner

from cycle_validation import cli
from cycle_validation.deploy import (
    instructions,
    read_v1_image,
    read_v1_wheel,
    read_written,
    switch_buildspec,
)
from cycle_validation.errors import CycleValidationError

V1_DOCKERFILE = """FROM python:3.14.10-slim
# certificato della macchina di build
WORKDIR /app
COPY ca-certificates.crt /usr/local/share/ca-certificates/build.crt
RUN apt-get update && \\
    apt-get install -y --no-install-recommends ca-certificates && \\
    update-ca-certificates
ENV REQUESTS_CA_BUNDLE=/etc/ssl/certs/ca-certificates.crt
RUN pip install torch --index-url https://download.pytorch.org/whl/cpu
COPY . .
RUN pip install -r requirements.txt
CMD ["gunicorn", "app_backend:app"]
"""
WHEEL = "chatbot_ai_sdk-0.4.0rc2-py3-none-any.whl"
REQUIREMENTS = (
    f"fastapi\n# vecchia: ./vendor/chatbot_ai_sdk-0.3.0-py3-none-any.whl\n./vendor/{WHEEL}[auth]\n"
)
V1_CODE = {
    "app_backend.py": 'from secret_loader import load_secrets\nload_secrets("ambiente-finto")\n',
    "config.py": 'import os\nSECRET_NAME = os.getenv("SECRET_NAME")\n',
    "credentials.py": (
        "def get_db_credentials():\n"
        '    credentials = {"host": "h", "username": "u", "password": "p", "database": "db_finto"}\n'
        '    return credentials["host"], credentials["username"], credentials["password"], '
        'credentials["database"]\n'
    ),
    "tools.py": (
        "from credentials import get_db_credentials\n"
        "def verify_active_TM(tags):\n"
        "    host, user, pwd, dbname = get_db_credentials()\n"
        "    RedshiftConnector(host=host, database=dbname)\n"
        "    sql = \"SELECT work_center_cd FROM schema_x.tabella_y WHERE work_center_usage_cd = 'TO'\"\n"
    ),
}
BUILDSPEC = """version: 0.2
phases:
  build:
    commands:
      - cp /etc/ssl/certs/ca-certificates.crt app_cycle_validation/ca-certificates.crt
      - cd app_cycle_validation
      - docker build -t $ECR_REPO_NAME:latest .
"""


def test_continued_lines_are_one_instruction() -> None:
    steps = instructions(V1_DOCKERFILE)
    assert steps[0] == "FROM python:3.14.10-slim"
    assert steps[3].startswith("RUN apt-get update") and steps[3].endswith("update-ca-certificates")


def test_base_and_certificates_come_from_the_v1() -> None:
    image = read_v1_image(V1_DOCKERFILE)
    assert image.base == "FROM python:3.14.10-slim"
    assert [step.split()[0] for step in image.certificates] == ["COPY", "RUN", "ENV"]
    assert not any("torch" in step for step in image.certificates)
    with pytest.raises(CycleValidationError, match="più righe FROM"):
        read_v1_image("FROM a AS build\nFROM b\n")


def test_the_wheel_is_the_one_in_the_requirements() -> None:
    assert read_v1_wheel(REQUIREMENTS) == (WHEEL, "[auth]")
    with pytest.raises(CycleValidationError):
        read_v1_wheel("fastapi\n")


def test_buildspec_goes_to_the_v2_and_back() -> None:
    v2, count = switch_buildspec(BUILDSPEC)
    assert count == 2 and "cd app_cycle_validation_v2\n" in v2
    assert "app_cycle_validation_v2/ca-certificates.crt" in v2  # il certificato va nella v2
    assert switch_buildspec(v2) == (v2, 0)  # già sulla v2: niente
    assert switch_buildspec(v2, to_v2=False) == (BUILDSPEC, 2)
    # a metà (prima versione del comando: solo `cd`): si sposta il resto
    half = BUILDSPEC.replace("cd app_cycle_validation", "cd app_cycle_validation_v2")
    assert switch_buildspec(half) == (v2, 1)


QA = ["qa", "--conoscenza-civile", "k/civil/current.json", "--conoscenza-ej200", "e.json"]


def _company(tmp_path: Path) -> Path:
    """Repository aziendale finto: v1, v2 (cartella di lavoro) e buildspec nella radice."""
    v1 = tmp_path / "app_cycle_validation"
    (v1 / "vendor").mkdir(parents=True)
    (v1 / "Dockerfile").write_text(V1_DOCKERFILE, encoding="utf-8")
    (v1 / "requirements.txt").write_text(REQUIREMENTS, encoding="utf-8")
    (v1 / "vendor" / WHEEL).write_bytes(b"PK finto")
    for name, text in V1_CODE.items():
        (v1 / name).write_text(text, encoding="utf-8")
    v2 = tmp_path / "app_cycle_validation_v2"
    (v2 / "data").mkdir(parents=True)
    (v2 / "config").mkdir()
    settings = Path("config/settings.yaml").read_text(encoding="utf-8")
    (v2 / "data" / "settings.yaml").write_text(
        settings.replace("model: haiku", "model: modello-finto").replace(
            "aws_region:", "aws_region: eu-finta-1"
        ),
        encoding="utf-8",
    )
    (tmp_path / "buildspec.yml").write_text(BUILDSPEC, encoding="utf-8")
    return v2


def test_qa_writes_the_company_dockerfile_and_hides_the_values(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    v2 = _company(tmp_path)
    monkeypatch.chdir(v2)
    result = CliRunner().invoke(cli.app, QA)
    assert result.exit_code == 0, result.output

    dockerfile = (v2 / "Dockerfile").read_text(encoding="utf-8")
    assert dockerfile.splitlines()[3] == "FROM python:3.14.10-slim"
    assert "update-ca-certificates" in dockerfile and "torch" not in dockerfile
    # requirements.txt e la libreria in un solo pip install (niente doppio giro), poi pip check
    assert dockerfile.count("pip install -r requirements.txt") == 1
    assert f'pip install -r requirements.txt "./vendor/{WHEEL}[auth]"' in dockerfile
    assert "--require-hashes" not in dockerfile
    assert "pip check" in dockerfile and "pyproject.toml" not in dockerfile
    assert "COPY app_backend.py ./" in dockerfile
    assert 'CMD ["gunicorn", "app_backend:app"' in dockerfile
    assert '"--worker-class", "uvicorn_worker.UvicornWorker"' in dockerfile
    # nel Dockerfile solo il nome del secret di ambiente: il resto sta nel secret
    assert [line for line in dockerfile.splitlines() if line.startswith("ENV ")] == [
        "ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1",
        "ENV REQUESTS_CA_BUNDLE=/etc/ssl/certs/ca-certificates.crt",  # certificati della v1
        'ENV CV_ENV_SECRET="ambiente-finto"',
    ]
    assert "db_finto" not in dockerfile and "modello-finto" not in dockerfile
    secret = json.loads((v2 / "data" / "cv-env-secret.json").read_text(encoding="utf-8"))
    assert secret == {
        "MACHINES_SOURCE": "diretta",
        "REDSHIFT_DATABASE": "db_finto",
        "MACHINES_QUERY": secret["MACHINES_QUERY"],
        "CIVIL_KNOWLEDGE_POINTER": "k/civil/current.json",
        "EJ200_KNOWLEDGE_POINTER": "e.json",  # EJ200 sempre acceso: niente interruttore
        "CV_BEDROCK_MODEL_ID": "modello-finto",
        "CV_BEDROCK_REGION": "eu-finta-1",
    }
    assert "FROM schema_x.tabella_y WHERE work_center_usage_cd = 'TO'" in secret["MACHINES_QUERY"]
    assert not (v2 / "config" / "settings.azienda.yaml").exists()
    assert (v2 / "vendor" / WHEEL).read_bytes() == b"PK finto"
    assert "cd app_cycle_validation_v2" in (tmp_path / "buildspec.yml").read_text(encoding="utf-8")

    for value in ("ambiente-finto", "db_finto", "tabella_y", "modello-finto"):
        assert value not in result.output
    assert "CV_BEDROCK_MODEL_ID" in result.output and "data/cv-env-secret.json" in result.output
    assert "buildspec: percorsi spostati sulla v2: 2." in result.output
    assert "Dockerfile scritto" in result.output

    back = CliRunner().invoke(cli.app, ["qa", "--torna-alla-v1"])
    assert back.exit_code == 0, back.output
    assert (tmp_path / "buildspec.yml").read_text(encoding="utf-8") == BUILDSPEC


@pytest.mark.parametrize(
    ("pc_table", "said"),
    [
        ("schema_x.tabella_y", "uguale a quella della v1"),
        ("schema_x.altra_tabella", "diversa da quella della v1"),
    ],
)
def test_qa_compares_the_v1_table_with_the_pc_one(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, pc_table: str, said: str
) -> None:
    v2 = _company(tmp_path)
    (v2 / "data" / "pc.env").write_text(f"REDSHIFT_TABLE={pc_table}\n", encoding="utf-8")
    monkeypatch.chdir(v2)
    result = CliRunner().invoke(cli.app, QA)
    assert result.exit_code == 0, result.output
    assert f"Tabella del PC (data/pc.env): {said}." in result.output
    assert "tabella_y" not in result.output and "altra_tabella" not in result.output


def test_qa_needs_the_ej200_knowledge(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    v2 = _company(tmp_path)
    monkeypatch.chdir(v2)
    missing = CliRunner().invoke(cli.app, ["qa", "--conoscenza-civile", "c.json"])
    assert missing.exit_code == 1 and "--conoscenza-ej200" in missing.output
    assert not (v2 / "Dockerfile").exists()


def test_qa_stops_when_the_v1_code_does_not_say_enough(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    v2 = _company(tmp_path)
    (tmp_path / "app_cycle_validation" / "app_backend.py").write_text("x = 1\n", encoding="utf-8")
    monkeypatch.chdir(v2)
    result = CliRunner().invoke(cli.app, QA)
    assert result.exit_code == 1
    assert "secret di ambiente" in result.output
    assert not (v2 / "Dockerfile").exists()


def test_qa_without_the_v1_uses_the_dockerfile_already_written(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    v2 = _company(tmp_path)
    monkeypatch.chdir(v2)
    assert CliRunner().invoke(cli.app, QA).exit_code == 0
    before = (v2 / "Dockerfile").read_text(encoding="utf-8")
    shutil.rmtree(tmp_path / "app_cycle_validation")  # la v1 tolta per pulizia (9-12)

    result = CliRunner().invoke(cli.app, QA)
    assert result.exit_code == 0, result.output
    assert (v2 / "Dockerfile").read_text(encoding="utf-8") == before
    assert "Senza la v1" in result.output and "ambiente-finto" not in result.output
    secret = json.loads((v2 / "data" / "cv-env-secret.json").read_text(encoding="utf-8"))
    # database e query trovati con la v1 restano nel file per il secret
    assert secret["REDSHIFT_DATABASE"] and secret["MACHINES_QUERY"]
    assert "tenuti da data/cv-env-secret.json" in result.output
    assert secret["MACHINES_SOURCE"] == "diretta" and secret["EJ200_KNOWLEDGE_POINTER"] == "e.json"

    (v2 / "data" / "cv-env-secret.json").unlink()  # senza il file di prima: dal secret
    again = CliRunner().invoke(cli.app, QA)
    secret = json.loads((v2 / "data" / "cv-env-secret.json").read_text(encoding="utf-8"))
    assert "REDSHIFT_DATABASE" not in secret and "MACHINES_QUERY" not in secret
    assert "controlla-qa li verifica" in again.output

    back = CliRunner().invoke(cli.app, ["qa", "--torna-alla-v1"])
    assert back.exit_code == 1 and "non c'è" in back.output
    assert "cd app_cycle_validation_v2" in (tmp_path / "buildspec.yml").read_text(encoding="utf-8")


def test_qa_without_the_v1_and_without_a_dockerfile_stops(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    v2 = _company(tmp_path)
    shutil.rmtree(tmp_path / "app_cycle_validation")
    monkeypatch.chdir(v2)
    result = CliRunner().invoke(cli.app, QA)
    assert result.exit_code == 1 and "scritto prima da `qa`" in result.output
    assert not (v2 / "Dockerfile").exists()


def test_read_written_takes_the_secret_name_with_or_without_quotes() -> None:
    base = f'FROM python:3.14.10-slim\nRUN pip install "./vendor/{WHEEL}[auth]"\n'
    for line, name in (
        ('ENV CV_ENV_SECRET="sec-finto"', "sec-finto"),
        ("ENV CV_ENV_SECRET=sec-x", "sec-x"),
    ):
        image, wheel, extras, secret = read_written(base + line + "\n")
        assert (image.base, wheel, extras, secret) == (
            "FROM python:3.14.10-slim",
            WHEEL,
            "[auth]",
            name,
        )
    with pytest.raises(CycleValidationError, match="scritto prima da `qa`"):
        read_written(base)
