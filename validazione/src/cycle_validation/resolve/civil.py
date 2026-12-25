"""Risoluzione dei riferimenti del ciclo nelle voci della knowledge base."""

import re
from collections.abc import Sequence
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from cycle_validation.checks.uncertainty import describe, is_doubtful
from cycle_validation.domain.check import SIMILAR_LEAD, Reason
from cycle_validation.domain.cycle import Cycle, Operation, Source
from cycle_validation.kb.documents import Stamp, full_task_codes, read_lines, stamp_of
from cycle_validation.kb.memory import STANDARD_PRACTICES_KIND, outside_standard_practices
from cycle_validation.kb.port import DocumentInfo, KnowledgeBase, TaskLocation
from cycle_validation.kb.task_text import (
    find_task_in_text,
    has_code,
    joined_clean,
    task_section,
)
from cycle_validation.text import normalize_code, without_issue

_NUMBERS = re.compile(r"\d+")
# Una fonte che cita solo la sezione ATA, con o senza `CIR` davanti (`CIR 72-00-01`).
_SECTION_ONLY = re.compile(r"^(?:CIR)?(\d{2}-\d{2}-\d{2})$")

# Il capitolo 70 dei manuali GE è quello delle pratiche standard: i suoi task stanno nel
# manuale SPM anche quando il ciclo cita solo il manuale del motore ("TASK 70-11-00-350-002
# ABC123456 TASK 72-11-31-..."). Il tipo è il `kind` dei documenti nel manifest.
_STANDARD_PRACTICES_TASK = re.compile(r"70-")
# Una procedura DR citata come nella stampa ("D.R. CASE #00000000", "DR CASE 00000000"):
# nella conoscenza il suo codice è il solo numero.
_DR_CASE_NAME = re.compile(r"^\s*D\.?\s*R\.?\s*(?:CASE)?[\s/#]*(\d{6,})\s*$", re.IGNORECASE)


@dataclass(frozen=True)
class DocumentResolution:
    """Esito della ricerca di un documento: quello scelto e l'eventuale problema."""

    document: DocumentInfo | None
    problem: Reason | None = None
    message: str = ""


@dataclass(frozen=True)
class OperationRefs:
    """I task di un'operazione trovati nei manuali e quelli che mancano."""

    found: tuple[TaskLocation, ...]
    missing: tuple[str, ...]


def version_key(document: DocumentInfo) -> tuple[tuple[int, ...], str]:
    """La chiave per ordinare le versioni di un documento (dalla più vecchia)."""
    version = document.version or ""
    return tuple(int(number) for number in _NUMBERS.findall(version)), version


def _similar_hint(name: str, kb: KnowledgeBase) -> str:
    """MG91: un codice del catalogo a un carattere da quello citato (solo EJ200, che ha
    `similar_codes`). L'esito resta FONTE_ASSENTE: è un suggerimento, non una prova."""
    similar = getattr(kb, "similar_codes", None)
    codes: list[str] = similar(name) if callable(similar) else []
    if not codes:
        return ""
    return f" {SIMILAR_LEAD} {' o '.join(codes)}? Differisce di un carattere: da controllare."


def resolve_document(
    name: str, kb: KnowledgeBase, issue: str | None = None, *, hint: bool = True
) -> DocumentResolution:
    """Sceglie la pubblicazione disponibile più recente e segnala ciò che non torna. `hint`:
    se manca, propone il codice del catalogo a un carattere da quello citato."""
    candidates = kb.find_manuals(name)
    if not candidates and (case := _DR_CASE_NAME.match(name)) is not None:
        candidates = kb.find_manuals(case[1])
    if not candidates:
        return DocumentResolution(
            None,
            Reason.FONTE_ASSENTE,
            f"Il riferimento {name} non è nella knowledge base."
            + (_similar_hint(name, kb) if hint else ""),
        )
    codes = {document.code or document.key for document in candidates}
    if len(codes) > 1:
        listed = ", ".join(sorted(codes))
        return DocumentResolution(
            None,
            Reason.RIFERIMENTO_AMBIGUO,
            f"Il riferimento {name} corrisponde a più pubblicazioni: {listed}.",
        )
    published = [document for document in candidates if document.published]
    if not published:
        return DocumentResolution(
            None, Reason.FONTE_ASSENTE, f"Il documento {name} risulta non pubblicato."
        )
    # Un documento segnato come incompleto si usa come gli altri (deciso dall'utente l'8-12:
    # l'etichetta esce anche su documenti buoni): conta solo dove manca davvero qualcosa.
    chosen = max(published, key=version_key)
    if issue is not None:
        if chosen.version is None:
            return DocumentResolution(
                chosen,
                Reason.VERSIONE_DIVERSA,
                f"Il ciclo cita la issue {issue} di {name}, ma la issue disponibile non è nota.",
            )
        if normalize_code(issue) != normalize_code(chosen.version):
            return DocumentResolution(
                chosen,
                Reason.VERSIONE_DIVERSA,
                f"Il ciclo cita la issue {issue} di {name}; quella disponibile è {chosen.version}.",
            )
    if is_doubtful(chosen.uncertain):
        return DocumentResolution(
            chosen,
            Reason.DATO_INCERTO,
            f"Il documento {chosen.key} è disponibile.{describe(chosen.uncertain)}",
        )
    return DocumentResolution(chosen)


def names_document(text: str | None, manual: str) -> bool:
    """Il testo cita il documento, con la issue o senza."""
    # dopo il codice niente altre cifre, se no è un codice più lungo
    code = re.compile(rf"(?<![A-Z0-9]){re.escape(without_issue(manual))}(?!\d)")
    return code.search((text or "").upper()) is not None


def other_issue(name: str, kb: KnowledgeBase) -> DocumentInfo | None:
    """MG212 (scelta dell'utente, 22-12), solo EJ200: il ciclo scrive la issue attaccata al codice
    (`RN-1000-09`) e la conoscenza ha solo un'altra issue: la più recente. None se la issue
    citata c'è, se manca tutto o se il riferimento è ambiguo."""
    code = without_issue(name)
    if code == normalize_code(name) or kb.find_manuals(name):
        return None
    return resolve_document(code, kb, hint=False).document


def _unique(names: Sequence[str]) -> list[str]:
    seen: dict[str, str] = {}
    for name in names:
        seen.setdefault(normalize_code(name), name)
    return list(seen.values())


def linked_sources(cycle: Cycle, operation: Operation) -> list[Source]:
    """Fonti con lo stesso repair code dell'operazione; se nessuna, tutte le fonti."""
    if operation.repair_code is not None:
        wanted = normalize_code(operation.repair_code)
        linked = [
            source
            for source in cycle.sources
            if source.repair_code is not None and normalize_code(source.repair_code) == wanted
        ]
        if linked:
            return linked
    return list(cycle.sources)


def _all_manuals(cycle: Cycle) -> list[str]:
    """I manuali di tutte le fonti del ciclo."""
    return _unique([source.manual for source in cycle.sources])


def manuals_for_operation(cycle: Cycle, operation: Operation) -> list[str]:
    """I manuali delle fonti collegate all'operazione."""
    return _unique([source.manual for source in linked_sources(cycle, operation)])


def locate_task(kb: KnowledgeBase, manuals: Sequence[str], task: str) -> TaskLocation | None:
    """Il task nei manuali indicati. Un task delle pratiche standard (capitolo 70) si cerca
    **prima** nei documenti SPM: il manuale del motore lo cita spesso su una riga a sé
    («TASK 70-42-00-350-002»), che la ricerca nel testo scambierebbe per il suo titolo."""
    chapter_70 = _STANDARD_PRACTICES_TASK.match(normalize_code(task)) is not None
    if chapter_70:
        hit = kb.find_task_in_kind(STANDARD_PRACTICES_KIND, task)
        if hit is not None:
            return hit
    for manual in manuals:
        hit = kb.find_task(manual, task)
        # MG155: un codice del capitolo 70 in un manuale del motore è un rimando, non il task
        if hit is not None and not (chapter_70 and outside_standard_practices(hit.document)):
            return hit
    return None


def documents_of_kind(kb: object, kind: str) -> list[DocumentInfo]:
    """I documenti di un tipo, se la conoscenza sa elencarli (EJ200 no)."""
    method = getattr(kb, "documents_of_kind", None)
    return list(method(kind)) if callable(method) else []


# Codice completo di un task: la famiglia è tutto tranne l'ultimo gruppo (70-42-00-350).
_FULL_TASK = re.compile(r"^(\d{2}-\d{2}-\d{2}-\d{3})-\d{3}$")


def task_family(code: str) -> str | None:
    """La famiglia di un codice di task completo («70-42-00-350-002» → «70-42-00-350»); None se il
    codice non è completo."""
    match = _FULL_TASK.match(normalize_code(code))
    return match[1] if match else None


@lru_cache(maxsize=512)
def _cached_joined(path: str, stamp: Stamp) -> str:
    return joined_clean(read_lines(Path(path)))


def _joined(path: Path) -> str:
    try:
        return _cached_joined(str(path), stamp_of(path))
    except OSError:
        return joined_clean(read_lines(path))  # read_lines dà l'errore giusto


def wrong_code_siblings(kb: KnowledgeBase, manuals: Sequence[str], task: str) -> list[str]:
    """Se il codice completo non compare **in nessun punto** dei documenti dove dovrebbe stare,
    ma quei documenti hanno altri task della stessa famiglia (stesse prime quattro parti), il
    codice è quasi certamente sbagliato: si danno i fratelli trovati. Altrimenti `[]` (il
    documento può semplicemente mancare dalla conoscenza)."""
    wanted = normalize_code(task)
    prefix = task_family(wanted)
    if prefix is None:
        return []
    documents = [document for manual in manuals for document in kb.find_manuals(manual)]
    if _STANDARD_PRACTICES_TASK.match(wanted):
        documents += documents_of_kind(kb, STANDARD_PRACTICES_KIND)
    family = prefix + "-"
    siblings: set[str] = set()
    seen: set[str] = set()
    for document in documents:
        if document.key in seen:
            continue
        seen.add(document.key)
        codes = full_task_codes(document.path)
        if wanted in codes or has_code(_joined(document.path), wanted):
            return []
        siblings.update(code for code in codes if code.startswith(family))
    siblings.discard(wanted)
    return sorted(siblings)


def header_task_codes(cycle: Cycle, operation: Operation) -> list[str]:
    """I task della testata per l'operazione: la nota in testata se la stampa la dice, se no i
    task delle fonti; solo quelli della sua riparazione, se si sa."""
    if cycle.header_tasks is not None:
        written = [(repair or None, task) for repair, task in cycle.header_tasks.items()]
    else:
        written = [(source.repair_code, source.task) for source in cycle.sources if source.task]
    return _unique(
        [
            task
            for repair, task in written
            if task
            and (
                operation.repair_code is None
                or repair is None
                or normalize_code(repair) == normalize_code(operation.repair_code)
            )
        ]
    )


def cited_sibling(cycle: Cycle, operation: Operation, siblings: Sequence[str]) -> str | None:
    """MG177: tra i task della stessa famiglia che il manuale ha, quello che il ciclo stesso
    cita (testata o fonti, come la nota 005): è quasi certamente il codice giusto."""
    cited = header_task_codes(cycle, operation) + [
        source.task for source in linked_sources(cycle, operation) if source.task
    ]
    found = set(siblings)
    for task in cited:
        if normalize_code(task) in found:
            return normalize_code(task)
    return None


_SPM_FULL = re.compile(r"^(?P<section>70-\d{2}-\d{2})-(?P<function>\d{3})-\d{3}$")


def spm_code_not_in_spm(
    kb: KnowledgeBase, cycle: Cycle, operation: Operation, code: str
) -> str | None:
    """MG148 (7-12): un codice del capitolo 70 che l'SPM non ha, mentre l'SPM c'è e non ha
    nessun task della sua sezione, e la testata cita un task SPM (trovato) con la stessa
    funzione (`350`). Il task della testata, da proporre; None se non vale."""
    wanted = _SPM_FULL.match(normalize_code(code))
    spm = documents_of_kind(kb, STANDARD_PRACTICES_KIND)
    if wanted is None or not spm:
        return None
    section = wanted["section"] + "-"
    for document in spm:
        if any(found.startswith(section) for found in full_task_codes(document.path)):
            return None
    for task in header_task_codes(cycle, operation):
        header = _SPM_FULL.match(normalize_code(task))
        if (
            header is not None
            and header["function"] == wanted["function"]
            and kb.find_task_in_kind(STANDARD_PRACTICES_KIND, task) is not None
        ):
            return task
    return None


def missing_source_tasks(
    kb: KnowledgeBase, cycle: Cycle, operation: Operation, code: str
) -> list[str]:
    """MG142 (7-12): i task delle fonti dell'operazione (il REPAIR della testata) che la
    conoscenza non ha. Se ce n'è uno, il manuale c'è solo in parte: i «fratelli» di un codice
    mancante vengono da un altro file (l'ispezione) e il codice può stare proprio nel file che
    manca. Il codice cercato non conta come prova (può essere lui quello sbagliato)."""
    missing: list[str] = []
    for source in linked_sources(cycle, operation):
        task = source.task
        if not task or normalize_code(task) == normalize_code(code):
            continue
        section = cited_section(task)
        if section is not None:
            if not section_locations(kb, source.manual, section):
                missing.append(task)
        elif locate_task(kb, [source.manual], task) is None:
            missing.append(task)
    return _unique(missing)


def partial_manual_note(missing: Sequence[str], siblings: Sequence[str]) -> str:
    """La frase del WARNING al posto di TASK_INESISTENTE quando il manuale c'è solo in parte."""
    return (
        f"Il manuale è nella conoscenza solo in parte: manca il task della fonte "
        f"({', '.join(missing)}) e il codice può stare proprio lì (nella conoscenza ci sono "
        f"{', '.join(siblings[:5])}). Da controllare sul manuale."
    )


def cited_section(task: str | None) -> str | None:
    """La sezione ATA, se la fonte cita solo quella (`CIR 72-00-01` → `72-00-01`)."""
    match = _SECTION_ONLY.match(normalize_code(task or ""))
    return match.group(1) if match else None


def section_locations(kb: KnowledgeBase, manual: str, section: str) -> list[TaskLocation]:
    """I task di una sezione ATA nei documenti del manuale: in ogni documento, dal primo titolo
    della sezione (`CIR 72-00-01, REPAIR 002`, `72-00-01-110-001 ...`) al titolo di un'altra
    sezione. Nei manuali GE ogni CIR (ispezione, ogni REPAIR) è spesso un file a sé."""
    locations: list[TaskLocation] = []
    for document in kb.find_manuals(manual):
        if not document.published:
            continue
        found = find_task_in_text(read_lines(document.path), section, sections=True)
        if found is not None:
            locations.append(
                TaskLocation(
                    manual_key=document.key,
                    task=section,
                    document=document,
                    line_start=found[0],
                    line_end=found[1],
                )
            )
    return locations


def resolve_operation(cycle: Cycle, operation: Operation, kb: KnowledgeBase) -> OperationRefs:
    """Cerca ogni task code dell'operazione nei manuali delle fonti collegate (e, per il
    capitolo 70, nel manuale SPM)."""
    manuals = manuals_for_operation(cycle, operation)
    found: list[TaskLocation] = []
    missing: list[str] = []
    for code in operation.task_codes:
        location = locate_task(kb, manuals, code)
        if location is None:
            missing.append(code)
        else:
            found.append(location)
    return OperationRefs(tuple(found), tuple(missing))


# Nei manuali GE la sezione d'ispezione di un pezzo è `<sezione> INSPECTION 00N` (come i
# `REPAIR 00N`), spesso un file a sé. Se ne cercano le prime.
_INSPECTION_NUMBERS = ("001", "002", "003")


def inspection_locations(cycle: Cycle, kb: KnowledgeBase) -> tuple[TaskLocation, ...]:
    """Le ispezioni del manuale del motore citate dal ciclo (I8), in due forme:

    - la sezione d'ispezione di ogni sezione citata dalle fonti (`72-00-01 REPAIR 001` →
      `72-00-01 INSPECTION 001`, nello stesso manuale);
    - i task d'ispezione con il codice completo (gruppo 200: `72-00-01-200-801`) citati dalle
      fonti o da una qualsiasi operazione del ciclo (stampe MOS del 27-11: la nota della
      testata e la prima operazione citano il task SPM della raccordatura **e** il task
      d'ispezione delle pale), cercati nei manuali delle fonti.

    Il capitolo 70 (pratiche standard) non ha un'ispezione del motore."""
    found: list[TaskLocation] = []
    for source in cycle.sources:
        section = task_section(source.task or "")
        if section is None or _STANDARD_PRACTICES_TASK.match(section):
            continue
        for number in _INSPECTION_NUMBERS:
            hit = kb.find_task(source.manual, f"{section} INSPECTION {number}")
            if hit is not None:
                found.append(hit)
    cited = [source.task or "" for source in cycle.sources]
    cited += [task for operation in cycle.operations for task in operation.task_codes]
    manuals = _all_manuals(cycle)
    for task in _unique([normalize_code(task) for task in cited if is_inspection_task(task)]):
        if (hit := locate_task(kb, manuals, task)) is not None:
            found.append(hit)
    return dedupe_locations(found)


# MG122: rimando a una parte del manuale senza la parola TASK, nella descrizione:
# «RIFERIMENTO ESM 72-00-00, CLEANING 001», «REFER TO 72-00-00, CLEANING 001».
_SECTION_REFERENCE = re.compile(
    r"(?<![\dA-Za-z-])(?P<section>\d{2}-\d{2}-\d{2}),?\s+"
    r"(?P<kind>CLEANING|INSPECTION|REPAIR|CHECK)\s+(?P<number>\d{3})(?![\dA-Za-z])",
    re.IGNORECASE,
)


def referenced_locations(
    cycle: Cycle, operation: Operation, kb: KnowledgeBase
) -> tuple[TaskLocation, ...]:
    """Le parti del manuale che la descrizione nomina con sezione, tipo e numero (MG122), cercate
    nei manuali delle fonti: il modello riceve, per esempio, la pulizia a cui la stampa rimanda.
    Quelle che non si trovano non contano (nessun avviso in più)."""
    manuals = _all_manuals(cycle)
    found: list[TaskLocation] = []
    for match in _SECTION_REFERENCE.finditer(operation.operation_description):
        task = f"{match['section']} {match['kind'].upper()} {match['number']}"
        if (hit := locate_task(kb, manuals, task)) is not None:
            found.append(hit)
    return dedupe_locations(found)


def sheet_task_locations(
    cycle: Cycle, operation: Operation, kb: KnowledgeBase
) -> tuple[TaskLocation, ...]:
    """MG127: il task scritto accanto alla scheda (SP.ORIG, di solito un task SPM: attacco
    chimico, liquidi penetranti) per il confronto della descrizione. Se non si trova, niente."""
    if operation.process_sheet is None or not operation.original_task:
        return ()
    manuals = _all_manuals(cycle)
    hit = locate_task(kb, manuals, operation.original_task)
    return (hit,) if hit is not None else ()


# Task d'ispezione con il codice completo: il terzo gruppo è 2xx (ispezione e controllo).
_INSPECTION_FULL_TASK = re.compile(r"^(?!70-)\d{2}-\d{2}-\d{2}-2\d{2}-\d{3}$")


def is_inspection_task(task: str) -> bool:
    """Il task è un'ispezione del manuale del motore: `... INSPECTION 001` o un codice
    completo del gruppo 200, fuori dal capitolo 70."""
    code = normalize_code(task)
    if _STANDARD_PRACTICES_TASK.match(code):
        return False
    return "INSPECTION" in code.upper() or _INSPECTION_FULL_TASK.match(code) is not None


def dedupe_locations(locations: Sequence[TaskLocation]) -> tuple[TaskLocation, ...]:
    """Ogni parte di documento una volta sola, nell'ordine in cui compare."""
    seen: dict[tuple[str, int], TaskLocation] = {}
    for location in locations:
        seen.setdefault((location.document.key, location.line_start), location)
    return tuple(seen.values())


def whole_document(document: DocumentInfo) -> TaskLocation:
    """Tutto il documento come testo di riferimento."""
    return TaskLocation(
        manual_key=document.key,
        task="",
        document=document,
        line_start=1,
        line_end=max(len(read_lines(document.path)), 1),
    )


def cited_documents(
    cycle: Cycle, kb: KnowledgeBase, order: Sequence[str], operation: Operation | None = None
) -> list[DocumentInfo]:
    """Documenti citati dalle fonti e disponibili, ordinati per tipo secondo `order`. Con
    `operation` anche quelli che l'operazione nomina e che ci sono solo con un'altra issue
    (MG212): per le altre operazioni no, si confronterebbero con il documento sbagliato."""
    documents: dict[str, DocumentInfo] = {}
    for source in cycle.sources:
        document = resolve_document(source.manual, kb).document
        if (
            document is None
            and operation is not None
            and names_document(operation.operation_description, source.manual)
        ):
            document = other_issue(source.manual, kb)
        if document is not None:
            documents.setdefault(document.key, document)
    ranks = {normalize_code(kind): rank for rank, kind in enumerate(order)}

    def rank(document: DocumentInfo) -> int:
        return ranks.get(normalize_code(document.kind or ""), len(ranks))

    return sorted(documents.values(), key=rank)


def context_locations(
    cycle: Cycle,
    operation: Operation,
    kb: KnowledgeBase,
    *,
    extra_tasks: Sequence[tuple[str | None, str]] = (),
    extra_documents: Sequence[DocumentInfo] = (),
    families: bool = True,
) -> tuple[TaskLocation, ...]:
    """Testo con cui confrontare l'operazione: i suoi task; se non ne ha di risolti,
    i task delle fonti collegate; infine quelli aggiunti dal profilo (per DR). Se nessuno
    di questi si trova, i documenti interi di `extra_documents` (la procedura DR).

    Una fonte senza task può essere un documento che è tutto un task (LEAP): l'indice gli
    dà come codice del task il codice del documento, quindi si prova quello (e la chiave).
    Un task DR senza manuale si cerca nei manuali citati dal ciclo per l'operazione. Una
    fonte che cita solo la sezione ATA porta tutti i task di quella sezione. Con
    `families=False` i task SPM restano quelli citati (li allarga poi `fit_spm_families`)."""
    found = resolve_operation(cycle, operation, kb).found
    if found:
        return fit_spm_families(found) if families else dedupe_locations(found)
    sources = linked_sources(cycle, operation)
    pairs: list[tuple[str, str]] = []
    sections: list[TaskLocation] = []
    for source in sources:
        if (section := cited_section(source.task)) is not None:
            # la fonte cita solo la sezione: tutti i suoi task nel manuale
            sections += section_locations(kb, source.manual, section)
            continue
        if source.task is not None:
            pairs.append((source.manual, source.task))
            continue
        document = resolve_document(source.manual, kb).document
        if document is not None:
            names = _unique([name for name in (document.code, document.key) if name])
            pairs += [(source.manual, name) for name in names]
    manuals = _unique([source.manual for source in sources])
    lookups = [([manual], task) for manual, task in pairs]
    for manual, task in extra_tasks:
        lookups.append(([manual] if manual is not None else manuals, task))
    locations = [hit for names, task in lookups if (hit := locate_task(kb, names, task))]
    locations += sections
    if not locations:
        locations = [whole_document(document) for document in extra_documents]
    if not locations:
        locations = list(same_repair_locations(cycle, operation, kb))
    return fit_spm_families(locations) if families else dedupe_locations(locations)


def fit_spm_families(
    locations: Sequence[TaskLocation], max_lines: int | None = None
) -> tuple[TaskLocation, ...]:
    """Allarga ogni task SPM alla sua famiglia (`spm_family`). MG118: con `max_lines` (le righe
    che restano per questi testi nel messaggio) la famiglia si allarga solo finché il totale ci
    sta: senza, un'operazione che stava nel messaggio passava agli strumenti (151 su 150). Se i
    task citati da soli non ci stanno già, si usano comunque gli strumenti e si allarga tutto."""
    result = list(dedupe_locations(locations))
    tight = max_lines is not None and sum(item.n_lines for item in result) <= max_lines
    for index, hit in enumerate(result):
        limit = SPM_FAMILY_MAX_LINES
        if tight and max_lines is not None:
            others = sum(item.n_lines for other, item in enumerate(result) if other != index)
            limit = min(limit, max_lines - others)
        result[index] = spm_family(hit, limit)
    return dedupe_locations(result)


# MG115: righe al massimo del testo di una famiglia di task SPM, perché il testo dato al modello
# deve restare nel messaggio (`inline_max_lines`, 150, con il resto dell'operazione).
SPM_FAMILY_MAX_LINES = 120


def _family_spans(location: TaskLocation) -> tuple[tuple[int, int], ...]:
    """Le righe (prima, ultima) dei task della stessa famiglia SPM del task di `location`, in
    ordine nel documento; vuota se il documento non è un SPM o il codice non è un task intero."""
    document = location.document
    if (document.kind or "").upper() != STANDARD_PRACTICES_KIND:
        return ()
    prefix = task_family(location.task)
    if prefix is None:
        return ()
    codes = full_task_codes(document.path)  # se il documento non si apre, dà l'errore giusto
    return _cached_family(str(document.path), stamp_of(document.path), f"{prefix}-", codes)


@lru_cache(maxsize=512)
def _cached_family(
    path: str, stamp: Stamp, family: str, codes: frozenset[str]
) -> tuple[tuple[int, int], ...]:
    """Le righe dei task della famiglia: si cercano in tutto il documento, una volta sola."""
    lines = read_lines(Path(path))
    spans = {
        found
        for code in codes
        if code.startswith(family) and (found := find_task_in_text(lines, code)) is not None
    }
    return tuple(sorted(spans))


def spm_family_lines(location: TaskLocation) -> int | None:
    """Quante righe ha tutta la famiglia SPM del task (per `leggi --testi`); None se non è SPM."""
    spans = _family_spans(location)
    if not spans:
        return None
    return max(location.line_end, spans[-1][1]) - min(location.line_start, spans[0][0]) + 1


def spm_family(location: TaskLocation, max_lines: int = SPM_FAMILY_MAX_LINES) -> TaskLocation:
    """MG115 (3-12): nell'SPM un capitolo è diviso in task della stessa famiglia (stesse prime
    quattro parti del codice): introduzione, procedura, controlli, maneggio. Il ciclo ne cita
    uno (spesso l'introduzione, o i controlli), ma i limiti stanno in un altro (lo spessore
    nella procedura). Al modello si dà il task citato e, uno alla volta, i task vicini: prima
    quello che viene prima (la procedura viene prima dei controlli), poi quello dopo, finché il
    testo resta entro `max_lines` righe (di base `SPM_FAMILY_MAX_LINES`; MG117: prima, se la
    famiglia era più lunga, restava il solo task citato)."""
    spans = _family_spans(location)
    cited = next(
        (i for i, (first, last) in enumerate(spans) if first <= location.line_start <= last),
        None,
    )
    if cited is None:
        return location
    low = high = cited

    def fits(first: int, last: int) -> bool:
        return spans[last][1] - spans[first][0] + 1 <= max_lines

    while True:
        if low > 0 and fits(low - 1, high):
            low -= 1
        elif high < len(spans) - 1 and fits(low, high + 1):
            high += 1
        else:
            break
    start = min(location.line_start, spans[low][0])
    end = max(location.line_end, spans[high][1])
    if (start, end) == (location.line_start, location.line_end):
        return location
    return location.model_copy(update={"line_start": start, "line_end": end})


# Quanti task delle altre operazioni della stessa riparazione si danno, al massimo.
_SAME_REPAIR_LIMIT = 4


def same_repair_locations(
    cycle: Cycle, operation: Operation, kb: KnowledgeBase
) -> tuple[TaskLocation, ...]:
    """Un'operazione che non cita task, in una riparazione la cui testata non dice il task: si
    confronta con i task citati dalle altre operazioni della stessa riparazione (sono la
    procedura del manuale che la riparazione segue). Al massimo `_SAME_REPAIR_LIMIT`."""
    if operation.task_codes or operation.repair_code is None:
        return ()
    wanted = normalize_code(operation.repair_code)
    found: list[TaskLocation] = []
    for other in cycle.operations:
        if other is operation or not other.task_codes:
            continue
        if other.repair_code is None or normalize_code(other.repair_code) != wanted:
            continue
        found += resolve_operation(cycle, other, kb).found
    return dedupe_locations(found)[:_SAME_REPAIR_LIMIT]
