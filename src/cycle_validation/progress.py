"""Le righe di avanzamento di una validazione (nel servizio: il log «Ciclo <impronta>: …»).

La pipeline fissa qui la funzione che scrive le righe; chi lavora più in basso (le sessioni del
modello, i controlli) la usa con `report` senza riceverla come argomento. Fuori da una
validazione `report` non fa niente. Nelle righe solo numeri di operazione, nomi dei controlli,
esiti, conteggi e tempi: mai testi o codici dei documenti (regole EJ200)."""

from collections.abc import Callable, Iterator
from contextlib import contextmanager
from contextvars import ContextVar

Progress = Callable[[str], None]

_CURRENT: ContextVar[Progress | None] = ContextVar("cycle_validation_progress", default=None)


@contextmanager
def reporting(progress: Progress) -> Iterator[None]:
    """Le righe di `report` vanno a `progress` finché dura il blocco (anche nei thread e nei
    task nati dentro, che copiano il contesto)."""
    token = _CURRENT.set(progress)
    try:
        yield
    finally:
        _CURRENT.reset(token)


def report(message: str) -> None:
    """Una riga di avanzamento, se c'è una validazione in corso."""
    progress = _CURRENT.get()
    if progress is not None:
        progress(message)
