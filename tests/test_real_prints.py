"""Le regole del codice sul testo vero delle 14 stampe della v1 (27-11 notte).

`docs/CONFRONTO_V1_14_CICLI.md` ha il testo originale delle stampe (permesso dal responsabile
dell'utente, 27-11). Qui si legge con il parser della v2 e si fanno i controlli della
descrizione decisi dal codice, senza modello e senza manuali: numeri, limiti e azioni tra le
lingue, lo stesso DR in tutto il ciclo. Ogni ERRATO deve essere un errore noto
(`eval/errori-noti.yaml`): sulle stampe giuste nessuno. Così una regola nuova si prova sulle
stampe vere prima di una campagna. Nel file di test solo impronte e numeri di operazione."""

import re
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
PRINTS = ROOT / "docs" / "CONFRONTO_V1_14_CICLI.md"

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


def _cycles() -> dict[str, Cycle]:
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
