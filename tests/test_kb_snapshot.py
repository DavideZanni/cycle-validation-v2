"""Testo dei manuali da una cartella di S3 nel formato locale (manifest, documents, tasks).

Sostituisce l'indice di ricerca: l'ingestion pubblica markdown e JSON, qui si scaricano
in una cartella di lavoro e si leggono con lo stesso lettore della knowledge base locale.
"""

from pathlib import Path

import pytest
from kb_fixtures import EXAMPLE_KB, snapshot_store

from cycle_validation.errors import KnowledgeError
from cycle_validation.kb.snapshot import sync_snapshot
from cycle_validation.kb.stores import InMemoryObjectStore

PREFIX = "kb/sintetico"


def test_sync_copies_every_object_under_the_prefix(tmp_path: Path) -> None:
    store = snapshot_store()
    store.put("kb/altro/manifest.json", b"{}")
    count = sync_snapshot(store, PREFIX, tmp_path)
    assert count == len(list(EXAMPLE_KB.rglob("*.*")))
    assert (tmp_path / "manifest.json").is_file()
    assert not (tmp_path / "altro").exists()


def test_sync_without_manifest_is_a_knowledge_error(tmp_path: Path) -> None:
    with pytest.raises(KnowledgeError, match=r"manifest.json"):
        sync_snapshot(InMemoryObjectStore({"kb/sintetico/documents/x.md": b"x"}), PREFIX, tmp_path)


def test_sync_refuses_keys_that_escape_the_folder(tmp_path: Path) -> None:
    store = InMemoryObjectStore({f"{PREFIX}/manifest.json": b"{}", f"{PREFIX}/../fuori.txt": b"x"})
    with pytest.raises(KnowledgeError, match="fuori"):
        sync_snapshot(store, PREFIX, tmp_path / "work")
