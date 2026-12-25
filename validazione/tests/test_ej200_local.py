"""La prova EJ200 sul PC: conoscenza da S3 (qui uno store in memoria), nessuna traccia."""

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

import pytest
from ej200_fixtures import TEXTS, catalog_entries, judge
from fakes import ScriptedSession
from kb_fixtures import EXAMPLE_DIR, EXAMPLE_KB
from support import write_cycle_pdf
from test_ej200 import ej_cycle
from typer.testing import CliRunner

from cycle_validation import cli
from cycle_validation.evaluation import ej200_local
from cycle_validation.kb.stores import InMemoryObjectStore

runner = CliRunner()
POINTER = "k/ej200/current.json"


def published_store() -> InMemoryObjectStore:
    objects: dict[str, Any] = {
        POINTER: {"format": 1, "version": "r1", "path": "v/r1/"},
        "k/ej200/v/r1/catalog.json": catalog_entries(),
    }
    for item in catalog_entries():
        lines = TEXTS[item["document_id"]]
        key = f"k/ej200/v/r1/text/{item['document_id']}/{item['content_hash']}.md"
        objects[key] = "\n".join(lines) + "\n"
    return InMemoryObjectStore(objects)


@pytest.fixture
def temp_root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    root = tmp_path / "temp"
    root.mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(root))
    monkeypatch.setattr(cli.common, "make_session", lambda settings, t: ScriptedSession(judge))
    monkeypatch.setattr(cli.ej200, "_s3_store", lambda bucket, region: published_store())
    return root


def invoke(tmp_path: Path, *pdfs: Path, pointer: str = POINTER, extra: tuple[str, ...] = ()) -> Any:
    cycle_json = tmp_path / "ciclo.json"
    cycle_json.write_text(ej_cycle().model_dump_json(), encoding="utf-8")
    return runner.invoke(
        cli.app,
        [
            "prova-ej200",
            *extra,
            *map(str, pdfs),
            "--bucket",
            "secchio",
            "--conoscenza-ej200",
            pointer,
            "--targhe",
            str(EXAMPLE_KB),
            "--machines",
            str(EXAMPLE_DIR / "macchine_attive.json"),
            "--cycle-json",
            str(cycle_json),
            "--cartella",
            str(tmp_path / "esiti"),
        ],
    )


def files_under(folder: Path) -> set[Path]:
    return set(folder.rglob("*")) if folder.exists() else set()


def test_prints_only_counts_and_leaves_nothing(tmp_path: Path, temp_root: Path) -> None:
    runs_before = files_under(Path("runs"))
    pdf = write_cycle_pdf(tmp_path / "ej.pdf", ej_cycle())
    result = invoke(tmp_path, pdf)
    assert result.exit_code == 0, result.output
    assert f"{ej200_local.fingerprint(pdf)}: " in result.output
    assert "1 errati" in result.output
    assert "ERRATO · operation_description · CONTRADDIZIONE: 1" in result.output
    assert "Cartella temporanea dei manuali cancellata" in result.output
    # nessun testo, codice o fonte EJ200 a schermo
    for secret in ("RN-100", "EF-200", "RDR-300", "solvente", "45,00", "DMC-"):
        assert secret not in result.output
    assert list(temp_root.iterdir()) == []
    assert files_under(Path("runs")) == runs_before
    # 28-11 sera: il riepilogo resta, come quello delle campagne, senza testi EJ200
    [summary] = (tmp_path / "esiti").glob("*/riepilogo.md")
    assert f"Riepilogo: {summary}" in result.output
    text = summary.read_text(encoding="utf-8")
    assert "| 0020 | ERRATO | operation_description | CONTRADDIZIONE |" in text
    assert "1 errati" in text
    for secret in ("RN-100", "EF-200", "RDR-300", "solvente", "45,00", "DMC-"):
        assert secret not in text


def test_a_missing_pointer_stops_without_showing_the_key(tmp_path: Path, temp_root: Path) -> None:
    pdf = write_cycle_pdf(tmp_path / "ej.pdf", ej_cycle())
    result = invoke(tmp_path, pdf, pointer="k/assente/current.json")
    assert result.exit_code == 1
    assert "prova non partita (ObjectNotFoundError: il file non è dove dice" in result.output
    assert "assente" not in result.output
    assert list(temp_root.iterdir()) == []


def test_leftovers_of_an_interrupted_trial_are_removed(tmp_path: Path) -> None:
    old = tmp_path / f"{ej200_local.WORKDIR_PREFIX}vecchia"
    (old / "ej200").mkdir(parents=True)
    (old / "ej200" / "testo.md").write_text("x", encoding="utf-8")
    (tmp_path / "altro").mkdir()
    assert ej200_local.remove_leftovers(tmp_path) == 1
    assert [p.name for p in tmp_path.iterdir()] == ["altro"]


def test_the_workdir_is_removed_after_an_error(tmp_path: Path) -> None:
    with pytest.raises(RuntimeError), ej200_local.temporary_workdir(tmp_path) as folder:
        (folder / "testo.md").write_text("x", encoding="utf-8")
        raise RuntimeError
    assert list(tmp_path.iterdir()) == []


def test_a_failing_cycle_shows_the_error_type_not_the_message(tmp_path: Path) -> None:
    pdf = tmp_path / "a.pdf"
    pdf.write_bytes(b"%PDF-1.4")

    def broken(path: Path) -> Any:
        raise ValueError("RN-100 testo segreto")

    lines = ej200_local.render(ej200_local.run_cycles([pdf], broken))
    assert lines[0].endswith("non validato (ValueError)")
    assert "segreto" not in "\n".join(lines)
    assert lines[-1].startswith("Totale: 0 cicli validati su 1")


def test_the_example_placeholder_is_explained(tmp_path: Path, temp_root: Path) -> None:
    result = invoke(tmp_path, Path("<cartella EJ200>"))
    assert result.exit_code == 1
    assert "è l'esempio del comando" in result.output
    assert "OSError" not in result.output


def test_a_missing_folder_is_named(tmp_path: Path, temp_root: Path) -> None:
    result = invoke(tmp_path, tmp_path / "non-c-e")
    assert result.exit_code == 1
    assert "non esiste" in result.output


def test_an_unreadable_pdf_does_not_stop_the_others(tmp_path: Path) -> None:
    good = tmp_path / "a.pdf"
    good.write_bytes(b"%PDF-1.4")
    missing = tmp_path / "RN-100.pdf"

    def broken(path: Path) -> Any:
        raise ValueError("x")

    outcomes = ej200_local.run_cycles([missing, good], broken)
    assert [o.problem for o in outcomes] == ["FileNotFoundError", "ValueError"]
    assert outcomes[0].fingerprint == "????????"


def test_without_config_the_pc_settings_are_used(
    tmp_path: Path, temp_root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """28-11: senza --config il modello era l'alias «haiku», che con la chiamata diretta non
    vale; sul PC l'id completo sta in data/settings.yaml."""
    work = tmp_path / "pc"
    (work / "data").mkdir(parents=True)
    (work / "data" / "settings.yaml").write_text("agent:\n  model: id-completo\n", "utf-8")
    for folder in ("config", "prompts"):  # le cartelle del progetto, lette da qui (copia:
        shutil.copytree(folder, work / folder)  # i collegamenti su Windows vogliono permessi)
    seen: list[str] = []

    def session(settings: Any, t: Any) -> ScriptedSession:
        seen.append(settings.model)
        return ScriptedSession(judge)

    monkeypatch.setattr(cli.common, "make_session", session)
    pdf = write_cycle_pdf(tmp_path / "ej.pdf", ej_cycle())
    monkeypatch.chdir(work)
    result = invoke(tmp_path, pdf)
    assert result.exit_code == 0, result.output
    assert seen and set(seen) == {"id-completo"}


def test_the_known_errors_are_counted_by_operation(tmp_path: Path, temp_root: Path) -> None:
    """28-11: con --attesi la prova dice trovati, mancati ed ERRATO in più (solo numeri)."""
    pdf = write_cycle_pdf(tmp_path / "ej.pdf", ej_cycle())
    name = ej200_local.fingerprint(pdf)
    expected = tmp_path / "errori-ej200.yaml"
    expected.write_text(
        f"cicli:\n  {name}:\n    errori:\n      '0020': diametro cambiato\n"
        "      '0030': un'operazione che non c'è\n",
        "utf-8",
    )
    result = invoke(tmp_path, pdf, extra=("--attesi", str(expected)))
    assert result.exit_code == 0, result.output
    assert "errori noti: trovati 020 · mancati 030 (niente) · ERRATO in più -" in result.output
    assert "Errori noti: trovati 1 su 2 · falsi OK 0 · ERRATO in più 0" in result.output
    assert "diametro" not in result.output


def test_the_diagnosis_shows_only_shapes_and_costs_nothing(
    tmp_path: Path, temp_root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """28-11: la prima prova sul PC dava la fonte assente su tutte le stampe. La diagnosi dice
    come si trovano le fonti nel catalogo, con le cifre al posto di 9 e senza il modello."""

    def no_model(settings: Any, t: Any) -> Any:
        raise AssertionError("la diagnosi non chiama il modello")

    monkeypatch.setattr(cli.common, "make_session", no_model)
    # il PDF finto non ha il layout PVRM320: il parser dà il ciclo di prova
    monkeypatch.setattr("cycle_validation.extract.pvrm320.parse_pvrm320", lambda pdf: ej_cycle())
    pdf = write_cycle_pdf(tmp_path / "ej.pdf", ej_cycle())
    result = invoke(tmp_path, pdf, extra=("--diagnosi",))
    assert result.exit_code == 0, result.output
    out = result.output
    assert "Catalogo: 8 voci · tipi EF 2 · RDR 3 · RN 3" in out
    assert "letta dal parser: 2 operazioni, 3 fonti" in out
    assert "fonte «RN-999» issue «9»: trovata sì «RN-999»" in out
    assert "Totale" not in out and "Cartella temporanea dei manuali cancellata" in out
    for secret in ("RN-100", "EF-200", "RDR-300", "solvente", "DMC-EJ200"):
        assert secret not in out
    assert list(temp_root.iterdir()) == []


def test_a_source_written_with_other_separators_is_found() -> None:
    from ej200_fixtures import catalog_entries as entries

    from cycle_validation.kb.ej200 import Ej200Catalog

    store = InMemoryObjectStore({"cat.json": entries()})
    catalog = Ej200Catalog(store, "cat.json")
    assert {e.code for e in catalog.find("RN 100")} == {"RN-100"}
    assert {e.code for e in catalog.find("RDR/300")} == {"RDR-300"}
    assert catalog.find("RN 1000") == []


def test_the_probe_says_which_reading_finds_the_source() -> None:
    from ej200_fixtures import catalog_entries as entries

    from cycle_validation.kb.ej200 import Ej200Catalog

    catalog = Ej200Catalog(InMemoryObjectStore({"cat.json": entries()}), "cat.json")
    line = ej200_local.source_probe("RDR 300 ISS 02", None, catalog)
    assert line.startswith("fonte «RDR 999 ISS 99» issue «-»: trovata no")
    assert "senza l'ultimo pezzo sì «RDR-999»" in line
    assert "300" not in line


def test_a_message_keeps_no_text_of_the_print() -> None:
    message = "Stampa PVRM320, pagina 3: blocco senza numero (comincia con «PULIRE RN-100 A»)."
    assert ej200_local.masked_message(message) == (
        "Stampa PVRM999, pagina 9: blocco senza numero (comincia con «xxxxxx xx-999 x»)."
    )


def test_the_probe_finds_a_code_with_one_character_changed() -> None:
    """28-11 sera: le fonti di due stampe EJ200 non si trovano in nessun modo. «Simili» dice
    se nel catalogo c'è un codice con un solo carattere diverso (codice cambiato o scritto
    male) o se la pubblicazione proprio manca."""
    from ej200_fixtures import catalog_entries as entries

    from cycle_validation.kb.ej200 import Ej200Catalog

    catalog = Ej200Catalog(InMemoryObjectStore({"cat.json": entries()}), "cat.json")
    changed = ej200_local.source_probe("RN-1000", None, catalog)
    assert changed.startswith("fonte «RN-9999» issue «-»: trovata no")
    assert changed.endswith("simili (un carattere diverso) sì «RN-999» (2 voci, pubblicate 2)")
    assert ej200_local.source_probe("RN-777", None, catalog).endswith(
        "simili (un carattere diverso) no"
    )


def test_where_the_parser_stops_the_page_is_shown_without_text() -> None:
    from pvrm320_report_fixtures import SEP, as_document, block, page, row

    from cycle_validation.errors import ExtractionError
    from cycle_validation.extract.pvrm320_report import parse_pvrm320_report

    body = [*block(["QQ/901"], "010", ["PRIMA OPERAZIONE"]), row("", "", "FINE CICLO"), SEP]
    document = as_document([page(1, body)])
    with pytest.raises(ExtractionError) as caught:
        parse_pvrm320_report(document)
    lines = ej200_local.page_lines(document, str(caught.value))
    assert lines[0] == "  pagina 1 (1 in tutto), riga per riga:"
    assert any("op 010" in line for line in lines)
    assert "    senza numero, testo «xxxx» + 1 parole" in lines
    assert not any(word in " ".join(lines) for word in ("PRIMA", "FINE", "CICLO", "QQ/901"))


def test_a_single_star_title_before_the_page_banner_goes_to_the_next_operation() -> None:
    """28-11 sera, stampa EJ200 48474272: in fondo alla pagina 2 «* XXXX XXXXXX *» (un
    asterisco per parte) e poi il banner «continua»: il parser si fermava."""
    from pvrm320_report_fixtures import FOOTER, as_document, block, page, row

    from cycle_validation.extract.pvrm320_report import parse_pvrm320_report

    banner = "            *       *        * C O N T I N U A *"
    first = [*block(["QQ/901"], "010", ["PRIMA OPERAZIONE"]), row(text="* NOTA BENE *"), banner]
    second = block(["QQ/902"], "020", ["SECONDA OPERAZIONE"])
    cycle = parse_pvrm320_report(as_document([page(1, first), page(2, second, FOOTER)]))
    by_number = {op.operation_number: op for op in cycle.operations}
    assert by_number["010"].operation_description == "PRIMA OPERAZIONE"
    assert by_number["020"].operation_description == "* NOTA BENE * SECONDA OPERAZIONE"


def test_the_manuals_of_the_prints_are_found_by_name_and_copied() -> None:
    """28-11 sera: le fonti delle stampe non erano nella conoscenza. Si cercano su S3 per nome
    sotto raw/ e si copiano nel campione QA dell'ingestion militare, ognuna nella cartella del
    suo tipo (EF si chiama RI). Gli originali non si toccano; a schermo mai i nomi dei file."""
    from cycle_validation.domain.cycle import Source

    store = InMemoryObjectStore(
        {
            "M/raw/RDR - RDR-300/RDR-300-02 titolo.pdf": b"a",
            "M/raw/RDR - RDR-300/RDR-300-01 titolo.pdf": b"b",
            "M/raw/RDR - RDR-3000/RDR-3000-01.pdf": b"c",
            "M/raw/EF/EF-200.pdf": b"d",
            "M/raw/RN/solo un titolo.pdf": b"e",
            "M/qa/RI/raw/EF/EF-200.pdf": b"d",
        }
    )
    cycle = ej_cycle().model_copy(
        update={
            "sources": [Source(manual="RDR-300-02"), Source(manual="EF-200"), Source(manual="RN-9")]
        }
    )
    originals = store.list_keys("M/raw/")
    dry = ej200_local.search_manuals([("abcd1234", cycle)], store, ["M/raw"], None, None)
    assert dry[0] == "File sotto i percorsi di ricerca: 5"
    assert dry[1] == (
        "File in raw per tipo: RDR 3 · RN 1 (con il codice nel nome 0) · "
        "EF 1 (con il codice nel nome 0) · altro 0"
    )
    assert dry[3] == (
        "  fonte «RDR-999-99»: nel catalogo - · su S3 3 file, con la stessa issue 1 · da copiare 1"
    )
    assert dry[4] == "    dove: raw 3 · con la stessa issue: raw 1"
    assert dry[-1].endswith("trovate su S3 2 · non trovate 1 · niente copiato")

    done = ej200_local.search_manuals([("abcd1234", cycle)], store, ["M/raw"], "M/qa", None)
    assert done[3].endswith("copiati 1, già nel campione 0, fuori dai tipi 0")
    assert done[5].endswith("copiati 0, già nel campione 1, fuori dai tipi 0")
    assert done[-1] == "Campione QA (tetto 20 per tipo): RDR 1 · RN 0 · RI 1"
    assert store.list_keys("M/qa/") == [
        "M/qa/RDR/raw/RDR - RDR-300/RDR-300-02 titolo.pdf",
        "M/qa/RI/raw/EF/EF-200.pdf",
    ]
    assert store.list_keys("M/raw/") == originals
    assert "titolo" not in "\n".join(dry + done)


def test_the_qa_target_keeps_the_type_folder() -> None:
    target = ej200_local.qa_target
    assert target("Q", "M/raw/RN/a.pdf") == "Q/RN/raw/RN/a.pdf"
    assert target("Q/", "M/raw/EF/x/a.PDF") == "Q/RI/raw/EF/x/a.PDF"
    assert target("Q", "M/raw/RDR - X/a.pdf") == "Q/RDR/raw/RDR - X/a.pdf"
    assert target("Q", "M/raw/a.pdf") is None  # nessun tipo: l'ingestion non lo legge
    assert target("Q", "M/raw/RN/a.docx") is None  # solo PDF
    assert target("Q", "M/altro/RN/a.pdf") is None


def test_the_copy_never_goes_inside_the_originals(tmp_path: Path, temp_root: Path) -> None:
    pdf = write_cycle_pdf(tmp_path / "ej.pdf", ej_cycle())
    result = runner.invoke(
        cli.app,
        ["ej200-manuali", str(pdf), "--bucket", "b", "--cerca", "M/raw", "--copia-in", "M/raw/RN"],
    )
    assert result.exit_code == 1
    assert "originali" in result.output


def test_the_manuals_command_only_searches_without_a_destination(
    tmp_path: Path, temp_root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("cycle_validation.extract.pvrm320.parse_pvrm320", lambda pdf: ej_cycle())
    pdf = write_cycle_pdf(tmp_path / "ej.pdf", ej_cycle())
    result = runner.invoke(
        cli.app,
        [
            "ej200-manuali",
            str(pdf),
            "--bucket",
            "secchio",
            "--cerca",
            "k/",
            "--conoscenza-ej200",
            POINTER,
        ],
    )
    assert result.exit_code == 0, result.output
    assert "fonte «RN-999» issue" not in result.output  # le righe della ricerca, non della diagnosi
    assert "nel catalogo sì" in result.output
    assert "Manuali: fonti 3 · " in result.output and "niente copiato" in result.output
    for secret in ("RN-100", "EF-200", "RDR-300"):
        assert secret not in result.output


def test_the_example_destination_is_explained(tmp_path: Path, temp_root: Path) -> None:
    pdf = write_cycle_pdf(tmp_path / "ej.pdf", ej_cycle())
    result = runner.invoke(
        cli.app,
        ["ej200-manuali", str(pdf), "--bucket", "b", "--cerca", "doc/", "--copia-in", "SCRIVI-QUI"],
    )
    assert result.exit_code == 1
    assert "c'è ancora l'esempio" in result.output


def test_a_manual_is_found_by_its_folder_or_without_the_kind_in_front() -> None:
    """28-11 sera: su 6 fonti delle stampe, 4 non si trovavano tra i 2865 file di S3 per nome.
    Il codice può stare nel nome della cartella, o il file può non scrivere la sigla RN/EF."""
    from cycle_validation.domain.cycle import Source

    store = InMemoryObjectStore(
        {
            "M/raw/EF/EF12G345/documento.pdf": b"a",
            "M/raw/note/EJ-123-4567-02 titolo.pdf": b"b",
            "M/raw/note/altro.pdf": b"c",
        }
    )
    cycle = ej_cycle().model_copy(
        update={"sources": [Source(manual="EF12G345"), Source(manual="RN-EJ-123-4567-02")]}
    )
    lines = ej200_local.search_manuals([("abcd1234", cycle)], store, ["M/raw/"], None, None)
    assert lines[3].startswith("  fonte «EF99G999»: nel catalogo - · su S3 1 file, con la")
    assert "(cercata senza la sigla davanti), con la stessa issue 1" in lines[5]


def test_a_wide_search_says_where_the_files_are_without_their_names() -> None:
    """29-11: la issue citata da una stampa non era in raw. La ricerca in tutta la cartella
    dice dove sta ogni file trovato (originali, campione QA, output, altre cartelle in forma),
    mai il nome; e non copia niente."""
    from cycle_validation.domain.cycle import Source

    store = InMemoryObjectStore(
        {
            "M/raw/RDR - X/RDR-300-02 titolo.pdf": b"a",
            "M/ingestion-v2-test-qa/RDR/raw/RDR - X/RDR-300-02 titolo.pdf": b"a",
            "M/ingestion-v2-test-qa-output/knowledge/ej200/v/RDR-300-02.json": b"b",
            "M/archivio 2024/RDR-300-01 titolo.pdf": b"c",
        }
    )
    cycle = ej_cycle().model_copy(update={"sources": [Source(manual="RDR-300-01")]})
    lines = ej200_local.search_manuals([("abcd1234", cycle)], store, ["M"], None, None)
    assert lines[4] == (
        "    dove: campione QA 1, cartella «archivio 9999» 1, output 1, raw 1 · con la stessa "
        "issue: cartella «archivio 9999» 1"
    )
    assert "titolo" not in "\n".join(lines)
    assert len(store.list_keys("M/")) == 4
    # in raw per tipo solo gli originali, non le copie del campione QA
    assert lines[1].startswith("File in raw per tipo: RDR 1 · RN 0")


def test_the_probe_reads_code_and_issue_like_the_service() -> None:
    """29-11: la diagnosi diceva «trovata no» per una RDR citata con la issue attaccata, ma la
    prova la trovava (codice e issue staccati, come fa la v2): ora lo dice anche la diagnosi."""
    from cycle_validation.kb.ej200 import CatalogEntry

    class Catalog:
        def __init__(self, entries: list[CatalogEntry]) -> None:
            self._entries = entries

        def entries(self) -> list[CatalogEntry]:
            return self._entries

        def find(self, name: str) -> list[CatalogEntry]:
            return [e for e in self._entries if e.code == name]

    catalog = Catalog(
        [
            CatalogEntry(code="RDR300R", kind="RDR", issue="01", document_id="a", content_hash="h"),
            CatalogEntry(code="RDR300R", kind="RDR", issue="02", document_id="b", content_hash="h"),
        ]
    )
    line = ej200_local.source_probe("RDR300R-01", None, catalog)  # type: ignore[arg-type]
    assert "trovata no · codice e issue staccati sì «RDR999R» (1 voci, pubblicate 1)" in line


def blind_judge(request: Any, attempt: int) -> dict[str, Any]:
    """Trova il numero cambiato e il limite invertito, non la negazione tolta."""
    wrong = "90,00" in request.prompt or "diametro 45,00 mm almeno" in request.prompt
    if "-0030" in request.session_id:  # anche le conferme (MG190: solo i testi con i codici)
        cited = ("EF-200-1.md", "Rettificare la sede fino al diametro 45,00 mm.")
    else:
        cited = ("RN-100-2.md", "Pulire la pala con solvente tipo A.")
    return {
        "judgement": "contraddetto" if wrong else "coerente",
        "rationale": "Il valore è diverso." if wrong else "Corrisponde.",
        "citations": [{"file": cited[0], "line": 3, "quote": cited[1]}],
    }


def test_blind_copies_count_found_and_missed_without_text(
    tmp_path: Path, temp_root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """MG92 (29-11): copie con un errore messo dal programma, solo sulle descrizioni uscite
    CORRETTO; a schermo e nel riepilogo solo i conteggi per tipo."""
    monkeypatch.setattr(
        cli.common, "make_session", lambda settings, t: ScriptedSession(blind_judge)
    )
    base = ej_cycle()
    grind = base.operations[1].model_copy(
        update={
            "operation_number": "0030",
            "operation_description": (
                "Rettificare la sede fino al diametro 45,00 mm al massimo, non superare."
            ),
            "task_codes": [base.operations[1].task_codes[0]],
        }
    )
    cycle = base.model_copy(update={"operations": [base.operations[0], grind]})
    cycle_json = tmp_path / "ciclo.json"
    cycle_json.write_text(cycle.model_dump_json(), encoding="utf-8")
    pdf = write_cycle_pdf(tmp_path / "ej.pdf", cycle)
    result = runner.invoke(
        cli.app,
        [
            "prova-ej200",
            str(pdf),
            "--bucket",
            "secchio",
            "--conoscenza-ej200",
            POINTER,
            "--targhe",
            str(EXAMPLE_KB),
            "--machines",
            str(EXAMPLE_DIR / "macchine_attive.json"),
            "--cycle-json",
            str(cycle_json),
            "--cartella",
            str(tmp_path / "esiti"),
            "--copie-cieche",
            "10",
            "--seme",
            "3",
        ],
    )
    assert result.exit_code == 0, result.output
    assert "Copie cieche (seme 3): 3 su 10 chieste, da 2 operazioni con la descrizione" in (
        result.output
    )
    assert "    numero_manuale: 1 · trovato 1, da guardare 0, sfuggito 0" in result.output
    assert "    negazione: 1 · trovato 0, da guardare 0, sfuggito 1" in result.output
    assert "    limite_invertito: 1 · trovato 1, da guardare 0, sfuggito 0" in result.output
    assert "    Totale: trovati 2 su 3 · da guardare 0 · sfuggiti (CORRETTO) 1" in result.output
    [summary] = (tmp_path / "esiti").glob("*/riepilogo.md")
    text = summary.read_text(encoding="utf-8")
    assert "Totale: trovati 2 su 3" in text
    for secret in ("90,00", "45,00", "almeno", "superare", "EF-200", "solvente"):
        assert secret not in result.output
        assert secret not in text
    assert list(temp_root.iterdir()) == []


def test_failed_blind_copies_do_not_lose_the_trial(
    tmp_path: Path, temp_root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Le copie cieche vengono dopo la prova, che è già pagata: se falliscono il riepilogo resta."""

    def broken(*args: Any) -> list[str]:
        raise RuntimeError("testo EJ200 che non si deve vedere")

    monkeypatch.setattr(cli.ej200, "_ej200_copies", broken)
    pdf = write_cycle_pdf(tmp_path / "ej.pdf", ej_cycle())
    result = invoke(tmp_path, pdf, extra=("--copie-cieche", "2"))
    assert result.exit_code == 0, result.output
    assert "Copie cieche non riuscite (RuntimeError)." in result.output
    assert "non si deve vedere" not in result.output
    assert "Riepilogo: " in result.output


def test_the_folder_of_another_running_trial_is_left_alone(tmp_path: Path) -> None:
    """Due prove insieme sullo stesso PC: la seconda non toglie i testi della prima. Quella di un
    programma chiuso con forza invece sì."""
    code = (
        "import sys, time; from pathlib import Path; "
        "from cycle_validation.evaluation.ej200_local import temporary_workdir\n"
        "with temporary_workdir(Path(sys.argv[1])) as folder:\n"
        "    (folder / 'testo.md').write_text('x'); print('pronto', flush=True); time.sleep(30)"
    )
    with subprocess.Popen(
        [sys.executable, "-c", code, str(tmp_path)], stdout=subprocess.PIPE, text=True
    ) as other:
        assert other.stdout is not None and other.stdout.readline().strip() == "pronto"
        assert ej200_local.remove_leftovers(tmp_path) == 0
        assert len(list(tmp_path.glob("*/testo.md"))) == 1
        other.kill()
        other.wait()
        assert ej200_local.remove_leftovers(tmp_path) == 1
    assert list(tmp_path.iterdir()) == []
