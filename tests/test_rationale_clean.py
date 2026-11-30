"""La spiegazione del modello va al frontend: niente pezzi della chiamata allo strumento né
percorsi interi (con la cartella dell'utente). Prova dal frontend del 30-11, operazione 005."""

from cycle_validation.agent.prompt import (
    Judgement,
    LanguagesJudgement,
    OperationJudgement,
    clean_rationale,
)

LEAKED = (
    "Il testo conferma l'applicazione del lubrificante; nessuna delle due lingue contiene "
    'un\'affermazione incompatibile con il testo.</rationale> <parameter name="citations">'
    '[{"file": "C:\\\\Users\\\\utente\\\\AppData\\\\Local\\\\Temp\\\\cycle-validation\\\\knowledge'
    '\\\\civil\\\\v1\\\\documents\\\\MANUAL_M1_ch1.md", "line": 1708, '
    '"quote": "B. Apply lubricant to the blade."}]'
)


def test_leaked_markup_is_cut_and_citations_recovered() -> None:
    judgement = OperationJudgement.model_validate(
        {"judgement": "non_verificabile", "rationale": LEAKED, "citations": []}
    )
    assert judgement.judgement is Judgement.NON_VERIFICABILE
    assert judgement.rationale.endswith("incompatibile con il testo.")
    assert "<" not in judgement.rationale and "Users" not in judgement.rationale
    assert len(judgement.citations) == 1
    assert judgement.citations[0].line == 1708
    assert judgement.citations[0].file.endswith("MANUAL_M1_ch1.md")


def test_given_citations_are_kept() -> None:
    judgement = OperationJudgement.model_validate(
        {
            "judgement": "coerente",
            "rationale": LEAKED,
            "citations": [{"file": "a.md", "line": 3, "quote": "testo citato qui"}],
        }
    )
    assert [c.file for c in judgement.citations] == ["a.md"]


def test_full_paths_become_file_names() -> None:
    text = "Vedi C:\\Users\\utente\\docs\\MANUAL_M2.md riga 4 e /tmp/kb/v1/documents/SPM_M1.md."
    assert clean_rationale(text) == "Vedi MANUAL_M2.md riga 4 e SPM_M1.md."


def test_ordinary_text_is_untouched() -> None:
    text = "P/N 1234/56, limiti 10-20 MICRON, TP/PL/AA: «non superare»."
    assert clean_rationale(text) == text


def test_languages_judgement_is_cleaned_too() -> None:
    judgement = LanguagesJudgement.model_validate(
        {"languages": "uguali", "rationale": "Stesse istruzioni.</rationale><parameter x>"}
    )
    assert judgement.rationale == "Stesse istruzioni."


def test_empty_after_cut_still_valid() -> None:
    assert clean_rationale("</rationale> resto") == "Nessuna spiegazione."
