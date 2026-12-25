import asyncio
from pathlib import Path
from typing import Any

import pytest
from ej200_fixtures import (
    DM_A,
    DM_C,
    RecordingStore,
    catalog_entries,
    judge,
    make_kb,
    make_store,
    pvrm320_pages,
    text_key,
    text_objects,
)
from fakes import ScriptedSession
from kb_fixtures import PROFILES_DIR
from pdf_factory import build_pdf
from support import make_deps

from cycle_validation.config import load_profile
from cycle_validation.domain.check import CheckName, Reason, Verdict
from cycle_validation.domain.cycle import Cycle, Operation, Source
from cycle_validation.errors import (
    ExtractionError,
    IngestError,
    KnowledgeError,
    SourceUnavailableError,
)
from cycle_validation.extract.pvrm320 import Pvrm320LayoutExtractor, parse_pvrm320
from cycle_validation.ingest.pdf import read_pdf_bytes
from cycle_validation.kb.ej200 import (
    DEFAULT_CATALOG_KEY,
    DEFAULT_TEXT_PREFIX,
    CatalogEntry,
    Ej200Catalog,
    Ej200KnowledgeBase,
    _latest_published,
    parse_catalog,
)
from cycle_validation.pipeline import Dependencies, RunRequest, run_validation
from cycle_validation.resolve.civil import resolve_document
from cycle_validation.services.machines import StaticMachineRegistry

EJ = load_profile("ej200", PROFILES_DIR)


def pdf_of(pages: list[str]) -> Any:
    return read_pdf_bytes(build_pdf(pages), "ej.pdf", EJ.file_limits)


# --- controlli sul file -------------------------------------------------------------------


def test_ej200_file_limits() -> None:
    assert pdf_of(pvrm320_pages()).pages
    with pytest.raises(IngestError, match="EJ200") as wrong_type:
        read_pdf_bytes(build_pdf(["Documento qualsiasi " * 10]), "x.pdf", EJ.file_limits)
    assert wrong_type.value.http_status == 422
    with pytest.raises(IngestError) as many:
        read_pdf_bytes(build_pdf(["EJ200 " * 30] * 61), "x.pdf", EJ.file_limits)
    assert many.value.http_status == 422 and "60" in str(many.value)
    with pytest.raises(IngestError) as no_header:
        read_pdf_bytes(b"x" * 200, "x.pdf", EJ.file_limits)
    assert no_header.value.http_status == 415
    small = EJ.file_limits.model_copy(update={"max_bytes": 100})
    with pytest.raises(IngestError) as big:
        read_pdf_bytes(build_pdf(pvrm320_pages()), "x.pdf", small)
    assert big.value.http_status == 413
    assert EJ.file_limits.max_bytes == 20 * 1024 * 1024


# --- estrattore PVRM320 -------------------------------------------------------------------


def test_repeated_operations_are_merged_and_notes_excluded() -> None:
    cycle = parse_pvrm320(pdf_of(pvrm320_pages()))
    assert [o.operation_number for o in cycle.operations] == ["0010", "0020"]
    second = cycle.operations[1]
    assert second.operation_description == "Rettificare la sede fino al diametro 46,00 mm."
    assert second.task_codes == [DM_C] and second.machine_tag == "TM-2002"
    first = cycle.operations[0]
    assert (
        "nota" not in first.operation_description
        and "attenzione" not in first.operation_description
    )
    assert first.task_codes == [DM_A]
    assert cycle.cycle_code == "EJ-C-001" and cycle.engine_model == "EJ200"


def test_references_become_sources_with_issue() -> None:
    cycle = parse_pvrm320(pdf_of(pvrm320_pages()))
    assert [(s.manual, s.issue) for s in cycle.sources] == [
        ("RN-100", "2"),
        ("EF-200", None),
        ("RDR-300", None),
    ]


def test_layout_errors_are_extraction_errors() -> None:
    with pytest.raises(ExtractionError, match="PVRM320"):
        parse_pvrm320(pdf_of(["EJ200 " * 30]))
    with pytest.raises(ExtractionError, match="operazione"):
        parse_pvrm320(pdf_of(["PVRM320 EJ200\nCYCLE: X\n" + "EJ200 " * 20]))
    cycle, usage = asyncio.run(Pvrm320LayoutExtractor().extract(pdf_of(pvrm320_pages())))
    assert len(cycle.operations) == 2 and usage.sessions == 0


# --- catalogo e conoscenza ----------------------------------------------------------------


def test_catalog_is_cached_for_the_ttl_and_failures_are_not_cached() -> None:
    now = {"t": 0.0}
    store = make_store()
    reads = {"n": 0}
    original = store.get_bytes

    def counting(key: str) -> bytes:
        reads["n"] += 1
        return original(key)

    store.get_bytes = counting  # type: ignore[method-assign]
    catalog = Ej200Catalog(store, ttl_s=300, clock=lambda: now["t"])
    catalog.entries()
    catalog.entries()
    assert reads["n"] == 1
    now["t"] = 301
    catalog.entries()
    assert reads["n"] == 2

    broken = Ej200Catalog(make_store([]), key="manca", clock=lambda: now["t"])
    with pytest.raises(SourceUnavailableError):
        broken.entries()
    broken._store.put("manca", catalog_entries())  # type: ignore[attr-defined]
    assert broken.entries()  # l'errore precedente non è stato memorizzato


def test_invalid_catalog_is_explicit() -> None:
    with pytest.raises(KnowledgeError, match="Catalogo"):
        parse_catalog(b"{non json")
    with pytest.raises(KnowledgeError):
        parse_catalog(b'[{"code": "X"}]')


def test_text_is_read_by_exact_document_id_and_hash(tmp_path: Path) -> None:
    kb, store = make_kb(tmp_path)
    documents = kb.find_manuals("rn-100")
    assert {d.key for d in documents} == {"RN-100-1", "RN-100-2"}
    assert store.text_reads() == [text_key("rn100-2")]
    latest = next(d for d in documents if d.version == "2")
    assert "Pulire la pala con solvente tipo A." in latest.path.read_text(encoding="utf-8")
    kb.find_manuals("RN-100")
    assert len(store.text_reads()) == 1  # materializzato una sola volta
    assert kb.find_task("RN-100", "x") is None
    assert kb.find_process_sheet("SP-1") is None
    assert kb.find_machine_tag("tm-1001") is not None
    assert kb.stats()["pubblicazioni"] == 7


def test_preload_failure_is_a_knowledge_error(tmp_path: Path) -> None:
    kb, _ = make_kb(tmp_path, store=make_store([]))
    kb._catalog._store.put("Manufacturing AI/exports/ej200_publication/catalog.json", b"[")  # type: ignore[attr-defined]
    with pytest.raises(KnowledgeError):
        kb.preload()


# --- pipeline EJ200 -----------------------------------------------------------------------


def ej_deps(
    tmp_path: Path, script: Any, cycle: Cycle, **kb_args: Any
) -> tuple[Dependencies, ScriptedSession]:
    path = tmp_path / "ciclo.json"
    path.write_text(cycle.model_dump_json(), encoding="utf-8")
    deps, session = make_deps("ej200", script=script, cycle_path=path)
    kb, _ = make_kb(tmp_path / "work", **kb_args)
    return Dependencies(
        **{**deps.__dict__, "kb": kb, "machines": StaticMachineRegistry(["TM-1001", "TM-2002"])}
    ), session


def ej_cycle(**changes: Any) -> Cycle:
    base = Cycle(
        cycle_code="EJ-C-001",
        engine_model="EJ200",
        sources=[
            Source(manual="RN-100", issue="2"),
            Source(manual="EF-200"),
            Source(manual="RDR-300"),
        ],
        operations=[
            Operation(
                operation_number="0010",
                operation_description="Pulire la pala con solvente tipo A.",
                machine_tag="TM-1001",
                task_codes=[DM_A],
            ),
            Operation(
                operation_number="0020",
                operation_description="Rettificare la sede fino al diametro 46,00 mm.",
                machine_tag="TM-2002",
                task_codes=[DM_C, "DMC-INESISTENTE"],
            ),
        ],
    )
    return base.model_copy(update=changes)


def rows(report: Any, check: CheckName) -> list[Any]:
    return [r for r in report.results if r.check is check]


def run_ej(tmp_path: Path, deps: Dependencies, cycle: Cycle) -> Any:
    from support import write_cycle_pdf

    pdf = write_cycle_pdf(tmp_path / "ej.pdf", cycle)
    return run_validation(RunRequest(pdf_path=pdf), deps)


def test_ej200_end_to_end(tmp_path: Path) -> None:
    cycle = ej_cycle()
    deps, session = ej_deps(tmp_path, judge, cycle)
    report = run_ej(tmp_path, deps, cycle)
    assert [r.reason for r in rows(report, CheckName.SOURCE)] == [Reason.VERIFICATO] * 3
    assert [r.reason for r in rows(report, CheckName.TASK_CODE)] == [
        Reason.VERIFICATO,
        Reason.EVIDENZA_NON_TROVATA,
    ]
    assert [r.reason for r in rows(report, CheckName.MACHINE_TAG)] == [Reason.VERIFICATO] * 2
    assert {r.reason for r in rows(report, CheckName.PROCESS_SHEET)} == {Reason.CAMPO_ASSENTE}
    assert [r.reason for r in rows(report, CheckName.OPERATION_DESCRIPTION)] == [
        Reason.VERIFICATO,
        Reason.CONTRADDIZIONE,
    ]
    assert report.counts.errato == 1
    assert len(session.planned) == 2


def test_process_sheets_are_not_verified_for_ej200(tmp_path: Path) -> None:
    from cycle_validation.domain.cycle import ProcessSheet

    cycle = ej_cycle()
    cycle = cycle.model_copy(
        update={
            "operations": [
                cycle.operations[0].model_copy(update={"process_sheet": ProcessSheet(code="SP-1")})
            ]
        }
    )
    deps, _ = ej_deps(tmp_path, judge, cycle)
    report = run_ej(tmp_path, deps, cycle)
    (sheet,) = rows(report, CheckName.PROCESS_SHEET)
    assert (sheet.verdict, sheet.reason) == (
        Verdict.NON_APPLICABILE,
        Reason.NON_VERIFICATO_PER_PROFILO,
    )


def test_context_prefers_rdr_then_ef_then_rn(tmp_path: Path) -> None:
    cycle = ej_cycle()
    deps, session = ej_deps(tmp_path, judge, cycle, long_document="rn100-2")
    run_ej(tmp_path, deps, cycle)
    prompt = session.requests[0].prompt
    assert prompt.index("RDR-300-1.md") < prompt.index("EF-200-1.md") < prompt.index("RN-100-2.md")


def test_long_documents_are_searched_not_truncated(tmp_path: Path) -> None:
    cycle = ej_cycle()
    deps, session = ej_deps(tmp_path, judge, cycle, long_document="rn100-2")
    run_ej(tmp_path, deps, cycle)
    request = session.requests[0]
    assert request.use_tools
    names = {p.name for p in request.allowed_files}
    assert {"RN-100-2.md", "EF-200-1.md", "RDR-300-1.md"} <= names
    text = next(p for p in request.allowed_files if p.name == "RN-100-2.md").read_text(
        encoding="utf-8"
    )
    assert text.count("\n") >= 400  # nessun troncamento a 150.000 caratteri o simili


@pytest.mark.parametrize(
    ("source", "reason"),
    [
        (Source(manual="RN-100", issue="1"), Reason.VERSIONE_DIVERSA),
        (Source(manual="RN-999"), Reason.FONTE_ASSENTE),
        (Source(manual="RN-400"), Reason.FONTE_ASSENTE),
        (Source(manual="RDR-9"), Reason.RIFERIMENTO_AMBIGUO),
    ],
)
def test_publication_states_are_warnings(tmp_path: Path, source: Source, reason: Reason) -> None:
    cycle = ej_cycle(sources=[source, Source(manual="RN-100", issue="2")])
    deps, _ = ej_deps(tmp_path, judge, cycle)
    report = run_ej(tmp_path, deps, cycle)
    first = rows(report, CheckName.SOURCE)[0]
    assert (first.verdict, first.reason) == (Verdict.WARNING, reason)


def test_an_incomplete_publication_is_not_a_warning(tmp_path: Path) -> None:
    cycle = ej_cycle(sources=[Source(manual="EF-500"), Source(manual="RN-100", issue="2")])
    deps, _ = ej_deps(tmp_path, judge, cycle)
    report = run_ej(tmp_path, deps, cycle)
    first = rows(report, CheckName.SOURCE)[0]
    assert (first.verdict, first.reason) == (Verdict.CORRETTO, Reason.VERIFICATO)
    assert "segnato come incompleto" in first.rationale


def test_without_any_available_source_operations_are_not_validated(tmp_path: Path) -> None:
    cycle = ej_cycle(sources=[Source(manual="RN-999")])
    deps, session = ej_deps(tmp_path, judge, cycle)
    report = run_ej(tmp_path, deps, cycle)
    # MG83 (28-11): la fonte assente si dice una volta, le altre righe dicono dove guardare
    assert {r.reason for r in rows(report, CheckName.OPERATION_DESCRIPTION)} <= {
        Reason.FONTE_ASSENTE,
        Reason.GIA_SEGNALATO,
    }
    assert {r.reason for r in rows(report, CheckName.TASK_CODE)} <= {
        Reason.FONTE_ASSENTE,
        Reason.GIA_SEGNALATO,
    }
    assert session.requests == []
    assert report.counts.errato == 0  # esito non superato ma senza errori di contenuto


def test_a_failed_check_is_a_warning_with_a_pipeline_error(tmp_path: Path) -> None:
    cycle = ej_cycle()
    deps, _ = ej_deps(tmp_path, lambda r, a: RuntimeError("boom"), cycle)
    report = run_ej(tmp_path, deps, cycle)
    assert {r.reason for r in rows(report, CheckName.OPERATION_DESCRIPTION)} == {
        Reason.ERRORE_TECNICO
    }
    assert len(report.pipeline_errors) == 2 and report.status.value == "parziale"


def test_extraction_discrepancies_are_reported(tmp_path: Path) -> None:
    cycle = ej_cycle()
    pdf_cycle = cycle.model_copy(
        update={"operations": [cycle.operations[0].model_copy(update={"machine_tag": "TM-OTHER"})]}
    )
    from support import write_cycle_pdf

    pdf = write_cycle_pdf(tmp_path / "ej.pdf", pdf_cycle)
    deps, _ = ej_deps(tmp_path, judge, cycle)
    report = run_validation(RunRequest(pdf_path=pdf), deps)
    integrity = rows(report, CheckName.EXTRACTION_INTEGRITY)
    assert any(r.reason is Reason.ESTRAZIONE_NON_CONFERMATA for r in integrity)
    # la targa che il PDF non riporta non può dare un esito pieno, nemmeno se è in anagrafica
    machine = rows(report, CheckName.MACHINE_TAG)[0]
    assert (machine.verdict, machine.reason) == (
        Verdict.WARNING,
        Reason.ESTRAZIONE_NON_CONFERMATA,
    )


def test_ej200_golden_set_is_concordant(tmp_path: Path) -> None:
    from golden_support import load_cases, run_golden

    golden = Path(__file__).parent / "fixtures" / "casi" / "ej200"
    cases = load_cases(golden)
    assert [c.name for c in cases] == [
        "codice_non_trovato",
        "contraddetto",
        "fonte_non_pubblicata",
        "issue_diversa",
        "pubblicazione_parziale",
        "pulito",
        "riferimento_ambiguo",
    ]

    def deps_for(case: Any) -> Dependencies:
        cycle = Cycle.model_validate_json(case.cycle_path.read_text(encoding="utf-8"))
        return ej_deps(tmp_path / case.name, judge, cycle)[0]

    for case in cases:
        (tmp_path / case.name).mkdir()
    summary = asyncio.run(run_golden(cases, deps_for))
    assert summary.concordance == 1.0, summary.render()


# --- materializzazione dei documenti --------------------------------------------------------


def test_a_new_issue_does_not_replace_the_text_another_validation_is_reading(
    tmp_path: Path,
) -> None:
    # alla scadenza del catalogo la issue 2 non è più l'ultima: il suo segnaposto non deve
    # finire nel file che una validazione in corso sta leggendo come testo completo
    now = {"t": 0.0}
    store = make_store()
    kb = Ej200KnowledgeBase(
        "v", Ej200Catalog(store, clock=lambda: now["t"]), tmp_path, store, tags=list
    )
    in_use = next(d for d in kb.find_manuals("RN-100") if d.version == "2")
    assert "Pulire la pala con solvente tipo A." in in_use.path.read_text(encoding="utf-8")

    newer = {
        "code": "RN-100",
        "kind": "RN",
        "issue": "3",
        "document_id": "rn100-3",
        "content_hash": "h-rn100-3",
        "title": "RN-100",
    }
    store.put(DEFAULT_CATALOG_KEY, [*catalog_entries(), newer])
    now["t"] = 10_000.0
    kb.find_manuals("RN-100")
    assert "Pulire la pala con solvente tipo A." in in_use.path.read_text(encoding="utf-8")


def test_concurrent_lookups_read_a_publication_text_once(tmp_path: Path) -> None:
    import threading

    started, release = threading.Event(), threading.Event()

    class SlowStore(RecordingStore):
        def get_bytes(self, key: str) -> bytes:
            data = super().get_bytes(key)
            if key.startswith(DEFAULT_TEXT_PREFIX):
                started.set()
                release.wait(5)
            return data

    store = SlowStore({DEFAULT_CATALOG_KEY: catalog_entries(), **text_objects()})
    kb = Ej200KnowledgeBase("v", Ej200Catalog(store), tmp_path, store, tags=list)
    found: list[list[Any]] = []
    workers = [
        threading.Thread(target=lambda: found.append(kb.find_manuals("EF-200"))) for _ in range(2)
    ]
    workers[0].start()
    assert started.wait(5)
    workers[1].start()
    workers[1].join(0.3)  # il secondo o aspetta il primo, o (prima) rileggeva il testo
    release.set()
    for worker in workers:
        worker.join(5)
    assert len(store.text_reads()) == 1
    assert len(found) == 2 and found[0][0].path == found[1][0].path


def test_catalog_lookup_by_code_or_reference_follows_a_reload() -> None:
    now = {"t": 0.0}
    store = make_store()
    catalog = Ej200Catalog(store, ttl_s=300, clock=lambda: now["t"])
    assert [entry.issue for entry in catalog.find(" rn - 100 ")] == [
        "1",
        "2",
    ]  # ordine del catalogo
    assert {entry.code for entry in catalog.find("RDR-9")} == {"RDR-9A", "RDR-9B"}
    assert catalog.find("RN-999") == []

    added = {"code": "RN-999", "kind": "RN", "document_id": "d", "content_hash": "h"}
    store.put(DEFAULT_CATALOG_KEY, [*catalog_entries(), added])
    assert catalog.find("RN-999") == []  # entro il TTL vale il catalogo in memoria
    now["t"] = 301
    assert [entry.code for entry in catalog.find("rn-999")] == ["RN-999"]


def test_unreadable_machine_data_during_a_check_is_a_source_failure(tmp_path: Path) -> None:
    # la conoscenza civile si rompe dopo l'avvio: la targa non è "non trovata", è non verificabile
    def broken() -> list[Any]:
        raise KnowledgeError("targhe non leggibili")

    store = make_store()
    kb = Ej200KnowledgeBase("v", Ej200Catalog(store), tmp_path, store, tags=broken)
    with pytest.raises(SourceUnavailableError):
        kb.find_machine_tag("TM-1001")
    assert kb.find_dr_recommendations("SN-1") == []


def test_a_reference_with_the_issue_attached_finds_that_issue(tmp_path: Path) -> None:
    # Il catalogo ha codice e issue separati (RN-100, issue 1 e 2): il ciclo può citare
    # `RN-100-1`, oppure `RN-100-01`.
    kb, _ = make_kb(tmp_path)
    for name in ("RN-100-1", "rn-100-01", "RN-100 - 1"):
        assert [d.key for d in kb.find_manuals(name)] == ["RN-100-1"], name
    assert kb.find_manuals("RN-100-9") == []  # issue che non c'è: niente
    assert kb.find_manuals("RN-999-1") == []
    resolution = resolve_document("RN-100-1", kb)
    assert resolution.document is not None and resolution.document.version == "1"


def _published_entry(code: str, issue: str, document_id: str, references: list[str]) -> dict:
    """Voce come la scrive il catalogo pubblicato: la issue è anche dentro `code`."""
    return {
        "code": code,
        "kind": "RDR",
        "issue": issue,
        "document_id": document_id,
        "content_hash": f"h-{document_id}",
        "title": code,
        "published": True,
        "partial": False,
        "references": references,
    }


def test_the_issues_of_a_publication_written_inside_the_code_are_one_publication(
    tmp_path: Path,
) -> None:
    entries = [
        _published_entry("EJ00001L-01", "01", "doc-l-01", ["EJ00001"]),
        _published_entry("EJ00001L-02", "02", "doc-l-02", ["EJ00001"]),
        _published_entry("EJ00002R-01", "01", "doc-r-01", ["EJ00002"]),
    ]
    store = make_store(entries)
    for item in entries:
        store.put_bytes(
            f"{DEFAULT_TEXT_PREFIX}{item['document_id']}/{item['content_hash']}.md",
            b"<!-- page 1 -->\nTesto di prova.\n",
        )
    kb, _ = make_kb(tmp_path, store=store)
    # con o senza issue, con o senza la lettera: la stessa pubblicazione, la issue più recente
    for name in ("EJ00001", "EJ00001L", "EJ00001L-02"):
        resolution = resolve_document(name, kb)
        assert resolution.document is not None, name
        assert (resolution.document.key, resolution.problem) == ("EJ00001L-02", None), name
    cited = resolve_document("EJ00001L-01", kb)
    assert cited.document is not None and cited.document.key == "EJ00001L-01"
    assert resolve_document("EJ00002R-01", kb).document is not None
    assert resolve_document("EJ00002R", kb).document is not None


def test_uncertainty_written_with_the_issue_inside_the_code_still_matches() -> None:
    import json

    from cycle_validation.kb.ej200 import with_uncertainty

    entries = parse_catalog(
        json.dumps([_published_entry("EJ00001L-02", "02", "doc-l-02", [])]).encode()
    )
    doubts = {
        "format": 1,
        "catalog": [
            {"code": "EJ00001L-02", "issue": "02", "document_id": "doc-l-02", "reasons": ["x"]}
        ],
    }
    (entry,) = with_uncertainty(entries, json.dumps(doubts).encode())
    assert (entry.code, entry.key, entry.uncertain) == ("EJ00001L", "EJ00001L-02", ("x",))


def test_citing_an_older_issue_is_a_warning_and_the_cited_issue_is_kept(tmp_path: Path) -> None:
    # Il catalogo ha RN-100 issue 1 e 2. Chi cita la 1 riceve un avviso; il confronto resta
    # sulla issue citata. Chi cita la più recente, o il codice senza issue, nessun avviso.
    from cycle_validation.checks.base import CheckContext
    from cycle_validation.checks.source import check_sources

    kb, _ = make_kb(tmp_path)
    cycle = Cycle(
        engine_model="EJ200",
        sources=[Source(manual="RN-100-1"), Source(manual="RN-100-2"), Source(manual="RN-100")],
    )
    ctx = CheckContext(
        cycle=cycle,
        kb=kb,
        machines=StaticMachineRegistry(["TM-1001"]),
        profile=load_profile("ej200", PROFILES_DIR),
    )
    old, latest, bare = check_sources(ctx)
    assert (old.reason, old.verdict) == (Reason.VERSIONE_DIVERSA, Verdict.WARNING)
    assert "issue 1 di RN-100" in old.rationale and "issue 2, più recente" in old.rationale
    assert old.evidence[0].document_key == "RN-100-1"
    assert (latest.reason, bare.reason) == (Reason.VERIFICATO, Reason.VERIFICATO)


def test_a_source_one_character_away_suggests_the_catalog_code(tmp_path: Path) -> None:
    """MG91: la fonte che non c'è ma differisce di un carattere da un codice del catalogo
    resta WARNING FONTE_ASSENTE, e la spiegazione dice «forse intendevi…». `prova-ej200`
    scrive solo «codice simile», mai il codice."""
    from cycle_validation.domain.check import similar_hint
    from cycle_validation.evaluation.ej200_local import outcome_of

    cycle = ej_cycle(sources=[Source(manual="RN-1000"), Source(manual="RN-100", issue="2")])
    deps, _ = ej_deps(tmp_path, judge, cycle)
    report = run_ej(tmp_path, deps, cycle)
    first = rows(report, CheckName.SOURCE)[0]
    assert (first.verdict, first.reason) == (Verdict.WARNING, Reason.FONTE_ASSENTE)
    assert first.rationale == (
        "Il riferimento RN-1000 non è nella knowledge base. Forse intendevi RN-100? "
        "Differisce di un carattere: da controllare."
    )
    assert similar_hint(first)
    screen = outcome_of("abcd1234", report)
    assert "WARNING da guardare · source · FONTE_ASSENTE · codice simile" in screen.reasons
    assert not any("RN-100" in line for line in [*screen.rows, *screen.reasons])
    # 1-12: anche l'intestazione lo conta tra i «da guardare» (prima: «non controllabili»)
    shown = sum(" WARNING da guardare " in line for line in screen.rows)
    assert report.counts.warning_da_guardare == screen.da_guardare == shown
    assert screen.non_controllabili == sum(
        " WARNING non controllabile " in line for line in screen.rows
    )

    far = ej_cycle(sources=[Source(manual="RN-777"), Source(manual="RN-100", issue="2")])
    deps, _ = ej_deps(tmp_path, judge, far)
    alone = rows(run_ej(tmp_path, deps, far), CheckName.SOURCE)[0]
    assert alone.rationale == "Il riferimento RN-777 non è nella knowledge base."
    # nel frontend: da guardare (forse un codice scritto male), frasi intere
    from cycle_validation.report.legacy_payload import feedback_text

    assert feedback_text(first) == (
        "Warning: [da guardare] Documento non caricato: controllo non fatto. Forse intendevi "
        "RN-100? Differisce di un carattere: da controllare."
    )
    assert feedback_text(alone) == (  # MG210
        "Warning: [non controllabile] Documento non caricato: controllo non fatto."
    )


def test_forget_removes_the_texts_from_the_disk_and_reads_them_again(tmp_path: Path) -> None:
    """MG88: dopo una validazione dal frontend sul PC non resta nessun testo EJ200."""
    store = RecordingStore({DEFAULT_CATALOG_KEY: catalog_entries(), **text_objects()})
    kb = Ej200KnowledgeBase("v", Ej200Catalog(store), tmp_path, store, tags=list)
    path = kb.find_manuals("EF-200")[0].path
    assert path.is_file()
    kb.forget()
    assert not any(tmp_path.rglob("*.txt")) and not path.exists()
    assert kb.find_manuals("EF-200")[0].path.is_file()  # la volta dopo si rilegge da S3
    assert len(store.text_reads()) == 2


def _codes_ctx(kb: Ej200KnowledgeBase, *codes: list[str]) -> Any:
    from cycle_validation.checks.base import CheckContext

    cycle = Cycle(
        engine_model="EJ200",
        sources=[Source(manual="RN-100", issue="2")],
        operations=[
            Operation(operation_number=f"0{n}0", task_codes=list(group))
            for n, group in enumerate(codes, start=1)
        ],
    )
    return CheckContext(cycle=cycle, kb=kb, machines=StaticMachineRegistry([]), profile=EJ)


def test_codes_missing_from_the_cited_document_are_searched_in_the_whole_catalog(
    tmp_path: Path,
) -> None:
    """MG189: un codice che non è nel documento citato ma è in un'altra pubblicazione del
    catalogo è un Warning da guardare, con dove sta; quello che non è da nessuna parte lo dice.
    Una sola ricerca per ciclo, ricordata per la versione del catalogo."""
    from cycle_validation.checks.task_code import check_task_codes
    from cycle_validation.domain.check import WarningKind, shown_kind
    from cycle_validation.report.legacy_payload import feedback_text

    kb, store = make_kb(tmp_path)
    ctx = _codes_ctx(kb, [DM_C, "ZZ-NIENTE-99"], [DM_A])
    other, found = check_task_codes(ctx)
    assert (other.reason, other.verdict) == (Reason.CODICE_IN_ALTRO_DOCUMENTO, Verdict.WARNING)
    assert shown_kind(other) is WarningKind.DA_GUARDARE
    assert other.rationale == (
        f"Nel catalogo: {DM_C} in EF-200-1 pag. 1 (non in RN-100). Non in altre "
        "pubblicazioni: ZZ-NIENTE-99."
    )
    # MG197, MG210: la cella dice dove sta un codice e che l'altro non c'è
    assert feedback_text(other) == (
        f"Warning: [da guardare] Codice {DM_C} non scritto in RN-100: controlla che sia giusto. "
        "Non in altre pubblicazioni: ZZ-NIENTE-99."
    )
    assert found.reason is Reason.VERIFICATO
    # le pubblicazioni non pubblicate e le issue vecchie non si leggono
    reads = store.text_reads()
    assert text_key("rn400") not in reads and text_key("rn100-1") not in reads
    # la seconda volta niente letture nuove
    before = len(store.text_reads())
    assert check_task_codes(ctx)[0].rationale == other.rationale
    assert len(store.text_reads()) == before


def test_codes_only_missing_everywhere_keep_the_old_warning(tmp_path: Path) -> None:
    """MG189: nessun'altra pubblicazione ha il codice: resta «non trovati», non controllabile;
    se tutti i codici sono nel documento citato non si legge il resto del catalogo."""
    from cycle_validation.checks.task_code import check_task_codes

    kb, store = make_kb(tmp_path)
    (alone,) = check_task_codes(_codes_ctx(kb, ["ZZ-NIENTE-99"]))
    assert alone.reason is Reason.EVIDENZA_NON_TROVATA
    assert alone.rationale == "Codici ZZ-NIENTE-99 (cercati in RN-100)."

    kb, store = make_kb(tmp_path / "solo")
    (ok,) = check_task_codes(_codes_ctx(kb, [DM_A]))
    assert ok.reason is Reason.VERIFICATO
    assert store.text_reads() == [text_key("rn100-2")]


def test_an_unreadable_publication_does_not_stop_the_search(tmp_path: Path) -> None:
    """MG189: una pubblicazione che S3 non dà non ferma il controllo; il risultato non si
    ricorda, così la volta dopo si cerca di nuovo."""
    from cycle_validation.checks.task_code import check_task_codes

    class Flaky(RecordingStore):
        failures = 1

        def get_bytes(self, key: str) -> bytes:
            if key == text_key("rdr300-1") and self.failures:
                self.failures -= 1
                raise RuntimeError("S3 non risponde")
            return super().get_bytes(key)

    store = Flaky({DEFAULT_CATALOG_KEY: catalog_entries(), **text_objects()})
    kb = Ej200KnowledgeBase("v", Ej200Catalog(store), tmp_path, store, tags=list)
    ctx = _codes_ctx(kb, [DM_C])
    (first,) = check_task_codes(ctx)
    assert first.reason is Reason.CODICE_IN_ALTRO_DOCUMENTO
    reads = len(store.text_reads())
    check_task_codes(ctx)
    assert len(store.text_reads()) > reads


def _paged(tmp_path: Path, pages: list[list[str]], name: str = "rdr.md") -> Any:
    from cycle_validation.kb.port import DocumentInfo

    body: list[str] = []
    for number, page in enumerate(pages, start=1):
        body += [f"<!-- page {number} -->", *page]
    path = tmp_path / name
    path.write_text("\n".join(body) + "\n", encoding="utf-8")
    return DocumentInfo(key=name, path=path, kind="RDR")


def test_only_the_pages_with_the_codes_go_to_the_model(tmp_path: Path) -> None:
    """MG190: per l'EJ200 al modello vanno le pagine con i codici dell'operazione, con quella
    prima e quella dopo, unite quando si toccano; un codice che non c'è non dà parti."""
    from cycle_validation.checks.operation import code_parts

    pages = [[f"pagina {n} riga {r}" for r in range(3)] for n in range(1, 9)]
    pages[3][1] = f"Raccordatura: data module {DM_A}."  # pagina 4
    pages[4][0] = f"Lavaggio: data module {DM_C}."  # pagina 5
    document = _paged(tmp_path, pages)
    lines = document.path.read_text(encoding="utf-8").splitlines()

    (part,) = code_parts(document, [DM_A])
    assert lines[part.line_start - 1] == "<!-- page 3 -->"
    assert lines[part.line_end - 1] == "pagina 5 riga 2"
    (both,) = code_parts(document, [DM_A, DM_C])  # pagine 3-5 e 4-6: una parte sola
    assert (both.line_start, lines[both.line_end - 1]) == (part.line_start, "pagina 6 riga 2")
    assert code_parts(document, ["ZZ-NIENTE-99"]) == []
    assert code_parts(document, []) == []
    (first,) = code_parts(_paged(tmp_path, [[DM_A], ["altro"], ["altro"]], "a.md"), [DM_A])
    assert (first.line_start, first.line_end) == (1, 4)  # pagina 1 e 2


def test_the_operation_sees_only_the_cited_documents_with_its_codes(tmp_path: Path) -> None:
    """MG190: l'operazione con un codice nell'RN non riceve l'EF; senza codici trovati, i
    documenti interi come prima. Nel messaggio la parte si chiama per quello che è."""
    from cycle_validation.agent.prompt import reference_lines
    from cycle_validation.checks.base import CheckContext
    from cycle_validation.checks.operation import _locations

    kb, _ = make_kb(tmp_path)
    cycle = Cycle(
        engine_model="EJ200",
        sources=[Source(manual="RN-100", issue="2"), Source(manual="EF-200")],
        operations=[
            Operation(operation_number="010", task_codes=[DM_A]),
            Operation(operation_number="020", task_codes=["ZZ-NIENTE-99"]),
        ],
    )
    ctx = CheckContext(cycle=cycle, kb=kb, machines=StaticMachineRegistry([]), profile=EJ)
    (only,) = _locations(ctx, cycle.operations[0])
    assert only.document.key == "RN-100-2"
    assert {item.document.key for item in _locations(ctx, cycle.operations[1])} == {
        "RN-100-2",
        "EF-200-1",
    }
    assert "(documento intero, righe 1-6)" in "\n".join(reference_lines([only]))
    shorter = only.model_copy(update={"line_end": 3})
    assert "le pagine con i codici dell'operazione" in reference_lines([shorter])[2]


def test_found_in_says_the_paragraph_of_the_document(tmp_path: Path) -> None:
    """MG191: «Trovato in …, pag. N» con il titolo del paragrafo (markdown o numerato), solo
    nei cicli EJ200; le righe di misure non sono titoli."""
    from cycle_validation.checks.base import evidence_at, make_result
    from cycle_validation.domain.check import CheckName, Target
    from cycle_validation.kb.documents import heading_at
    from cycle_validation.report.legacy_payload import feedback_text

    document = _paged(
        tmp_path,
        [
            ["Introduzione", "## 1.2 Scopo del documento"],
            [
                "2.1 RACCORDATURA DEI DIFETTI",
                "0.31 mm massimo",
                "45.00 Mm di diametro",
                f"Data module {DM_A}.",
            ],
            ["PAR. 3.4 Lavaggio finale con solvente tipo A del componente intero, a mano"],
        ],
    )
    path = document.path
    assert heading_at(path, 2) == ""  # prima di ogni titolo
    assert heading_at(path, 3) == heading_at(path, 4) == "1.2 Scopo del documento"
    assert heading_at(path, 8) == "2.1 RACCORDATURA DEI DIFETTI"  # riga del data module
    assert heading_at(path, 10).startswith("PAR. 3.4 Lavaggio") and heading_at(path, 10)[-1] == "…"
    assert len(heading_at(path, 10)) <= 50

    ok = make_result(
        CheckName.TASK_CODE,
        Target.cycle(),
        Reason.VERIFICATO,
        "Tutti i codici citati compaiono nei documenti citati.",
        evidence=[evidence_at(document, 8)],
    )
    assert feedback_text(ok, headings=True) == (
        "No errors found. Trovato in rdr.md, pag. 2, «2.1 RACCORDATURA DEI DIFETTI»."
    )
    stepped = ok.model_copy(update={"evidence": (ok.evidence[0].model_copy(update={"step": "4"}),)})
    assert feedback_text(stepped, headings=True) == (  # MG210
        "No errors found. Trovato in rdr.md, pag. 2, «2.1 RACCORDATURA DEI DIFETTI», passo 4."
    )
    assert feedback_text(ok) == "No errors found. Trovato in rdr.md, pag. 2."


def test_the_code_found_elsewhere_is_written_once_with_the_dashes() -> None:
    """MG199 (QA, 22-12): «E2A70… (scritto E2-A-70…) in EF EF100…» ripeteva codice e sigla."""
    from cycle_validation.checks.task_code import _where_else
    from cycle_validation.kb.port import CodeHit

    hits = [CodeHit(key="EF100X-02", kind="EF", page=3, written="E2-A-70-10")]
    assert _where_else("E2A7010", hits) == "E2-A-70-10 in EF100X-02 pag. 3"
    rdr = [CodeHit(key="X-02", kind="RDR", page=3, written="E2-A-70-10")]
    assert _where_else("E2-A-70-10", rdr) == "E2-A-70-10 in RDR X-02 pag. 3"


def test_a_code_written_twice_in_the_print_is_not_a_typo(tmp_path: Path) -> None:
    """MG200 (QA, 22-12): la RI citata uguale in testata e nella 005 manca e basta; il codice
    vicino è di un altro ciclo. Scritta in un posto solo, il suggerimento resta."""
    from cycle_validation.checks.base import CheckContext
    from cycle_validation.checks.source import check_sources

    kb, _ = make_kb(tmp_path)

    def rationale(header: str | None) -> str:
        cycle = Cycle(
            engine_model="EJ200",
            operation_type=header,
            sources=[Source(manual="RN-1000")],
            operations=[Operation(operation_number="005", operation_description="Rip. RN-1000")],
        )
        ctx = CheckContext(cycle=cycle, kb=kb, machines=StaticMachineRegistry([]), profile=EJ)
        return check_sources(ctx)[0].rationale

    assert rationale("RN-1000 METODO 1") == "Il riferimento RN-1000 non è nella knowledge base."
    assert "Forse intendevi RN-100?" in rationale(None)


def test_a_code_written_twice_in_two_operations_is_not_a_typo(tmp_path: Path) -> None:
    """MG201 (QA, 22-12): la RN citata uguale in due operazioni; e la RI con la issue in testata
    e senza nella 005. Manca il documento, il codice vicino non si suggerisce."""
    from cycle_validation.checks.base import CheckContext
    from cycle_validation.checks.source import check_sources

    kb, _ = make_kb(tmp_path)

    def rationale(manual: str, header: str | None, *texts: str) -> str:
        cycle = Cycle(
            engine_model="EJ200",
            operation_type=header,
            sources=[Source(manual=manual)],
            operations=[
                Operation(operation_number=f"0{n}0", operation_description=text)
                for n, text in enumerate(texts)
            ],
        )
        ctx = CheckContext(cycle=cycle, kb=kb, machines=StaticMachineRegistry([]), profile=EJ)
        return check_sources(ctx)[0].rationale

    assert "Forse" not in rationale("RN-1000", None, "SEC. RN-1000", "PAR. 4 DELLA RN-1000")
    assert "Forse" not in rationale("RN-1000-05", "RN-1000-05 RIPORTO", "SEC. RN-1000")
    assert "Forse" in rationale("RN-1000", None, "SEC. RN-1000", "ALTRO")
    # un codice più lungo non è lo stesso codice
    assert "Forse" in rationale("RN-1000", None, "SEC. RN-1000", "SEC. RN-10007")


def _method_cycle(header: str, text: str) -> Cycle:
    return Cycle(
        engine_model="EJ200",
        repair_code="C2",
        operation_type=header,
        sources=[Source(manual="RN-1000-07")],
        operations=[
            Operation(operation_number="005", operation_description=text, repair_code="C2"),
            Operation(operation_number="010", operation_description="RACCORDARE", repair_code="C2"),
        ],
    )


@pytest.mark.parametrize(
    ("header", "text", "different"),
    [
        ("RN-1000-07 METODO 2", "RIP. SECONDO RN-1000-07 METODO 1 DELLE AREE", True),
        ("RN-1000-07 METODO 2", "RIP. SECONDO RN-1000 METODO 1 DELLE AREE", True),
        ("RN-1000-07 METODO 2", "RIP. SECONDO RN-1000-07 METODO 2 DELLE AREE", False),
        ("RN-1000-07 METODO 2", "RN-1000-07 METODO 1 OPPURE METODO 2", False),
        ("RN-1000-07 METODO 2", "RIP. SECONDO RN-2000-07 METODO 1", False),
        ("RN-1000-07 METODO 2", "RIP. SECONDO RN-1000-07", False),
        ("RN-1000-07 RIPORTO", "RIP. SECONDO RN-1000-07 METODO 1", False),
    ],
)
def test_the_method_of_the_header_and_of_the_operation(
    tmp_path: Path, header: str, text: str, different: bool
) -> None:
    """MG202 (QA, 22-12): testata «METODO 2», operazione 005 «METODO 1» dello stesso documento.
    Si vede anche senza il documento; la fonte assente si dice sull'operazione dopo."""
    from cycle_validation.checks.base import CheckContext
    from cycle_validation.checks.operation import check_operations
    from cycle_validation.config import load_settings
    from cycle_validation.verdict.final_rules import once_missing_source

    kb, _ = make_kb(tmp_path)
    cycle = _method_cycle(header, text)
    ctx = CheckContext(cycle=cycle, kb=kb, machines=StaticMachineRegistry([]), profile=EJ)
    session = ScriptedSession(judge)
    results, _ = asyncio.run(check_operations(ctx, session, load_settings(None).agent, "s"))
    first, second = once_missing_source(cycle, results)
    if not different:
        assert first.reason is Reason.FONTE_ASSENTE
        assert second.reason is Reason.GIA_SEGNALATO
        return
    assert (first.reason, first.verdict) == (
        Reason.METODO_DIVERSO_DALLA_TESTATA,
        Verdict.WARNING,
    )
    assert "METODO 1" in first.rationale and "METODO 2" in first.rationale
    assert second.reason is Reason.FONTE_ASSENTE


def test_the_intake_without_survey_is_not_applicable() -> None:
    """MG201 (QA, 22-12): «PRESA IN CARICO» da sola come «PRESA IN CARICO DA PERIZIA»."""
    from cycle_validation.checks.operation import is_survey_intake

    def intake(text: str) -> bool:
        return is_survey_intake(Operation(operation_number="020", operation_description=text))

    assert intake("PRESA IN CARICO")
    assert intake(". PRESA IN CARICO.")
    assert intake("PRESA IN CARICO DA PERIZIA.")
    assert not intake("PRESA IN CARICO E RACCORDATURA DEI BORDI")


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("RIMOZIONE PROTEZIONI E MASCHERATURE.", True),
        ("RIMUOVERE LE PROTEZIONI DAL PARTICOLARE", True),
        ("ESEGUIRE LA RIMOZIONE DELLE MASCHERATURE", True),
        ("RIMOZIONE PROTEZIONI E LAVAGGIO DEL PEZZO", False),
        ("RIMUOVERE LE PROTEZIONI. PROFONDITA' MASSIMA 0.50 MM", False),
        ("ESEGUIRE LA MASCHERATURA DI TUTTE LE AREE", False),
        ("RIMUOVERE IL RIVESTIMENTO E LE PROTEZIONI", False),
    ],
)
def test_only_removing_the_masking_is_not_a_warning(text: str, expected: bool) -> None:
    """MG204: buona pratica d'officina, N/A; con altro lavoro o un limite va al modello."""
    from cycle_validation.checks.operation import is_unmasking

    operation = Operation(operation_number="062", operation_description=text)
    assert is_unmasking(operation) is expected
    assert not is_unmasking(operation.model_copy(update={"task_codes": ["X1-0001"]}))


# MG210: il testo della stampa, con le frasi intorno alla mascheratura
_MASKING_OP = (
    "***** OPERAZIONE EVENTUALE ***** . ATTENZIONE: OPERAZIONE VALIDA SOLO PER PARTI MONTATE IN "
    "ASSIEME (ML2). IN CASO DI RIPARAZIONE A ML3, ANNULLARE L'OPERAZIONE. MASCHERARE ACCURATAMENTE "
    "TUTTE LE CAVITÀ ESPOSTE CHE POSSONO ESSERE CONTAMINATE DALLA LAVORAZIONE. UTILIZZARE LE "
    "PROTEZIONI IN DOTAZIONE, FACENDO RIFERIMENTO AL DT DEL CICLO. LADDOVE LE PROTEZIONI IN "
    "DOTAZIONE DOVESSERO RISULTARE INADEGUATE PER LE AREE OGGETTO DELLA RIPARAZIONE, VALUTARE "
    "MASCHERATURA ALTERNATIVA ALLA PRESENZA DI TECNOLOGIE. PER LE AREE DA RIPARARE VEDERE MAPPATURA "
    "OP.10. E' RICHIESTA L'APPROVAZIONE DI TECNOLOGIE. FIRMA TECNOLOGIE:......................"
)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        (_MASKING_OP, True),
        (_MASKING_OP.replace("DOTAZIONE, FACENDO", "DOTAZIONE. FACENDO"), True),
        ("MASCHERARE LE CAVITÀ CON LE PROTEZIONI DEL DETTAGLIO TECNICO.", True),
        # senza il DT, con un'altra lavorazione o con un limite: decide il modello
        ("MASCHERARE ACCURATAMENTE FORI E CONDOTTI DELLA SCATOLA.", False),
        ("D.T. 15-09-26 MASCHERARE FORI E CONDOTTI DELLA SCATOLA.", False),
        (f"{_MASKING_OP} RACCORDARE LE ZONE DIFETTOSE.", False),
        (f"{_MASKING_OP} PROFONDITÀ MASSIMA 0.50 MM.", False),
        ("RACCORDATURA DEI BORDI. MASCHERARE I FORI COME DA DT.", False),
    ],
)
def test_masking_with_the_protections_of_the_sheet_is_not_a_warning(
    text: str, expected: bool
) -> None:
    """MG210: la mascheratura con le protezioni del DT è N/A, prima del modello."""
    from cycle_validation.checks.operation import is_masking

    operation = Operation(operation_number="016", operation_description=text)
    assert is_masking(operation) is expected
    assert not is_masking(operation.model_copy(update={"task_codes": ["X1-0001"]}))
    assert not is_masking(operation.model_copy(update={"process_sheet": "PG 100"}))


def test_the_ok_says_the_numbered_step(tmp_path: Path) -> None:
    """MG210: il passo si dice solo se il documento lo numera nello stesso paragrafo."""
    from cycle_validation.kb.documents import step_at

    path = tmp_path / "doc.txt"
    path.write_text(
        "<!-- page 3 -->\n## 2.1 Raccordatura\nTesto senza passi\n1. Pulire il pezzo\n"
        "2. Raccordare il difetto\ncontinua il passo due\n(3) Controllare\n| 4. | tabella |\n"
        "## 2.2 Altro\nTesto\n2.3 Titolo numerato\nStep 7 Lavare",
        encoding="utf-8",
    )
    steps = [step_at(path, line) for line in range(1, 14)]
    assert steps == ["", "", "", "1", "2", "2", "3", "", "", "", "", "7", ""]


def test_a_data_module_gets_its_dashes_even_when_no_document_is_there() -> None:
    from cycle_validation.checks.task_code import dashed_like_others

    code = "".join(["E2", "A", "11", "22", "33", "44B", "555C", "D"])
    assert dashed_like_others(code, []) == "E2-A-11-22-33-44B-555C-D"


def test_a_text_with_invalid_characters_is_read_anyway(tmp_path: Path) -> None:
    kb, store = make_kb(tmp_path)
    read = store.get_bytes
    store.get_bytes = lambda key: read(key) + (b"\xff\xfe" if key.endswith(".md") else b"")  # type: ignore[method-assign]
    latest = next(d for d in kb.find_manuals("RN-100") if d.version == "2")
    text = latest.path.read_text(encoding="utf-8")
    assert "\ufffd" in text and "Pulire la pala" in text


@pytest.mark.parametrize(
    ("older", "newer"), [("A", "B"), ("Z", "AA"), ("C", "01"), ("9", "10"), (None, "A")]
)
def test_the_newest_issue_wins_also_with_letters(older: str | None, newer: str) -> None:
    def entry(issue: str | None) -> CatalogEntry:
        return CatalogEntry(
            code="RN-XX-100",
            issue=issue,
            kind="RN",
            document_id=f"d-{issue}",
            content_hash="h",
            published=True,
        )

    for order in ((older, newer), (newer, older)):
        latest = _latest_published([entry(issue) for issue in order])
        assert latest["RN-XX-100"].issue == newer
