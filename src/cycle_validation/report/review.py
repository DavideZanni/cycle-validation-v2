"""Le risposte di una o più validazioni raccolte per colonna, per rivederle una per una (21-12).

Legge il `payload.json` di un run (comando `run`) o il CSV scaricato dal frontend. Ogni testo
diventa un modello: i codici (parole con cifre) diventano `#` e le frasi del manuale «…», così
le risposte uguali a meno del codice finiscono nella stessa riga. Poi conta: quante volte,
in quali operazioni, le frasi ripetute dentro la stessa cella e lo stesso testo in più colonne
della stessa riga. Nessun codice a schermo.
"""

import csv
import json
import re
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

# Le colonne del payload (`legacy_payload.py`) con il nome che hanno nel frontend
PAYLOAD_COLUMNS = {
    "operationFeedback": "Descrizione",
    "targaCRespFeedback": "Targa",
    "taskCodeFeedback": "Task",
    "schedaFeedback": "Scheda",
    "technicalDetail": "DT",
}
SOURCE_COLUMN = "Fonti"
# Come comincia una cella di esito (il frontend sceglie il bollino da qui)
_VERDICT = re.compile(r"^(No errors found|Error found|Warning|N/A|Info)\b")
_CODE = re.compile(r"[\w./-]*\d(?:[\w./-]*\w)?")
_QUOTE = re.compile(r"«[^»]*»")
_SENTENCE = re.compile(r"(?<=[.!?])\s+")
# L'inizio dell'esito («Warning: [da guardare] », «Error found: »): non conta nel confronto delle frasi.
_VERDICT_LEAD = re.compile(r"^(?:Warning|Error found|Info|N/A)\s*[:-]?\s*(?:\[[^\]]*\]\s*)?")
_OPERATION_HEADER = re.compile(r"oper|num", re.IGNORECASE)
_SHOWN_OPERATIONS = 8


def template(text: str) -> str:
    """Il testo senza codici né frasi del manuale: `#` e «…»."""
    text = _QUOTE.sub("«…»", text)
    return " ".join(_CODE.sub("#", text).split())


@dataclass
class Cell:
    column: str
    where: str  # «010» oppure «ciclo 2 · 010»
    text: str


@dataclass
class Group:
    column: str
    template: str
    where: list[str] = field(default_factory=list)


def _payload_cells(payload: dict[str, Any], label: str) -> list[Cell]:
    cells: list[Cell] = []
    for index, source in enumerate(payload.get("sources") or []):
        text = source.get("sourceFeedback")
        if text:
            cells.append(Cell(SOURCE_COLUMN, f"{label}fonte {index + 1}", str(text)))
    for index, row in enumerate(payload.get("operations") or []):
        number = row.get("operationNumber") or str(index + 1)
        for key, column in PAYLOAD_COLUMNS.items():
            text = row.get(key)
            if text:
                cells.append(Cell(column, f"{label}{number}", str(text)))
    return cells


def _csv_cells(path: Path, label: str) -> list[Cell]:
    """Il CSV del frontend: sono colonne di esito quelle con celle che cominciano come un
    esito («No errors found», «Error found», «Warning», «N/A»); il nome resta quello del
    CSV."""
    text = path.read_text("utf-8-sig")
    dialect = csv.Sniffer().sniff(text[:4096], delimiters=",;\t")
    rows = list(csv.DictReader(text.splitlines(), dialect=dialect))
    if not rows:
        return []
    headers = list(rows[0])
    verdict_columns = [
        name for name in headers if any(_VERDICT.match(str(row.get(name) or "")) for row in rows)
    ]
    number_column = next((name for name in headers if _OPERATION_HEADER.search(name)), None)
    cells: list[Cell] = []
    for index, row in enumerate(rows):
        number = (row.get(number_column) if number_column else None) or str(index + 1)
        for name in verdict_columns:
            value = str(row.get(name) or "").strip()
            if value:
                cells.append(Cell(name, f"{label}{number}", value))
    return cells


def load_cells(paths: list[Path]) -> list[Cell]:
    """Le celle di esito di tutti i file: `payload.json`, un CSV, una cartella di run o una
    cartella con dentro più run (tutti i `payload.json` sotto, in ordine di nome)."""
    files: list[Path] = []
    for path in paths:
        if path.is_dir():
            inside = path / "payload.json"
            files += [inside] if inside.exists() else sorted(path.rglob("payload.json"))
        else:
            files.append(path)
    if not files:
        raise ValueError("nessun payload.json nelle cartelle date")
    cells: list[Cell] = []
    for number, path in enumerate(files, start=1):
        label = f"ciclo {number} · " if len(files) > 1 else ""
        if path.suffix.lower() == ".csv":
            cells += _csv_cells(path, label)
        else:
            cells += _payload_cells(json.loads(path.read_text("utf-8")), label)
    return cells


def groups(cells: list[Cell]) -> dict[str, list[Group]]:
    """Per colonna, i modelli dal più frequente."""
    found: dict[tuple[str, str], Group] = {}
    for cell in cells:
        key = (cell.column, template(cell.text))
        found.setdefault(key, Group(cell.column, key[1])).where.append(cell.where)
    by_column: dict[str, list[Group]] = defaultdict(list)
    for group in found.values():
        by_column[group.column].append(group)
    return {
        column: sorted(items, key=lambda item: -len(item.where))
        for column, items in by_column.items()
    }


def repeated_sentences(text: str) -> list[str]:
    """Le frasi che compaiono due volte nella stessa cella (a meno dei codici)."""
    seen: set[str] = set()
    twice: list[str] = []
    for sentence in _SENTENCE.split(text):
        shape = template(_VERDICT_LEAD.sub("", sentence))
        if len(shape) < 12:
            continue
        if shape in seen and shape not in twice:
            twice.append(shape)
        seen.add(shape)
    return twice


def same_in_row(cells: list[Cell]) -> list[tuple[str, list[str], str]]:
    """Lo stesso testo (non solo «N/A» o «No errors found.») in più colonne della stessa riga."""
    by_row: dict[str, dict[str, list[str]]] = defaultdict(lambda: defaultdict(list))
    for cell in cells:
        shape = template(cell.text)
        if shape not in ("N/A", "No errors found."):
            by_row[cell.where][shape].append(cell.column)
    return [
        (where, columns, shape)
        for where, shapes in by_row.items()
        for shape, columns in shapes.items()
        if len(columns) > 1
    ]


def _places(where: list[str]) -> str:
    shown = ", ".join(where[:_SHOWN_OPERATIONS])
    return shown + (
        f" e altre {len(where) - _SHOWN_OPERATIONS}" if len(where) > _SHOWN_OPERATIONS else ""
    )


def review_lines(cells: list[Cell]) -> list[str]:
    """Il riepilogo da leggere a schermo."""
    if not cells:
        return ["Nessuna cella di esito trovata."]
    by_column = groups(cells)
    lines = [
        f"Risposte: {len(cells)} celle, {sum(len(g) for g in by_column.values())} testi diversi."
    ]
    for column, items in by_column.items():
        total = sum(len(item.where) for item in items)
        lines.append("")
        lines.append(f"== {column}: {total} celle, {len(items)} testi diversi")
        for number, item in enumerate(items, start=1):
            lines.append(f"  [{column[:1]}{number}] {len(item.where)}× {item.template}")
            lines.append(f"        dove: {_places(item.where)}")
    inside = [(cell, repeated_sentences(cell.text)) for cell in cells]
    inside = [(cell, twice) for cell, twice in inside if twice]
    lines.append("")
    lines.append(f"== Frasi ripetute dentro la stessa cella: {len(inside)}")
    for cell, twice in inside:
        lines.append(f"  {cell.column} {cell.where}: {' | '.join(twice)}")
    rows = same_in_row(cells)
    lines.append("")
    lines.append(f"== Stesso testo in più colonne della stessa riga: {len(rows)}")
    for where, columns, shape in rows:
        lines.append(f"  {where} ({', '.join(columns)}): {shape}")
    return lines
