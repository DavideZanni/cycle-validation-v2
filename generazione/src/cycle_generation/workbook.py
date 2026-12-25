"""La bozza in Excel, da completare a mano: testata, ciclo, da dove viene ogni riga, documenti citati,
passi da fare e cose da guardare."""

from collections.abc import Iterable, Sequence
from io import BytesIO
from pathlib import Path

from cycle_validation.errors import IngestError
from cycle_validation.ingest.document import page_image
from openpyxl import Workbook
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE, Cell
from openpyxl.drawing.image import Image
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.properties import PageSetupProperties
from openpyxl.worksheet.worksheet import Worksheet

from cycle_generation.documents import Supplied
from cycle_generation.draft import Draft, DraftOperation
from cycle_generation.errors import GenerationError
from cycle_generation.rdr import Rdr
from cycle_generation.review import Review

Columns = Sequence[tuple[str, int]]  # titolo e larghezza

# Nell'ordine della stampa del ciclo. Quelle vuote le riempie la persona.
CYCLE: Columns = (
    ("Targa", 13),
    ("Op.", 6),
    ("Descrizione operazione", 70),
    ("SP.ORIG. / documenti", 30),
    ("Scheda", 28),
    ("DT", 6),
    ("Attrezzi", 24),
    ("Consumabili", 24),
    ("Tempi", 9),
    ("Che cosa manca", 48),
)
ORIGIN: Columns = (
    ("Op.", 6),
    ("Che cosa", 24),
    ("Da dove viene", 34),
    ("Testo della RDR", 70),
    ("Perché il DT", 36),
    ("Controllo della validazione", 56),
)
DOCUMENTS: Columns = (("Documento", 32), ("Tipo", 16), ("Chi lo cita", 40), ("Dato con la RDR", 18))
STEPS: Columns = (("N.", 5), ("Passo", 62), ("Stato", 16), ("Che cosa resta", 70))
PROCEDURE: Columns = (("Documento", 32), ("Paragrafo", 16), ("Testo", 100))
_SECTION_NAMES = {"tools": "attrezzi", "consumables": "consumabili", "procedure": "procedura"}
_DT = "SÌ"
_PICTURE_WIDTH = 700  # punti dello schermo
_ROW_HEIGHT = 20
_HEAD = PatternFill("solid", fgColor="D9E1F2")
_TO_DO = PatternFill("solid", fgColor="FFF2CC")
_BOLD = Font(name="Calibri", bold=True)
_WRAP = Alignment(wrap_text=True, vertical="top")
_THIN = Side(style="thin", color="BFBFBF")
_BOX = Border(left=_THIN, right=_THIN, top=_THIN, bottom=_THIN)


def _write(sheet: Worksheet, row: int, column: int, text: str) -> Cell:
    """Il testo così com'è: un «=» all'inizio, letto da un PDF, non diventa una formula."""
    cell = sheet.cell(row=row, column=column)
    assert isinstance(cell, Cell)
    cell.value = ILLEGAL_CHARACTERS_RE.sub("", text)
    if text:
        cell.data_type = "s"
    cell.alignment = _WRAP
    return cell


def _one_page_wide(sheet: Worksheet) -> None:
    """Se si stampa: foglio orizzontale, largo una pagina."""
    sheet.page_setup.orientation = "landscape"
    sheet.page_setup.fitToHeight = 0
    sheet.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)


def _table(sheet: Worksheet, columns: Columns, rows: Iterable[Sequence[str]]) -> None:
    for column, (title, width) in enumerate(columns, start=1):
        cell = _write(sheet, 1, column, title)
        cell.font = _BOLD
        cell.fill = _HEAD
        cell.border = _BOX
        sheet.column_dimensions[cell.column_letter].width = width
    for row, values in enumerate(rows, start=2):
        for column, text in enumerate(values, start=1):
            _write(sheet, row, column, text).border = _BOX
    sheet.freeze_panes = "A2"
    sheet.print_title_rows = "1:1"
    _one_page_wide(sheet)


def _head_sheet(sheet: Worksheet, rdr: Rdr) -> None:
    """La testata del ciclo, come nella stampa, e i dati della RDR da ricontrollare."""
    fields = rdr.fields
    number = [part.number for part in rdr.parts]
    serials = [serial for part in rdr.parts for serial in part.serials]
    names = [part.description for part in rdr.parts if part.description]
    engine = fields.get("Motore", "")
    rows: list[tuple[str, str, bool]] = [
        ("CICLO (ID di MOS)", "", True),
        ("DESCR. CICLO", f"RIPARAZIONE {' / '.join(names)}".upper() if names else "", True),
        ("RIPARAZIONE", "", True),
        ("MOTORE", engine, True),
        ("MODULO", fields.get("Modulo", ""), True),
        ("DISEGNO (P/N)", ", ".join(number), True),
        ("S/N", ", ".join(serials), True),
        ("NOTE (SD)", fields.get("Submission No.", ""), True),
        ("RDR", rdr.shown, True),
    ]
    used = ("Motore", "Modulo", "Submission No.")
    rows += [(name, value, False) for name, value in fields.items() if name not in used and value]
    title = _write(sheet, 1, 1, "BOZZA da completare e controllare prima di usarla")
    title.font = Font(name="Calibri", bold=True, size=13)
    title.alignment = Alignment(wrap_text=False)
    for row, (name, value, wanted) in enumerate(rows, start=3):
        label = _write(sheet, row, 1, name)
        label.font = _BOLD
        label.fill = _HEAD
        cell = _write(sheet, row, 2, value)
        label.border = cell.border = _BOX
        if wanted and not value:
            cell.fill = _TO_DO
    sheet.column_dimensions["A"].width = 30
    sheet.column_dimensions["B"].width = 80
    _one_page_wide(sheet)


def _cycle_sheet(sheet: Worksheet, draft: Draft) -> None:
    _table(
        sheet,
        CYCLE,
        (
            (
                "",
                operation.number,
                operation.description,
                "\n".join(operation.codes),
                operation.sheet,
                _DT if operation.dt else "",
                operation.tools,
                operation.consumables,
                "",
                "\n".join(f"- {item}" for item in operation.missing),
            )
            for operation in draft.operations
        ),
    )
    for row, operation in enumerate(draft.operations, start=2):
        if operation.missing:
            sheet.cell(row=row, column=len(CYCLE)).fill = _TO_DO
    sheet.freeze_panes = "D2"
    choice = DataValidation(type="list", formula1=f'"{_DT},NO"', allow_blank=True)
    choice.add(f"F2:F{len(draft.operations) + 50}")
    sheet.add_data_validation(choice)


def _numbers(operations: Iterable[DraftOperation]) -> str:
    return ", ".join(operation.number for operation in operations)


def _steps(draft: Draft, checked: Review) -> list[tuple[str, str, str]]:
    """Il lavoro dall'inizio alla fine, come lo fa chi scrive i cicli."""
    operations = draft.operations
    unread = [d.code for d in draft.documents if not d.given and d.where.startswith("op.")]
    to_complete = _numbers(o for o in operations if o.missing)
    with_dt = _numbers(o for o in operations if o.dt)
    kits = _numbers(o for o in operations if o.tools or o.consumables)
    sheets = _numbers(o for o in operations if any("scheda" in item for item in o.missing))
    read = f"da leggere: {', '.join(unread)}" if unread else ""
    return [
        ("Leggere la RDR", "fatto", "ricontrolla la testata"),
        (
            "Scrivere le operazioni dalla RDR e dai documenti citati",
            "da completare" if unread or to_complete else "fatto",
            "; ".join(filter(None, [read, f"operazioni: {to_complete}" if to_complete else ""])),
        ),
        ("Cercare su MOS un ciclo simile", "a mano", ""),
        ("Generare l'ID su MOS", "a mano", "EJ…, riferito al pezzo, con la riparazione in fondo"),
        (
            "Attrezzi e consumabili",
            "da controllare" if kits else "a mano",
            f"presi dai documenti: {kits}" if kits else "",
        ),
        ("Dettagli tecnici (DT) con le immagini", "a mano", f"operazioni: {with_dt}"),
        (
            "Schede di processo, o richiesta a processi speciali",
            "da completare" if sheets else "da controllare",
            f"operazioni: {sheets}" if sheets else "",
        ),
        ("Targhe delle macchine", "a mano", "la RDR non le dice"),
        ("Verifica", "da completare", "; ".join(checked.problems)),
        ("Firma del ciclo", "a mano", ""),
        ("Tempi, revisione e rilascio", "a mano", ""),
    ]


def _pictures_sheet(sheet: Worksheet, rdr: Rdr) -> None:
    """Le pagine della RDR con le foto, una sotto l'altra: servono a chi fa il DT."""
    row = 1
    for number in rdr.pictures:
        _write(sheet, row, 1, f"RDR, pagina {number}").font = _BOLD
        try:
            data, _ = page_image(rdr.data, "rdr", number - 1)
        except IngestError:
            _write(sheet, row + 1, 1, "La pagina non si può mostrare: guardala sul PDF.")
            row += 3
            continue
        image = Image(BytesIO(data))
        image.width, image.height = _PICTURE_WIDTH, image.height * _PICTURE_WIDTH // image.width
        sheet.add_image(image, f"A{row + 1}")
        row += image.height // _ROW_HEIGHT + 3
    sheet.column_dimensions["A"].width = 110


def write_workbook(
    draft: Draft, rdr: Rdr, checked: Review, path: Path, documents: tuple[Supplied, ...] = ()
) -> None:
    """Scrive l'Excel. Non sostituisce mai un file che c'è già: può essere stato completato a mano."""
    book = Workbook()
    head = book.active
    assert isinstance(head, Worksheet)
    head.title = "Testata"
    _head_sheet(head, rdr)
    cycle = book.create_sheet("Ciclo")
    _cycle_sheet(cycle, draft)
    _table(
        book.create_sheet("Da dove viene"),
        ORIGIN,
        (
            (o.number, o.title, o.origin, o.quote, "\n".join(o.dt), checked.operations[o.number])
            for o in draft.operations
        ),
    )
    _table(
        book.create_sheet("Documenti"),
        DOCUMENTS,
        ((d.code, d.kind, d.where, "sì" if d.given else "no") for d in draft.documents),
    )
    if documents:
        _table(
            book.create_sheet("Dai documenti"),
            PROCEDURE,
            (
                (document.code, _SECTION_NAMES[name], line)
                for document in documents
                for name, lines in document.sections.items()
                for line in lines
            ),
        )
    if rdr.pictures:
        _pictures_sheet(book.create_sheet("Foto per il DT"), rdr)
    _table(
        book.create_sheet("Passi"),
        STEPS,
        ((str(n), *step) for n, step in enumerate(_steps(draft, checked), start=1)),
    )
    notes = [
        *draft.notes,
        f"RDR citata, controllo della validazione: {checked.source}",
        *(f"Validazione: {problem}" for problem in checked.problems),
    ]
    _table(book.create_sheet("Da guardare"), (("Da guardare", 120),), ((note,) for note in notes))
    book.active = book.index(cycle)
    content = BytesIO()
    book.save(content)
    _write_new(path, content.getvalue())


def _write_new(path: Path, content: bytes) -> None:
    """Scrive un file nuovo, tutto o niente: se il disco dice di no non ne resta mezzo."""
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.parent.name == "runs":
            # le bozze restano fuori da git anche su un ramo senza il `.gitignore` di questo progetto
            (path.parent / ".gitignore").write_text("*\n", "utf-8")
        try:
            file = path.open("xb")
        except FileExistsError as error:
            raise GenerationError(
                f"{path} c'è già e non si tocca: scegli un altro nome con --uscita."
            ) from error
        try:
            with file:
                file.write(content)
        except OSError:
            path.unlink(missing_ok=True)
            raise
    except OSError as error:
        raise GenerationError(
            f"{path} non si può scrivere ({error.strerror}): controlla la cartella e lo spazio, o "
            "scegli un altro posto con --uscita."
        ) from error
