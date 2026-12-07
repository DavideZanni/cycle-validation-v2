"""I log del caricamento (7-12): una riga per passo con l'impronta del file, solo conteggi,
esiti, controlli e numeri di operazione; il nome del file e i testi non ci sono mai."""

import asyncio
import dataclasses
import hashlib
import logging

import pytest
from pdf_factory import synthetic_cycle_pdf
from support import example_cycle, make_deps

from cycle_validation.api.runner import PipelineRunner
from cycle_validation.errors import ExtractionError
from cycle_validation.pipeline import RunRequest

NAME = "ciclo-con-nome-segreto.pdf"


def _lines(caplog: pytest.LogCaptureFixture) -> list[str]:
    return [r.getMessage() for r in caplog.records if r.name == "cycle_validation.api.runner"]


def test_each_step_of_an_upload_is_logged_with_the_file_fingerprint(
    caplog: pytest.LogCaptureFixture,
) -> None:
    deps, _ = make_deps()
    runner = PipelineRunner(lambda _: deps)
    pdf = synthetic_cycle_pdf(example_cycle())
    tag = hashlib.sha256(pdf).hexdigest()[:8]
    with caplog.at_level(logging.INFO):
        report = asyncio.run(runner.run("mos", RunRequest(pdf_bytes=pdf, pdf_name=NAME)))
    lines = _lines(caplog)
    assert all(f"Ciclo {tag}: " in line for line in lines)
    steps = [line.split(": ", 2)[-1][:3] for line in lines]
    for step in ("0/4", "1/4", "2/4", "3/4", "4/4"):
        assert step in steps
    end = lines[-1]
    assert report.meta.run_id in end and report.status.value in end and "costo" in end
    assert f"{len(example_cycle().operations)} operazioni" in "\n".join(lines)
    assert NAME not in caplog.text

    caplog.clear()
    with caplog.at_level(logging.INFO):
        asyncio.run(runner.run("mos", RunRequest(pdf_bytes=pdf, pdf_name=NAME)))
    assert "risultato riusato" in _lines(caplog)[-1]


def test_a_failed_upload_says_why_without_the_file_name(caplog: pytest.LogCaptureFixture) -> None:
    deps, _ = make_deps()

    class Broken:
        async def extract(self, pdf: object) -> object:
            raise ExtractionError(f"{NAME}: nessuna operazione leggibile")

    broken = dataclasses.replace(deps, extractor=Broken())  # type: ignore[arg-type]
    runner = PipelineRunner(lambda _: broken)
    pdf = synthetic_cycle_pdf(example_cycle())
    with caplog.at_level(logging.INFO), pytest.raises(ExtractionError):
        asyncio.run(runner.run("mos", RunRequest(pdf_bytes=pdf, pdf_name=NAME)))
    last = _lines(caplog)[-1]
    assert "FALLITA" in last and "ExtractionError" in last and "nessuna operazione" in last
    assert "2/4 estrazione" in _lines(caplog)[-2]  # si vede a che passo si è fermato
    assert NAME not in caplog.text
