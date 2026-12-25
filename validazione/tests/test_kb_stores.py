from datetime import datetime
from pathlib import Path
from typing import Any

import pytest

from cycle_validation.errors import SourceUnavailableError
from cycle_validation.kb.stores import (
    LocalDirObjectStore,
    ObjectNotFoundError,
    S3ObjectStore,
)


class FakeS3Client:
    def __init__(self, objects: dict[str, bytes], page_size: int = 2) -> None:
        self.objects = objects
        self.page_size = page_size

    def get_object(self, *, Bucket: str, Key: str) -> dict[str, Any]:
        if Key not in self.objects:
            error = Exception("NoSuchKey")
            error.response = {"Error": {"Code": "NoSuchKey"}}  # type: ignore[attr-defined]
            raise error
        data = self.objects[Key]
        return {"Body": type("B", (), {"read": lambda self: data})()}

    def list_objects_v2(self, **args: Any) -> dict[str, Any]:
        keys = sorted(k for k in self.objects if k.startswith(args["Prefix"]))
        start = int(args.get("ContinuationToken", 0))
        page = keys[start : start + self.page_size]
        more = start + self.page_size < len(keys)
        contents = [
            {"Key": k, "Size": len(self.objects[k]), "LastModified": datetime(2026, 12, 1)}
            for k in page
        ]
        out: dict[str, Any] = {"Contents": contents, "IsTruncated": more}
        if more:
            out["NextContinuationToken"] = str(start + self.page_size)
        return out


def test_s3_store_reads_lists_with_pagination_and_maps_missing() -> None:
    client = FakeS3Client({f"p/{i}.json": b"[]" for i in range(5)} | {"other": b"x"})
    store = S3ObjectStore(client, "bucket")
    assert store.list_keys("p/") == [f"p/{i}.json" for i in range(5)]
    assert store.get_bytes("p/1.json") == b"[]"
    assert store.list_entries("p/")[0] == ("p/0.json", 2, "2026-12-01T00:00:00")
    with pytest.raises(ObjectNotFoundError):
        store.get_bytes("p/9.json")


def test_s3_store_failure_is_source_unavailable() -> None:
    class Down:
        def get_object(self, **_: Any) -> Any:
            raise TimeoutError

        def list_objects_v2(self, **_: Any) -> Any:
            raise TimeoutError

    store = S3ObjectStore(Down(), "b")
    with pytest.raises(SourceUnavailableError):
        store.get_bytes("k")
    with pytest.raises(SourceUnavailableError):
        store.list_keys("k")


def test_local_dir_store_mirrors_keys_and_blocks_escape(tmp_path: Path) -> None:
    (tmp_path / "a").mkdir()
    (tmp_path / "a" / "x.json").write_text("[]", encoding="utf-8")
    store = LocalDirObjectStore(tmp_path)
    assert store.list_keys("a/") == ["a/x.json"]
    assert store.get_bytes("a/x.json") == b"[]"
    with pytest.raises(ObjectNotFoundError):
        store.get_bytes("../x")
    with pytest.raises(ObjectNotFoundError):
        store.get_bytes("a/nope.json")


def test_store_write_failures_are_source_unavailable_without_the_cause_text(
    tmp_path: Path,
) -> None:
    class Down:
        def put_object(self, **_: Any) -> Any:
            raise RuntimeError("contenuto riservato")

        def delete_object(self, **_: Any) -> Any:
            raise RuntimeError("contenuto riservato")

    store = S3ObjectStore(Down(), "b")
    for action in (lambda: store.put_bytes("k", b"x"), lambda: store.delete("k")):
        with pytest.raises(SourceUnavailableError) as caught:
            action()
        assert "riservato" not in str(caught.value) and "RuntimeError" in str(caught.value)

    (tmp_path / "occupato").write_text("un file dove servirebbe una cartella", encoding="utf-8")
    local = LocalDirObjectStore(tmp_path)
    with pytest.raises(SourceUnavailableError):
        local.put_bytes("occupato/oggetto.json", b"{}")
