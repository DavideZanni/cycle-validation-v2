"""MG58: stesso PDF, stessa richiesta e stessa conoscenza → il risultato già calcolato (dati
inventati, sessione finta)."""

import asyncio
import dataclasses
import threading
from typing import Any

import pytest
from pdf_factory import synthetic_cycle_pdf
from support import example_cycle, make_deps

from cycle_validation.agent.session import SessionRequest
from cycle_validation.api import runner as runner_module
from cycle_validation.api.runner import PipelineRunner, ResultCache
from cycle_validation.domain.report import Report
from cycle_validation.pipeline import RunRequest, UploadedSheet


def _request(pdf: bytes, name: str = "ciclo.pdf") -> RunRequest:
    return RunRequest(pdf_bytes=pdf, pdf_name=name)


def test_the_same_pdf_is_answered_from_the_saved_result() -> None:
    deps, session = make_deps()
    runner = PipelineRunner(lambda _: deps)
    pdf = synthetic_cycle_pdf(example_cycle())
    first = asyncio.run(runner.run("mos", _request(pdf)))
    calls = len(session.requests)
    assert calls > 0
    again = asyncio.run(runner.run("mos", _request(pdf, "copia.pdf")))
    assert len(session.requests) == calls  # il modello non lavora di nuovo
    assert [(r.verdict, r.reason) for r in again.results] == [
        (r.verdict, r.reason) for r in first.results
    ]
    assert again.meta.run_id != first.meta.run_id and again.meta.pdf_name == "copia.pdf"
    assert again.usage.cost_usd == 0
    # un altro PDF (anche solo un byte diverso): si valida di nuovo
    asyncio.run(runner.run("mos", _request(pdf + b"\n%altro\n")))
    assert len(session.requests) > calls


def test_other_sheets_or_data_modules_are_another_request() -> None:
    """MG252: con un data module aggiunto dopo non vale il risultato di prima."""
    deps, session = make_deps()
    runner = PipelineRunner(lambda _: deps)
    pdf = synthetic_cycle_pdf(example_cycle())
    sheet, module = UploadedSheet("dt.pdf", b"dt"), UploadedSheet("dm.pdf", b"dm")
    done: list[int] = []
    for request in (
        _request(pdf),
        dataclasses.replace(_request(pdf), technical_sheets=(sheet,)),
        dataclasses.replace(_request(pdf), data_modules=(module,)),
    ):
        asyncio.run(runner.run("mos", request))
        done.append(len(session.requests))
    assert done[0] < done[1] < done[2]


def test_new_knowledge_or_a_technical_error_is_not_reused() -> None:
    deps, session = make_deps()
    versions = iter(["v1", "v2"])

    def deps_for(_: str) -> Any:
        kb = deps.kb
        return dataclasses.replace(deps, kb=_Versioned(kb, next(versions, "v2")))

    runner = PipelineRunner(deps_for)
    pdf = synthetic_cycle_pdf(example_cycle())
    asyncio.run(runner.run("mos", _request(pdf)))
    calls = len(session.requests)
    asyncio.run(runner.run("mos", _request(pdf)))  # conoscenza nuova: si rifà
    assert len(session.requests) > calls

    def broken(request: SessionRequest, attempt: int) -> Any:
        raise TimeoutError("rete")

    deps2, session2 = make_deps(script=broken)
    runner2 = PipelineRunner(lambda _: deps2)
    asyncio.run(runner2.run("mos", _request(pdf)))
    calls = len(session2.requests)
    asyncio.run(runner2.run("mos", _request(pdf)))  # con un errore tecnico non si riusa
    assert len(session2.requests) > calls


def test_the_saved_results_expire_and_are_limited() -> None:
    deps, session = make_deps()
    pdf = synthetic_cycle_pdf(example_cycle())
    runner = PipelineRunner(lambda _: deps, ResultCache(seconds=0))
    asyncio.run(runner.run("mos", _request(pdf)))
    calls = len(session.requests)
    asyncio.run(runner.run("mos", _request(pdf)))
    assert len(session.requests) > calls
    off = PipelineRunner(lambda _: deps, ResultCache(max_items=0))
    asyncio.run(off.run("mos", _request(pdf)))
    calls = len(session.requests)
    asyncio.run(off.run("mos", _request(pdf)))
    assert len(session.requests) > calls


class _Versioned:
    """La stessa conoscenza con un'altra versione."""

    def __init__(self, kb: Any, version: str) -> None:
        self._kb = kb
        self.version = version

    def __getattr__(self, name: str) -> Any:
        return getattr(self._kb, name)


def test_the_cleanup_runs_after_the_last_validation_of_the_profile() -> None:
    """MG88: EJ200 cancella i suoi testi dal disco quando nessuna validazione li sta leggendo
    (anche dopo un errore)."""
    deps, _ = make_deps()
    cleaned: list[str] = []
    runner = PipelineRunner(
        lambda _: deps,
        cache=ResultCache(max_items=0),
        after_last={"mos": lambda: cleaned.append("x")},
    )
    pdf = synthetic_cycle_pdf(example_cycle())

    async def two_together() -> None:
        await asyncio.gather(
            runner.run("mos", _request(pdf)), runner.run("mos", _request(pdf + b"\n%altro\n"))
        )

    asyncio.run(two_together())
    assert cleaned  # dopo l'ultima, non durante
    assert runner._running["mos"] == 0
    count = len(cleaned)
    asyncio.run(runner.run("dr", _request(pdf)))  # un altro profilo non pulisce EJ200
    assert len(cleaned) == count


def test_equal_requests_at_the_same_time_are_validated_once() -> None:
    pdf = synthetic_cycle_pdf(example_cycle())
    deps, session = make_deps()
    asyncio.run(PipelineRunner(lambda _: deps).run("mos", _request(pdf)))
    alone = len(session.requests)
    deps, session = make_deps()
    runner = PipelineRunner(lambda _: deps)

    async def together(n: int) -> list[Report]:
        return await asyncio.gather(
            *(runner.run("mos", _request(pdf, f"{i}.pdf")) for i in range(n))
        )

    reports = asyncio.run(together(5))
    paid = [report for report in reports if report.usage.sessions]
    assert len(paid) == 1 and len(session.requests) == alone
    assert {report.meta.pdf_name for report in reports} == {f"{i}.pdf" for i in range(5)}
    assert len({report.meta.run_id for report in reports}) == 5
    assert not runner._in_progress


def test_who_waits_goes_on_when_the_first_request_is_closed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """La prima richiesta viene chiusa dal frontend: la seconda, uguale, fa la sua validazione. Se è la
    seconda ad andarsene, la prima finisce lo stesso."""
    deps, _ = make_deps()
    pdf = synthetic_cycle_pdf(example_cycle())
    real, started = runner_module.arun_validation, []

    async def slow(*args: Any, **kwargs: Any) -> Report:
        started.append(1)
        await asyncio.sleep(0.1)
        return await real(*args, **kwargs)

    monkeypatch.setattr(runner_module, "arun_validation", slow)

    async def one_leaves(leaving: int) -> Any:
        runner = PipelineRunner(lambda _: deps)
        tasks = [asyncio.create_task(runner.run("mos", _request(pdf)))]
        while not runner._in_progress:
            await asyncio.sleep(0.001)
        tasks.append(asyncio.create_task(runner.run("mos", _request(pdf))))
        await asyncio.sleep(0.05)
        tasks[leaving].cancel()
        done = await asyncio.gather(*tasks, return_exceptions=True)
        assert isinstance(done[leaving], asyncio.CancelledError)
        assert not runner._in_progress
        return done[1 - leaving]

    assert isinstance(asyncio.run(one_leaves(0)), Report) and len(started) == 2
    started.clear()
    assert isinstance(asyncio.run(one_leaves(1)), Report) and len(started) == 1


def test_the_cleanup_does_not_stop_the_other_requests() -> None:
    """Durante la pulizia il servizio risponde; chi parte in quel momento ne aspetta la fine."""
    deps, _ = make_deps()
    pdf = synthetic_cycle_pdf(example_cycle())
    cleaning, go_on = threading.Event(), threading.Event()
    order: list[str] = []

    def clean() -> None:
        cleaning.set()
        assert go_on.wait(5)
        order.append("pulito")

    runner = PipelineRunner(lambda _: deps, ResultCache(max_items=0), {"mos": clean})

    async def scene() -> None:
        first = asyncio.create_task(runner.run("mos", _request(pdf)))
        while not cleaning.is_set():
            await asyncio.sleep(0.001)  # il ciclo degli eventi gira anche mentre si pulisce
        second = asyncio.create_task(runner.run("mos", _request(pdf + b"\n%altro\n")))
        await asyncio.sleep(0.05)
        assert not second.done()
        second.add_done_callback(lambda _: order.append("seconda"))
        go_on.set()
        await asyncio.gather(first, second)

    asyncio.run(scene())
    assert order[0] == "pulito"
