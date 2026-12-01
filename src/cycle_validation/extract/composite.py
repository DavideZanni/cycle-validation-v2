"""Estrazione a cascata: un estrattore principale (per esempio il parser di layout, zero
token) e uno di riserva (LLM) se il principale non riesce o non trova operazioni."""

from cycle_validation.domain.check import Usage
from cycle_validation.domain.cycle import Cycle
from cycle_validation.errors import ExtractionError
from cycle_validation.extract.base import CycleExtractor
from cycle_validation.ingest.pdf import PdfDocument


class FallbackCycleExtractor:
    """Prova il parser; se non legge la stampa, usa il secondo estrattore."""

    def __init__(self, primary: CycleExtractor, fallback: CycleExtractor) -> None:
        self._primary = primary
        self._fallback = fallback

    async def extract(self, pdf: PdfDocument) -> tuple[Cycle, Usage]:
        usage = Usage()
        try:
            cycle, usage = await self._primary.extract(pdf)
            if cycle.operations:
                return cycle, usage
        except ExtractionError:
            pass
        fallback_cycle, fallback_usage = await self._fallback.extract(pdf)
        return fallback_cycle, usage + fallback_usage
