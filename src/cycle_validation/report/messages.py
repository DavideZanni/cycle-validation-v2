"""I messaggi corti per il frontend: un titolo che dice cosa è successo, a capo, una frase che
dice perché (per gli ERRATO del modello anche la riga del manuale). Il testo intero resta in
`report.json` e `report.md`; qui si sceglie solo cosa mostrare nella cella.

Il frontend sceglie il bollino dall'inizio del testo (`legacy_payload.py`): il prefisso non si
tocca. Le parti sono separate da `LINE_BREAK`: uno spazio, perché il frontend non mostra l'a
capo (ogni parte finisce con il punto, quindi si legge lo stesso).
"""

import re

from cycle_validation.domain.check import (
    OUT_OF_SCOPE_REFUSED,
    CheckName,
    CheckResult,
    Reason,
)

# Il frontend mostra l'a capo come uno spazio e nel CSV lo mette su più righe (prova del
# 30-11): le parti si separano con uno spazio. Con le celle che mostrano l'a capo, "\n".
LINE_BREAK = " "
# Il frontend mette lo stesso testo nella cella e nella finestra che si apre passando sopra:
# mai frasi tagliate a metà (scelta dell'utente, 30-11). Frasi intere fino a DETAIL_MAX; una
# frase sola più lunga resta intera fino a SENTENCE_MAX, poi si ferma a una virgola.
DETAIL_MAX = 220
SENTENCE_MAX = 450
QUOTE_MAX = 160
_CLAUSE_END = re.compile(r"[,;:](?=\s)|\s(?=\()|\s[-–](?=\s)")

HEADLINES: dict[Reason, str] = {
    Reason.CONTRADDIZIONE: "Il manuale dice altro.",
    Reason.INCOERENZA_LINGUE: "Italiano e inglese non dicono la stessa cosa.",
    Reason.LIMITE_CONTRO_CITAZIONE: "Il manuale dà lo stesso limite al contrario.",
    Reason.TASK_INESISTENTE: "Task che non esiste nel manuale.",
    Reason.TASK_DIVERSO_DALLA_TESTATA: "Task diverso da quello della testata.",
    Reason.TASK_ALTRO_STADIO: "Task di un altro stadio del motore.",
    Reason.MACCHINA_NON_ATTIVA: "Macchina non attiva.",
    Reason.MACCHINE_DIVERSE: "Due macchine diverse per la stessa operazione.",
    Reason.SCHEDA_INESISTENTE: "Scheda che non esiste.",
    Reason.SCHEDA_ALTRO_MOTORE: "Scheda di un altro motore.",
    Reason.SCHEDA_MATERIALE_DIVERSO: "Scheda per un altro materiale.",
    Reason.DR_NON_APPLICABILE: "La DR non permette la riparazione.",
    Reason.DR_NESSUNA_CORRISPONDENZA: "Nessuna recommendation DR per questo pezzo.",
    Reason.DR_DIVERSO: "DR diverso da quello del ciclo.",
    Reason.FONTE_ASSENTE: "Non è nella conoscenza: controllo non possibile.",
    Reason.EVIDENZA_NON_TROVATA: "Il manuale non basta per decidere: controllare a mano.",
    Reason.TARGA_SCONOSCIUTA: "Targa sconosciuta.",
    Reason.VERSIONE_DIVERSA: "Edizione del documento diversa da quella citata.",
    Reason.PUBBLICAZIONE_PARZIALE: "Documento disponibile solo in parte.",
    Reason.DATO_INCERTO: "Dato incerto nella conoscenza: controllare a mano.",
    Reason.RIFERIMENTO_AMBIGUO: "Riferimento ambiguo.",
    Reason.CITAZIONE_NON_VERIFICATA: "Frase citata non ritrovata nel manuale: controllare a mano.",
    Reason.GIUDIZIO_INSTABILE: "Verifiche in disaccordo: controllare a mano.",
    Reason.DR_NON_VERIFICATA: "DR non verificata.",
    Reason.SCHEDA_FORSE_MANCANTE: "Manca la scheda di processo.",
    Reason.ESTRAZIONE_NON_CONFERMATA: "Valore non ritrovato nel PDF: controllare la stampa.",
    Reason.BUDGET_ESAURITO: "Controllo non concluso: riprovare.",
    Reason.ERRORE_TECNICO: "Controllo non riuscito per un errore tecnico: riprovare.",
    Reason.ESCLUSO_DA_REGOLA: "Escluso da una regola.",
    Reason.NON_VERIFICATO_PER_PROFILO: "Non si controlla per questo tipo di ciclo.",
    Reason.CONTROLLO_SPENTO: "Controllo spento in questa configurazione.",
    Reason.FUORI_TEMA: "Niente da confrontare: il manuale non tratta questa operazione.",
    Reason.GIA_SEGNALATO: "Già segnalato.",
}
# Titoli che dipendono dal controllo
_BY_CHECK: dict[tuple[Reason, CheckName], str] = {
    (Reason.CONTROLLO_SPENTO, CheckName.MACHINE_TAG): "Macchine attive non disponibili qui.",
}
# Solo il titolo: il dettaglio è tecnico o ripete il titolo
_HEADLINE_ONLY = {Reason.CONTROLLO_SPENTO, Reason.ERRORE_TECNICO, Reason.BUDGET_ESAURITO}

# Pezzi del testo intero che nella cella non servono
_DROP_LEADS = (
    "Controllo non eseguito: ",
    "Scheda mancante: ",
    "Niente da confrontare: ",
    f"{OUT_OF_SCOPE_REFUSED} ",
)
# MG99: il fuori tema non accettato (MG45) ha un titolo suo, non «il manuale non basta»
OUT_OF_SCOPE_HEADLINE = (
    "Il manuale non tratta questa operazione, ma la descrizione ha un divieto o un limite: "
    "da guardare."
)


def out_of_scope_refused(result: CheckResult) -> bool:
    """Il WARNING di MG45: il modello ha detto «fuori tema» ma la descrizione ha una regola."""
    return result.reason is Reason.EVIDENZA_NON_TROVATA and result.rationale.startswith(
        OUT_OF_SCOPE_REFUSED
    )


_MODEL_SAID = re.compile(r"\s*\(Il modello aveva detto:.*$", re.DOTALL)
_MOTIVATION = re.compile(r"^L'agente ha giudicato .*?Motivazione:\s*", re.DOTALL)
_UNSTABLE = re.compile(r"^Giudizio non stabile:\s*(?P<what>[^.]*)\..*$", re.DOTALL)
_SENTENCE_END = re.compile(r"(?<=[.!?;])\s+(?=[A-ZÀ-Ý«\"(])")
# Frasi del modello che dicono come ha lavorato, non cosa ha trovato
_PROCEDURAL = re.compile(
    r"^(?:ho\s+(?:confrontato|letto|verificato|controllato|cercato)|confrontat[aoie]|"
    r"confrontando|dopo aver)",
    re.IGNORECASE,
)


def shorten(text: str, limit: int = DETAIL_MAX) -> str:
    """Al massimo `limit` caratteri, tagliando a fine parola."""
    text = " ".join(text.split())
    if len(text) <= limit:
        return text
    cut = text[:limit].rsplit(" ", 1)[0].rstrip(" ,;:")
    return f"{cut}…"


def fit(text: str) -> str:
    """Il perché nella cella: frasi intere, mai tagliate a metà. Si tengono le frasi che stanno
    in DETAIL_MAX caratteri; la prima resta intera fino a SENTENCE_MAX, oltre si ferma
    all'ultima virgola (o punto e virgola, due punti, parentesi) e finisce con il punto."""
    text = " ".join(text.split())
    if len(text) <= DETAIL_MAX:
        return text
    sentences = _sentences(text)
    first = sentences[0] if sentences else text
    if len(first) <= SENTENCE_MAX:
        kept = [first]
        for item in sentences[1:]:
            if len(" ".join([*kept, item])) > DETAIL_MAX:
                break
            kept.append(item)
        return " ".join(kept)
    ends = [match.start() for match in _CLAUSE_END.finditer(first, 0, SENTENCE_MAX)]
    ends = [end for end in ends if end >= DETAIL_MAX // 2]
    if not ends:
        return shorten(first, SENTENCE_MAX)
    return first[: ends[-1]].rstrip(" ,;:-–") + "."


def _sentences(text: str) -> list[str]:
    return [part.strip() for part in _SENTENCE_END.split(text) if part.strip()]


def _model_sentence(text: str) -> str:
    """La prima frase che dice cosa ha trovato il modello (salta «Ho confrontato…»)."""
    sentences = _sentences(text)
    useful = [item for item in sentences if not _PROCEDURAL.match(item)]
    return (useful or sentences or [""])[0]


def detail(result: CheckResult) -> str:
    """La frase sotto il titolo: perché, in breve."""
    if result.reason in _HEADLINE_ONLY:
        return ""
    text = _MODEL_SAID.sub("", result.rationale).strip()
    text = _MOTIVATION.sub("", text)
    unstable = _UNSTABLE.match(text)
    if unstable is not None:
        return fit(unstable.group("what")[:1].upper() + unstable.group("what")[1:] + ".")
    for lead in _DROP_LEADS:
        if text.startswith(lead):
            text = text[len(lead) :]
    if result.decided_by == "agent":
        text = _model_sentence(text)
    if text:
        text = text[0].upper() + text[1:]
    return fit(text)


def proof(result: CheckResult) -> str:
    """Per un ERRATO con la frase del manuale: dove sta e cosa dice."""
    if result.reason not in (Reason.CONTRADDIZIONE, Reason.LIMITE_CONTRO_CITAZIONE):
        return ""
    for item in result.evidence:
        if item.quote:
            where = f"{item.document_key}, riga {item.line}" if item.line else item.document_key
            return f"Manuale {where}: «{shorten(item.quote, QUOTE_MAX)}»"
    return ""


def message(result: CheckResult) -> str:
    """Titolo, poi il perché e la prova: il testo dopo il prefisso."""
    if out_of_scope_refused(result):
        headline = OUT_OF_SCOPE_HEADLINE
    else:
        headline = _BY_CHECK.get((result.reason, result.check)) or HEADLINES.get(result.reason, "")
    parts = [headline] if headline else []
    why = detail(result)
    if why and why != headline:
        parts.append(why)
    where = proof(result)
    if where:
        parts.append(where)
    return LINE_BREAK.join(parts) or fit(result.rationale)
