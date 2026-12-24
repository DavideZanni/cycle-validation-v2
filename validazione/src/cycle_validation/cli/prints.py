"""Comandi per guardare le stampe senza modello: `leggi` (cosa legge il parser), `confronta`
(dove due stampe dello stesso ciclo sono diverse) e `manuali` (quali manuali servono ai cicli e
quali mancano nella conoscenza). A schermo i codici sono mascherati."""

import difflib
import json
import os
import re
from itertools import zip_longest
from pathlib import Path
from typing import Annotated

import typer

from cycle_validation.checks.base import CheckContext
from cycle_validation.checks.languages import language_parts, number_mismatches
from cycle_validation.checks.operation import plan_operation_checks
from cycle_validation.cli.common import (
    app,
    fail,
    pdfs_in,
    read_print_cycles,
)
from cycle_validation.config import ProfileConfig, Settings, load_profile, load_settings
from cycle_validation.domain.cycle import Cycle, Operation
from cycle_validation.errors import CycleValidationError
from cycle_validation.extract.pvrm320 import parse_pvrm320
from cycle_validation.extract.pvrm320_report import footer_oems, page_structure
from cycle_validation.ingest.pdf import PdfDocument, read_pdf
from cycle_validation.kb.local import load_local_knowledge
from cycle_validation.kb.port import KnowledgeBase, TaskLocation
from cycle_validation.report.manuals import (
    CycleSeen,
    count_text,
    explain_missing,
    file_lines,
    from_report,
    match_files,
    needed_manuals,
    parse_errors,
    screen_lines,
)
from cycle_validation.resolve.civil import (
    context_locations,
    resolve_operation,
    spm_family_lines,
)
from cycle_validation.resolve.dr import SERIAL_IN_TEXT, serials_in_text
from cycle_validation.services.machines import StaticMachineRegistry
from cycle_validation.text import normalize_code

# Caso DR scritto nel testo della stampa: "D.R. CASE #<numero>". Il serial number
# ("APPLY ON S/N XXXX0000") si cerca con `SERIAL_IN_TEXT`, lo stesso della validazione.
_DR_CASE = re.compile(r"D\.\s*R\.\s*CASE\s*#?\s*(\d{6,})", re.IGNORECASE)

_CODE_TOKEN = re.compile(r"\S*\d\S*")


def _masked_quotes(text: str) -> str:
    """Un messaggio del programma: si mascherano solo i pezzi di documento tra « »."""
    return re.sub(r"«([^»]*)»", lambda m: f"«{_masked(m[1])}»", text)


def _masked(text: str) -> str:
    """Le parole con almeno una cifra diventano forme: «AB12-3C» → «AA99-9A». Le altre restano."""

    def shape(match: re.Match[str]) -> str:
        return re.sub(r"\d", "9", re.sub(r"[A-Za-z]", "A", match.group()))

    return _CODE_TOKEN.sub(shape, text)


# Codice ATA scritto nella descrizione, con la parola prima (TASK, SUBTASK, il manuale...).
_ATA_REFERENCE = re.compile(
    r"(?:(?P<word>[A-Za-z][\w.]*)\s+)?(?P<code>\d{2}-\d{2}-\d{2}(?:(?:[-/]\d{3})+|\s*,?\s*[A-Z]+\s+\d{3})?)(?![\dA-Za-z])"
)


def _reference_shape(match: re.Match[str]) -> str:
    """Parola e codice: la sezione si vede, il resto del codice e la parola diventano forme."""
    code = match["code"]
    shown = code[:8] + _masked(code[8:]) if len(code) > 8 else code
    return f"{_masked(match['word'])} {shown}" if match["word"] else shown


def _parsed(pdf: PdfDocument) -> Cycle | None:
    """Il ciclo letto dal parser di layout; se non si legge lo stampa e restituisce None."""
    try:
        return parse_pvrm320(pdf)
    except CycleValidationError as error:
        typer.echo(f"  non letto dal parser: {_masked_quotes(str(error))}")
        return None


def _print_brief(pdf: PdfDocument, reordered: list[str]) -> None:
    """`leggi --breve`: una riga con operazioni, parser e pagine rimesse in ordine."""
    try:
        parsed = parse_pvrm320(pdf)
        state = f"operazioni: {len(parsed.operations)} · parser: letto"
    except CycleValidationError as error:
        state = f"parser: NON LETTO ({_masked_quotes(str(error))})"
    typer.echo(f"  {state} · pagine rimesse in ordine: {', '.join(reordered) or 'nessuna'}")


def _print_structure(pdf: PdfDocument, number: int) -> None:
    """`leggi --struttura`: come il parser vede ogni riga della pagina, senza il testo."""
    if not 1 <= number <= len(pdf.pages):
        typer.echo(f"  pagina {number} non c'è (pagine: {len(pdf.pages)})")
        return
    page = pdf.pages[number - 1]
    if page.reordered:
        typer.echo("  (righe rimesse nell'ordine della pagina: stampa modificata a mano)")
    for row, shape in enumerate(page_structure(page.text), 1):
        # solo la parola tra « » viene dal documento: si maschera quella
        typer.echo(f"  {row:3} | {_masked_quotes(shape)}")
    try:
        parse_pvrm320(pdf)
        typer.echo("  parser: letto")
    except CycleValidationError as error:
        typer.echo(f"  parser: {_masked_quotes(str(error))}")


def _print_search(pdf: PdfDocument, text: str) -> None:
    """`leggi --cerca`: le righe con il testo e i serial number, tutto mascherato, per capire
    cosa c'è nella stampa senza far vedere codici veri nelle foto."""
    for page in pdf.pages:
        for line in page.text.splitlines():
            if text.casefold() in line.casefold():
                typer.echo(f"  p.{page.number} | {_masked(line.strip())}")
    serials = [_masked(serial) for serial in serials_in_text(pdf.text)]
    typer.echo(f"  serial number trovati: {len(serials)} ({', '.join(serials) or '-'})")


def _print_languages(pdf: PdfDocument) -> None:
    """`leggi --lingue`: le operazioni con numeri diversi tra italiano e inglese."""
    cycle = _parsed(pdf)
    if cycle is None:
        return
    both = [op for op in cycle.operations if language_parts(op.operation_description)]
    for op in both:
        if pairs := number_mismatches(op.operation_description):
            shown = ", ".join(f"{a} → {b}" for a, b in pairs)
            typer.echo(f"  op {op.operation_number}: italiano → inglese {shown}")
    typer.echo(f"  operazioni con le due lingue: {len(both)} su {len(cycle.operations)}")


def _print_sources(pdf: PdfDocument) -> None:
    """`leggi --fonti`: fonti e riparazioni, i manuali come M1, M2, ..., senza i loro codici."""
    cycle = _parsed(pdf)
    if cycle is None:
        return
    names = list(dict.fromkeys(source.manual for source in cycle.sources))
    for source in cycle.sources:
        typer.echo(
            f"  fonte M{names.index(source.manual) + 1} · task {source.task or '-'} · "
            f"rc {source.repair_code or '-'}"
        )
    repairs = sorted({op.repair_code or "-" for op in cycle.operations})
    typer.echo(f"  rc delle operazioni: {' '.join(repairs)}")
    oems = [_masked(oem) for oem in footer_oems(pdf)]
    typer.echo(f"  OEM nel piè di pagina (forma): {', '.join(oems) or 'nessuno'}")
    for op in cycle.operations:
        cited = {normalize_code(code) for code in op.task_codes}
        others = [
            _reference_shape(match)
            for match in _ATA_REFERENCE.finditer(op.operation_description)
            if normalize_code(match["code"].replace(",", " ")) not in cited
        ]
        if others:
            typer.echo(
                f"  op {op.operation_number} · rc {op.repair_code or '-'} · task "
                f"{', '.join(op.task_codes) or '-'} · altri codici nel testo: "
                f"{'; '.join(dict.fromkeys(others))}"
            )


def _text_part(location: TaskLocation) -> str:
    kind = location.document.kind or "documento"
    family = spm_family_lines(location)
    whole = f" (famiglia {family})" if family is not None else ""
    return f"{kind} {location.n_lines} righe{whole}"


def _print_texts(
    pdf: PdfDocument, kb: KnowledgeBase, profile: ProfileConfig, settings: Settings
) -> None:
    """`leggi --testi`: per ogni operazione quante righe di quali documenti riceve il modello,
    quante ne ha la famiglia SPM intera (MG117) e se il testo sta nel messaggio. Senza codici."""
    cycle = _parsed(pdf)
    if cycle is None:
        return
    ctx = CheckContext(cycle, kb, StaticMachineRegistry([]), profile)
    jobs, immediate = plan_operation_checks(ctx, settings.agent, "")
    lines: dict[int, str] = {}
    for job in jobs:
        total = sum(item.n_lines for item in job.locations)
        mode = "sì" if not job.request.use_tools else "no, cerca con Grep e Read"
        parts = " · ".join(_text_part(item) for item in job.locations)
        lines[job.index] = (
            f"  op {job.operation.operation_number} · {parts} · in linea: {mode} "
            f"({total} su {settings.agent.inline_max_lines})"
        )
    for result in immediate:
        index = result.target.index
        if index is not None and index not in lines:
            number = cycle.operations[index].operation_number
            lines[index] = f"  op {number} · senza modello: {result.reason.value}"
    for index in sorted(lines):
        typer.echo(lines[index])


def _link(location: TaskLocation, out: Path) -> str:
    """Un link che VS Code apre alla riga giusta (Ctrl+clic nel file .md)."""
    try:
        target = Path(os.path.relpath(location.document.path, out.parent)).as_posix()
    except ValueError:  # su Windows, un altro disco
        target = location.document.path.as_posix()
    return f"<{target}#L{location.line_start}>"


def _analysis_locations(
    cycle: Cycle, index: int, jobs: dict[int, tuple[TaskLocation, ...]], kb: KnowledgeBase
) -> tuple[TaskLocation, ...]:
    """I testi da aprire per un'operazione: quelli dati al modello, oppure quelli che il
    codice trova anche se il modello non è chiamato."""
    if index in jobs:
        return jobs[index]
    try:
        return context_locations(cycle, cycle.operations[index], kb, families=False)
    except CycleValidationError:
        return ()


def _write_analysis(
    pdf: PdfDocument,
    kb: KnowledgeBase,
    profile: ProfileConfig,
    settings: Settings,
    out: Path,
) -> None:
    """`leggi --testi <conoscenza> --analisi <file>`: scrive sul PC un foglio per controllare il
    ciclo a mano. Per ogni operazione: descrizione, targa, task, scheda e i testi dei manuali
    da aprire, con il link alla riga. Ha i codici veri: va solo in `runs/`, mai in git. A
    schermo solo quante operazioni e dove sta il file."""
    cycle = _parsed(pdf)
    if cycle is None:
        return
    ctx = CheckContext(cycle, kb, StaticMachineRegistry([]), profile)
    planned, immediate = plan_operation_checks(ctx, settings.agent, "")
    jobs = {job.index: job.locations for job in planned}
    why = {
        result.target.index: f"senza modello ({result.reason.value}): {result.rationale}"
        for result in immediate
        if result.target.index is not None
    }
    lines = _analysis_header(pdf, cycle)
    for index, op in enumerate(cycle.operations):
        lines += _analysis_operation(cycle, op, kb)
        lines += [
            f"- La v2: {why.get(index, 'confronta con il modello i testi qui sotto')}",
            "- Testi da aprire:",
        ]
        locations = _analysis_locations(cycle, index, jobs, kb)
        for location in locations:
            document = location.document
            lines.append(
                f"  - [{document.code or document.key} · {document.kind or 'documento'} · "
                f"task {location.task} · righe {location.line_start}-{location.line_end}]"
                f"({_link(location, out)}) · file {document.path.name}"
            )
        if not locations:
            lines.append("  - nessuno trovato dal programma: cerca i codici con Ctrl+Shift+F")
        lines.append("- Errore trovato (sì / no, cosa): ")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    typer.echo(f"  {len(cycle.operations)} operazioni · foglio scritto in {out}")


def _analysis_header(pdf: PdfDocument, cycle: Cycle) -> list[str]:
    names = list(dict.fromkeys(source.manual for source in cycle.sources))
    return [
        f"# Analisi a mano: {pdf.name}",
        "",
        "Ctrl+clic su un link apre il manuale alla riga giusta. Se non si apre: Ctrl+P, "
        "scrivi il nome del file, poi Ctrl+G e il numero della riga.",
        "",
        "## Fonti (manuali citati dalla stampa)",
        "",
        *(
            f"- M{names.index(source.manual) + 1}: {source.manual} · task "
            f"{source.task or '-'} · riparazione {source.repair_code or '-'}"
            for source in cycle.sources
        ),
    ]


def _analysis_operation(cycle: Cycle, op: Operation, kb: KnowledgeBase) -> list[str]:
    """Un'operazione nel foglio: che cosa dice la stampa e che cosa ne sa la conoscenza."""
    lines = [
        "",
        f"## Operazione {op.operation_number}" + (" (riga NOTE)" if op.note_row else ""),
        "",
        f"- Pagina della stampa: {op.page or '-'}",
        f"- Descrizione: {op.operation_description or '-'}",
        f"- Targa: {op.machine_tag or '-'}",
        f"- Task citati: {', '.join(op.task_codes) or '-'}",
    ]
    if missing := resolve_operation(cycle, op, kb).missing:
        lines.append(
            f"- Task NON trovati nei manuali: {', '.join(missing)} (cercali con "
            "Ctrl+Shift+F nella cartella documents)"
        )
    tag = kb.find_machine_tag(op.machine_tag) if op.machine_tag else None
    lines.append(
        f"  - targa nella conoscenza: {'sì' if tag else 'no'}"
        + (f" · funzione: {tag.function}" if tag and tag.function else "")
    )
    sheet = op.process_sheet.code if op.process_sheet is not None else "-"
    entry = kb.find_process_sheet(sheet) if op.process_sheet is not None else None
    known = (
        f" · trattamento: {entry.treatment or '-'} · motori: "
        f"{', '.join(entry.engine_families) or '-'}"
        if entry
        else ""
    )
    return [
        *lines,
        f"- Scheda: {sheet} · SP.ORIG: {op.original_task or '-'}",
        f"  - scheda nella conoscenza: {'sì' if entry else 'no'}{known}",
        f"- Riparazione: {op.repair_code or '-'}",
    ]


def _print_cycle(pdf: PdfDocument, page: int | None) -> None:
    """`leggi` senza modi: la pagina chiesta, caso DR e serial, riparazione, fonti e task."""
    if page is not None and 1 <= page <= len(pdf.pages):
        for number, line in enumerate(pdf.pages[page - 1].text.splitlines(), 1):
            typer.echo(f"  {number:3} | {line}")
    # caso DR e serial number si cercano nel testo, anche se il parser non lo legge
    cases = list(dict.fromkeys(_DR_CASE.findall(pdf.text)))
    serials = list(dict.fromkeys(SERIAL_IN_TEXT.findall(pdf.text)))
    if cases or serials:
        typer.echo(f"  dr: caso {', '.join(cases) or '-'} · S/N {', '.join(serials) or '-'}")
    cycle = _parsed(pdf)
    if cycle is None:
        return
    sources = ", ".join(
        source.manual + (f" {source.task}" if source.task else "") for source in cycle.sources
    )
    tasks = list(dict.fromkeys(code for op in cycle.operations for code in op.task_codes))
    typer.echo(
        f"  riparazione: {cycle.repair_code or '-'} · fonti: {sources or '-'} · "
        f"operazioni: {len(cycle.operations)}"
    )
    typer.echo(f"  task: {', '.join(tasks) or '-'}")


@app.command("leggi")
def read_cycles(
    pdfs: Annotated[list[Path], typer.Argument(help="PDF dei cicli.")],
    profile: Annotated[str, typer.Option(help="mos | dr | ej200")] = "mos",
    config: Annotated[Path | None, typer.Option(help="settings.yaml.")] = None,
    pagina: Annotated[
        int | None, typer.Option(help="Stampa anche il testo di questa pagina, riga per riga.")
    ] = None,
    cerca: Annotated[
        str | None,
        typer.Option(
            help="Stampa solo le righe che contengono questo testo, con i codici mascherati "
            "(lettere → A, cifre → 9), e i serial number trovati, mascherati."
        ),
    ] = None,
    breve: Annotated[
        bool,
        typer.Option(help="Una riga per stampa: operazioni, pagine rimesse in ordine, parser."),
    ] = False,
    senza_riordino: Annotated[
        bool,
        typer.Option(
            help="Legge il testo nell'ordine del PDF, senza rimettere in ordine le righe."
        ),
    ] = False,
    struttura: Annotated[
        int | None,
        typer.Option(
            help="Stampa come il parser vede ogni riga di questa pagina (tipo di riga, numero "
            "di operazione, prima parola), senza il testo: per capire un errore di layout."
        ),
    ] = None,
    lingue: Annotated[
        bool,
        typer.Option(
            help="Stampa le operazioni in cui la descrizione italiana e quella inglese hanno "
            "numeri diversi (solo i numeri), e quante operazioni hanno le due lingue."
        ),
    ] = False,
    fonti: Annotated[
        bool,
        typer.Option(
            help="Stampa le fonti (task e riparazione, il manuale come M1, M2, ...) e le "
            "riparazioni delle operazioni, senza codici di manuali."
        ),
    ] = False,
    testi: Annotated[
        Path | None,
        typer.Option(
            help="Cartella della conoscenza: stampa per ogni operazione quante righe di quali "
            "documenti riceve il modello, quante ne ha la famiglia SPM intera e se il testo "
            "sta nel messaggio (MG117). Senza modello, senza codici."
        ),
    ] = None,
    analisi: Annotated[
        Path | None,
        typer.Option(
            help="Con --testi: scrive in questo file (in runs/, ha i codici veri) il foglio "
            "per controllare il ciclo a mano: per ogni operazione i manuali da aprire, con il "
            "link alla riga. A schermo solo dove sta il file."
        ),
    ] = None,
) -> None:
    """Legge i cicli con il parser di layout, senza modello né conoscenza (zero token), e
    stampa riparazione, fonti e task citati: serve a scegliere quali cicli provare. Con
    `--pagina` stampa il testo di quella pagina com'è letto dal PDF, per capire un errore."""
    try:
        settings = load_settings(config)
        profile_config = load_profile(profile, settings.paths.profiles_dir)
        limits = profile_config.file_limits
        knowledge = load_local_knowledge(testi) if testi is not None else None
    except CycleValidationError as error:
        raise fail(error) from error
    if analisi is not None and knowledge is None:
        raise typer.BadParameter("--analisi serve insieme a --testi <cartella della conoscenza>")
    for path in pdfs:
        typer.echo(path.name)
        try:
            pdf = read_pdf(path, limits, reorder=not senza_riordino)
        except CycleValidationError as error:
            typer.echo(f"  non letto: {_masked_quotes(str(error))}")
            continue
        reordered = [str(page.number) for page in pdf.pages if page.reordered]
        if breve:
            _print_brief(pdf, reordered)
            continue
        if reordered:
            typer.echo(f"  pagine rimesse nell'ordine della pagina: {', '.join(reordered)}")
        if struttura is not None:
            _print_structure(pdf, struttura)
        elif cerca:
            _print_search(pdf, cerca)
        elif lingue:
            _print_languages(pdf)
        elif fonti:
            _print_sources(pdf)
        elif knowledge is not None and analisi is not None:
            out = analisi if len(pdfs) == 1 else analisi.with_name(f"{path.stem}-{analisi.name}")
            _write_analysis(pdf, knowledge, profile_config, settings, out)
        elif knowledge is not None:
            _print_texts(pdf, knowledge, profile_config, settings)
        else:
            _print_cycle(pdf, pagina)


@app.command("leggi-dt")
def read_sheets(
    cartellini: Annotated[
        list[Path],
        typer.Argument(help="PDF dei cartellini operativi (DT), o la cartella che li contiene."),
    ],
    struttura: Annotated[
        int | None,
        typer.Option(
            help="Stampa come il parser vede ogni riga di questa pagina (quali codici ci "
            "sono: [RN] [PN] [DM] [METODO] ...), senza il testo."
        ),
    ] = None,
) -> None:
    """Legge i cartellini operativi (DT) come la validazione del lavaggio, senza conoscenza né
    modello: numero dell'operazione e, per riga, quanti RN e P/N, data module e metodo. Senza
    codici né nomi di file: si può mandare in foto."""
    from cycle_validation.extract.technical_sheet import (
        describe_sheet,
        line_shape,
        parse_technical_sheet,
        sheet_files,
    )
    from cycle_validation.pipeline import SHEET_LIMITS

    files = sheet_files(cartellini)
    if not files:
        typer.echo("Nella cartella non c'è nessun PDF.")
    for position, path in enumerate(files, 1):
        typer.echo(f"Cartellino {position} di {len(files)}")
        try:
            pdf = read_pdf(path, SHEET_LIMITS)
        except CycleValidationError as error:
            typer.echo(f"  non letto ({type(error).__name__})")
            continue
        if struttura is not None:
            page = next((p for p in pdf.pages if p.number == struttura), None)
            if page is None:
                typer.echo(f"  la pagina {struttura} non c'è (pagine {len(pdf.pages)})")
                continue
            for number, line in enumerate(page.text.splitlines(), 1):
                typer.echo(f"  {number:3d} {line_shape(line)}")
            continue
        for line in describe_sheet(parse_technical_sheet(pdf)):
            typer.echo(line)


def _changed(first: str, second: str, quote: str = "") -> str:
    """Due valori diversi, con i codici mascherati. Se la forma mascherata è la stessa lo dice:
    vuol dire che cambia solo qualche lettera o cifra di un codice."""
    a, b = _masked(first) or "-", _masked(second) or "-"
    if quote:
        a, b = f"«{a}»", f"«{b}»"
    same_shape = " (stessa forma: cambia qualche lettera o cifra)" if a == b else ""
    return f"{a} → {b}{same_shape}"


def _word_changes(first: str, second: str, limit: int = 5) -> list[str]:
    """I pezzi di testo che cambiano tra due descrizioni, mascherati e corti: dicono dove è la
    differenza senza stampare la descrizione."""
    words_a, words_b = first.split(), second.split()
    matcher = difflib.SequenceMatcher(a=words_a, b=words_b, autojunk=False)
    changes = [
        _changed(" ".join(words_a[i1:i2]), " ".join(words_b[j1:j2]), quote="«")
        for tag, i1, i2, j1, j2 in matcher.get_opcodes()
        if tag != "equal"
    ]
    extra = len(changes) - limit
    return changes[:limit] + ([f"... e altre {extra}"] if extra > 0 else [])


def _cycle_differences(first: Cycle, second: Cycle) -> list[str]:
    """Le differenze tra due letture dello stesso ciclo: testata, fonti, operazioni; una riga
    per campo, più una per ogni pezzo di descrizione che cambia. Codici mascherati."""
    header = ("cycle_code", "cycle_description", "engine_model", "operation_type", "repair_code")
    lines = [f"  ciclo, {name}: {change}" for name, change in _field_changes(first, second, header)]
    fields = ("manual", "task", "repair_code", "issue")
    for index, (a, b) in enumerate(zip_longest(first.sources, second.sources), 1):
        label = f"  fonte {index}"
        if a is None or b is None:
            lines.append(f"{label}: c'è solo nel {'secondo' if a is None else 'primo'}")
            continue
        lines += [f"{label}, {name}: {change}" for name, change in _field_changes(a, b, fields)]
    ops_a = {op.operation_number: op for op in first.operations}
    ops_b = {op.operation_number: op for op in second.operations}
    for number in dict.fromkeys([*ops_a, *ops_b]):
        a_op, b_op = ops_a.get(number), ops_b.get(number)
        if a_op is None or b_op is None:
            where = "secondo" if a_op is None else "primo"
            lines.append(f"  op {number}: c'è solo nel {where}")
            continue
        lines += _operation_differences(f"  op {number}", a_op, b_op)
    return lines


def _field_changes(a: object, b: object, names: tuple[str, ...]) -> list[tuple[str, str]]:
    """I campi diversi, con il cambio scritto da `_changed`."""
    pairs = [(name, getattr(a, name) or "", getattr(b, name) or "") for name in names]
    return [(name, _changed(old, new)) for name, old, new in pairs if old != new]


def _operation_differences(label: str, a: Operation, b: Operation) -> list[str]:
    lines: list[str] = []
    if a.operation_description != b.operation_description:
        lines.append(f"{label}, descrizione:")
        changes = _word_changes(a.operation_description, b.operation_description)
        lines += [f"      {item}" for item in changes]

    def cells(op: Operation) -> dict[str, str]:
        return {
            "task code": ", ".join(op.task_codes),
            "targa": op.machine_tag or "",
            "scheda": op.process_sheet.code if op.process_sheet else "",
            "riparazione": op.repair_code or "",
        }

    other = cells(b)
    return lines + [
        f"{label}, {name}: {_changed(value, other[name])}"
        for name, value in cells(a).items()
        if value != other[name]
    ]


@app.command("confronta")
def compare_cycles(
    primo: Annotated[Path, typer.Argument(help="PDF del ciclo giusto.")],
    secondo: Annotated[Path, typer.Argument(help="PDF dello stesso ciclo con errori.")],
    profile: Annotated[str, typer.Option(help="mos | dr | ej200")] = "mos",
    config: Annotated[Path | None, typer.Option(help="settings.yaml.")] = None,
    primo_senza_riordino: Annotated[
        bool,
        typer.Option(
            help="Legge la prima stampa senza rimettere in ordine le righe: con la stessa stampa "
            "due volte mostra cosa cambia il riordino."
        ),
    ] = False,
) -> None:
    """Confronta due stampe dello stesso ciclo (la giusta e quella «con errori») con il parser
    di layout, senza modello (zero token): dice in quali operazioni e in quali campi sono
    diverse. I codici escono mascherati (lettere → A, cifre → 9), così si possono mandare foto
    senza codici veri; delle descrizioni stampa solo i pezzi che cambiano."""
    try:
        settings = load_settings(config)
        limits = load_profile(profile, settings.paths.profiles_dir).file_limits
    except CycleValidationError as error:
        raise fail(error) from error
    cycles: list[Cycle] = []
    readings = (
        (
            "primo (senza riordino)" if primo_senza_riordino else "primo (giusto)",
            primo,
            not primo_senza_riordino,
        ),
        (
            "secondo (con riordino)" if primo_senza_riordino else "secondo (con errori)",
            secondo,
            True,
        ),
    )
    for which, path, reorder in readings:
        try:
            cycles.append(parse_pvrm320(read_pdf(path, limits, reorder=reorder)))
        except CycleValidationError as error:
            typer.echo(f"il {which} non è letto dal parser: {_masked_quotes(str(error))}")
    if len(cycles) < 2:
        return
    lines = _cycle_differences(*cycles)
    typer.echo(
        f"operazioni: {len(cycles[0].operations)} e {len(cycles[1].operations)} · "
        f"differenze: {len(lines) - sum(line.startswith('      ') for line in lines)}"
    )
    for line in lines:
        typer.echo(line)


@app.command("manuali")
def list_manuals(
    percorsi: Annotated[
        list[Path],
        typer.Argument(
            help="Stampe dei cicli (PDF), cartelle con stampe, o cartelle di prove già fatte "
            "(con report.json)."
        ),
    ],
    errori: Annotated[
        list[str] | None,
        typer.Option(help="Operazioni con un errore noto: impronta=op,op (si può ripetere)."),
    ] = None,
    conoscenza: Annotated[
        Path | None,
        typer.Option(help="Versione della conoscenza (cartella) con cui confrontare i manuali."),
    ] = None,
    out: Annotated[Path, typer.Option(help="File con i codici veri (resta sul PC).")] = Path(
        "runs/manuali-da-ingestionare.txt"
    ),
    config: Annotated[Path | None, typer.Option(help="settings.yaml.")] = None,
) -> None:
    """I manuali da mettere nella conoscenza per i cicli di prova (zero token). Le stampe si
    leggono con il parser; con `--conoscenza` dice quali manuali e task mancano. Sullo schermo
    M1, M2, ... e le impronte dei cicli; i codici veri, i capitoli e i task nel file `--out`."""
    try:
        errors = parse_errors(errori or [])
        settings = load_settings(config)
        load_profile("mos", settings.paths.profiles_dir)
        kb = load_local_knowledge(conoscenza) if conoscenza else None
    except CycleValidationError as error:
        raise fail(error) from error
    cycles: dict[str, CycleSeen] = {}
    names: dict[str, list[str]] = {}
    pdfs: list[Path] = []
    hash_of: dict[str, str] = {}
    for path in percorsi:
        if path.is_dir() and (path / "report.json").is_file():
            try:
                report = json.loads((path / "report.json").read_text(encoding="utf-8"))
                cycles[path.name] = from_report(path.name, report)
            except (OSError, ValueError) as error:
                typer.echo(f"{path.name}: report.json non letto ({type(error).__name__}).")
        elif path.is_dir():
            pdfs.extend(pdfs_in(path))
        elif path.suffix.lower() == ".pdf":
            pdfs.append(path)
    unread = read_print_cycles(pdfs, settings, cycles, names, hash_of)
    if not cycles:
        raise fail(CycleValidationError("Nessun ciclo letto: niente da elencare."))
    result = needed_manuals(list(cycles.values()), errors, kb)
    if kb is not None:
        explain_missing(result, kb)
    # i PDF che non sono cicli possono essere i file dei manuali: si collegano alla lista
    cycle_files = {str(path) for path in pdfs if hash_of.get(str(path)) in cycles}
    match_files(result, [str(path) for path in pdfs if str(path) not in cycle_files])
    out.parent.mkdir(parents=True, exist_ok=True)
    read = {name: files for name, files in names.items() if name in cycles}
    out.write_text("\n".join(file_lines(result, read)) + "\n", encoding="utf-8")
    if pdfs:
        typer.echo(
            f"Stampe: {len(pdfs)} file, {len(names)} diverse; cicli letti: "
            f"{len(cycles)}; non lette (non sono cicli PVRM320 o troppo grandi): {unread}."
        )
    typer.echo(
        count_text(result)
        + ("" if kb else " (senza --conoscenza: stato dai report, se ci sono)")
        + "."
    )
    for line in screen_lines(result):
        typer.echo(line)
    for line in result.unmatched:
        typer.echo(f"senza manuale: {line}")
    typer.echo(f"Codici veri, capitoli e task: {out}")
