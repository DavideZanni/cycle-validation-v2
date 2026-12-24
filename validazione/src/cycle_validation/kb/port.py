"""Porta verso la conoscenza: le sole domande che i controlli fanno.

Controlli, agente e report dipendono da questa interfaccia, non dalla sorgente.
Un adattatore nuovo (snapshot S3, catalogo EJ200) deve solo implementarla
e superare la suite `tests/test_kb_contract.py`.
"""

import re
from pathlib import Path
from typing import Protocol

from pydantic import BaseModel, ConfigDict


class _Entry(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class DocumentInfo(_Entry):
    """Documento di riferimento disponibile come file di testo a righe.

    `code` raggruppa più issue della stessa pubblicazione; `kind` è il tipo
    (per EJ200: RN, EF, RDR); `published` e `partial` descrivono lo stato.
    """

    key: str
    path: Path
    version: str | None = None
    title: str = ""
    code: str | None = None
    kind: str | None = None
    published: bool = True
    partial: bool = False
    # Motivi di incertezza dall'indice (EJ200: copie diverse con lo stesso codice e issue).
    uncertain: tuple[str, ...] = ()


class TaskLocation(_Entry):
    """Dove sta un task dentro un documento: righe iniziale e finale, incluse, da 1."""

    manual_key: str
    task: str
    document: DocumentInfo
    line_start: int
    line_end: int

    @property
    def n_lines(self) -> int:
        """Quante righe ha il task."""
        return self.line_end - self.line_start + 1


# `uncertain`: motivi per cui l'indice considera incerta la voce (da `uncertainty.json` di
# knowledge-index, per esempio `valori_alternativi`, `da_record_parziale`). Vuoto = certa.


class MachineTagEntry(_Entry):
    """Una targa: codice, funzione, dubbi dell'ingestion."""

    tag: str
    function: str | None = None
    uncertain: tuple[str, ...] = ()


class ProcessSheetEntry(_Entry):
    """Una scheda di processo: codice, edizione, trattamento, famiglie di motore."""

    code: str
    edition: str | None = None
    treatment: str | None = None
    engine_families: tuple[str, ...] = ()
    uncertain: tuple[str, ...] = ()


class DrRecommendation(_Entry):
    """Una recommendation DR: serial number, condizioni, procedura, documento."""

    serial_number: str
    conditions: tuple[int, ...]
    procedure: str
    reference: str | None = None
    manual: str | None = None
    tasks: tuple[str, ...] = ()
    uncertain: tuple[str, ...] = ()


class CodeHit(_Entry):
    """MG189: un codice trovato in una pubblicazione che il ciclo non cita (EJ200)."""

    key: str
    kind: str | None = None
    page: int | None = None
    written: str = ""  # il codice come lo scrive il documento, senza spazi
    marking: bool = False  # MG215: vicino al codice il documento parla di marcatura


def codes_elsewhere(
    kb: object, patterns: dict[str, re.Pattern[str]], skip: set[str]
) -> dict[str, list[CodeHit]]:
    """MG189: dove stanno i codici nelle altre pubblicazioni, se la conoscenza sa cercarli
    (solo EJ200); {} per le altre."""
    method = getattr(kb, "codes_elsewhere", None)
    return dict(method(patterns, skip)) if callable(method) else {}


def process_sheets(kb: object) -> list[ProcessSheetEntry]:
    """Le schede dell'indice, se la conoscenza sa elencarle (EJ200 e i doppi dei test no)."""
    method = getattr(kb, "process_sheets", None)
    return list(method()) if callable(method) else []


def dr_recommendations(kb: object) -> list[DrRecommendation]:
    """Tutte le recommendation DR, se la conoscenza sa elencarle (EJ200 e i doppi dei test no)."""
    method = getattr(kb, "dr_recommendations", None)
    return list(method()) if callable(method) else []


class KnowledgeBase(Protocol):
    """Ogni metodo può sollevare SourceUnavailableError se la sorgente non risponde."""

    @property
    def version(self) -> str:
        """Identificativo della conoscenza usata: finisce nel report."""
        ...

    def find_manuals(self, manual: str) -> list[DocumentInfo]:
        """Documenti che rispondono a un nome o a un codice. Più di un codice = ambiguo."""
        ...

    def find_task(self, manual: str, task: str) -> TaskLocation | None:
        """Il task nei documenti del manuale, o None se non c'è."""
        ...

    def find_task_in_kind(self, kind: str, task: str) -> TaskLocation | None:
        """Il task in un documento qualsiasi di quel tipo (`kind` del manifest, per
        esempio SPM), quando il ciclo non cita il manuale che lo contiene."""
        ...

    def find_machine_tag(self, tag: str) -> MachineTagEntry | None:
        """La targa nell'indice delle macchine, o None se non c'è."""
        ...

    def find_process_sheet(self, code: str) -> ProcessSheetEntry | None:
        """La scheda di processo nell'indice, o None se non c'è."""
        ...

    def find_dr_recommendations(self, serial_number: str) -> list[DrRecommendation]:
        """Le recommendation DR di quel serial number (vuoto se nessuna)."""
        ...

    def stats(self) -> dict[str, int]:
        """Quanti documenti e voci ha la conoscenza, per tipo (per i log all'avvio)."""
        ...


def pinned(kb: KnowledgeBase) -> KnowledgeBase:
    """La versione pubblicata adesso, per una conoscenza che si aggiorna da sola (puntatore); le
    altre restano come sono. Può scaricare da S3."""
    current = getattr(type(kb), "current", None)
    found: KnowledgeBase = current(kb) if callable(current) else kb
    return found


def original_rows(kb: object, document: DocumentInfo, page: int) -> list[str] | None:
    """MG220: le righe della pagina nel PDF originale, se la conoscenza sa dov'è; None se no."""
    method = getattr(kb, "page_rows", None)
    return method(document, page) if callable(method) else None
