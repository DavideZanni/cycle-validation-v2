"""I messaggi corti per il frontend (prova dal frontend del 30-11: celle troppo lunghe)."""

import pytest

from cycle_validation.checks.base import make_result
from cycle_validation.domain.check import (
    MANUAL_CHECK,
    CheckName,
    CheckResult,
    Evidence,
    Reason,
    Target,
)
from cycle_validation.domain.cycle import Operation
from cycle_validation.report.legacy_payload import feedback_text
from cycle_validation.report.messages import HEADLINES, message, shorten

TARGET = Target.operation(0, Operation(operation_number="040", operation_description="x"))


def _result(
    reason: Reason, why: str, check: CheckName = CheckName.OPERATION_DESCRIPTION
) -> CheckResult:
    evidence: list[Evidence] = []
    agent = reason in (
        Reason.CONTRADDIZIONE,
        Reason.EVIDENZA_NON_TROVATA,
        Reason.FUORI_TEMA,
        Reason.CITAZIONE_NON_VERIFICATA,
    )
    if reason is Reason.CONTRADDIZIONE:
        evidence = [Evidence(document_key="SPM_M1_ch1", line=120, quote="Do not exceed 4X.")]
    return make_result(
        check, TARGET, reason, why, evidence=evidence, decided_by="agent" if agent else "code"
    )


def test_every_reason_with_text_has_a_headline() -> None:
    plain = {Reason.VERIFICATO, Reason.CAMPO_ASSENTE, Reason.BLOCCATO_A_MONTE}
    assert set(Reason) - plain <= set(HEADLINES)


def test_languages_error_is_short_and_keeps_the_numbers() -> None:
    result = _result(
        Reason.INCOERENZA_LINGUE,
        "Italiano e inglese con numeri diversi (italiano → inglese: 38 → 58): una delle due è "
        "sbagliata.",
    )
    # MG195: una frase sola, senza il titolo «non dicono la stessa cosa» davanti
    assert feedback_text(result) == (
        "Error found: Italiano e inglese con numeri diversi (italiano → inglese: 38 → 58): una "
        "delle due è sbagliata."
    )


def test_fixed_na_rules_say_it_once() -> None:
    """MG195: le N/A del codice senza «il manuale non tratta questa operazione» davanti."""
    result = make_result(
        CheckName.OPERATION_DESCRIPTION,
        TARGET,
        Reason.FUORI_TEMA,
        "Niente da confrontare: prelievo e identificazione del pezzo, senza limiti né task "
        "citati; non è nei manuali.",
    )
    assert feedback_text(result) == (
        "N/A - Prelievo e identificazione del pezzo, senza limiti né task citati; non è nei "
        "manuali."
    )


def test_sheet_not_in_the_data_is_one_sentence() -> None:
    result = _result(
        Reason.FONTE_ASSENTE,
        "Scheda AB 12 non presente nei dati delle schede di processo: controllo non possibile.",
        CheckName.PROCESS_SHEET,
    )
    assert feedback_text(result) == (
        "Warning: [non controllabile] Scheda AB 12 non presente nei dati delle schede di "
        "processo: controllo non possibile."
    )


def test_not_enough_without_the_description_said_again() -> None:
    """MG195: «La descrizione … è stata confrontata» non dice niente: resta il titolo."""
    said_again = _result(
        Reason.EVIDENZA_NON_TROVATA,
        "La descrizione (mascherare le aree) è stata confrontata con il task.",
    )
    assert message(said_again) == "Il manuale non basta per decidere: controllare a mano."
    useful = _result(
        Reason.EVIDENZA_NON_TROVATA, "Il testo riguarda l'applicazione di un lubrificante."
    )
    assert message(useful).endswith("Il testo riguarda l'applicazione di un lubrificante.")


def test_ok_note_stays_only_with_numbers_or_limits() -> None:
    """MG195 (scelta dell'utente, 21-12): «X non nominato» non va nella cella OK."""
    words = _result(
        Reason.VERIFICATO, f"Coerente. {MANUAL_CHECK}Dovetail e riporto non nominati nel testo."
    )
    numbers = _result(
        Reason.VERIFICATO, f"Coerente. {MANUAL_CHECK}Limite spessore 25 micron sul provino."
    )
    assert "Da guardare" not in feedback_text(words)
    assert feedback_text(numbers).endswith(
        "Da guardare a mano: Limite spessore 25 micron sul provino."
    )


def test_contradiction_shows_the_manual_line() -> None:
    result = _result(Reason.CONTRADDIZIONE, "Il ciclo dice 5X. Il manuale dice al massimo 4X.")
    assert message(result) == (
        "Il manuale dice altro. Il ciclo dice 5X. Manuale SPM_M1_ch1, riga 120: «Do not exceed 4X.»"
    )


def test_long_model_text_becomes_one_useful_sentence() -> None:
    long_text = (
        "Ho confrontato separatamente la parte italiana e quella inglese con il task indicato. "
        "Il testo tratta l'applicazione del lubrificante su pale, non la mascheratura delle aree "
        "da non verniciare. Non c'è un'affermazione incompatibile, ma nemmeno una che la sostenga."
    )
    text = message(_result(Reason.EVIDENZA_NON_TROVATA, long_text))
    first = HEADLINES[Reason.EVIDENZA_NON_TROVATA]
    assert text.startswith(first + " ")
    second = text[len(first) + 1 :]
    assert second.startswith("Il testo tratta l'applicazione del lubrificante")
    assert len(second) <= 221


def test_out_of_scope_drops_the_repeated_lead() -> None:
    result = _result(
        Reason.FUORI_TEMA, "Niente da confrontare: la descrizione è una presa in carico. Altro."
    )
    assert message(result) == (
        f"{HEADLINES[Reason.FUORI_TEMA]} La descrizione è una presa in carico."
    )


def test_machines_off_on_the_pc_is_one_short_line() -> None:
    result = _result(
        Reason.CONTROLLO_SPENTO,
        "Controllo non eseguito: Registro delle macchine attive non collegato "
        "(MACHINES_SOURCE=nessuna, solo per le prove in locale): stato non verificabile",
        CheckName.MACHINE_TAG,
    )
    assert feedback_text(result) == "N/A - Macchine attive non disponibili qui."


def test_machines_unreachable_says_which_source() -> None:
    """9-12: con Redshift non raggiungibile ogni targa diceva solo «errore tecnico»."""
    result = _result(
        Reason.ERRORE_TECNICO,
        "Controllo non eseguito: Redshift non raggiungibile (OperationalError)",
        CheckName.MACHINE_TAG,
    )
    assert message(result) == (
        "Elenco delle macchine attive non raggiungibile (Redshift): riprovare più tardi."
    )


def test_missing_sheet_message() -> None:
    result = _result(
        Reason.SCHEDA_FORSE_MANCANTE,
        "Scheda mancante: operazione di processo speciale («LUBRIFICANTE SECCO») senza scheda "
        "di processo.",
        CheckName.PROCESS_SHEET,
    )
    assert feedback_text(result) == (
        "Warning: [da guardare] Manca la scheda di processo. "
        "Operazione di processo speciale («LUBRIFICANTE SECCO») senza scheda di processo."
    )


def test_unstable_says_how_many_checks_agreed_and_the_difference() -> None:
    result = _result(
        Reason.GIUDIZIO_INSTABILE,
        "Giudizio non stabile: contraddizione ritrovata in 2 verifiche su 3, da controllare a "
        "mano. Verifica 1: CONTRADDIZIONE. Lungo testo. Verifica 2: VERIFICATO. Altro testo.",
    )
    assert message(result) == (
        "Verifiche in disaccordo: controllare a mano. Contraddizione ritrovata in 2 verifiche su "
        "3: Lungo testo."
    )


def test_technical_error_has_no_technical_detail() -> None:
    result = _result(Reason.ERRORE_TECNICO, "Controllo non eseguito: ReadTimeoutError(host=…)")
    assert message(result) == "Controllo non riuscito per un errore tecnico: riprovare."


def test_shorten_cuts_at_a_word() -> None:
    assert shorten("uno due tre quattro", 9) == "uno due…"
    assert shorten("corto", 20) == "corto"


def test_the_reason_is_one_short_sentence_never_cut_in_the_middle() -> None:
    """Scelte dell'utente: il frontend mette lo stesso testo nella cella e nella finestra che si
    apre passando sopra, quindi niente frasi tagliate con «…» (30-11); e testi corti, una
    frase sola, perché tutto insieme riempiva lo schermo (3-12)."""
    from cycle_validation.report.messages import DETAIL_MAX, QUOTE_MAX, fit

    assert DETAIL_MAX == 120 and QUOTE_MAX == 80
    # una frase sola: la seconda si toglie anche se ci starebbe
    assert fit("Prima frase corta. Seconda frase corta.") == "Prima frase corta."
    short = "Una frase sola che sta nel limite."
    assert fit(short) == short
    # una frase più lunga di DETAIL_MAX si ferma all'ultima virgola e finisce con il punto
    long_first = (
        "Il testo del task descrive l'applicazione di un lubrificante secco a film, polimerizzato "
        "a caldo, con grafite in legante inorganico, e il subtask richiede di applicarlo sulle "
        "superfici di pressione del dovetail."
    )
    assert len(long_first) > DETAIL_MAX
    cut = fit(f"{long_first} Seconda frase.")
    assert cut.endswith(".") and "…" not in cut and len(cut) <= DETAIL_MAX
    assert long_first.startswith(cut[:-1])
    huge = ", ".join(["parola " * 12] * 8)
    assert fit(huge).endswith("parola.") and "…" not in fit(huge)
    assert len(fit(huge)) <= DETAIL_MAX


def test_the_operation_description_is_cut_near_150_characters() -> None:
    """Scelta dell'utente (3-12): nel frontend la descrizione della stampa si ferma a circa 150
    caratteri, a una fine di frase, al cambio di lingua (« / ») o a fine parola, con « …»; il
    controllo legge sempre il testo intero."""
    from cycle_validation.report.messages import DESCRIPTION_MAX, short_description

    assert DESCRIPTION_MAX == 150
    corta = "LAVAGGIO DEL COMPONENTE SECONDO SCHEDA PROCESSO. / WASH THE PART."
    assert short_description(corta) == corta
    assert short_description(None) is None
    italiano = "CONTROLLO VISIVO DELLA SUPERFICIE DI TENUTA PER GRAFFI E AMMACCATURE, " * 2
    lunga = f"{italiano.strip()} / VISUAL CHECK OF THE SEALING SURFACE FOR SCRATCHES AND DENTS."
    assert len(italiano.strip()) <= DESCRIPTION_MAX < len(lunga)
    assert short_description(lunga) == f"{italiano.strip().rstrip(',')} …"
    frasi = "PULIRE IL PEZZO CON SOLVENTE APPROVATO. " * 6
    tagliata = short_description(frasi)
    assert tagliata is not None
    assert tagliata.endswith("APPROVATO. …") and len(tagliata) <= DESCRIPTION_MAX + 2
    parole = "PAROLA " * 40
    a_parola = short_description(parole)
    assert a_parola is not None
    assert a_parola.endswith("PAROLA …") and len(a_parola) <= DESCRIPTION_MAX + 2


def test_a_refused_out_of_scope_says_why_it_is_a_warning() -> None:
    """MG99: quando MG45 non accetta il «fuori tema» del modello, la cella non dice «il
    manuale non basta» ma che il manuale non tratta l'operazione e c'è un divieto; ed è un
    dubbio da guardare, non un manuale che manca."""
    from cycle_validation.domain.check import OUT_OF_SCOPE_REFUSED

    result = _result(
        Reason.EVIDENZA_NON_TROVATA,
        f"{OUT_OF_SCOPE_REFUSED} Il testo parla della verniciatura, non della movimentazione.",
    )
    assert feedback_text(result) == (
        "Warning: [da guardare] Il manuale non tratta questa operazione, ma la descrizione ha un "
        "divieto o un limite: da guardare. Il testo parla della verniciatura, non della "
        "movimentazione."
    )
    plain = _result(Reason.EVIDENZA_NON_TROVATA, "Il testo non basta per il raggio.")
    assert feedback_text(plain).startswith(
        "Warning: [non controllabile] Il manuale non basta per decidere"
    )


def test_italian_only_keeps_the_italian_part() -> None:
    """MG93 (variante `solo_italiano`): la descrizione senza l'inglese, come nei cicli EJ200."""
    from cycle_validation.checks.languages import italian_only
    from cycle_validation.domain.cycle import Cycle
    from cycle_validation.pipeline import _italian_only

    assert italian_only("RACCORDARE IL BORDO / BLEND THE EDGE") == "RACCORDARE IL BORDO"
    assert italian_only("SOLO TESTO") == "SOLO TESTO"
    split = "PULIRE LA PALA / NOTA: CON CURA / CLEAN THE BLADE / NOTE: WITH CARE"
    assert italian_only(split) == "PULIRE LA PALA NOTA: CON CURA"
    cycle = Cycle(operations=[Operation(operation_number="010", operation_description="UNO / ONE")])
    assert _italian_only(cycle).operations[0].operation_description == "UNO"


def test_an_incomplete_task_code_is_not_called_missing_knowledge() -> None:
    why = "Task code incompleto: c'è solo la sezione 70-99-00, manca il numero del task."
    text = message(_result(Reason.FONTE_ASSENTE, why, CheckName.TASK_CODE))
    assert text == why


def test_the_whole_text_when_the_frontend_cuts_the_cell(monkeypatch: pytest.MonkeyPatch) -> None:
    """MG179 (11-12, QA 060): «… né i…» tagliato nella cella e nella finestra. Con
    `CV_TESTO_CELLE=intero` (il frontend taglia la cella da solo) la v2 manda tutto; senza,
    i testi restano corti."""
    why = (
        "Ho confrontato la descrizione con il manuale. Il testo non descrive però un'ispezione "
        "visiva con lente 10X per verificare la rimozione dei difetti di OP.10 né i requisiti "
        "del dettaglio tecnico richiamati dalla descrizione. Il resto è coerente."
    )
    result = _result(Reason.EVIDENZA_NON_TROVATA, why)
    short = feedback_text(result)
    assert "né i…" in short or "requisiti" not in short
    monkeypatch.setenv("CV_TESTO_CELLE", "intero")
    whole = feedback_text(result)
    assert "né i requisiti del dettaglio tecnico richiamati dalla descrizione." in whole
    assert "Il resto è coerente." in whole and "Ho confrontato" not in whole
    assert whole.startswith("Warning: [non controllabile] Il manuale non basta")


# --- MG199: le celle viste in QA il 22-12 -------------------------------------------------


def test_the_contradiction_says_the_difference_not_the_description() -> None:
    """020 di un ciclo EJ200: la cella si fermava dentro la parentesi, prima della differenza."""
    why = (
        "La lavorazione (raccordatura completa del difetto, rimozione della minima quantità di "
        "materiale di base) è quella del manuale, ma il ciclo chiede un raggio di 2 mm e il "
        "manuale ne chiede uno di 6 mm."
    )
    text = message(_result(Reason.CONTRADDIZIONE, why))
    assert "raggio di 2 mm" in text and "uno di 6 mm" in text
    assert text.count("(") == text.count(")")
    # la differenza in una frase dopo la prima
    later = message(
        _result(Reason.CONTRADDIZIONE, "Il punto è nel manuale. Il manuale invece vieta la fiamma.")
    )
    assert "Il manuale invece vieta la fiamma." in later


def test_a_cut_never_leaves_an_open_parenthesis() -> None:
    from cycle_validation.report.messages import DETAIL_MAX, fit

    text = (
        "La descrizione è un'operazione di identificazione del particolare e di pianificazione "
        "(ordine di esecuzione dei cicli, da fare prima, e di quelli che restano dopo)."
    )
    assert len(text) > DETAIL_MAX
    cut = fit(text)
    assert cut.count("(") == cut.count(")") and cut.endswith(".")


def test_an_uncertain_document_says_why() -> None:
    """«Il documento X è disponibile.» da solo non diceva qual era il dubbio."""
    text = message(
        _result(
            Reason.DATO_INCERTO,
            "Il documento EF-200-1 è disponibile. Dato incerto nell'indice: stesso codice e "
            "issue in due documenti con testo diverso (tenuto il primo).",
            CheckName.SOURCE,
        )
    )
    assert text.endswith(
        "Il documento EF-200-1 è disponibile, ma: stesso codice e issue in due documenti con "
        "testo diverso (tenuto il primo)."
    )


@pytest.mark.parametrize(
    ("note", "shown"),
    [
        ("Limiti delle Tabelle 1-3 non citati nella descrizione; RI senza valori numerici.", ""),
        ("Il testo non nomina il tipo di acido né la limitazione alla sola zona locale.", ""),
        ("Limitazione alle aree A1-A2, mappatura OP 10 (non presenti nel testo).", ""),
        (
            "Riferimento «DT» non nominato; profondità massima 0,31 mm non scritta.",
            "profondità massima 0,31 mm non scritta.",
        ),
        ("Metodo a penna; altezza 0,75-6,5 mm; profondità 0,15 mm", None),
    ],
)
def test_the_note_of_an_ok_keeps_only_numbers_and_limits(note: str, shown: str | None) -> None:
    text = feedback_text(_result(Reason.VERIFICATO, f"Coerente. {MANUAL_CHECK}{note}"))
    if shown is None:
        shown = "altezza 0,75-6,5 mm; profondità 0,15 mm."
    assert text == "No errors found." + (f" {MANUAL_CHECK}{shown}" if shown else "")


def test_the_first_row_that_presents_an_ej200_cycle_has_no_note() -> None:
    """005 «riparazione secondo RI …»: solo dove si è trovato; le altre tengono la nota."""
    from cycle_validation.domain.cycle import Cycle
    from cycle_validation.report.legacy_payload import _introduces_the_cycle

    intro = Operation(operation_number="005", operation_description="Riparazione secondo RI X.")
    work = Operation(operation_number="020", operation_description="Raccordare.", machine_tag="A/1")
    cycle = Cycle(engine_model="EJ200", operations=[intro, work])
    assert _introduces_the_cycle(cycle, 0) and not _introduces_the_cycle(cycle, 1)
    assert not _introduces_the_cycle(Cycle(engine_model="EJ200", operations=[work, intro]), 0)
    result = _result(Reason.VERIFICATO, f"Coerente. {MANUAL_CHECK}diametro massimo 8 mm.")
    assert "8 mm" in feedback_text(result)
    assert feedback_text(result, with_note=False) == "No errors found."


def test_picking_the_part_is_not_a_coating() -> None:
    """010 «prelievo e identificazione … mappatura … rivestimento»: non applica niente."""
    from cycle_validation.checks.operation import is_identification
    from cycle_validation.checks.process_sheet import special_process

    text = (
        "PRELIEVO E IDENTIFICAZIONE DEL PARTICOLARE. ESEGUIRE MAPPATURA DELLE ZONE SENZA "
        "RIVESTIMENTO."
    )
    assert special_process(text) is None
    assert special_process("APPLICARE IL RIVESTIMENTO SULLE ZONE RIPARATE.") is not None
    alone = "IDENTIFICAZIONE DEL PARTICOLARE NOTA BENE, ESEGUIRE PRIMA IL PRESENTE OL."
    assert is_identification(Operation(operation_number="010", operation_description=alone))
    other = "RACCORDARE E ANNOTARE L'IDENTIFICAZIONE DEL PARTICOLARE."
    assert not is_identification(Operation(operation_number="020", operation_description=other))


# --- MG200: i cicli EJ200 rifatti in QA con le stampe a fianco (22-12) ----------------------


def test_subfolders_are_not_a_limit() -> None:
    """010 «prelievo e identificazione … creare delle SOTTO CARTELLE»: «sotto» sembrava un
    limite e la riga andava al modello."""
    from cycle_validation.checks.languages import limit_direction
    from cycle_validation.checks.operation import is_identification

    text = (
        "PRELIEVO E IDENTIFICAZIONE DEL PARTICOLARE: ESEGUIRE MAPPATURA DELLE ZONE DA RIPARARE. "
        "NELLA CARTELLA PRINCIPALE, CREARE DELLE SOTTO CARTELLE DIFFERENZIANDOLE PER TIPOLOGIA. "
        "-SE NECESSARIO SOLO RITOCCO DEL RIVESTIMENTO PROTETTIVO, ANNULLARE LE OPERAZIONI 18-20. "
        "-SE VIENE ESEGUITA SOLO LA RACCORDATURA, ANNULLARE L'OPERAZIONE 18."
    )
    assert is_identification(Operation(operation_number="010", operation_description=text))
    assert limit_direction("SOTTO I 5 MM", "it") == "giù"


def test_what_the_document_is_does_not_say_what_is_missing() -> None:
    why = "Il documento EJ-100R-01 è un rapporto di deviazione (RDR) per graffi in tre fori."
    text = message(_result(Reason.EVIDENZA_NON_TROVATA, why))
    assert text == HEADLINES[Reason.EVIDENZA_NON_TROVATA]


def test_not_enough_points_to_the_codes_of_another_document() -> None:
    from cycle_validation.report.legacy_payload import _limits_in_other_codes

    operation = _result(Reason.EVIDENZA_NON_TROVATA, "Il manuale non parla della marcatura.")
    elsewhere = _result(Reason.CODICE_IN_ALTRO_DOCUMENTO, "Nel catalogo: …", CheckName.TASK_CODE)
    here = _result(Reason.VERIFICATO, "Tutti.", CheckName.TASK_CODE)
    assert _limits_in_other_codes(operation, elsewhere)
    assert not _limits_in_other_codes(operation, here)
    assert not _limits_in_other_codes(operation, None)


def test_the_empty_line_of_the_print_is_not_shown() -> None:
    from cycle_validation.report.messages import short_description

    assert short_description(". ATTENZIONE PER LE AREE.") == "ATTENZIONE PER LE AREE."
    assert short_description("COLLAUDO. FINALE.") == "COLLAUDO. FINALE."


def test_an_error_never_shows_only_what_agrees() -> None:
    """MG209 (D1 020 e 022, QA del 22-12): la cella diceva cosa torna, non cosa non torna."""
    text = message(
        _result(
            Reason.CONTRADDIZIONE,
            "La lavorazione e i riferimenti alle Tabelle 1 e 2 corrispondono al testo. Il ciclo "
            "rimanda alla figura 5, il manuale alla figura 4.",
        )
    )
    assert "figura 5, il manuale alla figura 4" in text and "corrispondono" not in text
    only_agrees = message(_result(Reason.CONTRADDIZIONE, "Le tabelle corrispondono al testo."))
    assert "corrispondono" not in only_agrees and "Do not exceed" in only_agrees
    both = (
        "Per la geometria tipica dopo la raccordatura la descrizione dell'operazione rimanda alla "
        "figura 5 del documento, mentre il documento indica per la geometria tipica la figura 4."
    )
    assert "figura 5" in message(_result(Reason.CONTRADDIZIONE, both))


def test_the_short_warnings_say_what_to_do() -> None:
    """MG210 (scelta dell'utente, 22-12): una frase sola, il testo intero resta nel report."""
    tag = _result(
        Reason.FONTE_ASSENTE,
        "La macchina ZZ/1 è attiva ma non è presente nei dati delle targhe.",
        CheckName.MACHINE_TAG,
    )
    assert message(tag) == (
        "Macchina attiva, ma non è nei dati delle targhe: controlla che sia giusta per questa "
        "operazione."
    )
    lead = "Il documento X-1 è disponibile. Dato incerto nell'indice: "
    misread = "un valore letto non si ritrova nel testo della fonte."
    doubt = _result(Reason.DATO_INCERTO, lead + misread, CheckName.SOURCE)
    assert message(doubt) == (
        "Un numero di questo documento può essere letto male: controllalo sul PDF."
    )
    # un altro motivo resta con il suo testo
    other = _result(Reason.DATO_INCERTO, lead + "decisione mancante.", CheckName.SOURCE)
    assert "decisione mancante" in message(other)


def test_the_codes_elsewhere_give_one_example() -> None:
    text = (
        "Nel catalogo: AA-1 in RDR X-02 pag. 3, RDR X-03 e altre 4; BB-2 in RDR X-02 (non in X-09)."
    )
    both = _result(Reason.CODICE_IN_ALTRO_DOCUMENTO, text, CheckName.TASK_CODE)
    assert message(both) == (
        "I codici esistono, ma non in X-09 (per esempio in RDR X-02 pag. 3). Controlla che siano "
        "giusti."
    )
    # se altri codici dell'operazione sono a posto, si dice quali non lo sono
    some = both.model_copy(update={"evidence": (Evidence(document_key="X-09", page=1),)})
    assert message(some).startswith("AA-1 e BB-2: esistono, ma non in X-09")
