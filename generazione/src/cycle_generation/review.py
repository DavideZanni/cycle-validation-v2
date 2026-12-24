"""La bozza passata dai controlli della validazione, con la RDR e i documenti dati. Senza modello e senza
AWS: contano solo gli esiti decisi dal codice; «non giudicata» non è un errore."""

import tempfile
from dataclasses import dataclass
from pathlib import Path

import cycle_validation
from cycle_validation.config import load_profile, load_settings
from cycle_validation.domain.check import CheckName, CheckResult, TargetKind, Usage, Verdict
from cycle_validation.domain.cycle import Cycle, Operation, Source
from cycle_validation.evaluation.no_model import RATIONALE, ModelFreeSession, model_free_settings
from cycle_validation.extract.from_file import MemoryCycleExtractor
from cycle_validation.ingest.pdf import PdfDocument, PdfPage
from cycle_validation.kb.ej200 import Ej200Catalog, Ej200KnowledgeBase
from cycle_validation.kb.stores import InMemoryObjectStore
from cycle_validation.pipeline import Dependencies, RunRequest, UploadedSheet, run_validation
from cycle_validation.report.legacy_payload import feedback_text
from cycle_validation.services.machines import StaticMachineRegistry

from cycle_generation.documents import Supplied
from cycle_generation.draft import Draft
from cycle_generation.errors import GenerationError
from cycle_generation.rdr import Rdr

# La configurazione della validazione sta accanto al suo `src/`
VALIDATION_CONFIG = Path(cycle_validation.__file__).parents[2] / "config"
_CHECKS = (CheckName.SOURCE, CheckName.TASK_CODE, CheckName.OPERATION_DESCRIPTION)
_NAMES = {CheckName.TASK_CODE: "Codici: ", CheckName.OPERATION_DESCRIPTION: "Testo: "}
NOT_JUDGED = "non giudicata: serve il modello o una persona"


@dataclass(frozen=True)
class Review:
    """Gli esiti della validazione: per operazione, sulla RDR citata, e i problemi generali."""

    operations: dict[str, str]
    source: str
    problems: tuple[str, ...]


def _as_cycle(draft: Draft) -> Cycle:
    return Cycle(
        cycle_description="BOZZA DA RDR",
        sources=[Source(manual=draft.code, issue=draft.issue)],
        operations=[
            Operation(
                operation_number=o.number,
                operation_description=o.description,
                task_codes=list(o.codes),
            )
            for o in draft.operations
        ],
    )


def _as_print(draft: Draft) -> PdfDocument:
    """La bozza al posto della stampa: la validazione vuole un testo che sembri un ciclo EJ200."""
    rows = [f"{o.number} {o.description}" for o in draft.operations]
    text = "\n".join(["PVRM340 EJ200", "CICLO: BOZZA", *rows])
    return PdfDocument.of(text.encode(), "bozza", (PdfPage(number=1, text=text),))


def _said(results: list[CheckResult]) -> str:
    """Una cella: gli esiti da leggere; senza un giudizio lo si dice."""
    lines = []
    for result in results:
        if result.verdict is Verdict.NON_APPLICABILE:
            continue
        undecided = result.verdict is Verdict.WARNING and RATIONALE in result.rationale
        said = NOT_JUDGED if undecided else feedback_text(result)
        lines.append(f"{_NAMES.get(result.check, '')}{said}")
    return "\n".join(dict.fromkeys(lines)) or "niente da controllare"


def review(
    draft: Draft,
    rdr: Rdr,
    documents: tuple[Supplied, ...] = (),
    config: Path = VALIDATION_CONFIG,
) -> Review:
    """I controlli della validazione sulla bozza. I testi stanno su disco solo durante il controllo,
    in una cartella temporanea."""
    if not config.is_dir():
        raise GenerationError("Non trovo la cartella `validazione/config`, che sta qui accanto.")
    store = InMemoryObjectStore({})
    with tempfile.TemporaryDirectory(prefix="generazione-") as work:
        kb = Ej200KnowledgeBase(
            "vuota", Ej200Catalog(store, entries=[]), Path(work), store, tags=list
        )
        deps = Dependencies(
            settings=model_free_settings(load_settings(config / "settings.yaml")),
            profile=load_profile("ej200", config / "profiles"),
            kb=kb,
            machines=StaticMachineRegistry([]),
            extractor=MemoryCycleExtractor(_as_cycle(draft)),
            session=ModelFreeSession(),
            system_prompt="",
            prompt_version="-",
        )
        request = RunRequest(
            read=(_as_print(draft), Usage()),
            documents=(
                UploadedSheet("rdr.pdf", rdr.data),
                *(UploadedSheet(f"{n}.pdf", d.data) for n, d in enumerate(documents, 1)),
            ),
            skip_checks=frozenset(CheckName) - set(_CHECKS),
            check_integrity=False,
        )
        report = run_validation(request, deps)
    by_operation: dict[int, list[CheckResult]] = {}
    source: list[CheckResult] = []
    for result in report.results:
        if result.target.kind is TargetKind.SOURCE:
            source.append(result)
        elif result.target.index is not None:
            by_operation.setdefault(result.target.index, []).append(result)
    return Review(
        {
            operation.number: _said(by_operation.get(index, []))
            for index, operation in enumerate(draft.operations)
        },
        _said(source),
        tuple(error.message for error in report.pipeline_errors),
    )
