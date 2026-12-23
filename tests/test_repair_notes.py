"""MG258: le RN di un ciclo EJ200: P/N della stampa, codici nella RN dell'operazione, rimandi da una
RN all'altra, voce «Fonte OEM / Change / Task». MG259: la pagina nei Warning. Tutto inventato."""

from collections.abc import Sequence
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest

from cycle_validation.checks.base import CheckContext, make_result
from cycle_validation.checks.repair_notes import (
    MAX_DOCUMENTS,
    RepairNotes,
    line_of_part,
    listed_parts,
    printed_parts,
)
from cycle_validation.checks.source import check_sources
from cycle_validation.checks.task_code import check_task_codes
from cycle_validation.config import load_profile
from cycle_validation.domain.check import CheckName, CheckResult, Evidence, Reason, Target
from cycle_validation.domain.cycle import Cycle, Operation, Source
from cycle_validation.extract.pvrm320_report import parse_pvrm320_report
from cycle_validation.extract.technical_sheet import SheetRow, TechnicalSheet
from cycle_validation.ingest.pdf import PdfDocument, PdfPage
from cycle_validation.kb.ej200 import (
    DEFAULT_CATALOG_KEY,
    DEFAULT_TEXT_PREFIX,
    Ej200Catalog,
    Ej200KnowledgeBase,
)
from cycle_validation.kb.stores import InMemoryObjectStore
from cycle_validation.kb.structured import StructuredLayout
from cycle_validation.report.legacy_payload import feedback_text
from cycle_validation.services.machines import StaticMachineRegistry

CODE = "E2-A-11-22-33-01A-300B-D"
FIRST = "RN-XX-100-0001"
SECOND = "RN-XX-200-0001"
THIRD = "RN-XX-300-0001"
RDR = "EJ-0001-02"


def make_kb(tmp_path: Path, texts: dict[str, Sequence[str]]) -> Ej200KnowledgeBase:
    """Un testo per codice; ogni elemento della lista è una pagina."""
    entries: list[dict[str, Any]] = []
    objects: dict[str, Any] = {}
    for code, pages in texts.items():
        name = code.lower()
        entries.append(
            {
                "published": True,
                "partial": False,
                "code": code,
                "kind": "RN" if code.startswith("RN") else "RDR",
                "issue": "1",
                "document_id": name,
                "content_hash": f"h-{name}",
                "title": code,
            }
        )
        objects[f"{DEFAULT_TEXT_PREFIX}{name}/h-{name}.md"] = "\n".join(
            f"<!-- page {number} -->\n{text}" for number, text in enumerate(pages, 1)
        )
    store = InMemoryObjectStore({DEFAULT_CATALOG_KEY: entries, **objects})
    return Ej200KnowledgeBase(
        "ej200-prova",
        Ej200Catalog(store),
        tmp_path / "work",
        store,
        StructuredLayout(sp=None, dr=None),
    )


def context(
    tmp_path: Path,
    repo_root: Path,
    texts: dict[str, Sequence[str]],
    operation: str = "ESEGUIRE LA RIPARAZIONE",
    *,
    codes: Sequence[str] = (),
    sources: Sequence[str] = (FIRST,),
    parts: Sequence[str] = (),
) -> CheckContext:
    cycle = Cycle(
        engine_model="EJ200",
        sources=[Source(manual=name) for name in sources],
        operations=[
            Operation(
                operation_number="030", operation_description=operation, task_codes=list(codes)
            )
        ],
        part_numbers=list(parts),
    )
    return CheckContext(
        cycle=cycle,
        kb=make_kb(tmp_path, texts),
        machines=StaticMachineRegistry([]),
        profile=load_profile("ej200", repo_root / "config/profiles"),
    )


def only(results: list[CheckResult]) -> CheckResult:
    assert len(results) == 1
    return results[0]


# --- 2.3: da una RN all'altra


def test_a_code_is_found_through_other_notes(tmp_path: Path, repo_root: Path) -> None:
    texts = {
        FIRST: [f"Repair in accordance with {SECOND}."],
        SECOND: [f"See {THIRD}."],
        THIRD: ["General", f"Clean to {CODE}."],
    }
    found = only(check_task_codes(context(tmp_path, repo_root, texts, codes=[CODE])))
    assert found.reason is Reason.VERIFICATO
    assert feedback_text(found) == (
        f"No errors found. Trovato in {found.evidence[0].document_key}, pag. 2. "
        f"Rimandi seguiti: {CODE} in {FIRST} → {SECOND} → {THIRD}."
    )


def test_a_note_that_cites_many_others_still_opens_the_first_ones(tmp_path: Path) -> None:
    """Con 10 o più RN citate la ricerca si fermava alla prima, e un P/N scritto in quella dopo
    risultava assente."""
    others = [f"RN-XX-{number}-0001" for number in range(200, 215)]
    kb = make_kb(tmp_path, {FIRST: [" ".join(others)], **{name: [name] for name in others}})
    opened = [item.path[-1] for item in RepairNotes(kb).chain(FIRST)]
    assert opened == [FIRST, *others[: MAX_DOCUMENTS - 1]]


def test_a_code_in_no_note_stays_a_warning(tmp_path: Path, repo_root: Path) -> None:
    texts = {FIRST: [f"See {SECOND}."], SECOND: [f"See {FIRST}: they cite each other."]}
    found = only(check_task_codes(context(tmp_path, repo_root, texts, codes=[CODE])))
    assert found.reason is Reason.EVIDENZA_NON_TROVATA


def test_a_document_that_is_not_a_note_is_not_followed(tmp_path: Path, repo_root: Path) -> None:
    texts = {RDR: [f"See {SECOND}."], SECOND: [CODE]}
    ctx = context(tmp_path, repo_root, texts, codes=[CODE], sources=[RDR])
    assert only(check_task_codes(ctx)).reason is Reason.CODICE_IN_ALTRO_DOCUMENTO


# --- 2.2: il codice nella RN che l'operazione nomina


@pytest.mark.parametrize(
    ("operation", "first", "reason"),
    [
        (f"LAVARE SECONDO {FIRST}", "General", Reason.CODICE_NON_NELLA_RN),
        (f"LAVARE SECONDO {FIRST}", f"Clean to {CODE}", Reason.VERIFICATO),
        (f"LAVARE SECONDO {FIRST}", f"See {SECOND}", Reason.VERIFICATO),  # è nella seconda
        (f"LAVARE SECONDO {FIRST} E RDR {RDR}", "General", Reason.VERIFICATO),
        ("LAVARE IL PEZZO", "General", Reason.VERIFICATO),  # nessuna RN nominata
    ],
)
def test_the_code_is_in_the_note_of_the_operation(
    operation: str, first: str, reason: Reason, tmp_path: Path, repo_root: Path
) -> None:
    texts = {FIRST: [first], SECOND: [CODE], RDR: ["Deviation", f"Clean to {CODE}"]}
    ctx = context(tmp_path, repo_root, texts, operation, codes=[CODE], sources=[FIRST, RDR])
    found = only(check_task_codes(ctx))
    assert found.reason is reason
    if reason is Reason.CODICE_NON_NELLA_RN:
        assert feedback_text(found) == (
            f"Warning: [da guardare] L'operazione cita {FIRST}, che non scrive questo codice: "
            f"{CODE} è in {found.evidence[0].document_key}, pag. 2."
        )


# --- 2.1: il P/N della stampa e quelli della RN

LISTING = "REPAIR NOTE\nTITLE\nCASING\nPART NO.\nAB12345G01\nAB12346G01/G03\nMAINTENANCE LEVEL 3"


@pytest.mark.parametrize(
    ("part", "note", "wrong"),
    [
        ("AB99999G01", LISTING, True),
        ("AB12345G01", LISTING, False),
        ("AB12346G03", LISTING, False),  # in un elenco
        ("AB99999G01", "REPAIR NOTE\nTITLE", False),  # la RN non elenca i pezzi
        ("AB99999G01", f"{LISTING}\nSee {SECOND}", False),  # è nella RN a cui rimanda
    ],
)
def test_the_note_is_for_the_part_of_the_print(
    part: str, note: str, wrong: bool, tmp_path: Path, repo_root: Path
) -> None:
    texts = {FIRST: [note], SECOND: ["PART NO.\nAB99999G01"]}
    ctx = context(tmp_path, repo_root, texts, parts=[part])
    found = only(check_sources(ctx))
    assert (found.reason is Reason.RN_PER_ALTRO_PN) is wrong
    if wrong:
        assert feedback_text(found) == (
            f"Warning: [da guardare] {FIRST} non è indicata per il P/N AB99999G01 della stampa: "
            "vale per AB12345G01, AB12346G01."
        )


@pytest.mark.parametrize("washing", [False, True])
def test_the_part_of_the_sheet_is_used_when_the_print_has_none(
    washing: bool, tmp_path: Path, repo_root: Path
) -> None:
    row = SheetRow(number=1, page=1, rns=(), part_numbers=("AB99999G01",), data_module="")
    ctx = replace(
        context(tmp_path, repo_root, {FIRST: [LISTING]}),
        technical_sheets={
            0: (TechnicalSheet(name="c.pdf", operation="030", rows=(row,), pages=1),)
        },
        washing=washing,
    )
    found = only(check_sources(ctx))
    assert (found.reason is Reason.RN_PER_ALTRO_PN) is not washing
    assert ("AB99999G01 del DT:" in found.rationale) is not washing


def test_nothing_is_said_without_the_part_or_with_a_missing_note(
    tmp_path: Path, repo_root: Path
) -> None:
    ctx = context(tmp_path, repo_root, {FIRST: [LISTING]})
    assert only(check_sources(ctx)).reason is Reason.VERIFICATO
    ctx = context(
        tmp_path / "b", repo_root, {FIRST: [LISTING]}, parts=["AB99999G01"], sources=[FIRST, THIRD]
    )
    first, second = check_sources(ctx)
    assert first.reason is Reason.VERIFICATO  # il P/N può essere nella RN che manca
    assert second.reason is Reason.FONTE_ASSENTE


@pytest.mark.parametrize(
    ("text", "parts"),
    [
        ("PRELIEVO DEL PARTICOLARE P/N AB12345G01", ["AB12345G01"]),
        ("PARTICOLARI P/N: AB12345G01, AB12346G02 E AB12347P03", None),
        ("MARCARE IL NUOVO P/N AB12345G01", []),
        ("PROVINI P/N AB12345P01 INSIEME AL PEZZO", []),
        ("P/N ............ S/N ............", []),
        ("P/N 1234/56", []),
    ],
)
def test_the_part_is_read_from_the_print(text: str, parts: list[str] | None) -> None:
    cycle = Cycle(operations=[Operation(operation_number="010", operation_description=text)])
    expected = ["AB12345G01", "AB12346G02", "AB12347P03"] if parts is None else parts
    assert printed_parts(cycle) == expected


def test_the_listing_and_the_line_of_a_part(tmp_path: Path) -> None:
    document = RepairNotes(make_kb(tmp_path, {FIRST: [LISTING]})).resolve(FIRST)[0]
    assert document is not None
    assert listed_parts(document) == (5, ["AB12345G01", "AB12346G01"])
    assert line_of_part(document, "AB12346G03") == 7
    assert line_of_part(document, "AB12346G02") is None


# --- 2.4: «Fonte OEM», «Change», «Task» sotto l'operazione


def _print(*lines: str, drawing: str = "") -> PdfDocument:
    def row(left: str, number: str, text: str) -> str:
        return f"{left:<9}* {number:<6} * {text:<50} *"

    head = [
        "PGM PVRM320   ** CICLO DI LAVORAZIONE **",
        "CICLO : EJPR-12345-001-1   DESCR.CICLO : PROVA",
        f"DISEGNO.. {drawing}  TIPO CICLO.   R",
        "PROGETTO... EJ200 RICAMBI",
        "RIPARAZIONE : A0",
        "=" * 60,
        "TARGA    * NUM.   * DESCRIZIONE OPERAZIONE",
        "C.RESP.  * OPER   *",
        "-" * 60,
    ]
    body = [row("QQ/902", "030", lines[0]), *(row("", "", line) for line in lines[1:])]
    text = "\n".join([*head, *body, "-" * 60, "RIP: A0 OEM: EJ-X100          CHANGE: 57"])
    return PdfDocument(
        name="c.pdf", sha256="0" * 64, size_bytes=1, pages=(PdfPage(number=1, text=text),)
    )


def test_the_oem_and_the_task_under_the_operation_are_read() -> None:
    cycle = parse_pvrm320_report(
        _print(
            "LAVAGGIO DEL PEZZO",
            "Fonte OEM: EJ-X100",
            "Change...: 57",
            f"Task.....: {CODE}",
            f"Task.....: {FIRST}",
            drawing="AB12345G01",
        )
    )
    assert cycle.operations[0].task_codes == [CODE]
    assert [source.manual for source in cycle.sources] == ["EJ-X100", FIRST]
    assert cycle.part_numbers == ["AB12345G01"]


def test_another_oem_under_the_operation_is_a_source() -> None:
    cycle = parse_pvrm320_report(_print("LAVAGGIO", "Fonte OEM: EJ-X200", "Task.....: RN VARIE"))
    assert [source.manual for source in cycle.sources] == ["EJ-X100", "EJ-X200"]
    assert cycle.operations[0].task_codes == []
    assert cycle.part_numbers == []


# --- MG259 (1.4): la pagina nei Warning


def test_a_warning_says_where_to_look() -> None:
    operation = Operation(operation_number="030", operation_description="RACCORDARE")
    proof = Evidence(document_key="RN-1", page=4, heading="2.1 Blending", step="3", quote="Blend.")
    result = make_result(
        CheckName.OPERATION_DESCRIPTION,
        Target.operation(0, operation),
        Reason.EVIDENZA_NON_TROVATA,
        "Il testo non dice il raggio.",
        evidence=[proof, proof.model_copy(update={"page": 9})],
        decided_by="agent",
    )
    assert feedback_text(result).endswith("Da guardare in RN-1, pag. 4.")
    assert feedback_text(result, headings=True).endswith(
        "Da guardare in RN-1, pag. 4, «2.1 Blending», passo 3."
    )
    alone = result.model_copy(update={"evidence": ()})
    assert "Da guardare" not in feedback_text(alone)
