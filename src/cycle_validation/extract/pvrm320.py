"""Il parser senza modello delle stampe PVRM320: il primo che si prova.

Se la stampa ha il layout a colonne (quello vero dell'azienda) la legge `pvrm320_report.py`.
Altrimenti si prova il layout semplice, a righe con etichette, usato nei documenti di esempio:

    PVRM320 ...                      intestazione (ripetuta a ogni pagina)
    CYCLE: <codice>
    DESCRIPTION: <testo>
    ENGINE: EJ200
    REPAIR CODE: <codice>
    REFERENCES: RN-100 Issue 2; EF-200; RDR-300
    OP 0010 <descrizione, anche su più righe>
    MACHINE: <targa>
    DM: <data-module>, <data-module>
    NOTE: <testo>                    NON è un'operazione e non entra nelle descrizioni

Le operazioni ripetute su più pagine (stesso numero) si uniscono in una sola.
"""

import re
from dataclasses import dataclass, field
from typing import Any

from cycle_validation.domain.check import Usage
from cycle_validation.domain.cycle import Cycle, Operation, Source
from cycle_validation.errors import ExtractionError
from cycle_validation.extract.pvrm320_report import is_pvrm320_report, parse_pvrm320_report
from cycle_validation.ingest.pdf import PdfDocument

_PAGE_MARKER_LINE = re.compile(r"^PVRM320\b", re.IGNORECASE)
_OPERATION = re.compile(r"^OP\s+(?P<number>\d+)\s*(?:\(cont\.?\))?\s*(?P<text>.*)$", re.IGNORECASE)
_MACHINE = re.compile(r"^MACHINE:\s*(.+)$", re.IGNORECASE)
_DATA_MODULES = re.compile(r"^DM:\s*(.+)$", re.IGNORECASE)
_NOTE = re.compile(r"^NOTE\b:?\s*(.*)$", re.IGNORECASE)
_REFERENCES = re.compile(r"^REFERENCES:\s*(.+)$", re.IGNORECASE)
_ISSUE = re.compile(r"^(?P<code>\S+)\s+(?:issue|iss\.?)\s+(?P<issue>\S+)$", re.IGNORECASE)
_HEADER = {
    "cycle_code": re.compile(r"^CYCLE:\s*(.+)$", re.IGNORECASE),
    "cycle_description": re.compile(r"^DESCRIPTION:\s*(.+)$", re.IGNORECASE),
    "engine_model": re.compile(r"^ENGINE:\s*(.+)$", re.IGNORECASE),
    "repair_code": re.compile(r"^REPAIR CODE:\s*(.+)$", re.IGNORECASE),
}


@dataclass
class _Op:
    number: str
    text: list[str]
    machine: str | None = None
    modules: list[str] = field(default_factory=list)
    page: int | None = None


def _sources(raw: str) -> list[Source]:
    """Le fonti della riga REFERENCES: «<codice> Issue <n>» separati da «;»."""
    sources: list[Source] = []
    for part in (item.strip() for item in raw.split(";")):
        if match := _ISSUE.match(part):
            sources.append(Source(manual=match["code"], issue=match["issue"]))
        elif part:
            sources.append(Source(manual=part))
    return sources


def parse_pvrm320(pdf: PdfDocument) -> Cycle:
    """Legge una stampa PVRM320, nel layout a colonne (il vero) o in quello semplice."""
    if is_pvrm320_report(pdf):
        return parse_pvrm320_report(pdf)
    if not re.search(r"PVRM320", pdf.text, re.IGNORECASE):
        raise ExtractionError("Il PDF non ha il layout PVRM320.")
    head: dict[str, Any] = {}
    sources: list[Source] = []
    operations: dict[str, _Op] = {}
    current: _Op | None = None
    in_note = False
    for page in pdf.pages:
        for line in filter(None, map(str.strip, page.text.splitlines())):
            if _PAGE_MARKER_LINE.match(line):
                continue
            if _NOTE.match(line):
                in_note = True
            elif (m := _OPERATION.match(line)) is not None:
                in_note = False
                current = operations.setdefault(m["number"], _Op(m["number"], [], page=page.number))
                if m["text"].strip():
                    current.text.append(m["text"].strip())
            elif (m := _MACHINE.match(line)) is not None and current is not None:
                in_note = False
                current.machine = m[1].strip()
            elif (m := _DATA_MODULES.match(line)) is not None and current is not None:
                in_note = False
                current.modules += [x.strip() for x in m[1].split(",") if x.strip()]
            elif (found := _header_field(line)) is not None:
                head[found[0]] = found[1]
            elif (m := _REFERENCES.match(line)) is not None:
                sources.extend(_sources(m[1]))
            elif current is not None and not in_note:
                current.text.append(line)
    if not operations:
        raise ExtractionError("Nessuna operazione trovata nel layout PVRM320.")
    return Cycle(
        **head,
        sources=sources,
        operations=[
            Operation(
                operation_number=op.number,
                operation_description=" ".join(op.text),
                machine_tag=op.machine,
                task_codes=op.modules,
                page=op.page,
            )
            for op in operations.values()
        ],
    )


def _header_field(line: str) -> tuple[str, str] | None:
    """(campo del ciclo, valore) di una riga della testata; None se è un'altra riga."""
    for name, pattern in _HEADER.items():
        if (match := pattern.match(line)) is not None:
            return name, match[1].strip()
    return None


class Pvrm320LayoutExtractor:
    """L'estrattore con il parser PVRM320, senza modello."""

    async def extract(self, pdf: PdfDocument) -> tuple[Cycle, Usage]:
        return parse_pvrm320(pdf), Usage()
