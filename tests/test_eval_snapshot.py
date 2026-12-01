"""`eval fotografia`: la copia datata della conoscenza da S3."""

import json
from pathlib import Path

from cycle_validation.evaluation.snapshot import take_snapshot
from cycle_validation.kb.stores import InMemoryObjectStore, LocalDirObjectStore

MANUALS = "Manufacturing AI/exports/manuali/"


def test_a_snapshot_copies_the_prefixes_and_records_where_they_come_from(
    tmp_path: Path,
) -> None:
    store = InMemoryObjectStore(
        {
            f"{MANUALS}manifest.json": {"format": 1},
            f"{MANUALS}documents/A.md": "testo",
            "structured/TM/tm.json": [{"tag": "TM-1"}],
            "altro/segreto.json": [],
        }
    )
    dest = tmp_path / "foto"
    count = take_snapshot(store, [MANUALS, "structured/TM/"], dest, source="s3://bucket")
    assert count == 3
    copied = LocalDirObjectStore(dest)
    assert copied.get_bytes(f"{MANUALS}documents/A.md") == b"testo"
    assert copied.list_keys("altro/") == []
    info = json.loads((dest / "fotografia.json").read_text(encoding="utf-8"))
    assert info["origine"] == "s3://bucket"
    assert info["oggetti"] == 3
    assert info["versione"]
