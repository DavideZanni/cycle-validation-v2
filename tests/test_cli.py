import json
import shutil
from pathlib import Path

import pytest
from fakes import ScriptedSession
from kb_fixtures import EXAMPLE_DIR, EXAMPLE_KB
from support import example_cycle, scripted_judge, write_cycle_pdf
from typer.testing import CliRunner

from cycle_validation import cli

runner = CliRunner()


@pytest.fixture(autouse=True)
def fake_session(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        cli.common, "make_session", lambda settings, transcripts: ScriptedSession(scripted_judge)
    )


@pytest.fixture
def pdf(tmp_path: Path) -> Path:
    return write_cycle_pdf(tmp_path / "ciclo.pdf", example_cycle())


def base_args(pdf: Path, out: Path) -> list[str]:
    return [
        "run",
        str(pdf),
        "--cycle-json",
        str(EXAMPLE_DIR / "ciclo.json"),
        "--knowledge",
        str(EXAMPLE_KB),
        "--machines",
        str(EXAMPLE_DIR / "macchine_attive.json"),
        "--out",
        str(out),
    ]


def test_kb_check_prints_counts() -> None:
    result = runner.invoke(cli.app, ["kb-check", str(EXAMPLE_KB)])
    assert result.exit_code == 0, result.output
    assert "documenti" in result.output
    assert "sintetico-2026-11" in result.output


def _knowledge_with_doubts(tmp_path: Path, doubts: object) -> Path:
    target = tmp_path / "knowledge"
    shutil.copytree(EXAMPLE_KB, target)
    (target / "uncertainty.json").write_text(json.dumps(doubts), encoding="utf-8")
    return target


def test_kb_check_counts_the_doubtful_entries(tmp_path: Path) -> None:
    knowledge = _knowledge_with_doubts(
        tmp_path,
        {
            "format": 1,
            "machine_tags": {"TM-1001": ["valori_alternativi"]},
            "process_sheets": {"SP-0101": ["da_record_parziale"], "SP-0202": ["x"]},
        },
    )
    result = runner.invoke(cli.app, ["kb-check", str(knowledge)])
    assert result.exit_code == 0, result.output
    assert "targhe_incerte: 1" in result.output
    assert "schede_incerte: 2" in result.output
    assert "recommendation_dr_incerte: 0" in result.output


def test_kb_check_fails_on_an_inconsistent_uncertainty_file(tmp_path: Path) -> None:
    knowledge = _knowledge_with_doubts(
        tmp_path, {"format": 1, "process_sheets": {"SP-9999": ["valori_alternativi"]}}
    )
    result = runner.invoke(cli.app, ["kb-check", str(knowledge)])
    assert result.exit_code == 1
    assert "SP-9999" in result.output


def test_kb_check_reports_a_broken_knowledge_base(tmp_path: Path) -> None:
    result = runner.invoke(cli.app, ["kb-check", str(tmp_path)])
    assert result.exit_code == 1
    assert "manifest" in result.output.lower()


def test_run_writes_the_outputs(pdf: Path, tmp_path: Path) -> None:
    out = tmp_path / "out"
    result = runner.invoke(cli.app, base_args(pdf, out))
    assert result.exit_code == 0, result.output
    assert "completo" in result.output
    payload = json.loads((out / "payload.json").read_text(encoding="utf-8"))
    assert payload["cycle_errors_count"] == 3


def test_run_with_skip_check(pdf: Path, tmp_path: Path) -> None:
    out = tmp_path / "out"
    args = [*base_args(pdf, out), "--skip-check", "operation_description"]
    assert runner.invoke(cli.app, args).exit_code == 0
    payload = json.loads((out / "payload.json").read_text(encoding="utf-8"))
    assert payload["operations"][0]["operationFeedback"] == "N/A"


def test_unknown_skip_check_is_refused(pdf: Path, tmp_path: Path) -> None:
    args = [*base_args(pdf, tmp_path / "o"), "--skip-check", "boh"]
    result = runner.invoke(cli.app, args)
    assert result.exit_code == 2


def test_unknown_profile_is_refused(pdf: Path, tmp_path: Path) -> None:
    args = [*base_args(pdf, tmp_path / "o"), "--profile", "nope"]
    result = runner.invoke(cli.app, args)
    assert result.exit_code == 1
    assert "nope" in result.output


def test_run_without_cycle_json_extracts_with_the_model(
    pdf: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    cycle = example_cycle().model_dump(mode="json")
    for operation in cycle["operations"]:
        operation["process_sheet"] = (
            {"code": operation["process_sheet"]["code"]} if operation["process_sheet"] else None
        )
    for source in cycle["sources"]:
        source.setdefault("issue", None)

    def script(request: object, attempt: int) -> dict[str, object]:
        if getattr(request, "session_id", "") == "extract":
            return cycle
        return scripted_judge(request, attempt)  # type: ignore[arg-type]

    monkeypatch.setattr(
        cli.common, "make_session", lambda settings, transcripts: ScriptedSession(script)
    )
    out = tmp_path / "o"
    args = [
        "run",
        str(pdf),
        "--knowledge",
        str(EXAMPLE_KB),
        "--machines",
        str(EXAMPLE_DIR / "macchine_attive.json"),
        "--out",
        str(out),
    ]
    result = runner.invoke(cli.app, args)
    assert result.exit_code == 0, result.output
    payload = json.loads((out / "payload.json").read_text(encoding="utf-8"))
    assert payload["cycleCode"] == "CICLO-DEMO-001"
    assert payload["cycle_errors_count"] == 3


def test_dr_profile_runs_without_serial_number_and_condition(pdf: Path, tmp_path: Path) -> None:
    args = [*base_args(pdf, tmp_path / "o"), "--profile", "dr"]
    result = runner.invoke(cli.app, args)
    assert result.exit_code == 0, result.output
    assert "Ciclo" in result.output


def test_dr_profile_blocks_on_not_applicable_recommendation(pdf: Path, tmp_path: Path) -> None:
    out = tmp_path / "o"
    args = [
        *base_args(pdf, out),
        "--profile",
        "dr",
        "--serial-number",
        "SN-DEMO-002",
        "--condition",
        "1,2",
    ]
    result = runner.invoke(cli.app, args)
    assert result.exit_code == 0, result.output
    assert "bloccato" in result.output


def test_leggi_prints_repair_sources_and_tasks_without_a_model(tmp_path: Path) -> None:
    from pdf_factory import build_pdf
    from pvrm320_report_fixtures import civil_pages

    printed = tmp_path / "stampa.pdf"
    printed.write_bytes(build_pdf(civil_pages()))
    other = write_cycle_pdf(tmp_path / "altro.pdf", example_cycle())
    result = runner.invoke(cli.app, ["leggi", str(printed), str(other)])
    assert result.exit_code == 0, result.output
    lines = result.output.splitlines()
    assert lines[0] == "stampa.pdf"
    assert "fonti: ABC123456" in lines[1]
    assert lines[2] == "  task: 72-00-00 REPAIR 001"
    assert lines[3] == "altro.pdf"
    assert lines[4].startswith("  non letto dal parser:")


def test_leggi_fonti_prints_sources_without_manual_codes(tmp_path: Path) -> None:
    from pdf_factory import build_pdf
    from pvrm320_report_fixtures import civil_pages

    printed = tmp_path / "stampa.pdf"
    printed.write_bytes(build_pdf(civil_pages()))
    result = runner.invoke(cli.app, ["leggi", str(printed), "--fonti"])
    assert result.exit_code == 0, result.output
    assert result.output.splitlines()[1:] == [
        "  fonte M1 · task 72-00-00 REPAIR 001 · rc B1",
        "  rc delle operazioni: B1",
        "  OEM nel piè di pagina (forma): AAA999999",
    ]
    assert "ABC123456" not in result.output


def test_leggi_prints_the_requested_page(tmp_path: Path) -> None:
    from pdf_factory import build_pdf
    from pvrm320_report_fixtures import civil_pages

    printed = tmp_path / "stampa.pdf"
    printed.write_bytes(build_pdf(civil_pages()))
    result = runner.invoke(cli.app, ["leggi", str(printed), "--pagina", "2"])
    assert result.exit_code == 0, result.output
    assert any("|" in line and "C.RESP" in line for line in result.output.splitlines())


def test_leggi_prints_the_dr_case_and_serial_written_in_the_print(tmp_path: Path) -> None:
    from pdf_factory import build_pdf
    from pvrm320_report_fixtures import FOOTER, block, page

    body = block(
        ["NOTE", "999999"],
        "005",
        [
            "REGISTRARE P/N E S/N DEL PARTICOLARE.",
            "P/N: S/N:",
            "IN D.R. CASE #01000002.",
            "APPLY ON S/N AAAA1CCC",
        ],
    )
    printed = tmp_path / "dr.pdf"
    printed.write_bytes(build_pdf([page(1, body, FOOTER)]))
    result = runner.invoke(cli.app, ["leggi", str(printed), "--profile", "dr"])
    assert result.exit_code == 0, result.output
    assert "  dr: caso 01000002 · S/N AAAA1CCC" in result.output.splitlines()


def test_leggi_prints_the_dr_serial_even_when_the_parser_fails(tmp_path: Path) -> None:
    from pdf_factory import build_pdf
    from pvrm320_report_fixtures import FOOTER, SEP, page, row

    body = [row("QQ/901", "010", "PRIMA"), row(text="APPLY ON S/N AAAA1CCC"), SEP]
    body += [row(text="TESTO SENZA NUMERO"), SEP]
    printed = tmp_path / "dr.pdf"
    printed.write_bytes(build_pdf([page(1, body, FOOTER)]))
    result = runner.invoke(cli.app, ["leggi", str(printed), "--profile", "dr"])
    lines = result.output.splitlines()
    assert lines[1] == "  dr: caso - · S/N AAAA1CCC"
    assert lines[2].startswith("  non letto dal parser:")


def test_leggi_cerca_prints_matching_lines_with_masked_codes(tmp_path: Path) -> None:
    """Per capire la stampa dalle foto senza far vedere codici veri."""
    from pdf_factory import build_pdf
    from pvrm320_report_fixtures import FOOTER, block, page

    body = block(
        ["NOTE", "999999"],
        "005",
        ["P/N: S/N:", "IN D.R. CASE #01000002.", "APPLY ON S/N AAAA1CCC"],
    )
    printed = tmp_path / "dr.pdf"
    printed.write_bytes(build_pdf([page(1, body, FOOTER)]))
    result = runner.invoke(cli.app, ["leggi", str(printed), "--profile", "dr", "--cerca", "s/n"])
    assert result.exit_code == 0, result.output
    assert "AAAA1CCC" not in result.output and "01000002" not in result.output
    assert "APPLY ON S/N AAAA9AAA" in result.output
    assert "  serial number trovati: 1 (AAAA9AAA)" in result.output.splitlines()


def test_confronta_says_where_two_prints_of_a_cycle_differ(tmp_path: Path) -> None:
    """Stampa giusta e stampa «con errori»: operazione e campo diversi, codici mascherati."""
    from pdf_factory import build_pdf
    from pvrm320_report_fixtures import civil_pages

    good = tmp_path / "giusto.pdf"
    good.write_bytes(build_pdf(civil_pages()))
    wrong = tmp_path / "con errori.pdf"
    pages = [text.replace("72-00-00", "72-00-01") for text in civil_pages()]
    wrong.write_bytes(build_pdf(pages))
    result = runner.invoke(cli.app, ["confronta", str(good), str(wrong)])
    assert result.exit_code == 0, result.output
    same = " (stessa forma: cambia qualche lettera o cifra)"
    assert result.output.splitlines() == [
        "operazioni: 5 e 5 · differenze: 3",
        f"  fonte 1, task: 99-99-99 REPAIR 999 → 99-99-99 REPAIR 999{same}",
        "  op 005, descrizione:",
        f"      «99-99-99» → «99-99-99»{same}",
        f"      «99-99-99» → «99-99-99»{same}",
        f"  op 005, task code: 99-99-99 REPAIR 999 → 99-99-99 REPAIR 999{same}",
    ]


def test_confronta_on_the_same_print_finds_no_difference(tmp_path: Path) -> None:
    from pdf_factory import build_pdf
    from pvrm320_report_fixtures import civil_pages

    good = tmp_path / "giusto.pdf"
    good.write_bytes(build_pdf(civil_pages()))
    result = runner.invoke(cli.app, ["confronta", str(good), str(good)])
    assert result.exit_code == 0, result.output
    assert result.output.splitlines()[0].endswith("differenze: 0")


def test_word_changes_show_only_the_changed_pieces_masked() -> None:
    changes = cli.prints._word_changes("SERRARE A 25 NM CON CHIAVE", "SERRARE A 30 NM CON PINZA")
    assert changes == [
        "«99» → «99» (stessa forma: cambia qualche lettera o cifra)",
        "«CHIAVE» → «PINZA»",
    ]


def test_confronta_says_which_print_the_parser_cannot_read(tmp_path: Path) -> None:
    from pdf_factory import build_pdf
    from pvrm320_report_fixtures import civil_pages

    good = tmp_path / "giusto.pdf"
    good.write_bytes(build_pdf(civil_pages()))
    other = write_cycle_pdf(tmp_path / "altro.pdf", example_cycle())
    result = runner.invoke(cli.app, ["confronta", str(good), str(other)])
    assert result.exit_code == 0, result.output
    assert result.output.startswith("il secondo (con errori) non è letto dal parser:")


def test_leggi_struttura_shows_the_layout_without_the_text(tmp_path: Path) -> None:
    from pdf_factory import build_pdf
    from pvrm320_report_fixtures import civil_pages

    printed = tmp_path / "stampa.pdf"
    printed.write_bytes(build_pdf(civil_pages()))
    result = runner.invoke(cli.app, ["leggi", str(printed), "--struttura", "2"])
    assert result.exit_code == 0, result.output
    output = result.output
    assert "op 005, colonna sinistra piena, testo «APPLICARE» + 6 parole" in output
    assert "TRATTEGGIO" in output
    assert output.rstrip().endswith("parser: letto")
    assert "RIVESTIMENTO" not in output  # solo la prima parola del testo


def test_leggi_fonti_shows_codes_in_the_text_that_are_not_tasks(tmp_path: Path) -> None:
    from pdf_factory import build_pdf
    from pvrm320_report_fixtures import FOOTER, block, page

    body = block(["QQ/901"], "005", ["SECONDO MANUALE ABC123456 SUBTASK 70-11-00-350-035/029"])
    printed = tmp_path / "stampa.pdf"
    printed.write_bytes(build_pdf([page(1, body, FOOTER, note="APPL. LUBRIFIC. SECCO")]))
    result = runner.invoke(cli.app, ["leggi", str(printed), "--fonti"])
    assert result.exit_code == 0, result.output
    assert "  fonte M1 · task - · rc B1" in result.output
    # il SUBTASK è un task citato; la forma con la barra non si legge e resta tra gli altri codici
    assert (
        "op 005 · rc B1 · task 70-11-00-350-035 · altri codici nel testo: "
        "SUBTASK 70-11-00-999-999/999"
    ) in result.output
    assert "ABC123456" not in result.output


def test_leggi_fonti_takes_the_inspection_task_with_a_comma_as_cited(tmp_path: Path) -> None:
    """Il testo scrive «TASK 72-00-00, INSPECTION 001» con la virgola: è il task citato."""
    from pdf_factory import build_pdf
    from pvrm320_report_fixtures import combined_pages

    printed = tmp_path / "combinata.pdf"
    printed.write_bytes(build_pdf(combined_pages()))
    result = runner.invoke(cli.app, ["leggi", str(printed), "--fonti"])
    assert result.exit_code == 0, result.output
    assert "op 025" not in result.output


def test_leggi_lingue_prints_only_the_numbers_that_differ(tmp_path: Path) -> None:
    from pdf_factory import build_pdf
    from pvrm320_report_fixtures import FOOTER, STARS, block, page

    body = block(["QQ/901"], "040", ["SPESSORE 13-38 MICRON", STARS, "THICKNESS 13-58 MICRON"])
    body += block(["QQ/902"], "050", ["ASCIUGARE 2 ORE", STARS, "DRY 2 HOURS"])
    printed = tmp_path / "stampa.pdf"
    printed.write_bytes(build_pdf([page(1, body, FOOTER)]))
    result = runner.invoke(cli.app, ["leggi", str(printed), "--lingue"])
    assert result.exit_code == 0, result.output
    assert result.output.splitlines()[1:] == [
        "  op 040: italiano → inglese 38 → 58",
        "  operazioni con le due lingue: 2 su 2",
    ]


def test_eval_riepilogo_on_an_empty_folder(tmp_path: Path) -> None:
    result = runner.invoke(cli.app, ["eval", "riepilogo", "--cartella", str(tmp_path / "prove")])
    assert result.exit_code == 0, result.output
    assert "Nessuna prova." in (tmp_path / "prove" / "riepilogo.md").read_text("utf-8")


def test_the_known_errors_file_is_valid() -> None:
    from cycle_validation.evaluation.trials import load_known_errors

    known = load_known_errors(Path("eval/errori-noti.yaml"))
    total = sum(len(cycle.errori) for cycle in known.cicli.values())
    giuste = [key for key, cycle in known.cicli.items() if cycle.giusto]
    # 26-11: 15 con la P9 (5ff17062 con 4 errori), 19 con 895167b9; 2d724fba giusto (vero).
    # 26-11 sera: 23 con 22f586bb, giusta anche 737dec71. 27-11 sera: 29, con le 6 operazioni
    # trovate nel testo delle stampe (v1 sugli stessi cicli)
    # 27-11 notte: 34, con 737dec71 060 (non più giusta) e 8d3c673c 070 (P13)
    assert total == 34 and len(giuste) == 4  # P12: 3 cicli veri con la 060 sbagliata


def test_eval_prova_scores_blind_copies_without_showing_them(tmp_path: Path, pdf: Path) -> None:
    import hashlib

    cycle = example_cycle()
    full = tmp_path / "giusto.json"
    full.write_text(cycle.model_dump_json(), encoding="utf-8")
    blind = tmp_path / "cieco.json"
    only = cycle.model_copy(update={"operations": [cycle.operations[1]]})  # il 46,00 contraddice
    text = only.model_dump_json(indent=2)
    # come su Windows prima del 24-11: il file ha \r\n, l'impronta in errori.yaml è sul testo
    blind.write_bytes(text.replace("\n", "\r\n").encode("utf-8"))
    fp = {
        full: hashlib.sha256(full.read_bytes()).hexdigest()[:8],
        blind: hashlib.sha256(text.encode("utf-8")).hexdigest()[:8],
    }
    known = tmp_path / "noti.yaml"
    known.write_text(f"cicli:\n  '{fp[full]}':\n    giusto: true\n", encoding="utf-8")
    hidden = tmp_path / "ciechi.yaml"
    hidden.write_text(
        f"cicli:\n  '{fp[blind]}':\n    visto: false\n    errori:\n"
        "      '0020': '[numero_manuale] un numero del manuale cambiato'\n",
        encoding="utf-8",
    )
    lista = tmp_path / "lista.txt"
    lista.write_text(f"{pdf}\t{full}\n{pdf}\t{blind}\n", encoding="utf-8")
    folder = tmp_path / "prove"
    args = ["eval", "prova", "--lista", str(lista), "--knowledge", str(EXAMPLE_KB)]
    args += ["--attesi", str(known), "--attesi", str(hidden), "--cartella", str(folder)]
    result = runner.invoke(cli.app, [*args, "--nome", "base"])
    assert result.exit_code == 0, result.output
    assert f"{fp[blind]} mai visto: trovato" in result.output
    assert "mai visti per il modello 1 su 1" in result.output
    report = next(folder.glob("*-base/prestazioni.md")).read_text(encoding="utf-8")
    assert "| numero_manuale | modello | 1 su 1 (100%) |" in report
    assert "un numero del manuale cambiato" not in report  # solo il tipo
    assert "| 1 copie con errori mai visti |" in report
    summary = (folder / "riepilogo.md").read_text(encoding="utf-8")
    assert "Mai visti stabili" in summary


def test_a_list_saved_with_a_bom_is_read(tmp_path: Path) -> None:
    """Su Windows alcuni editor mettono il BOM: finiva nel nome del primo PDF («File non trovato»)."""
    lista = tmp_path / "lista.txt"
    lista.write_text("uno.pdf\ndue.pdf\tdue.json\n", encoding="utf-8-sig")
    assert cli.trials._list_entries([lista]) == [
        (Path("uno.pdf"), None),
        (Path("due.pdf"), Path("due.json")),
    ]


def test_eval_muta_writes_blind_copies_and_hides_them(tmp_path: Path) -> None:
    from pdf_factory import build_pdf
    from pvrm320_report_fixtures import civil_pages

    prints = tmp_path / "vero.pdf"
    prints.write_bytes(build_pdf(civil_pages()))
    lista = tmp_path / "cicli.txt"
    lista.write_text(f"{prints}\n", encoding="utf-8")
    out = tmp_path / "mutazioni"
    result = runner.invoke(
        cli.app,
        ["eval", "muta", "--lista", str(lista), "--knowledge", str(EXAMPLE_KB), "--out", str(out)],
    )
    assert result.exit_code == 0, result.output
    assert "Cicli veri letti: 1" in result.output
    assert "numero_una_lingua:" in result.output
    assert (out / "errori.yaml").is_file() and (out / "lista.txt").is_file()
    import hashlib

    import yaml

    keys = set(yaml.safe_load((out / "errori.yaml").read_text("utf-8"))["cicli"])
    copies = {hashlib.sha256(p.read_bytes()).hexdigest()[:8] for p in out.glob("*.json")}
    assert keys and keys == copies  # l'impronta del file è quella scritta in errori.yaml


def test_a_blind_copy_is_not_downgraded_because_the_pdf_has_the_old_value(
    tmp_path: Path,
) -> None:
    """24-11: le copie cieche con un numero cambiato uscivano WARNING
    (`ESTRAZIONE_NON_CONFERMATA`): il valore cambiato non è nel PDF originale per costruzione."""
    import hashlib

    cycle = example_cycle()
    operations = list(cycle.operations)
    right = operations[1].model_copy(
        update={
            "operation_description": operations[1].operation_description.replace("46,00", "45,00")
        }
    )
    original = cycle.model_copy(update={"operations": [operations[0], right, *operations[2:]]})
    pdf = write_cycle_pdf(tmp_path / "originale.pdf", original)  # nel PDF c'è 45,00
    copy = cycle.model_copy(update={"operations": [operations[1]]})  # nella copia 46,00
    text = copy.model_dump_json(indent=2)
    blind = tmp_path / "copia.json"
    blind.write_bytes(text.encode("utf-8"))
    fingerprint = hashlib.sha256(text.encode("utf-8")).hexdigest()[:8]
    hidden = tmp_path / "ciechi.yaml"
    hidden.write_text(
        f"cicli:\n  '{fingerprint}':\n    visto: false\n    errori:\n"
        "      '0020': '[numero_manuale] un numero del manuale cambiato'\n",
        encoding="utf-8",
    )
    lista = tmp_path / "lista.txt"
    lista.write_text(f"{pdf}\t{blind}\n", encoding="utf-8")
    args = ["eval", "prova", "--lista", str(lista), "--knowledge", str(EXAMPLE_KB)]
    args += ["--attesi", str(hidden), "--cartella", str(tmp_path / "prove"), "--nome", "base"]
    result = runner.invoke(cli.app, args)
    assert result.exit_code == 0, result.output
    assert f"{fingerprint} mai visto: trovato" in result.output


def test_eval_without_model_runs_the_code_checks_for_free(tmp_path: Path, repo_root: Path) -> None:
    """`eval senza-modello` (27-11 notte): gli stessi cicli della campagna, solo i controlli del
    codice, 0 $, in una cartella sua."""
    from pdf_factory import build_pdf
    from pvrm320_report_fixtures import civil_pages

    runs = tmp_path / "runs"
    prints = tmp_path / "vero.pdf"
    prints.write_bytes(build_pdf(civil_pages()))
    (runs / "prove-grande").mkdir(parents=True)
    (runs / "prove-grande" / "cicli.txt").write_text(f"{prints}\n", encoding="utf-8")
    result = runner.invoke(
        cli.app,
        [
            "eval",
            "senza-modello",
            "--insiemi",
            "grande",
            "--knowledge",
            str(EXAMPLE_KB),
            "--cartella",
            str(runs),
        ],
    )
    assert result.exit_code == 0, result.output
    assert "Senza modello, grande: errori trovati dal codice" in result.output
    assert "costo 0.00 $" in result.output
    assert (runs / "senza-modello-grande" / "riepilogo.md").is_file()
    assert not list((runs / "prove-grande").glob("*-senza-modello"))
    # 28-11: con una variante si prova anche lei e si stampa la differenza
    args = ["eval", "senza-modello", "--insiemi", "grande", "--knowledge", str(EXAMPLE_KB)]
    args += [
        "--cartella",
        str(runs),
        "--variante",
        str(repo_root / "eval/varianti/solo_italiano.yaml"),
    ]
    result = runner.invoke(cli.app, args)
    assert result.exit_code == 0, result.output
    assert "Senza modello con solo_italiano, grande: errori trovati dal codice" in result.output
    assert "Differenza sul grande: errori trovati" in result.output
    bad = runner.invoke(
        cli.app,
        [
            "eval",
            "senza-modello",
            "--insiemi",
            "medio",
            "--cartella",
            str(runs),
            "--knowledge",
            str(EXAMPLE_KB),
        ],
    )
    assert bad.exit_code != 0


def test_eval_replay_recounts_the_trials_already_done(tmp_path: Path) -> None:
    """`eval rigioca` (28-11): le prove del riferimento rifatte dal loro report.json, con le
    regole finali della variante, 0 $; una variante che cambia altro non si rigioca."""
    import json
    import shutil

    from pdf_factory import build_pdf
    from pvrm320_report_fixtures import civil_pages

    runs = tmp_path / "runs"
    prints = tmp_path / "vero.pdf"
    prints.write_bytes(build_pdf(civil_pages()))
    (runs / "prove-grande").mkdir(parents=True)
    (runs / "prove-grande" / "cicli.txt").write_text(f"{prints}\n", encoding="utf-8")
    args = ["eval", "senza-modello", "--insiemi", "grande", "--knowledge", str(EXAMPLE_KB)]
    result = runner.invoke(cli.app, [*args, "--cartella", str(runs)])
    assert result.exit_code == 0, result.output
    # la prova senza modello fa da prova della base nella cartella della campagna
    (done,) = (runs / "senza-modello-grande").glob("*-senza-modello")
    folder = runs / "prove-grande" / done.name.replace("senza-modello", "base")
    shutil.copytree(done, folder)
    data = json.loads((folder / "prova.json").read_text("utf-8"))
    (folder / "prova.json").write_text(json.dumps({**data, "name": "base"}), "utf-8")
    replay = ["eval", "rigioca", "--riferimento", "base", "--insiemi", "grande"]
    result = runner.invoke(cli.app, [*replay, "--variante", "base", "--cartella", str(runs)])
    assert result.exit_code == 0, result.output
    assert "Rigiocate 1 prove di base con base, grande: errori stabili" in result.output
    assert "falsi OK a prova 0.0 → 0.0" in result.output
    assert (runs / "rigioca-base-grande" / "riepilogo.md").is_file()
    bad = runner.invoke(cli.app, [*replay, "--variante", "solo_italiano", "--cartella", str(runs)])
    assert bad.exit_code != 0
    assert "cambia anche" in bad.output and "si rigioca solo" in bad.output


def test_eval_bench_counts_the_errors_put_on_the_real_prints() -> None:
    """`eval banco` (27-11 notte): errori messi dal programma sulle 14 stampe vere, 0 $."""
    result = runner.invoke(
        cli.app, ["eval", "banco", "--knowledge", str(EXAMPLE_KB), "--giri", "1"]
    )
    assert result.exit_code == 0, result.output
    assert "numero_una_lingua: trovati" in result.output
    assert "Lettura della stampa contro la v1 (13 cicli)" in result.output


def test_leggi_testi_prints_the_lines_given_to_the_model(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """MG117: per ogni operazione le righe date al modello e se stanno nel messaggio."""
    from pdf_factory import build_pdf
    from pvrm320_report_fixtures import civil_pages

    printed = tmp_path / "stampa.pdf"
    printed.write_bytes(build_pdf(civil_pages()))
    monkeypatch.setattr(cli.prints, "_parsed", lambda pdf: example_cycle())
    result = runner.invoke(cli.app, ["leggi", str(printed), "--testi", str(EXAMPLE_KB)])
    assert result.exit_code == 0, result.output
    assert result.output.splitlines()[1:] == [
        "  op 0010 · documento 5 righe · in linea: sì (5 su 150)",
        "  op 0020 · documento 4 righe · in linea: sì (4 su 150)",
        "  op 0030 · documento 4 righe · in linea: sì (4 su 150)",
        # MG125: il task della 0040 manca, si confronta con i testi delle fonti
        "  op 0040 · documento 5 righe · documento 4 righe · in linea: sì (9 su 150)",
    ]


def test_leggi_analisi_writes_the_sheet_for_the_manual_check(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Il foglio per l'analisi a mano: per ogni operazione i testi da aprire, con il link alla
    riga; a schermo solo dove sta il file."""
    from pdf_factory import build_pdf
    from pvrm320_report_fixtures import civil_pages

    printed = tmp_path / "stampa.pdf"
    printed.write_bytes(build_pdf(civil_pages()))
    monkeypatch.setattr(cli.prints, "_parsed", lambda pdf: example_cycle())
    out = tmp_path / "runs" / "analisi" / "stampa.md"
    result = runner.invoke(
        cli.app,
        ["leggi", str(printed), "--testi", str(EXAMPLE_KB), "--analisi", str(out)],
    )
    assert result.exit_code == 0, result.output
    assert result.output.splitlines()[1] == f"  4 operazioni · foglio scritto in {out}"
    sheet = out.read_text(encoding="utf-8")
    assert "## Operazione 0010" in sheet and "## Operazione 0040" in sheet
    assert "#L" in sheet and "righe " in sheet
    assert "- Task NON trovati nei manuali:" in sheet
    alone = runner.invoke(cli.app, ["leggi", str(printed), "--analisi", str(out)])
    assert alone.exit_code != 0


def test_snapshots_folder_comes_from_cv_conoscenza(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Sul PC nuovo le fotografie stanno in una cartella corta (`CV_CONOSCENZA`, 21-12)."""
    from cycle_validation.cli.common import (
        KNOWLEDGE_SNAPSHOTS,
        knowledge_snapshots,
        latest_knowledge,
    )

    monkeypatch.delenv("CV_CONOSCENZA", raising=False)
    assert knowledge_snapshots() == KNOWLEDGE_SNAPSHOTS
    civil = tmp_path / "foto-oggi" / "knowledge" / "civil"
    civil.mkdir(parents=True)
    (civil / "current.json").write_text('{"path": "v/1"}', "utf-8")
    monkeypatch.setenv("CV_CONOSCENZA", str(tmp_path))
    assert knowledge_snapshots() == tmp_path
    assert latest_knowledge() == civil / "v" / "1"
