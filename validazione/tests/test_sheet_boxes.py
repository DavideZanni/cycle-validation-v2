"""MG256 e MG257: cartiglio, firme e note del DT letti dalle celle; il DT che risponde agli avvisi.
PDF disegnati, codici inventati."""

from collections.abc import Sequence
from dataclasses import replace
from datetime import date
from pathlib import Path
from typing import Any

import pytest
from kb_fixtures import memory_knowledge
from pdf_factory import build_drawn_pdf, build_pdf
from support import write_cycle_pdf
from test_sheet_grid import CHANGES_IT, DM_A, DM_B, Drawn, Row, draw
from test_technical_sheet import (
    EJ,
    PAGE_1,
    results_for,
    washing_cycle,
    washing_deps,
    washing_operation,
)

from cycle_validation.checks.base import CheckContext, make_result
from cycle_validation.checks.figures import Drawings
from cycle_validation.checks.missing_details import values_not_in, with_missing_details
from cycle_validation.checks.technical_sheet import figures_in_the_sheets
from cycle_validation.domain.check import (
    MANUAL_CHECK,
    CheckName,
    CheckResult,
    Evidence,
    Reason,
    Target,
    Usage,
    Verdict,
)
from cycle_validation.domain.cycle import Cycle, Operation
from cycle_validation.extract.data_module import DataModule
from cycle_validation.extract.technical_sheet import (
    SheetRow,
    TechnicalSheet,
    describe_sheet,
    parse_technical_sheet,
)
from cycle_validation.ingest.figures import FigureReader
from cycle_validation.ingest.pdf import read_pdf_bytes
from cycle_validation.kb.port import DocumentInfo
from cycle_validation.pipeline import SHEET_LIMITS, RunRequest, UploadedSheet, run_validation
from cycle_validation.report.legacy_payload import build_legacy_payload, feedback_text
from cycle_validation.services.machines import StaticMachineRegistry

Box = tuple[float, float, float, str]  # sinistra, destra, altezza della riga, testo
Rect = tuple[float, float, float, float]


def boxes(rows: Sequence[Sequence[Box]], top: float = 780) -> tuple[Drawn, dict[str, Rect]]:
    """Righe di caselle con i bordi, e dove sta ogni casella (per il suo testo o «riga/colonna»)."""
    texts: list[tuple[float, float, str]] = []
    lines: list[Rect] = []
    where: dict[str, Rect] = {}
    for number, row in enumerate(rows):
        height = max(box[2] for box in row)
        for column, (left, right, _, text) in enumerate(row):
            lines += [(left, top, right - left, 0), (left, top - height, right - left, 0)]
            lines += [(left, top - height, 0, height), (right, top - height, 0, height)]
            texts += [(left + 3, top - 9 - 9 * n, t) for n, t in enumerate(text.split("\n")) if t]
            where[f"{number}/{column}"] = (left + 5, top - height + 2, 30, height - 4)
        top -= height
    return (texts, lines), where


ITALIAN: list[list[Box]] = [
    [
        *[(50, 150, 24, "Motore"), (150, 250, 24, "Versione"), (250, 400, 24, "Tipo")],
        (400, 545, 24, "Numero\nCiclo"),
    ],
    [
        *[(50, 150, 14, "XX200"), (150, 250, 14, "MK1"), (250, 400, 14, "CLEANING")],
        (400, 545, 14, "11AA-B02-CC1-01"),
    ],
    [
        *[(50, 150, 24, "Data\nemissione"), (150, 400, 24, "Descrizione\noperazione")],
        (400, 545, 24, "Operazione"),
    ],
    [(50, 150, 14, "20/04/2007"), (150, 400, 14, "Lavaggio particolari"), (400, 545, 14, "020")],
    [
        *[(50, 150, 14, "Origine"), (150, 280, 14, "Autore"), (280, 420, 14, "Controllato")],
        (420, 545, 14, "Foglio"),
    ],
]
SIGNED: list[Box] = [(50, 150, 24, "Tecnologie"), (150, 280, 24, "A. BIANCHI")]
SIGNED += [(280, 420, 24, "C. VERDI"), (420, 545, 24, "1 di 1")]
UNSIGNED: list[Box] = [*SIGNED[:2], (280, 420, 24, ""), SIGNED[3]]
ROW: Row = ("Vite\n(RN-XX-100-0001)", "AB12345G01", "2", f"PG100\n({DM_A})")


def sheet_of(
    signatures: list[Box] = SIGNED,
    rows: Sequence[Row] = (ROW,),
    footer: Sequence[str] = CHANGES_IT,
    **options: Any,
) -> TechnicalSheet:
    (texts, lines), _ = boxes([*ITALIAN, signatures])
    # la tabella dei pezzi sotto il cartiglio: `draw` comincia da 770 meno 10 per riga vuota
    table_texts, table_lines = draw([""] * 16, list(rows), list(footer))
    data = build_drawn_pdf(
        [[*texts, *(item for item in table_texts if item[2])]], [[*lines, *table_lines]], **options
    )
    return parse_technical_sheet(read_pdf_bytes(data, "dt.pdf", SHEET_LIMITS))


def test_the_italian_title_block_is_read_from_its_boxes_even_with_wrapped_labels() -> None:
    sheet = sheet_of()
    assert (sheet.router, sheet.operation) == ("11AA-B02-CC1-01", "020")
    assert sheet.description == "Lavaggio particolari"
    assert sheet.issue_date == date(2007, 4, 20)
    assert (sheet.engine, sheet.engine_version) == ("XX200", "1")
    assert sheet.signatures == (("Autore", True), ("Controllato", True))
    assert [(row.rns, row.part_numbers) for row in sheet.rows] == [
        (("RN-XX-100-0001",), ("AB12345G01",))
    ]
    assert "firme 2 su 2" in describe_sheet(sheet)[1]


def signature_box() -> Rect:
    return boxes([*ITALIAN, UNSIGNED])[1]["5/2"]


def test_a_missing_signature_is_an_error_and_a_drawn_one_is_not(tmp_path: Path) -> None:
    missing = sheet_of(UNSIGNED)
    assert missing.unsigned == ("Controllato",)
    assert "firme 1 su 2 (manca Controllato)" in describe_sheet(missing)[1]
    result = results_for(tmp_path, missing, washing_operation("", "PG 100"))[1]
    assert (result.reason, result.verdict) == (Reason.DT_SENZA_FIRMA, Verdict.ERRATO)
    text = feedback_text(result)
    assert text.startswith("Error found: Firma mancante nel DT. Il DT: manca la firma in «Contr")

    drawn = sheet_of(UNSIGNED, curves=[signature_box()])
    assert drawn.unsigned == ()
    result = results_for(tmp_path / "b", drawn, washing_operation("", "PG 100"))[1]
    assert result.verdict is Verdict.CORRETTO, result.rationale
    assert "Il DT: firme presenti." in feedback_text(result)


def test_boxes_that_cannot_be_read_say_nothing_about_the_signatures(tmp_path: Path) -> None:
    sheet = TechnicalSheet("c.pdf", "020", sheet_of().rows, 1, rns=("RN-XX-100-0001",))
    result = results_for(tmp_path, sheet, washing_operation("", "PG 100"))[1]
    assert "firm" not in result.rationale


@pytest.mark.parametrize("below", [False, True])
def test_the_english_signatures(below: bool) -> None:
    labels = ["Operation", "Compiler", "Checker", "Approver", "Date"]
    values = ["020", "A. ROSSI", "", "C. VERDI", "11/06/2022"]
    edges = [50, 150, 250, 350, 450, 545]
    if below:  # le etichette in una riga e i valori in quella sotto
        rows = [
            [(edges[n], edges[n + 1], 14.0, text) for n, text in enumerate(line)]
            for line in (labels, values)
        ]
    else:
        joined = [f"{one}\n{two}" for one, two in zip(labels, values, strict=True)]
        rows = [[(edges[n], edges[n + 1], 24.0, text) for n, text in enumerate(joined)]]
    (texts, lines), _ = boxes(rows)
    data = build_drawn_pdf([[(50, 785, "TECHNICAL DATA SHEET"), *texts]], [lines])
    sheet = parse_technical_sheet(read_pdf_bytes(data, "dt.pdf", SHEET_LIMITS))
    assert sheet.unsigned == ("Checker",)
    assert (sheet.operation, sheet.issue_date) == ("020", date(2022, 6, 11))


def test_a_note_below_the_table_does_not_change_the_rows(tmp_path: Path) -> None:
    note = f"NOTA BENE NEL CASO DI DEPOSITI USARE ANCHE ({DM_B}) COME IN RN-XX-100-0009"
    sheet = sheet_of(footer=[note, *CHANGES_IT])
    assert len(sheet.cell_pages) == 1
    assert [(row.data_module, row.rns) for row in sheet.rows] == [(DM_A, ("RN-XX-100-0001",))]
    assert "RN-XX-100-0009" in sheet.rns and sheet.row_rns == ("RN-XX-100-0001",)
    # l'RN della nota non è un RN in più del DT
    cycle = washing_operation("Task : RN-XX-100-0001", "PG 100")
    result = results_for(tmp_path, sheet, cycle)[1]
    assert result.verdict is Verdict.CORRETTO, result.rationale


def test_a_part_number_of_another_shape_is_read_only_in_its_cell() -> None:
    sheet = sheet_of(rows=[("Dado\n(RN-XX-100-0001)", "MS1234-08", "2", f"PG100\n({DM_A})")])
    assert sheet.rows[0].part_numbers == ("MS1234-08",)


# --- MG257: quello che i documenti non dicono, ma il DT sì ---------------------------------------

MODULE_CODE = "E2-A-11-22-33-01A-300B-D"
DT_TEXT = "Raccordare con raggio 6 mm.\nUsare tela Scotchfinta.\nFig. 5 zona di lavoro"


class Model:
    """La trascrizione di una pagina, senza rete."""

    def __init__(self, answer: str) -> None:
        self.answer, self.calls = answer, 0

    def __call__(self, images: Any) -> tuple[str, Usage]:
        self.calls += 1
        return self.answer, Usage(sessions=1, cost_usd=0.02)


def details(
    tmp_path: Path,
    note: str,
    sheet: TechnicalSheet | None,
    *,
    description: str = "RACCORDARE IL DIFETTO, RAGGIO MINIMO 6 MM",
    reason: Reason = Reason.VERIFICATO,
    drawings: Drawings | None = None,
    modules: tuple[DataModule, ...] = (),
) -> CheckResult:
    path = tmp_path / "RN-1.md"
    path.write_text("Raccordare il difetto.\n", "utf-8")
    document = DocumentInfo(key="RN-1", kind="RN", path=path, version="1")
    operation = Operation(
        operation_number="020",
        operation_description=description,
        machine_tag="AB1",
        task_codes=[MODULE_CODE],
    )
    ctx = CheckContext(
        Cycle(engine_model="EJ200", operations=[operation]),
        memory_knowledge(),
        StaticMachineRegistry([]),
        EJ,
        technical_sheets={0: (sheet,)} if sheet else {},
        data_modules=modules,
    )
    said = f"Il documento descrive la raccordatura. {MANUAL_CHECK}{note}."
    result = make_result(
        CheckName.OPERATION_DESCRIPTION,
        Target.operation(0, operation),
        reason,
        said if reason is Reason.VERIFICATO else "Il documento non dà limiti.",
        evidence=[Evidence(document_key="RN-1", version="1", page=1, line=1, quote="Raccordare")],
        decided_by="agent",
    )
    return with_missing_details(ctx, [result], lambda _: [document], drawings)[0]


def dt(text: str = DT_TEXT, **fields: Any) -> TechnicalSheet:
    return TechnicalSheet("c.pdf", "020", (), 1, text=text, **fields)


@pytest.mark.parametrize("note", ["raggio minimo 6 mm", "materiale scotchfinta"])
def test_a_detail_written_in_the_sheet_is_not_a_warning(tmp_path: Path, note: str) -> None:
    description = "RACCORDARE CON SCOTCHFINTA, RAGGIO MINIMO 6 MM"
    without = details(tmp_path, note, None, description=description)
    assert without.reason is Reason.DETTAGLIO_NON_TROVATO
    found = details(tmp_path, note, dt(), description=description)
    assert found.verdict is Verdict.CORRETTO
    assert f"Scritto nel DT: {note}." in feedback_text(found)


def test_a_value_that_the_sheet_does_not_write_stays_a_warning(tmp_path: Path) -> None:
    result = details(tmp_path, "raggio minimo 6 mm", dt("Raccordare con raggio 8 mm."))
    assert result.reason is Reason.DETTAGLIO_NON_TROVATO


def test_when_the_manual_is_not_enough_the_sheet_can_be(tmp_path: Path) -> None:
    weak = Reason.EVIDENZA_NON_TROVATA
    assert details(tmp_path, "", dt("Raggio 8 mm"), reason=weak).reason is weak
    found = details(tmp_path, "", dt(), reason=weak)
    assert found.verdict is Verdict.CORRETTO
    assert "Scritto nel DT: raggio min 6 mm." in feedback_text(found)


def test_the_data_module_of_the_operation_has_the_value(tmp_path: Path) -> None:
    """MG261: il data module caricato che l'operazione cita; quello di un altro lavoro non vale."""
    note, weak = "raggio minimo 6 mm", Reason.EVIDENZA_NON_TROVATA
    good = DataModule(MODULE_CODE, 1, text="Blend the area.\nMinimum radius 6 mm.")
    found = details(tmp_path, note, None, modules=(good,))
    assert found.verdict is Verdict.CORRETTO
    assert f"Scritto nel data module: {note}." in feedback_text(found)
    found = details(tmp_path, "", None, reason=weak, modules=(good,))
    assert "Scritto nel data module: raggio min 6 mm." in feedback_text(found)
    other = replace(good, code="E2-A-99-22-33-01A-300B-D")
    different = replace(good, text="Minimum radius 8 mm.")
    for module in (other, different):
        assert details(tmp_path, note, None, modules=(module,)).verdict is Verdict.WARNING
        assert details(tmp_path, "", None, reason=weak, modules=(module,)).reason is weak
    # metà nel DT e metà nel data module
    both = details(
        tmp_path,
        "",
        dt("Profondità 2 mm"),
        description="RACCORDARE, RAGGIO MINIMO 6 MM, PROFONDITÀ MASSIMA 2 MM",
        reason=weak,
        modules=(good,),
    )
    assert "Scritto nel DT e nel data module: " in feedback_text(both)


def test_a_value_read_in_a_drawing_of_the_sheet(tmp_path: Path) -> None:
    pdf = build_pdf(["PAGINA UNO", "DISEGNO"])
    sheet = dt("Vedi disegno", data=pdf, sha256="abc", picture_pages=(2,))
    model = Model("FIGURA 5\nraggio: min 6 mm")

    def drawings() -> Drawings:
        return Drawings(reader, 60)

    reader = FigureReader(lambda *_: None, model)
    found = details(tmp_path, "raggio minimo 6 mm", sheet, drawings=drawings())
    assert found.verdict is Verdict.CORRETTO
    text = feedback_text(found)
    assert "Letto nel disegno: figura 5 del DT, pag. 2: raggio min 6 mm." in text
    # la stessa pagina non si paga due volte; un altro valore resta un avviso, senza «altro»
    other = details(
        tmp_path,
        "raggio minimo 7 mm",
        sheet,
        description="RACCORDARE, RAGGIO MINIMO 7 MM",
        drawings=drawings(),
    )
    assert model.calls == 1
    assert other.reason is Reason.DETTAGLIO_NON_TROVATO
    assert "Guardato: DT, pag. 2; il valore non si legge" in other.rationale


@pytest.mark.parametrize("cited, found", [("5", True), ("7", False)])
def test_the_figure_of_the_sheet_is_not_a_warning(cited: str, found: bool) -> None:
    operations = [
        Operation(operation_number=n, operation_description="ESEGUIRE") for n in ("020", "030")
    ]
    cycle = Cycle(engine_model="EJ200", operations=operations)
    ctx = CheckContext(
        cycle, memory_knowledge(), StaticMachineRegistry([]), EJ, technical_sheets={0: (dt(),)}
    )
    check = CheckName.OPERATION_DESCRIPTION
    said = (
        f"Il ciclo cita la figura {cited}, la RI la figura 2: controlla che sia lo stesso disegno."
    )
    again = f"Figura {cited} contro figura 2, già nell'avviso dell'operazione 020."
    rows = [
        make_result(check, Target.operation(0, operations[0]), Reason.FIGURA_DIVERSA, said),
        make_result(check, Target.operation(1, operations[1]), Reason.GIA_SEGNALATO, again),
    ]
    out = figures_in_the_sheets(ctx, rows)
    assert [item.verdict is Verdict.CORRETTO for item in out] == [found, found]


# --- MG257: il contenuto della RN nel DT ---------------------------------------------------------


@pytest.mark.parametrize(
    "text, others, missing",
    [
        ("Immergere per 15 min a 60 °C.", "15 minuti", ["60 °C"]),
        ("Pressione 0,5 mm (0.02 in).", "0.5 mm", []),
        ("Pressione 0,5 mm (0.02 in).", "niente", ["0,5 mm"]),
        ("Clean to E2-A-11.", "", []),
    ],
)
def test_the_values_that_another_text_does_not_have(
    text: str, others: str, missing: list[str]
) -> None:
    assert values_not_in(text, [others]) == missing


@pytest.mark.parametrize(
    "in_sheet, in_operation, closed, warned",
    [
        ("", "", True, True),
        ("SOFFIARE PER 15 MIN", "", True, False),
        ("", "SOFFIARE PER 15 MINUTI", True, False),
        ("", "", False, False),  # non si vede dove finisce la sezione: non si dice niente
    ],
)
def test_a_value_of_the_rn_that_nobody_writes_is_a_warning(
    tmp_path: Path, in_sheet: str, in_operation: str, closed: bool, warned: bool
) -> None:
    end = ["3 Examination Procedure", "Check for 99 min."] if closed else []
    note = ["PART NO.", "AB12345G01", "2 Cleaning Procedure", f"Clean to {DM_A}", "Blow for 15 min"]
    row = SheetRow(1, 1, ("RN-XX-100-0001",), ("AB12345G01",), DM_A, sheet="PG100")
    sheet = TechnicalSheet("c.pdf", "020", (row,), 1, rns=row.rns, text=f"DT {in_sheet}")
    result = results_for(
        tmp_path,
        sheet,
        washing_operation(in_operation, "PG 100"),
        texts={("RN-XX-100-0001", "01"): [*note, *end]},
    )[1]
    assert (result.reason is Reason.VALORE_RN_ASSENTE_NEL_DT) is warned, result.rationale
    if warned:
        assert "l'RN RN-XX-100-0001 scrive 15 min: nel DT e nell'operazione non c'è" in (
            feedback_text(result)
        )


# --- MG257: il ciclo fermo se manca un DT --------------------------------------------------------


@pytest.mark.parametrize("stop, loaded", [(True, False), (True, True), (False, False)])
def test_a_washing_cycle_can_stop_without_its_sheets(
    tmp_path: Path, stop: bool, loaded: bool
) -> None:
    cycle = washing_cycle()
    operations = [
        cycle.operations[0],
        Operation(operation_number="020", operation_description="LAVAGGIO ITEM COME DA D.T."),
    ]
    cycle = cycle.model_copy(update={"operations": operations})
    deps, session = washing_deps(tmp_path, cycle)
    profile = deps.profile.model_copy(update={"stop_without_sheets": stop})
    sheets = (UploadedSheet("c.pdf", build_pdf(["\n".join(PAGE_1)])),) if loaded else ()
    request = RunRequest(
        pdf_path=write_cycle_pdf(tmp_path / "ciclo.pdf", cycle), technical_sheets=sheets
    )
    payload = build_legacy_payload(run_validation(request, replace(deps, profile=profile)))
    stopped = stop and not loaded
    assert bool(session.planned) is not stopped  # fermo: il modello non parte
    second = payload["operations"][1]
    assert (second["operationFeedback"] == "N/A") is stopped
    assert ("Manca il cartellino" in second["technicalDetail"]) is not loaded
    text = "Validazione fermata: DT da caricare con il ciclo, operazioni 020."
    assert payload["_pipeline_errors"] == ([text] if stopped else [])
