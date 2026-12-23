"""Controllo `source`: manuale (o pubblicazione) e task citati esistono nella conoscenza."""

import re
from functools import partial

from cycle_validation.checks.base import CheckContext, evidence_at, guarded, make_result
from cycle_validation.checks.repair_notes import (
    RepairNotes,
    is_repair_note,
    notes_for_other_parts,
    parts_in,
    printed_parts,
)
from cycle_validation.checks.uncertainty import document_note
from cycle_validation.domain.check import (
    CheckName,
    CheckResult,
    Evidence,
    Reason,
    Target,
    Verdict,
)
from cycle_validation.domain.cycle import Cycle, Source
from cycle_validation.errors import CycleValidationError, SourceUnavailableError
from cycle_validation.kb.port import DocumentInfo, KnowledgeBase
from cycle_validation.resolve.civil import (
    cited_section,
    names_document,
    other_issue,
    resolve_document,
    section_locations,
    version_key,
)
from cycle_validation.text import normalize_code

CHECK = CheckName.SOURCE
_PARTS_SHOWN = 3  # quanti P/N si scrivono nella cella


def _written_twice(cycle: Cycle, manual: str) -> bool:
    """MG200, MG201: il codice è scritto uguale (la issue può mancare) in due posti, la testata e
    un'operazione o due operazioni: non è un errore di battitura, il documento manca e basta."""
    texts = [cycle.operation_type, *(op.operation_description for op in cycle.operations)]
    return sum(names_document(text, manual) for text in texts) >= 2


def _check_one(ctx: CheckContext, target: Target, source: Source) -> CheckResult:
    """Una fonte: il documento c'è? È la issue citata? Per MOS e DR, il task è nel manuale?"""
    hint = not _written_twice(ctx.cycle, source.manual)
    resolution = resolve_document(source.manual, ctx.kb, source.issue, hint=hint)
    document = resolution.document
    if document is None and ctx.profile.reference_mode == "document":
        other = other_issue(source.manual, ctx.kb)
        if other is not None and other.version is not None:
            return make_result(
                CHECK,
                target,
                Reason.VERSIONE_DIVERSA,
                f"Il ciclo cita {normalize_code(source.manual)}; è caricata la issue "
                f"{other.version}, usata solo per le operazioni che la citano.",
                evidence=[Evidence(document_key=other.key, version=other.version)],
            )
    if resolution.problem is not None or document is None:
        reason = resolution.problem or Reason.FONTE_ASSENTE
        if source.second and reason is Reason.FONTE_ASSENTE:
            reason = Reason.SECONDO_MANUALE_ASSENTE  # MG211: scelta dell'utente, non un Warning
        return make_result(CHECK, target, reason, resolution.message)
    by_task = ctx.profile.reference_mode == "task" and source.task is not None
    if not by_task:
        evidence = Evidence(document_key=document.key, version=document.version)
        newer = _newer_issue(ctx, document) if ctx.profile.reference_mode == "document" else None
        if newer is not None:
            return make_result(
                CHECK,
                target,
                Reason.VERSIONE_DIVERSA,
                f"Il ciclo cita la issue {document.version} di {document.code}; è disponibile "
                f"la issue {newer.version}, più recente. Il confronto si fa sulla issue citata.",
                evidence=[evidence],
            )
        return make_result(
            CHECK,
            target,
            Reason.VERIFICATO,
            f"Il documento {document.key} è disponibile."
            + document_note(document.partial, document.uncertain),
            evidence=[evidence],
        )
    assert source.task is not None
    location = ctx.kb.find_task(source.manual, source.task)
    section = cited_section(source.task)
    if location is None and section is not None:
        found = section_locations(ctx.kb, source.manual, section)
        if found:
            keys = ", ".join(dict.fromkeys(item.document.key for item in found))
            return make_result(
                CHECK,
                target,
                Reason.VERIFICATO,
                f"La sezione {section} è presente nel manuale ({keys}).",
                evidence=[evidence_at(found[0].document, found[0].line_start)],
            )
    if location is None:
        return make_result(
            CHECK,
            target,
            Reason.FONTE_ASSENTE,
            # MG182 (QA, 11-12): il manuale, non il suo file più recente, che può essere di
            # un'altra sezione (stadio 6 cercato, nome del file dello stadio 7)
            f"Il task {source.task} non è in nessun file del manuale {source.manual} nella "
            "conoscenza.",
        )
    return make_result(
        CHECK,
        target,
        Reason.VERIFICATO,
        # Il documento del task, non quello scelto come più recente: un manuale diviso in
        # capitoli ha lo stesso codice in più documenti.
        f"Il task {source.task} è presente nel manuale {location.document.key}."
        + document_note(location.document.partial, location.document.uncertain),
        evidence=[evidence_at(location.document, location.line_start)],
    )


def _newer_issue(ctx: CheckContext, document: DocumentInfo) -> DocumentInfo | None:
    """La issue pubblicata più recente della stessa pubblicazione, se è dopo quella citata.
    Solo per pubblicazioni intere (EJ200): nei manuali civili `version` è il capitolo."""
    if not document.code or document.version is None:
        return None
    issues = [
        other
        for other in ctx.kb.find_manuals(document.code)
        if other.published and other.code == document.code and other.version is not None
    ]
    latest = max(issues, key=version_key, default=None)
    if latest is None or version_key(latest) <= version_key(document):
        return None
    return latest


def check_sources(ctx: CheckContext) -> list[CheckResult]:
    """Il controllo delle fonti del ciclo: una riga per fonte."""
    results: list[CheckResult] = []
    for index, source in enumerate(ctx.cycle.sources):
        target = Target.source(index, source)
        results.append(guarded(CHECK, target, partial(_check_one, ctx, target, source)))
    if ctx.profile.reference_mode == "document":
        return _for_the_part(ctx, results)
    return results


def _parts_of_the_sheets(ctx: CheckContext) -> list[str]:
    """MG258: i P/N dei DT caricati con una riparazione, se la stampa non ne scrive."""
    cells = [
        part
        for sheets in ctx.technical_sheets.values()
        for sheet in sheets
        for row in sheet.rows
        for part in row.part_numbers
    ]
    return parts_in(" ".join(cells))


def _for_the_part(ctx: CheckContext, results: list[CheckResult]) -> list[CheckResult]:
    """MG258 (2.1): se la stampa scrive il P/N del pezzo e nessuna RN del ciclo lo ha, un avviso solo,
    sulla prima RN con l'elenco dei pezzi. Se una RN manca può essere lì: non si dice niente."""
    parts, where = printed_parts(ctx.cycle), "della stampa"
    if not parts and not ctx.washing:  # nel lavaggio le righe del DT hanno già il loro controllo
        parts, where = _parts_of_the_sheets(ctx), "del DT"
    if not parts:
        return results
    notes: dict[int, DocumentInfo] = {}
    try:
        for index, source in enumerate(ctx.cycle.sources):
            document = resolve_document(source.manual, ctx.kb, source.issue, hint=False).document
            document = document or other_issue(source.manual, ctx.kb)
            if document is not None and is_repair_note(document):
                notes[index] = document
            elif document is None and _RN_SHAPE.match(normalize_code(source.manual)):
                return results
        other = notes_for_other_parts(RepairNotes(ctx.kb), list(notes.values()), parts)
    except SourceUnavailableError:
        return results
    if other is None:
        return results
    note, line, listed = other
    index = next(index for index, document in notes.items() if document.key == note.key)
    if results[index].verdict is not Verdict.CORRETTO:
        return results
    more = " e altri" if len(listed) > _PARTS_SHOWN else ""
    text = (
        f"{note.code or note.key} non è indicata per il P/N {', '.join(parts[:_PARTS_SHOWN])} "
        f"{where}: vale per {', '.join(listed[:_PARTS_SHOWN])}{more}."
    )
    evidence = [evidence_at(note, line)]
    changed = make_result(
        CHECK, results[index].target, Reason.RN_PER_ALTRO_PN, text, evidence=evidence
    )
    return [*results[:index], changed, *results[index + 1 :]]


# MG185: la sigla del tipo scritta nella stampa davanti al codice («RDR EJ…»), per i
# documenti che la conoscenza non ha
_KIND_IN_PRINT = r"\b(RDR|RN|EF)[\s.:#-]*"
# MG208 (QA, 22-12): nei cicli EJ200 il tipo si vede anche dalla forma del codice, per i
# documenti che mancano
_RN_SHAPE = re.compile(r"RN-?[A-Z0-9]")
_KIND_BY_SHAPE = (
    ("EF", re.compile(r"EF\d")),
    ("RN", _RN_SHAPE),
    ("OEM", re.compile(r"EJ-[A-Z]\d{3}\b")),
    ("DM", re.compile(r"E2-?[A-Z]-?\d{2}")),
)


def source_kind(cycle: Cycle, source: Source, kb: KnowledgeBase) -> str | None:
    """MG185 (chiesto dall'utente l'11-12): la sigla del tipo della fonte (SPM, RDR, RN, EF…),
    da scrivere nella colonna Reference del frontend accanto al codice. Il `kind` dei documenti
    della conoscenza con quel nome (viene dall'ingestion, dalle cartelle di S3), se è uno solo;
    se la conoscenza non ha il documento, la sigla scritta nella stampa davanti al codice o,
    nei cicli EJ200, quella che dice la forma del codice (MG208).
    None se non si sa: la riga resta come prima."""
    try:
        kinds = {
            document.kind.strip().upper()
            for document in kb.find_manuals(source.manual)
            if document.kind and document.kind.strip()
        }
    except CycleValidationError:
        kinds = set()
    if len(kinds) == 1:
        return kinds.pop()
    if kinds:
        return None
    text = " ".join(op.operation_description or "" for op in cycle.operations)
    found = re.search(_KIND_IN_PRINT + re.escape(source.manual), text, re.IGNORECASE)
    if found:
        return found[1].upper()
    if "EJ200" not in normalize_code(cycle.engine_model or ""):
        return None
    code = normalize_code(source.manual)
    return next((kind for kind, shape in _KIND_BY_SHAPE if shape.match(code)), None)
