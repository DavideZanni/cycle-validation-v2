"""Il comando `cycle-generation`. A schermo solo numeri di operazione e conteggi, mai codici."""

import hashlib
from dataclasses import replace
from pathlib import Path
from typing import Annotated

import typer
from cycle_validation.errors import CycleValidationError

from cycle_generation.compare import compare, read_written
from cycle_generation.documents import read_supplied
from cycle_generation.draft import Extras, make_draft
from cycle_generation.italian import DEFAULT_PHRASES, load_phrases
from cycle_generation.rdr import read_rdr
from cycle_generation.review import review
from cycle_generation.rules import DEFAULT_RULES, load_rules
from cycle_generation.tables import read_tables
from cycle_generation.workbook import write_workbook

app = typer.Typer(no_args_is_help=True, add_completion=False)
OTHER_NUMBER = (
    "Il numero della RDR nel nome del file è diverso da quello scritto dentro: controlla."
)


@app.callback()
def _main() -> None:
    """Bozza di un ciclo EJ200 da una RDR."""


@app.command("bozza")
def make(
    rdr: Annotated[Path, typer.Argument(help="Il PDF della RDR.", exists=True, dir_okay=False)],
    output: Annotated[
        Path | None, typer.Option("--uscita", help="L'Excel da scrivere; se no in runs/.")
    ] = None,
    documents: Annotated[
        list[Path] | None,
        typer.Option(
            "--documento",
            help="Un PDF citato dalla RDR (data module, RN, RI). Si può ripetere.",
            exists=True,
            dir_okay=False,
        ),
    ] = None,
    tables: Annotated[
        list[Path] | None,
        typer.Option(
            "--tabella",
            help="La tabella di correlazione di FPI o attacco acido (.xlsx). Si può ripetere.",
            exists=True,
            dir_okay=False,
        ),
    ] = None,
    rules: Annotated[
        Path, typer.Option("--operazioni", help="Il file delle operazioni.")
    ] = DEFAULT_RULES,
    phrases: Annotated[
        Path, typer.Option("--frasi", help="Il file delle frasi tradotte.")
    ] = DEFAULT_PHRASES,
) -> None:
    """Legge la RDR e scrive l'Excel con la bozza del ciclo da completare."""
    try:
        known = load_rules(rules)
        supplied, problems = read_supplied([(p.name, p.read_bytes()) for p in documents or ()])
        extras = Extras(
            read_tables(tuple(tables)) if tables else None, supplied, load_phrases(phrases)
        )
        read = read_rdr(rdr.read_bytes())
        draft = make_draft(read, known, extras)
        first = [OTHER_NUMBER] if read.other_number_in(rdr.name) else []
        draft = replace(draft, notes=(*first, *problems, *draft.notes))
        # il nome non dice il codice della RDR: è l'impronta del file
        name = f"bozza-{hashlib.sha256(read.data).hexdigest()[:8]}.xlsx"
        path = output or Path("runs") / name
        write_workbook(draft, read, review(draft, read, supplied), path, supplied)
    except CycleValidationError as error:
        typer.echo(f"Bozza non fatta. {error}", err=True)
        raise typer.Exit(1) from error
    to_do = [operation.number for operation in draft.operations if operation.missing]
    typer.echo(f"Operazioni: {', '.join(operation.number for operation in draft.operations)}")
    typer.echo(f"Da completare: {', '.join(to_do) or '-'}")
    typer.echo(f"Scritto {path}. Leggi anche i fogli «Passi» e «Da guardare».")


@app.command("confronta")
def compare_with_the_written_cycle(
    rdr: Annotated[Path, typer.Argument(help="Il PDF della RDR.", exists=True, dir_okay=False)],
    cycle: Annotated[
        Path,
        typer.Argument(
            metavar="CICLO",
            help="La stampa del ciclo scritto da una persona per quella RDR.",
            exists=True,
            dir_okay=False,
        ),
    ],
    rules: Annotated[
        Path, typer.Option("--operazioni", help="Il file delle operazioni.")
    ] = DEFAULT_RULES,
) -> None:
    """Confronta la bozza con il ciclo vero della stessa RDR: quante operazioni uguali, mancanti e di
    troppo. Solo a schermo, senza codici; non scrive file."""
    try:
        known = load_rules(rules)
        draft = make_draft(read_rdr(rdr.read_bytes()), known)
        lines = compare(draft, read_written(cycle.read_bytes()), known).lines()
    except CycleValidationError as error:
        typer.echo(f"Confronto non fatto. {error}", err=True)
        raise typer.Exit(1) from error
    for line in lines:
        typer.echo(line)
