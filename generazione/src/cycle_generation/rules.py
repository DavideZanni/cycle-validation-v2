"""Le operazioni che la bozza può contenere, lette da `config/operazioni.yaml`."""

from pathlib import Path
from typing import Annotated

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from cycle_generation.errors import GenerationError

DEFAULT_RULES = Path(__file__).parents[2] / "config" / "operazioni.yaml"
Number = Annotated[str, Field(pattern=r"^\d{3}$")]
Written = Annotated[str, Field(min_length=1)]


class _Strict(BaseModel):
    """Una voce scritta male nel file è un errore, non si ignora."""

    model_config = ConfigDict(extra="forbid", frozen=True)


class _Texts(_Strict):
    title: Written
    description: Written
    missing: tuple[str, ...] = ()
    dt: str = ""


class FixedRule(_Texts):
    """Un'operazione con il suo numero: quelle di ogni ciclo e la marcatura. `words`: altre parole,
    oltre al titolo, per riconoscerla in un ciclo vero (`confronta`)."""

    number: Number
    words: tuple[Written, ...] = ()


class StepRule(_Texts):
    """Un'operazione proposta quando un passo della RDR scrive una di queste parole."""

    number: Number | None = None
    words: Annotated[tuple[Written, ...], Field(min_length=1)]
    zones: bool = False
    table: bool = False


class Rules(_Strict):
    """Tutto il file `operazioni.yaml`."""

    dt_over: Annotated[int, Field(gt=0)]
    fixed: tuple[FixedRule, ...]
    from_rdr: tuple[StepRule, ...]
    marking: FixedRule

    @model_validator(mode="after")
    def _in_order(self) -> "Rules":
        usual = [rule.number for rule in self.from_rdr if rule.number]
        numbers = [*(rule.number for rule in self.fixed), *usual, self.marking.number]
        if len(set(numbers)) != len(numbers):
            raise ValueError("due operazioni hanno lo stesso numero")
        if not self.before or not self.after:
            raise ValueError("servono operazioni fisse prima e dopo quelle della RDR")
        return self

    @property
    def every(self) -> tuple[FixedRule | StepRule, ...]:
        """Tutte le operazioni che la bozza può avere."""
        return (*self.fixed, *self.from_rdr, self.marking)

    @property
    def before(self) -> tuple[FixedRule, ...]:
        """Le operazioni fisse prima di quelle della RDR."""
        first = min([r.number for r in self.from_rdr if r.number] + [self.marking.number])
        return tuple(sorted((r for r in self.fixed if r.number < first), key=lambda r: r.number))

    @property
    def after(self) -> tuple[FixedRule, ...]:
        """Le operazioni fisse dopo quelle della RDR e la marcatura."""
        known = {rule.number for rule in self.before}
        return tuple(
            sorted((r for r in self.fixed if r.number not in known), key=lambda r: r.number)
        )


def load_rules(path: Path = DEFAULT_RULES) -> Rules:
    """Le regole dal file; se è scritto male, l'errore dice in che punto."""
    try:
        return Rules.model_validate(yaml.safe_load(path.read_text("utf-8")))
    except (OSError, yaml.YAMLError) as error:
        raise GenerationError(f"{path.name} non si legge: {type(error).__name__}.") from error
    except ValidationError as error:
        first = error.errors()[0]
        where = ".".join(str(part) for part in first["loc"]) or "tutto il file"
        raise GenerationError(f"{path.name} non è valido, in {where}: {first['msg']}") from error
