"""Task del capitolo 70 (pratiche standard): stanno nel manuale SPM anche quando il ciclo
cita solo il manuale del motore. Tutti i dati sono inventati."""

from pathlib import Path

from kb_fixtures import DOC_72, _task

from cycle_validation.domain.cycle import Cycle, Operation, Source
from cycle_validation.kb.memory import IndexedKnowledgeBase
from cycle_validation.kb.port import DocumentInfo
from cycle_validation.kb.task_text import find_task_in_text
from cycle_validation.resolve.civil import context_locations, resolve_operation

SPM_LINES = [
    "# Pratiche standard di prova",
    "",
    "TASK 70-11-00-350-002 PULIZIA DI PROVA",
    "Pulire il pezzo con il solvente di prova.",
    "",
    "TASK 70-11-00-350-003 ASCIUGATURA DI PROVA",
    "Asciugare il pezzo.",
]


def _knowledge(tmp_path: Path, *, kind: str | None = "SPM") -> IndexedKnowledgeBase:
    path = tmp_path / "spm.md"
    path.write_text("\n".join(SPM_LINES) + "\n", "utf-8")
    spm = DocumentInfo(key="SPM_DEMO_pb70-11-00_ch1", path=path, code="SPM-DEMO", kind=kind)
    return IndexedKnowledgeBase(
        "v",
        documents=[DOC_72, spm],
        tasks=[_task(DOC_72, "72-00-01-350-003", 17, 20), _task(spm, "70-11-00-350-002", 3, 4)],
    )


def _cycle(*codes: str) -> tuple[Cycle, Operation]:
    operation = Operation(operation_number="005", task_codes=list(codes))
    return Cycle(sources=[Source(manual="MAN-DEMO-72")], operations=[operation]), operation


def test_a_chapter_70_task_is_found_in_the_spm_when_the_cycle_cites_the_engine_manual(
    tmp_path: Path,
) -> None:
    cycle, operation = _cycle("70-11-00-350-002", "72-00-01-350-003")
    refs = resolve_operation(cycle, operation, _knowledge(tmp_path))
    assert refs.missing == ()
    assert [(hit.manual_key, hit.line_start) for hit in refs.found] == [
        ("SPM_DEMO_pb70-11-00_ch1", 3),
        ("MAN-DEMO-72", 17),
    ]


def test_the_spm_text_is_searched_when_the_index_lacks_the_task(tmp_path: Path) -> None:
    cycle, operation = _cycle("70-11-00-350-003")
    refs = resolve_operation(cycle, operation, _knowledge(tmp_path))
    assert [(hit.manual_key, hit.line_start, hit.line_end) for hit in refs.found] == [
        ("SPM_DEMO_pb70-11-00_ch1", 6, 7)
    ]


def test_only_chapter_70_goes_to_the_spm(tmp_path: Path) -> None:
    # un task di un altro capitolo che non è nel manuale citato resta mancante
    cycle, operation = _cycle("72-00-01-999-009", "70-11-00-999-009")
    refs = resolve_operation(cycle, operation, _knowledge(tmp_path))
    assert refs.found == ()
    assert refs.missing == ("72-00-01-999-009", "70-11-00-999-009")


def test_without_an_spm_document_the_chapter_70_task_is_missing(tmp_path: Path) -> None:
    cycle, operation = _cycle("70-11-00-350-002")
    refs = resolve_operation(cycle, operation, _knowledge(tmp_path, kind="MANUAL"))
    assert refs.missing == ("70-11-00-350-002",)


def test_a_dr_task_without_manual_is_found_in_the_spm(tmp_path: Path) -> None:
    cycle, operation = _cycle()
    locations = context_locations(
        cycle, operation, _knowledge(tmp_path), extra_tasks=[(None, "70-11-00-350-002")]
    )
    assert [(hit.manual_key, hit.line_start) for hit in locations] == [
        ("SPM_DEMO_pb70-11-00_ch1", 3)
    ]


def test_a_dr_procedure_cited_as_in_the_print_is_found_by_its_number(tmp_path: Path) -> None:
    from cycle_validation.resolve.civil import resolve_document

    path = tmp_path / "dr.md"
    path.write_text("# Procedura DR di prova\n", "utf-8")
    procedure = DocumentInfo(
        key="DR_01000002_Repair_Procedure", path=path, code="01000002", kind="DR_PROC"
    )
    kb = IndexedKnowledgeBase("v", documents=[procedure])
    for name in ("D.R. CASE #01000002", "D.R. CASE / #01000002", "DR CASE 01000002"):
        resolution = resolve_document(name, kb)
        assert resolution.document is procedure, name
    assert resolve_document("D.R. CASE #09999999", kb).document is None


FAMILY_LINES = [
    "# Pratiche standard: lubrificante di prova",
    "TASK 70-11-00-640-801",
    "Introduzione: materiali e attrezzi.",
    "TASK 70-11-00-640-802",
    "Procedura: spruzzare con uno spessore da 10 a 20 micron.",
    "TASK 70-11-00-640-803",
    "Controlli: colore uniforme, prova del nastro.",
    "TASK 70-11-00-700-801",
    "Un'altra famiglia: non serve.",
]


def _family_knowledge(tmp_path: Path, lines: list[str]) -> IndexedKnowledgeBase:
    path = tmp_path / "spm-famiglia.md"
    path.write_text("\n".join(lines) + "\n", "utf-8")
    spm = DocumentInfo(key="SPM_DEMO_pb70-11-00_ch2", path=path, code="SPM-DEMO", kind="SPM")
    return IndexedKnowledgeBase("v", documents=[DOC_72, spm])


def test_an_spm_task_brings_its_whole_family(tmp_path: Path) -> None:
    """MG115: il ciclo cita i controlli, ma lo spessore sta nella procedura dello stesso
    capitolo. Al modello va tutta la famiglia (stesse prime quattro parti), non le altre."""
    cycle, operation = _cycle("70-11-00-640-803")
    locations = context_locations(cycle, operation, _family_knowledge(tmp_path, FAMILY_LINES))
    assert [(hit.task, hit.line_start, hit.line_end) for hit in locations] == [
        ("70-11-00-640-803", 2, 7)
    ]


def test_a_source_citing_the_spm_introduction_brings_the_procedure(tmp_path: Path) -> None:
    operation = Operation(operation_number="025")
    cycle = Cycle(
        sources=[Source(manual="SPM-DEMO", task="70-11-00-640-801")], operations=[operation]
    )
    locations = context_locations(cycle, operation, _family_knowledge(tmp_path, FAMILY_LINES))
    assert [(hit.line_start, hit.line_end) for hit in locations] == [(2, 7)]


def test_a_too_long_spm_family_keeps_the_cited_task(tmp_path: Path) -> None:
    from cycle_validation.resolve.civil import SPM_FAMILY_MAX_LINES

    lines = FAMILY_LINES[:5] + ["Riga di prova."] * SPM_FAMILY_MAX_LINES + FAMILY_LINES[5:]
    cycle, operation = _cycle("70-11-00-640-801")
    locations = context_locations(cycle, operation, _family_knowledge(tmp_path, lines))
    assert [(hit.line_start, hit.line_end) for hit in locations] == [(2, 3)]


def test_a_long_spm_family_brings_the_neighbours_that_fit(tmp_path: Path) -> None:
    """MG117: l'introduzione è lunga e non ci sta; la procedura (prima dei controlli citati)
    e il maneggio (dopo) sì: al modello vanno quei tre task, senza l'introduzione."""
    from cycle_validation.resolve.civil import SPM_FAMILY_MAX_LINES, spm_family_lines

    lines = [
        *FAMILY_LINES[:3],
        *["Riga di prova."] * SPM_FAMILY_MAX_LINES,
        *FAMILY_LINES[3:7],
        "TASK 70-11-00-640-804",
        "Maneggio: guanti puliti.",
        *FAMILY_LINES[7:],
    ]
    cycle, operation = _cycle("70-11-00-640-803")
    knowledge = _family_knowledge(tmp_path, lines)
    locations = context_locations(cycle, operation, knowledge)
    start = 3 + SPM_FAMILY_MAX_LINES + 1
    assert [(hit.line_start, hit.line_end) for hit in locations] == [(start, start + 5)]
    assert lines[start - 1] == "TASK 70-11-00-640-802"
    assert spm_family_lines(locations[0]) == start + 5 - 1


def test_the_spm_family_grows_only_while_the_operation_fits_the_message(tmp_path: Path) -> None:
    """MG118: con le righe che restano nel messaggio (qui 4) la famiglia prende la procedura
    ma non l'introduzione; senza limite la prende tutta. Se il task citato da solo non ci sta
    già, si usano gli strumenti e la famiglia si allarga tutta."""
    from cycle_validation.resolve.civil import fit_spm_families

    cycle, operation = _cycle("70-11-00-640-803")
    knowledge = _family_knowledge(tmp_path, FAMILY_LINES)
    cited = context_locations(cycle, operation, knowledge, families=False)
    assert [(hit.line_start, hit.line_end) for hit in cited] == [(6, 7)]

    def spans(max_lines: int | None) -> list[tuple[int, int]]:
        return [(hit.line_start, hit.line_end) for hit in fit_spm_families(cited, max_lines)]

    assert spans(4) == [(4, 7)]
    assert spans(None) == [(2, 7)]
    assert spans(1) == [(2, 7)]


# --- MG155: «TASK 70-…» in un manuale del motore è un rimando --------------------------------

ENGINE_LINES = [
    "# Manuale motore di prova",  # 1
    "TASK 72-11-31-200-801 ISPEZIONE DI PROVA",  # 2
    "Controllare il pezzo. Per le ammaccature leggere, removal of high metal. Refer to",  # 3
    "TASK 70-42-00-350-002 (BLENDING, SPM-DEMO).",  # 4: il seguito del rimando
    "Limiti delle ammaccature: 0,10 mm al massimo.",  # 5
    "",  # 6
]


def _engine(tmp_path: Path, *, index_the_false_task: bool) -> IndexedKnowledgeBase:
    path = tmp_path / "motore.md"
    path.write_text("\n".join(ENGINE_LINES) + "\n", "utf-8")
    engine = DocumentInfo(key="MAN-MOTORE", path=path, code="MAN-MOTORE", kind="ENGINE")
    tasks = [_task(engine, "72-11-31-200-801", 2, 3)]
    if index_the_false_task:
        tasks.append(_task(engine, "70-42-00-350-002", 4, 5))
    return IndexedKnowledgeBase("v", documents=[engine], tasks=tasks)


def _engine_cycle(*codes: str) -> tuple[Cycle, Operation]:
    operation = Operation(operation_number="010", task_codes=list(codes))
    return Cycle(sources=[Source(manual="MAN-MOTORE")], operations=[operation]), operation


def test_a_false_chapter_70_task_of_the_index_is_dropped_and_the_cut_task_is_whole(
    tmp_path: Path,
) -> None:
    kb = _engine(tmp_path, index_the_false_task=True)
    cycle, operation = _engine_cycle("72-11-31-200-801", "70-42-00-350-002")
    refs = resolve_operation(cycle, operation, kb)
    assert [(hit.line_start, hit.line_end) for hit in refs.found] == [(2, 5)]
    assert refs.missing == ("70-42-00-350-002",)  # non è nell'SPM: il manuale motore non vale


def test_in_the_text_of_an_engine_manual_a_chapter_70_line_neither_opens_nor_closes(
    tmp_path: Path,
) -> None:
    kb = _engine(tmp_path, index_the_false_task=False)
    path = kb.find_manuals("MAN-MOTORE")[0].path
    lines = path.read_text("utf-8").splitlines()
    assert find_task_in_text(lines, "72-11-31-200-801", standard_practices=False) == (2, 5)
    assert find_task_in_text(lines, "70-42-00-350-002", standard_practices=False) is None
    assert find_task_in_text(lines, "72-11-31-200-801") == (2, 3)  # SPM o senza tipo: come prima
