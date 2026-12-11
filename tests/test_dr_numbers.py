"""Il numero del DR citato nella stampa (27-11 notte): lo stesso in tutto il ciclo (MG76) e la
procedura del DR trovata anche senza serial number (MG50). Numeri inventati."""

from pathlib import Path

from kb_fixtures import memory_knowledge, profile
from pdf_factory import synthetic_cycle_pdf

from cycle_validation.checks.base import CheckContext
from cycle_validation.checks.dr_recommendation import (
    DR_PROCEDURE_KIND,
    cited_dr_numbers,
    dr_documents,
    dr_number_mismatches,
)
from cycle_validation.domain.check import CheckName, Reason
from cycle_validation.domain.cycle import Cycle, Operation
from cycle_validation.kb.port import DocumentInfo, DrRecommendation, dr_recommendations
from cycle_validation.resolve.dr import (
    DrSelectors,
    serial_from_dr_number,
    with_serial_from_dr_number,
)
from cycle_validation.services.machines import StaticMachineRegistry

# numeri di DR inventati, scritti in due pezzi (nel diff niente numeri di 6 o più cifre)
DR_A, DR_B, DR_C = "9100" + "0001", "9100" + "0002", "9100" + "0009"
OTHER = "5555" + "5555"

PROCEDURE = DocumentInfo(key="DR_" + DR_A, path=Path("dr.txt"), code=DR_A, kind=DR_PROCEDURE_KIND)


class Kb:
    """Conoscenza con una procedura DR e le recommendation di un serial number."""

    def __init__(self, reference: str = DR_A) -> None:
        self.reference = reference
        self.base = memory_knowledge()

    def find_manuals(self, name: str) -> list[DocumentInfo]:
        return [PROCEDURE] if name.strip() == DR_A else []

    def find_dr_recommendations(self, serial_number: str) -> list[DrRecommendation]:
        return [
            DrRecommendation(
                serial_number=serial_number,
                conditions=(1,),
                procedure="Repair",
                reference=self.reference,
            )
        ]

    def __getattr__(self, name: str) -> object:
        return getattr(self.base, name)


def cycle(*descriptions: str) -> Cycle:
    return Cycle(
        operations=[
            Operation(operation_number=f"{10 * (n + 1):03d}", operation_description=text)
            for n, text in enumerate(descriptions)
        ]
    )


def ctx(c: Cycle, kb: object, serial: str | None = None) -> CheckContext:
    selectors = DrSelectors(serial_number=serial, conditions=(1,)) if serial else None
    return CheckContext(c, kb, StaticMachineRegistry([]), profile("dr"), selectors)  # type: ignore[arg-type]


def test_cited_numbers() -> None:
    assert cited_dr_numbers(f"SECONDO D.R. CASE #{DR_A}. VEDI DR N. {DR_B}") == [
        DR_A,
        DR_B,
    ]
    assert cited_dr_numbers("REGISTRARE P/N E S/N") == []


def test_an_operation_citing_another_dr_is_errato() -> None:
    # senza serial: vale il primo DR citato (di solito nella 005)
    c = cycle(
        f"CONFORME ALLA D.R. CASE #{DR_A}.", "PULIRE", f"RACCORDARE SECONDO D.R. CASE #{DR_B}."
    )
    found = dr_number_mismatches(ctx(c, Kb()))
    assert list(found) == [2] and DR_B in found[2] and "citato per primo" in found[2]
    same = cycle(f"CONFORME ALLA D.R. CASE #{DR_A}.", f"SECONDO D.R. CASE #{DR_A}.")
    assert dr_number_mismatches(ctx(same, Kb())) == {}


def test_with_the_serial_the_dr_of_the_recommendations_decides() -> None:
    # il DR delle recommendation (campo `reference`, P14) vale più del primo citato
    c = cycle(f"SECONDO D.R. CASE #{DR_B}.", f"SECONDO D.R. CASE #{DR_A}.")
    found = dr_number_mismatches(ctx(c, Kb(), serial="SN-TEST-01"))
    assert list(found) == [0] and "recommendation" in found[0]
    # una `reference` con altre cifre attorno (revisione) vale lo stesso
    assert (
        dr_number_mismatches(ctx(cycle(f"D.R. CASE #{DR_A}"), Kb(DR_A + "01"), "SN-TEST-01")) == {}
    )
    # recommendation di un altro DR: si torna al primo citato, niente ERRATO su tutto il ciclo
    other = cycle(f"D.R. CASE #{DR_A}", f"D.R. CASE #{DR_A}")
    assert dr_number_mismatches(ctx(other, Kb(OTHER), "SN-TEST-01")) == {}


def test_without_serial_the_procedure_comes_from_the_number_in_the_print() -> None:
    # MG50: prima, senza serial number, la procedura della D.R. non arrivava mai al modello
    c = cycle(f"CONFORME ALLA D.R. CASE #{DR_A}.", "PULIRE")
    assert dr_documents(Kb(), None, c) == [PROCEDURE]  # type: ignore[arg-type]
    assert dr_documents(Kb(), None) == []  # type: ignore[arg-type]
    assert dr_documents(Kb(), None, cycle(f"D.R. CASE #{DR_C}")) == []  # type: ignore[arg-type]


# --- MG161: il serial number dal numero del DR, se la stampa non ha «S/N» ----------------


def _rec(
    serial: str, reference: str | None, conditions: tuple[int, ...] = (1,)
) -> DrRecommendation:
    return DrRecommendation(
        serial_number=serial, conditions=conditions, procedure="Repair", reference=reference
    )


def test_the_serial_comes_from_the_recommendations_of_the_cited_dr() -> None:
    recommendations = [
        _rec("AAAA1CCC", DR_A, (1,)),
        _rec("AAAA1CCC", f"DR {DR_A}-01", (2,)),  # con la revisione attorno
        _rec("BBBB2DDD", DR_B),
    ]
    assert serial_from_dr_number([DR_A, DR_B], recommendations) == "AAAA1CCC"
    assert serial_from_dr_number([DR_B], recommendations) == "BBBB2DDD"


def test_no_serial_when_the_dr_has_more_serials_or_none() -> None:
    two = [_rec("AAAA1CCC", DR_A), _rec("BBBB2DDD", DR_A)]
    assert serial_from_dr_number([DR_A], two) is None
    assert serial_from_dr_number([DR_C], two) is None
    assert serial_from_dr_number([], two) is None
    # un riferimento con poche cifre non basta per dire che è lo stesso DR
    assert serial_from_dr_number([DR_A], [_rec("AAAA1CCC", "DR-01")]) is None


def test_a_serial_given_or_found_with_s_n_is_kept() -> None:
    def never() -> list[DrRecommendation]:
        raise AssertionError("non serve leggere le recommendation")

    given = DrSelectors("CCCC3EEE", (1,))
    assert with_serial_from_dr_number(given, [DR_A], never) is given
    empty = DrSelectors(None, (1,))
    assert with_serial_from_dr_number(empty, [], never) is empty
    found = with_serial_from_dr_number(empty, [DR_A], lambda: [_rec("AAAA1CCC", DR_A)])
    assert found == DrSelectors("AAAA1CCC", (1,))


def test_the_knowledge_lists_all_recommendations() -> None:
    kb = memory_knowledge()
    assert len(dr_recommendations(kb)) == kb.stats()["recommendation_dr"] == 3
    assert dr_recommendations(object()) == []


def test_a_dr_without_s_n_is_validated_with_the_serial_of_its_dr(tmp_path: Path) -> None:
    from support import example_cycle, make_deps

    from cycle_validation.kb.memory import IndexedKnowledgeBase
    from cycle_validation.pipeline import RunRequest, run_validation

    base = memory_knowledge()
    kb = IndexedKnowledgeBase(
        "dr-numero",
        documents=[PROCEDURE],
        dr_recommendations=[
            _rec("AAAA1CCC", DR_A),
            _rec("BBBB2DDD", DR_B),
        ],
        machine_tags=base.machine_tags(),
    )
    example = example_cycle()
    operation = example.operations[1]
    operation = operation.model_copy(
        update={
            "task_codes": [],
            "process_sheet": None,
            "operation_description": f"{operation.operation_description} D.R. CASE #{DR_A}.",
        }
    )
    c = example.model_copy(update={"sources": [], "operations": [operation]})
    path = tmp_path / "dr.json"
    path.write_text(c.model_dump_json(), encoding="utf-8")
    deps, _ = make_deps("dr", cycle_path=path)
    deps = type(deps)(**{**deps.__dict__, "kb": kb})
    pdf = synthetic_cycle_pdf(c)
    report = run_validation(RunRequest(pdf_bytes=pdf, selectors=DrSelectors(None, ())), deps)
    assert report.cycle.dr_record is not None
    assert report.cycle.dr_record["serial_number"] == "AAAA1CCC"
    assert report.meta.selectors["serial_source"] == "numero del DR"  # MG166
    (row,) = [item for item in report.results if item.check is CheckName.DR_RECOMMENDATION]
    assert row.reason is not Reason.DR_NON_VERIFICATA


# --- MG162: senza serial, il messaggio dice perché ----------------------------------------


def _dr_kb(*recommendations: DrRecommendation) -> object:
    from cycle_validation.kb.memory import IndexedKnowledgeBase

    return IndexedKnowledgeBase("dr", documents=[PROCEDURE], dr_recommendations=recommendations)


def _missing_serial_row(kb: object, *descriptions: str) -> str:
    from cycle_validation.checks.dr_recommendation import check_dr_recommendation

    (row,) = check_dr_recommendation(ctx(cycle(*descriptions), kb))
    assert row.reason is Reason.DR_NON_VERIFICATA
    return row.rationale


def test_without_serial_the_message_says_how_many_pieces_the_dr_has() -> None:
    kb = _dr_kb(_rec("AAAA1CCC", DR_A), _rec("BBBB2DDD", DR_A), _rec("CCCC3EEE", DR_A, (2,)))
    text = _missing_serial_row(kb, f"SECONDO D.R. CASE #{DR_A}.")
    assert text.startswith("Serial number non indicato: il DR citato ha recommendation per 3")
    assert "scrivi quello del pezzo" in text


def test_without_serial_the_message_says_the_dr_is_not_in_the_data() -> None:
    kb = _dr_kb(_rec("AAAA1CCC", DR_B))
    text = _missing_serial_row(kb, f"SECONDO D.R. CASE #{DR_A}.")
    assert "il DR citato non ha recommendation nei dati DR" in text
    # senza DR citato resta il messaggio di prima
    assert _missing_serial_row(kb, "PULIRE").startswith(
        "Serial number non indicato e non scritto nella stampa: recommendation DR non verificata"
    )


# --- MG183: con più serial, la condition sceglie il pezzo ----------------------------------


def _reject(serial: str, conditions: tuple[int, ...]) -> DrRecommendation:
    return DrRecommendation(
        serial_number=serial, conditions=conditions, procedure="Reject", reference=DR_A
    )


def test_the_condition_chooses_the_serial_when_only_one_piece_has_it() -> None:
    three = [
        _rec("AAAA1CCC", DR_A, (1,)),
        _rec("BBBB2DDD", DR_A, (2,)),
        _rec("CCCC3EEE", DR_A, (2, 3)),
    ]
    assert serial_from_dr_number([DR_A], three, (1,)) == "AAAA1CCC"
    # due pezzi con la condition 2, nessuno con la 4: non si sceglie
    assert serial_from_dr_number([DR_A], three, (2,)) is None
    assert serial_from_dr_number([DR_A], three, (4,)) is None
    # senza condition come prima
    assert serial_from_dr_number([DR_A], three) is None
    empty = DrSelectors(None, (3,))
    assert with_serial_from_dr_number(empty, [DR_A], lambda: three) == DrSelectors("CCCC3EEE", (3,))


def test_the_condition_chooses_the_piece_even_when_the_dr_says_reject() -> None:
    """Il pezzo si sceglie dal difetto, non da «quello da riparare»: se il DR dice di
    scartarlo, il controllo lo dice ancora."""
    from cycle_validation.checks.dr_recommendation import check_dr_recommendation

    recommendations = [_rec("AAAA1CCC", DR_A, (1,)), _reject("BBBB2DDD", (2,))]
    serial = serial_from_dr_number([DR_A], recommendations, (2,))
    assert serial == "BBBB2DDD"
    kb = _dr_kb(*recommendations)
    c = cycle(f"SECONDO D.R. CASE #{DR_A}.")
    context = CheckContext(
        c, kb, StaticMachineRegistry([]), profile("dr"), DrSelectors(serial, (2,))
    )  # type: ignore[arg-type]
    (row,) = check_dr_recommendation(context)
    assert row.reason is Reason.DR_NON_APPLICABILE


def test_without_serial_the_message_says_how_many_pieces_have_the_condition() -> None:
    from cycle_validation.checks.dr_recommendation import check_dr_recommendation

    kb = _dr_kb(
        _rec("AAAA1CCC", DR_A, (1,)), _rec("BBBB2DDD", DR_A, (1,)), _rec("CCCC3EEE", DR_A, (2,))
    )
    c = cycle(f"SECONDO D.R. CASE #{DR_A}.")
    for conditions, said in (
        ((1,), "3 serial number diversi, 2 con la condition 1,"),
        ((5,), "3 serial number diversi, nessuno con la condition 5,"),
    ):
        context = CheckContext(
            c, kb, StaticMachineRegistry([]), profile("dr"), DrSelectors(None, conditions)
        )  # type: ignore[arg-type]
        (row,) = check_dr_recommendation(context)
        assert row.reason is Reason.DR_NON_VERIFICATA
        assert said in row.rationale
