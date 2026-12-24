"""I messaggi corti per il frontend: un titolo che dice cosa è successo, a capo, una frase che
dice perché (per gli ERRATO del modello anche la riga del manuale). Il testo intero resta in
`report.json` e `report.md`; qui si sceglie solo cosa mostrare nella cella.

Il frontend sceglie il bollino dall'inizio del testo (`legacy_payload.py`): il prefisso non si
tocca. Le parti sono separate da `LINE_BREAK`: uno spazio, perché il frontend non mostra l'a
capo (ogni parte finisce con il punto, quindi si legge lo stesso).
"""

import os
import re

from cycle_validation.checks.missing_details import has_measure, note_parts
from cycle_validation.domain.check import (
    INCOMPLETE_TASK_LEAD,
    MANUAL_NOT_LOADED_LEAD,
    MARKING_CODES,
    NOTE_SOURCES_LEAD,
    OUT_OF_SCOPE_REFUSED,
    SD_LEAD,
    SIMILAR_LEAD,
    VALUES_TO_CHECK,
    CheckName,
    CheckResult,
    Reason,
    out_of_scope_refused,
    sides,
    similar_hint,
    without_sides,
)

# Il frontend mostra l'a capo come uno spazio e nel CSV lo mette su più righe (prova del
# 30-11): le parti si separano con uno spazio. Con le celle che mostrano l'a capo, "\n".
LINE_BREAK = " "
# Il frontend mette lo stesso testo nella cella e nella finestra che si apre passando sopra:
# mai frasi tagliate a metà (scelta dell'utente, 30-11) e testi corti, perché tutti insieme
# riempivano lo schermo (3-12): una frase sola fino a DETAIL_MAX; più lunga si ferma a una
# virgola. La frase del manuale fino a QUOTE_MAX, la descrizione della stampa fino a
# DESCRIPTION_MAX.
DETAIL_MAX = 120
# MG209 (QA, 22-12): una differenza ha due lati, il ciclo e il manuale: a 120 se ne perdeva uno
DIFFERENCE_MAX = 200
QUOTE_MAX = 80
DESCRIPTION_MAX = 150
_CLAUSE_END = re.compile(r"[,;:](?=\s)|\s(?=\()|\s[-–](?=\s)")
# MG179 (11-12, scelto dall'utente): con il frontend che mostra la cella su poche righe e il
# testo intero nella finestra che si apre passando sopra, la v2 manda il testo intero. Si
# accende con `CV_TESTO_CELLE=intero` (nel secret): finché il frontend non taglia la cella da
# solo, resta spento e i testi restano corti.
FULL_TEXT_ENV = "CV_TESTO_CELLE"


def full_text() -> bool:
    """La v2 manda il testo intero (niente frasi accorciate): `CV_TESTO_CELLE=intero`."""
    return os.environ.get(FULL_TEXT_ENV, "").strip().lower() == "intero"


HEADLINES: dict[Reason, str] = {
    Reason.CONTRADDIZIONE: "Il manuale dice altro.",
    Reason.INCOERENZA_LINGUE: "Italiano e inglese non dicono la stessa cosa.",
    Reason.LIMITE_CONTRO_CITAZIONE: "Il manuale dà lo stesso limite al contrario.",
    Reason.TASK_INESISTENTE: "Task che non esiste nel manuale.",
    Reason.TASK_DIVERSO_DALLA_TESTATA: "Task diverso da quello della testata.",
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
    Reason.RIMANDO_DA_GUARDARE: "Rimando a un'altra operazione da guardare.",
    Reason.MANUALE_DIVERSO_DALLA_FONTE: "Manuale diverso da quello del ciclo.",
    Reason.METODO_DIVERSO_DALLA_TESTATA: "Metodo diverso da quello della testata.",
    Reason.DETTAGLIO_NON_TROVATO: "Punto non trovato nei documenti citati.",
    Reason.SCHEDA_TIPO_DA_GUARDARE: "Scheda e task di tipo diverso: controllare.",
    Reason.LINGUE_DA_GUARDARE: "Punto dell'elenco diverso tra italiano e inglese: controllare.",
    Reason.CODICE_IN_ALTRO_DOCUMENTO: "Codici in un documento non citato dal ciclo: controllare.",
    Reason.CODICE_NON_NELLA_RN: "Codice non scritto nella RN dell'operazione.",
    Reason.RN_PER_ALTRO_PN: "RN non indicata per questo P/N.",
    Reason.PN_ASSENTE_NELL_RN: "P/N del cartellino non presente nell'RN.",
    Reason.DATA_MODULE_ASSENTE_NELL_RN: (
        "Data module del cartellino non trovato sotto «Cleaning Procedure» dell'RN."
    ),
    Reason.DATA_MODULE_DA_GUARDARE: "Data module caricato diverso da quello che scrive il DT.",
    Reason.RN_DEL_DT_ASSENTE_NEL_CICLO: "RN del DT non presente nel ciclo.",
    Reason.SCHEDA_DEL_CICLO_ASSENTE_NEL_DT: "Scheda nominata nel ciclo non presente nel DT.",
    Reason.CARTELLINO_MANCANTE: "Manca il cartellino operativo (DT): caricalo con il ciclo.",
    Reason.CARTELLINO_NON_LETTO: "Cartellino non letto per intero: controllare a mano.",
    Reason.DT_ALTRO_CICLO: "Il DT è di un altro ciclo.",
    Reason.DT_DATA_DIVERSA: "Data del DT diversa da quella scritta nel ciclo.",
    Reason.DT_REVISIONE_DA_GUARDARE: "Revisione del DT da guardare.",
    Reason.DT_DESCRIZIONE_DA_GUARDARE: "Descrizione del DT diversa da quella dell'operazione.",
    Reason.RN_DEL_CICLO_ASSENTE_NEL_DT: "RN del ciclo non presente nel DT.",
    Reason.SCHEDA_DIVERSA_DAL_DT: "Scheda del DT diversa da quella del ciclo.",
    Reason.VALORE_RN_ASSENTE_NEL_DT: "Valore della RN non presente nel DT.",
    Reason.DT_SENZA_FIRMA: "Firma mancante nel DT.",
    Reason.ESTRAZIONE_NON_CONFERMATA: "Valore non ritrovato nel PDF: controllare la stampa.",
    Reason.BUDGET_ESAURITO: "Controllo non concluso: riprovare.",
    Reason.ERRORE_TECNICO: "Controllo non riuscito per un errore tecnico: riprovare.",
    Reason.ESCLUSO_DA_REGOLA: "Escluso da una regola.",
    Reason.NON_VERIFICATO_PER_PROFILO: "Non si controlla per questo tipo di ciclo.",
    Reason.CONTROLLO_SPENTO: "Controllo spento in questa configurazione.",
    Reason.FUORI_TEMA: "Niente da confrontare: il manuale non tratta questa operazione.",
    Reason.GIA_SEGNALATO: "Già segnalato.",
    Reason.FIGURA_DIVERSA: "Figura diversa.",
    Reason.SECONDO_MANUALE_ASSENTE: "Secondo manuale citato, non caricato: non controllato.",
    Reason.MARCATURA_NUMERO_DIVERSO: "Numero da marcare diverso da quello della RDR.",
    Reason.MARCATURA_NON_RICHIESTA: "La RDR dice di non marcare il pezzo.",
    Reason.MARCATURA_NON_LETTA: "La voce della marcatura nella RDR non si legge.",
    Reason.CODICI_DELLA_MARCATURA: "Codici della marcatura, non scritti nella RDR.",
}
# Titoli che dipendono dal controllo
_BY_CHECK: dict[tuple[Reason, CheckName], str] = {
    (Reason.CONTROLLO_SPENTO, CheckName.MACHINE_TAG): "Macchine attive non disponibili qui.",
    (Reason.ERRORE_TECNICO, CheckName.MACHINE_TAG): (
        "Elenco delle macchine attive non raggiungibile (Redshift): riprovare più tardi."
    ),
    # MG164: EJ200, i codici si cercano nei documenti citati, non in un manuale
    (Reason.EVIDENZA_NON_TROVATA, CheckName.TASK_CODE): (
        "Codici non trovati nei documenti citati: controllare a mano."
    ),
}
# Solo il titolo: il dettaglio è tecnico o ripete il titolo
_HEADLINE_ONLY = {
    Reason.CONTROLLO_SPENTO,
    Reason.ERRORE_TECNICO,
    Reason.BUDGET_ESAURITO,
    Reason.CARTELLINO_MANCANTE,
    Reason.SECONDO_MANUALE_ASSENTE,
    Reason.CODICI_DELLA_MARCATURA,
}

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


# MG134: le condition che prevedono la riparazione, alla fine del testo DR: restano nella cella
_REPAIR_HINT = re.compile(
    r"\s(?P<hint>(?:La riparazione è prevista con la condition |"
    r"Nessuna condition di questo serial number prevede ).*)$"
)
_DR_STOPPED = (Reason.DR_NON_APPLICABILE, Reason.DR_NESSUNA_CORRISPONDENZA)

_MODEL_SAID = re.compile(r"\s*\(Il modello aveva detto:.*$", re.DOTALL)
_MOTIVATION = re.compile(r"^L'agente ha giudicato .*?Motivazione:\s*", re.DOTALL)
_UNSTABLE = re.compile(
    r"^Giudizio non stabile:\s*(?P<what>[^.]*)\."
    r"(?:\s*Verifica 1: CONTRADDIZIONE\.\s*(?P<why>.*?)(?=\s*Verifica 2:|$))?.*$",
    re.DOTALL,
)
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
    if len(text) <= limit or full_text():
        return text
    cut = text[:limit].rsplit(" ", 1)[0].rstrip(" ,;:")
    return f"{cut}…"


_IN_PARENTHESES = re.compile(r"\s*\([^()]*\)")


def fit(text: str, limit: int = DETAIL_MAX) -> str:
    """Il perché nella cella: una frase sola, mai tagliata a metà. Se è più lunga di
    `limit` si ferma all'ultima virgola (o punto e virgola, due punti, parentesi) e finisce
    con il punto."""
    text = " ".join(text.split())
    if full_text():
        return text
    sentences = _sentences(text)
    first = sentences[0] if sentences else text
    if len(first) <= limit:
        return first
    ends = [match.start() for match in _CLAUSE_END.finditer(first, 0, limit)]
    ends = [end for end in ends if end >= limit // 2]
    if not ends:
        return shorten(first, limit)
    cut = first[: ends[-1]].rstrip(" ,;:-–")
    # MG199: una parentesi aperta prima del taglio si chiude
    return cut + (")." if cut.count("(") > cut.count(")") else ".")


# Dove si può fermare la descrizione: dopo una fine di frase o prima del cambio di lingua.
_DESCRIPTION_END = re.compile(r"(?<=[.;])\s|\s/\s")


# MG200: la riga vuota della stampa EJ200 è un punto: «. ATTENZIONE PER LE AREE …»
_LEADING_DOTS = re.compile(r"^(?:\.\s+)+")


def short_description(text: str | None) -> str | None:
    """La descrizione dell'operazione nel frontend: fino a DESCRIPTION_MAX caratteri, fermata
    a una fine di frase o al cambio di lingua (« / ») dopo metà, altrimenti a fine parola, con
    « …» per dire che continua. Il controllo legge sempre il testo intero."""
    if text is not None:
        text = _LEADING_DOTS.sub("", text)
    if text is None or len(text) <= DESCRIPTION_MAX:
        return text
    ends = [
        match.start()
        for match in _DESCRIPTION_END.finditer(text, 0, DESCRIPTION_MAX + 1)
        if DESCRIPTION_MAX // 2 <= match.start() <= DESCRIPTION_MAX
    ]
    cut = text[: ends[-1]] if ends else text[: DESCRIPTION_MAX + 1].rsplit(" ", 1)[0]
    return f"{cut.rstrip(' ,')} …"


def _sentences(text: str) -> list[str]:
    return [part.strip() for part in _SENTENCE_END.split(text) if part.strip()]


def _useful_sentences(text: str) -> list[str]:
    """Le frasi su cosa ha trovato il modello, senza quelle su come ha lavorato («Ho
    confrontato…»); tutte, se sono solo di quel tipo."""
    sentences = _sentences(text)
    return [item for item in sentences if not _PROCEDURAL.match(item)] or sentences


def _model_sentence(text: str) -> str:
    """La prima frase che dice cosa ha trovato il modello."""
    return (_useful_sentences(text) or [""])[0]


# MG199 (QA, 22-12): in un ERRATO la frase che conta è quella che dice la differenza
_DIFFERENCE = re.compile(
    r"\b(?:ma|però|invece|mentre|tuttavia|anziché|contraddi\w*|contrari\w*)\b", re.IGNORECASE
)


# MG209: la frase che dice solo cosa torna («… corrispondono al testo») non spiega un Error
_AGREES = re.compile(
    r"(?<!non )(?<!non è )(?<!non sono )\b(?:corrispond\w*|coeren\w*|concord\w*|conferm\w*|coincid\w*)",
    re.IGNORECASE,
)


def _contradiction(text: str) -> str:
    """MG199: cosa c'è di diverso, in un ERRATO del modello. La frase con «ma», «invece»,
    «mentre»…, se no la prima. Se è troppo lunga si tolgono le parentesi; se la differenza
    resta comunque dopo il taglio, si comincia da lì."""
    sentences = _useful_sentences(text)
    chosen = next((item for item in sentences if _DIFFERENCE.search(item)), None)
    if chosen is None:
        # MG209: senza queste parole, la prima frase che non dice solo cosa torna
        differs = [item for item in sentences if not _AGREES.search(item)]
        chosen = (differs or [""])[0]
    if len(chosen) <= DIFFERENCE_MAX:
        return chosen
    chosen = _IN_PARENTHESES.sub("", chosen)
    found = _DIFFERENCE.search(chosen)
    if found is not None and found.start() >= len(fit(chosen, DIFFERENCE_MAX)) - 1:
        return chosen[found.start() :]
    return chosen


# MG199: il motivo del dubbio sta in coda, dopo la frase che dice solo che il dato c'è
_DOUBT = re.compile(r"^(?P<what>.*?)\.\s+Dato incerto nell'indice: (?P<why>.*)$", re.DOTALL)


def _model_text(text: str) -> str:
    """MG179: tutto quello che il modello ha trovato."""
    return " ".join(_useful_sentences(text))


def detail(result: CheckResult) -> str:
    """La frase sotto il titolo: perché, in breve."""
    if result.reason in _HEADLINE_ONLY:
        return ""
    text = _MODEL_SAID.sub("", result.rationale).strip()
    text = _MOTIVATION.sub("", text)
    unstable = _UNSTABLE.match(text)
    if unstable is not None:
        # MG195: «da controllare a mano» c'è già nel titolo
        what = re.sub(r",\s*da controllare a mano$", "", unstable.group("what").strip())
        said = sides(unstable.group("why") or "")
        if said is not None:  # MG211
            why = (
                f"nel ciclo {shorten(said[0], SIDE_MAX)}, nel manuale {shorten(said[1], SIDE_MAX)}."
            )
        else:
            why = _contradiction(_MOTIVATION.sub("", unstable.group("why") or ""))
            why = fit(why, DIFFERENCE_MAX)
        # MG200: anche cosa c'era di diverso, se no non si sa cosa guardare
        return f"{what[:1].upper()}{what[1:]}" + (f": {why}" if why else ".")
    for lead in _DROP_LEADS:
        text = text.removeprefix(lead)
    if result.reason is Reason.DETTAGLIO_NON_TROVATO:
        return text[:1].upper() + text[1:]  # MG206: tutti i punti e la scheda
    doubt = _DOUBT.match(text) if result.reason is Reason.DATO_INCERTO else None
    if doubt is not None:
        return f"{doubt['what']}, ma: {fit(doubt['why'])}"
    if result.decided_by == "agent":
        if full_text():
            text = _model_text(text)
        elif result.reason is Reason.CONTRADDIZIONE:
            text = _contradiction(text)
        else:
            text = _model_sentence(text)
    if text:
        text = text[0].upper() + text[1:]
    if similar_hint(result):
        # MG91: il suggerimento «Forse intendevi …?» è il punto: resta anche con una frase sola
        before, hint = text.split(f" {SIMILAR_LEAD} ", 1)
        return f"{fit(before)} {SIMILAR_LEAD} {hint}"
    repair = _REPAIR_HINT.search(text) if result.reason in _DR_STOPPED else None
    if repair is not None:
        return f"{fit(text[: repair.start()])} {repair['hint']}"
    if result.check is CheckName.TECHNICAL_SHEET:
        return shorten(text, SHEET_MAX)  # MG234: tutti i problemi del DT, non solo il primo
    # MG224: anche le lingue: «solo in italiano: …; solo in inglese: …» perdeva la seconda parte
    long = result.reason in (Reason.CONTRADDIZIONE, Reason.INCOERENZA_LINGUE)
    return fit(text, DIFFERENCE_MAX if long else DETAIL_MAX)


def proof(result: CheckResult) -> str:
    """Per un ERRATO con la frase del manuale: dove sta e cosa dice."""
    if result.reason not in (Reason.CONTRADDIZIONE, Reason.LIMITE_CONTRO_CITAZIONE):
        return ""
    for item in result.evidence:
        if item.quote:
            where = item.document_key
            if item.page is not None:  # MG259: la pagina si apre nel PDF, la riga no
                where += f", pag. {item.page}"
            elif item.line:
                where += f", riga {item.line}"
            return f"Manuale {where}: «{shorten(item.quote, QUOTE_MAX)}»"
    return ""


# MG195: frasi del «non basta» che ripetono la descrizione invece di dire cosa tratta il manuale
_RESTATES = re.compile(
    r"^La descrizione\b|\bè\s+stat[aoie]\s+(?:confrontat|verificat|controllat|lett)"
    # MG200: «Il documento X è un rapporto di deviazione per graffi…» dice cos'è il documento
    r"|^Il\s+(?:documento|manuale)\s+(?:citato\s+)?(?:\S*\d\S*\s+)?è\s+un[a']?\b",
    re.IGNORECASE,
)


def manual_note(text: str) -> str:
    """La nota «Da guardare a mano» della cella OK: solo le parti (separate da «;») con un
    numero o un limite che il manuale non scrive (MG195, MG199; scelta dell'utente, 21-12: «X
    non nominato nel testo» resta nel report). Vuota se non ne resta."""
    kept = [part for part in note_parts(text) if has_measure(part)]
    note = fit("; ".join(kept))
    return f"{note.rstrip(' .')}." if has_measure(note) else ""


def _says_it_alone(result: CheckResult) -> bool:
    """MG195: titolo e frase direbbero la stessa cosa due volte: resta la frase."""
    return (
        result.reason is Reason.INCOERENZA_LINGUE
        or (result.reason is Reason.FUORI_TEMA and result.decided_by == "code")
        or (
            result.reason is Reason.FONTE_ASSENTE
            and result.check is CheckName.PROCESS_SHEET
            and result.rationale.startswith("Scheda ")
        )
    )


# MG210 (scelta dell'utente, 22-12): una frase sola che dice cosa fare, senza ripetere il titolo
NOT_LOADED = "Documento non caricato: controllo non fatto."
MACHINE_WITHOUT_DATA = (
    "Macchina attiva, ma non è nei dati delle targhe: controlla che sia giusta per questa "
    "operazione."
)
MAYBE_MISREAD = "Un numero di questo documento può essere letto male: controllalo sul PDF."
_NOT_IN_CATALOG = re.compile(r"^Il riferimento .+? non è nella knowledge base\.")
_ELSEWHERE = re.compile(
    r"^Nel catalogo: (?P<codes>.*) \(non in (?P<searched>[^()]*)\)\.(?P<rest>.*)$", re.DOTALL
)
_MISREAD = "Dato incerto nell'indice: un valore letto non si ritrova nel testo della fonte."


def _codes_elsewhere(text: str, *, others_found: bool) -> str:
    """I codici che esistono ma non nei documenti citati. MG214 (scelta dell'utente, 22-12): dove
    stanno resta nel report. `others_found`: altri codici dell'operazione sono a posto, quindi si
    dice quali non lo sono."""
    match = _ELSEWHERE.match(text)
    if match is None:
        return text
    codes = match["codes"].split("; ")
    names = [item.partition(" in ")[0] for item in codes]
    one = len(names) == 1
    if others_found or match["rest"].strip() or any("scritto" in name for name in names):
        lead = f"{'Codice' if one else 'Codici'} {' e '.join(names)} non"
    else:
        lead = "Codice non" if one else "Codici non"
    return (
        f"{lead} {'scritto' if one else 'scritti'} in {match['searched']}: controlla che "
        f"{'sia giusto' if one else 'siano giusti'}.{match['rest']}"
    )


# MG234: il testo di un DT nella cella
SHEET_MAX = 700
# MG211: un lato della differenza nella cella
SIDE_MAX = 120


def _both_sides(result: CheckResult, *, steps: bool) -> str:
    """MG211 (scelta dell'utente, 22-12): un ERRATO del modello dice cosa c'è nel ciclo, cosa nel
    manuale e dove. La frase del manuale resta nel report. Vuoto senza i due lati."""
    said = sides(result.rationale)
    if said is None:
        return ""
    proofs = result.evidence
    place = ""
    if proofs:
        at = proofs[0]
        place = at.document_key
        if at.page is not None:
            place += f", pag. {at.page}"
        elif at.line:
            place += f", riga {at.line}"
        if steps and at.step:
            place += f", passo {at.step}"
        place = f" ({place})"
    mine, theirs = (shorten(side, SIDE_MAX) for side in said)
    return f"Nel ciclo: {mine}. Nel manuale: {theirs}{place}."


def _one_sentence(result: CheckResult) -> str:
    """MG210: gli avvisi che dicono tutto in una frase; vuoto per gli altri."""
    if result.reason in (
        Reason.CODICE_NON_NELLA_RN,
        Reason.RN_PER_ALTRO_PN,
        Reason.FIGURA_DIVERSA,
        Reason.MARCATURA_NUMERO_DIVERSO,
        Reason.MARCATURA_NON_RICHIESTA,
        Reason.MARCATURA_NON_LETTA,
    ):
        return _MODEL_SAID.sub("", result.rationale).partition(MARKING_CODES)[0]
    if result.reason is Reason.EVIDENZA_NON_TROVATA and result.rationale.startswith(SD_LEAD):
        return result.rationale
    if result.reason is Reason.FONTE_ASSENTE and result.check is CheckName.MACHINE_TAG:
        return MACHINE_WITHOUT_DATA if "è attiva ma non è presente" in result.rationale else ""
    if result.reason is Reason.FONTE_ASSENTE and result.check is CheckName.SOURCE:
        found = _NOT_IN_CATALOG.match(result.rationale)
        return "" if found is None else f"{NOT_LOADED}{result.rationale[found.end() :]}"
    if result.reason is Reason.DATO_INCERTO and result.check is CheckName.SOURCE:
        return MAYBE_MISREAD if result.rationale.endswith(_MISREAD) else ""
    if result.reason is Reason.CODICE_IN_ALTRO_DOCUMENTO:
        return _codes_elsewhere(result.rationale, others_found=bool(result.evidence))
    return ""


def message(result: CheckResult, *, steps: bool = False) -> str:
    """Titolo, poi il perché e la prova: il testo dopo il prefisso. `steps`: con il numero del
    passo (cicli EJ200)."""
    if result.reason is Reason.CONTRADDIZIONE and (both := _both_sides(result, steps=steps)):
        if not full_text():
            return both
        return LINE_BREAK.join(
            part for part in (both, without_sides(result.rationale), proof(result)) if part
        )
    if short := _one_sentence(result):
        return short
    if (
        result.reason is Reason.FONTE_ASSENTE
        and result.rationale.startswith((INCOMPLETE_TASK_LEAD, MANUAL_NOT_LOADED_LEAD))
    ) or (result.reason is Reason.FUORI_TEMA and result.rationale.startswith(NOTE_SOURCES_LEAD)):
        # il task c'è ma scritto a metà, o il manuale non è ancora caricato (MG165): la frase
        # dice già cosa succede, senza il titolo generico
        return fit(result.rationale)
    if _says_it_alone(result):
        # MG195: la frase dice già quello che direbbe il titolo (scelta dell'utente, 21-12)
        return detail(result) or fit(result.rationale)
    if out_of_scope_refused(result):
        headline = OUT_OF_SCOPE_HEADLINE
    else:
        headline = _BY_CHECK.get((result.reason, result.check)) or HEADLINES.get(result.reason, "")
    parts = [headline] if headline else []
    # MG212: i valori da guardare si scrivono interi, dopo la frase del modello
    said, _, values = result.rationale.partition(VALUES_TO_CHECK)
    why = detail(result.model_copy(update={"rationale": said}) if values else result)
    if result.reason is Reason.EVIDENZA_NON_TROVATA and _RESTATES.search(why):
        why = ""  # MG195: il modello ripete la descrizione, non dice cosa c'è nel manuale
    if why and why != headline:
        parts.append(why)
    if values:
        parts.append(f"{VALUES_TO_CHECK.strip()} {values}")
    where = proof(result)
    if where:
        parts.append(where)
    return LINE_BREAK.join(parts) or fit(result.rationale)
