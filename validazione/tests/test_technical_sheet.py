"""Il ciclo di lavaggio EJ200 (15-12): il cartellino operativo (DT) contro gli RN. Tutto
inventato: codici, P/N, nomi e date non sono veri."""

import hashlib
import io
import re
import threading
import time
from dataclasses import replace
from datetime import date
from pathlib import Path
from typing import Any

import pytest
from fakes import ScriptedSession
from kb_fixtures import PROFILES_DIR
from pdf_factory import build_pdf
from PIL import Image
from support import make_deps

from cycle_validation.checks.base import CheckContext
from cycle_validation.checks.technical_sheet import (
    check_technical_sheets,
    cleaning_sections,
    compare_with_cycle,
    diagnose_sheet,
    is_washing,
)
from cycle_validation.config import load_profile
from cycle_validation.domain.check import CheckName, Reason, Usage, Verdict
from cycle_validation.domain.cycle import Cycle, Operation, ProcessSheet, Source
from cycle_validation.extract.technical_sheet import (
    SheetRow,
    TechnicalSheet,
    describe_sheet,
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
from cycle_validation.pipeline import (
    Dependencies,
    RunRequest,
    UploadedSheet,
    _read_sheets,
    run_validation,
)
from cycle_validation.report.legacy_payload import build_legacy_payload, feedback_text
from cycle_validation.services.machines import StaticMachineRegistry

# Il lavaggio acceso anche se nel profilo si spegne.
EJ = load_profile("ej200", PROFILES_DIR).model_copy(update={"washing_words": ["CLEANING"]})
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


def results_for(
    tmp_path: Path, sheet: TechnicalSheet, cycle: Cycle | None = None, **kb_texts: Any
) -> list[Any]:
    ctx = CheckContext(
        cycle or washing_cycle(),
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
    assert "è nell'RN RN-XX-200-0002 ma non sotto «Cleaning Procedure»" in checked.rationale


def test_an_rn_not_in_the_knowledge_is_not_checkable(tmp_path: Path) -> None:
    row = SheetRow(1, 1, ("RN-XX-777-0001",), ("AB12345G01",), DM)
    _, checked = results_for(tmp_path, TechnicalSheet("c.pdf", "020", (row,), 1))
    assert checked.reason is Reason.FONTE_ASSENTE


def test_a_sheet_without_rows_is_not_read(tmp_path: Path) -> None:
    _, checked = results_for(tmp_path, TechnicalSheet("c.pdf", "020", (), 1))
    assert checked.reason is Reason.CARTELLINO_NON_LETTO


# --- il cartiglio del DT (17-12) ------------------------------------------------------------


def with_header(page: list[str], **changes: str) -> list[str]:
    """La pagina 1 con alcune righe del cartiglio cambiate (vecchia riga → nuova)."""
    return [changes.get(line, line) for line in page]


def operation_020(description: str) -> Cycle:
    cycle = washing_cycle()
    operations = [
        cycle.operations[0],
        Operation(operation_number="020", operation_description=description),
    ]
    return cycle.model_copy(update={"operations": operations})


def test_the_header_of_the_sheet_is_read() -> None:
    sheet = parse_technical_sheet(sheet_document([PAGE_1, PAGE_2]))
    assert sheet.router == "XX-AA-0001"
    assert sheet.description == "LAVAGGIO ITEM MEDIANTE PG 100"
    assert sheet.revision == "3"
    assert sheet.revision_date == date(2026, 6, 30)
    assert sheet.issue_date == date(2022, 6, 11)  # non la data della tabella Revision
    assert sheet.date == date(2026, 6, 30)  # vale la revisione
    assert sheet.attention_pages == ()
    assert describe_sheet(sheet)[1] == (
        "  cartiglio: ciclo sì, descrizione sì, revisione sì, emissione sì, revisione dopo "
        "l'emissione sì, «ATTENZIONE» no, firme non lette"
    )
    assert line_shape("TECHNICAL DATA SHEET Revision 3 del 30/06/2026") == (
        "[Revision N del data] [data]"
    )


def test_a_matching_header_says_what_it_compared(tmp_path: Path) -> None:
    sheet = parse_technical_sheet(sheet_document([PAGE_1]))
    cycle = operation_020("LAVAGGIO ITEM SECONDO DT DEL 30/06/2026")
    _, checked = results_for(tmp_path, sheet, cycle)
    assert checked.verdict is Verdict.CORRETTO, checked.rationale
    assert "DT uguale al ciclo: ciclo, data, descrizione." in checked.rationale


def test_a_sheet_of_another_cycle_is_an_error(tmp_path: Path) -> None:
    page = with_header(PAGE_1, **{"XX-AA-0001 CLEANING PROVA": "XX-AA-0099 CLEANING PROVA"})
    _, checked = results_for(tmp_path, parse_technical_sheet(sheet_document([page])))
    assert checked.verdict is Verdict.ERRATO
    assert checked.reason is Reason.DT_ALTRO_CICLO
    assert "Il DT è del ciclo XX-AA-0099, la stampa è del ciclo XX-AA-0001." in checked.rationale


def test_a_different_date_in_the_operation_is_an_error(tmp_path: Path) -> None:
    """D4 (17-12): la data scritta nel ciclo deve essere quella del DT (qui la revisione)."""
    sheet = parse_technical_sheet(sheet_document([PAGE_1]))
    _, checked = results_for(tmp_path, sheet, operation_020("LAVAGGIO ITEM DT DEL 11/06/2022"))
    assert checked.reason is Reason.DT_DATA_DIVERSA
    assert checked.verdict is Verdict.ERRATO
    assert "la data del DT è 11/06/2022, il DT è del 30/06/2026 (revisione)" in checked.rationale


def test_without_a_revision_the_issue_date_counts(tmp_path: Path) -> None:
    page = with_header(
        PAGE_1, **{"TECHNICAL DATA SHEET Revision 3 del 30/06/2026": "TECHNICAL DATA SHEET"}
    )
    sheet = parse_technical_sheet(sheet_document([page]))
    assert sheet.revision_date is None and sheet.date == date(2022, 6, 11)
    _, checked = results_for(tmp_path, sheet, operation_020("LAVAGGIO ITEM DT DEL 11.06.2022"))
    assert checked.verdict is Verdict.CORRETTO, checked.rationale


def test_header_doubts_are_warnings_to_look_at(tmp_path: Path) -> None:
    page = with_header(
        PAGE_1,
        **{
            "TECHNICAL DATA SHEET Revision 3 del 30/06/2026": "TECHNICAL DATA SHEET Revision 3 del 01/06/2022",
            "LAVAGGIO ITEM MEDIANTE PG 100": "SABBIATURA PEZZO",
            "Corpo Scatola AB12345G01 1 PG100": "ATTENZIONE: Corpo Scatola AB12345G01 1 PG100",
        },
    )
    sheet = parse_technical_sheet(sheet_document([page]))
    assert sheet.attention_pages == (1,)
    _, checked = results_for(tmp_path, sheet)
    assert checked.verdict is Verdict.WARNING
    assert checked.reason is Reason.DT_REVISIONE_DA_GUARDARE
    assert "la revisione 3 del 01/06/2022 non è successiva all'emissione del 11/06/2022" in (
        checked.rationale
    )
    assert "non ha parole in comune" in checked.rationale
    assert "ATTENZIONE" not in checked.rationale  # MG234: solo nell'OK


@pytest.mark.parametrize(
    "lines",
    [
        ["TECHNICAL DATA SHEET Revision", "3 del 30/06/2026"],
        ["TECHNICAL DATA SHEET", "Revision", "3 del 30/06/2026"],
        ["TECHNICAL DATA SHEET", "3 del 30/06/2026", "Revision"],
        ["TECHNICAL DATA SHEET Revision: 3 - 30/06/2026"],
    ],
)
def test_the_revision_is_read_wherever_it_is_in_the_header(lines: list[str]) -> None:
    """MG198: la revisione in un'altra riga non fa valere l'emissione (Error falso)."""
    sheet = parse_technical_sheet(sheet_document([[*lines, *PAGE_1[1:]]]))
    assert (sheet.revision, sheet.date) == ("3", date(2026, 6, 30))
    assert (sheet.router, sheet.issue_date) == ("XX-AA-0001", date(2022, 6, 11))


def test_an_unread_revision_is_a_warning_and_never_a_date_error(tmp_path: Path) -> None:
    sheet = parse_technical_sheet(
        sheet_document([["TECHNICAL DATA SHEET Revision 3", *PAGE_1[1:]]])
    )
    assert sheet.revision_unread and sheet.date is None
    assert "revisione non letta" in describe_sheet(sheet)[1]
    _, checked = results_for(tmp_path, sheet, operation_020("LAVAGGIO ITEM DT DEL 30/06/2026"))
    assert checked.reason is Reason.DT_REVISIONE_DA_GUARDARE
    # MG243: la stampa ha la data dell'emissione: va bene, e l'OK dice che cosa non si legge
    _, same = results_for(tmp_path, sheet, operation_020("LAVAGGIO ITEM DT DEL 11/06/2022"))
    assert same.verdict is Verdict.CORRETTO, same.rationale
    assert "la data della revisione non si legge, quella della stampa è l'emissione" in (
        same.rationale
    )
    # la revisione 0 è l'emissione
    zero = parse_technical_sheet(sheet_document([["DATA SHEET Revision 0", *PAGE_1[1:]]]))
    assert not zero.revision_unread and zero.date == date(2022, 6, 11)


def test_a_date_that_is_not_of_the_sheet_is_not_compared(tmp_path: Path) -> None:
    sheet = parse_technical_sheet(sheet_document([PAGE_1]))
    _, checked = results_for(tmp_path, sheet, operation_020("LAVAGGIO ITEM, NOTA DEL 01/02/2020"))
    assert checked.verdict is Verdict.CORRETTO, checked.rationale
    assert "DT uguale al ciclo: ciclo, descrizione." in checked.rationale


# --- dalla stampa vera (PVRM320 e PVRM340) alla risposta -------------------------------------


def washing_print(program: str, sheet_date: str) -> list[str]:
    """Una stampa EJ200 di lavaggio: la data del DT è sopra l'operazione («D.T. gg-mm-aa»)."""
    from pvrm320_report_fixtures import block, page

    body = block(["QQ/900", "RSP001"], "010", ["ACCETTAZIONE DEL PEZZO."])
    body += block(["QQ/901", "RSP002"], "020", ["LAVAGGIO ITEM SECONDO DT."], date=sheet_date)
    footer = ["RIP: A0 OEM: AA/BB/CCC".ljust(46) + "CHANGE: 0"]
    changes = {
        "TEST BLADE STAGE 1": "CLEANING PROVA",
        "MOTORE-1/MOTORE-2": "EJ200",
        "PVRM320": program,
    }
    if program == "PVRM340":
        changes |= {"CICLO :  ": "COD. CICLO :", "DESCR.CICLO": "DESCRIZIONE CICLO"}
        changes |= {"PROGETTO...": "MOTORE :"}
    text = page(1, body, footer, repair="A0", note="")
    text = re.sub(r"(?m)^(CICLO :   )\S+", r"\1XX-AA-0001", text)
    for old, new in changes.items():
        assert old in text, old
        text = text.replace(old, new)
    return [text]


@pytest.mark.parametrize("program", ["PVRM320", "PVRM340"])
@pytest.mark.parametrize(
    ("sheet_date", "verdict", "answer"),
    [
        ("30-06-26", Verdict.CORRETTO, "No errors found. Lavaggio: controllati cartellino"),
        ("11-06-22", Verdict.ERRATO, "Error found: Data del DT diversa da quella scritta"),
    ],
)
def test_a_washing_print_with_its_sheet_from_the_parser_to_the_frontend(
    tmp_path: Path, program: str, sheet_date: str, verdict: Verdict, answer: str
) -> None:
    """MG198: tutta la catena dalla stampa, senza modello: testata, «CLEANING», data del DT,
    cartellino, RN, risposta."""
    from pvrm320_report_fixtures import as_document

    from cycle_validation.extract.pvrm320_report import parse_pvrm320_report

    cycle = parse_pvrm320_report(as_document(washing_print(program, sheet_date)))
    assert (cycle.cycle_code, cycle.cycle_description) == ("XX-AA-0001", "CLEANING PROVA")
    assert [bool(op.technical_sheet_date) for op in cycle.operations] == [False, True]
    deps, session = washing_deps(tmp_path, cycle)
    pdf = tmp_path / "ciclo.pdf"
    pdf.write_bytes(build_pdf(washing_print(program, sheet_date)))
    sheet = UploadedSheet("dt.pdf", build_pdf(["\n".join(PAGE_1)]))
    report = run_validation(RunRequest(pdf_path=pdf, technical_sheets=(sheet,)), deps)
    checked = next(
        r for r in report.results if (r.check, r.target.label) == (CheckName.TECHNICAL_SHEET, "020")
    )
    assert checked.verdict is verdict, checked.rationale
    assert session.planned == []
    payload = build_legacy_payload(report)
    assert payload["operations"][1]["technicalDetail"].startswith(answer)


# --- dalla stampa al frontend ---------------------------------------------------------------


def washing_deps(tmp_path: Path, cycle: Cycle) -> tuple[Dependencies, ScriptedSession]:
    path = tmp_path / "ciclo.json"
    path.write_text(cycle.model_dump_json(), encoding="utf-8")
    deps, session = make_deps("ej200", cycle_path=path, profile_config=EJ)
    kb = rn_kb(tmp_path)
    return Dependencies(**{**deps.__dict__, "kb": kb, "machines": StaticMachineRegistry([])}), (
        session
    )


def test_the_scanned_pages_of_a_sheet_go_to_the_model_together(tmp_path: Path) -> None:
    """Quattro pagine scansionate: il modello finto risponde solo quando le ha tutte insieme."""
    from support import write_cycle_pdf

    together = threading.Barrier(4, timeout=5)

    class Transcriber:
        def transcribe(self, image: bytes, media_type: str) -> tuple[str, Usage]:
            together.wait()
            return "\n".join(PAGE_1), Usage(sessions=1)

    pages = [Image.new("RGB", (60, 80), "white") for _ in range(4)]
    scan = io.BytesIO()
    pages[0].save(scan, format="PDF", save_all=True, append_images=pages[1:])
    cycle = washing_cycle()
    deps, _ = washing_deps(tmp_path, cycle)
    deps = replace(deps, transcriber=Transcriber())
    pdf = write_cycle_pdf(tmp_path / "ciclo.pdf", cycle)
    sheet = UploadedSheet("dt.pdf", scan.getvalue())
    report = run_validation(RunRequest(pdf_path=pdf, technical_sheets=(sheet,)), deps)
    assert not report.pipeline_errors
    seen = {r.target.label for r in report.results if r.reason is Reason.CARTELLINO_MANCANTE}
    assert "010" in seen and "020" not in seen


def scanned_sheet() -> UploadedSheet:
    out = io.BytesIO()
    Image.new("RGB", (60, 80), "white").save(out, format="PDF")
    return UploadedSheet("dt.pdf", out.getvalue())


def test_more_scanned_sheets_are_read_together_and_said_in_order() -> None:
    """Quattro file insieme; le note restano nell'ordine dei file anche se finiscono a caso."""
    together = threading.Barrier(4, timeout=5)
    turns = iter(range(4))

    class Transcriber:
        def transcribe(self, image: bytes, media_type: str) -> tuple[str, Usage]:
            turn = next(turns)
            together.wait()
            time.sleep(0.02 * (4 - turn))
            return "Un foglio senza il numero dell'operazione, ma con il testo", Usage(sessions=1)

    sheets, notes, usage = _read_sheets(
        tuple(scanned_sheet() for _ in range(4)), washing_cycle(), Transcriber(), 4
    )
    assert not sheets and usage.sessions == 4
    assert [n.message.split(":")[0] for n in notes] == [
        f"Cartellino {n} di 4" for n in (1, 2, 3, 4)
    ]


def test_too_many_scanned_pages_leave_time_for_the_checks(tmp_path: Path) -> None:
    """Il tempo è uno solo per tutta la richiesta: le pagine che non ci stanno diventano note, e la
    risposta esce lo stesso."""
    from support import write_cycle_pdf

    class Slow:
        pages = 0

        def transcribe(self, image: bytes, media_type: str) -> tuple[str, Usage]:
            Slow.pages += 1
            time.sleep(0.2)
            return "\n".join(PAGE_1), Usage(sessions=1)

    cycle = washing_cycle()
    deps, _ = washing_deps(tmp_path, cycle)
    limits = {"validation_timeout_s": 1.0, "transcribe_concurrency": 1}
    agent = deps.settings.agent.model_copy(update=limits)
    settings = deps.settings.model_copy(update={"agent": agent})
    deps = replace(deps, settings=settings, transcriber=Slow())
    pdf = write_cycle_pdf(tmp_path / "ciclo.pdf", cycle)
    sheets = tuple(scanned_sheet() for _ in range(20))
    sheets = tuple(replace(s, data=s.data + b"\n%" + bytes([65 + n])) for n, s in enumerate(sheets))
    began = time.perf_counter()
    report = run_validation(RunRequest(pdf_path=pdf, technical_sheets=sheets), deps)
    assert time.perf_counter() - began < 3 and 1 <= Slow.pages <= 4  # tutte: 4 secondi
    late = [n for n in report.pipeline_errors if "il tempo per le pagine" in n.message]
    assert len(late) == 20 - Slow.pages and report.results


def test_a_washing_cycle_has_the_sheets_and_the_other_checks(tmp_path: Path) -> None:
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
    # MG236: gli altri controlli girano come in ogni ciclo, anche la descrizione con il modello
    for check in (CheckName.TASK_CODE, CheckName.MACHINE_TAG, CheckName.OPERATION_DESCRIPTION):
        assert by_check[(check, "020")].reason is not Reason.ESCLUSO_DA_REGOLA
    assert session.planned
    payload = build_legacy_payload(report)
    first, second = payload["operations"]
    assert second["technicalDetail"].startswith("No errors found. Lavaggio: controllati cartellino")
    assert first["technicalDetail"].startswith("Warning: [non controllabile] Manca il cartellino")
    assert "cartellino" not in second["operationFeedback"] + first["operationFeedback"]
    # il secondo cartellino è di un'operazione che il ciclo non ha: una nota, senza il nome
    assert payload["_pipeline_errors"] == ["Cartellino 2 di 2: l'operazione 090 non è nel ciclo."]


# --- il DT nei cicli di riparazione (MG233, 23-12) -------------------------------------------


def repair_ctx(tmp_path: Path, sheet: TechnicalSheet, description: str) -> CheckContext:
    cycle = operation_020(description).model_copy(update={"cycle_description": "RIPARAZIONE"})
    kb, machines = rn_kb(tmp_path), StaticMachineRegistry([])
    return CheckContext(cycle, kb, machines, EJ, technical_sheets={1: (sheet,)})


def test_in_a_repair_only_the_header_of_the_loaded_sheets_is_checked(tmp_path: Path) -> None:
    # PAGE_2 ha un P/N che la sua RN non ha: nel lavaggio è un Error, qui le righe non contano
    sheet = parse_technical_sheet(sheet_document([PAGE_2]))
    (checked,) = check_technical_sheets(
        repair_ctx(tmp_path, sheet, "LAVAGGIO ITEM DT DEL 30/06/2026")
    )
    assert checked.target.label == "020"  # la 010, senza DT, non ha un esito
    assert checked.verdict is Verdict.CORRETTO, checked.rationale
    assert feedback_text(checked) == (
        "No errors found. Intestazione del DT uguale al ciclo: ciclo, data, descrizione. "
        "Il contenuto del DT non si controlla."
    )


@pytest.mark.parametrize(
    ("changes", "description", "reason"),
    [
        ({}, "LAVAGGIO ITEM DT DEL 11/06/2022", Reason.DT_DATA_DIVERSA),
        (
            {"XX-AA-0001 CLEANING PROVA": "XX-AA-0099 CLEANING PROVA"},
            "LAVAGGIO ITEM",
            Reason.DT_ALTRO_CICLO,
        ),
        ({}, "ALESARE VEDI DT", Reason.DT_DESCRIZIONE_DA_GUARDARE),
        (
            {"Corpo Scatola AB12345G01 1 PG100": "ATTENZIONE: Corpo Scatola"},
            "LAVAGGIO ITEM",
            Reason.VERIFICATO,  # MG234: si dice nell'OK
        ),
    ],
)
def test_a_repair_sheet_has_the_same_header_rules(
    tmp_path: Path, changes: dict[str, str], description: str, reason: Reason
) -> None:
    sheet = parse_technical_sheet(sheet_document([with_header(PAGE_1, **changes)]))
    (checked,) = check_technical_sheets(repair_ctx(tmp_path, sheet, description))
    assert checked.reason is reason, checked.rationale


def test_a_repair_sheet_without_a_readable_header_says_so(tmp_path: Path) -> None:
    sheet = TechnicalSheet("c.pdf", "020", (), 1)
    (checked,) = check_technical_sheets(repair_ctx(tmp_path, sheet, "LAVAGGIO ITEM"))
    assert checked.reason is Reason.CARTELLINO_NON_LETTO


def test_the_sheets_of_a_repair_have_their_own_column(tmp_path: Path) -> None:
    from support import write_cycle_pdf

    cycle = washing_cycle().model_copy(update={"cycle_description": "RIPARAZIONE"})
    deps, _ = washing_deps(tmp_path, cycle)
    pdf = write_cycle_pdf(tmp_path / "ciclo.pdf", cycle)
    sheet = UploadedSheet("cartellino.pdf", build_pdf(["\n".join(PAGE_1)]))
    report = run_validation(RunRequest(pdf_path=pdf, technical_sheets=(sheet,)), deps)
    # gli altri controlli girano come sempre
    assert not [r for r in report.results if r.reason is Reason.ESCLUSO_DA_REGOLA]
    first, second = build_legacy_payload(report)["operations"]
    assert first["technicalDetail"] == "N/A"
    assert second["technicalDetail"].startswith("No errors found. Intestazione del DT uguale")
    # la descrizione tiene il suo esito: il DT sta solo nella sua colonna
    assert "Intestazione del DT" not in second["operationFeedback"]
    # senza DT la risposta è quella di prima
    plain = build_legacy_payload(run_validation(RunRequest(pdf_path=pdf), deps))
    assert all("technicalDetail" not in row for row in plain["operations"])


def test_the_diagnosis_says_which_date_of_the_sheet_the_print_writes() -> None:
    sheet = parse_technical_sheet(sheet_document([PAGE_1]))
    for written, said in (
        ("30/06/2026", "quella della revisione"),
        ("11/06/2022", "quella dell'emissione"),
        ("01/01/2020", "un'altra"),
    ):
        lines = compare_with_cycle(operation_020(f"LAVAGGIO DT DEL {written}"), sheet)
        assert lines == [
            f"  contro il ciclo: codice del ciclo uguale sì; data scritta nella 020: {said}"
        ]
    assert compare_with_cycle(operation_020("LAVAGGIO"), sheet)[0].endswith("nella 020: nessuna")
    lost = TechnicalSheet("c.pdf", "090", (), 1)
    assert compare_with_cycle(washing_cycle(), lost) == [
        "  contro il ciclo: l'operazione del DT non è nella stampa"
    ]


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
    assert "riga 3 (pag. 2): RN 2, P/N 2, data module spezzato, metodo B, scheda sì, a coppie" in (
        result.output
    )
    shapes = CliRunner().invoke(cli.app, ["leggi-dt", str(path), "--struttura", "1"])
    assert "[Operation]" in shapes.output and "[RN] [UIN] [METODO]" in shapes.output
    for output in (result.output, shapes.output):
        assert "RN-XX" not in output and "AB1" not in output and "E2-" not in output


# --- dal frontend: la rotta EJ200 /upload con i cartellini ------------------------------------


def test_the_ej200_upload_route_takes_the_sheets(tmp_path: Path) -> None:
    from api_support import Env
    from support import write_cycle_pdf

    from cycle_validation.api.runner import PipelineRunner

    cycle = washing_cycle()
    deps, _ = washing_deps(tmp_path, cycle)
    env = Env(tmp_path, runner=PipelineRunner(lambda profile: deps))
    pdf = write_cycle_pdf(tmp_path / "ciclo.pdf", cycle).read_bytes()
    files = [
        ("file", ("ciclo.pdf", pdf, "application/pdf")),
        ("dt_files", ("cartellino.pdf", build_pdf(["\n".join(PAGE_1)]), "application/pdf")),
        ("dt_files", ("vecchio.docx", b"PK\x03\x04 non un pdf", "application/octet-stream")),
        ("dm_files", ("modulo.pdf", build_pdf(["Data module di prova"]), "application/pdf")),
    ]
    response = env.client.post(
        "/cycle_validation/ej200/upload?session_id=s1", files=files, headers=env.auth("ej200")
    )
    assert response.status_code == 200, response.text
    payload = response.json()["result"]["payload"]
    first, second = payload["operations"]
    assert second["technicalDetail"].startswith("No errors found. Lavaggio: controllati cartellino")
    assert first["technicalDetail"].startswith("Warning: [non controllabile] Manca il cartellino")
    # il .docx non ferma la validazione: una nota, senza il nome del file
    assert payload["_pipeline_errors"] == [
        "Cartellino 2 di 2 non letto: non è un PDF né un'immagine (JPEG, PNG).",
        "Data module 1 di 1: il codice (DMC) non si legge.",
    ]
    # senza cartellini la rotta risponde come prima
    plain = env.client.post(
        "/cycle_validation/ej200/upload?session_id=s1",
        files=[("file", ("ciclo.pdf", pdf, "application/pdf"))],
        headers=env.auth("ej200"),
    )
    assert plain.status_code == 200, plain.text
    assert plain.json()["result"]["payload"]["operations"][1]["technicalDetail"].startswith(
        "Warning: [non controllabile] Manca il cartellino"
    )


# --- gli RN scritti in altri modi e la diagnosi sul PC --------------------------------------


def test_titles_on_one_line_or_in_tables_still_make_the_cleaning_section(tmp_path: Path) -> None:
    texts = {
        ("RN-XX-100-0001", "01"): [
            "PART NUMBER: AB12345G01",
            f"Cleaning Procedure: clean in accordance with SP {DM}",
            f"Examination Procedure: visual examination with SP {DM_EXAM}",
        ],
        ("RN-XX-200-0001", "01"): [
            "| PART NUMBER | AB22222G01 |",
            f"| 1 | Cleaning Procedure | Clean with SP {DM} |",
            f"| 2 | Examination Procedure | Visual with SP {DM_EXAM} |",
        ],
        ("RN-XX-300-0001", "01"): [
            "PART NUMBER: AB12345G01",
            f"Clean in accordance with SP {DM}",
        ],
    }
    rows = (
        SheetRow(1, 1, ("RN-XX-100-0001",), ("AB12345G01",), DM),
        SheetRow(1, 2, ("RN-XX-200-0001",), ("AB22222G01",), DM),
    )
    _, checked = results_for(tmp_path, TechnicalSheet("c.pdf", "020", rows, 1), texts=texts)
    assert checked.verdict is Verdict.CORRETTO, checked.rationale
    # il data module solo sotto Examination non vale, anche sulla stessa riga del titolo
    exam = (SheetRow(1, 1, ("RN-XX-100-0001",), ("AB12345G01",), DM_EXAM),)
    _, wrong = results_for(tmp_path, TechnicalSheet("c.pdf", "020", exam, 1), texts=texts)
    assert wrong.reason is Reason.DATA_MODULE_ASSENTE_NELL_RN
    # un RN senza il titolo lo dice
    bare = (SheetRow(1, 1, ("RN-XX-300-0001",), ("AB12345G01",), DM),)
    _, untitled = results_for(tmp_path, TechnicalSheet("c.pdf", "020", bare, 1), texts=texts)
    assert "non si trova il titolo «Cleaning Procedure»" in untitled.rationale


def test_the_diagnosis_of_the_sheets_has_no_codes(tmp_path: Path) -> None:
    from cycle_validation.evaluation.ej200_local import diagnose_sheets

    path = tmp_path / "cartellino.pdf"
    path.write_bytes(build_pdf(["\n".join(PAGE_1), "\n".join(PAGE_2)]))
    lines = diagnose_sheets([path], rn_kb(tmp_path))
    text = "\n".join(lines)
    assert lines[0] == "Cartellino 1 di 1"
    assert "riga 1: RN di 2 pagine" in text
    assert "P/N 1 su 1 (pag. 1); data module sotto Cleaning 1 su 1 (pag. 2)" in text
    assert "sotto Cleaning 1 su 1 (pag. 1, rimandi seguiti 1)" in text  # riga 2: RN 0002 → 0003
    assert "non trovato, niente di simile: riga 3 P/N 2" in text  # AB33333G01 non è nell'RN 0002
    assert "RN-XX" not in text and "AB1" not in text and "E2-" not in text
    assert "cartellino.pdf" not in text


# --- prova-ej200 --dt sul PC (S3 finto) ------------------------------------------------------


def trial(tmp_path: Path, monkeypatch: Any, *extra: str) -> Any:
    import tempfile

    from kb_fixtures import EXAMPLE_DIR, EXAMPLE_KB
    from support import write_cycle_pdf
    from typer.testing import CliRunner

    from cycle_validation import cli

    pointer = "k/ej200/current.json"
    objects: dict[str, Any] = {pointer: {"format": 1, "version": "r1", "path": "v/r1/"}}
    entries = []
    for (code, issue), lines in RN_TEXTS.items():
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
        objects[f"k/ej200/v/r1/text/{document_id}/h-{document_id}.md"] = body
    objects["k/ej200/v/r1/catalog.json"] = entries
    temp = tmp_path / "temp"
    temp.mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(temp))
    monkeypatch.setattr(cli.common, "make_session", lambda s, t: ScriptedSession(lambda *_: {}))
    monkeypatch.setattr(cli.ej200, "_s3_store", lambda b, r: InMemoryObjectStore(objects))

    def washing_on(name: str, profiles_dir: Path) -> Any:
        profile = load_profile(name, profiles_dir)
        return EJ if name == "ej200" else profile

    monkeypatch.setattr(cli.ej200, "load_profile", washing_on)
    monkeypatch.setattr(cli.common, "load_profile", washing_on)
    cycle = washing_cycle()
    cycle_json = tmp_path / "ciclo.json"
    cycle_json.write_text(cycle.model_dump_json(), encoding="utf-8")
    pdf = write_cycle_pdf(tmp_path / "ciclo.pdf", cycle)
    sheet = tmp_path / "fuori-da-git" / "cartellino.pdf"
    sheet.parent.mkdir()
    sheet.write_bytes(build_pdf(["\n".join(PAGE_1), "\n".join(PAGE_2)]))
    result = CliRunner().invoke(
        cli.app,
        [
            "prova-ej200",
            str(pdf),
            "--dt",
            str(sheet),
            *extra,
            "--bucket",
            "secchio",
            "--conoscenza-ej200",
            pointer,
            "--targhe",
            str(EXAMPLE_KB),
            "--machines",
            str(EXAMPLE_DIR / "macchine_attive.json"),
            "--cycle-json",
            str(cycle_json),
            "--cartella",
            str(tmp_path / "esiti"),
        ],
    )
    assert result.exit_code == 0, result.output
    assert list(temp.iterdir()) == []  # testi degli RN cancellati
    # i codici del catalogo escono solo come forme («RN-XX-999-9999»), come per le stampe
    for secret in ("RN-XX-1", "RN-XX-2", "AB1", "AB2", "AB3", "E2-", "cartellino", "PART NUMBER"):
        assert secret not in result.output
    return result.output


def test_prova_ej200_with_the_sheet(tmp_path: Path, monkeypatch: Any) -> None:
    output = trial(tmp_path, monkeypatch)
    print(output)
    assert "technical_sheet" in output
    assert "PN_ASSENTE_NELL_RN" in output  # riga 3: AB33333G01 non è nell'RN 0002


def test_prova_ej200_diagnosis_with_the_sheet(tmp_path: Path, monkeypatch: Any) -> None:
    output = trial(tmp_path, monkeypatch, "--diagnosi")
    print(output)
    assert "pagine 2, operazione 020, righe 3" in output
    assert "data module sotto Cleaning 1 su 1 (pag. 2)" in output


def test_the_diagnosis_says_if_the_print_is_a_washing_cycle(tmp_path: Path) -> None:
    from ej200_fixtures import make_kb, pvrm320_pages

    from cycle_validation.evaluation.ej200_local import diagnose_pdf
    from cycle_validation.extract.pvrm320 import parse_pvrm320

    kb, _ = make_kb(tmp_path / "work")
    for description, answer in (("Riparazione dimostrativa", "no"), ("CLEANING PROVA", "sì")):
        pages = [page.replace("Riparazione dimostrativa", description) for page in pvrm320_pages()]
        pdf = tmp_path / "ej.pdf"
        pdf.write_bytes(build_pdf(pages))
        lines = diagnose_pdf(pdf, kb._catalog, EJ.file_limits, parse_pvrm320, EJ.washing_words)
        assert lines[-1] == f"  ciclo di lavaggio (parola nella descrizione del ciclo): {answer}"


def test_the_sheet_date_beside_a_heading_is_read() -> None:
    """MG201 (QA, 22-12): «* FASE VITALE *   D.T. 01-02-30» sopra il numero dell'operazione."""
    from pvrm320_report_fixtures import as_document, block, page, row

    from cycle_validation.extract.pvrm320_report import parse_pvrm320_report

    lines = block(["QQ/901"], "020", ["LAVAGGIO"])[1:]
    body = [row(text="* FASE VITALE *        D.T.   01-02-30"), *lines]
    [operation] = parse_pvrm320_report(as_document([page(1, body)])).operations
    assert str(operation.technical_sheet_date) == "2030-02-01"
    assert operation.operation_description == "* FASE VITALE * LAVAGGIO"


# --- il DT in italiano e il DT contro l'operazione (MG234, 23-12) ------------------------------

DM_2 = "E2-A-11-22-33-04E-300B-D"
NUT = "AB" + "12" * 3  # due lettere e sei cifre
HEADER_IT = [
    "Motore Versione Tipo Numero Ciclo",
    "XX200 MK1 CLEANING 11AA-B02-CC1-01",
    "Parte motore Riparazione",
    "CORPO PROVA A0",
    "Data emissione Descrizione operazione Operazione",
    "20/04/2007 LAVAGGIO PARTICOLARI 020",
    "Origine Autore Controllato Foglio",
    "Tecnologie A. BIANCHI C. VERDI {sheet} di 2",
    "Particolare P/N Q.tà Scheda Immagine",
    "(RN) (U.I.N.) (S.I.N) applicabile",
]
CHANGES_IT = [
    "Cartellino di nuova edizione.",
    "D.T. AGGIORNATO PER RN-XX-900-0009 A. BIANCHI 10-06-22",
    "AGG.TO PER RN-XX-900-0008 A. BIANCHI 09/03/2022",
]
PAGE_IT_1 = [
    *[line.format(sheet=1) for line in HEADER_IT],
    "Corpo Scatola AB12345G01 1 PG100",
    f"(RN-XX-100-0001) (1234 04 167) ({DM})",
    "(1234 01 100) METODO B",
    "Vite Da AB1234-500 4 PG100",
    f"(RN-XX-100-0002) (1234 10 200) ({DM})",
    "A AB1234-900 METODO B",
    *CHANGES_IT,
]
PAGE_IT_2 = [
    *[line.format(sheet=2) for line in HEADER_IT],
    f"Dado {NUT} 1 PG100",
    f"(RN-XX-200-0001) (1234 01 100) ({DM})",
    "METODO B",
    "SEGUITA DA",
    "PG115",
    f"({DM_2})",
    *CHANGES_IT,
]


def test_the_italian_sheet_is_read() -> None:
    sheet = parse_technical_sheet(sheet_document([PAGE_IT_1, PAGE_IT_2]))
    assert (sheet.operation, sheet.router) == ("020", "11AA-B02-CC1-01")
    assert sheet.description == "LAVAGGIO PARTICOLARI"
    assert sheet.issue_date == date(2007, 4, 20)
    assert sheet.date == date(2022, 6, 10)  # la modifica più recente, non l'emissione
    assert sheet.date_kind == "ultima modifica"
    assert [(row.page, row.number, row.rns, row.part_numbers) for row in sheet.rows] == [
        (1, 1, ("RN-XX-100-0001",), ("AB12345G01",)),
        (1, 2, ("RN-XX-100-0002",), ("AB1234-500", "AB1234-900")),  # Da … A …
        (2, 3, ("RN-XX-200-0001",), (NUT,)),
    ]
    assert {row.sheet for row in sheet.rows} == {"PG100"}
    assert sheet.rows[2].followed_by == ("PG115",)  # una riga sola, conta la prima scheda
    assert sheet.rows[2].data_module == DM
    # gli RN della tabella «Modifiche» non sono nel DT
    assert sheet.rns == ("RN-XX-100-0001", "RN-XX-100-0002", "RN-XX-200-0001")
    text = "\n".join(describe_sheet(sheet))
    assert "operazione 020, righe 3" in text and "ultima modifica sì" in text
    assert "scheda sì (poi 1)" in text


@pytest.mark.parametrize("title", [[], ["Modifiche"]])
def test_changes_without_a_date_never_use_the_issue(title: list[str]) -> None:
    page = [*PAGE_IT_1[: -len(CHANGES_IT)], *title, "D.T. AGGIORNATO PER METODO"]
    sheet = parse_technical_sheet(sheet_document([page]))
    assert sheet.revision_unread and sheet.date is None
    first = parse_technical_sheet(sheet_document([PAGE_IT_1[: -len(CHANGES_IT)]]))
    assert first.date == date(2007, 4, 20) and first.date_kind == "emissione"


def test_an_alternative_sheet_is_the_same_row_and_a_new_part_is_not() -> None:
    head = [line.format(sheet=1) for line in HEADER_IT]
    alternative = [
        "Supporto AB12345G01 1 PG115",
        f"(RN-XX-100-0001) ({DM_2})",
        "se presente corrosione è consentito",
        "utilizzare PG200",
        f"({DM})",
        "ATTENZIONE: la procedura potrebbe rimuovere i rivestimenti",
    ]
    sheet = parse_technical_sheet(sheet_document([[*head, *alternative]]))
    (row,) = sheet.rows
    assert (row.sheet, row.alternatives, row.followed_by) == ("PG115", ("PG200",), ())
    # «oppure» in una nota della riga prima: il pezzo dopo ha i suoi RN e P/N, è un'altra riga
    note = [
        "Supporto AB12345G01 1 PG115",
        f"(RN-XX-100-0001) ({DM_2})",
        "SPAZZOLARE OPPURE USARE UN PANNO",
        "Corpo AB12346G01 1 PG100",
        f"(RN-XX-100-0002) ({DM})",
    ]
    rows = parse_technical_sheet(sheet_document([[*head, *note]])).rows
    assert [(row.sheet, row.rns) for row in rows] == [
        ("PG115", ("RN-XX-100-0001",)),
        ("PG100", ("RN-XX-100-0002",)),
    ]


def washing_operation(text: str, sheet: str | None = "PG 100") -> Cycle:
    """La 020 di un lavaggio con la scheda e la data del DT; la 010 è il prelievo, senza DT."""
    cycle = washing_cycle()
    operation = Operation(
        operation_number="020",
        operation_description=f"ESEGUIRE LAVAGGIO COME INDICATO NEL D.T. {text}",
        process_sheet=ProcessSheet(code=sheet) if sheet else None,
        technical_sheet_date=date(2022, 6, 10),
    )
    return cycle.model_copy(
        update={"cycle_code": "11AA-B02-CC1-01", "operations": [cycle.operations[0], operation]}
    )


def rows_sheet(*rows: SheetRow) -> TechnicalSheet:
    rns = tuple(rn for row in rows for rn in row.rns)
    return TechnicalSheet("c.pdf", "020", rows, 1, rns=rns)


ROW_1 = SheetRow(1, 1, ("RN-XX-100-0001",), ("AB12345G01",), DM, sheet="PG100")


def test_the_rns_of_the_operation_must_be_in_the_sheet(tmp_path: Path) -> None:
    text = "Fonte OEM: XX Change...: 57 Task : RN-XX-100-0001-08 Task : RN-XX-300-0001"
    _, checked = results_for(tmp_path, rows_sheet(ROW_1), washing_operation(text))
    assert checked.verdict is Verdict.ERRATO
    assert checked.reason is Reason.RN_DEL_CICLO_ASSENTE_NEL_DT
    assert "La RN RN-XX-300-0001 dell'operazione (voce «Task») non è nel DT." in checked.rationale
    assert "0001-08" not in checked.rationale  # la issue non conta
    assert "del DT non" not in checked.rationale


def test_an_rn_only_in_the_sheet_is_a_warning(tmp_path: Path) -> None:
    """MG251: l'RN del DT che l'operazione non cita."""
    other = SheetRow(1, 2, ("RN-XX-100-0002",), ("AB12346G01",), DM, sheet="PG100")
    both = rows_sheet(ROW_1, other)
    _, extra = results_for(tmp_path, both, washing_operation("Task : RN-XX-100-0001"))
    assert (extra.verdict, extra.reason) == (Verdict.WARNING, Reason.RN_DEL_DT_ASSENTE_NEL_CICLO)
    assert "La RN RN-XX-100-0002 del DT non è nell'operazione." in feedback_text(extra)
    assert "DT uguale al ciclo: scheda." in extra.rationale
    # basta che il testo dell'operazione la nomini, anche con un'altra issue
    named = washing_operation("COME DA RN-XX-100-0002-09 Task : RN-XX-100-0001")
    _, good = results_for(tmp_path, both, named)
    assert good.verdict is Verdict.CORRETTO, good.rationale
    assert "DT uguale al ciclo: RN, scheda." in good.rationale
    # l'operazione non cita nessuna RN: non si confronta
    _, none = results_for(tmp_path, both, washing_operation(""))
    assert none.verdict is Verdict.CORRETTO, none.rationale
    # una cifra diversa: lo dice già l'Error, una volta sola
    _, typo = results_for(tmp_path, rows_sheet(ROW_1), washing_operation("Task : RN-XX-300-0001"))
    assert typo.reason is Reason.RN_DEL_CICLO_ASSENTE_NEL_DT
    assert "cambia una sola cifra" in typo.rationale and "del DT non" not in typo.rationale


@pytest.mark.parametrize(
    ("text", "own", "row", "said"),
    [
        ("PG 100 POI PG 115", "PG 100", {}, "La scheda PG115 nominata"),
        ("PG 100 POI PG 115 E PG 232", "PG 100", {}, "Le schede PG115, PG232 nominate"),
        ("PG 100 POI PG 115", "PG 100", {"followed_by": ("PG115",)}, ""),
        ("PG 100 O PG 115", "PG 100", {"alternatives": ("PG115",)}, ""),
        # la riga ha già l'Error con la scheda del ciclo: non si ripete
        ("CON PG 115", "PG 115", {}, "la scheda nel DT è PG100, nell'operazione è PG 115."),
        ("CON PG 115", None, {}, "la scheda nel DT è PG100, nell'operazione è PG115."),
        ("CON PG 115", "PG 100", {"sheet": None}, ""),  # nel DT non si legge nessuna scheda
    ],
)
def test_the_sheets_named_in_the_text_must_be_in_the_sheet(
    tmp_path: Path, text: str, own: str | None, row: dict[str, Any], said: str
) -> None:
    """MG251: «con la tenuta montata: PG100, poi PG115», e nel DT la PG115 non c'è."""
    sheet = rows_sheet(replace(ROW_1, **row))
    _, checked = results_for(tmp_path, sheet, washing_operation(text, own))
    if not said:
        assert checked.verdict is Verdict.CORRETTO, checked.rationale
    elif said.startswith("La") or said.startswith("Le"):
        assert checked.reason is Reason.SCHEDA_DEL_CICLO_ASSENTE_NEL_DT
        assert checked.verdict is Verdict.WARNING
        assert said in feedback_text(checked)
        assert "uguale al ciclo" not in checked.rationale
    else:
        assert checked.reason is Reason.SCHEDA_DIVERSA_DAL_DT
        assert said in checked.rationale and "nominat" not in checked.rationale


@pytest.mark.parametrize(
    ("written", "found"),
    [
        # come li scrivono gli RN visti il 23-12: elenco, intervallo, a capo della tabella
        ("| 1 | AB12345G01 TO G05 |", True),
        ("| 1 | AB12345G02 TO AB12345G04 |", True),
        ("AB12345G01/G03", True),
        ("AB12345G01/03", True),
        ("AB12345G01, G02 AND G03", True),
        ("| AB12345<BR>G03 |", True),
        ("| AB12345G01 (PRE MOD<BR>M12345)<BR>G03 (POST MOD M12345) |", True),
        ("AB12345 G03", True),
        # non è tra quelli scritti
        ("AB12345G04 TO G08", False),
        ("AB12345G01 TO G02", False),
        ("AB12345P01 TO P05", False),
        ("AB12345G01/G02", False),
        ("AB12345G01 | G03", False),  # un'altra cella
        (f"AB12345{9}G03", False),  # un numero più lungo
        ("AB12345G01 QTY 03", False),
        ("AB12345G01 03", False),
    ],
)
def test_the_part_number_in_a_list_or_a_range(tmp_path: Path, written: str, found: bool) -> None:
    """MG252: «P01 TO P05» ha anche il P03."""
    texts = {("RN-XX-100-0001-07", "07"): [written, "1 Cleaning Procedure", f"Clean to {DM}"]}
    sheet = rows_sheet(replace(ROW_1, part_numbers=("AB12345G03",)))
    _, checked = results_for(tmp_path, sheet, washing_operation(""), texts=texts)
    expected = Reason.VERIFICATO if found else Reason.PN_ASSENTE_NELL_RN
    assert checked.reason is expected, checked.rationale


@pytest.mark.parametrize(
    ("text", "own", "reason"),
    [
        ("", "PG 100", Reason.VERIFICATO),
        ("", "PG 115", Reason.SCHEDA_DIVERSA_DAL_DT),
        ("LAVAGGIO ALTERNATIVO CON PG 100", "PG 115", Reason.VERIFICATO),  # la nomina il testo
        ("SECONDO PG 100", None, Reason.VERIFICATO),  # senza la riga SCHEDA
        ("SECONDO PG 232", None, Reason.SCHEDA_DIVERSA_DAL_DT),
        ("", None, Reason.VERIFICATO),  # nessuna scheda nel ciclo: non si confronta
    ],
)
def test_the_process_sheet_must_be_the_one_of_the_operation(
    tmp_path: Path, text: str, own: str | None, reason: Reason
) -> None:
    _, checked = results_for(tmp_path, rows_sheet(ROW_1), washing_operation(text, own))
    assert checked.reason is reason, checked.rationale
    if reason is not Reason.VERIFICATO:
        assert f"la scheda nel DT è PG100, nell'operazione è {own or 'PG232'}." in checked.rationale


def test_only_the_operations_with_a_sheet_need_it(tmp_path: Path) -> None:
    """Il prelievo e il controllo finale non hanno il DT: niente Warning."""
    ctx = CheckContext(
        washing_operation(""), rn_kb(tmp_path), StaticMachineRegistry([]), EJ, washing=True
    )
    first, second = check_technical_sheets(ctx)
    assert feedback_text(first) == "N/A"
    assert second.reason is Reason.CARTELLINO_MANCANTE


def test_the_same_problem_on_many_rows_is_said_once(tmp_path: Path) -> None:
    rows = [
        SheetRow(1, number, ("RN-XX-777-0001",), ("AB12345G01",), DM, sheet="PG100")
        for number in (1, 2, 3, 5)
    ]
    _, checked = results_for(tmp_path, rows_sheet(*rows), washing_operation(""))
    assert checked.reason is Reason.FONTE_ASSENTE
    assert checked.rationale.startswith("Righe 1-3, 5: ")
    assert checked.rationale.count("RN-XX-777-0001") == 1
    assert "DT uguale al ciclo: scheda." in checked.rationale


def test_the_cell_has_every_problem_and_the_notes(tmp_path: Path) -> None:
    text = "Task : RN-XX-300-0001"
    _, wrong = results_for(tmp_path, rows_sheet(ROW_1), washing_operation(text, "PG 115"))
    cell = feedback_text(wrong)
    assert cell.startswith("Error found: RN del ciclo non presente nel DT.")
    assert "RN-XX-300-0001" in cell and "nell'operazione è PG 115" in cell
    row = replace(ROW_1, followed_by=("PG115",))
    sheet = replace(rows_sheet(row), attention_pages=(1,))
    _, good = results_for(tmp_path, sheet, washing_operation("Task : RN-XX-100-0001"))
    cell = feedback_text(good)
    assert cell.startswith("No errors found.")
    assert "PG100 seguita da PG115." in cell
    assert "Il DT ha scritte «ATTENZIONE» (pag. 1)." in cell


def test_a_timed_print_with_its_italian_sheet_to_the_frontend(tmp_path: Path) -> None:
    from pvrm320_report_fixtures import TIMED_PRINT, as_document

    from cycle_validation.extract.pvrm320_report import parse_pvrm320_report

    cycle = parse_pvrm320_report(as_document([TIMED_PRINT]))
    assert [op.technical_sheet_date for op in cycle.operations] == [None, date(2022, 6, 10)]
    deps, _ = washing_deps(tmp_path, cycle)
    pdf = tmp_path / "ciclo.pdf"
    pdf.write_bytes(build_pdf([TIMED_PRINT]))
    first_row = PAGE_IT_1[:13]
    sheet = UploadedSheet("dt.pdf", build_pdf(["\n".join([*first_row, *CHANGES_IT])]))
    report = run_validation(RunRequest(pdf_path=pdf, technical_sheets=(sheet,)), deps)
    first, second = build_legacy_payload(report)["operations"]
    assert first["technicalDetail"] == "N/A"
    assert second["technicalDetail"].startswith("No errors found. Lavaggio:")
    assert "DT uguale al ciclo: ciclo, data, descrizione, RN, scheda." in second["technicalDetail"]


def test_the_diagnosis_counts_the_rns_and_the_sheets() -> None:
    sheet = replace(rows_sheet(ROW_1), router="11AA-B02-CC1-01", modified_date=date(2022, 6, 10))
    cycle = washing_operation("Task : RN-XX-100-0001 RN-XX-300-0001")
    assert compare_with_cycle(cycle, sheet) == [
        "  contro il ciclo: codice del ciclo uguale sì; data scritta nella 020: quella "
        "dell'ultima modifica",
        "  contro l'operazione: RN dell'operazione nel DT 1 su 2; scheda uguale in 1 righe su 1",
    ]


# --- la forma vera della 030 e della sua RN (MG235, 23-12) --------------------------------------

DM_E, DM_A = "E2-A-11-20-00-04E-251A-D", "E2-A-11-20-00-04A-251A-D"
# lo stesso cartellino: il testo cella per cella e riga per riga
BY_CELL = [
    *["Casing A/O", "Intermediate", "(RN-XX-133-1001)"],
    *["AB12345G01", "AB12346G01", "(1234 01 100)", "(1234 021)", "1"],
    *["PG115", f"({DM_E})", "UTILIZZARE SPUGNA", "NELLE ZONE AFFETTE DA", "CORROSIONE"],
    *["Nut, Shaft", "(RN-XX-136-1006)", "AB12347P01", "(1234 01 670)", "(1234 002)", "1"],
    *["PG115", f"({DM_E})", "se presente corrosione è consentito", "utilizzare", "PG200"],
    *["(E2-A-11-20-00-13A-251A-D)", "ATTENZIONE: può rimuovere i rivestimenti"],
]
BY_LINE = [
    *["PG115", f"AB12345G01 ({DM_E})", "Casing A/O AB12346G01"],
    *["Intermediate (1234 01 100) 1 UTILIZZARE SPUGNA", "(RN-XX-133-1001) (1234 021) NELLE ZONE"],
    *["PG115", f"({DM_E})", "AB12347P01"],
    *["Nut, Shaft (1234 01 670) 1 se presente corrosione è consentito"],
    *["(RN-XX-136-1006) utilizzare", "(1234 002) PG200", "(E2-A-11-20-00-13A-251A-D)"],
]


def rn_1001(module: str) -> list[str]:
    return [
        *["REPAIR NOTE RN-XX-133-1001-15", "PART NO.", "AB12345G01", "AB12346G01", "AB12399G01"],
        *["MAINTENANCE LEVEL 3", "<!-- page 2 -->", "1 General", "2 Cleaning Procedure"],
        *[f"Clean to {module}", "Loose traces are to be removed using a sponge."],
        *[f"3) Clean the Case to {module}.", "3 Examination Procedure"],
        *["Crack examination to E2-A-11-30-00-02A-351A-D"],
    ]


@pytest.mark.parametrize("table", [BY_CELL, BY_LINE])
@pytest.mark.parametrize("module", [DM_E, DM_A])
def test_the_part_numbers_and_the_data_module_are_checked_in_the_rn(
    tmp_path: Path, table: list[str], module: str
) -> None:
    head = [line.format(sheet=1) for line in HEADER_IT]
    sheet = parse_technical_sheet(sheet_document([[*head, *table, *CHANGES_IT]]))
    assert [(row.rns, row.part_numbers, row.alternatives) for row in sheet.rows] == [
        (("RN-XX-133-1001",), ("AB12345G01", "AB12346G01"), ()),
        (("RN-XX-136-1006",), ("AB12347P01",), ("PG200",)),
    ]
    texts = {
        ("RN-XX-133-1001", "15"): rn_1001(module),
        ("RN-XX-136-1006", "01"): ["AB12347P01", "2 Cleaning Procedure", f"Clean to {DM_E}"],
    }
    cycle = washing_operation("Task : RN-XX-133-1001 Task : RN-XX-136-1006", "PG 115")
    _, checked = results_for(tmp_path, sheet, cycle, texts=texts)
    if module == DM_E:
        assert checked.verdict is Verdict.CORRETTO, checked.rationale
        return
    # «04E» nel cartellino e «04A» nell'RN: non è lo stesso data module
    assert checked.reason is Reason.DATA_MODULE_ASSENTE_NELL_RN
    assert checked.verdict is Verdict.WARNING
    said = f"Riga 1 (pag. 1): il DT scrive {DM_E}, l'RN RN-XX-133-1001 scrive {DM_A}."
    assert said in feedback_text(checked)


@pytest.mark.parametrize(
    "changes",
    [
        # in fondo alla pagina: il titolo «Modifiche» è scritto in verticale, sull'ultima riga
        [
            "AGG.TO ALLA RN-XX-133-1001-10 A.BIANCHI 09/03/2022",
            "Modifiche Introduzione RN-XX-136-1006-02 – 21.01.2009 C. Verdi Ripar./Op.",
        ],
        [
            "AGG.TO ALLA RN-XX-133-1001-10 A.BIANCHI",
            "09/03/2022",
            "Introduzione RN-XX-136-1006-02 – 21.01.2009 C. Verdi",
            "Modifiche",
            "Applicabilità",
        ],
        ["Modifiche", "Introduzione RN-XX-136-1006-02 – 21.01.2009", "AGG.TO ALLA RN 09/03/2022"],
    ],
)
def test_the_date_at_the_bottom_of_the_page_is_the_latest_change(changes: list[str]) -> None:
    head = [line.format(sheet=1) for line in HEADER_IT]
    sheet = parse_technical_sheet(sheet_document([[*head, *BY_LINE, *changes]]))
    assert sheet.date == date(2022, 3, 9)  # non il 2009 né l'emissione del 2007
    assert sheet.rns == ("RN-XX-133-1001", "RN-XX-136-1006")  # senza quelli con la issue
    assert len(sheet.rows) == 2


# --- le pagine vere della 020: ogni pezzo con i suoi P/N (MG237, 23-12) -----------------------


def by_line(*parts: tuple[str, list[str]]) -> list[str]:
    """La tabella come la dà il PDF, una linea della pagina alla volta. Ogni cella è centrata
    nella sua riga: con tanti P/N la cella comincia sopra la scheda e finisce sotto il metodo."""
    lines: list[str] = []
    for rn, part_numbers in parts:
        cell = [*part_numbers, "(1234 01 668)", "(12340 003)"]
        middle = ["PG100", f"({DM_A})", "METODO B"]
        above = max(0, (len(cell) - len(middle) + 1) // 2)
        height = max(len(cell), above + len(middle))
        for index in range(height):
            words = [cell[index]] if index < len(cell) else []
            if 0 <= index - above < len(middle):
                words.append(middle[index - above])
            if index == above + 1:
                lines.append("Washer, Adjusting")
            lines.append(" ".join(words))
            if index == above + 1:
                lines.append(f"({rn})")
    return lines


ONE, TWO = ["AB12601P01"], ["Da AB12602P01", "A AB12602P06"]
FOUR = ["Da AB12633P01", "A AB12633P06", "&", "Da AB12325P01", "A AB12325P11"]
RN_9 = "RN-XX-010-1009"
NUT, NUT_2 = "AB" + "12" * 3, "AB" + "13" * 3


@pytest.mark.parametrize(
    ("parts", "counts"),
    [
        ([(RN_9, ONE), (RN_9, FOUR), (RN_9, ONE), (RN_9, TWO)], [1, 4, 1, 2]),  # pagina 1
        ([(RN_9, ONE), (RN_9, ONE), (RN_9, TWO), (RN_9, TWO)], [1, 1, 2, 2]),  # pagina 5
        (
            [
                ("RN-XX-136-1000", [NUT, NUT_2]),  # pagina 8: ogni riga ha la sua RN
                ("RN-XX-173-7003", ["AB71593P01"]),
                ("RN-XX-173-7005", ["AB74102G01", "AB74102G03"]),
                ("RN-XX-173-7006", ["AB71733P01"]),
                ("RN-XX-173-7008", ["AB71503P01"]),
            ],
            [2, 1, 2, 1, 1],
        ),
    ],
)
def test_the_part_numbers_stay_in_their_own_row(
    parts: list[tuple[str, list[str]]], counts: list[int]
) -> None:
    head = [line.format(sheet=1) for line in HEADER_IT]
    sheet = parse_technical_sheet(sheet_document([[*head, *by_line(*parts), *CHANGES_IT]]))
    assert [len(row.part_numbers) for row in sheet.rows] == counts
    assert [row.rns for row in sheet.rows] == [(rn,) for rn, _ in parts]
    for row, (_, written) in zip(sheet.rows, parts, strict=True):
        assert set(row.part_numbers) == {w.split()[-1] for w in written if w != "&"}


def test_a_long_sheet_is_told_in_one_line() -> None:
    head = [line.format(sheet=1) for line in HEADER_IT]
    parts = [(RN_9, ONE), (RN_9, FOUR), (RN_9, ONE), (RN_9, TWO)]
    page = [*head, *by_line(*parts), *CHANGES_IT]
    lines = describe_sheet(parse_technical_sheet(sheet_document([page, page])))
    assert lines[2:] == [
        "  righe 1-8 (pag. 1-2): RN 1, P/N 1 4 1 2 | 1 4 1 2, data module sì, metodo B, scheda sì"
    ]


def test_leggi_dt_takes_a_folder(tmp_path: Path) -> None:
    from typer.testing import CliRunner

    from cycle_validation import cli
    from cycle_validation.evaluation.ej200_local import diagnose_sheets

    folder = tmp_path / "DT"
    folder.mkdir()
    for name in ("b_030", "a_020"):
        (folder / f"{name}.pdf").write_bytes(build_pdf(["\n".join(PAGE_1)]))
    (folder / "appunti.txt").write_text("non è un cartellino", "utf-8")
    result = CliRunner().invoke(cli.app, ["leggi-dt", str(folder)])
    assert result.exit_code == 0, result.output
    assert "Cartellino 1 di 2" in result.output and "Cartellino 2 di 2" in result.output
    assert "a_020" not in result.output
    assert "Cartellino 2 di 2" in diagnose_sheets([folder], rn_kb(tmp_path))
    empty = tmp_path / "vuota"
    empty.mkdir()
    assert "nessun PDF" in CliRunner().invoke(cli.app, ["leggi-dt", str(empty)]).output


def test_the_diagnosis_of_many_rows_is_one_line_for_each_rn(tmp_path: Path) -> None:
    rows = tuple(
        SheetRow(1, n, ("RN-XX-100-0001",), ("AB12345G01" if n != 7 else "AB99999G01",), DM_EXAM)
        for n in range(1, 29)
    )
    lost = SheetRow(2, 29, ("RN-XX-999-0001",), ("AB12345G01",), DM)
    sheet = TechnicalSheet("c.pdf", "020", (*rows, lost, replace(lost, number=30)), 1)
    lines = diagnose_sheet(rn_kb(tmp_path), sheet)
    assert len(lines) == 2  # 30 righe del DT, due righe a schermo
    assert lines[0].startswith("  righe 1-28: RN di ")
    assert "P/N 27 su 28 (pag. 1); non trovato, niente di simile: riga 7 P/N 1" in lines[0]
    assert "data module sotto Cleaning 0 su 28" in lines[0] and "righe 1-28" in lines[0][20:]
    assert lines[1].startswith("  righe 29-30: RN non nella conoscenza")


def test_a_missing_rn_of_the_row_is_the_only_problem(tmp_path: Path) -> None:
    """MG246: due RN e un P/N, una RN non è nella conoscenza: il P/N può essere lì."""
    both = replace(ROW_1, rns=("RN-XX-100-0001", "RN-XX-777-0001"), part_numbers=("AB99999G01",))
    _, checked = results_for(tmp_path, rows_sheet(both), washing_operation(""))
    assert (checked.verdict, checked.reason) == (Verdict.WARNING, Reason.FONTE_ASSENTE)
    assert "AB99999G01" not in checked.rationale
    assert "manca una RN della riga: riga 1 P/N 1" in "\n".join(
        diagnose_sheet(rn_kb(tmp_path), rows_sheet(both))
    )
    # a coppie si sa quale RN deve averlo: lì resta un Error
    pair = replace(both, part_numbers=("AB99999G01", "AB12345G01"))
    _, wrong = results_for(tmp_path, rows_sheet(pair), washing_operation(""))
    assert wrong.reason is Reason.PN_ASSENTE_NELL_RN


@pytest.mark.parametrize(
    ("written", "said"),
    [
        ("PART NO. AB12345.G01", "c'è, scritto con altri segni"),
        ("PART NO. AB12345G02/03 E ALTRI", "c'è con un altro finale «G99/99 E xxx» (nel DT «G99»)"),
        ("PART NO. AB12346G01", "ce n'è uno con un carattere diverso"),
        ("NESSUN PEZZO", "niente di simile"),
    ],
)
def test_the_diagnosis_says_what_is_similar(tmp_path: Path, written: str, said: str) -> None:
    """MG244: senza codici, per capire da una foto perché un P/N o un data module non si trova."""
    module = DM.replace("01A", "01E")
    texts = {("RN-XX-100-0001-07", "07"): [written, "1 Cleaning Procedure", f"Clean to {DM}"]}
    row = replace(ROW_1, data_module=module)
    text = "\n".join(diagnose_sheet(rn_kb(tmp_path, texts), rows_sheet(row)))
    assert f"non trovato, {said}: riga 1 P/N 1" in text
    assert "non trovato, 01E nel DT, 01A nella RN: righe 1" in text
    assert "AB12345" not in text and DM not in text


def test_a_washing_cycle_uses_the_uploaded_notes(tmp_path: Path) -> None:
    """MG260 nel lavaggio: gli RN del DT dai file caricati; quello che manca si dice in alto."""
    from support import write_cycle_pdf

    cycle = washing_cycle()
    deps, _ = washing_deps(tmp_path, cycle)
    pdf = write_cycle_pdf(tmp_path / "ciclo.pdf", cycle)
    sheet = UploadedSheet("cartellino.pdf", build_pdf(["\n".join(PAGE_1)]))

    def note(code: str, issue: str) -> UploadedSheet:
        lines = [
            line for line in RN_TEXTS[(code, issue)] if not line.startswith(("<!--", "REPAIR NOTE"))
        ]
        first = f"REPAIR NOTE {code}-{issue}"
        return UploadedSheet("x.pdf", build_pdf(["\n".join([first, *lines])]))

    def report(*documents: UploadedSheet) -> Any:
        request = RunRequest(pdf_path=pdf, technical_sheets=(sheet,), documents=documents)
        return run_validation(request, deps)

    def cell(found: Any) -> Any:
        [result] = [
            r
            for r in found.results
            if r.check is CheckName.TECHNICAL_SHEET and r.target.label == "020"
        ]
        return result

    three = [
        note("RN-XX-100-0001", "08"),
        note("RN-XX-100-0002", "01"),
        note("RN-XX-100-0003", "01"),
    ]
    complete = report(*three)
    assert cell(complete).verdict is Verdict.CORRETTO
    assert complete.pipeline_errors == []
    partial = report(three[0])
    assert cell(partial).reason is Reason.FONTE_ASSENTE
    assert [e.message for e in partial.pipeline_errors] == [
        "Documenti da caricare con il ciclo: RN-XX-100-0002."
    ]
