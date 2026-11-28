"""Prova dei cicli EJ200 sul PC, senza lasciare tracce (autorizzata dall'utente il 27-11).

La conoscenza EJ200 non si scarica: catalogo e testi si leggono da S3 (AWS EU) attraverso il
puntatore `current.json`. Il modello legge i testi da file, quindi le pubblicazioni usate si
scrivono in una cartella temporanea (`cv-ej200-...`) che si cancella alla fine, anche dopo un
errore o Ctrl+C; quelle rimaste da una prova interrotta con forza si cancellano all'avvio della
prova dopo. Niente `runs\\`, niente report, niente transcript.

A schermo vanno solo l'impronta del PDF (8 caratteri), lo stato, i conteggi, i motivi e il
costo: mai una descrizione, una fonte o un codice EJ200. Un errore si stampa con il tipo, non
con il messaggio (potrebbe contenere un codice).
"""

import hashlib
import re
import shutil
import tempfile
from collections import Counter
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from cycle_validation.config import FileLimits
from cycle_validation.domain.check import Verdict, WarningKind, warning_kind
from cycle_validation.domain.cycle import Cycle
from cycle_validation.domain.report import Report
from cycle_validation.errors import CycleValidationError, ExtractionError, WrongModuleError
from cycle_validation.evaluation.trials import KnownErrors, score_cycle
from cycle_validation.kb.ej200 import CatalogEntry, Ej200Catalog, compact_code

WORKDIR_PREFIX = "cv-ej200-"
_EXTRACTION_STATUS = re.compile(r"non riuscita \((\w+)\)")


@dataclass
class Ej200Outcome:
    """Il risultato di un ciclo, senza testo."""

    fingerprint: str
    status: str = ""
    corretti: int = 0
    da_guardare: int = 0
    non_controllabili: int = 0
    errati: int = 0
    non_applicabili: int = 0
    cost_usd: float = 0.0
    seconds: float = 0.0
    reasons: Counter[str] = field(default_factory=Counter)
    problem: str = ""  # vuoto = validato; altrimenti il tipo dell'errore
    # con gli errori noti (`--attesi`, 28-11): solo numeri di operazione
    known: bool = False
    found: list[str] = field(default_factory=list)
    missed: list[str] = field(default_factory=list)  # «010 (CORRETTO)»: l'op e il verdetto
    extra: list[str] = field(default_factory=list)
    false_ok: int = 0

    @property
    def validated(self) -> bool:
        return not self.problem


def fingerprint(pdf: Path) -> str:
    return hashlib.sha256(pdf.read_bytes()).hexdigest()[:8]


def remove_leftovers(root: Path | None = None) -> int:
    """Cancella le cartelle temporanee rimaste da una prova interrotta con forza."""
    base = root or Path(tempfile.gettempdir())
    removed = 0
    for folder in base.glob(f"{WORKDIR_PREFIX}*"):
        if folder.is_dir():
            shutil.rmtree(folder, ignore_errors=True)
            removed += not folder.exists()
    return removed


@contextmanager
def temporary_workdir(root: Path | None = None) -> Iterator[Path]:
    """La cartella dei testi EJ200 di questa prova: si cancella sempre all'uscita."""
    folder = Path(tempfile.mkdtemp(prefix=WORKDIR_PREFIX, dir=root))
    try:
        yield folder
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def outcome_of(name: str, report: Report) -> Ej200Outcome:
    counts = report.counts
    reasons: Counter[str] = Counter()
    for result in report.results:
        if result.verdict is Verdict.CORRETTO:
            continue
        label = result.verdict.value
        if result.verdict is Verdict.WARNING:
            kind = warning_kind(result.reason)
            label = (
                "WARNING da guardare"
                if kind is WarningKind.DA_GUARDARE
                else ("WARNING non controllabile")
            )
        reasons[f"{label} · {result.check.value} · {result.reason.value}"] += 1
    return Ej200Outcome(
        fingerprint=name,
        status=report.status.value,
        corretti=counts.corretto,
        da_guardare=counts.warning_da_guardare,
        non_controllabili=counts.warning_non_controllabili,
        errati=counts.errato,
        non_applicabili=counts.non_applicabile,
        cost_usd=report.usage.cost_usd,
        seconds=report.timings_ms.get("total", 0) / 1000,
        reasons=reasons,
    )


def with_known(outcome: Ej200Outcome, report: Report, known: KnownErrors) -> Ej200Outcome:
    """L'esito con gli errori noti del ciclo: trovati, mancati (con il verdetto, senza la
    motivazione) ed ERRATO in più. Solo numeri di operazione."""
    if known.cycle(outcome.fingerprint) is None:
        return outcome
    score = score_cycle(report, known, outcome.fingerprint)
    outcome.known = True
    outcome.found = [item.op for item in score.found]
    outcome.missed = [
        f"{item.op} ({item.said.split(':', 1)[0].split(' ', 1)[0] or 'niente'})"
        for item in score.missed
    ]
    outcome.extra = [item.op for item in score.extra]
    outcome.false_ok = sum(item.said.startswith("CORRETTO") for item in score.missed)
    return outcome


def run_cycles(
    pdfs: Sequence[Path],
    validate: Callable[[Path], Report],
    known: KnownErrors | None = None,
) -> list[Ej200Outcome]:
    """Valida ogni PDF. Un ciclo non EJ200 o che non si legge non ferma gli altri."""
    outcomes: list[Ej200Outcome] = []
    for pdf in pdfs:
        try:
            name = fingerprint(pdf)
        except OSError as error:  # file che non si legge: non ferma gli altri
            outcomes.append(Ej200Outcome(fingerprint="????????", problem=type(error).__name__))
            continue
        try:
            report = validate(pdf)
            outcome = outcome_of(name, report)
            outcomes.append(with_known(outcome, report, known) if known else outcome)
        except WrongModuleError:
            outcomes.append(Ej200Outcome(fingerprint=name, problem="non è un ciclo EJ200"))
        except ExtractionError as error:
            # solo lo stato della sessione di lettura (28-11: «ExtractionError» non diceva
            # perché); il resto del messaggio può contenere testo della stampa
            status = _EXTRACTION_STATUS.search(str(error))
            detail = f": lettura con il modello {status.group(1)}" if status else ""
            outcomes.append(Ej200Outcome(fingerprint=name, problem=f"ExtractionError{detail}"))
        except Exception as error:  # il messaggio può contenere testo EJ200
            outcomes.append(Ej200Outcome(fingerprint=name, problem=type(error).__name__))
    return outcomes


def render(outcomes: Sequence[Ej200Outcome]) -> list[str]:
    """Le righe da stampare: per ciclo e in totale, solo numeri e motivi."""
    lines: list[str] = []
    for item in outcomes:
        if not item.validated:
            lines.append(f"{item.fingerprint}: non validato ({item.problem})")
            continue
        lines.append(
            f"{item.fingerprint}: {item.status} · {item.corretti} corretti, {item.errati} "
            f"errati, {item.da_guardare} da guardare, {item.non_controllabili} non "
            f"controllabili, {item.non_applicabili} N/A · {item.cost_usd:.4f} $ · "
            f"{item.seconds:.0f} s"
        )
        lines.extend(f"    {reason}: {n}" for reason, n in sorted(item.reasons.items()))
        if item.known:
            lines.append(
                f"    errori noti: trovati {', '.join(item.found) or '-'} · mancati "
                f"{', '.join(item.missed) or '-'} · ERRATO in più {', '.join(item.extra) or '-'}"
            )
    done = [item for item in outcomes if item.validated]
    total: Counter[str] = Counter()
    for item in done:
        total.update(item.reasons)
    lines.append(
        f"Totale: {len(done)} cicli validati su {len(outcomes)} · "
        f"{sum(i.errati for i in done)} errati, {sum(i.da_guardare for i in done)} da "
        f"guardare, {sum(i.non_controllabili for i in done)} non controllabili, "
        f"{sum(i.corretti for i in done)} corretti · "
        f"{sum(i.cost_usd for i in done):.4f} $"
    )
    lines.extend(f"    {reason}: {n}" for reason, n in sorted(total.items()))
    scored = [item for item in done if item.known]
    if scored:
        found = sum(len(i.found) for i in scored)
        expected = found + sum(len(i.missed) for i in scored)
        lines.append(
            f"Errori noti: trovati {found} su {expected} · falsi OK "
            f"{sum(i.false_ok for i in scored)} · ERRATO in più {sum(len(i.extra) for i in scored)}"
            f" · cicli con errori noti {len(scored)} su {len(done)}"
        )
    return lines


# --- Diagnosi a 0 $ (28-11): perché le fonti EJ200 non si trovano nel catalogo ------------
# A schermo solo la «forma» dei codici: le cifre diventano 9, le lettere restano (dicono il
# tipo: RDR, RN, EF). Nessun titolo, nessun testo, nessun codice vero.

_DIGIT = re.compile(r"\d")
_QUOTED = re.compile(r"«[^»]*»")


def code_shape(value: str | None, limit: int = 40) -> str:
    """La forma di un codice: cifre → 9, spazi compressi."""
    if not value:
        return "-"
    shape = " ".join(_DIGIT.sub("9", value).split())
    return shape if len(shape) <= limit else shape[: limit - 1] + "…"


def masked_message(text: str) -> str:
    """Un messaggio d'errore senza testo della stampa: tra «» lettere → x e cifre → 9, fuori
    solo le cifre → 9."""

    def inner(match: re.Match[str]) -> str:
        return re.sub(r"[^\W\d_]", "x", _DIGIT.sub("9", match.group()))

    return _DIGIT.sub("9", _QUOTED.sub(inner, text))


def _top(counter: Counter[str], n: int = 4) -> str:
    return " · ".join(f"«{shape}» {count}" for shape, count in counter.most_common(n)) or "-"


def catalog_lines(entries: Sequence[CatalogEntry]) -> list[str]:
    """Il catalogo in numeri e forme."""
    kinds = Counter(e.kind for e in entries)
    lines = [
        f"Catalogo: {len(entries)} voci · tipi "
        + (" · ".join(f"{k} {n}" for k, n in sorted(kinds.items())) or "-")
        + f" · pubblicate {sum(e.published for e in entries)} · parziali "
        f"{sum(e.partial for e in entries)} · con issue {sum(bool(e.issue) for e in entries)}"
    ]
    for kind in sorted(kinds):
        mine = [e for e in entries if e.kind == kind]
        lines.append(
            f"  {kind}: codici {_top(Counter(code_shape(e.code) for e in mine))} · issue "
            f"{_top(Counter(code_shape(e.issue) for e in mine), 3)} · riferimenti "
            f"{_top(Counter(code_shape(r) for e in mine for r in e.references), 3)}"
        )
    return lines


def _without_issue(name: str) -> str:
    """Il nome senza l'ultimo pezzo corto («RDR-300-02» → «RDR-300», «EF 5 ISS 3» → «EF 5»)."""
    return re.sub(r"[\s\-/.]*(?:ISS(?:UE)?\.?\s*)?[0-9A-Z]{1,3}$", "", name.strip(), flags=re.I)


def _digits(value: str) -> str:
    return "".join(ch for ch in value if ch.isdigit())


def source_probe(name: str, issue: str | None, catalog: Ej200Catalog) -> str:
    """Una fonte del ciclo: la sua forma e con quale lettura si trova nel catalogo."""
    entries = catalog.entries()
    exact = catalog.find(name)
    compact = [e for e in entries if compact_code(e.code) == compact_code(name)]
    short = _without_issue(name)
    no_issue = [e for e in entries if short and compact_code(e.code) == compact_code(short)]
    digits = _digits(name)
    by_digits = [e for e in entries if len(digits) >= 3 and _digits(e.code) == digits]
    by_short_digits = [
        e for e in entries if len(_digits(short)) >= 3 and _digits(e.code) == _digits(short)
    ]

    def said(found: Sequence[CatalogEntry]) -> str:
        if not found:
            return "no"
        shapes = ", ".join(sorted({code_shape(e.code) for e in found}))
        published = sum(e.published for e in found)
        return f"sì «{shapes}» ({len(found)} voci, pubblicate {published})"

    return (
        f"fonte «{code_shape(name)}» issue «{code_shape(issue)}»: trovata {said(exact)} · "
        f"senza separatori {said(compact)} · senza l'ultimo pezzo {said(no_issue)} · "
        f"stesse cifre {said(by_digits)} · stesse cifre senza l'ultimo pezzo "
        f"{said(by_short_digits)}"
    )


def cycle_lines(cycle: Cycle, catalog: Ej200Catalog) -> list[str]:
    ops = cycle.operations
    codes = Counter(code_shape(code) for op in ops for code in op.task_codes)
    lines = [
        f"  letta dal parser: {len(ops)} operazioni, {len(cycle.sources)} fonti, motore "
        f"«{code_shape(cycle.engine_model)}» · con task {sum(bool(o.task_codes) for o in ops)}"
        f" · con targa {sum(bool(o.machine_tag) for o in ops)} · con scheda "
        f"{sum(o.process_sheet is not None for o in ops)} · descrizioni vuote "
        f"{sum(not o.operation_description for o in ops)}",
        f"  codici delle operazioni: {_top(codes)}",
    ]
    lines += [f"  {source_probe(src.manual, src.issue, catalog)}" for src in cycle.sources]
    return lines


def diagnose_pdf(
    pdf: Path, catalog: Ej200Catalog, limits: FileLimits, parse: Callable[[Any], Cycle]
) -> list[str]:
    """Una stampa: se il parser la legge e come si trovano le sue fonti. 0 $: niente modello."""
    from cycle_validation.ingest.pdf import read_pdf

    try:
        name = fingerprint(pdf)
    except OSError as error:
        return [f"????????: il file non si legge ({type(error).__name__})"]
    try:
        document = read_pdf(pdf, limits)
        cycle = parse(document)
    except CycleValidationError as error:
        return [
            f"{name}: il parser non la legge ({type(error).__name__}: "
            f"{masked_message(str(error))[:160]})"
        ]
    return [f"{name}:", *cycle_lines(cycle, catalog)]
