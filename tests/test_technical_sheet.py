"""Il ciclo di lavaggio EJ200 (15-12): il cartellino operativo (DT) contro gli RN. Tutto
inventato: codici, P/N, nomi e date non sono veri."""

import hashlib
from pathlib import Path
from typing import Any

from fakes import ScriptedSession
from kb_fixtures import PROFILES_DIR
from pdf_factory import build_pdf
from support import make_deps

from cycle_validation.checks.base import CheckContext
from cycle_validation.checks.technical_sheet import (
    check_technical_sheets,
    cleaning_sections,
    is_washing,
)
from cycle_validation.config import load_profile
from cycle_validation.domain.check import CheckName, Reason, Verdict
from cycle_validation.domain.cycle import Cycle, Operation, Source
from cycle_validation.extract.technical_sheet import (
    SheetRow,
    TechnicalSheet,
    line_shape,
    parse_technical_sheet,
)
from cycle_validation.ingest.pdf import PdfDocument, PdfPage
from cycle_validation.kb.ej200 import (
    DEFAULT_CATALOG_KEY,
    DEFAULT_TEXT_PREFIX,
    Ej200Catalog,
    Ej200KnowledgeBase,
)
from cycle_validation.kb.stores import InMemoryObjectStore
from cycle_validation.kb.structured import StructuredLayout
from cycle_validation.pipeline import Dependencies, RunRequest, UploadedSheet, run_validation
from cycle_validation.report.legacy_payload import build_legacy_payload
from cycle_validation.services.machines import StaticMachineRegistry

EJ = load_profile("ej200", PROFILES_DIR)
DM = "E2-A-11-22-33-01A-300B-D"
DM_EXAM = "E2-A-11-22-33-01A-310A-D"

HEADER = [
    "TECHNICAL DATA SHEET Revision 3 del 30/06/2026",
    "Router Router Description",
    "XX-AA-0001 CLEANING PROVA",
    "Operation Description Sheet {sheet} di 2",
    "LAVAGGIO ITEM MEDIANTE PG 100",
    "Engine OEM Technical Documentation",
    "EJ200 R.N. VARIE",
    "Operation Category (V/N) Rep ID Operation Compiler Checker Approver Date",
    "N A0 020 A. ROSSI B. BIANCHI C. VERDI 11/06/2022",
]
FOOTER = [
    "Revision",
    "Date Approver Description",
    "11/06/2022 A. ROSSI D.T. AGGIORNATO PER RN-XX-900-0009-05 (P/N AB99999G01)",
]
# Le righe come le dà PDFium rimesse nell'ordine della pagina: le celle di un pezzo su righe
# vicine, non nell'ordine delle colonne.
PAGE_1 = [
    *[line.format(sheet=1) for line in HEADER],
    "Particolare (RN) P/N (U.I.N.) (S.I.N.) Q.ta Scheda applicabile Immagine",
    "Corpo Scatola AB12345G01 1 PG100",
    f"Ingranaggi (1234 01 100) ({DM})",
    "(RN-XX-100-0001) (1234 04 167) METODO A",
    "Supporto Cuscinetti AB12346G01 1 PG100",
    f"(RN-XX-100-0002) (1234 10 200) ({DM})",
    "(1234 04 064) METODO B",
    *FOOTER,
]
PAGE_2 = [
    *[line.format(sheet=2) for line in HEADER],
    "Corpo Serbatoio AB22222G01 1 PG100",
    "(RN-XX-200-0001) AB33333G01 (E2-A-11-22-33-01A-300B-",
    "(RN-XX-200-0002) (1234 01 100) D)",
    "METODO B",
    *FOOTER,
]


def sheet_document(pages: list[list[str]], name: str = "cartellino.pdf") -> PdfDocument:
    data = "\n".join("\n".join(page) for page in pages).encode()
    return PdfDocument(
        name=name,
        sha256=hashlib.sha256(data).hexdigest(),
        size_bytes=len(data),
        pages=tuple(PdfPage(number=n, text="\n".join(p)) for n, p in enumerate(pages, 1)),
    )


# --- lettura del cartellino ----------------------------------------------------------------


def test_the_rows_of_the_sheet_are_read_without_the_revision_table() -> None:
    sheet = parse_technical_sheet(sheet_document([PAGE_1, PAGE_2]))
    assert sheet.operation == "020"  # non il 100 di «PG 100»
    assert sheet.pages == 2
    assert [(row.page, row.number) for row in sheet.rows] == [(1, 1), (1, 2), (2, 3)]
    first, second, third = sheet.rows
    assert first.rns == ("RN-XX-100-0001",)
    assert first.part_numbers == ("AB12345G01",)
    assert first.data_module == DM and first.method == "A"
    assert second.rns == ("RN-XX-100-0002",) and second.method == "B"
    assert third.rns == ("RN-XX-200-0001", "RN-XX-200-0002")
    assert third.part_numbers == ("AB22222G01", "AB33333G01")
    assert third.data_module == "E2-A-11-22-33-01A-300B-"  # va a capo dentro il codice
    found = [code for row in sheet.rows for code in (*row.rns, *row.part_numbers)]
    assert not any("900" in code or "99999" in code for code in found)  # la tabella Revision


def test_two_rns_and_two_part_numbers_go_in_pairs() -> None:
    row = SheetRow(1, 1, ("RN-1", "RN-2"), ("P1", "P2"), DM)
    assert row.pairs() == [("RN-1", ("P1",)), ("RN-2", ("P2",))]
    one = SheetRow(1, 1, ("RN-1",), ("P1", "P2"), DM)
    assert one.pairs() == [("RN-1", ("P1", "P2"))]
    odd = SheetRow(1, 1, ("RN-1", "RN-2"), ("P1", "P2", "P3"), DM)
    assert odd.pairs() == [("", ("P1", "P2", "P3"))]


def test_the_shape_of_a_line_has_no_text() -> None:
    assert line_shape(f"(RN-XX-100-0001) AB12345G01 ({DM}) METODO A") == ("[RN] [PN] [DM] [METODO]")
    assert line_shape("Corpo Scatola") == "-"


# --- il ciclo è di lavaggio -----------------------------------------------------------------


def test_a_cycle_is_washing_when_its_description_says_cleaning() -> None:
    assert is_washing("CLEANING SGRP 01", ["CLEANING"])
    assert is_washing("Cleaning prova", ["CLEANING"])
    assert not is_washing("RIPARAZIONE PALA", ["CLEANING"])
    assert not is_washing(None, ["CLEANING"])
    assert not is_washing("CLEANING", [])


def test_the_cleaning_section_stops_at_the_next_procedure() -> None:
    lines = (
        "General",
        "## 1 Cleaning Procedure",
        f"Clean in accordance with SP {DM}",
        "2 Examination Procedure",
        f"Visual examination in accordance with SP {DM_EXAM}.",
    )
    assert cleaning_sections(lines) == [(2, 3)]


# --- gli RN nella conoscenza ----------------------------------------------------------------

RN_TEXTS: dict[tuple[str, str], list[str]] = {
    ("RN-XX-100-0001", "07"): ["Edizione vecchia senza nulla."],
    ("RN-XX-100-0001", "08"): [
        "REPAIR NOTE RN-XX-100-0001-08",
        "PART NUMBER: AB12345G01 & AB12345G02",
        "<!-- page 2 -->",
        "General",
        "1 Cleaning Procedure",
        f"Clean in accordance with SP {DM}",
        "2 Examination Procedure",
        f"Visual examination in accordance with SP {DM_EXAM}.",
    ],
    ("RN-XX-100-0002", "01"): [
        "PART NUMBER: AB12346G01",
        "1 Cleaning Procedure",
        "Clean in accordance with RN-XX-100-0003.",
    ],
    ("RN-XX-100-0003", "01"): ["1 Cleaning Procedure", f"Clean in accordance with SP {DM}"],
    ("RN-XX-200-0001", "01"): [
        "PART NUMBER: AB22222G01",
        "1 Cleaning Procedure",
        f"Clean with SP {DM}",
    ],
    ("RN-XX-200-0002", "01"): [
        "PART NUMBER: AB44444G01",
        "1 Cleaning Procedure",
        "Clean with solvent.",
        "2 Examination Procedure",
        f"Visual examination with SP {DM}.",
    ],
}


def rn_kb(tmp_path: Path, texts: dict[tuple[str, str], list[str]] | None = None) -> Any:
    texts = texts if texts is not None else RN_TEXTS
    entries: list[dict[str, Any]] = []
    objects: dict[str, Any] = {}
    for (code, issue), lines in texts.items():
        document_id = f"{code}-{issue}".lower()
        entries.append(
            {
                "published": True,
                "partial": False,
                "code": code,
                "kind": "RN",
                "issue": issue,
                "document_id": document_id,
                "content_hash": f"h-{document_id}",
                "title": code,
            }
        )
        body = "\n".join(["<!-- page 1 -->", *lines]) + "\n"
        objects[f"{DEFAULT_TEXT_PREFIX}{document_id}/h-{document_id}.md"] = body
    store = InMemoryObjectStore({DEFAULT_CATALOG_KEY: entries, **objects})
    return Ej200KnowledgeBase(
        "ej200-prova",
        Ej200Catalog(store),
        tmp_path / "work",
        store,
        StructuredLayout(sp=None, dr=None),
    )


def washing_cycle() -> Cycle:
    return Cycle(
        cycle_code="XX-AA-0001",
        cycle_description="CLEANING PROVA",
        engine_model="EJ200",
        sources=[Source(manual="RN-XX-100-0001")],
        operations=[
            Operation(operation_number="010", operation_description="ACCETTAZIONE"),
            Operation(operation_number="020", operation_description="LAVAGGIO ITEM"),
        ],
    )


def results_for(tmp_path: Path, sheet: TechnicalSheet, **kb_texts: Any) -> list[Any]:
    ctx = CheckContext(
        washing_cycle(),
        rn_kb(tmp_path, **kb_texts),
        StaticMachineRegistry([]),
        EJ,
        washing=True,
        technical_sheets={1: (sheet,)},
    )
    return check_technical_sheets(ctx)


def test_the_rows_are_checked_against_the_rns_with_their_pages(tmp_path: Path) -> None:
    rows = parse_technical_sheet(sheet_document([PAGE_1])).rows
    sheet = TechnicalSheet("c.pdf", "020", rows, 1)
    missing, checked = results_for(tmp_path, sheet)
    assert missing.reason is Reason.CARTELLINO_MANCANTE  # la 010 non ha il cartellino
    assert checked.verdict is Verdict.CORRETTO, checked.rationale
    assert "RN-XX-100-0002 → RN-XX-100-0003" in checked.rationale  # il rimando seguito
    quotes = {(item.page, item.quote) for item in checked.evidence}
    assert (1, "PART NUMBER: AB12345G01 & AB12345G02") in quotes  # l'issue più recente
    assert (2, f"Clean in accordance with SP {DM}") in quotes  # sotto Cleaning


def test_a_missing_part_number_is_an_error_and_a_data_module_outside_cleaning_a_warning(
    tmp_path: Path,
) -> None:
    sheet = parse_technical_sheet(sheet_document([PAGE_2]))
    _, checked = results_for(tmp_path, sheet)
    # RN-XX-200-0002 non ha AB33333G01 e ha il data module solo sotto Examination
    assert checked.verdict is Verdict.ERRATO
    assert checked.reason is Reason.PN_ASSENTE_NELL_RN
    assert checked.rationale.startswith("Riga 1 (pag. 1): il P/N AB33333G01")


def test_a_data_module_only_outside_cleaning_is_a_warning(tmp_path: Path) -> None:
    row = SheetRow(1, 1, ("RN-XX-200-0002",), ("AB44444G01",), DM)
    _, checked = results_for(tmp_path, TechnicalSheet("c.pdf", "020", (row,), 1))
    assert checked.reason is Reason.DATA_MODULE_ASSENTE_NELL_RN
    assert "è nell'RN ma non sotto «Cleaning Procedure»" in checked.rationale


def test_an_rn_not_in_the_knowledge_is_not_checkable(tmp_path: Path) -> None:
    row = SheetRow(1, 1, ("RN-XX-777-0001",), ("AB12345G01",), DM)
    _, checked = results_for(tmp_path, TechnicalSheet("c.pdf", "020", (row,), 1))
    assert checked.reason is Reason.FONTE_ASSENTE


def test_a_sheet_without_rows_is_not_read(tmp_path: Path) -> None:
    _, checked = results_for(tmp_path, TechnicalSheet("c.pdf", "020", (), 1))
    assert checked.reason is Reason.CARTELLINO_NON_LETTO


# --- dalla stampa al frontend ---------------------------------------------------------------


def washing_deps(tmp_path: Path, cycle: Cycle) -> tuple[Dependencies, ScriptedSession]:
    path = tmp_path / "ciclo.json"
    path.write_text(cycle.model_dump_json(), encoding="utf-8")
    deps, session = make_deps("ej200", script=lambda *_: {}, cycle_path=path)
    kb = rn_kb(tmp_path)
    return Dependencies(**{**deps.__dict__, "kb": kb, "machines": StaticMachineRegistry([])}), (
        session
    )


def test_a_washing_cycle_checks_only_the_sheets(tmp_path: Path) -> None:
    from support import write_cycle_pdf

    cycle = washing_cycle()
    deps, session = washing_deps(tmp_path, cycle)
    pdf = write_cycle_pdf(tmp_path / "ciclo.pdf", cycle)
    sheet = UploadedSheet("cartellino.pdf", build_pdf(["\n".join(PAGE_1)]))
    other = UploadedSheet("altro.pdf", build_pdf(["\n".join(PAGE_1).replace(" 020 ", " 090 ")]))
    report = run_validation(RunRequest(pdf_path=pdf, technical_sheets=(sheet, other)), deps)
    by_check = {(r.check, r.target.label): r for r in report.results}
    assert by_check[(CheckName.TECHNICAL_SHEET, "020")].verdict is Verdict.CORRETTO
    assert by_check[(CheckName.TECHNICAL_SHEET, "010")].reason is Reason.CARTELLINO_MANCANTE
    for check in (CheckName.TASK_CODE, CheckName.MACHINE_TAG, CheckName.OPERATION_DESCRIPTION):
        assert by_check[(check, "020")].reason is Reason.ESCLUSO_DA_REGOLA
    assert session.planned == []  # niente modello
    payload = build_legacy_payload(report)
    first, second = payload["operations"]
    assert second["operationFeedback"].startswith("No errors found. Lavaggio: controllati solo")
    assert second["dtFeedback"] == second["operationFeedback"]
    assert first["operationFeedback"].startswith("Warning: [non controllabile] Manca il cartellino")
    assert second["taskCodeFeedback"] == "N/A - Ciclo di lavaggio: si controlla solo il cartellino."
    # il secondo cartellino è di un'operazione che il ciclo non ha: una nota, senza il nome
    assert payload["_pipeline_errors"] == ["Cartellino 2 di 2: l'operazione 090 non è nel ciclo."]


def test_sheets_of_a_cycle_that_is_not_washing_are_not_used(tmp_path: Path) -> None:
    from support import write_cycle_pdf

    cycle = washing_cycle().model_copy(update={"cycle_description": "RIPARAZIONE"})
    deps, _ = washing_deps(tmp_path, cycle)
    pdf = write_cycle_pdf(tmp_path / "ciclo.pdf", cycle)
    sheet = UploadedSheet("cartellino.pdf", build_pdf(["\n".join(PAGE_1)]))
    report = run_validation(RunRequest(pdf_path=pdf, technical_sheets=(sheet,)), deps)
    assert not [r for r in report.results if r.check is CheckName.TECHNICAL_SHEET]
    payload = build_legacy_payload(report)
    assert "dtFeedback" not in payload["operations"][0]
    # gli altri controlli girano (qui il modello finto non risponde): conta solo la nota
    assert payload["_pipeline_errors"][0] == (
        "Cartellini caricati (1) non usati: il ciclo non è di lavaggio."
    )


# --- leggi-dt: la diagnosi sul PC, senza codici ---------------------------------------------


def test_leggi_dt_prints_counts_and_shapes_without_codes(tmp_path: Path) -> None:
    from typer.testing import CliRunner

    from cycle_validation import cli

    path = tmp_path / "cartellino.pdf"
    path.write_bytes(build_pdf(["\n".join(PAGE_1), "\n".join(PAGE_2)]))
    result = CliRunner().invoke(cli.app, ["leggi-dt", str(path)])
    assert result.exit_code == 0, result.output
    assert "pagine 2, operazione 020, righe 3" in result.output
    assert "riga 1 (pag. 1): RN 1, P/N 1, data module sì, metodo A" in result.output
    assert "riga 3 (pag. 2): RN 2, P/N 2, data module spezzato, metodo B, a coppie" in (
        result.output
    )
    shapes = CliRunner().invoke(cli.app, ["leggi-dt", str(path), "--struttura", "1"])
    assert "[Operation]" in shapes.output and "[RN] [METODO]" in shapes.output
    for output in (result.output, shapes.output):
        assert "RN-XX" not in output and "AB1" not in output and "E2-" not in output
