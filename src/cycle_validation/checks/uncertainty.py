"""Voci che l'indice della conoscenza segnala come incerte (`uncertainty.json`).

Tre tipi di motivo:

- **dubbio vero** sul valore (un valore letto che non si ritrova nel testo della fonte,
  decisione DR mancante, copie con testo diverso): il controllo che lo usa diventa un
  WARNING `DATO_INCERTO`;
- **incompleto** (record letto solo in parte, pagine non lette, «da rivedere» senza motivo,
  valore senza una seconda prova): solo una nota. L'etichetta esce anche su documenti buoni
  (deciso dall'utente l'8-12), quindi non pesa sull'esito; ma da quel dato non nasce un
  ERRATO che potrebbe essere falso;
- **particolarità** (valori alternativi, doppioni con valori diversi, manuale collegato in
  dubbio): solo una nota; i doppioni con valori diversi non danno nemmeno un ERRATO.

I codici dell'ingestion attuale (tabella di Copilot dell'8-12, prompt E) sono in inglese; quelli
in italiano sono dell'indice di prima e restano validi. Un motivo che questo codice non conosce
vale come dubbio vero: meglio un warning in più che un esito pieno su un dato di cui non sappiamo
dire nulla.
"""

from collections.abc import Sequence

_LABELS = {
    # Ingestion attuale.
    "fidelity_check_failed": "un valore letto non si ritrova nel testo della fonte",
    "edition_mismatch": "edizione scritta nel documento diversa da quella del nome del file",
    "decision_missing": "decisione della riga DR mancante o letta solo dal modello",
    "decision_blocks_inconsistent": "pagine «Decision» non contigue o conteggi che non tornano",
    "no_decision_section": "sezione «Decision» non trovata",
    "anchors_not_found": "testo della decisione non ritagliato dalla pagina",
    "catalog_duplicate_differs": "stesso codice e issue in due documenti con testo diverso "
    "(tenuto il primo)",
    "independent_proof_missing": "valore letto dal modello senza una seconda prova",
    "pages_failed": "alcune pagine non lette",
    "needs_review": "record da rivedere (motivo non indicato)",
    "blocked": "record segnato come bloccato",
    "tm_duplicate_function_differs": "targa presente due volte con funzioni diverse "
    "(tenuta la prima)",
    "sp_duplicate_differs": "scheda presente due volte con dati diversi (tenuta la prima)",
    # Indice di prima.
    "valori_alternativi": "valori alternativi tra più righe con lo stesso codice",
    "da_record_parziale": "dato da un record letto solo in parte",
    "edizione_precedente_per_blocco": "edizione precedente (la più recente è bloccata)",
    "manuale_parziale": "manuale collegato disponibile solo in parte",
    "manuale_indicato_contraddetto": "manuale indicato dalla fonte contraddetto dai task",
    "manuale_indicato_non_pubblicato": "manuale indicato dalla fonte non pubblicato",
    "manuale_indicato_assente": "manuale indicato dalla fonte assente dall'indice",
    "task_non_nel_manuale_indicato": "task non trovati nel manuale indicato dalla fonte",
    "copie_diverse_per_contenuto": "copie con contenuto diverso per lo stesso codice e issue",
    "copie_diverse_per_tipo": "copie con tipo diverso (tenuta quella con il tipo confermato)",
    "copie_diverse_per_pubblicazione": "copie con stato diverso (tenuta quella pubblicata)",
    "copie_diverse_per_completezza": "copie con completezza diversa (tenuta quella completa)",
}

# Incompleto: solo una nota, ma niente ERRATO da quel dato.
INCOMPLETE = frozenset(
    {
        "da_record_parziale",
        "independent_proof_missing",
        "pages_failed",
        "needs_review",
        "blocked",
    }
)

# Doppioni con valori diversi: solo una nota, ma niente ERRATO da quel dato.
DUPLICATES = frozenset({"tm_duplicate_function_differs", "sp_duplicate_differs"})

# Motivi che non mettono in dubbio presenza e valore del dato verificato.
NOTE_ONLY = (
    frozenset(
        {
            "valori_alternativi",
            "manuale_parziale",
            "manuale_indicato_contraddetto",
            "manuale_indicato_non_pubblicato",
            "manuale_indicato_assente",
            "task_non_nel_manuale_indicato",
            "copie_diverse_per_tipo",
            "copie_diverse_per_pubblicazione",
            "copie_diverse_per_completezza",
        }
    )
    | INCOMPLETE
    | DUPLICATES
)


def is_doubtful(reasons: Sequence[str]) -> bool:
    """Vero se almeno un motivo mette in dubbio il dato stesso."""
    return any(reason not in NOTE_ONLY for reason in reasons)


def trusted_for_errors(reasons: Sequence[str]) -> bool:
    """Vero se il dato basta per dare un Error: non in dubbio, non incompleto e non da un
    doppione con valori diversi (non dà Warning, ma nemmeno un Error che potrebbe essere
    falso)."""
    return not is_doubtful(reasons) and not any(
        reason in INCOMPLETE or reason in DUPLICATES for reason in reasons
    )


def describe(reasons: Sequence[str]) -> str:
    """Nota da aggiungere alla motivazione; vuota se la voce è certa."""
    if not reasons:
        return ""
    labels = ", ".join(_LABELS.get(reason, reason) for reason in reasons)
    lead = "Dato incerto nell'indice" if is_doubtful(reasons) else "Nota dell'indice"
    return f" {lead}: {labels}."


PARTIAL_NOTE = " Nell'indice il documento è segnato come incompleto: non pesa sull'esito."


def document_note(partial: bool, reasons: Sequence[str]) -> str:
    """Nota sul documento usato: incompleto (solo una nota) e motivi di `uncertainty.json`."""
    return (PARTIAL_NOTE if partial else "") + describe(reasons)
