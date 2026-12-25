"""Esito di un controllo: cosa è stato verificato, con quale risultato e su quale prova."""

import re
from enum import StrEnum
from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from cycle_validation.domain.cycle import Operation, Source


class Verdict(StrEnum):
    """L'esito di un controllo: CORRETTO, WARNING, ERRATO, NON_APPLICABILE."""

    CORRETTO = "CORRETTO"
    WARNING = "WARNING"
    ERRATO = "ERRATO"
    NON_APPLICABILE = "NON_APPLICABILE"


class Reason(StrEnum):
    """Il motivo preciso dell'esito; ogni motivo appartiene a un solo esito (`REASON_VERDICT`)."""

    VERIFICATO = "VERIFICATO"

    CONTRADDIZIONE = "CONTRADDIZIONE"
    MACCHINA_NON_ATTIVA = "MACCHINA_NON_ATTIVA"
    DR_NON_APPLICABILE = "DR_NON_APPLICABILE"
    DR_NESSUNA_CORRISPONDENZA = "DR_NESSUNA_CORRISPONDENZA"
    # codice completo che non compare nel manuale, che ha i task della stessa famiglia
    TASK_INESISTENTE = "TASK_INESISTENTE"
    # la descrizione italiana e quella inglese dicono numeri diversi
    INCOERENZA_LINGUE = "INCOERENZA_LINGUE"
    # il task accanto all'operazione è della stessa famiglia di quello della testata, ma
    # diverso (H17, 27-11 sera): la stampa si contraddice
    TASK_DIVERSO_DALLA_TESTATA = "TASK_DIVERSO_DALLA_TESTATA"
    # la stessa operazione ha targhe diverse su pagine diverse (H19, 27-11 sera)
    MACCHINE_DIVERSE = "MACCHINE_DIVERSE"
    # la scheda è di un'altra famiglia di motore (H18)
    SCHEDA_ALTRO_MOTORE = "SCHEDA_ALTRO_MOTORE"
    # il materiale del trattamento della scheda non è quello della descrizione (H18)
    SCHEDA_MATERIALE_DIVERSO = "SCHEDA_MATERIALE_DIVERSO"
    # la scheda non è nell'indice, che ha altre schede con lo stesso prefisso (H18)
    SCHEDA_INESISTENTE = "SCHEDA_INESISTENTE"
    # l'operazione cita un DR diverso da quello del ciclo (MG76, 27-11 notte)
    DR_DIVERSO = "DR_DIVERSO"
    # il modello dice CORRETTO, ma la riga del manuale che cita mette lo stesso valore con il
    # limite al contrario (MG87, 28-11, regola finale `limite_contro_citazione`)
    LIMITE_CONTRO_CITAZIONE = "LIMITE_CONTRO_CITAZIONE"
    # lavaggio (15-12): il P/N di una riga del cartellino non è nell'RN della riga (né negli RN
    # a cui rimanda). Deciso dall'utente: Error
    PN_ASSENTE_NELL_RN = "PN_ASSENTE_NELL_RN"
    # cartiglio del DT (17-12): il ciclo (*Router*) non è quello della stampa; la data del DT
    # scritta nell'operazione non è quella del DT (D4: deve essere uguale). Error
    DT_ALTRO_CICLO = "DT_ALTRO_CICLO"
    DT_DATA_DIVERSA = "DT_DATA_DIVERSA"
    # lavaggio (MG234, regole dell'utente del 23-12): un RN della voce «Task» dell'operazione non
    # è nel DT; la scheda dell'operazione non è quella scritta nel DT sopra il data module. Error
    RN_DEL_CICLO_ASSENTE_NEL_DT = "RN_DEL_CICLO_ASSENTE_NEL_DT"
    SCHEDA_DIVERSA_DAL_DT = "SCHEDA_DIVERSA_DAL_DT"
    # MG257: un valore del «Cleaning Procedure» della RN che né il DT né l'operazione scrivono
    VALORE_RN_ASSENTE_NEL_DT = "VALORE_RN_ASSENTE_NEL_DT"
    # MG256: una casella delle firme del DT (compilatore, controllore, approvatore) è vuota
    DT_SENZA_FIRMA = "DT_SENZA_FIRMA"
    # EJ200 (MG215, scelta dell'utente del 22-12): il numero da marcare non è quello della RDR
    MARCATURA_NUMERO_DIVERSO = "MARCATURA_NUMERO_DIVERSO"

    EVIDENZA_NON_TROVATA = "EVIDENZA_NON_TROVATA"
    FONTE_ASSENTE = "FONTE_ASSENTE"
    TARGA_SCONOSCIUTA = "TARGA_SCONOSCIUTA"
    VERSIONE_DIVERSA = "VERSIONE_DIVERSA"
    # solo nei report vecchi: oggi un documento letto in parte si dice con una nota
    PUBBLICAZIONE_PARZIALE = "PUBBLICAZIONE_PARZIALE"
    DATO_INCERTO = "DATO_INCERTO"
    RIFERIMENTO_AMBIGUO = "RIFERIMENTO_AMBIGUO"
    CITAZIONE_NON_VERIFICATA = "CITAZIONE_NON_VERIFICATA"
    # una contraddizione che le verifiche di conferma non hanno ritrovato
    GIUDIZIO_INSTABILE = "GIUDIZIO_INSTABILE"
    # DR senza serial number, o senza la condition che serve a scegliere: gli altri controlli
    # proseguono, la recommendation va guardata a mano
    DR_NON_VERIFICATA = "DR_NON_VERIFICATA"
    ESTRAZIONE_NON_CONFERMATA = "ESTRAZIONE_NON_CONFERMATA"
    # operazione di processo speciale senza scheda: scheda mancante, un avviso e mai un errore
    # (P6, 27-11; regola confermata dall'utente il 27-11 sera)
    SCHEDA_FORSE_MANCANTE = "SCHEDA_FORSE_MANCANTE"
    # la descrizione rimanda a una riga NOTE o a un'operazione che il ciclo non ha (MG124):
    # un avviso da guardare finché non si sa se è sempre un errore
    RIMANDO_DA_GUARDARE = "RIMANDO_DA_GUARDARE"
    # l'operazione cita un metodo diverso da quello della testata, per lo stesso documento
    # (MG202, 22-12): uno dei due è sbagliato, non si sa quale
    METODO_DIVERSO_DALLA_TESTATA = "METODO_DIVERSO_DALLA_TESTATA"
    # l'operazione cita un manuale che non è tra le fonti del ciclo, dello stesso tipo di una di
    # loro (MG225, scelta dell'utente del 22-12): spesso è copiato dal ciclo di un altro motore
    MANUALE_DIVERSO_DALLA_FONTE = "MANUALE_DIVERSO_DALLA_FONTE"
    # un numero, un limite, un materiale o un codice della descrizione non è nei documenti
    # (MG206, scelta dell'utente del 22-12; prima OK con «Da guardare a mano»)
    DETTAGLIO_NON_TROVATO = "DETTAGLIO_NON_TROVATO"
    # EJ200 (MG211, scelta dell'utente del 22-12): il ciclo e il documento citano due figure con
    # numeri diversi e non c'è altra differenza. La figura può essere del DT, che non si legge
    FIGURA_DIVERSA = "FIGURA_DIVERSA"
    # scheda dei liquidi penetranti locale con un task del pezzo intero, o il contrario
    # (MG152, 7-12): un avviso da guardare finché le 14 stampe giuste non dicono che non dà falsi
    SCHEDA_TIPO_DA_GUARDARE = "SCHEDA_TIPO_DA_GUARDARE"
    # lo stesso punto dell'elenco dice cose diverse nelle due lingue (MG149, 7-12): valori in
    # una lingua sola, o «ammesso» contro una negazione. Da guardare, non un errore sicuro
    LINGUE_DA_GUARDARE = "LINGUE_DA_GUARDARE"
    # lavaggio (15-12): il data module di una riga del cartellino non è sotto «Cleaning
    # Procedure» dell'RN (né degli RN a cui rimanda). Deciso dall'utente: Warning
    DATA_MODULE_ASSENTE_NELL_RN = "DATA_MODULE_ASSENTE_NELL_RN"
    # MG239: il file del data module caricato non ha il metodo del DT, o è di un altro motore
    DATA_MODULE_DA_GUARDARE = "DATA_MODULE_DA_GUARDARE"
    # MG251 (23-12, deciso dall'utente): il DT ha un RN che l'operazione non cita; il testo
    # dell'operazione nomina una scheda che nel DT non c'è
    RN_DEL_DT_ASSENTE_NEL_CICLO = "RN_DEL_DT_ASSENTE_NEL_CICLO"
    SCHEDA_DEL_CICLO_ASSENTE_NEL_DT = "SCHEDA_DEL_CICLO_ASSENTE_NEL_DT"
    # EJ200 (MG189): un codice dell'operazione non è nei documenti citati ma è in un'altra
    # pubblicazione del catalogo. Da guardare: forse il ciclo cita il documento sbagliato
    CODICE_IN_ALTRO_DOCUMENTO = "CODICE_IN_ALTRO_DOCUMENTO"
    # EJ200 (MG258): un codice dell'operazione non è nella RN che l'operazione nomina, ma in un altro
    # documento del ciclo
    CODICE_NON_NELLA_RN = "CODICE_NON_NELLA_RN"
    # EJ200 (MG258): il P/N scritto nella stampa non è in nessuna delle RN del ciclo
    RN_PER_ALTRO_PN = "RN_PER_ALTRO_PN"
    # EJ200 (MG215): il ciclo marca il pezzo, ma la RDR dice «Parts to be marked …: No»
    MARCATURA_NON_RICHIESTA = "MARCATURA_NON_RICHIESTA"
    # EJ200 (MG232): il numero da marcare torna, ma la risposta Yes o No della RDR non si legge
    MARCATURA_NON_LETTA = "MARCATURA_NON_LETTA"
    # lavaggio: l'operazione non ha il cartellino caricato, o il cartellino non ha righe lette
    CARTELLINO_MANCANTE = "CARTELLINO_MANCANTE"
    CARTELLINO_NON_LETTO = "CARTELLINO_NON_LETTO"
    # cartiglio del DT (17-12), da guardare: revisione non successiva all'emissione,
    # descrizione dell'operazione senza parole in comune
    DT_REVISIONE_DA_GUARDARE = "DT_REVISIONE_DA_GUARDARE"
    DT_DESCRIZIONE_DA_GUARDARE = "DT_DESCRIZIONE_DA_GUARDARE"
    BUDGET_ESAURITO = "BUDGET_ESAURITO"
    ERRORE_TECNICO = "ERRORE_TECNICO"
    BLOCCATO_A_MONTE = "BLOCCATO_A_MONTE"

    CAMPO_ASSENTE = "CAMPO_ASSENTE"
    ESCLUSO_DA_REGOLA = "ESCLUSO_DA_REGOLA"
    NON_VERIFICATO_PER_PROFILO = "NON_VERIFICATO_PER_PROFILO"
    # il controllo è spento per configurazione (registro delle macchine non collegato sul PC)
    CONTROLLO_SPENTO = "CONTROLLO_SPENTO"
    # il testo di riferimento non tratta il tipo di operazione: niente da confrontare (I16)
    FUORI_TEMA = "FUORI_TEMA"
    # la stessa fonte assente è già segnalata da un altro avviso del ciclo (MG83, 28-11,
    # regola finale `fonte_assente_una_volta`)
    GIA_SEGNALATO = "GIA_SEGNALATO"
    # EJ200 (MG211): la seconda riga OEM del piè di pagina, un documento che non abbiamo
    SECONDO_MANUALE_ASSENTE = "SECONDO_MANUALE_ASSENTE"
    # EJ200 (MG215): solo nei report del 22 e 23-12; da MG232 quei codici sono VERIFICATO
    CODICI_DELLA_MARCATURA = "CODICI_DELLA_MARCATURA"

    @classmethod
    def _missing_(cls, value: object) -> "Reason | None":
        # motivi tolti dal codice: i report vecchi (rigioca, rescore) si leggono ancora
        return {"TASK_ALTRO_STADIO": cls.CONTRADDIZIONE}.get(str(value))


_ERRATO = (
    Reason.CONTRADDIZIONE,
    Reason.MACCHINA_NON_ATTIVA,
    Reason.DR_NON_APPLICABILE,
    Reason.DR_NESSUNA_CORRISPONDENZA,
    Reason.TASK_INESISTENTE,
    Reason.INCOERENZA_LINGUE,
    Reason.TASK_DIVERSO_DALLA_TESTATA,
    Reason.MACCHINE_DIVERSE,
    Reason.SCHEDA_ALTRO_MOTORE,
    Reason.SCHEDA_MATERIALE_DIVERSO,
    Reason.SCHEDA_INESISTENTE,
    Reason.DR_DIVERSO,
    Reason.LIMITE_CONTRO_CITAZIONE,
    Reason.PN_ASSENTE_NELL_RN,
    Reason.DT_ALTRO_CICLO,
    Reason.DT_DATA_DIVERSA,
    Reason.RN_DEL_CICLO_ASSENTE_NEL_DT,
    Reason.SCHEDA_DIVERSA_DAL_DT,
    Reason.DT_SENZA_FIRMA,
    Reason.MARCATURA_NUMERO_DIVERSO,
)
_NON_APPLICABILE = (
    Reason.CAMPO_ASSENTE,
    Reason.ESCLUSO_DA_REGOLA,
    Reason.NON_VERIFICATO_PER_PROFILO,
    Reason.CONTROLLO_SPENTO,
    Reason.FUORI_TEMA,
    Reason.GIA_SEGNALATO,
    Reason.SECONDO_MANUALE_ASSENTE,
    Reason.CODICI_DELLA_MARCATURA,
)


def _verdict_of(reason: Reason) -> Verdict:
    if reason is Reason.VERIFICATO:
        return Verdict.CORRETTO
    if reason in _ERRATO:
        return Verdict.ERRATO
    if reason in _NON_APPLICABILE:
        return Verdict.NON_APPLICABILE
    return Verdict.WARNING


REASON_VERDICT: dict[Reason, Verdict] = {reason: _verdict_of(reason) for reason in Reason}


class WarningKind(StrEnum):
    """Due tipi di WARNING (H15, 27-11 sera). «Da guardare»: un dubbio vero, che una persona
    deve guardare (citazione non ritrovata, giudizio instabile, scheda mancante, dato
    incerto). «Non controllabile»: il programma non ha potuto controllare (manca il documento,
    il testo non ne parla, errore tecnico). Non cambia l'esito: cambia come si mostra."""

    DA_GUARDARE = "da_guardare"
    NON_CONTROLLABILE = "non_controllabile"


_NOT_CHECKABLE = (
    Reason.FONTE_ASSENTE,
    Reason.EVIDENZA_NON_TROVATA,
    Reason.PUBBLICAZIONE_PARZIALE,
    Reason.DR_NON_VERIFICATA,
    Reason.BUDGET_ESAURITO,
    Reason.ERRORE_TECNICO,
    Reason.CARTELLINO_MANCANTE,
    Reason.CARTELLINO_NON_LETTO,
)


def warning_kind(reason: Reason) -> WarningKind | None:
    """Il tipo di WARNING del motivo; None se il motivo non dà un WARNING."""
    if REASON_VERDICT[reason] is not Verdict.WARNING:
        return None
    return WarningKind.NON_CONTROLLABILE if reason in _NOT_CHECKABLE else WarningKind.DA_GUARDARE


class CheckName(StrEnum):
    """I controlli, uno per colonna del frontend."""

    EXTRACTION_INTEGRITY = "extraction_integrity"
    DR_RECOMMENDATION = "dr_recommendation"
    SOURCE = "source"
    TASK_CODE = "task_code"
    MACHINE_TAG = "machine_tag"
    PROCESS_SHEET = "process_sheet"
    OPERATION_DESCRIPTION = "operation_description"
    # il cartellino operativo (DT) di un ciclo di lavaggio EJ200, contro gli RN (15-12)
    TECHNICAL_SHEET = "technical_sheet"


class TargetKind(StrEnum):
    """Su che cosa è un esito: il ciclo, una fonte, un'operazione."""

    CYCLE = "cycle"
    SOURCE = "source"
    OPERATION = "operation"


class Target(BaseModel):
    """A cosa si riferisce un esito: il ciclo, la fonte n, l'operazione n."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    kind: TargetKind
    index: int | None = None
    label: str = ""

    @classmethod
    def cycle(cls) -> Self:
        """Il ciclo intero (testata, DR)."""
        return cls(kind=TargetKind.CYCLE, label="ciclo")

    @classmethod
    def source(cls, index: int, source: Source) -> Self:
        """Una fonte della testata: etichetta `manuale / task`."""
        label = source.manual if source.task is None else f"{source.manual} / {source.task}"
        return cls(kind=TargetKind.SOURCE, index=index, label=label)

    @classmethod
    def operation(cls, index: int, operation: Operation) -> Self:
        """Un'operazione: etichetta il suo numero."""
        return cls(kind=TargetKind.OPERATION, index=index, label=operation.operation_number)


class Evidence(BaseModel):
    """La prova di un esito: documento, versione, pagina, riga, frase citata e paragrafo."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    document_key: str
    version: str | None = None
    page: int | None = None
    line: int | None = None
    quote: str = ""
    # MG191: il titolo del paragrafo della riga, se il documento ne ha
    heading: str = ""
    # MG210: il numero del passo («2.»), se il documento numera i passi del paragrafo
    step: str = ""


class Usage(BaseModel):
    """Consumi delle sessioni dell'agente. Zero per i controlli decisi dal codice."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    input_tokens: int = 0
    output_tokens: int = 0
    cache_read_tokens: int = 0
    cache_write_tokens: int = 0
    cost_usd: float = 0.0
    duration_ms: int = 0
    # Tempo del modello (API) e durata reale della sessione, avvio del processo compreso:
    # la differenza è il costo fisso dell'agente.
    api_duration_ms: int = 0
    wall_ms: int = 0
    turns: int = 0
    sessions: int = 0

    def __add__(self, other: "Usage") -> "Usage":
        return Usage(
            input_tokens=self.input_tokens + other.input_tokens,
            output_tokens=self.output_tokens + other.output_tokens,
            cache_read_tokens=self.cache_read_tokens + other.cache_read_tokens,
            cache_write_tokens=self.cache_write_tokens + other.cache_write_tokens,
            cost_usd=self.cost_usd + other.cost_usd,
            duration_ms=self.duration_ms + other.duration_ms,
            api_duration_ms=self.api_duration_ms + other.api_duration_ms,
            wall_ms=self.wall_ms + other.wall_ms,
            turns=self.turns + other.turns,
            sessions=self.sessions + other.sessions,
        )


# MG101: nel testo di un CORRETTO del modello, dopo queste parole, i dettagli della descrizione
# che il manuale non nomina (da guardare a mano)
MANUAL_CHECK = "Da guardare a mano: "
# MG209: il valore della descrizione è un conto del manuale (1,25 × 0,25 mm = 0,31 mm)
COMPUTED = "Calcolo del manuale: "
# MG232 (chiesto dall'utente, 23-12): nella colonna dei codici, cosa risponde la RDR a «Parts to be
# marked with RDR No»; dopo `MARKING_CODES` i codici e dove stanno, solo nel report
MARKING_ASKED = "La RDR chiede la marcatura: YES"
MARKING_CODES = " Codici della marcatura: "
# MG217: il valore della descrizione letto in un disegno del manuale
FROM_FIGURE = "Letto nel disegno: "
# MG257: il valore della descrizione è nel dettaglio tecnico (DT) caricato con il ciclo
IN_SHEET = "Scritto nel DT: "
# MG261: è nel data module citato dall'operazione, caricato con il ciclo
IN_MODULE = "Scritto nel data module: "
IN_BOTH = "Scritto nel DT e nel data module: "
# MG258: un codice trovato in una RN a cui rimanda quella del ciclo, con il percorso
FOLLOWED = " Rimandi seguiti: "
MODEL_NOTE = " Nota del modello: "
# MG212: con «il manuale non basta», i valori della descrizione da guardare
VALUES_TO_CHECK = " Valori da controllare: "

# MG45 (27-11 notte): il modello dice «fuori tema», ma la descrizione ha un limite o un divieto.
# Non diventa N/A: WARNING con questo testo in testa (e una seconda ricerca). MG99: la cella del
# frontend lo dice con un titolo suo.
OUT_OF_SCOPE_REFUSED = (
    "Il modello dice che il testo non tratta l'operazione, ma la descrizione ha un limite o un "
    "divieto: da guardare."
)


class CheckResult(BaseModel):
    """Un esito: controllo, oggetto, esito, motivo, spiegazione, prove e costo."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    check: CheckName
    target: Target
    verdict: Verdict
    reason: Reason
    rationale: str
    evidence: tuple[Evidence, ...] = ()
    decided_by: Literal["code", "agent"] = "code"
    usage: Usage = Field(default_factory=Usage)

    @model_validator(mode="after")
    def _coherent(self) -> Self:
        if REASON_VERDICT[self.reason] is not self.verdict:
            raise ValueError(f"Il motivo {self.reason} non appartiene all'esito {self.verdict}.")
        needs_proof = self.verdict in (Verdict.CORRETTO, Verdict.ERRATO)
        if self.decided_by == "agent" and needs_proof and not self.evidence:
            raise ValueError(
                f"Un esito {self.verdict} deciso dall'agente richiede una citazione verificata."
            )
        return self


# MG211: i due lati di un ERRATO del modello, in testa alla spiegazione
_SIDES = re.compile(r"Nel ciclo: «(?P<cycle>[^«»]+)»\. Nel manuale: «(?P<manual>[^«»]+)»\.\s*")


def _side(text: str) -> str:
    return " ".join(re.sub(r"[«»]", '"', text).split()).rstrip(" .")


def with_sides(cycle: str, manual: str, rationale: str) -> str:
    """La spiegazione con in testa cosa dice il ciclo e cosa dice il manuale; senza uno dei due
    resta com'è."""
    first, second = _side(cycle), _side(manual)
    if not first or not second:
        return rationale
    return f"Nel ciclo: «{first}». Nel manuale: «{second}». {rationale}"


def sides(rationale: str) -> tuple[str, str] | None:
    """(ciclo, manuale) scritti da `with_sides`, i primi se la spiegazione unisce più verifiche."""
    found = _SIDES.search(rationale)
    return (found["cycle"], found["manual"]) if found else None


def without_sides(rationale: str) -> str:
    """La spiegazione senza i due lati."""
    return _SIDES.sub("", rationale)


# MG211: la riga che dice solo secondo quale SD si ripara
SD_LEAD = "Il numero della SD"

# MG91: la fonte EJ200 a un carattere da un codice del catalogo («Forse intendevi …?»)
SIMILAR_LEAD = "Forse intendevi"
# Task code con la sola sezione (`70-00-00`): la cella dice «incompleto», non «non è nella
# conoscenza» (come la v1, ciclo «errori da kaizen» del 4-12).
INCOMPLETE_TASK_LEAD = "Task code incompleto:"
# MG165: il manuale citato non è ancora nella conoscenza: il task non è sbagliato, non si
# controlla (MOS e DR con M4, M5, M6 che mancano).
MANUAL_NOT_LOADED_LEAD = "Manuale non ancora caricato nella conoscenza"
# MG178: la riga NOTE con le sole fonti del ciclo: niente da confrontare, la frase resta sola.
NOTE_SOURCES_LEAD = "Nota con le fonti del ciclo"


def out_of_scope_refused(result: CheckResult) -> bool:
    """Il WARNING di MG45: il modello ha detto «fuori tema» ma la descrizione ha una regola."""
    return result.reason is Reason.EVIDENZA_NON_TROVATA and result.rationale.startswith(
        OUT_OF_SCOPE_REFUSED
    )


def similar_hint(result: CheckResult) -> bool:
    """La spiegazione contiene il suggerimento di MG91."""
    return result.reason is Reason.FONTE_ASSENTE and f". {SIMILAR_LEAD} " in result.rationale


def incomplete_task_only(result: CheckResult) -> bool:
    """MG129: il task code ha solo la sezione e non manca altro. È un errore della stampa (la
    v2 lo vede da sola), non un documento che manca."""
    return (
        result.reason is Reason.FONTE_ASSENTE
        and result.rationale.startswith(INCOMPLETE_TASK_LEAD)
        and "non trovati" not in result.rationale
        and MANUAL_NOT_LOADED_LEAD not in result.rationale
    )


def shown_kind(result: CheckResult) -> WarningKind | None:
    """Il tipo di WARNING come lo vede chi legge (frontend, report, conteggi, `prova-ej200`):
    il fuori tema non accettato (MG99), il codice simile (MG91) e il task con la sola sezione
    (MG129) hanno un motivo «non controllabile», ma sono un dubbio da guardare."""
    kind = warning_kind(result.reason)
    if kind is WarningKind.NON_CONTROLLABILE and (
        out_of_scope_refused(result) or similar_hint(result) or incomplete_task_only(result)
    ):
        return WarningKind.DA_GUARDARE
    return kind
