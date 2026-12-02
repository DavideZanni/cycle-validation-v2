"""`eval tempi`: dove va il tempo delle prove, dai report.json salvati (dati inventati)."""

from datetime import UTC, datetime
from pathlib import Path

from typer.testing import CliRunner

from cycle_validation import cli
from cycle_validation.checks.base import make_result
from cycle_validation.checks.operation import CONFIRM_ROUND, FIRST_ROUND
from cycle_validation.domain.check import CheckName, Reason, Target, Usage
from cycle_validation.domain.cycle import Cycle, Operation
from cycle_validation.domain.report import Report, RunMeta
from cycle_validation.evaluation.timing import (
    cycle_time,
    render_cycle_times,
    render_trial_times,
    trial_times,
)
from cycle_validation.evaluation.trials import (
    build_trial,
    load_known_errors,
    score_cycle,
    write_trial,
)
from cycle_validation.report.builder import build_report, write_outputs


def _report(
    fingerprint: str, total_s: int, slow_s: int, rounds: dict[str, int] | None = None
) -> Report:
    """Un ciclo di tre operazioni: la 030 è la più lenta (`slow_s`), le altre 2 s. `rounds`: le
    tornate misurate (prove dal 2-12); senza, una prova di prima."""
    cycle = Cycle(
        operations=[
            Operation(operation_number=number, operation_description="TESTO")
            for number in ("005", "010", "030")
        ]
    )
    results = []
    for index, operation in enumerate(cycle.operations):
        seconds = slow_s if operation.operation_number == "030" else 2
        results.append(
            make_result(
                CheckName.OPERATION_DESCRIPTION,
                Target.operation(index, operation),
                Reason.EVIDENZA_NON_TROVATA,
                "non trovato",
                usage=Usage(
                    sessions=1,
                    turns=2,
                    wall_ms=seconds * 1000,
                    api_duration_ms=seconds * 900,
                ),
            )
        )
    meta = RunMeta(
        run_id="r",
        started_at=datetime(2030, 1, 1, tzinfo=UTC),
        pdf_name="x.pdf",
        pdf_sha256=fingerprint + "0" * 56,
        profile="mos",
        knowledge_version="kb",
        model="modello",
        prompt_version="p1",
        tool_version="0.1",
    )
    timings = {"ingest": 100, "extract": 0, "checks": total_s * 1000 - 100}
    return build_report(
        meta,
        cycle,
        results,
        timings_ms={**timings, **(rounds or {}), "total": total_s * 1000},
        pipeline_errors=[],
        blocked=False,
        session_modes={"search": 3, "conferma": 2} if rounds else {},
    )


def _trials(tmp_path: Path) -> Path:
    known_file = tmp_path / "errori.yaml"
    known_file.write_text("cicli: {}\n", "utf-8")
    known = load_known_errors(known_file)
    root = tmp_path / "prove"
    slow = {FIRST_ROUND: 6000, CONFIRM_ROUND: 9000}
    plan = {
        "baseline": (9, {"aaaa1111": (20, 16, None), "bbbb2222": (10, 6, None)}),
        "base": (10, {"aaaa1111": (16, 14, slow), "bbbb2222": (8, 4, {FIRST_ROUND: 7000})}),
    }
    for name, (hour, cycles) in plan.items():
        folder = root / f"2030-{name}"
        reports = [_report(fp, *times) for fp, times in cycles.items()]
        for report in reports:
            write_outputs(report, folder / report.meta.pdf_sha256[:8])
        scores = [score_cycle(r, known) for r in reports]
        write_trial(build_trial(name, datetime(2030, 1, 1, hour), reports, scores), folder)
    return root


def test_a_cycle_time_says_phases_sessions_and_rounds() -> None:
    time = cycle_time(_report("aaaa1111", 20, 16, {FIRST_ROUND: 6000}), "aaaa1111")
    assert (time.total_ms, time.ingest_ms, time.checks_ms) == (20000, 100, 19900)
    assert (time.sessions, time.session_ms, time.model_ms) == (3, 20000, 18000)
    assert time.rounds == {FIRST_ROUND: (6000, 3)}
    assert round(time.together, 2) == 1.01
    assert cycle_time(_report("aaaa1111", 20, 16), "aaaa1111").rounds == {}


def test_the_times_of_each_trial_and_of_each_cycle(tmp_path: Path) -> None:
    trials = trial_times(_trials(tmp_path))
    assert [t.name for t in trials] == ["baseline", "base"]
    assert (
        render_trial_times(trials[0])[2] == "  tornate: non misurate (prova fatta prima del 2-12)"
    )
    head = render_trial_times(trials[1])
    assert head[0] == (
        "01-01 10:00 base: 2 cicli · mediana 8,0 s · 9 su 10 entro 16,0 s · massimo 16,0 s "
        "(aaaa1111) · totale 24,0 s"
    )
    assert "controlli 99%" in head[1] and "3 sessioni" in head[1]
    assert "attesa del modello 90%" in head[1]
    assert head[2] == (
        "  tornate: prima in 2 cicli, mediana 6,5 s · conferme in 1 cicli, mediana 9,0 s"
    )
    assert render_cycle_times(trials) == [
        "aaaa1111  baseline 20,0 s · base 16,0 s | prima 6,0 s (3) + conferme 9,0 s (2)",
        "bbbb2222  baseline 10,0 s · base 8,0 s | prima 7,0 s (3)",
    ]


def test_the_command_prints_only_numbers(tmp_path: Path) -> None:
    result = CliRunner().invoke(cli.app, ["eval", "tempi", "--cartella", str(_trials(tmp_path))])
    assert result.exit_code == 0, result.output
    assert "Per ciclo, dal più lento" in result.output
    assert "TESTO" not in result.output and "non trovato" not in result.output


def test_without_trials_the_command_says_so(tmp_path: Path) -> None:
    result = CliRunner().invoke(cli.app, ["eval", "tempi", "--cartella", str(tmp_path)])
    assert result.exit_code == 1
    assert "Nessuna prova" in result.output
