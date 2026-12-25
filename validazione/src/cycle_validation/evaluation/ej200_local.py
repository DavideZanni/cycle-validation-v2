"""Prova dei cicli EJ200 sul PC, senza lasciare tracce (`prova-ej200`).

La conoscenza EJ200 non si scarica: catalogo e testi si leggono da S3 (AWS EU) attraverso il
puntatore `current.json`. Il modello legge i testi da file, quindi le pubblicazioni usate si
scrivono in una cartella temporanea (`cv-ej200-...`) che si cancella alla fine, anche dopo un
errore o Ctrl+C; quelle rimaste da una prova interrotta con forza si cancellano all'avvio della
prova dopo. Niente report né transcript: resta solo il riepilogo (`runs/ej200/`), con le stesse
righe dello schermo.

A schermo vanno solo l'impronta del PDF (8 caratteri), lo stato, i conteggi, i motivi e il
costo: mai una descrizione, una fonte o un codice EJ200. Un errore si stampa con il tipo, non
con il messaggio (potrebbe contenere un codice).
"""

import hashlib
import re
import shutil
import sys
import tempfile
import uuid
from collections import Counter
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import contextmanager, suppress
from dataclasses import dataclass, field
from datetime import datetime
from itertools import groupby
from pathlib import Path
from typing import IO, Any

from cycle_validation.config import FileLimits
from cycle_validation.domain.check import (
    CheckResult,
    Target,
    TargetKind,
    Verdict,
    WarningKind,
    shown_kind,
    similar_hint,
)
from cycle_validation.domain.cycle import Cycle
from cycle_validation.domain.report import Report
from cycle_validation.errors import CycleValidationError, ExtractionError, WrongModuleError
from cycle_validation.evaluation.trials import KnownErrors, score_cycle
from cycle_validation.extract.technical_sheet import TechnicalSheet
from cycle_validation.kb.ej200 import (
    _CODE_AND_ISSUE,
    CatalogEntry,
    Ej200Catalog,
    _same_issue,
    compact_code,
    one_edit_apart,
)
from cycle_validation.kb.port import KnowledgeBase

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
    # una riga di tabella per esito: dove (numero di operazione, «fonte N», «ciclo»), esito,
    # controllo, motivo. Mai il messaggio: può citare il manuale EJ200
    rows: list[str] = field(default_factory=list)

    @property
    def validated(self) -> bool:
        return not self.problem


def fingerprint(pdf: Path) -> str:
    """L'impronta di un PDF: i primi 8 caratteri dello SHA-256."""
    return hashlib.sha256(pdf.read_bytes()).hexdigest()[:8]


def _hold(path: Path) -> IO[bytes] | None:
    """Il file `path` preso da questo programma; None se lo tiene un altro ancora acceso. Il sistema
    lo lascia da solo quando il programma finisce, anche chiuso con forza."""
    file = path.open("a+b")
    try:
        if sys.platform == "win32":
            import msvcrt

            msvcrt.locking(file.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            fcntl.flock(file, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        file.close()
        return None
    return file


def _lock_of(folder: Path) -> Path:
    return folder.with_name(folder.name + ".lock")


def remove_leftovers(root: Path | None = None) -> int:
    """Cancella le cartelle temporanee rimaste da una prova interrotta con forza. Quelle di un'altra
    prova in corso restano: il loro file `.lock` è preso."""
    base = root or Path(tempfile.gettempdir())
    removed = 0
    for folder in base.glob(f"{WORKDIR_PREFIX}*"):
        if not folder.is_dir():
            continue
        lock = _lock_of(folder)
        held = _hold(lock)
        if held is None:
            continue
        shutil.rmtree(folder, ignore_errors=True)
        removed += not folder.exists()
        held.close()
        lock.unlink(missing_ok=True)
    return removed


@contextmanager
def temporary_workdir(root: Path | None = None) -> Iterator[Path]:
    """La cartella dei testi EJ200 di questa prova: si cancella sempre all'uscita."""
    folder = (root or Path(tempfile.gettempdir())) / f"{WORKDIR_PREFIX}{uuid.uuid4().hex[:12]}"
    # prima il file `.lock`, poi la cartella: un'altra prova non la vede mai senza
    held = _hold(_lock_of(folder))
    folder.mkdir(mode=0o700)
    try:
        yield folder
    finally:
        shutil.rmtree(folder, ignore_errors=True)
        if held is not None:
            held.close()
        _lock_of(folder).unlink(missing_ok=True)


def _label(result: CheckResult) -> str:
    if result.verdict is not Verdict.WARNING:
        return result.verdict.value
    if shown_kind(result) is WarningKind.DA_GUARDARE:
        return "WARNING da guardare"  # MG91: come nel frontend
    return "WARNING non controllabile"


def _where(target: Target) -> str:
    """Dove sta l'esito, senza codici: il numero di operazione, «fonte N» o «ciclo»."""
    if target.kind is TargetKind.OPERATION:
        return target.label
    if target.kind is TargetKind.SOURCE:
        return f"fonte {(target.index or 0) + 1}"
    return "ciclo"


def outcome_of(name: str, report: Report) -> Ej200Outcome:
    """L'esito di una stampa EJ200 per lo schermo: conteggi e motivi, mai codici."""
    counts = report.counts
    reasons: Counter[str] = Counter()
    rows: list[str] = []
    for result in report.results:
        label = _label(result)
        # MG91: si dice che c'è un codice simile, mai quale (è un codice EJ200)
        reason = result.reason.value + (" · codice simile" if similar_hint(result) else "")
        rows.append(f"| {_where(result.target)} | {label} | {result.check.value} | {reason} |")
        if result.verdict is not Verdict.CORRETTO:
            reasons[f"{label} · {result.check.value} · {reason}"] += 1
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
        rows=rows,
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


def write_summary(
    folder: Path, lines: Sequence[str], outcomes: Sequence[Ej200Outcome], when: datetime
) -> Path:
    """Il riepilogo della prova in una cartella che resta (28-11 sera, chiesto dall'utente:
    «come le campagne»): le righe stampate a schermo e, per ogni stampa, una riga per esito.
    Solo esiti, controlli, motivi e numeri di operazione: i testi dei manuali EJ200 stanno
    nella cartella temporanea, che si cancella sempre."""
    out = folder / when.strftime("%Y-%m-%d_%H-%M-%S")
    out.mkdir(parents=True, exist_ok=True)
    text = [
        f"# Prova EJ200 · {when:%d-%m-%Y %H:%M}",
        "",
        "Solo esiti, conteggi e numeri di operazione. Nessun testo dei manuali EJ200: quelli",
        "stavano nella cartella temporanea, cancellata alla fine della prova.",
        "",
        "## A schermo",
        "",
        "```text",
        *lines,
        "```",
    ]
    for item in outcomes:
        if not item.rows:
            continue
        text += [
            "",
            f"## {item.fingerprint}",
            "",
            "| Dove | Esito | Controllo | Motivo |",
            "|---|---|---|---|",
            *item.rows,
        ]
    target = out / "riepilogo.md"
    target.write_text("\n".join(text) + "\n", encoding="utf-8")
    return target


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


def masked_message(text: str, *, digits_outside: bool = True) -> str:
    """Un messaggio d'errore senza testo della stampa: tra «» lettere → x e cifre → 9, fuori
    solo le cifre → 9 (con `digits_outside=False` fuori resta tutto: numeri di operazione e
    conteggi)."""

    def inner(match: re.Match[str]) -> str:
        return re.sub(r"[^\W\d_]", "x", _DIGIT.sub("9", match.group()))

    masked = _QUOTED.sub(inner, text)
    return _DIGIT.sub("9", masked) if digits_outside else masked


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


_PAGE = re.compile(r"pagina (\d+)")


def page_lines(document: Any, message: str) -> list[str]:
    """La struttura della pagina dove il parser si ferma, senza testo: tipo di riga, numero
    di operazione, numero di parole (le parole tra «» diventano x). Righe uguali di seguito
    contate una volta."""
    from cycle_validation.extract.pvrm320_report import page_structure

    match = _PAGE.search(message)
    pages = getattr(document, "pages", [])
    page = next((p for p in pages if match and p.number == int(match[1])), None)
    if page is None:
        return []
    shapes = [masked_message(shape, digits_outside=False) for shape in page_structure(page.text)]
    lines = []
    for shape, run in groupby(shapes):
        count = len(list(run))
        lines.append(f"    {shape}" + (f" ×{count}" if count > 1 else ""))
    return [f"  pagina {page.number} ({len(pages)} in tutto), riga per riga:", *lines]


def source_probe(name: str, issue: str | None, catalog: Ej200Catalog) -> str:
    """Una fonte del ciclo: la sua forma e con quale lettura si trova nel catalogo."""
    entries = catalog.entries()
    exact = catalog.find(name)
    # come fa la v2 (`Ej200KnowledgeBase.find_manuals`): codice e issue staccati, solo le voci
    # di quella issue (29-11: la diagnosi diceva «trovata no», la prova «issue più recente»)
    split: list[CatalogEntry] = []
    if (parts := _CODE_AND_ISSUE.fullmatch(name.strip())) is not None:
        split = [
            e
            for e in catalog.find(parts.group("code"))
            if e.issue is not None and _same_issue(e.issue, parts.group("issue"))
        ]
    compact = [e for e in entries if compact_code(e.code) == compact_code(name)]
    short = _without_issue(name)
    no_issue = [e for e in entries if short and compact_code(e.code) == compact_code(short)]
    digits = _digits(name)
    by_digits = [e for e in entries if len(digits) >= 3 and _digits(e.code) == digits]
    by_short_digits = [
        e for e in entries if len(_digits(short)) >= 3 and _digits(e.code) == _digits(short)
    ]
    wanted = {compact_code(name), compact_code(short)} - {""}
    similar = [
        e
        for e in entries
        if any(
            one_edit_apart(compact_code(have), want)
            for have in (e.code, *e.references)
            for want in wanted
        )
    ]

    def said(found: Sequence[CatalogEntry]) -> str:
        if not found:
            return "no"
        shapes = ", ".join(sorted({code_shape(e.code) for e in found}))
        published = sum(e.published for e in found)
        return f"sì «{shapes}» ({len(found)} voci, pubblicate {published})"

    return (
        f"fonte «{code_shape(name)}» issue «{code_shape(issue)}»: trovata {said(exact)} · "
        f"codice e issue staccati {said(split)} · senza separatori {said(compact)} · senza l'ultimo pezzo {said(no_issue)} · "
        f"stesse cifre {said(by_digits)} · stesse cifre senza l'ultimo pezzo "
        f"{said(by_short_digits)} · simili (un carattere diverso) {said(similar)}"
    )


def cycle_lines(cycle: Cycle, catalog: Ej200Catalog) -> list[str]:
    """La diagnosi di una stampa EJ200: forme dei codici e fonti, senza i codici veri."""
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
    pdf: Path,
    catalog: Ej200Catalog,
    limits: FileLimits,
    parse: Callable[[Any], Cycle],
    washing_words: Sequence[str] = (),
) -> list[str]:
    """Una stampa: se il parser la legge, come si trovano le sue fonti e se è un ciclo di
    lavaggio. 0 $: niente modello."""
    from cycle_validation.ingest.pdf import read_pdf

    try:
        name = fingerprint(pdf)
    except OSError as error:
        return [f"????????: il file non si legge ({type(error).__name__})"]
    try:
        document = read_pdf(pdf, limits)
    except CycleValidationError as error:
        return [f"{name}: il PDF non si legge ({type(error).__name__})"]
    try:
        cycle = parse(document)
    except CycleValidationError as error:
        return [
            f"{name}: il parser non la legge ({type(error).__name__}: "
            f"{masked_message(str(error))[:160]})",
            *page_lines(document, str(error)),
        ]
    from cycle_validation.checks.technical_sheet import is_washing

    washing = "sì" if is_washing(cycle.cycle_description, list(washing_words)) else "no"
    dated = [op.operation_number for op in cycle.operations if op.technical_sheet_date]
    return [
        f"{name}:",
        *cycle_lines(cycle, catalog),
        f"  data del DT («D.T.») scritta sopra le operazioni: {', '.join(dated) or 'nessuna'}",
        f"  ciclo di lavaggio (parola nella descrizione del ciclo): {washing}",
    ]


def cycles_of(
    pdfs: Sequence[Path], limits: FileLimits, parse: Callable[[Any], Cycle]
) -> list[Cycle]:
    """I cicli delle stampe che si leggono; delle altre lo dice già `diagnose_pdf`."""
    from cycle_validation.ingest.pdf import read_pdf

    cycles: list[Cycle] = []
    for pdf in pdfs:
        with suppress(CycleValidationError, OSError):
            cycles.append(parse(read_pdf(pdf, limits)))
    return cycles


def diagnose_sheets(
    paths: Sequence[Path],
    kb: KnowledgeBase,
    cycles: Sequence[Cycle] = (),
    modules: Sequence[Path] = (),
) -> list[str]:
    """I cartellini (DT) contro le stampe (MG233) e contro gli RN della conoscenza, poi i data
    module (MG239): senza codici né nomi di file."""
    from cycle_validation.checks.technical_sheet import compare_with_cycle, diagnose_sheet
    from cycle_validation.extract.data_module import describe_data_module, parse_data_module
    from cycle_validation.extract.technical_sheet import (
        describe_sheet,
        parse_technical_sheet,
        sheet_files,
    )
    from cycle_validation.ingest.pdf import read_pdf
    from cycle_validation.pipeline import SHEET_LIMITS

    paths = sheet_files(paths)
    modules = sheet_files(modules)
    sheets: list[TechnicalSheet] = []
    lines: list[str] = []
    for position, path in enumerate(paths, 1):
        lines.append(f"Cartellino {position} di {len(paths)}")
        try:
            sheet = parse_technical_sheet(read_pdf(path, SHEET_LIMITS))
        except CycleValidationError as error:
            lines.append(f"  non letto ({type(error).__name__})")
            continue
        sheets.append(sheet)
        lines += describe_sheet(sheet)
        for cycle in cycles:
            lines += compare_with_cycle(cycle, sheet)
        lines += diagnose_sheet(kb, sheet)
    for position, path in enumerate(modules, 1):
        lines.append(f"Data module {position} di {len(modules)}")
        try:
            module = parse_data_module(read_pdf(path, SHEET_LIMITS))
        except CycleValidationError as error:
            lines.append(f"  non letto ({type(error).__name__})")
            continue
        lines.append(describe_data_module(module, sheets))
    return lines


@dataclass(frozen=True)
class WashingFiles:
    """MG245: i DT e la stampa di un lavaggio; `name` è la cartella, vuoto se è uno solo."""

    name: str
    sheets: tuple[Path, ...]
    prints: tuple[Path, ...]


def washing_folders(root: Path) -> list[WashingFiles]:
    """MG245: i lavaggi di una cartella: ogni sottocartella con dentro `DT` e la stampa."""
    from cycle_validation.extract.technical_sheet import sheet_files

    found: list[WashingFiles] = []
    for folder in sorted(path for path in root.iterdir() if path.is_dir()):
        inside = [p for p in folder.iterdir() if p.is_dir() and p.name.strip().upper() == "DT"]
        if inside:
            files = tuple(sheet_files(inside))
            found.append(WashingFiles(folder.name, files, tuple(sheet_files([folder]))))
    return found


def needed_rns(
    groups: Sequence[tuple[str, Sequence[TechnicalSheet], Sequence[Cycle]]], catalog: Ej200Catalog
) -> list[str]:
    """MG240, MG245: gli RN scritti nei DT e nella voce «Task» delle stampe, con i codici veri:
    prima quelli da cercare e ingestionare, poi quelli già nella conoscenza. Un gruppo per
    lavaggio (nome, DT, stampe): ogni RN è scritto una volta sola."""
    from cycle_validation.checks.technical_sheet import task_rns
    from cycle_validation.text import without_issue

    where: dict[str, dict[str, set[str]]] = {}
    for name, sheets, cycles in groups:
        in_sheets = {without_issue(rn) for sheet in sheets for rn in sheet.rns}
        for sheet in sheets:
            for rn in sheet.rns:
                operations = where.setdefault(without_issue(rn), {}).setdefault(name, set())
                operations.add(sheet.operation or "?")
        for cycle in cycles:
            for operation in cycle.operations:
                for rn in task_rns(operation):
                    code = without_issue(rn)
                    mark = "" if code in in_sheets else " solo nella stampa"
                    operations = where.setdefault(code, {}).setdefault(name, set())
                    operations.add(f"{operation.operation_number}{mark}")
    missing: list[str] = []
    present: list[str] = []
    for code, places in sorted(where.items()):
        found = [entry for entry in catalog.find(code) if entry.published]
        issues = ", ".join(sorted({entry.issue for entry in found if entry.issue}))
        said = "; ".join(
            f"{f'{name} ' if name else ''}op. {', '.join(sorted(operations))}"
            for name, operations in places.items()
        )
        line = f"  {code}   ({said})"
        if found:
            present.append(f"{line}, issue {issues or 'non scritta'}")
        else:
            missing.append(line)
    return [
        f"DA CERCARE E INGESTIONARE: {len(missing)}",
        *missing,
        f"GIÀ NELLA CONOSCENZA: {len(present)}",
        *present,
    ]


# --- I manuali delle stampe su S3 (28-11 sera) -------------------------------------------
# Le fonti citate dalle stampe EJ200 non erano nella conoscenza: questi aiuti le cercano tra i
# file di S3 per nome e le copiano nella cartella dell'ingestion militare. A schermo solo
# forme e conteggi; i nomi dei file non si stampano mai.

# la issue in fondo al codice: al più due caratteri dopo un separatore (nelle stampe «-01»)
_ISSUE_TAIL = re.compile(r"[\s\-/.]+(?:ISS(?:UE)?\.?\s*)?[0-9A-Z]{1,2}$", re.IGNORECASE)


_KIND_PREFIX = re.compile(r"^(?:RDR|RN|EF)(?=[A-Z0-9]{6})")


def manual_files(
    name: str,
    keys: Sequence[str],
    where: Callable[[str], str] | None = None,
    *,
    without_kind: bool = False,
) -> tuple[list[str], list[str]]:
    """I file che nel percorso (`where`: di solito quello dopo il percorso di ricerca, così
    conta anche una cartella che porta il codice) hanno il codice della fonte, senza
    separatori: tutti (ogni issue) e quelli con anche la issue citata. Il codice senza issue
    toglie solo un pezzo corto dopo un separatore («EJ00010X-01» → «EJ00010X»), mai le ultime
    cifre di un codice attaccato. Con `without_kind` il codice si cerca anche senza la sigla
    davanti (RN, EF, RDR), se resta lungo almeno 6 caratteri: un file può non scriverla."""
    text = where or (lambda key: key.rsplit("/", 1)[-1])
    full = compact_code(name)
    short = compact_code(_ISSUE_TAIL.sub("", name.strip())) or full
    if without_kind:
        full, short = _KIND_PREFIX.sub("", full), _KIND_PREFIX.sub("", short)
    if len(short) < 4:
        return [], []
    files = [key for key in keys if not key.endswith("/") and short in compact_code(text(key))]
    same = [key for key in files if full in compact_code(text(key))]
    return files, same


# Il campione QA dell'ingestion militare (28-11, dal codice dell'ingestion, risposta di
# Copilot): il tipo lo decide la cartella. Gli originali stanno in `raw/RDR - <fonte>/…`,
# `raw/RN/…`, `raw/EF/…`; la run QA legge le copie in `<campione>/RDR/raw/RDR - <fonte>/…`,
# `<campione>/RN/raw/RN/…`, `<campione>/RI/raw/EF/…` (EF si chiama RI dentro l'ingestion).
# Solo PDF; al più 20 file per tipo nel campione QA.
QA_GROUPS = (("RDR", "RDR"), ("RN", "RN"), ("EF", "RI"))
QA_LIMIT = 20
_RAW = "/raw/"
# un codice nel nome del file: RN con la sigla del motore, EF con cifre, lettera e cifre
_NAME_CODE = {"RN": re.compile(r"RNEJ\d{3}"), "EF": re.compile(r"EF\d{3}[A-Z]\d{4}")}


def _type_folder(relative: str) -> str | None:
    first = relative.split("/", 1)[0].upper()
    for folder, _group in QA_GROUPS:
        if first == folder or (folder == "RDR" and first.startswith("RDR")):
            return folder
    return None


def qa_target(sample: str, key: str) -> str | None:
    """Dove va la copia di un originale nel campione QA, oppure None (fuori da `raw/`, in una
    cartella che non è di un tipo, o non è un PDF)."""
    at = key.find(_RAW)
    if at < 0 or not key.lower().endswith(".pdf"):
        return None
    relative = key[at + len(_RAW) :]
    folder = _type_folder(relative)
    if folder is None:
        return None
    group = dict(QA_GROUPS)[folder]
    return f"{sample.rstrip('/')}/{group}/raw/{relative}"


def _place(key: str, relative: str) -> str:
    """Dove sta un file, senza il suo nome: l'output dell'ingestion, il campione QA, gli
    originali in `raw`, oppure la prima cartella dopo il percorso di ricerca (in forma)."""
    if "-output/" in key:
        return "output"
    if "ingestion-v2-test-qa/" in key:
        return "campione QA"
    if _RAW in "/" + key:
        return "raw"
    first = relative.split("/", 1)[0] if "/" in relative else ""
    return f"cartella «{code_shape(first)}»" if first else "cartella di ricerca"


def place_line(files: Sequence[str], same: Sequence[str], relative: Mapping[str, str]) -> str:
    """Una riga con dove stanno i file trovati di una fonte e quelli con la issue citata."""

    def count(keys: Sequence[str]) -> str:
        where = Counter(_place(key, relative[key]) for key in keys)
        return ", ".join(f"{name} {n}" for name, n in sorted(where.items())) or "nessuno"

    return f"    dove: {count(files)} · con la stessa issue: {count(same)}"


def raw_lines(keys: Sequence[str]) -> list[str]:
    """Quanti file per tipo sotto `raw/` e, per RN ed EF, quanti hanno un codice nel nome
    (l'ingestion legge il codice dal contenuto: il nome può essere solo un titolo)."""
    counts: Counter[str] = Counter()
    named: Counter[str] = Counter()
    for key in keys:
        at = key.find(_RAW)
        # 29-11: con la ricerca in tutta la cartella anche le copie del campione QA hanno
        # «/raw/» nel percorso: si contano solo gli originali
        if at < 0 or key.endswith("/") or _place(key, "") != "raw":
            continue
        folder = _type_folder(key[at + len(_RAW) :]) or "altro"
        counts[folder] += 1
        pattern = _NAME_CODE.get(folder)
        if pattern and pattern.search(compact_code(key.rsplit("/", 1)[-1])):
            named[folder] += 1
    parts = []
    for folder in ("RDR", "RN", "EF", "altro"):
        if folder in _NAME_CODE:
            parts.append(f"{folder} {counts[folder]} (con il codice nel nome {named[folder]})")
        else:
            parts.append(f"{folder} {counts[folder]}")
    return ["File in raw per tipo: " + " · ".join(parts)]


def sample_lines(store: Any, sample: str) -> list[str]:
    """Quanti PDF per tipo ci sono già nel campione QA, contro il tetto di 20."""
    parts = []
    for _folder, group in QA_GROUPS:
        found = store.list_keys(f"{sample.rstrip('/')}/{group}/raw/")
        pdfs = sum(k.lower().endswith(".pdf") for k in found)
        over = " (oltre il tetto!)" if pdfs > QA_LIMIT else ""
        parts.append(f"{group} {pdfs}{over}")
    return [f"Campione QA (tetto {QA_LIMIT} per tipo): " + " · ".join(parts)]


def search_manuals(
    cycles: Sequence[tuple[str, Cycle | None]],
    store: Any,
    search: Sequence[str],
    sample: str | None,
    catalog: Ej200Catalog | None,
) -> list[str]:
    """Per ogni stampa e fonte: se è già nel catalogo, quanti file su S3 la contengono nel
    percorso e, con `sample` (la radice del campione QA dell'ingestion militare), quanti ne
    copia lì, ognuno nella cartella del suo tipo (`qa_target`): quelli con la stessa issue
    se ci sono, altrimenti tutti; un file già presente non si ricopia. Gli originali in
    `raw/` non si toccano mai."""
    relative: dict[str, str] = {}
    for prefix in search:
        for key in store.list_keys(prefix):
            relative.setdefault(key, key[len(prefix) :].lstrip("/"))
    keys = sorted(relative)
    lines = [f"File sotto i percorsi di ricerca: {len(keys)}", *raw_lines(keys)]
    there: set[str] = set()
    if sample is not None:
        there = set(store.list_keys(sample.rstrip("/") + "/"))
    totals: Counter[str] = Counter()
    for name, cycle in cycles:
        if cycle is None:
            lines.append(f"{name}: la stampa non si legge (vedi --diagnosi in prova-ej200)")
            continue
        lines.append(f"{name}:")
        for source in cycle.sources:
            files, same = manual_files(source.manual, keys, relative.__getitem__)
            bare = ""
            if not files:
                files, same = manual_files(
                    source.manual, keys, relative.__getitem__, without_kind=True
                )
                bare = " (cercata senza la sigla davanti)" if files else ""
            known = "-" if catalog is None else ("sì" if catalog.find(source.manual) else "no")
            line = (
                f"  fonte «{code_shape(source.manual)}»: nel catalogo {known} · su S3 "
                f"{len(files)} file{bare}, con la stessa issue {len(same)}"
            )
            totals["fonti"] += 1
            totals["trovate"] += bool(files)
            chosen = same or files
            if sample is None:
                line += f" · da copiare {len(chosen)}"
            else:
                copied = skipped = 0
                for key in chosen:
                    target = qa_target(sample, key)
                    if target is None:
                        skipped += 1
                        continue
                    if target in there:
                        continue
                    store.put_bytes(target, store.get_bytes(key))
                    there.add(target)
                    copied += 1
                totals["copiati"] += copied
                line += (
                    f" · copiati {copied}, già nel campione "
                    f"{len(chosen) - copied - skipped}, fuori dai tipi {skipped}"
                )
            lines.append(line)
            if files:
                lines.append(place_line(files, same, relative))
    lines.append(
        f"Manuali: fonti {totals['fonti']} · trovate su S3 {totals['trovate']} · non trovate "
        f"{totals['fonti'] - totals['trovate']}"
        + (f" · copiati {totals['copiati']}" if sample is not None else " · niente copiato")
    )
    if sample is not None:
        lines += sample_lines(store, sample)
    return lines


def read_cycle(pdf: Path, limits: FileLimits, parse: Callable[[Any], Cycle]) -> Cycle | None:
    """La stampa letta dal parser, oppure None (il motivo lo dice --diagnosi)."""
    from cycle_validation.ingest.pdf import read_pdf

    try:
        return parse(read_pdf(pdf, limits))
    except CycleValidationError:
        return None
