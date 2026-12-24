"""Il data module caricato con un ciclo di lavaggio (MG239) e gli RN che servono ai DT (MG240)."""

from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest
from pdf_factory import build_pdf
from support import write_cycle_pdf
from test_technical_sheet import (
    DM,
    DM_EXAM,
    EJ,
    PAGE_1,
    PAGE_2,
    PAGE_IT_1,
    ROW_1,
    rn_kb,
    rows_sheet,
    sheet_document,
    washing_cycle,
    washing_deps,
    washing_operation,
)

from cycle_validation.checks.base import CheckContext
from cycle_validation.checks.technical_sheet import check_technical_sheets
from cycle_validation.domain.check import CheckResult, Reason, Verdict
from cycle_validation.extract.data_module import (
    DataModule,
    describe_data_module,
    parse_data_module,
)
from cycle_validation.extract.technical_sheet import TechnicalSheet, parse_technical_sheet
from cycle_validation.kb.ej200 import DEFAULT_CATALOG_KEY, Ej200Catalog
from cycle_validation.kb.stores import InMemoryObjectStore
from cycle_validation.pipeline import (
    RunRequest,
    UploadedSheet,
    _read_modules,
    run_validation,
)
from cycle_validation.report.legacy_payload import build_legacy_payload
from cycle_validation.services.machines import StaticMachineRegistry

FOOT = ["Effectivity:  XX200, 101", DM, "UNCLASSIFIED 2023-05-05 Page 1"]
# Le pagine come sono nel data module vero: il codice in prima pagina e in fondo a ognuna, i
# data module citati nei riferimenti e nei passi
MODULE = [
    ["UNCLASSIFIED", "Standard Practices - Clean", f"DMC:   {DM}", "Issue no: 006 changed", *FOOT],
    ["Table 1 References", "E2-A-11-22-12-99E-081A-D", "E2-A-11-22-12-99E-081B-D", *FOOT],
    ["Procedure", "Method A", "1 Refer to E2-A-11-22-12-99E-081A-D.", "Use the method c.", *FOOT],
    ["METHOD B", "7 Flush the parts with hot water at a temperature > 70 C.", *FOOT],
]


def test_the_data_module_is_read() -> None:
    module = parse_data_module(sheet_document(MODULE))
    assert (module.code, module.pages) == (DM, 4)
    assert (module.engine, module.versions) == ("XX200", {"101"})
    assert module.methods == {"A", "B"}
    assert (module.rns, module.part_numbers) == (0, 0)
    # senza «DMC:» vale il codice scritto su ogni pagina, non quelli citati
    no_label = [[line for line in page if "DMC" not in line] for page in MODULE]
    assert parse_data_module(sheet_document(no_label)).code == DM
    # se due codici sono sullo stesso numero di pagine non si tira a indovinare
    assert parse_data_module(sheet_document([[DM, DM_EXAM]])).code is None


@pytest.mark.parametrize(
    ("cited", "same"),
    [(DM, True), ("E2-A-11-22-33-01A-300B-", True), (DM_EXAM, False), ("E2-A-11-", False)],
)
def test_the_code_of_the_sheet_can_be_cut(cited: str, same: bool) -> None:
    assert DataModule(DM, 1).is_cited(cited) is same


def test_the_italian_header_has_the_engine() -> None:
    page = [line.replace("XX200 MK1 ", "XX200 MK101 ") for line in PAGE_IT_1]
    sheet = parse_technical_sheet(sheet_document([page]))
    assert (sheet.engine, sheet.engine_version) == ("XX200", "101")


def checked(tmp_path: Path, sheet: TechnicalSheet, *modules: DataModule) -> CheckResult:
    ctx = CheckContext(
        washing_operation("Task : RN-XX-100-0001"),
        rn_kb(tmp_path),
        StaticMachineRegistry([]),
        EJ,
        washing=True,
        technical_sheets={1: (sheet,)},
        data_modules=modules,
    )
    return check_technical_sheets(ctx)[1]


def test_the_loaded_file_must_have_the_method_and_the_engine_of_the_sheet(tmp_path: Path) -> None:
    module = DataModule(DM, 4, "XX200", frozenset({"101"}), frozenset({"A", "B"}))
    sheet = replace(rows_sheet(replace(ROW_1, method="B")), engine="XX200", engine_version="101")
    good = checked(tmp_path, sheet, module)
    assert good.verdict is Verdict.CORRETTO, good.rationale
    assert f"File del data module controllato: {DM}." in good.rationale
    # senza il file: nessun avviso
    assert checked(tmp_path, sheet).verdict is Verdict.CORRETTO
    # il file di un altro data module non conta per questa operazione
    other = checked(tmp_path, sheet, replace(module, code=DM_EXAM, methods=frozenset()))
    assert other.verdict is Verdict.CORRETTO and "File del data module" not in other.rationale

    no_method = checked(tmp_path, sheet, replace(module, methods=frozenset({"A"})))
    assert (no_method.verdict, no_method.reason) == (
        Verdict.WARNING,
        Reason.DATA_MODULE_DA_GUARDARE,
    )
    assert "METODO B" in no_method.rationale and "solo i metodi A" in no_method.rationale
    # MG242: i file veri non scrivono metodi: non è un problema
    none_at_all = checked(tmp_path, sheet, replace(module, methods=frozenset()))
    assert none_at_all.verdict is Verdict.CORRETTO, none_at_all.rationale

    engine = checked(tmp_path, sheet, replace(module, versions=frozenset({"105"})))
    assert engine.reason is Reason.DATA_MODULE_DA_GUARDARE
    assert "è per XX200 105, il DT per XX200 101." in engine.rationale
    # senza motore nel DT o nel data module non si confronta
    unread = checked(tmp_path, replace(sheet, engine=None), replace(module, engine="YY300"))
    assert unread.verdict is Verdict.CORRETTO


def test_the_second_module_of_the_cell_counts_for_the_file(tmp_path: Path) -> None:
    """MG252: «PG100 … e a seguire PG190»: il file del secondo data module è di quella riga."""
    row = replace(ROW_1, method="B", other_modules=(DM_EXAM,))
    sheet = replace(rows_sheet(row), engine="XX200", engine_version="101")
    # il metodo della cella è quello del primo data module: sul secondo non si confronta
    second = DataModule(DM_EXAM, 4, "XX200", frozenset({"101"}), frozenset({"A"}))
    good = checked(tmp_path, sheet, second)
    assert good.verdict is Verdict.CORRETTO, good.rationale
    assert f"File del data module controllato: {DM_EXAM}." in good.rationale
    wrong = checked(tmp_path, sheet, replace(second, engine="YY300"))
    assert wrong.reason is Reason.DATA_MODULE_DA_GUARDARE
    assert "scritto nei DT: 020" in describe_data_module(second, [sheet])
    _, notes, _ = _read_modules(
        (UploadedSheet("dm.pdf", build_pdf([f"DMC: {DM_EXAM}"])),),
        washing_cycle(),
        {1: (sheet,)},
        None,
    )
    assert notes == []


def test_the_loaded_modules_from_the_pdf_to_the_answer(tmp_path: Path) -> None:
    cycle = washing_cycle()
    deps, _ = washing_deps(tmp_path, cycle)
    pdf = write_cycle_pdf(tmp_path / "ciclo.pdf", cycle)
    sheet = UploadedSheet("dt.pdf", build_pdf(["\n".join(PAGE_1)]))
    pages = ["\n".join(page) for page in MODULE]
    good = UploadedSheet("dm.pdf", build_pdf(pages))
    other = UploadedSheet("altro.pdf", build_pdf([p.replace(DM, DM_EXAM) for p in pages]))
    broken = UploadedSheet("rotto.docx", b"PK\x03\x04 non un pdf")
    request = RunRequest(
        pdf_path=pdf, technical_sheets=(sheet,), data_modules=(good, other, broken)
    )
    report = run_validation(request, deps)
    payload = build_legacy_payload(report)
    cell = payload["operations"][1]["technicalDetail"]
    assert cell.startswith("No errors found."), cell
    assert f"File del data module controllato: {DM}." in cell
    assert payload["_pipeline_errors"] == [
        "Data module 2 di 3: non lo citano né il ciclo né un DT caricato.",
        "Data module 3 di 3 non letto: non è un PDF né un'immagine (JPEG, PNG).",
    ]


def test_in_a_repair_a_module_nobody_cites_is_noted(tmp_path: Path) -> None:
    cycle = washing_cycle().model_copy(update={"cycle_description": "RIPARAZIONE PROVA"})
    deps, _ = washing_deps(tmp_path, cycle)
    pdf = write_cycle_pdf(tmp_path / "ciclo.pdf", cycle)
    module = UploadedSheet("dm.pdf", build_pdf(["\n".join(MODULE[0])]))
    report = run_validation(RunRequest(pdf_path=pdf, data_modules=(module,)), deps)
    assert build_legacy_payload(report)["_pipeline_errors"] == [
        "Data module 1 di 1: non lo citano né il ciclo né un DT caricato."
    ]


def test_the_diagnosis_of_the_modules_has_no_codes(tmp_path: Path) -> None:
    from cycle_validation.evaluation.ej200_local import diagnose_sheets

    sheet = tmp_path / "dt.pdf"
    sheet.write_bytes(build_pdf(["\n".join(PAGE_1)]))
    folder = tmp_path / "DM"
    folder.mkdir()
    (folder / "modulo.pdf").write_bytes(build_pdf(["\n".join(page) for page in MODULE]))
    lines = diagnose_sheets([sheet], rn_kb(tmp_path), modules=[folder])
    assert lines[-2:] == [
        "Data module 1 di 1",
        "  pagine 4, codice sì, motore sì, versioni 1, metodi A B, RN scritte 0, P/N scritti 0; "
        "scritto nei DT: 020",
    ]


def test_rn_dei_dt_says_which_rns_to_look_for(tmp_path: Path, monkeypatch: Any) -> None:
    from pvrm320_report_fixtures import TIMED_PRINT
    from typer.testing import CliRunner

    from cycle_validation import cli

    entry = {
        "code": "RN-XX-100-0001-07",
        "kind": "RN",
        "issue": "07",
        "document_id": "d1",
        "content_hash": "h1",
    }
    store = InMemoryObjectStore({DEFAULT_CATALOG_KEY: [entry]})
    monkeypatch.setattr(cli.ej200, "_s3_store", lambda bucket, region: store)
    monkeypatch.setattr(
        "cycle_validation.kb.ej200.Ej200Catalog",
        lambda s, pointer_key: Ej200Catalog(s),
    )
    folder = tmp_path / "DT"
    folder.mkdir()
    (folder / "020.pdf").write_bytes(build_pdf(["\n".join(PAGE_1), "\n".join(PAGE_2)]))
    pdf = tmp_path / "ciclo.pdf"
    pdf.write_bytes(build_pdf([TIMED_PRINT.replace("RN-XX-100-0001", "RN-XX-777-0001-02")]))
    args = ["rn-dei-dt", str(folder), "--bucket", "b", "--conoscenza-ej200", "k"]
    result = CliRunner().invoke(cli.app, [*args, "--ciclo", str(pdf)])
    assert result.exit_code == 0, result.output
    assert result.output.splitlines() == [
        "Cartellino 1 di 1: operazione 020, RN 4",
        "DA CERCARE E INGESTIONARE: 4",
        "  RN-XX-100-0002   (op. 020)",
        "  RN-XX-200-0001   (op. 020)",
        "  RN-XX-200-0002   (op. 020)",
        "  RN-XX-777-0001   (op. 020 solo nella stampa)",
        "GIÀ NELLA CONOSCENZA: 1",
        "  RN-XX-100-0001   (op. 020), issue 07",
    ]
    # MG245: tutti i lavaggi di una cartella; una RN di due lavaggi è scritta una volta sola
    root = tmp_path / "Lavaggi"
    for name, code in (("L1", "RN-XX-777-0001-02"), ("L2", "RN-XX-100-0002")):
        sheets = root / name / "DT"
        sheets.mkdir(parents=True)
        (sheets / "020.pdf").write_bytes(build_pdf(["\n".join(PAGE_1), "\n".join(PAGE_2)]))
        text = TIMED_PRINT.replace("RN-XX-100-0001", code)
        (root / name / "ciclo.pdf").write_bytes(build_pdf([text]))
    (root / "L2" / "ciclo.pdf").write_bytes(build_pdf(["un altro PDF"]))
    (root / "data module").mkdir()
    result = CliRunner().invoke(cli.app, ["rn-dei-dt", "--lavaggi", str(root), *args[2:]])
    assert result.exit_code == 0, result.output
    assert result.output.splitlines() == [
        "L1",
        "Cartellino 1 di 1: operazione 020, RN 4",
        "L2",
        "Cartellino 1 di 1: operazione 020, RN 4",
        "La stampa non si legge: mancano gli RN della voce «Task».",
        "DA CERCARE E INGESTIONARE: 4",
        "  RN-XX-100-0002   (L1 op. 020; L2 op. 020)",
        "  RN-XX-200-0001   (L1 op. 020; L2 op. 020)",
        "  RN-XX-200-0002   (L1 op. 020; L2 op. 020)",
        "  RN-XX-777-0001   (L1 op. 020 solo nella stampa)",
        "GIÀ NELLA CONOSCENZA: 1",
        "  RN-XX-100-0001   (L1 op. 020; L2 op. 020), issue 07",
    ]
    both = [*args, "--lavaggi", str(root)]
    assert CliRunner().invoke(cli.app, both).exit_code != 0
    empty = tmp_path / "vuota"
    empty.mkdir()
    assert CliRunner().invoke(cli.app, ["rn-dei-dt", "--lavaggi", str(empty), *args[2:]]).exit_code
    assert CliRunner().invoke(cli.app, ["rn-dei-dt", str(empty), *args[2:]]).exit_code != 0


@pytest.mark.parametrize(
    ("name", "code", "said"),
    [
        ("UnauthorizedSSOTokenError", None, "`aws sso login`"),
        ("ClientError", "ExpiredToken", "`aws sso login`"),
        ("SSLError", None, "certificati"),
        ("ClientError", "NoSuchKey", "non è dove dice il comando"),
        ("ClientError", "AccessDenied", "(AccessDenied)"),
    ],
)
def test_rn_dei_dt_says_why_the_knowledge_is_not_read(
    tmp_path: Path, monkeypatch: Any, name: str, code: str | None, said: str
) -> None:
    """MG254: il 23-12 usciva solo «SourceUnavailableError», senza dire che cosa fare."""
    from typer.testing import CliRunner

    from cycle_validation import cli
    from cycle_validation.kb.stores import S3ObjectStore

    class Client:
        def get_object(self, **_: Any) -> Any:
            error = type(name, (Exception,), {})("s3://bucket-segreto")
            if code:
                error.response = {"Error": {"Code": code}}
            raise error

    store = S3ObjectStore(Client(), "bucket-segreto")
    monkeypatch.setattr(cli.ej200, "_s3_store", lambda bucket, region: store)
    (tmp_path / "020.pdf").write_bytes(build_pdf(["\n".join(PAGE_1), "\n".join(PAGE_2)]))
    args = ["rn-dei-dt", str(tmp_path), "--bucket", "b", "--conoscenza-ej200", "k/current.json"]
    result = CliRunner().invoke(cli.app, args)
    assert result.exit_code == 1
    assert "conoscenza non letta" in result.output
    assert said in result.output
    assert "bucket-segreto" not in result.output


def test_a_marking_module_loaded_in_its_field_is_not_asked_again(tmp_path: Path) -> None:
    """MG260, MG261: il data module della marcatura vale da tutti e due i campi del frontend."""
    code = "E2-A-11-22-33-00A-444A-D"
    base = washing_cycle()
    marking = base.operations[1].model_copy(
        update={"operation_description": "MARCARE IL SEGUENTE NUMERO", "task_codes": [code]}
    )
    cycle = base.model_copy(
        update={"cycle_description": "RIPARAZIONE", "operations": [base.operations[0], marking]}
    )
    deps, _ = washing_deps(tmp_path, cycle)
    pdf = write_cycle_pdf(tmp_path / "ciclo.pdf", cycle)
    note = UploadedSheet("a.pdf", build_pdf(["REPAIR NOTE RN-XX-100-0001-08\nMark the part."]))
    module = UploadedSheet("b.pdf", build_pdf([f"DMC: {code}\nMaximum depth 0.15 mm."]))

    def notes(**files: Any) -> list[str]:
        report = run_validation(RunRequest(pdf_path=pdf, **files), deps)
        return [error.message for error in report.pipeline_errors]

    assert notes(documents=(note,)) == [f"Documenti da caricare con il ciclo: {code}."]
    assert notes(documents=(note,), data_modules=(module,)) == []
    assert notes(documents=(note, module)) == []
