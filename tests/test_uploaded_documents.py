"""MG260: RN, RI e RDR caricate a mano con il ciclo (4.9). Codici e testi inventati."""

import io
import threading
import time
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import pytest
from api_support import Env, ej200_deps, ej200_pdf
from ej200_fixtures import DM_A, DM_B, DM_C
from pdf_factory import build_drawn_pdf, build_pdf
from PIL import Image, ImageDraw
from test_repair_notes import make_kb

from cycle_validation.api.runner import PipelineRunner
from cycle_validation.checks.base import CheckContext
from cycle_validation.checks.repair_notes import RepairNotes
from cycle_validation.checks.task_code import check_task_codes
from cycle_validation.config import Settings, load_profile
from cycle_validation.domain.check import Reason, Usage
from cycle_validation.domain.cycle import Cycle, Operation, Source
from cycle_validation.ingest import uploaded as reading
from cycle_validation.ingest.uploaded import read_uploaded
from cycle_validation.kb.uploaded import (
    Cited,
    Identity,
    cited_documents_of,
    identify,
    marking_codes_of,
    uploaded_knowledge,
    version_of,
)
from cycle_validation.pipeline import (
    Dependencies,
    RunRequest,
    UploadedSheet,
    _with_less_time,
    run_validation,
)
from cycle_validation.report.legacy_payload import build_legacy_payload, feedback_text
from cycle_validation.services.machines import StaticMachineRegistry


@pytest.fixture(autouse=True)
def _forget() -> None:
    reading.REMEMBERED.clear()


def note(code: str, issue: str, *body: str, pages: int = 3) -> list[str]:
    """Una RN: testata con codice e issue su ogni pagina, titolo sulla prima."""
    first = [
        "CLASSIFICATION: INVENTED",
        f"REPAIR NOTE      {code}-{issue}",
        "Sheet 1/3",
        "TITLE: PULIZIA DI PROVA",
        "PART NO. AB1234G01",
        *body,
    ]
    rest = [f"{code}-{issue}\nSheet {n}/3\n1 General\nTesto di prova." for n in range(2, pages + 1)]
    return ["\n".join(first), *rest]


RN_100 = [
    "REPAIR NOTE RN-100 ISSUE 2",
    f"Data module {DM_A}: pulizia della pala.",
    "Pulire la pala con solvente tipo A.",
    f"Data module {DM_B}: ispezione della pala.",
    "Ispezionare la pala con lente 10x.",
]
EF_200 = [
    "REPAIR INSTRUCTION EF-200 ISSUE 1",
    f"Data module {DM_C}: rettifica della sede.",
    "Rettificare la sede fino al diametro 45,00 mm.",
]
RDR_300 = ["RDR NO: RDR-300", "ISSUE 1", "Deroga: la sede si rettifica a 45,00 mm massimo."]


def pdf(lines: Sequence[str]) -> bytes:
    return build_pdf(["\n".join(lines)])


def files(*documents: bytes) -> tuple[UploadedSheet, ...]:
    # i nomi dei file sono sbagliati apposta: non si guardano
    return tuple(UploadedSheet(f"RN-999-0{n}.pdf", data) for n, data in enumerate(documents, 1))


def validate(deps: Dependencies, *documents: bytes) -> Any:
    return run_validation(RunRequest(pdf_bytes=ej200_pdf(), documents=files(*documents)), deps)


def scan(text: str = "x") -> bytes:
    """Un PDF di una pagina che è solo un'immagine."""
    image = Image.new("RGB", (600, 800), "white")
    if text:
        ImageDraw.Draw(image).rectangle((50, 50, 400, 300), fill="black")
    out = io.BytesIO()
    image.save(out, format="PDF")
    return out.getvalue()


class Transcriber:
    """Al posto del modello: sempre lo stesso testo."""

    def __init__(self, text: str) -> None:
        self.text, self.calls = text, 0

    def transcribe(self, image: bytes, media_type: str) -> tuple[str, Usage]:
        self.calls += 1
        return self.text, Usage(sessions=1, input_tokens=10)


# --- riconoscere il documento ----------------------------------------------------------------


def test_the_code_comes_from_the_header_not_from_the_text() -> None:
    pages = note("RN-XX-100-0001", "07", "Vedi RN-XX-200-0002-03 e RN-XX-300-0003.")
    assert identify(pages) == Identity("RN", "RN-XX-100-0001", "07")
    # il documento citato dal ciclo è un altro: resta quello della testata
    assert identify(pages, [Cited("RN-XX-200-0002-03")]) == Identity("RN", "RN-XX-100-0001", "07")


@pytest.mark.parametrize(
    ("first", "expected"),
    [
        ("REPAIR INSTRUCTION EF11A2222-05\nRIF. RN-XX-100-0001", ("EF", "EF11A2222", "05")),
        ("RDR No: EJ11111A-02\nSD S00/11", ("RDR", "EJ11111A", "02")),
        ("RDR No.\nEJ11111A\nISSUE: 03\nPart AB1234", ("RDR", "EJ11111A", "03")),
        ("DMC: E2-A-11-22-33-00A-444A-D\nISSUE NO. 001", ("DM", "E2-A-11-22-33-00A-444A-D", "001")),
    ],
)
def test_every_kind_is_recognised(first: str, expected: tuple[str, str, str]) -> None:
    assert identify([first]) == Identity(*expected)


def test_a_code_written_with_other_separators_is_the_cited_one() -> None:
    found = identify(["REPAIR NOTE RN XX/100 0001 - 02\ntesto"], [Cited("RN-XX-100-0001-02")])
    assert found is not None
    assert (found.kind, found.issue) == ("RN", "02")


def test_the_issue_is_written_as_the_cycle_writes_it() -> None:
    assert identify(["REPAIR NOTE RN-100\nISSUE 2"], [Cited("RN-100", "02")]) == Identity(
        "RN", "RN-100", "02"
    )


def test_two_codes_on_a_par_are_not_chosen() -> None:
    assert identify(["RN-XX-100-0001\nRN-XX-200-0002\ntesto"]) is None
    assert identify(["Un documento senza codici"]) is None
    assert identify([]) is None


def test_an_issue_date_is_not_the_issue() -> None:
    found = identify(["REPAIR NOTE RN-XX-100-0001\nISSUE DATE 12/03/2020\nISS. 04"])
    assert found == Identity("RN", "RN-XX-100-0001", "04")


# --- leggere i file --------------------------------------------------------------------------


def test_a_table_keeps_its_columns() -> None:
    lines = [(50.0, y, 300.0, 0.0) for y in (700.0, 670.0, 640.0)]
    lines += [(x, 640.0, 0.0, 60.0) for x in (50.0, 150.0, 350.0)]
    text = [
        (55.0, 690.0, "RN-XX-"),
        (55.0, 678.0, "100"),
        (155.0, 690.0, "AB1234G01"),
        (55.0, 655.0, "RN-XX-200"),
        (155.0, 655.0, "AB1234G02"),
        (50.0, 600.0, "Sotto la tabella"),
    ]
    [found] = read_uploaded([build_drawn_pdf([text], [lines])], None)
    rows = found.pages[0].splitlines()
    first = rows.index("| RN-XX-100 | AB1234G01 |")
    second = rows.index("| RN-XX-200 | AB1234G02 |")
    assert first < second < rows.index("Sotto la tabella")


def test_text_and_scanned_pages_in_the_same_file() -> None:
    from pypdfium2 import PdfDocument

    mixed = PdfDocument.new()
    for data in (pdf(RN_100), scan(), scan("")):
        mixed.import_pages(PdfDocument(data))
    out = io.BytesIO()
    mixed.save(out)
    model = Transcriber("PAGINA LETTA DAL MODELLO")
    [found] = read_uploaded([out.getvalue()], model)
    # la prima dal PDF, la seconda dal modello, la terza è bianca: nessuna chiamata
    assert "solvente tipo A" in found.pages[0]
    assert found.pages[1:] == ("PAGINA LETTA DAL MODELLO", "")
    assert (model.calls, found.scanned, found.unread) == (1, 1, ())
    # rilanciato: non si rilegge
    [again] = read_uploaded([out.getvalue()], model)
    assert again.pages == found.pages and model.calls == 1 and again.usage == Usage()


def test_without_a_model_the_scanned_pages_are_said() -> None:
    [found] = read_uploaded([scan()], None)
    assert found.problem and not found.pages


def test_a_slow_model_does_not_block_the_validation() -> None:
    answered = threading.Event()

    class Slow(Transcriber):
        def transcribe(self, image: bytes, media_type: str) -> tuple[str, Usage]:
            answered.wait(10)
            return super().transcribe(image, media_type)

    began = time.monotonic()
    # un secondo: deve bastare a leggere il file buono anche con la macchina carica
    [slow, good] = read_uploaded([scan(), pdf(RN_100)], Slow("tardi"), seconds=1)
    elapsed = time.monotonic() - began
    answered.set()
    assert elapsed < 5
    assert slow.problem and good.pages


def test_broken_files_do_not_stop_the_good_ones() -> None:
    found = read_uploaded([b"", b"PK\x03\x04 zip", b"%PDF-1.4 rotto", pdf(RN_100)], None)
    assert [item.problem for item in found] == [
        "file vuoto",
        "non è un PDF",
        "PDF rovinato o protetto",
        "",
    ]


# --- la conoscenza con i soli file caricati --------------------------------------------------


def knowledge(tmp_path: Path, cited: Sequence[Cited], *documents: bytes) -> Any:
    base = make_kb(tmp_path, {"RN-ING-1": ["ingestionata"]})
    return uploaded_knowledge(base, read_uploaded(documents, None), cited)


def test_only_the_uploaded_documents_are_used(tmp_path: Path) -> None:
    known = knowledge(tmp_path, [Cited("RN-100", "2"), Cited("RN-ING-1")], pdf(RN_100))
    assert [d.key for d in known.kb.find_manuals("RN-100")] == ["RN-100-2"]
    assert known.kb.find_manuals("RN-ING-1") == []
    assert known.notes() == ["Documenti da caricare con il ciclo: RN-ING-1."]
    folder = known.kb.find_manuals("RN-100")[0].path
    assert "<!-- page 1 -->" in folder.read_text(encoding="utf-8")
    known.kb.discard()
    assert not folder.exists()


def test_same_document_twice_and_two_different_copies(tmp_path: Path) -> None:
    other = [*RN_100[:2], "Pulire la pala con solvente tipo B.", *RN_100[3:]]
    known = knowledge(tmp_path, [Cited("RN-100")], pdf(RN_100), pdf(RN_100))
    assert len(known.kb.catalog_entries()) == 1
    assert known.kb.find_manuals("RN-100")[0].uncertain == ()
    doubt = knowledge(tmp_path, [Cited("RN-100")], pdf(RN_100), pdf(other))
    assert doubt.kb.find_manuals("RN-100")[0].uncertain == ("catalog_duplicate_differs",)


def test_two_issues_and_another_issue(tmp_path: Path) -> None:
    old, new = (build_pdf(note("RN-XX-100-0001", issue)) for issue in ("06", "07"))
    known = knowledge(tmp_path, [Cited("RN-XX-100-0001-06")], new, old)
    assert [d.version for d in known.kb.find_manuals("RN-XX-100-0001-06")] == ["06"]
    # c'è solo un'altra issue: lo dice la riga della fonte, non è «da caricare»
    known = knowledge(tmp_path, [Cited("RN-XX-100-0001-06")], new)
    assert known.missing() == [] and known.notes() == []


def test_a_note_cited_by_another_note_is_not_useless(tmp_path: Path) -> None:
    first = build_pdf(note("RN-XX-100-0001", "01", "Vedi RN-XX-200-0002."))
    second = build_pdf(note("RN-XX-200-0002", "01"))
    stranger = build_pdf(note("RN-XX-900-0009", "01"))
    known = knowledge(tmp_path, [Cited("RN-XX-100-0001")], first, second, stranger)
    assert known.unused() == ["RN-XX-900-0009-01"]
    assert known.notes() == []  # non manca niente: non si dice
    known = knowledge(tmp_path, [Cited("RN-XX-100-0001"), Cited("EF-77")], first, second, stranger)
    assert known.notes() == [
        "Documenti da caricare con il ciclo: EF-77. Caricati ma non citati: RN-XX-900-0009-01."
    ]


def test_two_issues_of_a_note_keep_their_own_references(tmp_path: Path) -> None:
    """La issue 02 cita una RN; chiesta senza issue vale la 03 e la 02 è «testo non caricato»: i suoi
    rimandi, letti dopo, si devono trovare lo stesso."""
    documents = [
        build_pdf(note("RN-XX-100-0001", "02", "Vedi RN-XX-300-0003.")),
        build_pdf(note("RN-XX-100-0001", "03")),
        build_pdf(note("RN-XX-200-0002", "01", "Vedi RN-XX-100-0001-02.")),
        build_pdf(note("RN-XX-300-0003", "01")),
    ]
    for cited in (["RN-XX-100-0001", "RN-XX-200-0002"], ["RN-XX-200-0002", "RN-XX-100-0001"]):
        assert knowledge(tmp_path, [*map(Cited, cited)], *documents).unused() == []


def test_the_documents_a_cycle_cites() -> None:
    cycle = Cycle(
        engine_model="EJ200",
        sources=[Source(manual="RN-XX-100-0001-02"), Source(manual="EJ-Z999", second=True)],
        operations=[
            Operation(
                operation_number="010", operation_description="LAVARE COME DA RN-XX-200-0002"
            ),
            Operation(
                operation_number="020",
                operation_description="CONTROLLARE",
                task_codes=["RN-XX-100-0001", "E2-A-11-22-33-00A-444A-D"],
            ),
        ],
    )
    assert [item.shown for item in cited_documents_of(cycle, ["RN-XX-300-0003"])] == [
        "RN-XX-100-0001-02",
        "RN-XX-200-0002",
        "RN-XX-300-0003",
    ]


def test_the_version_changes_with_the_files_not_with_their_order() -> None:
    assert version_of([b"a", b"b"]) == version_of([b"b", b"a"]) != version_of([b"a"])


# --- tutta la validazione --------------------------------------------------------------------


def rows(report: Any) -> list[tuple[str, str, str, str]]:
    return sorted(
        (r.check.value, r.target.label, r.verdict.value, r.reason.value) for r in report.results
    )


def test_uploaded_or_ingested_the_answers_are_the_same(tmp_path: Path) -> None:
    deps = ej200_deps(tmp_path)
    ingested = run_validation(RunRequest(pdf_bytes=ej200_pdf()), deps)
    uploaded = validate(deps, pdf(RDR_300), pdf(EF_200), pdf(RN_100))
    assert rows(uploaded) == rows(ingested)
    assert uploaded.pipeline_errors == []
    assert uploaded.meta.knowledge_version == version_of([pdf(RN_100), pdf(EF_200), pdf(RDR_300)])
    # la cartella dei testi non resta sul disco
    assert not list(tmp_path.rglob("caricati/*"))


def test_a_missing_document_is_said_once_on_top(tmp_path: Path) -> None:
    report = validate(ej200_deps(tmp_path), pdf(RN_100), b"non un pdf", pdf(EF_200))
    payload = build_legacy_payload(report)
    assert payload["_pipeline_errors"] == [
        "Documenti da caricare con il ciclo: RDR-300.",
        "Documenti caricati con un problema: 2 di 3 non letto (non è un PDF).",
    ]
    [feedback] = [
        s["sourceFeedback"] for s in payload["sources"] if "RDR-300" in (s["manual"] or "")
    ]
    assert feedback == "Warning: [non controllabile] Documento non caricato: controllo non fatto."


def test_the_folder_is_removed_even_after_an_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def broken(*args: Any, **kwargs: Any) -> Any:
        assert list(tmp_path.rglob("caricati/*"))
        raise RuntimeError("guasto")

    monkeypatch.setattr("cycle_validation.pipeline.build_report", broken)
    with pytest.raises(RuntimeError):
        validate(ej200_deps(tmp_path), pdf(RN_100))
    assert not list(tmp_path.rglob("caricati/*"))


def test_two_validations_never_share_their_documents(tmp_path: Path) -> None:
    deps = ej200_deps(tmp_path)
    reports: dict[str, Any] = {}

    def run(name: str, *documents: bytes) -> None:
        reports[name] = validate(deps, *documents)

    threads = [
        threading.Thread(target=run, args=("tutti", pdf(RN_100), pdf(EF_200), pdf(RDR_300))),
        threading.Thread(target=run, args=("uno", pdf(RN_100))),
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert reports["tutti"].pipeline_errors == []
    assert "EF-200, RDR-300" in reports["uno"].pipeline_errors[0].message


def test_the_route_takes_the_documents_and_other_files_make_a_new_run(tmp_path: Path) -> None:
    deps = ej200_deps(tmp_path)
    env = Env(tmp_path, runner=PipelineRunner(lambda profile: deps))

    def post(*documents: bytes) -> Any:
        given: list[Any] = [("file", ("ciclo.pdf", ej200_pdf(), "application/pdf"))]
        given += [
            ("doc_files", (f"{n}.pdf", d, "application/pdf")) for n, d in enumerate(documents)
        ]
        answer = env.client.post(
            "/cycle_validation/ej200/upload", files=given, headers=env.auth("ej200")
        )
        assert answer.status_code == 200, answer.text
        return answer.json()["result"]["payload"]

    complete = post(pdf(RN_100), pdf(EF_200), pdf(RDR_300))
    assert complete["_pipeline_errors"] == []
    partial = post(pdf(RN_100))
    assert partial["_pipeline_errors"] == ["Documenti da caricare con il ciclo: EF-200, RDR-300."]
    assert post()["_pipeline_errors"] == []  # senza file: come prima, con quelli ingestionati


def test_too_many_files_are_refused(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("cycle_validation.api_utils.utils.MAX_FILES", 1)
    env = Env(tmp_path)
    given = [("file", ("ciclo.pdf", ej200_pdf(), "application/pdf"))]
    given += [("doc_files", (f"{n}.pdf", pdf(RN_100), "application/pdf")) for n in range(2)]
    answer = env.client.post(
        "/cycle_validation/ej200/upload", files=given, headers=env.auth("ej200")
    )
    assert answer.status_code == 413
    assert "Troppi file" in answer.json()["error"]["message"]


def test_the_marking_needs_the_report_and_its_data_module(tmp_path: Path, repo_root: Path) -> None:
    """Il codice della marcatura non è nella RDR: serve anche il data module, e si dice. Con tutti e
    due la cella segue la RDR (MG232); la risposta si legge dalle righe del PDF caricato."""
    code = "E2-A-11-22-33-00A-444A-D"
    report = build_pdf(
        [
            "RDR No. EJ11111R-01\nBrush seal",
            "EJ11111R-01\nBlend the part.\nParts to be marked with RDR No.: YES",
        ]
    )
    module = build_pdf([f"DMC: {code}\nISSUE NO. 001\nMarking of parts\nMark the part."])
    cycle = Cycle(
        engine_model="EJ200",
        sources=[Source(manual="EJ11111R-01")],
        operations=[
            Operation(
                operation_number="070",
                operation_description="MARCARE IL SEGUENTE NUMERO: EJ11111R",
                task_codes=[code],
            )
        ],
    )

    def known(*documents: bytes) -> Any:
        read = read_uploaded(documents, None)
        base = make_kb(tmp_path, {"RN-ING-1": [f"{code} marking"]})
        return uploaded_knowledge(base, read, cited_documents_of(cycle), marking_codes_of(cycle))

    assert known(report).notes() == [f"Documenti da caricare con il ciclo: {code}."]
    both = known(report, module)
    assert both.notes() == []
    profile = load_profile("ej200", repo_root / "config/profiles")
    [codes] = check_task_codes(CheckContext(cycle, both.kb, StaticMachineRegistry([]), profile))
    assert feedback_text(codes, headings=True) == (
        "No errors found. La RDR chiede la marcatura: YES (pag. 2)."
    )


def test_leggi_documenti_never_prints_the_codes(tmp_path: Path) -> None:
    from typer.testing import CliRunner

    from cycle_validation import cli

    (tmp_path / "rn-xx-100-0001-07.pdf").write_bytes(build_pdf(note("RN-XX-100-0001", "07")))
    (tmp_path / "altro.pdf").write_bytes(build_pdf(["Un foglio senza codici ma con il testo"]))
    (tmp_path / "scansione.pdf").write_bytes(scan())
    result = CliRunner().invoke(cli.app, ["leggi-documenti", str(tmp_path)])
    assert result.exit_code == 0, result.output
    assert "RN, codice uguale al nome del file, issue 07, pagine 3" in result.output
    assert "NON RICONOSCIUTO" in result.output and "NON LETTO" in result.output
    assert "Riconosciuti 1 su 3." in result.output
    assert "XX-100" not in result.output.upper()


def test_the_reading_time_is_taken_from_the_validation() -> None:
    settings = Settings()
    assert settings.agent.validation_timeout_s == 480

    def left(spent: float) -> float | None:
        return _with_less_time(settings, spent).agent.validation_timeout_s

    assert [left(0), left(240), left(1000)] == [480, 240, 120]


def test_a_neighbour_note_is_not_suggested_and_the_big_manual_is_not_asked(tmp_path: Path) -> None:
    """Due RN vicine hanno un carattere di differenza: «forse intendevi» confonderebbe."""
    note = build_pdf(["REPAIR NOTE RN-XX-100-0001-02\nPART"])
    cited = [Cited("RN-XX-100-0001"), Cited("RN-XX-100-0002"), Cited("EJ-Z999", "57")]
    base = make_kb(tmp_path, {"RN-ING-1": ["testo"]})
    known = uploaded_knowledge(base, read_uploaded([note], None), cited)
    assert known.notes() == ["Documenti da caricare con il ciclo: RN-XX-100-0002."]
    _, reason, said = RepairNotes(known.kb).resolve("RN-XX-100-0002")
    assert reason is Reason.FONTE_ASSENTE
    assert said == "RN-XX-100-0002 non è tra i documenti: va caricata."
