"""La prova di un ciclo EJ200 con i documenti che stanno nella sua cartella (MG262): senza modello,
senza AWS, 0 $.

Una cartella per ciclo, con la stampa e le sottocartelle: `DT` (i cartellini operativi), `DM` (i data
module) e tutte le altre (`RN`, `RI`, `RDR`…) con i documenti che il ciclo cita. È la validazione vera,
come con i file caricati dal frontend (MG260), con i soli controlli del codice: fonti, codici e
cartellini. Le celle si scrivono a schermo con i codici veri, per chi ha la stampa davanti: niente
su disco.
"""

import re
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from time import perf_counter
from typing import Any

from cycle_validation.agent.session import SessionOutcome, SessionRequest
from cycle_validation.config import ProfileConfig, Settings
from cycle_validation.domain.check import CheckName
from cycle_validation.errors import CycleValidationError
from cycle_validation.evaluation.module_match import module_folder
from cycle_validation.extract.pvrm320 import Pvrm320LayoutExtractor
from cycle_validation.kb.ej200 import Ej200Catalog, Ej200KnowledgeBase
from cycle_validation.kb.stores import InMemoryObjectStore
from cycle_validation.pipeline import Dependencies, RunRequest, UploadedSheet, run_validation
from cycle_validation.report.legacy_payload import build_legacy_payload
from cycle_validation.services.machines import StaticMachineRegistry

_CHECKS = (CheckName.SOURCE, CheckName.TASK_CODE, CheckName.TECHNICAL_SHEET)
_GOOD = "No errors found."
_COUNTED = re.compile(r"\b(\d+) di \d+\b")


@dataclass(frozen=True)
class CycleFolder:
    """La stampa di un ciclo e i file da caricare con lui."""

    name: str
    prints: tuple[Path, ...]
    sheets: tuple[Path, ...]
    modules: tuple[Path, ...]
    documents: tuple[Path, ...]


def _pdfs_in(folder: Path) -> list[Path]:
    """Tutti i PDF della cartella, anche nelle sottocartelle («RN/raw»)."""
    return sorted(p for p in folder.rglob("*") if p.is_file() and p.suffix.lower() == ".pdf")


def _direct_pdfs(folder: Path) -> tuple[Path, ...]:
    return tuple(sorted(p for p in folder.iterdir() if p.is_file() and p.suffix.lower() == ".pdf"))


def cycle_folder(folder: Path) -> CycleFolder:
    """I file di un ciclo, divisi per sottocartella."""
    own = module_folder(folder)
    sheets: list[Path] = []
    documents: list[Path] = []
    for inside in sorted(path for path in folder.iterdir() if path.is_dir() and path != own):
        kind = sheets if inside.name.strip().upper() == "DT" else documents
        kind += _pdfs_in(inside)
    modules = tuple(_pdfs_in(own)) if own else ()
    return CycleFolder(folder.name, _direct_pdfs(folder), tuple(sheets), modules, tuple(documents))


def cycle_folders(root: Path) -> list[CycleFolder]:
    """La cartella di un ciclo, o tutte quelle che contiene: quelle con dentro una stampa."""
    if _direct_pdfs(root):
        return [cycle_folder(root)]
    inside = sorted(
        path for path in root.iterdir() if path.is_dir() and path != module_folder(root)
    )
    return [cycle_folder(path) for path in inside if _direct_pdfs(path)]


class _NoSession:
    """Al posto del modello: questa prova non lo chiama mai."""

    async def run(self, request: SessionRequest) -> SessionOutcome:
        raise CycleValidationError("Questa prova non usa il modello.")


def _uploads(paths: Sequence[Path]) -> tuple[UploadedSheet, ...]:
    return tuple(UploadedSheet(path.name, path.read_bytes()) for path in paths)


def try_folder(
    folder: CycleFolder, settings: Settings, profile: ProfileConfig, workdir: Path
) -> list[str]:
    """Le righe da scrivere a schermo per un ciclo."""
    head = (
        f"{folder.name}: {len(folder.sheets)} DT, {len(folder.documents)} documenti, "
        f"{len(folder.modules)} data module"
    )
    if len(folder.prints) != 1:
        return [
            f"{head}. NON PROVATO: {len(folder.prints)} PDF accanto alle cartelle, serve 1 stampa."
        ]
    empty = InMemoryObjectStore({})
    deps = Dependencies(
        settings=settings,
        profile=profile,
        kb=Ej200KnowledgeBase("vuota", Ej200Catalog(empty, entries=[]), workdir, empty, tags=list),
        machines=StaticMachineRegistry([]),
        extractor=Pvrm320LayoutExtractor(),
        session=_NoSession(),
        system_prompt="",
        prompt_version="-",
    )
    request = RunRequest(
        pdf_path=folder.prints[0],
        technical_sheets=_uploads(folder.sheets),
        data_modules=_uploads(folder.modules),
        documents=_uploads(folder.documents),
        skip_checks=frozenset(CheckName) - set(_CHECKS),
    )
    began = perf_counter()
    try:
        payload = build_legacy_payload(run_validation(request, deps))
    except CycleValidationError as error:
        return [f"{head}. NON PROVATO: la stampa non si legge ({type(error).__name__})."]
    lines = [f"{head}, {perf_counter() - began:.1f} s"]
    for text in payload["_pipeline_errors"]:
        lines += [f"  In alto: {text}", *_names(text, folder)]
    return lines + _cells(payload)


def _names(note: str, folder: CycleFolder) -> list[str]:
    """La nota conta i file («2 di 4»): qui si dice quali sono, con il nome."""
    kinds = {"Cart": folder.sheets, "Data": folder.modules, "Docu": folder.documents}
    paths = kinds.get(note[:4], ())
    numbers = [int(number) for number in _COUNTED.findall(note)]
    return [f"    {n} = {paths[n - 1].name}" for n in numbers if 0 < n <= len(paths)]


def _cells(payload: dict[str, Any]) -> list[str]:
    """Quello che si legge nel frontend su fonti, DT e Task Code: le celle da guardare per intero,
    dei DT giusti solo i numeri."""
    lines: list[str] = []
    for source in payload["sources"]:
        if not (said := source["sourceFeedback"]).startswith(_GOOD):
            lines.append(f"  Fonte {source['manual']}: {said}")
    fine: list[str] = []
    for operation in payload["operations"]:
        number = operation["operationNumber"]
        for name, key in (("DT", "technicalDetail"), ("Task Code", "taskCodeFeedback")):
            said = operation.get(key) or "N/A"
            if said.startswith(_GOOD):
                fine += [number] if name == "DT" else []
            elif not said.startswith("N/A"):
                lines.append(f"  {number} {name}: {said}")
    lines.append(f"  DT giusti: {', '.join(fine) or 'nessuno'}")
    return lines
