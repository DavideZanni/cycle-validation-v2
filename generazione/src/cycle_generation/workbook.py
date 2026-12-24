"""La bozza in Excel: il foglio «Ciclo», da completare, e il foglio «Da guardare»."""

from pathlib import Path

from openpyxl import Workbook
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE, Cell
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.worksheet import Worksheet

from cycle_generation.draft import Draft
from cycle_generation.rdr import GenerationError
from cycle_generation.review import Review

# Titolo e larghezza. Le colonne vuote le riempie la persona.
COLUMNS = (
    ("Op.", 7),
    ("Descrizione", 55),
    ("Targa", 14),
    ("Scheda", 16),
    ("DT", 8),
    ("Tempi", 10),
    ("Da dove viene", 22),
    ("Riga della RDR", 45),
    ("Che cosa manca", 38),
    ("Controllo della validazione", 50),
)
_HEAD = PatternFill("solid", fgColor="D9E1F2")
_TO_DO = PatternFill("solid", fgColor="FFF2CC")
_WRAP = Alignment(wrap_text=True, vertical="top")


def _write(sheet: Worksheet, row: int, column: int, text: str) -> Cell:
    """Il testo così com'è: un «=» all'inizio, letto da un PDF, non diventa una formula."""
    cell = sheet.cell(row=row, column=column)
    assert isinstance(cell, Cell)
    cell.value = ILLEGAL_CHARACTERS_RE.sub("", text)
    if text:
        cell.data_type = "s"
    cell.alignment = _WRAP
    return cell


def _cycle_sheet(sheet: Worksheet, draft: Draft, checked: Review) -> None:
    for column, (title, width) in enumerate(COLUMNS, start=1):
        cell = _write(sheet, 1, column, title)
        cell.font = Font(bold=True)
        cell.fill = _HEAD
        sheet.column_dimensions[cell.column_letter].width = width
    for row, operation in enumerate(draft.operations, start=2):
        values = (
            operation.number,
            operation.description,
            *[""] * 4,
            operation.origin,
            operation.quote,
            operation.status,
            checked.operations[operation.number],
        )
        for column, text in enumerate(values, start=1):
            cell = _write(sheet, row, column, text)
            if operation.missing and column == 9:
                cell.fill = _TO_DO
    sheet.freeze_panes = "C2"


def _notes_sheet(sheet: Worksheet, draft: Draft, checked: Review) -> None:
    issue = f" issue {draft.issue}" if draft.issue else ""
    lines = [
        f"BOZZA dalla RDR {draft.code}{issue}: da completare e controllare prima di usarla.",
        *draft.notes,
        f"RDR citata, controllo della validazione: {checked.source}",
        *(f"Validazione: {problem}" for problem in checked.problems),
    ]
    for row, text in enumerate(lines, start=1):
        _write(sheet, row, 1, text)
    sheet["A1"].font = Font(bold=True)
    sheet.column_dimensions["A"].width = 110


def write_workbook(draft: Draft, checked: Review, path: Path) -> None:
    """Scrive l'Excel. Non sostituisce mai un file che c'è già: può essere stato completato a mano."""
    book = Workbook()
    first = book.active
    assert isinstance(first, Worksheet)
    first.title = "Ciclo"
    _cycle_sheet(first, draft, checked)
    _notes_sheet(book.create_sheet("Da guardare"), draft, checked)
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with path.open("xb") as file:
            book.save(file)
    except FileExistsError as error:
        raise GenerationError(
            f"{path} c'è già e non si tocca: scegli un altro nome con --uscita."
        ) from error
