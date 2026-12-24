"""Il comando `cycle-generation`. A schermo solo numeri di operazione e conteggi, mai codici."""

import hashlib
from pathlib import Path
from typing import Annotated

import typer
from cycle_validation.errors import CycleValidationError

from cycle_generation.draft import make_draft
from cycle_generation.rdr import read_rdr
from cycle_generation.review import review
from cycle_generation.rules import DEFAULT_RULES, load_rules
from cycle_generation.workbook import write_workbook

app = typer.Typer(no_args_is_help=True, add_completion=False)


@app.callback()
def _main() -> None:
    """Bozza di un ciclo EJ200 da una RDR."""


@app.command("bozza")
def make(
    rdr: Annotated[Path, typer.Argument(help="Il PDF della RDR.", exists=True, dir_okay=False)],
    output: Annotated[
        Path | None, typer.Option("--uscita", help="L'Excel da scrivere; se no in runs/.")
    ] = None,
    rules: Annotated[
        Path, typer.Option("--operazioni", help="Il file delle operazioni.")
    ] = DEFAULT_RULES,
) -> None:
    """Legge la RDR e scrive l'Excel con la bozza del ciclo da completare."""
    try:
        known = load_rules(rules)
        read = read_rdr(rdr.read_bytes())
        draft = make_draft(read, known)
        # il nome non dice il codice della RDR: è l'impronta del file
        name = f"bozza-{hashlib.sha256(read.data).hexdigest()[:8]}.xlsx"
        path = output or Path("runs") / name
        write_workbook(draft, review(draft, read), path)
    except CycleValidationError as error:
        typer.echo(f"Bozza non fatta. {error}", err=True)
        raise typer.Exit(1) from error
    to_do = [operation.number for operation in draft.operations if operation.missing]
    typer.echo(f"Operazioni: {len(draft.operations)}, da completare: {', '.join(to_do) or '-'}")
    typer.echo(f"Scritto {path}. Leggi anche il foglio «Da guardare».")
