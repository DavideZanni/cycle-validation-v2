"""Dove va il tempo delle prove (MG105): `eval tempi`.

Legge i `report.json` che ogni prova salva per ciclo e, per ogni prova, dice come si
distribuiscono i tempi: mediana, 9 cicli su 10 e massimo per ciclo, il peso delle fasi, quante
sessioni lavorano insieme, quanto pesa l'attesa del modello e le tre tornate di sessioni del
controllo delle operazioni (prima, seconda ricerca, conferme), che vanno una dopo l'altra.
Gratis: nessuna chiamata al modello. Solo numeri e impronte: niente testo dei cicli.
"""

from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from statistics import median

from cycle_validation.checks.operation import CONFIRM_ROUND, FIRST_ROUND, SEARCH_ROUND
from cycle_validation.domain.check import Usage
from cycle_validation.domain.report import Report
from cycle_validation.evaluation.trials import trial_folders

# le tornate di sessioni, nell'ordine in cui vanno, con il nome a schermo
ROUNDS = ((FIRST_ROUND, "prima"), (SEARCH_ROUND, "ricerca"), (CONFIRM_ROUND, "conferme"))
# sessioni di ogni tornata nei conteggi del report (`session_modes`)
_ROUND_SESSIONS = {
    FIRST_ROUND: ("inline", "search", "lingue"),
    SEARCH_ROUND: ("ricerca", "rifatte"),
    CONFIRM_ROUND: ("conferma",),
}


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
    # tornata → (millisecondi, sessioni); solo le tornate che ci sono state. Vuoto nelle prove
    # fatte prima che si misurassero (2-12)
    rounds: dict[str, tuple[int, int]]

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
        """`part` millisecondi come percentuale del tempo di tutti i cicli della prova."""
        whole = sum(c.total_ms for c in self.cycles)
        return f"{round(100 * part / whole)}%" if whole else "-"


def cycle_time(report: Report, fingerprint: str) -> CycleTime:
    """I tempi di un ciclo dal suo report: fasi, sessioni e tornate."""
    usage = sum((result.usage for result in report.results), Usage())
    timings = report.timings_ms
    modes = report.session_modes
    rounds = {
        name: (timings[name], sum(modes.get(kind, 0) for kind in _ROUND_SESSIONS[name]))
        for name, _ in ROUNDS
        if name in timings
    }
    return CycleTime(
        fingerprint=fingerprint,
        total_ms=timings.get("total", 0),
        ingest_ms=timings.get("ingest", 0),
        extract_ms=timings.get("extract", 0),
        checks_ms=timings.get("checks", 0),
        sessions=usage.sessions,
        session_ms=usage.wall_ms,
        model_ms=usage.api_duration_ms,
        rounds=rounds,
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
    """Millisecondi come secondi a schermo: `13,7 s`."""
    return f"{_num(ms / 1000)} s"


def _rounds_line(cycles: Sequence[CycleTime]) -> str:
    """Le tornate della prova: in quanti cicli ci sono e quanto durano (mediana)."""
    measured = [c for c in cycles if c.rounds]
    if not measured:
        return "  tornate: non misurate (prova fatta prima del 2-12)"
    parts = []
    for name, label in ROUNDS:
        times = [c.rounds[name][0] for c in measured if name in c.rounds]
        if times:
            parts.append(f"{label} in {len(times)} cicli, mediana {_s(median(times))}")
    return "  tornate: " + " · ".join(parts)


def render_trial_times(trial: TrialTimes) -> list[str]:
    """Tre righe per prova: tempi per ciclo, fasi e sessioni, tornate."""
    cycles = trial.cycles
    if not cycles:
        return [f"{trial.started_at:%d-%m %H:%M} {trial.name}: nessun ciclo con i tempi"]
    slowest = max(cycles, key=lambda c: c.total_ms)
    session_ms = sum(c.session_ms for c in cycles)
    model = f"{round(100 * sum(c.model_ms for c in cycles) / session_ms)}%" if session_ms else "-"
    return [
        f"{trial.started_at:%d-%m %H:%M} {trial.name}: {len(cycles)} cicli · mediana "
        f"{_s(trial.percentile(0.5))} · 9 su 10 entro {_s(trial.percentile(0.9))} · massimo "
        f"{_s(slowest.total_ms)} ({slowest.fingerprint}) · totale "
        f"{_s(sum(c.total_ms for c in cycles))}",
        f"  fasi: lettura {trial.share(sum(c.ingest_ms for c in cycles))} · estrazione "
        f"{trial.share(sum(c.extract_ms for c in cycles))} · controlli "
        f"{trial.share(sum(c.checks_ms for c in cycles))} · per ciclo (mediana) "
        f"{median(c.sessions for c in cycles):g} sessioni, "
        f"{_num(median(c.together for c in cycles))} insieme · attesa del modello {model}",
        _rounds_line(cycles),
    ]


def _cycle_rounds(cycle: CycleTime) -> str:
    """Le tornate di un ciclo: `prima 9,8 s (8) + conferme 12,1 s (4)`; senza misura le
    sessioni."""
    if not cycle.rounds:
        return f"{cycle.sessions} sessioni"
    return " + ".join(
        f"{label} {_s(cycle.rounds[name][0])} ({cycle.rounds[name][1]})"
        for name, label in ROUNDS
        if name in cycle.rounds
    )


def render_cycle_times(trials: Sequence[TrialTimes]) -> list[str]:
    """Una riga per ciclo, dal più lento: la mediana delle ripetizioni per ogni nome di prova e
    le tornate (con le sessioni) nell'ultima prova che l'ha eseguito."""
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
        lines.append(f"{fingerprint}  {times} | {_cycle_rounds(last[fingerprint])}")
    return lines
