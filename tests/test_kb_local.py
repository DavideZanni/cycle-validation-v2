import json
import os
import shutil
from pathlib import Path

import pytest
from kb_fixtures import DOC_72, EXAMPLE_DIR, EXAMPLE_KB

from cycle_validation.errors import ConfigError, KnowledgeError, SourceUnavailableError
from cycle_validation.kb.documents import folded_text, numbered_lines, page_at, read_lines
from cycle_validation.kb.local import load_local_knowledge
from cycle_validation.services.machines import (
    LazyMachineRegistry,
    StaticMachineRegistry,
    UnavailableMachineRegistry,
    load_machine_registry,
)


@pytest.fixture
def knowledge(tmp_path: Path) -> Path:
    target = tmp_path / "knowledge"
    shutil.copytree(EXAMPLE_KB, target)
    return target


def _rewrite(path: Path, content: object) -> None:
    path.write_text(json.dumps(content), encoding="utf-8")


def test_missing_directory(tmp_path: Path) -> None:
    with pytest.raises(KnowledgeError, match="non trovata"):
        load_local_knowledge(tmp_path / "assente")


def test_missing_manifest(knowledge: Path) -> None:
    (knowledge / "manifest.json").unlink()
    with pytest.raises(KnowledgeError, match=r"manifest\.json non trovato"):
        load_local_knowledge(knowledge)


def test_invalid_json(knowledge: Path) -> None:
    (knowledge / "tasks.json").write_text("[{", encoding="utf-8")
    with pytest.raises(KnowledgeError, match=r"JSON non valido.*tasks\.json"):
        load_local_knowledge(knowledge)


def test_invalid_row_names_the_field(knowledge: Path) -> None:
    _rewrite(knowledge / "machine_tags.json", [{"targa": "TM-1"}])
    with pytest.raises(KnowledgeError, match=r"machine_tags\.json.*tag"):
        load_local_knowledge(knowledge)


def test_missing_document_file(knowledge: Path) -> None:
    (knowledge / "documents" / "MAN-DEMO-75.md").unlink()
    with pytest.raises(KnowledgeError, match="MAN-DEMO-75"):
        load_local_knowledge(knowledge)


def test_document_outside_directory(knowledge: Path) -> None:
    manifest = json.loads((knowledge / "manifest.json").read_text(encoding="utf-8"))
    manifest["documents"][0]["file"] = "../fuori.md"
    _rewrite(knowledge / "manifest.json", manifest)
    with pytest.raises(KnowledgeError, match="esce dalla cartella"):
        load_local_knowledge(knowledge)


def test_duplicate_document_key(knowledge: Path) -> None:
    manifest = json.loads((knowledge / "manifest.json").read_text(encoding="utf-8"))
    manifest["documents"].append(manifest["documents"][0])
    _rewrite(knowledge / "manifest.json", manifest)
    with pytest.raises(KnowledgeError, match="duplicata"):
        load_local_knowledge(knowledge)


def test_task_range_outside_file(knowledge: Path) -> None:
    _rewrite(
        knowledge / "tasks.json",
        [{"manual": "MAN-DEMO-75", "task": "T", "line_start": 5, "line_end": 500}],
    )
    with pytest.raises(KnowledgeError, match="fuori dal file"):
        load_local_knowledge(knowledge)


def test_task_of_unknown_manual(knowledge: Path) -> None:
    _rewrite(
        knowledge / "tasks.json",
        [{"manual": "ASSENTE", "task": "T", "line_start": 1, "line_end": 2}],
    )
    with pytest.raises(KnowledgeError, match="non è nel manifest"):
        load_local_knowledge(knowledge)


def test_optional_files_may_be_missing(knowledge: Path) -> None:
    for name in ("tasks.json", "machine_tags.json", "process_sheets.json"):
        (knowledge / name).unlink()
    (knowledge / "dr_recommendations.json").unlink()
    kb = load_local_knowledge(knowledge)
    assert kb.stats()["documenti"] == 2
    assert kb.stats()["task"] == 0


def test_page_at_follows_markers() -> None:
    assert page_at(DOC_72.path, 1) == 1
    assert page_at(DOC_72.path, 7) == 1
    assert page_at(DOC_72.path, 18) == 2


def test_page_is_unknown_without_marker(tmp_path: Path) -> None:
    path = tmp_path / "senza.md"
    path.write_text("riga uno\nriga due\n", encoding="utf-8")
    assert page_at(path, 2) is None


def test_numbered_lines_use_file_numbers() -> None:
    assert numbered_lines(DOC_72.path, 18, 19) == [
        "18: 1. Rettificare la sede fino al diametro 45,00 mm +0,02/-0,00.",
        "19: 2. Rugosità massima Ra 0,8.",
    ]


def test_unreadable_document_is_source_unavailable(tmp_path: Path) -> None:
    with pytest.raises(SourceUnavailableError):
        read_lines(tmp_path / "assente.md")


def test_static_registry_ignores_case_and_spaces() -> None:
    registry = StaticMachineRegistry(["TM-1001"])
    assert registry.is_active(" tm-1001 ")
    assert not registry.is_active("TM-3003")


def test_registry_from_example_file() -> None:
    registry = load_machine_registry(EXAMPLE_DIR / "macchine_attive.json")
    assert registry.is_active("TM-2002") and not registry.is_active("TM-3003")


def test_registry_accepts_object_form(tmp_path: Path) -> None:
    path = tmp_path / "m.json"
    path.write_text('{"active": ["A-1"]}', encoding="utf-8")
    assert load_machine_registry(path).is_active("a-1")


def test_registry_rejects_wrong_shape(tmp_path: Path) -> None:
    path = tmp_path / "m.json"
    path.write_text('{"attive": 3}', encoding="utf-8")
    with pytest.raises(ConfigError, match="lista di targhe"):
        load_machine_registry(path)


def test_registry_not_configured_is_unavailable() -> None:
    with pytest.raises(SourceUnavailableError, match="non configurato"):
        load_machine_registry(None).is_active("TM-1001")
    with pytest.raises(SourceUnavailableError):
        UnavailableMachineRegistry("giù").is_active("x")


def test_lazy_registry_loads_once_and_retries_after_failure() -> None:
    calls: list[int] = []

    def fetch() -> list[str]:
        calls.append(1)
        if len(calls) == 1:
            raise ConnectionError("rete")
        return ["TM-1"]

    registry = LazyMachineRegistry(fetch)
    with pytest.raises(SourceUnavailableError, match="ConnectionError"):
        registry.is_active("TM-1")
    assert registry.is_active("TM-1")
    assert not registry.is_active("TM-2")
    assert len(calls) == 2


def test_after_a_failure_the_registry_waits_before_trying_again() -> None:
    """Con Redshift che non risponde, ogni operazione del ciclo aspetterebbe di nuovo il
    collegamento: dopo un errore si riprova solo passata la pausa, e intanto la risposta è
    subito lo stesso errore."""
    now = [0.0]
    calls: list[int] = []

    def fetch() -> list[str]:
        calls.append(1)
        if len(calls) == 1:
            raise ConnectionError("rete")
        return ["TM-1"]

    registry = LazyMachineRegistry(fetch, ttl_s=900, clock=lambda: now[0], retry_after_s=60)
    for _ in range(5):
        with pytest.raises(SourceUnavailableError, match="ConnectionError"):
            registry.is_active("TM-1")
    assert len(calls) == 1
    now[0] = 61.0
    assert registry.is_active("TM-1")
    assert len(calls) == 2


def test_the_lazy_registry_logs_how_long_each_load_takes(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Nel log del servizio: quante macchine, in quanti secondi, e se era una rilettura."""
    now = [0.0]
    answers: list[Exception | list[str]] = [ConnectionError("rete"), ["TM-1", "TM-2"], ["TM-1"]]

    def fetch() -> list[str]:
        answer = answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer

    registry = LazyMachineRegistry(fetch, ttl_s=60, clock=lambda: now[0])
    with caplog.at_level("INFO", logger="cycle_validation.services.machines"):
        with pytest.raises(SourceUnavailableError):
            registry.is_active("TM-1")
        registry.is_active("TM-1")
        now[0] = 61.0
        registry.is_active("TM-1")
    # il logger dell'SDK mette davanti l'utente: `[sso: ...] `
    messages = [r.getMessage().split("] ", 1)[1] for r in caplog.records]
    assert messages[0].startswith("Macchine attive non lette dopo ")
    assert messages[0].endswith(" s: ConnectionError")
    assert messages[1].startswith("Macchine attive: 2 lette in ")
    assert messages[2].startswith("Macchine attive: 1 lette in ")
    assert messages[2].endswith("(rilette: erano scadute)")


def test_manifest_line_counts_avoid_reading_the_documents(
    knowledge: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    manifest = json.loads((knowledge / "manifest.json").read_text(encoding="utf-8"))
    for row in manifest["documents"]:
        row["lines"] = len(read_lines(knowledge / row["file"]))
    _rewrite(knowledge / "manifest.json", manifest)

    def fail(path: Path) -> tuple[str, ...]:
        raise AssertionError(f"letto {path.name}")

    monkeypatch.setattr("cycle_validation.kb.local.read_lines", fail)
    kb = load_local_knowledge(knowledge)

    assert kb.stats()["task"] > 0


def test_task_range_outside_declared_line_count(knowledge: Path) -> None:
    manifest = json.loads((knowledge / "manifest.json").read_text(encoding="utf-8"))
    for row in manifest["documents"]:
        row["lines"] = 3
    _rewrite(knowledge / "manifest.json", manifest)

    with pytest.raises(KnowledgeError, match=r"fuori dal file \(3 righe\)"):
        load_local_knowledge(knowledge)


# ---------------------------------------------------------------- uncertainty.json
# Scritto da knowledge-index accanto ai file dell'indice: voci incerte e perché.


def _uncertainty(knowledge: Path, **content: object) -> None:
    _rewrite(knowledge / "uncertainty.json", {"format": 1, **content})


def test_without_uncertainty_every_entry_is_certain(knowledge: Path) -> None:
    kb = load_local_knowledge(knowledge)

    assert kb.find_machine_tag("TM-1001").uncertain == ()  # type: ignore[union-attr]
    assert kb.find_process_sheet("SP-0101").uncertain == ()  # type: ignore[union-attr]
    assert all(item.uncertain == () for item in kb.find_dr_recommendations("SN-DEMO-001"))


def test_uncertainty_is_attached_to_tags_and_sheets_by_code(knowledge: Path) -> None:
    _uncertainty(
        knowledge,
        machine_tags={"tm-1001": ["valori_alternativi"]},
        process_sheets={"SP-0101": ["da_record_parziale", "valori_alternativi"]},
    )
    kb = load_local_knowledge(knowledge)

    assert kb.find_machine_tag("TM-1001").uncertain == ("valori_alternativi",)  # type: ignore[union-attr]
    assert kb.find_machine_tag("TM-2002").uncertain == ()  # type: ignore[union-attr]
    sheet = kb.find_process_sheet("SP-0101")
    assert sheet is not None
    assert sheet.uncertain == ("da_record_parziale", "valori_alternativi")


def test_uncertainty_of_a_dr_matches_serial_conditions_and_procedure(knowledge: Path) -> None:
    _uncertainty(
        knowledge,
        dr_recommendations=[
            {
                "serial_number": "SN-DEMO-001",
                "conditions": [1],
                "procedure": "Repair",
                "reasons": ["manuale_parziale"],
            }
        ],
    )
    kb = load_local_knowledge(knowledge)

    by_condition = {item.conditions: item for item in kb.find_dr_recommendations("SN-DEMO-001")}
    assert by_condition[(1,)].uncertain == ("manuale_parziale",)
    assert by_condition[(2,)].uncertain == ()


# Un file accessorio difettoso non deve fermare il servizio: a runtime si ignora la parte che
# non torna (con un avviso), `kb-check` invece lo segnala e fallisce.


def test_uncertainty_for_an_unknown_entry_is_ignored_and_reported(knowledge: Path) -> None:
    _uncertainty(
        knowledge,
        machine_tags={"TM-1001": ["da_record_parziale"]},
        process_sheets={"SP-9999": ["valori_alternativi"]},
    )
    problems: list[str] = []
    kb = load_local_knowledge(knowledge, problems=problems)

    assert kb.find_machine_tag("TM-1001").uncertain == ("da_record_parziale",)  # type: ignore[union-attr]
    assert len(problems) == 1
    assert "uncertainty.json" in problems[0] and "SP-9999" in problems[0]


def test_uncertainty_for_an_unknown_dr_is_ignored_and_reported(knowledge: Path) -> None:
    _uncertainty(
        knowledge,
        dr_recommendations=[
            {"serial_number": "SN-X", "conditions": [1], "procedure": "Repair", "reasons": ["x"]}
        ],
    )
    problems: list[str] = []
    load_local_knowledge(knowledge, problems=problems)
    assert len(problems) == 1 and "SN-X" in problems[0]


@pytest.mark.parametrize("content", [{"format": 2}, ["non", "un", "oggetto"]])
def test_unreadable_uncertainty_is_ignored_and_reported(knowledge: Path, content: object) -> None:
    _rewrite(knowledge / "uncertainty.json", content)
    problems: list[str] = []
    kb = load_local_knowledge(knowledge, problems=problems)

    assert kb.find_process_sheet("SP-0101").uncertain == ()  # type: ignore[union-attr]
    assert len(problems) == 1 and "uncertainty.json" in problems[0]


def test_uncertainty_problems_are_logged_without_a_list(
    knowledge: Path, caplog: pytest.LogCaptureFixture
) -> None:
    _rewrite(knowledge / "uncertainty.json", {"format": 2})
    load_local_knowledge(knowledge)
    assert "uncertainty.json" in caplog.text


def test_needs_review_is_accepted_and_changes_nothing(knowledge: Path) -> None:
    """`needs_review` è un promemoria di chi cura l'indice: la voce vale come le altre."""
    _rewrite(
        knowledge / "process_sheets.json",
        [
            {
                "code": "CPEC 332-BR",
                "edition": "51",
                "treatment": "ATTACCO LOCALE",
                "engine_families": [],
                "needs_review": True,
            }
        ],
    )
    _rewrite(knowledge / "machine_tags.json", [{"tag": "TM-2", "needs_review": True}])
    _rewrite(
        knowledge / "dr_recommendations.json",
        [
            {
                "serial_number": "SN-0001",
                "conditions": [],
                "procedure": "Repair",
                "reference": "00000001",
                "manual": None,
                "tasks": ["72-00-00-200-001"],
                "needs_review": True,
            }
        ],
    )
    kb = load_local_knowledge(knowledge)
    sheet, tag = kb.find_process_sheet("CPEC332-BR"), kb.find_machine_tag("TM-2")
    assert sheet is not None and sheet.uncertain == ()
    assert tag is not None and tag.uncertain == ()
    (recommendation,) = kb.find_dr_recommendations("SN-0001")
    assert recommendation.uncertain == () and recommendation.conditions == ()


def test_a_rewritten_document_is_read_again_even_with_the_same_time(tmp_path: Path) -> None:
    """MG221: su Windows due scritture vicine possono avere la stessa ora di modifica."""
    path = tmp_path / "RN-1.md"
    for text in ("Damage depth 0.25 mm.", "Gap 0.25 mm."):
        path.write_text(text, "utf-8")
        os.utime(path, ns=(10**18, 10**18))
        assert read_lines(path) == (text,)
        assert folded_text(path) == text.lower()
