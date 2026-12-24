"""MG215: la marcatura EJ200 (scelta dell'utente, 22-12): il codice confronta con la RDR.

Due cose, senza modello: il numero da marcare scritto nel ciclo è quello della RDR (pagina 1), e
la RDR dice che il pezzo va marcato («Parts to be marked with RDR No»: Yes). Quello che non si
legge con certezza non cambia niente: l'operazione resta com'era."""

import re
from collections.abc import Sequence
from dataclasses import dataclass
from itertools import takewhile
from typing import Literal

from cycle_validation.checks.base import CheckContext, evidence_at, make_result
from cycle_validation.checks.missing_details import read_texts, values_elsewhere, values_to_check
from cycle_validation.domain.check import (
    MANUAL_CHECK,
    MARKING_ASKED,
    MARKING_CODES,
    CheckName,
    CheckResult,
    Evidence,
    Reason,
    Verdict,
)
from cycle_validation.domain.cycle import Operation
from cycle_validation.errors import SourceUnavailableError
from cycle_validation.kb.documents import PAGE_MARKER, folded_text, page_at, read_lines
from cycle_validation.kb.port import DocumentInfo, original_rows
from cycle_validation.resolve.civil import cited_documents
from cycle_validation.text import letters_and_digits

MARKING = re.compile(
    r"^\W*(?:\*[^*]*\*+\W*)?(?:eseguire\s+(?:la\s+)?)?(?:ri)?marca(?:re|tura)\b", re.IGNORECASE
)
# il P/N o il S/N del pezzo non è il numero della RDR
_OTHER_NUMBER = re.compile(r"\b[PS]\s*/?\s*N\b\W*$", re.IGNORECASE)

_ASKED = re.compile(
    r"\bparts?\s+to\s+be\s+marked\b(?:\s+with\s+(?:the\s+)?RDR(?:\s+(?:No\b\.?|number\b|n°))?)?",
    re.IGNORECASE,
)
_ON = r"[☒☑✓✔✗✘■●⊠🗹🗷]|\[\s*[xX]\s*\]|\(\s*[xX]\s*\)|(?<!\w)[xX](?!\w)"
_OFF = r"[☐□○]|\[\s*\]|\(\s*\)"
_ANSWER = re.compile(
    rf"(?P<on>{_ON})|(?P<off>{_OFF})|(?P<yes>\byes\b)|(?P<no>\bno\b(?!\s*[.:°]))", re.IGNORECASE
)
# una riga con solo la risposta: un «No» di un'altra domanda del modulo non conta
_ONLY_ANSWER = re.compile(rf"(?:{_ON}|{_OFF}|\byes\b|\bno\b|[\s|:.*_/-])+", re.IGNORECASE)
_AFTER = 3

# perché l'operazione non è già decisa da un altro avviso: qui il codice può dire OK
_UNDECIDED = (
    Reason.EVIDENZA_NON_TROVATA,
    Reason.DETTAGLIO_NON_TROVATO,
    Reason.FUORI_TEMA,
    Reason.ESCLUSO_DA_REGOLA,
)
_FAILED = (Reason.ERRORE_TECNICO, Reason.BUDGET_ESAURITO, Reason.BLOCCATO_A_MONTE)


@dataclass(frozen=True)
class Marking:
    """Cosa dice la RDR della marcatura dell'operazione."""

    state: Literal["ok", "different", "not_asked", "unread"]
    document: str
    written: str
    evidence: tuple[Evidence, ...] = ()


def is_marking(operation: Operation) -> bool:
    """L'operazione marca il pezzo («MARCARE …»); il controllo visivo dopo la marcatura no."""
    return MARKING.match(operation.operation_description or "") is not None


def _like(code: str) -> re.Pattern[str]:
    """I numeri scritti come il codice della RDR: stesse lettere e cifre negli stessi posti, con
    una cifra in più o in meno (un errore di battitura)."""
    body = "-?".join(
        rf"[0-9]{{{max(len(run) - 1, 1)},{len(run) + 1}}}"
        if run[0].isdigit()
        else rf"[A-Z]{{{len(run)}}}"
        for run in re.findall(r"[0-9]+|[A-Z]+", letters_and_digits(code))
    )
    return re.compile(rf"(?<![A-Z0-9]){body}(?![A-Z0-9])", re.IGNORECASE)


def _answer(text: str) -> bool | None:
    """Yes o No, da soli o con la casella segnata prima o dopo; None se non è chiaro."""
    tokens = [match.lastgroup for match in _ANSWER.finditer(text)]
    labels = [token for token in tokens if token in ("yes", "no")]
    if not labels:
        return None
    if len(tokens) == 1:
        return tokens[0] == "yes"
    if tokens.count("on") != 1 or len(set(labels)) != len(labels):
        return None
    at = tokens.index("on")
    # la prima casella dice se stanno prima o dopo le parole
    near = at + 1 if tokens[0] in ("on", "off") else at - 1
    if not 0 <= near < len(tokens) or tokens[near] not in ("yes", "no"):
        return None
    return tokens[near] == "yes"


def _asked(ctx: CheckContext, document: DocumentInfo) -> tuple[bool, int] | None:
    """La risposta a «Parts to be marked with RDR No» e la riga della domanda. MG220: nel testo
    dell'ingestion la risposta può essere lontana dalla domanda (il modulo è un Excel): se non c'è,
    o prima di dire «No», si guardano le righe della pagina nel PDF originale."""
    lines = read_lines(document.path)
    number = next((n for n, line in enumerate(lines, start=1) if _ASKED.search(line)), None)
    if number is None:
        return None
    answer = marking_answer(lines)
    if not answer:
        page = page_at(document.path, number)
        try:
            rows = original_rows(ctx.kb, document, page) if page is not None else None
        except SourceUnavailableError:
            rows = None
        seen = marking_answer(rows or [])
        answer = answer if seen is None else seen
    return None if answer is None else (answer, number)


def marking_answer(lines: Sequence[str]) -> bool | None:
    """La risposta alla domanda della marcatura: sulla stessa riga o in una delle righe sotto."""
    for number, line in enumerate(lines, start=1):
        match = _ASKED.search(line)
        if match is None:
            continue
        rest = line[match.end() :]
        # solo quello che segue subito: più avanti nella riga c'è un'altra domanda
        beside = _ONLY_ANSWER.match(rest)
        rest = beside[0] if beside else ""
        answer = _answer(rest)
        if answer is None and not line[match.end() + len(rest) :].strip():
            after = [text for text in lines[number : number + 2 * _AFTER] if text.strip()][:_AFTER]
            if after and re.search(r"RDR\W*$", line, re.IGNORECASE):
                after[0] = re.sub(r"^\W*No\b\.?", "", after[0], flags=re.IGNORECASE)  # «RDR / No»
            answers = list(takewhile(_ONLY_ANSWER.fullmatch, [text or " " for text in after]))
            answer = _answer("\n".join([rest, *answers]))
        if answer is not None:
            return answer
    return None


def _on_the_first_page(document: DocumentInfo, code: str) -> Evidence | None:
    """Dove la pagina 1 scrive il codice; None se non lo scrive."""
    pattern = re.compile(
        rf"(?<![a-z0-9]){r'[\s-]*'.join(letters_and_digits(code).lower())}(?![a-z])"
    )
    raw = read_lines(document.path)
    for number, text in enumerate(folded_text(document.path).split("\n"), start=1):
        marker = PAGE_MARKER.match(raw[number - 1]) if number <= len(raw) else None
        if marker is not None and int(marker[1]) > 1:
            return None
        if pattern.search(text):
            return evidence_at(document, number)
    return None


def marking_of(ctx: CheckContext, operation: Operation) -> Marking | None:
    """Il confronto con la RDR, o None se non è una marcatura, se manca la RDR o se il numero non
    si legge. `unread`: il numero torna, ma non si legge se la RDR chiede la marcatura."""
    if ctx.profile.reference_mode != "document" or not is_marking(operation):
        return None
    documents = cited_documents(ctx.cycle, ctx.kb, ctx.profile.document_order, operation)
    reports = [document for document in documents if (document.kind or "").upper() == "RDR"]
    description = operation.operation_description
    wrong: Marking | None = None
    for document in reports:
        code = document.code or document.key
        written = [
            match.group(0).upper()
            for match in _like(code).finditer(description)
            if not _OTHER_NUMBER.search(description[: match.start()])
        ]
        if not written:
            continue
        first = _on_the_first_page(document, code)
        if first is None:
            continue  # la pagina 1 non dà il numero: non si confronta
        if letters_and_digits(code) not in {letters_and_digits(number) for number in written}:
            wrong = wrong or Marking("different", code, written[0], (first,))
            continue
        asked = _asked(ctx, document)
        if asked is None:
            return Marking("unread", code, code, (first,))
        answer, line = asked
        where = evidence_at(document, line)
        if answer:
            return Marking("ok", code, code, tuple(dict.fromkeys((first, where))))
        return Marking("not_asked", code, code, (where,))
    return wrong


def _page(evidence: Sequence[Evidence]) -> str:
    page = evidence[0].page if evidence else None
    return f" (pag. {page})" if page is not None else ""


def codes_of(marking: Marking, codes: str) -> tuple[Reason, str] | None:
    """MG232 (chiesto dall'utente, 23-12): l'esito della colonna Task Code per i codici della
    marcatura che la RDR non scrive: conta la sua risposta, Yes o No. `codes`: quali sono e dove
    stanno, per il report. None se il numero è diverso: lo dice già la descrizione."""
    page = _page(marking.evidence[-1:])
    detail = f"{MARKING_CODES}{codes}"
    if marking.state == "ok":
        return Reason.VERIFICATO, f"{MARKING_ASKED}{page}.{detail}"
    if marking.state == "not_asked":
        text = f"La RDR dice di non marcare il pezzo: NO{page}."
        return Reason.MARCATURA_NON_RICHIESTA, text + detail
    if marking.state == "unread":
        text = "La voce della marcatura nella RDR non si legge: guardala sul PDF."
        return Reason.MARCATURA_NON_LETTA, text + detail
    return None


def _decided(ctx: CheckContext, result: CheckResult, marking: Marking) -> CheckResult:
    """L'esito della descrizione dopo il confronto con la RDR. Il codice dice OK solo se prima
    nessuno aveva deciso (`_UNDECIDED`); un errore o un guasto restano, tranne quando il numero è
    diverso."""
    if marking.state == "unread":
        return result  # lo dice la colonna dei codici
    said = f" (Il modello aveva detto: {result.rationale})"
    if marking.state == "different":
        reason = Reason.MARCATURA_NUMERO_DIVERSO
        text = (
            f"Numero da marcare diverso: nel ciclo {marking.written}, nella RDR "
            f"{marking.document}{_page(marking.evidence)}."
        )
    elif result.verdict is Verdict.ERRATO or result.reason in _FAILED:
        return result
    elif marking.state == "not_asked":
        reason = Reason.MARCATURA_NON_RICHIESTA
        text = (
            f"La RDR {marking.document} dice di non marcare il pezzo{_page(marking.evidence)}: "
            "controlla se l'operazione serve."
        )
    elif result.reason in _UNDECIDED:
        reason = Reason.VERIFICATO
        text = "Il numero da marcare è quello della RDR, che chiede la marcatura."
        index = result.target.index or 0
        operation = ctx.cycle.operations[index]
        documents = cited_documents(ctx.cycle, ctx.kb, ctx.profile.document_order, operation)
        # MG261: i limiti stanno nel data module, se è stato caricato
        if elsewhere := values_elsewhere(ctx, index, read_texts(documents)):
            text += f" {elsewhere}"
            said = ""
        elif values := values_to_check(operation.operation_description, documents):
            text += f" {MANUAL_CHECK}{values}."
            said = ""
    else:
        return result
    return make_result(
        result.check,
        result.target,
        reason,
        f"{text}{said}",
        evidence=marking.evidence,
        usage=result.usage,
    )


def with_marking(ctx: CheckContext, results: list[CheckResult]) -> list[CheckResult]:
    """Le operazioni di marcatura con l'esito del confronto con la RDR."""
    out: list[CheckResult] = []
    for result in results:
        index = result.target.index
        if result.check is CheckName.OPERATION_DESCRIPTION and index is not None:
            try:
                marking = marking_of(ctx, ctx.cycle.operations[index])
                result = result if marking is None else _decided(ctx, result, marking)
            except SourceUnavailableError:
                pass  # un documento che non si legge non cambia l'esito
        out.append(result)
    return out
