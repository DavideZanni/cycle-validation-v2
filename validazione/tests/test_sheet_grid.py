"""MG247-MG249: il cartellino letto dalle celle della tabella (PDF disegnati, codici inventati)."""

import random
from datetime import date
from pathlib import Path
from typing import Any

import pytest
from pdf_factory import build_drawn_pdf
from test_technical_sheet import (
    CHANGES_IT,
    HEADER,
    HEADER_IT,
    PAGE_1,
    ROW_1,
    operation_020,
    results_for,
    rn_kb,
    rows_sheet,
    sheet_document,
    washing_operation,
)

from cycle_validation.checks.technical_sheet import compare_with_cycle, diagnose_sheet
from cycle_validation.domain.check import Verdict
from cycle_validation.extract.technical_sheet import (
    TechnicalSheet,
    describe_sheet,
    parse_technical_sheet,
)
from cycle_validation.ingest.pdf import read_pdf_bytes
from cycle_validation.ingest.table_cells import _Bands, _Box, _box, _Line
from cycle_validation.pipeline import SHEET_LIMITS

DM_A, DM_B, DM_C = (f"E2-A-11-22-33-{code}-300B-D" for code in ("01A", "04E", "09A"))
# I bordi delle colonne: Particolare, P/N, Q.tà, Scheda, Immagine
EDGES = [50, 150, 240, 270, 400, 540]
HEAD = ["Particolare\n(RN)", "P/N\n(U.I.N.)", "Q.tà", "Scheda\napplicabile", "Immagine"]
Row = tuple[str, str, str, str]
Drawn = tuple[list[tuple[float, float, str]], list[tuple[float, float, float, float]]]


def draw(
    header: list[str], rows: list[Row], footer: list[str], *, merged: tuple[int, ...] = ()
) -> Drawn:
    """Una pagina: cartiglio, testata, righe (Particolare, P/N, quantità, scheda), fondo. Il testo
    è in mezzo alla cella, come in Word. `merged`: le righe con la cella dell'RN unita a quella
    sopra. Le righe sono spostate di 5 punti rispetto alla testata."""
    texts: list[tuple[float, float, str]] = [
        (50, 770 - 10 * n, line) for n, line in enumerate(header)
    ]
    lines: list[tuple[float, float, float, float]] = []

    def cells(top: float, height: float, shift: float, values: list[str], skip: bool) -> None:
        for column, value in enumerate(values):
            left, right = EDGES[column] + shift, EDGES[column + 1] + shift
            if not (skip and column == 0):
                lines.append((left, top, right - left, 0))
            words = value.split("\n") if value else []
            start = top - height / 2 + 4.5 * len(words) - 7
            texts.extend((left + 3, start - 9 * n, word) for n, word in enumerate(words))
        lines.extend((edge + shift, top - height, 0, height) for edge in EDGES)

    top = 770.0 - 10 * len(header) - 5
    cells(top, 24, 0, HEAD, skip=False)
    lines.append((EDGES[0], top - 24, EDGES[-1] - EDGES[0], 0))
    top -= 34
    for number, (particular, part, quantity, sheet) in enumerate(rows):
        height = 9.0 * max(len(cell.split("\n")) for cell in (particular, part, sheet)) + 10
        cells(top, height, 5, [particular, part, quantity, sheet, ""], skip=number in merged)
        top -= height
    lines.append((EDGES[0] + 5, top, EDGES[-1] - EDGES[0], 0))
    # la tabella in fondo, con altre colonne
    for n, line in enumerate(footer):
        texts.append((50, 100 - 14 * n, line))
    lines += [(45, 110 - 14 * n, 500, 0) for n in range(len(footer) + 1)]
    lines += [(x, 110 - 14 * len(footer), 0, 14 * len(footer)) for x in (45, 545)]
    return texts, lines


def read(*pages: Drawn, **options: Any) -> TechnicalSheet:
    data = build_drawn_pdf([p[0] for p in pages], [p[1] for p in pages], **options)
    return parse_technical_sheet(read_pdf_bytes(data, "dt.pdf", SHEET_LIMITS))


def italian(sheet: int = 1) -> list[str]:
    # la testata della tabella è disegnata a parte
    return [line.format(sheet=sheet) for line in HEADER_IT[:-2]]


BOLT: Row = (
    "Vite\n(RN-XX-136-0013)",
    "AB3043G03\nAB3137G01\n(1234 01 150)\n(12340 003)",
    "2",
    f"PG100\n({DM_A})\nMETODO B\n\ne a seguire\n\nPG190\n({DM_B})",
)
HOUSING: Row = (
    "Supporto\nN.3\n(RN-XX-136-0002)",
    "AB1664P01\n(1234 01 780)",
    "1",
    f"PG115 SEGUITA DA PG 541\n({DM_A})\n({DM_B})\nATTENZIONE!!!\nSe montata la tenuta pulire con\n"
    f"PG100+PG120\n({DM_C})",
)
AGAIN: Row = (
    HOUSING[0],
    HOUSING[1],
    "1",
    f"LAVAGGIO ALTERNATIVO\nRIPETERE IL LAVAGGIO MEDIANTE\n({DM_C})\nPG 232",
)


@pytest.mark.parametrize("filled", [True, False])
def test_one_row_for_each_cell_even_with_more_sheets(filled: bool) -> None:
    page = draw(italian(), [BOLT, HOUSING, AGAIN], CHANGES_IT)
    sheet = read(page, filled=filled, highlights=[(280, 300, 100, 9), (280, 320, 60, 9)])
    bolt, housing, again = sheet.rows
    assert bolt.rns == ("RN-XX-136-0013",)
    assert bolt.part_numbers == ("AB3043G03", "AB3137G01")
    assert (bolt.sheet, bolt.data_module, bolt.method) == ("PG100", DM_A, "B")
    assert (bolt.followed_by, bolt.alternatives) == (("PG190",), ())
    assert (housing.sheet, housing.data_module) == ("PG115", DM_A)
    assert (housing.followed_by, housing.alternatives) == (("PG541",), ("PG100", "PG120"))
    # la scheda è scritta dopo il data module
    assert (again.rns, again.sheet, again.data_module) == (("RN-XX-136-0002",), "PG232", DM_C)
    assert sheet.date == date(2022, 6, 10)
    assert "righe 3, celle lette in 1 pagine su 1" in describe_sheet(sheet)[0]


def test_an_alternative_washing_of_the_same_part_is_not_compared(tmp_path: Path) -> None:
    """MG263: la riga «LAVAGGIO ALTERNATIVO» ha un'altra scheda e un altro data module: di quella
    si controlla solo il P/N. Se il pezzo non è quello di sopra, è una riga come le altre."""
    text = {("RN-XX-136-0002", "03"): ["AB1664P01", "5 Cleaning Procedure", f"as per {DM_A}"]}
    cycle = washing_operation("Task : RN-XX-136-0002", sheet="PG 115")
    first = (HOUSING[0], HOUSING[1], "1", f"PG115\n({DM_A})")

    def outcome(*rows: Row) -> Any:
        sheet = read(draw(italian(), list(rows), CHANGES_IT))
        return sheet, results_for(tmp_path, sheet, cycle, texts=text)[1]

    sheet, good = outcome(first, AGAIN)
    assert [row.alternative for row in sheet.rows] == [False, True]
    assert good.verdict is Verdict.CORRETTO, good.rationale
    assert "Riga 2 (pag. 1): lavaggio alternativo con PG232, non si confronta." in good.rationale
    sheet, wrong = outcome(first, (AGAIN[0], "AB9999P01", "1", AGAIN[3]))
    assert [row.alternative for row in sheet.rows] == [False, False]
    assert wrong.verdict is Verdict.ERRATO


def test_a_cell_goes_on_in_the_rows_and_in_the_page_below() -> None:
    whole: Row = (
        "Cuscinetto\n(RN-XX-922-1000)",
        "Il complessivo\nAB1657G01\n(1234 01 300)\nsi disassembla",
        "",
        "",
    )
    part: Row = ("", "AB1658G01\n(12340 005)", "1", f"PG200\n({DM_A})\nLAVARE CON PG 310")
    last: Row = ("", "AB1397G01\n(12340 003)", "1", f"PG200\n({DM_A})")
    sheet = read(
        draw(italian(), [BOLT, whole, part], CHANGES_IT, merged=(2,)),
        draw(italian(2), [last], CHANGES_IT),
    )
    assert [(row.page, row.number, row.rns) for row in sheet.rows] == [
        (1, 1, ("RN-XX-136-0013",)),
        (1, 2, ("RN-XX-922-1000",)),
        (1, 3, ("RN-XX-922-1000",)),
        (2, 4, ("RN-XX-922-1000",)),
    ]
    assert [row.part_numbers for row in sheet.rows[1:]] == [
        ("AB1657G01",),
        ("AB1658G01",),
        ("AB1397G01",),
    ]
    assert [row.sheet for row in sheet.rows] == ["PG100", None, "PG200", "PG200"]


def test_a_code_that_goes_to_the_next_line_is_joined() -> None:
    row: Row = (BOLT[0], BOLT[1], "1", "PG100\n(E2-A-11-22-33-\n01A-300B-D)")
    assert read(draw(italian(), [row], [])).rows[0].data_module == DM_A


def preservation(tmp_path: Path, operation_text: str) -> tuple[TechnicalSheet, Any]:
    keep = "UTILIZZARE OLIO E\nIMBUSTARE IL PARTICOLARE"
    rows: list[Row] = [("Supporto\nN.3", "AB1270G01\n(1234 01 450)", "1", keep)] * 2
    header = [line.replace("LAVAGGIO", "PRESERVAZIONE") for line in italian()]
    sheet = read(draw(header, rows, CHANGES_IT))
    cycle = washing_operation(operation_text, sheet=None)
    return sheet, results_for(tmp_path, sheet, cycle)[1]


def test_a_preservation_sheet_has_nothing_to_compare_with_the_rns(tmp_path: Path) -> None:
    sheet, result = preservation(tmp_path, "ESEGUIRE PRESERVAZIONE DEI PARTICOLARI")
    assert [(row.rns, row.sheet, row.part_numbers) for row in sheet.rows] == [
        ((), None, ("AB1270G01",))
    ] * 2
    assert result.verdict is Verdict.CORRETTO
    assert "Righe 1-2: senza RN né scheda, i P/N non si confrontano." in result.rationale
    assert "P/N e data module trovati" not in result.rationale
    assert diagnose_sheet(rn_kb(tmp_path / "b"), sheet) == [
        "  righe 1-2: senza RN né scheda, solo il pezzo"
    ]


def test_a_preservation_sheet_without_the_rns_of_the_cycle_is_an_error(tmp_path: Path) -> None:
    _, result = preservation(tmp_path, "PRESERVAZIONE Task.....: RN-XX-100-0001")
    assert result.verdict is Verdict.ERRATO
    assert "La RN RN-XX-100-0001 dell'operazione" in result.rationale


REVISION = [
    "Revision",
    "Date Approver Description",
    "14/02/2012 C. BIANCHI Introduzione RN-XX-900-0009-06",
    "25/05/2026 A. ROSSI AGG. D.T. CON NUOVO CARTIGLIO",
]


def test_a_row_with_the_sheet_in_words_and_no_data_module() -> None:
    row: Row = (
        "(RN-XX-156-7045)",
        "AB7890G02\nAB7890G03\n(1234 01 310)",
        "90",
        "Eseguire sabbiatura\nVedi i parametri a ciclo",
    )
    sheet = read(draw([line.format(sheet=1) for line in HEADER], [row], REVISION))
    (found,) = sheet.rows
    assert (found.rns, found.sheet, found.data_module) == (("RN-XX-156-7045",), None, "")
    assert found.part_numbers == ("AB7890G02", "AB7890G03")
    assert sheet.rns == ("RN-XX-156-7045",)  # non quella della tabella Revision


def test_without_lines_the_text_is_read() -> None:
    texts, _ = draw(italian(), [BOLT], CHANGES_IT)
    data = build_drawn_pdf([texts], [[]])
    document = read_pdf_bytes(data, "dt.pdf", SHEET_LIMITS)
    assert document.pages[0].cells == ()
    (row,) = parse_technical_sheet(document).rows  # «e a seguire»: una riga sola
    assert (row.sheet, row.followed_by) == ("PG100", ("PG190",))
    assert row.rns == ("RN-XX-136-0013",)


@pytest.mark.parametrize(
    "lines", [["DATA SHEET Revision", "- DEL 25/05/2026"], ["Revision", "DATA SHEET - 25/05/2026"]]
)
def test_the_first_revision_has_a_dash_for_number(tmp_path: Path, lines: list[str]) -> None:
    sheet = parse_technical_sheet(sheet_document([[*lines, *PAGE_1[1:]]]))
    assert (sheet.revision, sheet.date, sheet.revision_unread) == ("-", date(2026, 5, 25), False)
    assert sheet.issue_date == date(2022, 6, 11)
    result = results_for(tmp_path, sheet, operation_020("LAVAGGIO ITEM DT DEL 25/05/2026"))[1]
    assert result.verdict is Verdict.CORRETTO, result.rationale


def test_a_first_revision_on_the_issue_day_is_fine(tmp_path: Path) -> None:
    lines = ["DATA SHEET Revision", "- 11/06/2022", *PAGE_1[1:]]
    sheet = parse_technical_sheet(sheet_document([lines]))
    result = results_for(tmp_path, sheet, operation_020("LAVAGGIO ITEM DT DEL 11/06/2022"))[1]
    assert result.verdict is Verdict.CORRETTO, result.rationale


def test_the_date_of_the_table_below_explains_the_error(tmp_path: Path) -> None:
    # la casella in alto dice 30/06/2026, l'ultima riga della tabella in fondo 11/07/2026
    page = [*PAGE_1, "11/07/2026 A. ROSSI AGG. D.T. CON NUOVO CARTIGLIO"]
    sheet = parse_technical_sheet(sheet_document([page]))
    cycle = operation_020("LAVAGGIO ITEM DT DEL 11/07/2026")
    result = results_for(tmp_path, sheet, cycle)[1]
    assert result.verdict is Verdict.ERRATO
    assert "la casella in alto non è aggiornata" in result.rationale
    assert "tabella Revision in fondo" in compare_with_cycle(cycle, sheet)[0]


@pytest.mark.parametrize(
    ("cited", "said"),
    [
        ("RN-XX-120-0001", True),  # una cifra sbagliata: 120 al posto di 100
        ("RN-XX-100-0002", False),  # un altro RN dello stesso gruppo
        ("RN-XX-123-0001", False),
    ],
)
def test_an_rn_with_one_wrong_digit_says_the_one_of_the_sheet(
    tmp_path: Path, cited: str, said: bool
) -> None:
    cycle = washing_operation(f"Task : {cited}")
    result = results_for(tmp_path, rows_sheet(ROW_1), cycle)[1]
    assert result.verdict is Verdict.ERRATO
    assert ("Nel DT c'è RN-XX-100-0001: cambia una sola cifra." in result.rationale) is said


def test_the_nearby_lines_give_the_same_cell_as_all_the_lines() -> None:
    """La ricerca a fasce non cambia nessuna cella, anche con linee a caso e lunghissime."""
    random.seed(7)

    def lines(across: float, along: float) -> list[_Line]:
        starts = [random.uniform(-20, along) for _ in range(150)]
        long = [5, 40, 300, 1e7]
        return [
            _Line(random.uniform(0, across), start, start + random.choice(long)) for start in starts
        ]

    def every(horizontal: list[_Line], vertical: list[_Line], x: float, y: float) -> _Box | None:
        sides = [v.at for v in vertical if v.start - 1.5 <= y <= v.end + 1.5]
        left = max((at for at in sides if at <= x), default=None)
        right = min((at for at in sides if at > x), default=None)
        if left is None or right is None:
            return None
        ends = [h.at for h in horizontal if h.start <= left + 4 and h.end >= right - 4]
        bottom = max((at for at in ends if at <= y), default=None)
        top = min((at for at in ends if at > y), default=None)
        return None if bottom is None or top is None else _Box(left, bottom, right, top)

    found = 0
    for _ in range(20):
        across, down = lines(800, 600), lines(600, 800)
        rows, columns = _Bands(across), _Bands(down)
        for _ in range(100):
            x, y = random.uniform(-5, 605), random.uniform(-5, 805)
            box = _box(rows, columns, x, y)
            assert box == every(across, down, x, y)
            found += box is not None
    assert found > 500
