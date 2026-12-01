"""Copia di una cartella dello store (S3) in una cartella locale (`sync_snapshot`): così la
conoscenza pubblicata si legge con lo stesso lettore della cartella locale (`kb/local.py`)."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from cycle_validation.errors import KnowledgeError
from cycle_validation.kb.stores import ObjectNotFoundError, ObjectStore

MANIFEST = "manifest.json"


def sync_snapshot(store: ObjectStore, prefix: str, dest: Path, *, workers: int = 8) -> int:
    """Copia in `dest` ogni oggetto sotto `prefix`. Restituisce quanti ne ha copiati.

    Le chiavi si controllano tutte prima di scaricare; poi i download vanno in parallelo
    (con 2000 documenti, uno alla volta sarebbe lento)."""
    root_prefix = prefix.rstrip("/") + "/"
    keys = [key for key in store.list_keys(root_prefix) if not key.endswith("/")]
    if root_prefix + MANIFEST not in keys:
        raise KnowledgeError(f"{MANIFEST} non trovato sotto '{root_prefix}'.")
    root = dest.resolve()
    targets: list[tuple[str, Path]] = []
    for key in keys:
        target = (root / key[len(root_prefix) :]).resolve()
        if not target.is_relative_to(root):
            raise KnowledgeError(
                f"La chiave '{key}' esce dalla cartella: ignorata, snapshot rifiutato."
            )
        targets.append((key, target))

    def copy(item: tuple[str, Path]) -> None:
        key, target = item
        try:
            data = store.get_bytes(key)
        except ObjectNotFoundError as exc:
            raise KnowledgeError(f"Oggetto '{key}' sparito durante il download.") from exc
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)

    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        for _ in pool.map(copy, targets):
            pass
    return len(keys)
