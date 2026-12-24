"""Task cercato nel testo del manuale quando l'indice non lo ha (codici inventati)."""

from pathlib import Path

from cycle_validation.kb.memory import IndexedKnowledgeBase
from cycle_validation.kb.port import DocumentInfo, TaskLocation
from cycle_validation.kb.task_text import find_task_in_text

LINES = [
    "<!-- page 1 -->",
    "11-22-33 REPAIR 002 ........ 4",  # sommario: non apre
    "Refer to 11-22-33 REPAIR 002",  # citazione in una frase: non apre
    "## TASK 11-22-33 Repair 002 - RIPARAZIONE",
    "1. a",
    "",
    "<!-- page 2 -->",
    "**11-22-33 REPAIR 002**",  # stesso titolo in cima alla pagina: il task continua
    "2. b",
    "",
    "11-22-33 INSPECTION 001",
    "1. c",
    "11-22-33-100-001 PULIZIA",
    "1. d",
]


def test_a_ge_task_is_found_from_its_heading_to_the_next_task() -> None:
    assert find_task_in_text(LINES, "11-22-33 REPAIR 002") == (4, 9)
    assert find_task_in_text(LINES, "11-22-33  repair 002") == (4, 9)
    assert find_task_in_text(LINES, "11-22-33 INSPECTION 001") == (11, 12)
    assert find_task_in_text(LINES, "11-22-33-100-001") == (13, 14)


def test_missing_or_partial_codes_are_not_found() -> None:
    assert find_task_in_text(LINES, "11-22-33 REPAIR 003") is None
    assert find_task_in_text(LINES, "11-22-33 REPAIR 00") is None  # codice più corto
    assert find_task_in_text(LINES, "REPAIR") is None  # nessuna cifra
    assert find_task_in_text(LINES, "") is None
    # un codice di documento non è un task: non diventa un task di una riga
    assert find_task_in_text(["ABC12345 MANUALE", "testo"], "ABC12345") is None
    assert find_task_in_text(["BLEND 001", "testo"], "BLEND 001") is None


def test_the_longest_block_wins_when_the_code_opens_twice() -> None:
    lines = ["11-22-33 REPAIR 002", "a", "11-22-33 TESTING 001", "x", "11-22-33 REPAIR 002"]
    assert find_task_in_text(lines, "11-22-33 REPAIR 002") == (1, 2)


def _kb(tmp_path: Path, tasks: list[TaskLocation] | None = None) -> IndexedKnowledgeBase:
    path = tmp_path / "man.md"
    path.write_text("\n".join(LINES) + "\n", "utf-8")
    document = DocumentInfo(key="MAN_X_ch10", path=path, code="MAN-X", version="ch10")
    return IndexedKnowledgeBase("v", documents=[document], tasks=tasks or [])


def test_the_knowledge_base_falls_back_to_the_text(tmp_path: Path) -> None:
    kb = _kb(tmp_path)
    location = kb.find_task("MAN-X", "11-22-33 REPAIR 002")
    assert location is not None
    assert (location.manual_key, location.task, location.line_start, location.line_end) == (
        "MAN_X_ch10",
        "11-22-33 REPAIR 002",
        4,
        9,
    )
    assert kb.find_task("MAN-X", "11-22-33 REPAIR 003") is None
    assert kb.find_task("ALTRO", "11-22-33 REPAIR 002") is None


def test_the_index_wins_over_the_text(tmp_path: Path) -> None:
    document = _kb(tmp_path).find_manuals("MAN-X")[0]
    indexed = TaskLocation(
        manual_key=document.key,
        task="11-22-33 REPAIR 002",
        document=document,
        line_start=4,
        line_end=5,
    )
    kb = IndexedKnowledgeBase("v", documents=[document], tasks=[indexed])
    location = kb.find_task("MAN-X", "11-22-33 REPAIR 002")
    assert location is not None and location.line_end == 5


def test_ge_titles_with_cir_and_a_comma_open_the_task() -> None:
    lines = [
        "MANUALE DI PROVA",
        "Refer to TASK 11-22-33-300-801 (11-22-33, REPAIR 001).",  # citazione: non apre
        "CIR 11-22-33, REPAIR 004",
        "1. a",
        "CIR 11-22-33, INSPECTION 001",
        "1. b",
    ]
    assert find_task_in_text(lines, "11-22-33 REPAIR 004") == (3, 4)
    assert find_task_in_text(lines, "11-22-33 REPAIR 001") is None
    assert find_task_in_text(lines, "11-22-33-300-801") is None
    # la sola sezione non è un task, tranne nei documenti SPM
    assert find_task_in_text(lines, "11-22-33") is None


def test_spm_tasks_can_be_cited_by_section(tmp_path: Path) -> None:
    lines = [
        "70-11-22-000-001 Pratica completa",
        "a",
        "70-11-23 Removal of Coatings",
        "b",
        "70-11-23-000-001 dentro la sezione",  # un task della stessa sezione: ne fa parte
        "c",
        "70-11-24 Altra pratica",
        "d",
    ]
    assert find_task_in_text(lines, "70-11-23", sections=True) == (3, 6)
    path = tmp_path / "spm.md"
    path.write_text("\n".join(lines) + "\n", "utf-8")
    spm = DocumentInfo(key="SPM_X", path=path, code="SPM-X", kind="SPM")
    kb = IndexedKnowledgeBase("v", documents=[spm])
    location = kb.find_task_in_kind("SPM", "70-11-23")
    assert location is not None and (location.line_start, location.line_end) == (3, 6)
    assert kb.find_task("SPM-X", "70-11-23") is None  # citando il manuale serve il task intero


def test_a_source_citing_only_the_section_brings_its_tasks(tmp_path: Path) -> None:
    from cycle_validation.domain.cycle import Cycle
    from cycle_validation.resolve.civil import cited_section, context_locations

    files = {
        "ispezione.md": ["intestazione", "CIR 11-22-33, INSPECTION 001", "a", "b"],
        "repair.md": ["CIR 11-22-33, REPAIR 004", "c", "CIR 11-22-34, REPAIR 001", "d"],
        "altro.md": ["CIR 11-22-35, REPAIR 001", "e"],
    }
    documents = []
    for name, lines in files.items():
        path = tmp_path / name
        path.write_text("\n".join(lines) + "\n", "utf-8")
        documents.append(DocumentInfo(key=name, path=path, code="MAN-X"))
    kb = IndexedKnowledgeBase("v", documents=documents)
    assert cited_section("CIR 11-22-33") == "11-22-33" and cited_section("11-22-33-100-001") is None
    cycle = Cycle.model_validate(
        {
            "sources": [{"manual": "MAN-X", "task": "CIR 11-22-33", "repair_code": "A"}],
            "operations": [
                {
                    "operation_number": "0010",
                    "operation_description": "RIPARARE",
                    "repair_code": "A",
                }
            ],
        }
    )
    found = context_locations(cycle, cycle.operations[0], kb)
    assert {(item.document.key, item.line_start, item.line_end) for item in found} == {
        ("ispezione.md", 2, 4),
        ("repair.md", 1, 2),
    }


def test_a_subtask_is_found_inside_its_task() -> None:
    lines = [
        "## TASK 70-11-00-350-002 Raccordatura",
        "Introduzione.",
        "(1) SUBTASK 70-11-00-350-035 Raccordare il bordo",
        "Raggio minimo 1 mm.",
        "",
        "(2) SUBTASK 70-11-00-350-029 Lucidare",
        "Grana 400.",
        "## TASK 70-11-00-350-003 Altro",
    ]
    # MG154: il subtask porta con sé quelli dopo dello stesso paragrafo
    assert find_task_in_text(lines, "70-11-00-350-035") == (3, 7)
    assert find_task_in_text(lines, "70-11-00-350-029") == (6, 7)
    # un codice citato dentro una frase non apre niente
    assert find_task_in_text(["Vedi SUBTASK 70-11-00-350-099."], "70-11-00-350-099") is None


def _engine_and_spm(tmp_path: Path) -> IndexedKnowledgeBase:
    """Manuale del motore che cita su una riga a sé un task SPM, e il manuale SPM vero."""
    files = {
        "motore.md": (
            "MAN-X",
            None,
            ["CIR 11-22-33, INSPECTION 001", "Limiti.", "TASK 70-11-00-350-002", "Raccordare."],
        ),
        "spm.md": (
            "SPM-X",
            "SPM",
            [
                "TASK 70-11-00-350-002 Raccordatura",
                "(1) SUBTASK 70-11-00-350-029 Rimozione del metallo in rilievo",
                "Raccordare a 10 volte la profondità.",
                "(2) SUBTASK 70-11-00-350-031 Lucidatura",
                "Grana 400.",
            ],
        ),
    }
    documents = []
    for name, (code, kind, lines) in files.items():
        path = tmp_path / name
        path.write_text("\n".join(lines) + "\n", "utf-8")
        documents.append(DocumentInfo(key=name, path=path, code=code, kind=kind))
    return IndexedKnowledgeBase("v", documents=documents)


def test_a_standard_practice_task_is_taken_from_the_spm_first(tmp_path: Path) -> None:
    from cycle_validation.resolve.civil import locate_task

    found = locate_task(_engine_and_spm(tmp_path), ["MAN-X"], "70-11-00-350-002")
    assert found is not None and found.document.key == "spm.md"


def test_a_code_missing_where_its_family_is_is_probably_wrong(tmp_path: Path) -> None:
    from cycle_validation.resolve.civil import wrong_code_siblings

    kb = _engine_and_spm(tmp_path)
    assert wrong_code_siblings(kb, ["MAN-X"], "70-11-00-350-035") == [
        "70-11-00-350-002",
        "70-11-00-350-029",
        "70-11-00-350-031",
    ]
    assert wrong_code_siblings(kb, ["MAN-X"], "70-11-00-350-029") == []  # c'è
    # famiglia assente: il documento può mancare, non si dice che il codice è sbagliato
    assert wrong_code_siblings(kb, ["MAN-X"], "11-22-33-300-801") == []


def test_an_operation_without_tasks_uses_the_tasks_of_its_repair(tmp_path: Path) -> None:
    from cycle_validation.domain.cycle import Cycle
    from cycle_validation.resolve.civil import context_locations

    kb = _engine_and_spm(tmp_path)
    cycle = Cycle.model_validate(
        {
            "sources": [{"manual": "MAN-X", "repair_code": "A3"}],
            "operations": [
                {
                    "operation_number": "005",
                    "operation_description": "RACCORDARE SUBTASK 70-11-00-350-029",
                    "repair_code": "A3",
                    "task_codes": ["70-11-00-350-029"],
                },
                {
                    "operation_number": "035",
                    "operation_description": "LUCIDARE",
                    "repair_code": "A3",
                },
                {"operation_number": "040", "operation_description": "ALTRO", "repair_code": "B1"},
            ],
        }
    )
    found = context_locations(cycle, cycle.operations[1], kb)
    # MG115: con il subtask arriva tutta la sua famiglia SPM, dal task della riga 1
    assert [(item.document.key, item.line_start) for item in found] == [("spm.md", 1)]
    assert context_locations(cycle, cycle.operations[2], kb) == ()


def test_has_code_agrees_with_lines_with() -> None:
    from cycle_validation.kb.task_text import has_code, joined_clean, lines_with

    lines = [
        "TASK 72-00-01-200-801 Ispezione",
        "vedi 70-91-02-350- 001 per la raccordatura",
        "codice spezzato 72-00-01-",
        "200-802 sulla riga dopo",
        "codice lungo 72-00-01-200-8011",
    ]
    joined = joined_clean(lines)
    for code in (
        "72-00-01-200-801",
        "70-91-02-350-001",
        "72-00-01-200-802",
        "72-00-01-200-801 ",
        "72-00-01-200-803",
        "",
    ):
        assert has_code(joined, code) == bool(lines_with(lines, code, limit=1)), code


def test_a_section_task_takes_the_longest_block_among_the_files_of_the_manual(
    tmp_path: Path,
) -> None:
    """MG128: il manuale è diviso in più file; il primo ha solo la copertina della REPAIR (o il
    titolo della CLEANING, una riga): vale il pezzo più lungo, anche contro l'indice."""
    cover = tmp_path / "copertina.md"
    cover.write_text(
        "CIR 11-22-33, REPAIR 005\nCopertina.\n11-22-33, CLEANING 001\n11-22-33-100-001 X\n",
        "utf-8",
    )
    full = tmp_path / "procedura.md"
    full.write_text(
        "CIR 11-22-33, REPAIR 005\n1. a\n2. b\n3. c\nCIR 11-22-33, CLEANING 001\n1. lavare\n"
        "2. asciugare\n",
        "utf-8",
    )
    first = DocumentInfo(key="MAN_X_a", path=cover, code="MAN-X")
    second = DocumentInfo(key="MAN_X_b", path=full, code="MAN-X")
    short = TaskLocation(
        manual_key=first.key, task="11-22-33 REPAIR 005", document=first, line_start=1, line_end=2
    )
    kb = IndexedKnowledgeBase("v", documents=[first, second], tasks=[short])
    repair = kb.find_task("MAN-X", "11-22-33 REPAIR 005")
    assert repair is not None and (repair.document.key, repair.n_lines) == ("MAN_X_b", 4)
    cleaning = kb.find_task("MAN-X", "11-22-33 CLEANING 001")
    assert cleaning is not None and (cleaning.document.key, cleaning.n_lines) == ("MAN_X_b", 3)
    # un codice completo resta quello del primo file che lo ha
    assert kb.find_task("MAN-X", "11-22-33-100-001") is not None


def test_a_section_task_keeps_the_full_code_tasks_of_its_kind() -> None:
    """MG128: sotto «CIR 11-22-33, CLEANING 001» il testo sta nel task 11-22-33-100-801 (gruppo
    1xx, pulizia); sotto la REPAIR nei 3xx. Un task di un altro gruppo o un altro titolo con la
    sezione chiude il pezzo."""
    lines = [
        "CIR 11-22-33, CLEANING 001",
        "TASK 11-22-33-100-801",
        "1. lavare",
        "CIR 11-22-33, REPAIR 005",
        "Copertina",
        "TASK 11-22-33-300-804",
        "1. raccordare",
        "TASK 11-22-33-300-805",
        "2. lucidare",
        "TASK 11-22-33-200-801",
        "1. ispezionare",
        "CIR 11-22-33, REPAIR 006",
        "altro",
    ]
    assert find_task_in_text(lines, "11-22-33 CLEANING 001") == (1, 3)
    assert find_task_in_text(lines, "11-22-33 REPAIR 005") == (4, 9)
    assert find_task_in_text(lines, "11-22-33-300-804") == (6, 7)


# --- MG147: «REPAIR 00N» in un elenco di rimandi ---------------------------------------------

REFERENCES = [
    "CIR 11-22-33, INSPECTION 001",  # 1
    "1. Ispezionare il pezzo.",  # 2
    "Referenced Procedures",  # 3
    "11-22-33, REPAIR 002",  # 4: voce dell'elenco, il file del REPAIR 002 non c'è
    "TASK 11-22-33-300-804 (11-22-33, REPAIR 004)",  # 5
    "TASK 11-22-33-300-805 (11-22-33, REPAIR 005)",  # 6
    "2. Misurare le aree.",  # 7
]


def test_a_section_task_in_a_list_of_references_is_not_found() -> None:
    """Il 7-12 «REPAIR 002» risultava trovato (le righe dell'ispezione al modello): le voci
    con «(sezione, REPAIR 004)» lo allungavano come se fossero sue."""
    assert find_task_in_text(REFERENCES, "11-22-33 REPAIR 002") is None
    assert find_task_in_text(REFERENCES, "11-22-33 INSPECTION 001") == (1, 3)


def test_a_reference_named_after_the_wanted_task_leads_to_its_full_code() -> None:
    lines = [
        *REFERENCES[:3],
        "TASK 11-22-33-300-802 (11-22-33, REPAIR 002)",  # rimando: non è il task
        "TASK 11-22-33-300-804 (11-22-33, REPAIR 004)",
        "",
        "TASK 11-22-33-300-802 RIPARAZIONE DI PROVA",  # il titolo vero, più avanti
        "1. Raccordare.",
        "CIR 11-22-33, REPAIR 006",
    ]
    assert find_task_in_text(lines, "11-22-33 REPAIR 002") == (7, 8)
    # senza il titolo vero (file mancante) non si trova
    assert find_task_in_text(lines[:6], "11-22-33 REPAIR 002") is None


def test_a_section_title_with_its_own_full_code_tasks_is_still_whole() -> None:
    lines = [
        "CIR 11-22-33, REPAIR 002",
        "TASK 11-22-33-300-802 (11-22-33, REPAIR 002)",  # il suo codice completo: ne fa parte
        "1. Raccordare.",
        "CIR 11-22-33, REPAIR 003",
        "1. altro",
    ]
    assert find_task_in_text(lines, "11-22-33 REPAIR 002") == (1, 3)


def test_a_cited_subtask_stops_at_the_next_lettered_paragraph() -> None:
    """MG154 (7-12): «secondo subtask …220-001» dava solo le cricche; i limiti di intaccature e
    ammaccature sono nei subtask dopo, fino a «B.»."""
    lines = [
        "TASK 72-11-31-200-801 Ispezione",  # 1
        "A. Do an inspection of the blades.",  # 2
        "(1) SUBTASK 72-11-31-220-001 Cricche",  # 3
        "Nessuna cricca ammessa.",  # 4
        "(2) SUBTASK 72-11-31-220-002 Intaccature",  # 5
        "Ammesse fino a 0,25 mm.",  # 6
        "(3) SUBTASK 72-11-31-220-003 Ammaccature",  # 7
        "Ammesse fino a 0,50 mm.",  # 8
        "B. Do a dimensional check.",  # 9
        "(1) SUBTASK 72-11-31-220-004 Misure",  # 10
        "Lunghezza.",  # 11
    ]
    assert find_task_in_text(lines, "72-11-31-220-001") == (3, 8)
    assert find_task_in_text(lines, "72-11-31-220-003") == (7, 8)
    assert find_task_in_text(lines, "72-11-31-220-004") == (10, 11)
