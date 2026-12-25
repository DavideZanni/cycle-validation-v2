"""Knowledge base con indici in memoria. È l'implementazione usata dalla cartella locale
e dai test; un adattatore su sorgenti remote può riusarla dopo aver scaricato i dati."""

import re
from collections.abc import Iterable, Mapping

from cycle_validation.kb.documents import read_lines
from cycle_validation.kb.port import (
    DocumentInfo,
    DrRecommendation,
    MachineTagEntry,
    ProcessSheetEntry,
    TaskLocation,
)
from cycle_validation.kb.task_text import find_task_in_text
from cycle_validation.recent import Recent
from cycle_validation.text import normalize_code, sheet_key

# Task con la sezione, il tipo e il numero, già normalizzato: `72-00-01REPAIR005`.
_SECTION_TASK = re.compile(r"\d{2}-\d{2}-\d{2},?[A-Z]+\d{3}")
STANDARD_PRACTICES_KIND = "SPM"


def outside_standard_practices(document: DocumentInfo) -> bool:
    """Il documento ha un tipo diverso da SPM (manuale del motore, procedura DR): i suoi codici
    del capitolo 70 sono rimandi. Senza tipo (EJ200, conoscenze di prova) non si sa: valgono."""
    kind = document.kind
    return kind is not None and normalize_code(kind) != STANDARD_PRACTICES_KIND


def without_false_chapter_70(tasks: Iterable[TaskLocation]) -> list[TaskLocation]:
    """MG155 (7-12): nei manuali del motore l'indice può avere come task una riga
    «TASK 70-42-00-350-002 (BLENDING…», che è il seguito di «… Refer to» e non un titolo. Quel
    task falso si toglie, e il task vero che lo precede (tagliato a metà frase) si allunga fino
    alla fine del falso, come lo darebbe l'ingestion corretta."""
    kept = list(tasks)
    false = {
        id(t)
        for t in kept
        if outside_standard_practices(t.document) and normalize_code(t.task).startswith("70-")
    }
    if not false:
        return kept
    wrong_ones = sorted((t for t in kept if id(t) in false), key=lambda t: t.line_start)
    kept = [t for t in kept if id(t) not in false]
    # (documento, ultima riga) → posizione: un dizionario invece di un giro su tutti i task
    ending: dict[tuple[str, int], int] = {}
    for position, task in enumerate(kept):
        ending.setdefault((task.document.key, task.line_end), position)
    for wrong in wrong_ones:
        found = ending.pop((wrong.document.key, wrong.line_start - 1), None)
        if found is not None:
            kept[found] = kept[found].model_copy(update={"line_end": wrong.line_end})
            ending.setdefault((wrong.document.key, wrong.line_end), found)
    return kept


_KEPT_TASKS = 5000  # task cercati nel testo che si ricordano


class _NotYet:
    """Un task mai cercato: `None` vuol dire cercato e non trovato."""


_NOT_YET = _NotYet()


class IndexedKnowledgeBase:
    """Una conoscenza già in memoria, con gli indici per cercare manuali, task, targhe, schede, DR."""

    def __init__(
        self,
        version: str,
        *,
        documents: Iterable[DocumentInfo] = (),
        aliases: Mapping[str, Iterable[str]] | None = None,
        tasks: Iterable[TaskLocation] = (),
        machine_tags: Iterable[MachineTagEntry] = (),
        process_sheets: Iterable[ProcessSheetEntry] = (),
        dr_recommendations: Iterable[DrRecommendation] = (),
    ) -> None:
        self._version = version
        self._documents = list(documents)
        self._by_name: dict[str, list[DocumentInfo]] = {}
        for document in self._documents:
            names = {document.key, *(aliases or {}).get(document.key, ())}
            if document.code:
                names.add(document.code)
            for name in {normalize_code(name) for name in names}:
                self._by_name.setdefault(name, []).append(document)
        self._tasks = {
            (location.document.key, normalize_code(location.task)): location
            for location in without_false_chapter_70(tasks)
        }
        # Task trovati nel testo perché l'indice non li ha (anche i mancati: None).
        self._from_text: Recent[tuple[str, str, bool], TaskLocation | None] = Recent(_KEPT_TASKS)
        self._tags = {normalize_code(entry.tag): entry for entry in machine_tags}
        self._sheets = {sheet_key(entry.code): entry for entry in process_sheets}
        self._dr: dict[str, list[DrRecommendation]] = {}
        for recommendation in dr_recommendations:
            key = normalize_code(recommendation.serial_number)
            self._dr.setdefault(key, []).append(recommendation)

    @property
    def version(self) -> str:
        return self._version

    def find_manuals(self, manual: str) -> list[DocumentInfo]:
        return list(self._by_name.get(normalize_code(manual), ()))

    def find_task(self, manual: str, task: str) -> TaskLocation | None:
        return self._task_in(self.find_manuals(manual), task)

    def find_task_in_kind(self, kind: str, task: str) -> TaskLocation | None:
        # nei documenti SPM un task si cita anche con la sola sezione (`70-00-01`)
        return self._task_in(self.documents_of_kind(kind), task, sections=True)

    def documents_of_kind(self, kind: str) -> list[DocumentInfo]:
        """I documenti di un tipo (`kind` del manifest, per esempio SPM)."""
        wanted = normalize_code(kind)
        return [d for d in self._documents if normalize_code(d.kind or "") == wanted]

    def _task_in(
        self, documents: list[DocumentInfo], task: str, *, sections: bool = False
    ) -> TaskLocation | None:
        """Il task nei documenti dati: prima nell'indice, poi cercando il titolo nel testo."""
        wanted = normalize_code(task)
        if len(documents) > 1 and _SECTION_TASK.fullmatch(wanted):
            return self._longest_in(documents, task, wanted, sections)
        for document in documents:
            location = self._tasks.get((document.key, wanted))
            if location is not None:
                return location
        # L'indice non ha il task (titolo in una forma che non riconosce): si cerca il titolo
        # nel testo dei documenti, con la stessa regola dell'indice.
        for document in documents:
            location = self._task_from_text(document, task, wanted, sections)
            if location is not None:
                return location
        return None

    def _longest_in(
        self, documents: list[DocumentInfo], task: str, wanted: str, sections: bool
    ) -> TaskLocation | None:
        """MG128: un task scritto con la sezione (`72-00-01 REPAIR 005`, `… CLEANING 001`) in un
        manuale diviso in più file. Il primo file che ha il titolo può avere solo la copertina o
        un elenco (21 righe, 1 riga): si prende il pezzo più lungo, nell'indice o nel testo."""
        found: list[TaskLocation] = []
        for document in documents:
            indexed = self._tasks.get((document.key, wanted))
            if indexed is not None:
                found.append(indexed)
            in_text = self._task_from_text(document, task, wanted, sections)
            if in_text is not None:
                found.append(in_text)
        return max(found, key=lambda item: item.n_lines, default=None)

    def _task_from_text(
        self, document: DocumentInfo, task: str, wanted: str, sections: bool
    ) -> TaskLocation | None:
        """Il task cercato nel testo di un documento; anche «non trovato» si ricorda."""
        key = (document.key, wanted, sections)
        known = self._from_text.get(key, _NOT_YET)
        if not isinstance(known, _NotYet):
            return known
        found = find_task_in_text(
            read_lines(document.path),
            task,
            sections=sections,
            standard_practices=not outside_standard_practices(document),
        )
        location = (
            None
            if found is None
            else TaskLocation(
                manual_key=document.key,
                task=task.strip(),
                document=document,
                line_start=found[0],
                line_end=found[1],
            )
        )
        self._from_text.put(key, location)
        return location

    def find_machine_tag(self, tag: str) -> MachineTagEntry | None:
        return self._tags.get(normalize_code(tag))

    def machine_tags(self) -> list[MachineTagEntry]:
        """Tutte le targhe: EJ200 le prende dalla conoscenza civile."""
        return list(self._tags.values())

    def find_process_sheet(self, code: str) -> ProcessSheetEntry | None:
        return self._sheets.get(sheet_key(code))

    def process_sheets(self) -> list[ProcessSheetEntry]:
        """Tutte le schede dell'indice (H18: una scheda che manca, tra altre con lo stesso
        prefisso)."""
        return list(self._sheets.values())

    def find_dr_recommendations(self, serial_number: str) -> list[DrRecommendation]:
        return list(self._dr.get(normalize_code(serial_number), ()))

    def dr_recommendations(self) -> list[DrRecommendation]:
        """Tutte le recommendation DR (MG161: il serial dal numero del DR)."""
        return [entry for items in self._dr.values() for entry in items]

    def uncertain_counts(self) -> dict[str, int]:
        """Voci con almeno un motivo di incertezza dall'indice (per `kb-check`)."""
        return {
            "targhe_incerte": sum(1 for entry in self._tags.values() if entry.uncertain),
            "schede_incerte": sum(1 for entry in self._sheets.values() if entry.uncertain),
            "recommendation_dr_incerte": sum(
                1 for items in self._dr.values() for entry in items if entry.uncertain
            ),
        }

    def stats(self) -> dict[str, int]:
        return {
            "documenti": len(self._documents),
            "task": len(self._tasks),
            "targhe": len(self._tags),
            "schede": len(self._sheets),
            "recommendation_dr": sum(len(items) for items in self._dr.values()),
        }
