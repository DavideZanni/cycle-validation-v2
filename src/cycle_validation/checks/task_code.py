"""Controllo `task_code`: i codici citati dall'operazione esistono nei documenti collegati.

Profili "task" (MOS, DR): il codice è un task del manuale citato.
Profili "document" (EJ200): il codice compare nel testo delle pubblicazioni citate.

Profili "task", prima di tutto (H17, 27-11 sera): il task scritto nella colonna SP.ORIG accanto
all'operazione, se è della stessa famiglia del task della testata (stesse prime quattro parti,
per esempio 70-11-00-350) ma diverso, è un ERRATO: la stampa si contraddice. Nelle stampe con
errori messi a mano il task cambiato di una cifra esiste spesso nel manuale, quindi il
controllo «task inesistente» non lo vede. Un task di un'altra famiglia (attacco chimico,
liquidi penetranti, pulizia) è un altro processo e non si confronta.
"""

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from functools import partial

from cycle_validation.checks.base import CheckContext, evidence_at, make_result, per_operation
from cycle_validation.checks.marking import codes_of, marking_of
from cycle_validation.checks.repair_notes import RepairNotes, is_repair_note
from cycle_validation.domain.check import (
    FOLLOWED,
    INCOMPLETE_TASK_LEAD,
    MANUAL_NOT_LOADED_LEAD,
    CheckName,
    CheckResult,
    Evidence,
    Reason,
    Target,
)
from cycle_validation.domain.cycle import Cycle, Operation
from cycle_validation.errors import SourceUnavailableError
from cycle_validation.kb.documents import folded_text
from cycle_validation.kb.port import CodeHit, DocumentInfo, codes_elsewhere
from cycle_validation.resolve.civil import (
    cited_documents,
    cited_section,
    cited_sibling,
    header_task_codes,
    manuals_for_operation,
    missing_source_tasks,
    names_document,
    partial_manual_note,
    resolve_operation,
    spm_code_not_in_spm,
    task_family,
    wrong_code_siblings,
)
from cycle_validation.text import letters_and_digits, normalize_code, normalize_quote, squash

CHECK = CheckName.TASK_CODE


def _by_task(ctx: CheckContext, target: Target, operation: Operation) -> CheckResult:
    """MOS e DR: ogni codice è un task dei manuali citati. Se manca si dice perché, dal caso più
    sicuro: codice quasi certamente sbagliato, codice che l'SPM non ha, manuale o task assente."""
    refs = resolve_operation(ctx.cycle, operation, ctx.kb)
    manuals = manuals_for_operation(ctx.cycle, operation)
    wrong = {
        code: siblings
        for code in refs.missing
        if (siblings := wrong_code_siblings(ctx.kb, manuals, code))
    }
    partial = {
        code: missing
        for code in wrong
        if (missing := missing_source_tasks(ctx.kb, ctx.cycle, operation, code))
    }
    if wrong and len(partial) == len(wrong):
        notes = [f"Task code non trovati: {', '.join(wrong)}."]
        first = next(iter(wrong))
        notes.append(partial_manual_note(partial[first], wrong[first]))
        return make_result(CHECK, target, Reason.FONTE_ASSENTE, " ".join(notes))
    if wrong:
        detail = "; ".join(
            _wrong_detail(code, siblings, cited_sibling(ctx.cycle, operation, siblings))
            for code, siblings in wrong.items()
        )
        return make_result(
            CHECK,
            target,
            Reason.TASK_INESISTENTE,
            f"Task code non nel manuale, probabilmente sbagliato: {detail}.",
        )
    not_in_spm = {
        code: header
        for code in refs.missing
        if (header := spm_code_not_in_spm(ctx.kb, ctx.cycle, operation, code))
    }
    if not_in_spm:
        return make_result(CHECK, target, Reason.TASK_INESISTENTE, spm_note(not_in_spm))
    if refs.missing:
        text = _missing_note(ctx, manuals, refs.missing)
        return make_result(CHECK, target, Reason.FONTE_ASSENTE, text)
    return make_result(
        CHECK,
        target,
        Reason.VERIFICATO,
        "Tutti i task code citati sono presenti nei manuali citati.",
        evidence=[evidence_at(item.document, item.line_start) for item in refs.found],
    )


def _missing_note(ctx: CheckContext, manuals: Sequence[str], missing: Sequence[str]) -> str:
    """La frase per i codici che non si trovano e di cui non si può dire che sono sbagliati."""
    sections = [code for code in missing if cited_section(code) is not None]
    others = [code for code in missing if code not in sections]
    parts = []
    if sections:
        parts.append(
            f"{INCOMPLETE_TASK_LEAD} c'è solo la sezione {', '.join(sections)}, manca il "
            "numero del task."
        )
    if others and manuals and not any(ctx.kb.find_manuals(manual) for manual in manuals):
        # MG165: il manuale non è ancora nella conoscenza, il task non è sbagliato
        parts.append(f"{MANUAL_NOT_LOADED_LEAD} ({', '.join(manuals)}): task non controllati.")
    elif others:
        parts.append(f"Task code non trovati nei manuali citati: {', '.join(others)}.")
    return " ".join(parts)


def _wrong_detail(code: str, siblings: list[str], cited: str | None) -> str:
    """MG177: il codice sbagliato; prima il task giusto che il ciclo stesso cita, poi gli altri
    task della stessa famiglia che il manuale ha."""
    if cited is None:
        return f"{code} (nel manuale ci sono {', '.join(siblings[:5])})"
    # MG184 (QA, 11-12): «il ciclo cita …» prima della parentesi, perché la cella (120
    # caratteri) si ferma alla parentesi e prima la tagliava via
    others = [sibling for sibling in siblings if sibling != cited][:4]
    tail = f" (nel manuale ci sono anche {', '.join(others)})" if others else ""
    return f"{code}; il ciclo cita {cited}{tail}"


def spm_note(not_in_spm: dict[str, str]) -> str:
    """MG148: la frase dell'ERRATO per i codici del capitolo 70 che l'SPM non ha."""
    detail = "; ".join(
        f"{code} (per questa lavorazione la testata cita {header})"
        for code, header in not_in_spm.items()
    )
    return f"Task code che non esistono nell'SPM, nemmeno la loro sezione: {detail}."


def code_pattern(code: str) -> re.Pattern[str]:
    """Il codice per intero: spazi, a capo e trattini ammessi tra i caratteri (MG160: il ciclo
    scrive attaccato un codice che il documento scrive con i trattini, o al contrario), ma non
    una lettera o una cifra attaccata prima o dopo. `72-31-0` dentro `72-31-00` non è lo stesso
    codice; componenti intere di un codice più lungo sì (test `..._fragment_of_another`)."""
    chars = squash(code).replace("-", "") or squash(code)
    body = r"[\s-]*".join(re.escape(char) for char in chars)
    return re.compile(rf"(?<![^\W_]){body}(?![^\W_])")


def _find_in_text(code: str, documents: list[DocumentInfo]) -> tuple[Evidence, str] | None:
    """La prova e il codice come lo scrive il documento (senza spazi), o None."""
    pattern = code_pattern(code)
    for document in documents:
        text = folded_text(document.path)
        match = pattern.search(text)
        if match is not None:
            line = text.count("\n", 0, match.start()) + 1
            return evidence_at(document, line), squash(match.group(0))
    return None


def written_like_the_document(code: str, evidence: Sequence[Evidence]) -> str:
    """MG187: il codice come lo scrive il documento dove si è trovato (con i suoi trattini), da
    copiare per ritrovarlo; il codice della stampa se non è nelle prove."""
    pattern = code_pattern(code)
    for item in evidence:
        match = pattern.search(normalize_quote(item.quote))
        if match is not None:
            return squash(match.group(0)).upper()
    return code


def _kinds(text: str) -> str:
    """La forma di un codice: ogni cifra diventa 9, ogni lettera A."""
    return "".join("9" if char.isdigit() else "A" if char.isalpha() else char for char in text)


# MG200: come si scrivono i data module EJ200, quando nel ciclo non se ne è trovato nessuno
# (la fonte manca): le lunghezze delle parti di «E2-A-99-99-99-99A-999A-A».
_DATA_MODULE = re.compile(r"E2[A-Z]\d{8}[A-Z]\d{3}[A-Z]{2}")
_DATA_MODULE_SIZES = (2, 1, 2, 2, 2, 3, 4, 1)


def dashed_like_others(code: str, written: Sequence[str]) -> str:
    """MG188: un codice EJ200 non trovato, scritto attaccato, con i trattini dei codici trovati
    nello stesso ciclo che hanno la sua stessa forma (cifre e lettere negli stessi posti), così
    si copia e si cerca come gli altri. Senza trovati, un data module con la sua forma solita
    (MG200). Se nessuna forma o più forme diverse: com'è."""
    plain = squash(code).upper()
    if "-" in plain or not plain:
        return code
    sizes = {
        tuple(len(part) for part in other.split("-"))
        for other in written
        if "-" in other and _kinds(other.replace("-", "")) == _kinds(plain)
    }
    if not sizes and _DATA_MODULE.fullmatch(plain):
        sizes = {_DATA_MODULE_SIZES}
    if len(sizes) != 1:
        return code
    parts, start = [], 0
    for size in sizes.pop():
        parts.append(plain[start : start + size])
        start += size
    return "-".join(parts)


def _written_otherwise(found: dict[str, tuple[Evidence, str] | None]) -> str:
    """MG160: la nota per i codici trovati scritti con i trattini in modo diverso dal ciclo."""
    other = [
        f"{code} (nel documento {written.upper()})"
        for code, hit in found.items()
        if hit is not None and (written := hit[1]) != squash(code)
    ]
    if not other:
        return ""
    return f" Scritti con i trattini in modo diverso dal documento: {', '.join(other)}."


_ELSEWHERE_SHOWN = 3


@dataclass(frozen=True)
class _Linked:
    """Un codice trovato in una RN a cui rimanda una RN del ciclo."""

    path: tuple[str, ...]
    evidence: Evidence
    written: str


def _linked(notes: RepairNotes, documents: Sequence[DocumentInfo], code: str) -> _Linked | None:
    """MG258 (2.3): il codice nelle RN a cui rimandano quelle di `documents`, fino a 3 salti."""
    for document in documents:
        if not is_repair_note(document):
            continue
        for item in notes.chain_from(document):
            if len(item.path) > 1 and (hit := _find_in_text(code, [item.document])) is not None:
                return _Linked(item.path, *hit)
    return None


def _not_in_its_note(
    notes: RepairNotes,
    operation: Operation,
    documents: Sequence[DocumentInfo],
    found: Mapping[str, tuple[Evidence, str] | None],
) -> str:
    """MG258 (2.2): l'operazione nomina una RN, e solo quella, ma un suo codice è scritto in un
    altro documento del ciclo e non nella RN (né in quelle a cui rimanda). Vuoto se va bene."""
    named = [
        document
        for document in documents
        if names_document(operation.operation_description, document.code or document.key)
    ]
    if not named or not all(is_repair_note(document) for document in named):
        return ""
    keys = {document.key for document in named}
    outside = [
        hit
        for code, hit in found.items()
        if hit is not None
        and hit[0].document_key not in keys
        and _find_in_text(code, named) is None
        and _linked(notes, named, code) is None
    ]
    if not outside:
        return ""
    names = " né in ".join(document.code or document.key for document in named)
    places = "; ".join(
        f"{written.upper()} è in {proof.document_key}"
        + (f", pag. {proof.page}" if proof.page is not None else "")
        for proof, written in outside
    )
    one = len(outside) == 1
    return (
        f"L'operazione cita {names}, che non scrive {'questo codice' if one else 'questi codici'}: "
        f"{places}."
    )


def _search_elsewhere(ctx: CheckContext, notes: RepairNotes) -> dict[str, list[CodeHit]]:
    """MG189: i codici del ciclo che non sono nei documenti citati (né nelle RN a cui rimandano,
    MG258), cercati una volta sola in tutte le altre pubblicazioni del catalogo. {} se non ce ne
    sono o se il catalogo non risponde: la ricerca è un'aggiunta e non cambia il resto del
    controllo."""
    try:
        documents = cited_documents(ctx.cycle, ctx.kb, ctx.profile.document_order)
        if not documents:
            return {}
        missing = dict.fromkeys(
            code
            for operation in ctx.cycle.operations
            for code in operation.task_codes
            if _find_in_text(code, documents) is None and _linked(notes, documents, code) is None
        )
        if not missing:
            return {}
        patterns = {code: code_pattern(code) for code in missing}
        return codes_elsewhere(ctx.kb, patterns, {document.key for document in documents})
    except SourceUnavailableError:
        return {}


def _where_else(code: str, hits: Sequence[CodeHit]) -> str:
    """MG189: «CODICE in RDR X-02 pag. 3, …» per un codice trovato fuori dai documenti citati.
    MG199: il codice una volta sola, con i trattini del documento, e la sigla del tipo solo se
    il nome della pubblicazione non comincia già così («EF100…», non «EF EF100…»)."""
    places = []
    for hit in hits[:_ELSEWHERE_SHOWN]:
        page = f" pag. {hit.page}" if hit.page is not None else ""
        kind = f"{hit.kind} " if hit.kind and not hit.key.upper().startswith(hit.kind) else ""
        places.append(f"{kind}{hit.key}{page}")
    more = len(hits) - _ELSEWHERE_SHOWN
    tail = f" e altre {more}" if more > 0 else ""
    written = hits[0].written.upper()
    shown = (
        written
        if letters_and_digits(code) == letters_and_digits(written)
        else f"{code} (scritto {written})"
    )
    return f"{shown} in {', '.join(places)}{tail}"


def _not_found(
    missing: Sequence[str],
    documents: Sequence[DocumentInfo],
    elsewhere: Mapping[str, list[CodeHit]],
) -> tuple[Reason, str]:
    """Il motivo e la frase per i codici che non sono nei documenti citati: quali, dove si sono
    cercati (MG164) e dove stanno nel resto del catalogo, se ci sono (MG189). MG197 (21-12, QA):
    questa è la prima frase, quella che dice cosa guardare."""
    searched = ", ".join(dict.fromkeys(item.code or item.key for item in documents))
    other = [_where_else(code, hits) for code in missing if (hits := elsewhere.get(code))]
    if not other:
        text = f"Codici {', '.join(missing)} (cercati in {searched})."
        return Reason.EVIDENZA_NON_TROVATA, text
    text = f"Nel catalogo: {'; '.join(other)} (non in {searched})."
    written = [hits[0].written.upper() for hits in elsewhere.values() if hits]
    nowhere = [dashed_like_others(code, written) for code in missing if not elsewhere.get(code)]
    if nowhere:
        text += f" Non in altre pubblicazioni: {', '.join(nowhere)}."
    return Reason.CODICE_IN_ALTRO_DOCUMENTO, text


def _by_document(
    ctx: CheckContext,
    target: Target,
    operation: Operation,
    elsewhere: Mapping[str, list[CodeHit]],
    notes: RepairNotes,
) -> CheckResult:
    """EJ200: ogni codice è scritto nei documenti citati, o in una RN a cui rimandano (`notes`).
    `elsewhere`: dove stanno, nel resto del catalogo, i codici che lì non ci sono."""
    documents = cited_documents(ctx.cycle, ctx.kb, ctx.profile.document_order, operation)
    if not documents:
        return make_result(
            CHECK,
            target,
            Reason.FONTE_ASSENTE,
            "Nessuno dei documenti citati dal ciclo è disponibile: codici non verificati.",
        )
    found = {code: _find_in_text(code, documents) for code in operation.task_codes}
    hops: list[str] = []
    for code in [code for code, hit in found.items() if hit is None]:
        if (linked := _linked(notes, documents, code)) is not None:
            found[code] = (linked.evidence, linked.written)
            hops.append(f"{linked.written.upper()} in {' → '.join(linked.path)}")
    followed = f"{FOLLOWED}{'; '.join(hops)}." if hops else ""
    missing = [code for code, hit in found.items() if hit is None]
    note = _written_otherwise(found)
    proofs = [hit[0] for hit in found.values() if hit is not None]  # MG187
    if missing:
        reason, text = _not_found(missing, documents, elsewhere)
        # MG215, MG232 (scelte dell'utente, 22 e 23-12): per i codici della marcatura conta se la
        # RDR la chiede; un codice di un altro lavoro resta un avviso
        if (
            all(any(hit.marking for hit in elsewhere.get(code, ())) for code in missing)
            and (marking := marking_of(ctx, operation)) is not None
            and (said := codes_of(marking, text)) is not None
        ):
            reason, text = said
            proofs.append(marking.evidence[-1])
        return make_result(CHECK, target, reason, f"{text}{note}", evidence=proofs)
    if text := _not_in_its_note(notes, operation, documents, found):
        return make_result(CHECK, target, Reason.CODICE_NON_NELLA_RN, text, evidence=proofs)
    return make_result(
        CHECK,
        target,
        Reason.VERIFICATO,
        f"Tutti i codici citati compaiono nei documenti citati.{note}{followed}",
        evidence=proofs,
    )


def header_task_mismatch(cycle: Cycle, operation: Operation) -> tuple[str, str] | None:
    """(task dell'operazione, task della testata) quando sono della stessa famiglia ma diversi.
    Conta la testata della riparazione dell'operazione, se le fonti dicono la riparazione. MG113: i
    task della riga NOTE sono fonti, non la testata; con loro la regola darebbe falsi errori."""
    code = normalize_code(operation.original_task or "")
    family = task_family(code)
    if family is None:
        return None
    header = [normalize_code(task) for task in header_task_codes(cycle, operation)]
    if code in header:
        return None
    same = next((task for task in header if task_family(task) == family), None)
    return (code, same) if same else None


def _check_one(
    ctx: CheckContext,
    target: Target,
    operation: Operation,
    elsewhere: Mapping[str, list[CodeHit]],
    notes: RepairNotes,
) -> CheckResult:
    if ctx.profile.reference_mode != "document" and (
        pair := header_task_mismatch(ctx.cycle, operation)
    ):
        return make_result(
            CHECK,
            target,
            Reason.TASK_DIVERSO_DALLA_TESTATA,
            f"Il task accanto all'operazione ({pair[0]}) è diverso da quello della testata "
            f"({pair[1]}), della stessa famiglia: uno dei due è sbagliato.",
        )
    if not operation.task_codes:
        return make_result(CHECK, target, Reason.CAMPO_ASSENTE, "Nessun task code citato.")
    if ctx.profile.reference_mode == "document":
        return _by_document(ctx, target, operation, elsewhere, notes)
    return _by_task(ctx, target, operation)


def check_task_codes(ctx: CheckContext) -> list[CheckResult]:
    """Il controllo dei codici dei task: una riga per operazione."""
    notes = RepairNotes(ctx.kb)
    elsewhere = _search_elsewhere(ctx, notes) if ctx.profile.reference_mode == "document" else {}
    return per_operation(ctx, CHECK, partial(_check_one, elsewhere=elsewhere, notes=notes))
