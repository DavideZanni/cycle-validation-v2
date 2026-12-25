"""`controlla-qa` e `carico` (cli/service.py) e il controllo del secret (api/secret_check.py),
con AWS finto. A schermo mai un valore del secret."""

import json
import os
import sys
import types
from collections.abc import Iterator
from functools import partial
from pathlib import Path
from typing import Any

import pytest
from api_support import civil_pdf, ej200_pdf
from ej200_fixtures import catalog_entries
from test_kb_published import publish_ej200, publish_example
from test_robustezza import (
    CLIENT_SECRET,
    PERMISSIONS_KEY,
    QA_SECRET,
    REDSHIFT,
    REDSHIFT_SECRET,
    FakeS3,
    FakeSecrets,
    _permissions,
    _session,
)
from typer.testing import CliRunner

import app_backend
from cycle_validation.api.secret_check import review_secret
from cycle_validation.cli import app, service
from cycle_validation.deploy import V1Image, render_dockerfile
from cycle_validation.kb.stores import InMemoryObjectStore

ENV_SECRET = "cv/ambiente-qa"
WHEEL = "chatbot_ai_sdk-0.4.0-py3-none-any.whl"


@pytest.fixture(autouse=True)
def restore_environment() -> Iterator[None]:
    before = dict(os.environ)
    yield
    os.environ.clear()
    os.environ.update(before)


# --- il controllo del secret ---------------------------------------------------------------


def test_the_qa_secret_is_ready() -> None:
    review = review_secret(QA_SECRET | {"ENABLE_CLOUDWATCH_METRICS": "true"})
    assert review.ok, review.problems
    assert review.notes == []


def test_missing_empty_and_pc_only_keys_are_named_without_values() -> None:
    values = {
        **QA_SECRET,
        "FRONTEND_URL": None,
        "REDSHIFT_DATABASE": " ",
        "AWS_PROFILE": "profilo-del-pc",
        "REDSHIFT_HOST": "host-di-dbeaver",
        "CYCLE_VALIDATION_CONFIG": "data/settings.yaml",
    }
    del values["CIVIL_KNOWLEDGE_POINTER"]
    del values["MACHINES_QUERY"]
    review = review_secret(values)
    text = "\n".join(review.problems)
    assert "Mancano: CIVIL_KNOWLEDGE_POINTER." in text
    assert "Vuote: FRONTEND_URL, REDSHIFT_DATABASE." in text
    assert "Serve MACHINES_QUERY o REDSHIFT_TABLE." in text
    for name in ("AWS_PROFILE", "REDSHIFT_HOST", "CYCLE_VALIDATION_CONFIG"):
        assert name in text
    for value in ("profilo-del-pc", "host-di-dbeaver", CLIENT_SECRET, "None"):
        assert value not in text


def test_wrong_source_local_frontend_and_pointer_are_problems() -> None:
    values = {
        **QA_SECRET,
        "MACHINES_SOURCE": "file",
        "FRONTEND_URL": "http://localhost:3000",
        "EJ200_KNOWLEDGE_POINTER": "knowledge/ej200/",
        "EJ200_VALIDATION_ENABLED": "false",
    }
    review = review_secret(values)
    text = "\n".join(review.problems)
    assert "deve essere 'diretta'" in text
    assert "localhost" in text
    assert "EJ200_KNOWLEDGE_POINTER: deve finire con current.json." in text
    assert any("EJ200_VALIDATION_ENABLED" in note for note in review.notes)


def test_an_empty_ej200_switch_is_off_like_in_the_service() -> None:
    """Il servizio legge una variabile vuota come «spento»: il controllo lo deve dire."""
    review = review_secret({**QA_SECRET, "EJ200_VALIDATION_ENABLED": ""})
    assert any("EJ200_VALIDATION_ENABLED" in note for note in review.notes)


def test_the_keys_written_by_qa_must_be_in_the_secret() -> None:
    qa_file = {"CV_BEDROCK_MODEL_ID": "altro-modello", "CV_TRANSCRIBE_MODEL_ID": "t"}
    review = review_secret(QA_SECRET, qa_file)
    assert any("CV_TRANSCRIBE_MODEL_ID" in problem for problem in review.problems)
    assert any("CV_BEDROCK_MODEL_ID" in note for note in review.notes)
    assert "altro-modello" not in "\n".join(review.problems + review.notes)


def test_the_v2_stands_without_the_v1(tmp_path: Path) -> None:
    dockerfile = _dockerfile()
    _v2_folder(tmp_path)
    problems, _ = service.without_v1(dockerfile, "cd app_cycle_validation_v2\n", tmp_path)
    assert problems == []

    problems, _ = service.without_v1(dockerfile, "cd app_cycle_validation\n", tmp_path)
    assert problems == ["Il buildspec usa ancora la cartella della v1: rilancia `qa`."]

    # il certificato non è sul PC: lo copia il buildspec nella cartella della v2 al build
    with_cert = dockerfile + "COPY ca-certificates.crt /usr/local/share/ca-certificates/\n"
    spec = (
        "cp /etc/ssl/certs/ca-certificates.crt app_cycle_validation_v2/ca-certificates.crt\n"
        "cd app_cycle_validation_v2\n"
    )
    problems, notes = service.without_v1(with_cert, spec, tmp_path)
    assert problems == [] and any("buildspec" in note for note in notes)
    problems, _ = service.without_v1(with_cert, "cd app_cycle_validation_v2\n", tmp_path)
    assert problems == ["Il Dockerfile copia ca-certificates.crt, che qui non c'è."]

    (tmp_path / "prompts").rmdir()
    broken = dockerfile + "COPY ../app_cycle_validation/x ./x\n"
    problems, _ = service.without_v1(broken, None, tmp_path)
    assert any("prompts" in p for p in problems)
    assert any("fuori della cartella" in p for p in problems)


# --- i comandi, con AWS finto ----------------------------------------------------------------


def _dockerfile() -> str:
    image = V1Image(base="FROM python:3.14-slim", certificates=[])
    return render_dockerfile(image, WHEEL, "[auth]", {"CV_ENV_SECRET": ENV_SECRET})


def _v2_folder(root: Path) -> None:
    for folder in ("vendor", "src", "config", "prompts"):
        (root / folder).mkdir(exist_ok=True)
    (root / "vendor" / WHEEL).write_bytes(b"whl")
    for name in ("requirements.txt", "app_backend.py"):
        (root / name).write_text("", encoding="utf-8")


def _aws(monkeypatch: pytest.MonkeyPatch, secret: dict[str, Any]) -> InMemoryObjectStore:
    store = InMemoryObjectStore()
    publish_example(store, "r1")
    publish_ej200(store, "e1", catalog_entries())
    store.put_bytes(PERMISSIONS_KEY, _permissions())
    secrets = FakeSecrets({ENV_SECRET: secret, REDSHIFT_SECRET: REDSHIFT})

    def client(name: str, region_name: str | None = None, config: Any = None) -> Any:
        return {"s3": FakeS3(store), "secretsmanager": secrets}.get(name, object())

    fake = types.SimpleNamespace(client=client)
    monkeypatch.setitem(sys.modules, "boto3", fake)
    monkeypatch.setattr(service, "_boto3", lambda: fake)
    return store


def test_controlla_qa_says_ready_and_shows_no_values(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _aws(monkeypatch, QA_SECRET | {"ENABLE_CLOUDWATCH_METRICS": "true"})
    _v2_folder(tmp_path)
    (tmp_path / "Dockerfile").write_text(_dockerfile(), encoding="utf-8")
    (tmp_path / "buildspec.yml").write_text("cd app_cycle_validation_v2\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)

    result = CliRunner().invoke(app, ["controlla-qa", "--buildspec", "buildspec.yml"])

    assert result.exit_code == 0, result.output
    out = result.output
    assert "1. La v2 senza la v1: OK" in out
    assert "2. Secret di ambiente: 20 chiavi; OK" in out
    assert "3. Secret di Redshift: campi host, password, port, username; OK" in out
    assert "4. permissions.json: cv 1 utenti, cv_ej200 1 utenti, all 1 utenti." in out
    assert "5. Conoscenza civile: versione scaricata in" in out
    assert "Conoscenza EJ200: catalogo con" in out
    assert "Esito: PRONTO per develop." in out
    for value in (CLIENT_SECRET, ENV_SECRET, REDSHIFT_SECRET, "bucket-finto", "h.example"):
        assert value not in out


def test_controlla_qa_stops_on_a_wrong_secret(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    secret = {**QA_SECRET, "MACHINES_FILE": "data/macchine_attive.json"}
    del secret["REDSHIFT_DATABASE"]
    _aws(monkeypatch, secret)
    _v2_folder(tmp_path)
    (tmp_path / "Dockerfile").write_text(_dockerfile(), encoding="utf-8")
    monkeypatch.chdir(tmp_path)

    result = CliRunner().invoke(app, ["controlla-qa"])

    assert result.exit_code == 1
    assert "Mancano: REDSHIFT_DATABASE." in result.output
    assert "MACHINES_FILE: da togliere" in result.output
    assert "Esito: DA SISTEMARE" in result.output


def test_carico_runs_the_service_with_mixed_cycles_together(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _aws(monkeypatch, QA_SECRET)
    monkeypatch.setattr(
        app_backend,
        "assemble_services",
        partial(app_backend.assemble_services, session_factory=_session),
    )
    # le stampe finte non hanno la testata con PROGETTO: il tipo dal nome del file
    # (il riconoscimento dalla testata è provato in test_module_kind)
    monkeypatch.setattr(
        service, "_kind", lambda data, name, settings: name.split("-")[0].replace("civile", "mos")
    )
    (tmp_path / "Dockerfile").write_text(_dockerfile(), encoding="utf-8")
    machines = tmp_path / "macchine.json"
    machines.write_text(json.dumps(["TM-1001", "TM-2002"]), encoding="utf-8")
    cycles = tmp_path / "cicli"
    cycles.mkdir()
    for n in range(3):
        (cycles / f"{'dr' if n == 2 else 'civile'}-{n}.pdf").write_bytes(
            civil_pdf() + f"\n% {n}\n".encode()
        )
        (cycles / f"ej200-{n}.pdf").write_bytes(ej200_pdf() + f"\n% {n}\n".encode())
    before = dict(os.environ)

    result = CliRunner().invoke(
        app,
        [
            "carico",
            str(cycles),
            "--dockerfile",
            str(tmp_path / "Dockerfile"),
            "--macchine",
            str(machines),
        ],
    )

    assert result.exit_code == 0, result.output
    out = result.output
    assert "Cicli: 6 (mos 2, dr 1, ej200 3)." in out
    assert "tetto 2 validazioni insieme" in out
    assert out.count("· succeeded ·") == 6
    assert "Esito: OK, tutti riusciti sotto il limite." in out
    assert CLIENT_SECRET not in out
    assert dict(os.environ) == before  # l'ambiente del PC torna com'era


def test_controlla_qa_goes_on_without_git_and_with_a_broken_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Prima un `data/cv-env-secret.json` rovinato o git non trovato fermavano il comando con un
    errore Python."""
    _aws(monkeypatch, QA_SECRET)
    _v2_folder(tmp_path)
    (tmp_path / "Dockerfile").write_text(_dockerfile(), encoding="utf-8")
    (tmp_path / "data").mkdir()
    (tmp_path / "data" / "cv-env-secret.json").write_text('{"A": ', encoding="utf-8")
    monkeypatch.chdir(tmp_path)

    def no_git(*args: Any, **kwargs: Any) -> None:
        raise FileNotFoundError("git")

    monkeypatch.setattr(service.subprocess, "run", no_git)
    result = CliRunner().invoke(app, ["controlla-qa"])
    assert result.exit_code == 0, result.output
    assert "git non risponde" in result.output
    assert "data/cv-env-secret.json non si legge" in result.output


@pytest.mark.parametrize(
    ("answer", "said"),
    [({"Status": "Enabled"}, "accese."), ({}, "SPENTE"), (None, "non si vede dal PC")],
)
def test_controlla_qa_says_if_s3_keeps_the_old_copies(
    answer: dict[str, str] | None, said: str, capsys: pytest.CaptureFixture[str]
) -> None:
    class S3:
        def get_bucket_versioning(self, Bucket: str) -> dict[str, str]:
            if answer is None:
                raise RuntimeError("AccessDenied")
            return answer

    service._check_old_copies(S3(), {"BUCKETNAME": "nome-segreto"})
    printed = capsys.readouterr().out
    assert said in printed and "nome-segreto" not in printed
