"""Le righe di log di una validazione (16-12, chiesto dall'utente per seguire il servizio in
AWS): ogni controllo, ogni tornata e ogni sessione del modello, mai testo dei manuali."""

import asyncio
from pathlib import Path

from support import QUOTE_110, QUOTE_350, example_cycle, make_deps, write_cycle_pdf

from cycle_validation.agent.runner import run_sessions
from cycle_validation.agent.session import SessionOutcome, SessionRequest, SessionStatus
from cycle_validation.pipeline import RunRequest, arun_validation
from cycle_validation.progress import report, reporting


def test_a_validation_logs_checks_rounds_and_sessions(tmp_path: Path) -> None:
    deps, session = make_deps("mos")
    pdf = write_cycle_pdf(tmp_path / "ciclo.pdf", example_cycle())
    lines: list[str] = []
    asyncio.run(arun_validation(RunRequest(pdf_path=pdf), deps, progress=lines.append))
    text = "\n".join(lines)
    assert "   controllo task_code finito:" in text
    assert "   controllo machine_tag finito:" in text
    assert "   modello, tornata 1:" in text
    sessions = [line for line in lines if line.startswith("   modello: op. ")]
    assert len(sessions) == len(session.requests)
    assert any("risposta coerente" in line for line in sessions)
    assert any("risposta contraddetto" in line for line in sessions)
    assert sessions[-1].endswith(")") and "(finite " in sessions[-1]
    assert lines[-1].startswith("4/4 fine:")
    assert "ERRATO in" in lines[-1]
    for quote in (QUOTE_110["quote"], QUOTE_350["quote"], "In linea.", "Valore diverso."):
        assert quote not in text


class Flaky:
    """Prima un guasto, poi una risposta fuori schema, poi la risposta."""

    def __init__(self) -> None:
        self.calls = 0

    async def run(self, request: SessionRequest) -> SessionOutcome:
        self.calls += 1
        if self.calls == 1:
            raise ConnectionError("host interno, testo segreto")
        if self.calls == 2:
            return SessionOutcome(status=SessionStatus.OK, output=None)
        return SessionOutcome(status=SessionStatus.OK, output={"judgement": "coerente"})


def test_retries_are_logged_with_the_error_type_only() -> None:
    lines: list[str] = []
    request = SessionRequest(
        session_id="op-002-030", system_prompt="s", prompt="p", output_schema={}
    )

    async def go() -> None:
        with reporting(lines.append):
            await run_sessions(
                Flaky(),
                [request],
                concurrency=2,
                retries=2,
                backoff_s=0,
                invalid_output_retries=1,
                sleep=lambda _: asyncio.sleep(0),
            )

    asyncio.run(go())
    assert lines == [
        "   modello: 1 sessioni, al massimo 2 insieme",
        "   modello: op. 030 errore (ConnectionError), si riprova tra 0 s (tentativo 2)",
        "   modello: op. 030 risposta fuori schema, si riprova subito",
        lines[3],
    ]
    assert lines[3].startswith("   modello: op. 030 risposta coerente, ")
    assert lines[3].endswith(", tentativi 3, token 0+0 (finite 1 di 1)")
    assert "segreto" not in "\n".join(lines)


def test_report_outside_a_validation_does_nothing() -> None:
    report("niente")  # nessuna validazione in corso: nessun errore


def test_the_startup_line_never_shows_the_inference_profile_arn() -> None:
    from cycle_validation.api.production import settings_summary
    from cycle_validation.config import load_settings

    settings = load_settings(None)
    arn = "arn:aws:bedrock:eu-west-1:ACCOUNT:inference-profile/esempio"
    masked = settings.model_copy(update={"agent": settings.agent.model_copy(update={"model": arn})})
    line = settings_summary(masked, ej200=True)
    assert line.startswith("modello profilo di inferenza (ARN), sessioni insieme ")
    assert line.endswith("EJ200 acceso")
    assert "arn:" not in line
