"""I messaggi corti per il frontend (prova dal frontend del 30-11: celle troppo lunghe)."""

from cycle_validation.checks.base import make_result
from cycle_validation.domain.check import CheckName, CheckResult, Evidence, Reason, Target
from cycle_validation.domain.cycle import Operation
from cycle_validation.report.legacy_payload import feedback_text
from cycle_validation.report.messages import HEADLINES, description_lines, message, shorten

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
        "La descrizione italiana e quella inglese non dicono gli stessi numeri (italiano → "
        "inglese: 38 → 58): una delle due è sbagliata.",
    )
    text = feedback_text(result)
    assert text.startswith("Error found: Italiano e inglese non dicono la stessa cosa.\n")
    assert "38 → 58" in text


def test_contradiction_shows_the_manual_line() -> None:
    result = _result(Reason.CONTRADDIZIONE, "Il ciclo dice 5X. Il manuale dice al massimo 4X.")
    assert message(result) == (
        "Il manuale dice altro.\nIl ciclo dice 5X.\nManuale SPM_M1_ch1, riga 120: «Do not exceed 4X.»"
    )


def test_long_model_text_becomes_one_useful_sentence() -> None:
    long_text = (
        "Ho confrontato separatamente la parte italiana e quella inglese con il task indicato. "
        "Il testo tratta l'applicazione del lubrificante su pale, non la mascheratura delle aree "
        "da non verniciare. Non c'è un'affermazione incompatibile, ma nemmeno una che la sostenga."
    )
    text = message(_result(Reason.EVIDENZA_NON_TROVATA, long_text))
    first, second = text.split("\n")
    assert first == HEADLINES[Reason.EVIDENZA_NON_TROVATA]
    assert second.startswith("Il testo tratta l'applicazione del lubrificante")
    assert len(second) <= 221


def test_out_of_scope_drops_the_repeated_lead() -> None:
    result = _result(
        Reason.FUORI_TEMA, "Niente da confrontare: la descrizione è una presa in carico. Altro."
    )
    assert message(result).split("\n")[1] == "La descrizione è una presa in carico."


def test_machines_off_on_the_pc_is_one_short_line() -> None:
    result = _result(
        Reason.CONTROLLO_SPENTO,
        "Controllo non eseguito: Registro delle macchine attive non collegato "
        "(MACHINES_SOURCE=nessuna, solo per le prove in locale): stato non verificabile",
        CheckName.MACHINE_TAG,
    )
    assert feedback_text(result) == "N/A - Macchine attive non disponibili qui."


def test_missing_sheet_message() -> None:
    result = _result(
        Reason.SCHEDA_FORSE_MANCANTE,
        "Scheda mancante: operazione di processo speciale («LUBRIFICANTE SECCO») senza scheda "
        "di processo.",
        CheckName.PROCESS_SHEET,
    )
    assert feedback_text(result) == (
        "Warning: [da guardare] Manca la scheda di processo.\n"
        "Operazione di processo speciale («LUBRIFICANTE SECCO») senza scheda di processo."
    )


def test_unstable_keeps_only_how_many_checks_agreed() -> None:
    result = _result(
        Reason.GIUDIZIO_INSTABILE,
        "Giudizio non stabile: contraddizione ritrovata in 2 verifiche su 3, da controllare a "
        "mano. Verifica 1: CONTRADDIZIONE. Lungo testo. Verifica 2: VERIFICATO. Altro testo.",
    )
    assert message(result) == (
        "Verifiche in disaccordo: controllare a mano.\n"
        "Contraddizione ritrovata in 2 verifiche su 3, da controllare a mano."
    )


def test_technical_error_has_no_technical_detail() -> None:
    result = _result(Reason.ERRORE_TECNICO, "Controllo non eseguito: ReadTimeoutError(host=…)")
    assert message(result) == "Controllo non riuscito per un errore tecnico: riprovare."


def test_shorten_cuts_at_a_word() -> None:
    assert shorten("uno due tre quattro", 9) == "uno due…"
    assert shorten("corto", 20) == "corto"


def test_the_description_has_one_line_per_language() -> None:
    """Miglioria A (30-11): italiano e inglese su due righe nella cella del frontend."""
    assert description_lines("PULIRE LA PALA. / CLEAN THE BLADE.") == (
        "PULIRE LA PALA.\nCLEAN THE BLADE."
    )
    assert description_lines("SOLO ITALIANO") == "SOLO ITALIANO"
    assert description_lines("") == ""
