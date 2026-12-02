"""Dove va il tempo delle prove (MG105): `eval tempi`.

Legge i `report.json` che ogni prova salva per ciclo e, per ogni prova, dice come si
distribuiscono i tempi: mediana, 90% e massimo per ciclo, il peso delle fasi, quante sessioni
lavorano insieme, quanto pesa il modello e l'operazione più lenta (la coda). Gratis: nessuna
chiamata al modello. Solo numeri, impronte e numeri di operazione: niente testo dei cicli.
"""

from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from statistics import median

from cycle_validation.domain.check import TargetKind, Usage
from cycle_validation.domain.report import Report
from cycle_validation.evaluation.trials import op_key, trial_folders


@dataclass(frozen=True)
class CycleTime:
    """I tempi di un ciclo in una prova (millisecondi)."""

    fingerprint: str
    total_ms: int
    ingest_ms: int
    extract_ms: int
    checks_ms: int
    sessions: int
    session_ms: int  # durata delle sessioni, sommate
    model_ms: int  # di cui attesa del modello (API); il resto è lavoro locale
    slowest_op: str  # l'operazione con più tempo di sessioni: la coda del ciclo
    slowest_ms: int
    slowest_sessions: int
    slowest_turns: int

    @property
    def together(self) -> float:
        """Sessioni al lavoro insieme, in media, durante i controlli."""
        return self.session_ms / self.checks_ms if self.checks_ms else 0.0


@dataclass(frozen=True)
class TrialTimes:
    """I tempi dei cicli di una prova."""

    name: str
    started_at: datetime
    cycles: tuple[CycleTime, ...]

    def percentile(self, share: float) -> int:
        """Il tempo per ciclo sotto cui sta la quota `share` dei cicli (al ciclo più vicino)."""
        totals = sorted(c.total_ms for c in self.cycles)
        if not totals:
            return 0
        return totals[min(len(totals) - 1, round(share * (len(totals) - 1)))]

    def share(self, part: int) -> str:
        whole = sum(c.total_ms for c in self.cycles)
        return f"{round(100 * part / whole)}%" if whole else "-"


def cycle_time(report: Report, fingerprint: str) -> CycleTime:
    """I tempi di un ciclo dal suo report: fasi, sessioni e operazione più lenta."""
    usage = Usage()
    per_op: dict[str, Usage] = defaultdict(Usage)
    for result in report.results:
        usage = usage + result.usage
        if result.target.kind is TargetKind.OPERATION and result.usage.sessions:
            key = op_key(result.target.label)
            per_op[key] = per_op[key] + result.usage
    slowest = max(per_op.items(), key=lambda item: item[1].wall_ms, default=("-", Usage()))
    timings = report.timings_ms
    return CycleTime(
        fingerprint=fingerprint,
        total_ms=timings.get("total", 0),
        ingest_ms=timings.get("ingest", 0),
        extract_ms=timings.get("extract", 0),
        checks_ms=timings.get("checks", 0),
        sessions=usage.sessions,
        session_ms=usage.wall_ms,
        model_ms=usage.api_duration_ms,
        slowest_op=slowest[0],
        slowest_ms=slowest[1].wall_ms,
        slowest_sessions=slowest[1].sessions,
        slowest_turns=slowest[1].turns,
    )


def trial_times(root: Path) -> list[TrialTimes]:
    """Le prove valide della cartella, dalla più vecchia, con i tempi dei cicli eseguiti.
    Un ciclo senza `report.json` leggibile (non eseguito) non entra."""
    trials: list[TrialTimes] = []
    for folder, trial in trial_folders(root):
        cycles: list[CycleTime] = []
        for score in trial.cycles:
            path = folder / score.fingerprint / "report.json"
            try:
                report = Report.model_validate_json(path.read_text("utf-8"))
            except (OSError, ValueError):
                continue
            cycles.append(cycle_time(report, score.fingerprint))
        trials.append(TrialTimes(trial.name, trial.started_at, tuple(cycles)))
    return trials


def _num(value: float) -> str:
    """Un decimale, con la virgola."""
    return f"{value:.1f}".replace(".", ",")


def _s(ms: float) -> str:
    return f"{_num(ms / 1000)} s"


def render_trial_times(trial: TrialTimes) -> list[str]:
    """Tre righe per prova: tempi per ciclo, fasi e sessioni, la coda."""
    cycles = trial.cycles
    if not cycles:
        return [f"{trial.started_at:%d-%m %H:%M} {trial.name}: nessun ciclo con i tempi"]
    slowest = max(cycles, key=lambda c: c.total_ms)
    session_ms = sum(c.session_ms for c in cycles)
    model = f"{round(100 * sum(c.model_ms for c in cycles) / session_ms)}%" if session_ms else "-"
    tail = [c.slowest_ms / c.checks_ms for c in cycles if c.checks_ms]
    return [
        f"{trial.started_at:%d-%m %H:%M} {trial.name}: {len(cycles)} cicli · mediana "
        f"{_s(trial.percentile(0.5))} · 9 su 10 entro {_s(trial.percentile(0.9))} · massimo "
        f"{_s(slowest.total_ms)} ({slowest.fingerprint}) · totale "
        f"{_s(sum(c.total_ms for c in cycles))}",
        f"  fasi: lettura {trial.share(sum(c.ingest_ms for c in cycles))} · estrazione "
        f"{trial.share(sum(c.extract_ms for c in cycles))} · controlli "
        f"{trial.share(sum(c.checks_ms for c in cycles))} · per ciclo (mediana) "
        f"{median(c.sessions for c in cycles):g} sessioni, {_num(median(c.together for c in cycles))} "
        f"insieme · attesa del modello {model}",
        f"  coda: l'operazione più lenta occupa in media il "
        f"{round(100 * sum(tail) / len(tail)) if tail else 0}% dei controlli",
    ]


def render_cycle_times(trials: Sequence[TrialTimes]) -> list[str]:
    """Una riga per ciclo, dal più lento: la mediana delle ripetizioni per ogni nome di prova e
    l'operazione più lenta nell'ultima prova che l'ha eseguito."""
    by_cycle: dict[str, dict[str, list[int]]] = defaultdict(lambda: defaultdict(list))
    last: dict[str, CycleTime] = {}
    names: list[str] = []
    for trial in trials:
        if trial.name not in names:
            names.append(trial.name)
        for cycle in trial.cycles:
            by_cycle[cycle.fingerprint][trial.name].append(cycle.total_ms)
            last[cycle.fingerprint] = cycle

    def worst(fingerprint: str) -> float:
        return max(median(values) for values in by_cycle[fingerprint].values())

    lines: list[str] = []
    for fingerprint in sorted(by_cycle, key=worst, reverse=True):
        times = " · ".join(
            f"{name} {_s(median(by_cycle[fingerprint][name]))}"
            for name in names
            if by_cycle[fingerprint][name]
        )
        cycle = last[fingerprint]
        lines.append(
            f"{fingerprint}  {times} | più lenta: {cycle.slowest_op} ({_s(cycle.slowest_ms)}, "
            f"{cycle.slowest_sessions} {'sessione' if cycle.slowest_sessions == 1 else 'sessioni'}, "
            f"{cycle.slowest_turns} turni)"
        )
    return lines
