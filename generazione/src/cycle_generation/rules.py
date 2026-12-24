"""Le operazioni che la bozza può contenere, lette da `config/operazioni.yaml`."""

from pathlib import Path
from typing import Annotated

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from cycle_generation.rdr import GenerationError

DEFAULT_RULES = Path(__file__).parents[2] / "config" / "operazioni.yaml"


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class OperationRule(_Strict):
    """Un'operazione: numero, testo e che cosa resta da scrivere alla persona."""

    number: str = Field(pattern=r"^\d{3}$")
    description: str = Field(min_length=1)
    missing: tuple[str, ...] = ()


class WordRule(OperationRule):
    """Un'operazione proposta solo se la RDR scrive una di queste parole."""

    words: Annotated[tuple[str, ...], Field(min_length=1)]


class Rules(_Strict):
    fixed: tuple[OperationRule, ...]
    from_rdr: tuple[WordRule, ...]
    marking: OperationRule

    @model_validator(mode="after")
    def _numbers_once(self) -> "Rules":
        numbers = [rule.number for rule in (*self.fixed, *self.from_rdr, self.marking)]
        if len(set(numbers)) != len(numbers):
            raise ValueError("due operazioni hanno lo stesso numero")
        return self


def load_rules(path: Path = DEFAULT_RULES) -> Rules:
    try:
        return Rules.model_validate(yaml.safe_load(path.read_text("utf-8")))
    except (OSError, yaml.YAMLError) as error:
        raise GenerationError(f"{path.name} non si legge: {type(error).__name__}.") from error
    except ValidationError as error:
        first = error.errors()[0]
        where = ".".join(str(part) for part in first["loc"]) or "tutto il file"
        raise GenerationError(f"{path.name} non è valido, in {where}: {first['msg']}") from error
