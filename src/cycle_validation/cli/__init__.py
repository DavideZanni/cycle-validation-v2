"""La riga di comando: `uv run cycle-validation <comando>` (`--help` per l'elenco).

Un file per gruppo di comandi, tutti registrati sulla stessa applicazione (`common.app`):

- `validate.py`: `run`, `kb-check`;
- `prints.py`: `leggi`, `confronta`, `manuali`;
- `trials.py`: le prove, `eval ...`;
- `company.py`: `qa`, `macchine`;
- `ej200.py`: `prova-ej200`, `ej200-manuali`;
- `common.py`: l'applicazione e le parti usate da più comandi.
"""

# ruff: noqa: I001 — l'ordine degli import è l'ordine dei comandi in `--help`
from cycle_validation.cli.common import app
from cycle_validation.cli import validate, prints, company, ej200, trials

__all__ = ["app", "company", "ej200", "prints", "trials", "validate"]
