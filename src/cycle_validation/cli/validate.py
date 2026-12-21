"""Comandi per validare: `run` (un ciclo, con i tre file del report), `risposte` (i testi delle
risposte raccolti per colonna) e `kb-check` (una conoscenza locale: conteggi e controllo dei
file)."""

import csv
from pathlib import Path
from typing import Annotated

import typer

from cycle_validation.cli.common import (
    app,
    build_dependencies,
    fail,
)
from cycle_validation.config import load_settings
from cycle_validation.domain.check import CheckName
from cycle_validation.errors import CycleValidationError
from cycle_validation.extract.from_file import FileCycleExtractor
from cycle_validation.kb.local import load_local_knowledge
from cycle_validation.pipeline import RunRequest, run_validation
from cycle_validation.report.review import load_cells, review_lines
from cycle_validation.resolve.dr import parse_selectors


@app.command("kb-check")
def kb_check(
    directory: Annotated[Path, typer.Argument(help="Cartella della knowledge base.")],
) -> None:
    """Carica una knowledge base locale e stampa i conteggi, voci incerte comprese.
    Fallisce anche per un `uncertainty.json` incoerente, che il servizio tollererebbe."""
    problems: list[str] = []
    try:
        kb = load_local_knowledge(directory, problems=problems)
    except CycleValidationError as error:
        raise fail(error) from error
    typer.echo(f"Knowledge base {kb.version}")
    for name, count in kb.stats().items():
        typer.echo(f"  {name}: {count}")
    for name, count in kb.uncertain_counts().items():
        typer.echo(f"  {name}: {count}")
    if problems:
        for problem in problems:
            typer.echo(f"Errore: {problem}")
        raise typer.Exit(code=1)


def _skip_checks(names: list[str]) -> frozenset[CheckName]:
    valid = {item.value: item for item in CheckName}
    unknown = [name for name in names if name not in valid]
    if unknown:
        raise typer.BadParameter(
            f"Controlli sconosciuti: {', '.join(unknown)}. Validi: {', '.join(valid)}."
        )
    return frozenset(valid[name] for name in names)


@app.command()
def run(
    pdf: Annotated[Path, typer.Argument(help="PDF del ciclo.")],
    profile: Annotated[str, typer.Option(help="mos | dr | ej200")] = "mos",
    cycle_json: Annotated[Path | None, typer.Option(help="Ciclo già estratto (JSON).")] = None,
    knowledge: Annotated[Path | None, typer.Option(help="Cartella della knowledge base.")] = None,
    machines: Annotated[Path | None, typer.Option(help="JSON delle macchine attive.")] = None,
    config: Annotated[Path | None, typer.Option(help="settings.yaml.")] = None,
    out: Annotated[Path, typer.Option(help="Cartella del run.")] = Path("runs/ultimo"),
    skip_check: Annotated[list[str] | None, typer.Option(help="Controllo da saltare.")] = None,
    serial_number: Annotated[str | None, typer.Option(help="DR: serial number.")] = None,
    condition: Annotated[
        str | None, typer.Option(help="DR: repair condition (1 oppure 1,2).")
    ] = None,
) -> None:
    """Valida un ciclo e scrive report.json, report.md e payload.json."""
    skipped = _skip_checks(skip_check or [])
    try:
        settings = load_settings(config)
        selectors = (
            parse_selectors(
                is_dr=profile == "dr", serial_number=serial_number, conditions=condition
            )
            if profile == "dr" or serial_number or condition
            else None
        )
        deps = build_dependencies(
            settings,
            profile,
            kb_dir=knowledge,
            machines_file=machines,
            extractor=FileCycleExtractor(cycle_json) if cycle_json else None,
            out_dir=out,
        )
        report = run_validation(
            RunRequest(pdf_path=pdf, selectors=selectors, skip_checks=skipped), deps, out
        )
    except (typer.BadParameter, CycleValidationError) as error:
        raise fail(error) from error
    counts = report.counts
    typer.echo(
        f"Ciclo {report.status.value}: {counts.corretto} corretti, {counts.warning} warning, "
        f"{counts.errato} errati, {counts.non_applicabile} non applicabili."
    )
    typer.echo(f"Risultati in {out}")


@app.command("risposte")
def responses(
    paths: Annotated[
        list[Path],
        typer.Argument(help="payload.json, cartelle di run o CSV scaricati dal frontend."),
    ],
) -> None:
    """I testi delle risposte per colonna, senza codici: quante volte e dove si ripetono."""
    missing = [path for path in paths if not path.exists()]
    if missing:
        raise fail(CycleValidationError(f"Non trovato: {missing[0]}"))
    try:
        cells = load_cells(paths)
    except (OSError, ValueError, csv.Error) as error:
        raise fail(CycleValidationError(f"File non letto: {error}")) from error
    for line in review_lines(cells):
        typer.echo(line)
