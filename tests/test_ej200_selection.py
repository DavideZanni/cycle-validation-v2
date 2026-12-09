"""MG158: la scelta dei file EJ200 per la grande ingestion, solo dai metadati S3."""

from pathlib import Path
from typing import Any

import pytest
from test_ej200 import ej_cycle
from typer.testing import CliRunner

from cycle_validation import cli
from cycle_validation.domain.cycle import Source
from cycle_validation.evaluation import ej200_selection as sel
from cycle_validation.kb.stores import InMemoryObjectStore

runner = CliRunner()
BIG = b"x" * 3000


def originals() -> InMemoryObjectStore:
    objects: dict[str, Any] = {
        "M/raw/RDR - FONTE-1/RDR-300-01 titolo.pdf": BIG,
        "M/raw/RDR - FONTE-1/RDR-300-02 titolo.pdf": BIG,
        "M/raw/RDR - FONTE-1/RDR-301-01.pdf": BIG,
        "M/raw/RDR - FONTE-2/RDR-400-03.pdf": BIG,
        "M/raw/RDR - FONTE-2/RDR-400-01.pdf": BIG,
        "M/raw/RDR - FONTE-2/vuoto.pdf": b"x",
        "M/raw/RDR - FONTE-2/nota.docx": BIG,
        "M/raw/RN/RN-100.pdf": BIG,
        "M/raw/RN/copia/RN-100.pdf": BIG,
        "M/raw/EF/EF-200.pdf": BIG,
        "M/raw/EF/EF-201.pdf": BIG,
        "M/raw/altro/X.pdf": BIG,
    }
    for n in range(30):
        objects[f"M/raw/RN/RN-5{n:02d}.pdf"] = BIG
    return InMemoryObjectStore(objects)


def test_the_cited_documents_come_first_then_their_folder_then_the_latest_issues() -> None:
    store = originals()
    cycle = ej_cycle().model_copy(update={"sources": [Source(manual="RDR-300-01")]})
    result = sel.choose(store.list_entries("M/raw/"), [cycle], set(), "Q", target=10)
    tiers = [(tier, item.key.rsplit("/", 1)[-1]) for tier, item in result.chosen]
    # la issue citata (anche se vecchia) e l'ultima
    assert tiers[:2] == [("citati", "RDR-300-02 titolo.pdf"), ("citati", "RDR-300-01 titolo.pdf")]
    assert tiers[2] == ("cartelle dei citati", "RDR-301-01.pdf")
    assert len(result.chosen) == 10
    kinds = {item.folder for tier, item in result.chosen if tier == "ultima issue"}
    assert kinds == {"RDR", "RN", "EF"}  # ogni tipo ha il suo posto
    keys = [item.key for _, item in result.chosen]
    assert "M/raw/RDR - FONTE-2/RDR-400-01.pdf" not in keys  # issue vecchia
    assert result.dropped == {"non PDF": 1, "sotto 2 KB": 1, "doppioni": 1, "issue vecchie": 1}
    assert result.originals == {"RDR": 7, "RN": 32, "EF": 2}
    assert (result.sources, result.sources_found) == (1, 1)


def test_the_shares_are_equal_and_what_a_type_lacks_goes_to_the_others() -> None:
    assert sel._shares({"RDR": 1000, "RN": 50, "EF": 5}, 100) == {"RDR": 48, "RN": 47, "EF": 5}
    assert sel._shares({"RDR": 2300, "RN": 400, "EF": 6}, 301) == {"RDR": 148, "RN": 147, "EF": 6}
    assert sel._shares({"RDR": 3, "RN": 2, "EF": 0}, 100) == {"RDR": 3, "RN": 2, "EF": 0}
    assert sum(sel._shares({"RDR": 7, "RN": 9, "EF": 11}, 20).values()) == 20


def test_the_files_already_in_the_sample_count_and_are_not_copied_again() -> None:
    store = originals()
    store.put_bytes("Q/RI/raw/EF/EF-200.pdf", BIG)
    entries = store.list_entries("M/raw/")
    result = sel.choose(entries, [], set(store.list_keys("Q/")), "Q", target=5)
    assert result.present == 1 and len(result.chosen) == 4
    assert all(item.key != "M/raw/EF/EF-200.pdf" for _, item in result.chosen)
    before = store.list_keys("M/raw/")
    lines = sel.copy_selection(store, result, "Q")
    assert lines[0] == "Copiati: 4"
    assert store.list_keys("M/raw/") == before  # gli originali non si toccano
    assert len([k for k in store.list_keys("Q/") if k.endswith(".pdf")]) == 5


def test_a_big_cited_folder_does_not_take_the_places_of_rn_and_ef() -> None:
    store = originals()
    for n in range(40):
        store.put_bytes(f"M/raw/RDR - FONTE-1/RDR-6{n:02d}.pdf", BIG)
    cycle = ej_cycle().model_copy(update={"sources": [Source(manual="RDR-300-01")]})
    result = sel.choose(store.list_entries("M/raw/"), [cycle], set(), "Q", target=20)
    kinds = [item.folder for _, item in result.chosen]
    assert (kinds.count("RDR"), kinds.count("RN"), kinds.count("EF")) == (9, 9, 2)


def test_add_takes_only_the_types_asked_up_to_the_total(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    store = originals()
    for n in range(3):
        store.put_bytes(f"Q/RDR/raw/RDR - FONTE-2/R{n}.pdf", BIG)
    monkeypatch.setattr(cli.ej200, "_s3_store", lambda bucket, region: store)
    args = ["ej200-aggiungi", "--bucket", "b", "--originali", "M/raw/", "--campione", "Q"]
    result = runner.invoke(cli.app, [*args, "--quanti", "10", "--copia"])
    assert result.exit_code == 0, result.output
    assert "per tipo RDR 0 · RN 5 · RI 2" in result.output
    assert "Copiati: 7" in result.output
    assert "RDR 3 · RN 5 · RI 2" in result.output
    wrong = runner.invoke(cli.app, [*args, "--tipo", "XX"])
    assert wrong.exit_code == 1 and "solo RDR, RN o EF" in wrong.output


def invoke(*extra: str) -> Any:
    return runner.invoke(
        cli.app,
        ["ej200-scegli", "--bucket", "b", "--originali", "M/raw/", "--campione", "Q", *extra],
    )


def test_the_command_only_counts_without_copy_and_never_prints_names(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    store = originals()
    monkeypatch.setattr(cli.ej200, "_s3_store", lambda bucket, region: store)
    result = invoke("--quanti", "8")
    assert result.exit_code == 0, result.output
    assert "Da aggiungere: 8 · " in result.output
    assert "Niente copiato" in result.output
    assert store.list_keys("Q/") == []
    for name in ("RDR-300", "RN-100", "EF-200", "FONTE", "titolo"):
        assert name not in result.output
    done = invoke("--quanti", "8", "--copia")
    assert "Copiati: 8" in done.output
    assert len(store.list_keys("Q/")) == 8


def test_the_sample_must_not_overlap_the_originals(tmp_path: Path) -> None:
    result = runner.invoke(
        cli.app,
        ["ej200-scegli", "--bucket", "b", "--originali", "M/", "--campione", "M/raw/qa"],
    )
    assert result.exit_code == 1
    assert "non si toccano" in result.output
