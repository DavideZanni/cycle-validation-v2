"""Le regole del codice sul testo vero delle 14 stampe della v1 (27-11 notte).

`tests/fixtures/CONFRONTO_V1_14_CICLI.md` ha il testo originale delle stampe (permesso dal responsabile
dell'utente, 27-11). Qui si legge con il parser della v2 e si fanno i controlli della
descrizione decisi dal codice, senza modello e senza manuali: numeri, limiti e azioni tra le
lingue, lo stesso DR in tutto il ciclo. Ogni ERRATO deve essere un errore noto
(`eval/errori-noti.yaml`): sulle stampe giuste nessuno. Così una regola nuova si prova sulle
stampe vere prima di una campagna. Nel file di test solo impronte e numeri di operazione."""

import re
from functools import cache
from pathlib import Path

import pytest
from kb_fixtures import memory_knowledge, profile

from cycle_validation.checks.base import CheckContext
from cycle_validation.checks.operation import _has_rule, plan_operation_checks
from cycle_validation.checks.process_sheet import check_process_sheets, special_process
from cycle_validation.checks.task_code import header_task_mismatch
from cycle_validation.config import load_settings
from cycle_validation.domain.check import Reason, Verdict
from cycle_validation.domain.cycle import Cycle
from cycle_validation.evaluation.trials import load_known_errors
from cycle_validation.extract.pvrm320_report import parse_pvrm320_report
from cycle_validation.ingest.pdf import PdfDocument, PdfPage
from cycle_validation.services.machines import StaticMachineRegistry
from cycle_validation.text import normalize_code

ROOT = Path(__file__).resolve().parents[1]
PRINTS = ROOT / "tests" / "fixtures" / "CONFRONTO_V1_14_CICLI.md"

# Gli ERRATO che il codice trova da solo sulla descrizione (27-11 notte). Se una regola ne
# trova di più, va bene solo se sono errori noti: il test lo dice e questa lista si aggiorna.
EXPECTED = {
    "22f586bb": {"010", "060"},  # «massima» contro «min» (MG81); limite al contrario (MG75)
    "298bc28e": {"035"},  # azione diversa (MG47), con la riga accanto a «continua» (MG77)
    "38960731": {"010", "050"},  # numeri
    "5ff17062": {"010"},
    "737dec71": {"060"},  # limite al contrario (MG75)
    "895167b9": {"010", "030", "060"},  # MG81; un altro DR (MG76); limite al contrario (MG75)
    "8d3c673c": {"140"},  # numeri (la 060 non più: rimando a un'operazione, MG78)
    "e9b74c84": {"025", "040"},  # numeri; azione diversa (MG47)
    "f355dc3c": {"010", "030"},  # numeri
}
# MG136: il materiale base diverso tra le lingue, nella 050 delle due stampe DR con errori
for _print in [key for key in EXPECTED if key.startswith(("22f5", "8951"))]:
    EXPECTED[_print].add("050")


@cache
def _cycles() -> dict[str, Cycle]:
    """Le 14 stampe lette una volta sola per tutti i test."""
    text = PRINTS.read_text("utf-8")
    parts = re.split(r"^### Testo originale (\w+)\n", text, flags=re.MULTILINE)
    cycles: dict[str, Cycle] = {}
    for fingerprint, body in zip(parts[1::2], parts[2::2], strict=True):
        pages = re.findall(r"```text\n(.*?)```", body, flags=re.DOTALL)
        pdf = PdfDocument(
            name=f"{fingerprint}.pdf",
            sha256="0" * 64,
            size_bytes=1,
            pages=tuple(PdfPage(number=n, text=page) for n, page in enumerate(pages, start=1)),
        )
        cycles[fingerprint] = parse_pvrm320_report(pdf)
    return cycles


@pytest.fixture(scope="module")
def errors_found_by_the_code() -> dict[str, set[str]]:
    settings = load_settings(None).agent
    kb = memory_knowledge()
    found: dict[str, set[str]] = {}
    for fingerprint, cycle in _cycles().items():
        ctx = CheckContext(cycle, kb, StaticMachineRegistry([]), profile("mos"))
        _, immediate = plan_operation_checks(ctx, settings, "s")
        found[fingerprint] = {
            cycle.operations[r.target.index].operation_number
            for r in immediate
            if r.verdict is Verdict.ERRATO and r.target.index is not None
        }
    return found


def test_the_fourteen_prints_are_read() -> None:
    cycles = _cycles()
    assert len(cycles) == 14
    assert all(cycle.operations for cycle in cycles.values())


def test_every_errato_of_the_code_is_a_known_error(
    errors_found_by_the_code: dict[str, set[str]],
) -> None:
    known = load_known_errors(ROOT / "eval" / "errori-noti.yaml")
    for fingerprint, ops in errors_found_by_the_code.items():
        entry = known.cycle(fingerprint)
        assert entry is not None, fingerprint
        allowed = set(entry.errori) | set(entry.in_attesa)
        assert ops <= allowed, (fingerprint, sorted(ops - allowed))


def test_the_code_finds_the_expected_errors(errors_found_by_the_code: dict[str, set[str]]) -> None:
    found = {key: ops for key, ops in errors_found_by_the_code.items() if ops}
    assert found == EXPECTED


def _missing_sheet_warnings(cycle: Cycle) -> set[str]:
    ctx = CheckContext(cycle, memory_knowledge(), StaticMachineRegistry([]), profile("mos"))
    return {
        cycle.operations[r.target.index].operation_number
        for r in check_process_sheets(ctx)
        if r.reason is Reason.SCHEDA_FORSE_MANCANTE and r.target.index is not None
    }


def test_no_missing_sheet_warning_on_the_fourteen_prints() -> None:
    """MG95: sulle stampe giuste nessuna «Scheda mancante». Prima scattava nella riga NOTE
    (005), nell'ispezione dell'area rivestita (040), in «non danneggiare i coatings» (065) e
    in «penetrant inspection is not required» (8d3c673c 140)."""
    for fingerprint, cycle in _cycles().items():
        assert _missing_sheet_warnings(cycle) == set(), fingerprint


def test_every_special_process_without_its_sheet_is_still_seen() -> None:
    """MG95 senza perdere niente: tolta la scheda alle operazioni di processo speciale delle
    14 stampe (attacco chimico, liquidi penetranti, lubrificante secco), l'avviso c'è sempre.
    Tra queste la 030 di c5ff3cd6, la scheda tolta della prova dal frontend."""
    seen = 0
    for fingerprint, cycle in _cycles().items():
        special = {
            op.operation_number
            for op in cycle.operations
            if op.process_sheet is not None and special_process(op.operation_description)
        }
        without = cycle.model_copy(
            update={
                "operations": [
                    op.model_copy(update={"process_sheet": None})
                    if op.operation_number in special
                    else op
                    for op in cycle.operations
                ]
            }
        )
        assert _missing_sheet_warnings(without) == special, fingerprint
        seen += len(special)
    assert seen == 20


def test_precautions_do_not_trigger_the_prudent_rule() -> None:
    """MG100: sulle 14 stampe la regola prudente (MG45) non scatta più per «non danneggiare»
    e «aree che non devono essere verniciate» (025 e 065 di c5ff3cd6 e della sua stampa
    giusta); le altre 37 operazioni con un divieto o un limite restano com'erano."""
    cycles = _cycles()
    for fingerprint in ("c5ff3cd6", "8bdb25d5"):
        ops = {op.operation_number: op for op in cycles[fingerprint].operations}
        assert not _has_rule(ops["025"]) and not _has_rule(ops["065"]), fingerprint
    assert sum(_has_rule(op) for cycle in cycles.values() for op in cycle.operations) == 37


def _v1_manual_sources() -> dict[str, set[tuple[str, str]]]:
    """Le righe «Manual» della tabella Fonti della v1 per ogni ciclo: (manuale, task)."""
    text = PRINTS.read_text("utf-8")
    parts = re.split(r"^### Ciclo (\w+)\n", text, flags=re.MULTILINE)
    found: dict[str, set[tuple[str, str]]] = {}
    for fingerprint, body in zip(parts[1::2], parts[2::2], strict=True):
        table = body.split("#### Fonti", 1)[1].split("####", 1)[0] if "#### Fonti" in body else ""
        rows = set()
        for line in table.splitlines():
            cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
            if len(cells) >= 5 and cells[1] == "Manual":
                rows.add((normalize_code(cells[2]), normalize_code(cells[4])))
        found[fingerprint] = rows
    return found


def test_the_sources_are_those_of_the_v1() -> None:
    """MG113 (3-12): come la v1, una fonte per ogni «<manuale> TASK/SUBTASK <codice>» della
    riga NOTE: il manuale del motore e l'SPM, ognuno con il suo task. Prima la v2 aveva solo
    il manuale del piè di pagina, in 5 stampe con il task dell'SPM. I cicli senza coppie nella
    riga NOTE restano come prima (il task della nota in testata; la v1 ne mostra la sezione)."""
    cycles = _cycles()
    compared = 0
    for fingerprint, v1 in _v1_manual_sources().items():
        if not v1:
            continue
        v2 = {
            (normalize_code(s.manual), normalize_code(s.task or ""))
            for s in cycles[fingerprint].sources
        }
        if fingerprint == "8d3c673c":  # la v1 scrive solo la sezione del task della testata
            v2 = {(manual, task[: len("00-00-00")]) for manual, task in v2}
        assert v2 == v1, fingerprint
        compared += 1
    assert compared == 10  # 3 DR senza manuali; 298bc28e: nella v1 il caricamento era fallito


def test_the_header_task_rule_still_uses_only_the_header_note() -> None:
    """MG36 con MG113: il task della testata è quello della nota in testata. Con i task della
    riga NOTE la regola darebbe 4 falsi errori sulle 14 stampe (e uno solo vero): resta il
    solo errore noto che trova oggi."""
    found = {
        fingerprint: {
            op.operation_number for op in cycle.operations if header_task_mismatch(cycle, op)
        }
        for fingerprint, cycle in _cycles().items()
    }
    assert {key: ops for key, ops in found.items() if ops} == {"38960731": {"030"}}


def test_the_operation_type_comes_from_the_header_note() -> None:
    """Come la v1 nella riga in alto: il tipo di operazione è la nota in testata senza codici
    (task, richieste «S00/00000»); senza testo resta vuoto."""
    types = {fingerprint: cycle.operation_type for fingerprint, cycle in _cycles().items()}
    assert types["c5ff3cd6"] == "APPL. LUBRIFIC. SECCO"
    assert types["04ecaabe"] == "BLENDING"
    assert types["22f586bb"] == "BLENDING DIFETT"
    assert types["298bc28e"] == "RIMOZ. METALLO IN RILIEVO"
    assert types["8d3c673c"] is None


def test_the_sp_orig_task_without_a_sheet_is_a_task_code_like_the_v1() -> None:
    """Come la v1 (colonna Task code): il codice SP.ORIG. di un'operazione senza scheda è un
    task citato e si controlla; con la scheda resta il task della scheda."""
    cycles = _cycles()
    for fingerprint, cycle in cycles.items():
        for op in cycle.operations:
            codes = [normalize_code(code) for code in op.task_codes]
            if op.original_task and op.process_sheet is None:
                assert normalize_code(op.original_task) in codes, (fingerprint, op)
            elif op.process_sheet is not None:
                assert op.process_sheet.model_dump().get("sp_orig") not in op.task_codes
    lubricant = {op.operation_number: op for op in cycles["8bdb25d5"].operations}
    assert lubricant["040"].task_codes == ["70-43-31-640-803"]


def test_the_sp_orig_next_to_the_tooling_heading_is_not_lost() -> None:
    """La colonna SP.ORIG. finita sulla riga «* ATTREZZATURA PREVISTA *»: prima si perdeva
    con la riga (la v1 la legge: errore sul task code in quella operazione)."""
    found = [
        (fingerprint, op.operation_number)
        for fingerprint, cycle in _cycles().items()
        for op in cycle.operations
        if op.original_task == "70-60-00-350-005"
    ]
    assert len(found) == 2
    assert all(number == "030" for _, number in found)


def test_the_sp_orig_with_manual_and_section_is_read_whole() -> None:
    """«SP.ORIG. <manuale> 70-43-31»: il task della scheda è manuale e sezione, non il solo
    codice del manuale."""
    sheet = next(
        op.process_sheet for op in _cycles()["8bdb25d5"].operations if op.operation_number == "030"
    )
    assert sheet is not None
    parts = sheet.model_dump()["sp_orig"].split()
    assert len(parts) == 2
    assert parts[1] == "70-43-31"


def test_an_empty_sheet_row_is_a_warning_that_says_so() -> None:
    """La riga SCHEDA c'è ma il codice è vuoto (stampa «con errori» del 3-12): Warning come
    la P6 (deciso dall'utente il 3-12), con un testo che dice che la riga è vuota."""
    text = PRINTS.read_text("utf-8")
    body = re.split(r"^### Testo originale 8bdb25d5\n", text, flags=re.MULTILINE)[1]
    body = body.split("\n### ", 1)[0]
    pages = re.findall(r"```text\n(.*?)```", body, flags=re.DOTALL)
    pages = [
        re.sub(r"^(SCHEDA : )(\S+)", lambda m: m[1] + " " * len(m[2]), page, flags=re.M)
        for page in pages
    ]
    pdf = PdfDocument(
        name="vuota.pdf",
        sha256="0" * 64,
        size_bytes=1,
        pages=tuple(PdfPage(number=n, text=page) for n, page in enumerate(pages, start=1)),
    )
    cycle = parse_pvrm320_report(pdf)
    op = next(op for op in cycle.operations if op.operation_number == "030")
    assert op.process_sheet is None
    assert op.sheet_row_empty
    assert op.task_codes == []  # lo SP.ORIG. della riga SCHEDA resta della scheda
    ctx = CheckContext(cycle, memory_knowledge(), StaticMachineRegistry([]), profile("mos"))
    results = [r for r in check_process_sheets(ctx) if r.target.index is not None]
    found = next(r for r in results if cycle.operations[r.target.index].operation_number == "030")
    assert found.verdict is Verdict.WARNING
    assert found.reason is Reason.SCHEDA_FORSE_MANCANTE
    assert "riga SCHEDA" in found.rationale and "vuoto" in found.rationale


def test_the_list_point_warning_only_on_a_known_error() -> None:
    """MG149 (7-12) e MG181 (11-12, QA): il confronto punto per punto tra le lingue. Nelle stampe
    vere dopo la parentesi a volte manca lo spazio («1)SONO», «(1)INDICATIONS»): ora i punti si
    leggono anche così. Sulle 14 stampe un solo avviso, sull'errore noto della 050 di f355dc3c
    («sono ammesse cricche» contro «indications less than 0.015 inch»)."""
    from cycle_validation.checks.languages import point_mismatches

    found = {
        (fingerprint[:8], operation.operation_number): point_mismatches(
            operation.operation_description or ""
        )
        for fingerprint, cycle in _cycles().items()
        for operation in cycle.operations
    }
    assert {key: value for key, value in found.items() if value} == {
        ("f355dc3c", "050"): ["punto 1: valori solo in inglese (0.015)"]
    }


def test_numbers_and_the_opposite_phrase_are_said_together() -> None:
    """MG181 (QA, 11-12): nella 030 di f355dc3c i numeri diversi e «rugosità … differenti»
    contro «maintain … roughness» stanno nella stessa frase (la cella ne mostra una sola)."""
    settings = load_settings(None).agent
    cycle = _cycles()["f355dc3c"]
    ctx = CheckContext(cycle, memory_knowledge(), StaticMachineRegistry([]), profile("mos"))
    _, immediate = plan_operation_checks(ctx, settings, "s")
    index = next(i for i, op in enumerate(cycle.operations) if op.operation_number == "030")
    [result] = [r for r in immediate if r.target.index == index]
    assert result.reason is Reason.INCOERENZA_LINGUE
    assert result.rationale.startswith("Numeri diversi (italiano → inglese: 30 → 10, 0,5 → 1,5)")
    assert "l'italiano dice «diverso», l'inglese «uguale»" in result.rationale


def test_the_final_inspection_is_not_applicable_without_the_model() -> None:
    """MG177 (11-12, e9b74c84 060): il collaudo finale con la checklist di qualità è N/A dal
    codice. Sulle 14 stampe è solo l'ultima operazione, e mai un'operazione con un errore
    noto."""
    from cycle_validation.checks.operation import is_final_inspection

    known = load_known_errors(ROOT / "eval" / "errori-noti.yaml").cicli
    settings = load_settings(None).agent
    for fingerprint, cycle in _cycles().items():
        final = [op.operation_number for op in cycle.operations if is_final_inspection(op)]
        assert final in ([], [cycle.operations[-1].operation_number]), fingerprint
        entry = known.get(fingerprint)
        errors = set(entry.errori) if entry is not None else set()
        assert not set(final) & errors, fingerprint
    cycle = _cycles()["e9b74c84"]
    ctx = CheckContext(cycle, memory_knowledge(), StaticMachineRegistry([]), profile("mos"))
    jobs, immediate = plan_operation_checks(ctx, settings, "s")
    [last] = [r for r in immediate if r.target.index == len(cycle.operations) - 1]
    assert last.reason is Reason.FUORI_TEMA and last.verdict is Verdict.NON_APPLICABILE
    assert all(job.index != len(cycle.operations) - 1 for job in jobs)


def test_the_identification_without_limits_is_not_applicable_without_the_model() -> None:
    """MG180 (11-12, QA): il prelievo e l'identificazione del pezzo, senza limiti, task né P/N
    ammessi, è N/A dal codice (il modello diceva «il manuale non basta»). Le 010 con i limiti
    (gli errori noti di 3896, f355, 5ff1, 22f5) o con l'elenco dei P/N vanno ancora al modello."""
    from cycle_validation.checks.operation import is_identification

    known = load_known_errors(ROOT / "eval" / "errori-noti.yaml").cicli
    hits = {
        (fingerprint[:4], op.operation_number)
        for fingerprint, cycle in _cycles().items()
        for op in cycle.operations
        if is_identification(op)
    }
    assert hits == {
        ("22f5", "005"),
        ("298b", "010"),
        ("4e64", "010"),
        ("8bdb", "010"),
        ("8d3c", "020"),
        ("c5ff", "010"),
    }
    for fingerprint, cycle in _cycles().items():
        entry = known.get(fingerprint)
        errors = set(entry.errori) if entry is not None else set()
        assert (
            not {op.operation_number for op in cycle.operations if is_identification(op)} & errors
        )
    settings = load_settings(None).agent
    cycle = _cycles()["4e64d49a"]
    ctx = CheckContext(cycle, memory_knowledge(), StaticMachineRegistry([]), profile("mos"))
    jobs, immediate = plan_operation_checks(ctx, settings, "s")
    index = next(i for i, op in enumerate(cycle.operations) if op.operation_number == "010")
    [result] = [r for r in immediate if r.target.index == index]
    assert result.reason is Reason.FUORI_TEMA and result.verdict is Verdict.NON_APPLICABILE
    assert all(job.index != index for job in jobs)


def test_the_survey_intake_is_not_applicable_without_the_model() -> None:
    """MG192 (QA): la «presa in carico da perizia» è N/A dal codice, senza sessione del
    modello. C'è in tutte le 14 stampe e non è mai un errore noto."""
    from cycle_validation.checks.operation import SURVEY_INTAKE_NOTE, is_survey_intake

    known = load_known_errors(ROOT / "eval" / "errori-noti.yaml").cicli
    settings = load_settings(None).agent
    for fingerprint, cycle in _cycles().items():
        hits = [i for i, op in enumerate(cycle.operations) if is_survey_intake(op)]
        assert len(hits) == 1, fingerprint
        [index] = hits
        entry = known.get(fingerprint)
        errors = set(entry.errori) if entry is not None else set()
        assert cycle.operations[index].operation_number not in errors, fingerprint
        ctx = CheckContext(cycle, memory_knowledge(), StaticMachineRegistry([]), profile("mos"))
        jobs, immediate = plan_operation_checks(ctx, settings, "s")
        [result] = [r for r in immediate if r.target.index == index]
        assert result.reason is Reason.FUORI_TEMA, fingerprint
        assert result.verdict is Verdict.NON_APPLICABILE
        assert result.rationale == SURVEY_INTAKE_NOTE
        assert all(job.index != index for job in jobs)


def test_the_note_with_only_the_sources_does_not_go_to_the_model() -> None:
    """MG178 (11-12, QA): la riga NOTE «raccordatura secondo: task …» dava a volte «verifiche
    in disaccordo». Ora N/A dal codice, con una frase sua nella cella; le NOTE lunghe o con un
    task che non è delle fonti (298bc28e 005, errore noto) vanno ancora al modello."""
    from cycle_validation.checks.operation import is_note_with_sources
    from cycle_validation.report.messages import message

    notes = {
        fingerprint[:4]
        for fingerprint, cycle in _cycles().items()
        for op in cycle.operations
        if is_note_with_sources(cycle, op)
    }
    assert notes == {"04ec", "2d72", "3896", "4e64", "5ff1", "e9b7", "f355"}
    settings = load_settings(None).agent
    cycle = _cycles()["e9b74c84"]
    ctx = CheckContext(cycle, memory_knowledge(), StaticMachineRegistry([]), profile("mos"))
    _, immediate = plan_operation_checks(ctx, settings, "s")
    [note] = [r for r in immediate if r.target.index == 0]
    assert note.reason is Reason.FUORI_TEMA
    assert message(note).startswith("Nota con le fonti del ciclo: niente da confrontare")


def test_numbers_and_a_reversed_limit_are_said_together() -> None:
    """MG178 (11-12, QA): nella 050 della stampa A1 dello stadio 6 l'inglese cambia un numero
    (4X → 2X) e dice «over» dove l'italiano dice «minori di» (con il valore convertito tra
    parentesi). La cella mostra una frase sola: tutte e due le cose stanno lì."""
    from cycle_validation.report.messages import message

    settings = load_settings(None).agent
    [fingerprint] = [key for key in _cycles() if key.startswith("3896")]
    cycle = _cycles()[fingerprint]
    ctx = CheckContext(cycle, memory_knowledge(), StaticMachineRegistry([]), profile("mos"))
    _, immediate = plan_operation_checks(ctx, settings, "s")
    index = next(i for i, op in enumerate(cycle.operations) if op.operation_number == "050")
    [found] = [r for r in immediate if r.target.index == index]
    assert found.reason is Reason.INCOERENZA_LINGUE
    shown = message(found)
    assert "4 → 2" in shown and "limite al contrario" in shown and "MINORI DI 0,38" in shown


def test_the_visual_check_of_an_earlier_operation_keeps_the_known_errors() -> None:
    """MG186: sulle 14 stampe il «controllo visivo … effettuata in OP.25» sono solo le tre 035.
    Quella di 298b è un errore noto: la trova il codice tra le lingue (MG47) prima del modello,
    e MG186 cambia solo il «non basta» del modello."""
    from cycle_validation.checks.operation import _language_difference, checked_earlier_operation

    hits = {
        (fingerprint[:4], op.operation_number): op
        for fingerprint, cycle in _cycles().items()
        for op in cycle.operations
        if checked_earlier_operation(op)
    }
    assert set(hits) == {("298b", "035"), ("4e64", "035"), ("e9b7", "035")}
    assert _language_difference(hits["298b", "035"])
