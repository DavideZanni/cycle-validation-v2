"""L'errore della generazione."""

from cycle_validation.errors import CycleValidationError


class GenerationError(CycleValidationError):
    """La bozza non si può fare: il messaggio dice che cosa fare."""
