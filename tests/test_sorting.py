"""I file caricati con il ciclo vanno al loro posto anche dal riquadro sbagliato. Codici inventati."""

import asyncio
import threading
import time
from pathlib import Path
from typing import Any

import pytest
from pdf_factory import build_pdf
from support import write_cycle_pdf
from test_technical_sheet import DM, PAGE_1, PAGE_2, washing_cycle, washing_deps
from test_uploaded_documents import note

from cycle_validation import pipeline
from cycle_validation.agent.direct_session import nested_repeat, run_grep
from cycle_validation.agent.tool_policy import ToolPolicy
from cycle_validation.errors import IngestError
from cycle_validation.ingest.pdf import open_pdf
from cycle_validation.kb.uploaded import Cited
from cycle_validation.pipeline import RunRequest, UploadedSheet, run_validation
from cycle_validation.report.legacy_payload import build_legacy_payload
from cycle_validation.sorting import Sorted, sort_files

SHEET = UploadedSheet("dt.pdf", build_pdf(["\n".join(PAGE_1), "\n".join(PAGE_2)]))
CITED_RN = UploadedSheet("rn.pdf", build_pdf(note("RN-XX-100-0001", "05")))
OTHER_RN = UploadedSheet("altra.pdf", build_pdf(note("RN-YY-999-0001", "05")))
MODULE = UploadedSheet("dm.pdf", build_pdf([f"DMC: {DM}\nEffectivity: EJ200, 101\nTesto"] * 2))
UNREAD = UploadedSheet("rotto.pdf", b"%PDF-1.4 rotto")


def test_every_file_goes_to_its_box() -> None:
    found = sort_files([MODULE, CITED_RN], [SHEET], [])
    assert found == Sorted((SHEET,), (MODULE,), (CITED_RN,), moved=3, twice=0)


def test_files_in_the_right_box_or_not_recognised_stay() -> None:
    found = sort_files([SHEET, UNREAD], [MODULE], [CITED_RN])
    assert found == Sorted((SHEET, UNREAD), (MODULE,), (CITED_RN,), moved=0, twice=0)


def test_a_document_nobody_cites_stays_where_it_is() -> None:
    """Spostarlo farebbe usare solo i documenti caricati e non quelli ingestionati."""
    assert sort_files([SHEET, OTHER_RN], [], []).documents == ()
    assert sort_files([OTHER_RN], [], [], [Cited("RN-YY-999-0001")]).documents == (OTHER_RN,)


def test_a_sheet_with_an_unreadable_header_is_not_taken_for_a_note_it_names() -> None:
    text = "TECHNICAL DATA SHEET\nRN-XX-100-0001\nP/N AB12345G01"
    unclear = UploadedSheet("dt.pdf", build_pdf([text]))
    assert sort_files([unclear, SHEET], [], []).sheets == (unclear, SHEET)


def test_a_data_module_among_the_documents_stays() -> None:
    assert sort_files([], [], [MODULE]).documents == (MODULE,)


def test_the_same_file_twice_counts_once() -> None:
    found = sort_files([SHEET, SHEET], [SHEET], [])
    assert found.sheets == (SHEET,) and found.twice == 2


def test_a_sheet_in_the_wrong_box_gives_the_same_answer(tmp_path: Path) -> None:
    cycle = washing_cycle()
    deps, _ = washing_deps(tmp_path, cycle)
    pdf = write_cycle_pdf(tmp_path / "ciclo.pdf", cycle).read_bytes()

    def rows(**files: Any) -> Any:
        payload = build_legacy_payload(run_validation(RunRequest(pdf_bytes=pdf, **files), deps))
        return payload["operations"], payload["_pipeline_errors"]

    right = rows(technical_sheets=(SHEET,))
    assert rows(data_modules=(SHEET,)) == right
    assert rows(technical_sheets=(SHEET, SHEET)) == right


def test_a_cancelled_request_leaves_no_texts_on_disk(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from api_support import ej200_deps, ej200_pdf

    started, discarded = threading.Event(), threading.Event()

    class Slow:
        class kb:
            discard = staticmethod(discarded.set)

    def slow(*args: Any) -> Any:
        started.set()
        time.sleep(0.2)
        return Slow

    monkeypatch.setattr(pipeline, "uploaded_knowledge", slow)

    async def cancelled() -> None:
        request = RunRequest(pdf_bytes=ej200_pdf(), documents=(CITED_RN,))
        task = asyncio.create_task(pipeline.arun_validation(request, ej200_deps(tmp_path)))
        await asyncio.to_thread(started.wait, 10)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        assert await asyncio.to_thread(discarded.wait, 10)

    asyncio.run(cancelled())


@pytest.mark.parametrize(
    "pattern", [r"(a+)+$", r"(\w+\s*)*x", r"((a+))+", r"(?:x{2,})+", r"([a-z]+)*!", r"(\s*\w+)+"]
)
def test_a_search_that_could_hang_is_refused_at_once(tmp_path: Path, pattern: str) -> None:
    path = tmp_path / "m.md"
    path.write_text("a" * 60 + "!\n", encoding="utf-8")
    policy = ToolPolicy.for_files([path], tmp_path)
    began = time.perf_counter()
    with pytest.raises(ValueError, match="troppo complessa"):
        run_grep({"path": str(path), "pattern": pattern}, policy)
    assert time.perf_counter() - began < 1


@pytest.mark.parametrize(
    "pattern",
    [r"TASK 72-\d+-\d+", r"(REPAIR|INSPECTION)\s+0*1", r"\(a+\)+", r"[()+*]+", r"(foo|bar)+",
     r"(?:Ra\s*)?\d+[.,]\d+", r"(?<!\d)12(?!\d)", r"(\d+)\s*mm", r"[^)]+\)"],
)  # fmt: skip
def test_ordinary_searches_are_not_refused(pattern: str) -> None:
    assert not nested_repeat(pattern)


def test_a_broken_pdf_is_said_in_italian() -> None:
    with pytest.raises(IngestError, match="è rovinato o incompleto") as caught:
        open_pdf(b"%PDF-1.4 rotto", "a.pdf")
    assert "PDFium" not in str(caught.value)
