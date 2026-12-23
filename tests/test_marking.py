"""MG213-MG215 (scelte dell'utente, 22-12): il conto del manuale comunque sia scritta la nota, e
la marcatura EJ200 confrontata con la RDR. Codici e testi inventati."""

import re
from dataclasses import replace
from pathlib import Path

import pytest
from test_missing_details import run

from cycle_validation.checks import marking
from cycle_validation.checks.base import CheckContext, make_result
from cycle_validation.checks.marking import _answer, with_marking
from cycle_validation.checks.task_code import check_task_codes
from cycle_validation.config import AgentSettings, load_profile
from cycle_validation.domain.check import CheckName, CheckResult, Reason, Target, Verdict
from cycle_validation.domain.cycle import Cycle, Operation, Source
from cycle_validation.errors import SourceUnavailableError
from cycle_validation.extract.data_module import DataModule
from cycle_validation.kb.ej200 import _hits
from cycle_validation.kb.memory import IndexedKnowledgeBase
from cycle_validation.kb.port import CodeHit, DocumentInfo
from cycle_validation.report.legacy_payload import feedback_text
from cycle_validation.resolve.civil import cited_documents
from cycle_validation.services.machines import StaticMachineRegistry
from cycle_validation.verdict.final_rules import apply_final_rules

# --- MG213: 0,31 mm = 1,25 × 0,25 mm

DEPTH_DOCUMENT = "Blend to a depth of 1.25 times the depth of the damage.\nDamage depth 0.25 mm.\n"


@pytest.mark.parametrize(
    "note",
    [
        "Profondità massima assoluta 0,31 mm non scritta",
        "Profondità massima 0,31 mm: testo la dà come 1,25 × difetto 0,25 mm",
        "Profondità massima 0,31 mm non esplicita; testo indica 1,25 volte profondità difetto",
    ],
)
def test_the_sum_is_recognised_however_the_note_is_written(
    note: str, tmp_path: Path, repo_root: Path
) -> None:
    def verdict(value: str, text: str = DEPTH_DOCUMENT) -> CheckResult:
        said, description = note.replace("0,31", value), f"PROFONDITÀ MASSIMA {value} MM"
        return run(said, tmp_path, repo_root, description=description, document_text=text)

    good = verdict("0,31")
    assert good.verdict is Verdict.CORRETTO
    assert feedback_text(good).endswith("Calcolo del manuale: 1,25 × 0,25 mm = 0,31 mm.")
    for wrong in ("0,35", "0,41", "0,13"):
        assert verdict(wrong).verdict is Verdict.WARNING


def test_the_sum_does_not_hide_another_value_and_a_lens_is_not_a_factor(
    tmp_path: Path, repo_root: Path
) -> None:
    both = run(
        "Profondità massima 0,31 mm e rugosità 0,8 micron non scritte",
        tmp_path,
        repo_root,
        description="PROFONDITÀ MASSIMA 0,31 MM, RUGOSITÀ 0,8 MICRON",
        document_text=DEPTH_DOCUMENT,
    )
    assert both.verdict is Verdict.WARNING
    lens = run(
        "Profondità massima 2,5 mm non scritta",
        tmp_path,
        repo_root,
        description="PROFONDITÀ MASSIMA 2,5 MM",
        document_text="Check the depth with a 10x magnifying lens.\nDamage depth 0.25 mm.\n",
    )
    assert lens.verdict is Verdict.WARNING


# --- MG215: la marcatura

NUMBER = "XY00012R"
MARK = f"MARCARE IL SEGUENTE NUMERO: {NUMBER} METODO: VIBROPENNA PROFONDITÀ MASSIMA 0,15 MM"
ASKED = "Parts to be marked with RDR No.: Yes"


def _ctx(
    tmp_path: Path, repo_root: Path, description: str, asked: str = ASKED, kind: str = "RDR"
) -> CheckContext:
    path = tmp_path / "rdr.md"
    path.write_text(
        f"<!-- page 1 -->\nREPAIR REPORT {NUMBER}-01\nBrush\n<!-- page 2 -->\nBlend.\n{asked}\n",
        "utf-8",
    )
    document = DocumentInfo(key=f"{NUMBER}-01", code=NUMBER, kind=kind, path=path, version="01")
    kb = IndexedKnowledgeBase("prova", documents=[document], aliases={document.key: [NUMBER]})
    marking = CodeHit(key="ZZ-1", kind="EF", page=3, written="E2-A-1", marking=True)
    other = CodeHit(key="ZZ-1", kind="EF", page=3, written="E2-A-2")
    where = {"E2-A-1": [marking], "E2-A-2": [other]}
    kb.codes_elsewhere = lambda patterns, skip: {c: where.get(c, []) for c in patterns}  # type: ignore[attr-defined]
    cycle = Cycle(
        engine_model="EJ200",
        sources=[Source(manual=NUMBER)],
        operations=[
            Operation(
                operation_number="070", operation_description=description, task_codes=["E2-A-1"]
            )
        ],
    )
    profile = load_profile("ej200", repo_root / "config" / "profiles")
    return CheckContext(cycle, kb, StaticMachineRegistry([]), profile)


def _result(ctx: CheckContext, reason: Reason = Reason.EVIDENZA_NON_TROVATA) -> CheckResult:
    row = make_result(
        CheckName.OPERATION_DESCRIPTION,
        Target.operation(0, ctx.cycle.operations[0]),
        reason,
        "Il testo non parla della marcatura.",
    )
    (codes,) = check_task_codes(ctx)
    rows = apply_final_rules(ctx.cycle, [*with_marking(ctx, [row]), codes], RULES)
    return rows[0]


RULES = AgentSettings().final_rules


def test_the_right_number_asked_by_the_report_is_ok(tmp_path: Path, repo_root: Path) -> None:
    ctx = _ctx(tmp_path, repo_root, MARK)
    result = _result(ctx)
    assert feedback_text(result) == (
        f"No errors found. Trovato in {NUMBER}-01, pag. 1; {NUMBER}-01, pag. 2. "
        "Da guardare a mano: profondità max 0,15 mm."
    )
    # MG232 (chiesto dall'utente, 23-12): la cella dei codici dice cosa risponde la RDR
    (codes,) = check_task_codes(ctx)
    assert codes.verdict is Verdict.CORRETTO
    assert feedback_text(codes, headings=True) == (
        "No errors found. La RDR chiede la marcatura: YES (pag. 2)."
    )
    assert "E2-A-1" in codes.rationale  # nel report restano i codici e dove stanno


def test_a_document_that_stops_answering_leaves_the_result(
    tmp_path: Path, repo_root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """La RDR si legge, poi la conoscenza non risponde più mentre si cercano i valori."""
    ctx = _ctx(tmp_path, repo_root, MARK)
    row = make_result(
        CheckName.OPERATION_DESCRIPTION,
        Target.operation(0, ctx.cycle.operations[0]),
        Reason.EVIDENZA_NON_TROVATA,
        "Il testo non parla della marcatura.",
    )
    answers = [cited_documents(ctx.cycle, ctx.kb, ctx.profile.document_order)]

    def once(*_: object) -> list[DocumentInfo]:
        if not answers:
            raise SourceUnavailableError("la conoscenza non risponde")
        return answers.pop()

    monkeypatch.setattr(marking, "cited_documents", once)
    assert with_marking(ctx, [row]) == [row]


def test_the_limits_are_in_the_data_module(tmp_path: Path, repo_root: Path) -> None:
    """MG261: con il data module caricato la profondità non è più «da guardare a mano»."""
    code = "E2-A-11-22-33-00A-444A-D"

    def cell(text: str) -> str:
        ctx = _ctx(tmp_path, repo_root, MARK)
        ctx.cycle.operations[0].task_codes = [code]
        return feedback_text(_result(replace(ctx, data_modules=(DataModule(code, 1, text=text),))))

    good = cell("Vibrating pencil: maximum depth 0.15 mm (0.006 in).")
    assert good.endswith("Scritto nel data module: profondità max 0,15 mm."), good
    assert "Da guardare a mano" not in good
    assert cell("Maximum depth 0.10 mm.").endswith("Da guardare a mano: profondità max 0,15 mm.")


def test_a_code_of_another_job_is_still_a_warning(tmp_path: Path, repo_root: Path) -> None:
    ctx = _ctx(tmp_path, repo_root, MARK)
    ctx.cycle.operations[0].task_codes.append("E2-A-2")
    (codes,) = check_task_codes(ctx)
    assert codes.reason is Reason.CODICE_IN_ALTRO_DOCUMENTO
    assert feedback_text(codes) == (
        f"Warning: [da guardare] Codici non scritti in {NUMBER}: controlla che siano giusti."
    )


@pytest.mark.parametrize(
    "asked",
    ["Parts to be marked with RDR\nNo ☒ Yes ☐ No", "Parts to be marked with RDR No\n| Yes |"],
)
def test_the_answer_on_the_next_line(asked: str, tmp_path: Path, repo_root: Path) -> None:
    assert _result(_ctx(tmp_path, repo_root, MARK, asked)).reason is Reason.VERIFICATO


FAR = "YES\nParts to be marked with RDR No.:\nFuture arising: NO\nExpiry:"


@pytest.mark.parametrize(
    ("text", "rows", "expected"),
    [
        # C3 080 (22-12): nel testo dell'ingestion il primo «NO» dopo è di un'altra domanda
        (FAR, ["2 Parts to be marked with RDR No.: YES", "Future arising: NO"], Reason.VERIFICATO),
        (FAR, ["Parts to be marked with RDR No.: NO"], Reason.MARCATURA_NON_RICHIESTA),
        # un «No» del testo si controlla sul PDF
        ("Parts to be marked with RDR No.: NO", [f"{ASKED}"], Reason.VERIFICATO),
        # la risposta non c'è nemmeno lì, o il PDF non si trova: come prima
        (FAR, ["Parts to be marked with RDR No.:", "Future arising: NO"], Reason.GIA_SEGNALATO),
        (FAR, None, Reason.GIA_SEGNALATO),
        ("Parts to be marked with RDR No.: Life limited: NO", None, Reason.GIA_SEGNALATO),
    ],
)
def test_the_answer_is_read_on_the_original_page(
    text: str, rows: list[str] | None, expected: Reason, tmp_path: Path, repo_root: Path
) -> None:
    ctx = _ctx(tmp_path, repo_root, MARK, text)
    asked: list[int] = []

    def page_rows(document: DocumentInfo, page: int) -> list[str] | None:
        asked.append(page)
        return rows

    ctx.kb.page_rows = page_rows  # type: ignore[attr-defined]
    assert _result(ctx).reason is expected
    assert set(asked) == {2}


def test_a_different_number_is_an_error(tmp_path: Path, repo_root: Path) -> None:
    for wrong in ("XY00013R", "XY0012R", "XY00012S"):
        ctx = _ctx(tmp_path, repo_root, MARK.replace(NUMBER, wrong))
        assert feedback_text(_result(ctx)) == (
            f"Error found: Numero da marcare diverso: nel ciclo {wrong}, nella RDR {NUMBER} "
            "(pag. 1)."
        )
        (codes,) = check_task_codes(ctx)
        assert codes.reason is Reason.CODICE_IN_ALTRO_DOCUMENTO


def test_a_report_that_says_no_is_a_warning(tmp_path: Path, repo_root: Path) -> None:
    ctx = _ctx(tmp_path, repo_root, MARK, "Parts to be marked with RDR No: No")
    assert feedback_text(_result(ctx)) == (
        f"Warning: [da guardare] La RDR {NUMBER} dice di non marcare il pezzo (pag. 2): "
        "controlla se l'operazione serve."
    )
    (codes,) = check_task_codes(ctx)
    assert feedback_text(codes) == (
        "Warning: [da guardare] La RDR dice di non marcare il pezzo: NO (pag. 2)."
    )


@pytest.mark.parametrize(
    ("description", "asked", "kind"),
    [
        (MARK, "Marking not described", "RDR"),  # la scritta non c'è
        (MARK, "Parts to be marked with RDR No", "RDR"),  # senza risposta: «No» è il numero
        (MARK, "Parts to be marked with RDR No  Yes  No", "RDR"),  # caselle perse
        (MARK, "Parts to be marked with RDR No\nLife limited: No", "RDR"),  # un'altra domanda
        (MARK, "Parts to be marked with RDR\nNo", "RDR"),  # il titolo va a capo
        ("MARCARE IL NUMERO DEL PEZZO", ASKED, "RDR"),  # il ciclo non scrive il numero
        ("MARCARE P/N XY00013R", ASKED, "RDR"),  # è il numero del pezzo
        (MARK, ASKED, "RN"),  # non è una RDR
    ],
)
def test_what_is_not_clear_changes_nothing(
    description: str, asked: str, kind: str, tmp_path: Path, repo_root: Path
) -> None:
    ctx = _ctx(tmp_path, repo_root, description, asked, kind)
    result = _result(ctx)
    assert result.reason is Reason.GIA_SEGNALATO  # come prima: il Warning resta sui codici
    (codes,) = check_task_codes(ctx)
    if description == MARK and kind == "RDR":  # MG232: il numero torna, la risposta non si legge
        assert codes.reason is Reason.MARCATURA_NON_LETTA
        assert feedback_text(codes) == (
            "Warning: [da guardare] La voce della marcatura nella RDR non si legge: "
            "guardala sul PDF."
        )
    else:
        assert codes.reason is Reason.CODICE_IN_ALTRO_DOCUMENTO


def test_the_visual_check_after_the_marking_and_an_error_stay(
    tmp_path: Path, repo_root: Path
) -> None:
    visual = _ctx(tmp_path, repo_root, f"CONTROLLO VISIVO DELLA MARCATURA {NUMBER}")
    assert _result(visual).reason is Reason.EVIDENZA_NON_TROVATA
    ctx = _ctx(tmp_path, repo_root, MARK)
    assert _result(ctx, Reason.ERRORE_TECNICO).reason is Reason.ERRORE_TECNICO
    assert _result(ctx, Reason.INCOERENZA_LINGUE).reason is Reason.INCOERENZA_LINGUE


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        (" | Yes |", True),
        (": NO", False),
        ("☒ Yes ☐ No", True),
        ("☐ Yes ☒ No", False),
        ("Yes ☐ No ☒", False),
        ("Yes [X] No [ ]", True),
        ("Yes X No", True),
        ("Yes No", None),
        ("☐ Yes ☐ No", None),
        ("Serial No. 12", None),
        ("", None),
    ],
)
def test_yes_or_no(text: str, expected: bool | None) -> None:
    assert _answer(text) is expected


def test_the_catalogue_says_if_the_code_is_about_marking() -> None:
    patterns = {"AA-1": re.compile("aa-1"), "BB-2": re.compile("bb-2")}
    text = "Part marking\nrefer to AA-1\n" + "x\n" * 8 + "Remove tool marks\nrefer to BB-2\n"
    assert {code: marking for code, _, _, marking in _hits(text, patterns)} == {
        "AA-1": True,
        "BB-2": False,
    }
