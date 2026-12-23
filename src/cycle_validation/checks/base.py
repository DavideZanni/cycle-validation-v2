"""Mattoni comuni dei controlli: contesto, costruzione degli esiti, guasti delle sorgenti."""

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from functools import partial
from typing import Literal

from cycle_validation.config import ProfileConfig
from cycle_validation.domain.check import (
    REASON_VERDICT,
    CheckName,
    CheckResult,
    Evidence,
    Reason,
    Target,
    TargetKind,
    Usage,
)
from cycle_validation.domain.cycle import Cycle, Operation
from cycle_validation.errors import CheckDisabledError, SourceUnavailableError
from cycle_validation.extract.data_module import DataModule
from cycle_validation.extract.technical_sheet import TechnicalSheet
from cycle_validation.ingest.figures import FigureReader
from cycle_validation.kb.documents import heading_at, page_at, read_lines
from cycle_validation.kb.port import DocumentInfo, KnowledgeBase
from cycle_validation.resolve.dr import DrSelectors
from cycle_validation.services.machines import MachineRegistry


@dataclass(frozen=True)
class CheckContext:
    """Quello che serve a un controllo: il ciclo, la conoscenza, le macchine, il profilo, i dati DR."""

    cycle: Cycle
    kb: KnowledgeBase
    machines: MachineRegistry
    profile: ProfileConfig
    selectors: DrSelectors | None = None
    # Valori estratti che il PDF non conferma (controllo, tipo di oggetto, indice): un
    # controllo può evitare lavoro il cui esito verrebbe comunque declassato.
    unconfirmed: frozenset[tuple[CheckName, TargetKind, int]] = frozenset()
    # Ciclo di lavaggio EJ200 (15-12): i cartellini caricati, per indice dell'operazione
    washing: bool = False
    technical_sheets: Mapping[int, tuple[TechnicalSheet, ...]] = field(default_factory=dict)
    # MG239: i data module caricati con il ciclo: metodo e motore nel lavaggio, i valori in tutti (MG261)
    data_modules: tuple[DataModule, ...] = ()
    # MG217 (EJ200): legge i disegni nei PDF originali; None = non si leggono
    figures: FigureReader | None = None


def make_result(
    check: CheckName,
    target: Target,
    reason: Reason,
    rationale: str,
    *,
    evidence: Sequence[Evidence] = (),
    decided_by: Literal["code", "agent"] = "code",
    usage: Usage | None = None,
) -> CheckResult:
    """L'esito discende dal motivo: non si può costruire una coppia incoerente."""
    return CheckResult(
        check=check,
        target=target,
        verdict=REASON_VERDICT[reason],
        reason=reason,
        rationale=rationale,
        evidence=tuple(evidence),
        decided_by=decided_by,
        usage=usage or Usage(),
    )


def evidence_at(document: DocumentInfo, line: int) -> Evidence:
    """La prova di un esito: la riga del documento, con pagina e testo."""
    lines = read_lines(document.path)
    quote = lines[line - 1].strip() if 1 <= line <= len(lines) else ""
    return Evidence(
        document_key=document.key,
        version=document.version,
        page=page_at(document.path, line),
        line=line,
        quote=quote,
        heading=heading_at(document.path, line),
    )


def guarded(check: CheckName, target: Target, decide: Callable[[], CheckResult]) -> CheckResult:
    """Una sorgente che non risponde non è un errore del ciclo: diventa un warning."""
    try:
        return decide()
    except CheckDisabledError as exc:
        return make_result(check, target, Reason.CONTROLLO_SPENTO, f"Controllo non eseguito: {exc}")
    except SourceUnavailableError as exc:
        return make_result(check, target, Reason.ERRORE_TECNICO, f"Controllo non eseguito: {exc}")


def per_operation(
    ctx: CheckContext,
    check: CheckName,
    decide: Callable[[CheckContext, Target, Operation], CheckResult],
) -> list[CheckResult]:
    """Un esito per ogni operazione del ciclo, ognuno protetto da `guarded`."""
    results: list[CheckResult] = []
    for index, operation in enumerate(ctx.cycle.operations):
        target = Target.operation(index, operation)
        results.append(guarded(check, target, partial(decide, ctx, target, operation)))
    return results
