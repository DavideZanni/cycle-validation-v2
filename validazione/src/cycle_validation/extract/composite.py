"""Estrazione a cascata: un estrattore principale (per esempio il parser di layout, zero
token) e uno di riserva (LLM) se il principale non riesce o non trova operazioni."""

from chatbot_ai_sdk.logging import get_logger

from cycle_validation.domain.check import Usage
from cycle_validation.domain.cycle import Cycle
from cycle_validation.errors import ExtractionError
from cycle_validation.extract.base import CycleExtractor
from cycle_validation.ingest.pdf import PdfDocument

log = get_logger(__name__)


class FallbackCycleExtractor:
    """Prova il parser; se non legge la stampa, usa il secondo estrattore."""

    def __init__(self, primary: CycleExtractor, fallback: CycleExtractor) -> None:
        self._primary = primary
        self._fallback = fallback

    async def extract(self, pdf: PdfDocument) -> tuple[Cycle, Usage]:
        """Il ciclo del primo estrattore; del secondo se il primo non legge o non trova
        operazioni."""
        usage = Usage()
        try:
            cycle, usage = await self._primary.extract(pdf)
            if cycle.operations:
                return cycle, usage
        except ExtractionError:
            pass
        except Exception as exc:
            # un guasto del parser (non una stampa illeggibile) non ferma la validazione: la
            # stampa si legge con il secondo estrattore. Nel log solo il tipo (il messaggio
            # può avere testo della stampa)
            log.warning(
                "Parser della stampa in errore (%s): uso il secondo estrattore.", type(exc).__name__
            )
        fallback_cycle, fallback_usage = await self._fallback.extract(pdf)
        return fallback_cycle, usage + fallback_usage
