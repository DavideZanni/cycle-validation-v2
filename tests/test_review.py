"""Il comando `risposte`: i testi delle risposte raccolti per colonna, senza codici (21-12)."""

import json
from pathlib import Path

from typer.testing import CliRunner

from cycle_validation import cli
from cycle_validation.report.review import (
    load_cells,
    repeated_sentences,
    review_lines,
    template,
)

PAYLOAD = {
    "sources": [{"sourceFeedback": "No errors found."}],
    "operations": [
        {
            "operationNumber": "010",
            "operationFeedback": "No errors found. Trovato in M1-12-34, pag. 5.",
            "targaCRespFeedback": "N/A - Controllo spento in questa configurazione.",
            "taskCodeFeedback": "No errors found. Trovato in M1-12-34, pag. 5.",
            "schedaFeedback": "N/A",
        },
        {
            "operationNumber": "020",
            "operationFeedback": "No errors found. Trovato in M1-12-99, pag. 7.",
            "targaCRespFeedback": "N/A - Controllo spento in questa configurazione.",
            "taskCodeFeedback": (
                "Warning: [da guardare] Riferimento ambiguo AB-12. Riferimento ambiguo CD-34."
            ),
            "schedaFeedback": "N/A",
        },
    ],
}


def test_codes_and_quotes_become_placeholders() -> None:
    assert template("Manuale M1-12-34, riga 5: «non oltre 3 mm»") == "Manuale #, riga #: «…»"


def test_cells_with_the_same_text_but_a_different_code_are_grouped(tmp_path: Path) -> None:
    path = tmp_path / "payload.json"
    path.write_text(json.dumps(PAYLOAD), "utf-8")
    text = "\n".join(review_lines(load_cells([tmp_path])))
    assert "== Descrizione: 2 celle, 1 testi diversi" in text
    assert "2× No errors found. Trovato in #, pag. #." in text
    assert "dove: 010, 020" in text
    assert "M1-12" not in text  # nessun codice a schermo
    assert "010 (Descrizione, Task): No errors found. Trovato in #, pag. #." in text
    assert "Frasi ripetute dentro la stessa cella: 1" in text


def test_a_sentence_said_twice_in_a_cell_is_found() -> None:
    assert repeated_sentences("Riferimento ambiguo. Riferimento ambiguo AB-12.") == []
    assert repeated_sentences("Il manuale dice altro. Il manuale dice altro.") == [
        "Il manuale dice altro."
    ]


def test_the_frontend_csv_is_read_by_its_verdict_columns(tmp_path: Path) -> None:
    path = tmp_path / "ciclo.csv"
    path.write_text(
        "Operation;Description;Task Feedback\n"
        "010;LAVARE;No errors found.\n"
        "020;CONTROLLARE;Error found: Task che non esiste nel manuale.\n",
        "utf-8",
    )
    cells = load_cells([path])
    assert [(cell.column, cell.where) for cell in cells] == [
        ("Task Feedback", "010"),
        ("Task Feedback", "020"),
    ]


def test_the_command_prints_the_review(tmp_path: Path) -> None:
    (tmp_path / "payload.json").write_text(json.dumps(PAYLOAD), "utf-8")
    result = CliRunner().invoke(cli.app, ["risposte", str(tmp_path)])
    assert result.exit_code == 0, result.output
    assert "== Targa: 2 celle, 1 testi diversi" in result.output
    missing = CliRunner().invoke(cli.app, ["risposte", str(tmp_path / "manca.json")])
    assert missing.exit_code != 0


def test_a_folder_with_several_runs_reads_every_payload(tmp_path: Path) -> None:
    for name in ("ciclo-1", "ciclo-2"):
        (tmp_path / name).mkdir()
        (tmp_path / name / "payload.json").write_text(json.dumps(PAYLOAD), "utf-8")
    text = "\n".join(review_lines(load_cells([tmp_path])))
    assert "Risposte: 18 celle" in text
    assert "ciclo 2 · 020" in text


def test_a_csv_column_with_only_good_answers_is_read(tmp_path: Path) -> None:
    path = tmp_path / "tabella.csv"
    path.write_text(
        "Operation number;Task code;Note\n010;No errors found.;uno\n020;No errors found.;due\n",
        "utf-8",
    )
    cells = load_cells([path])
    assert [(cell.column, cell.where) for cell in cells] == [
        ("Task code", "010"),
        ("Task code", "020"),
    ]
