"""Comandi per guardare le stampe senza modello: `leggi` (cosa legge il parser), `confronta`
(dove due stampe dello stesso ciclo sono diverse) e `manuali` (quali manuali servono ai cicli e
quali mancano nella conoscenza). A schermo i codici sono mascherati."""

import difflib
import json
import re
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
from cycle_validation.domain.cycle import Cycle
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
from cycle_validation.resolve.civil import spm_family_lines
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
        elif knowledge is not None:
            _print_texts(pdf, knowledge, profile_config, settings)
        else:
            _print_cycle(pdf, pagina)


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
    lines: list[str] = []
    for name in (
        "cycle_code",
        "cycle_description",
        "engine_model",
        "operation_type",
        "repair_code",
    ):
        a, b = getattr(first, name) or "", getattr(second, name) or ""
        if a != b:
            lines.append(f"  ciclo, {name}: {_changed(a, b)}")
    for index in range(max(len(first.sources), len(second.sources))):
        a = first.sources[index] if index < len(first.sources) else None
        b = second.sources[index] if index < len(second.sources) else None
        label = f"  fonte {index + 1}"
        if a is None or b is None:
            lines.append(f"{label}: c'è solo nel {'secondo' if a is None else 'primo'}")
            continue
        for name in ("manual", "task", "repair_code", "issue"):
            value_a, value_b = getattr(a, name) or "", getattr(b, name) or ""
            if value_a != value_b:
                lines.append(f"{label}, {name}: {_changed(value_a, value_b)}")
    ops_a = {op.operation_number: op for op in first.operations}
    ops_b = {op.operation_number: op for op in second.operations}
    for number in dict.fromkeys([*ops_a, *ops_b]):
        a_op, b_op = ops_a.get(number), ops_b.get(number)
        label = f"  op {number}"
        if a_op is None or b_op is None:
            lines.append(f"{label}: c'è solo nel {'secondo' if a_op is None else 'primo'}")
            continue
        if a_op.operation_description != b_op.operation_description:
            lines.append(f"{label}, descrizione:")
            lines += [
                f"      {item}"
                for item in _word_changes(a_op.operation_description, b_op.operation_description)
            ]
        pairs = {
            "task code": (", ".join(a_op.task_codes), ", ".join(b_op.task_codes)),
            "targa": (a_op.machine_tag or "", b_op.machine_tag or ""),
            "scheda": (
                a_op.process_sheet.code if a_op.process_sheet else "",
                b_op.process_sheet.code if b_op.process_sheet else "",
            ),
            "riparazione": (a_op.repair_code or "", b_op.repair_code or ""),
        }
        for name, (value_a, value_b) in pairs.items():
            if value_a != value_b:
                lines.append(f"{label}, {name}: {_changed(value_a, value_b)}")
    return lines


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
