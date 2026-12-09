"""MG158: la scelta dei file EJ200 per la grande ingestion (300-400 PDF) e la copia nel
campione QA che legge l'ingestion da SageMaker. Si guardano solo percorso, byte e data degli
originali su S3, mai il contenuto; a schermo solo conteggi, mai i nomi dei file.

Ordine di importanza:
1. i documenti citati dalle stampe EJ200 (la issue citata e l'ultima);
2. gli altri documenti nelle stesse cartelle dei citati (stessa fonte);
3. l'ultima issue di ogni altro documento, i più recenti prima, divisi tra RDR, RN ed EF in
   proporzione a quanti ce ne sono (almeno un decimo dei posti a tipo, se ci sono).
Fuori: non PDF, file sotto 2 KB (vuoti o rotti), doppioni (stesso nome e stessi byte), issue
vecchie di un documento che ne ha una più nuova (tranne quella citata da una stampa)."""

import re
from collections import Counter, defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from typing import Any

from cycle_validation.domain.cycle import Cycle
from cycle_validation.evaluation.ej200_local import (
    QA_GROUPS,
    _type_folder,
    manual_files,
    qa_target,
)
from cycle_validation.kb.ej200 import compact_code

MIN_BYTES = 2048
TARGET = 350
_RAW = "/raw/"
_TYPES = tuple(folder for folder, _group in QA_GROUPS)
_GROUP = dict(QA_GROUPS)
# `<codice>-<issue>` all'inizio del nome: «RDR-300-02 titolo» → RDR-300, issue 2
_CODE_ISSUE = re.compile(
    r"^(?P<code>[A-Z]+[\s\-_]?\d[0-9A-Z\-]*?)[\s\-_.]+(?:ISS(?:UE)?\.?\s*)?"
    r"(?P<issue>\d{1,2})(?![0-9A-Z])",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class Candidate:
    key: str
    size: int
    date: str
    folder: str  # RDR, RN o EF
    document: str
    issue: int | None

    @property
    def relative(self) -> str:
        return self.key[self.key.find(_RAW) + len(_RAW) :]

    @property
    def parent(self) -> str:
        """La cartella del file, se non è la cartella del tipo (`raw/RN/`)."""
        parent = self.relative.rsplit("/", 1)[0] if "/" in self.relative else ""
        return parent if "/" in parent or parent.upper().startswith("RDR") else ""


@dataclass
class Selection:
    originals: Counter[str] = field(default_factory=Counter)
    dropped: Counter[str] = field(default_factory=Counter)
    documents: int = 0
    present: int = 0
    chosen: list[tuple[str, Candidate]] = field(default_factory=list)
    sources: int = 0
    sources_found: int = 0


def _candidate(key: str, size: int, date: str) -> Candidate | None:
    at = key.find(_RAW)
    if at < 0 or key.endswith("/"):
        return None
    relative = key[at + len(_RAW) :]
    folder = _type_folder(relative)
    if folder is None:
        return None
    stem = relative.rsplit("/", 1)[-1].rsplit(".", 1)[0].strip()
    match = _CODE_ISSUE.match(stem)
    code = match.group("code") if match else stem
    issue = int(match.group("issue")) if match else None
    return Candidate(key, size, date, folder, f"{folder}:{compact_code(code)}", issue)


def _newest_first(items: Iterable[Candidate]) -> list[Candidate]:
    return sorted(items, key=lambda c: (c.date, c.key), reverse=True)


def _shares(sizes: dict[str, int], slots: int) -> dict[str, int]:
    """I posti per tipo: almeno un decimo (e almeno uno) a testa, se ci sono file, il resto in proporzione."""
    if sum(sizes.values()) <= slots:
        return dict(sizes)
    floor = max(1, slots // 10) if slots >= len(sizes) else 0
    give = {kind: min(n, floor) for kind, n in sizes.items()}
    left = slots - sum(give.values())
    while left > 0:
        room = {kind: sizes[kind] - give[kind] for kind in sizes if sizes[kind] > give[kind]}
        total = sum(room.values())
        step = {kind: min(room[kind], left * room[kind] // total) for kind in room}
        if not any(step.values()):
            step = {max(room, key=lambda kind: (room[kind], kind)): 1}
        for kind, n in step.items():
            give[kind] += n
        left -= sum(step.values())
    return give


def _cited(cycles: Sequence[Cycle | None], pool: Sequence[Candidate]) -> tuple[set[str], int, int]:
    """Le chiavi dei documenti citati dalle stampe (issue citata se c'è, sennò tutte),
    quante fonti e quante trovate."""
    keys = [c.key for c in pool]
    where = {c.key: c.relative for c in pool}.__getitem__
    found: set[str] = set()
    sources = hits = 0
    for cycle in cycles:
        for source in cycle.sources if cycle else []:
            sources += 1
            files, same = manual_files(source.manual, keys, where)
            if not files:
                files, same = manual_files(source.manual, keys, where, without_kind=True)
            hits += bool(files)
            found.update(same or files)
    return found, sources, hits


def choose(
    entries: Iterable[tuple[str, int, str]],
    cycles: Sequence[Cycle | None],
    present: set[str],
    sample: str,
    target: int = TARGET,
) -> Selection:
    """Sceglie i file da aggiungere al campione QA (`sample`) per arrivare a `target` PDF
    EJ200; `present` sono le chiavi che il campione ha già."""
    result = Selection()
    seen: set[tuple[str, int]] = set()
    pool: list[Candidate] = []
    for key, size, date in entries:
        item = _candidate(key, size, date)
        if item is None or "-output/" in key or "ingestion-v2-test-qa/" in key:
            continue
        result.originals[item.folder] += 1
        if not key.lower().endswith(".pdf"):
            result.dropped["non PDF"] += 1
        elif size < MIN_BYTES:
            result.dropped["sotto 2 KB"] += 1
        elif (twin := (item.relative.rsplit("/", 1)[-1].casefold(), size)) in seen:
            result.dropped["doppioni"] += 1
        else:
            seen.add(twin)
            pool.append(item)
    cited, result.sources, result.sources_found = _cited(cycles, pool)
    newest: dict[str, int] = {}
    for item in pool:
        if item.issue is not None:
            newest[item.document] = max(newest.get(item.document, -1), item.issue)
    # del documento citato anche l'ultima issue
    cited_documents = {c.document for c in pool if c.key in cited}
    cited |= {
        c.key
        for c in pool
        if c.document in cited_documents and c.issue == newest.get(c.document, c.issue)
    }
    latest = [c for c in pool if c.issue is None or c.issue == newest[c.document] or c.key in cited]
    result.dropped["issue vecchie"] = len(pool) - len(latest)
    result.documents = len({c.document for c in latest})
    in_sample = {c.key for c in latest if qa_target(sample, c.key) in present}
    result.present = sum(
        1 for key in present if key.lower().endswith(".pdf") and _in_groups(sample, key)
    )
    slots = max(0, target - result.present)
    todo = [c for c in latest if c.key not in in_sample]
    first = _newest_first(c for c in todo if c.key in cited)
    folders = {c.parent for c in pool if c.key in cited and c.parent}
    second = _newest_first(c for c in todo if c.key not in cited and c.parent in folders)
    taken = {c.key for c in first + second}
    for tier, items in (("citati", first), ("cartelle dei citati", second)):
        for item in items:
            if len(result.chosen) < slots:
                result.chosen.append((tier, item))
    rest: dict[str, list[Candidate]] = defaultdict(list)
    for item in _newest_first(c for c in todo if c.key not in taken):
        rest[item.folder].append(item)
    shares = _shares({k: len(rest[k]) for k in _TYPES}, slots - len(result.chosen))
    for kind in _TYPES:
        result.chosen += [("ultima issue", item) for item in rest[kind][: shares[kind]]]
    return result


def _in_groups(sample: str, key: str) -> bool:
    root = sample.rstrip("/") + "/"
    return any(key.startswith(f"{root}{group}/raw/") for _folder, group in QA_GROUPS)


def selection_lines(result: Selection, target: int) -> list[str]:
    """Il riepilogo a schermo: solo conteggi."""
    tiers = Counter(tier for tier, _ in result.chosen)
    kinds = Counter(_GROUP[item.folder] for _, item in result.chosen)
    size = sum(item.size for _, item in result.chosen) / 1_000_000
    lines = [
        "Originali EJ200 in raw: "
        + " · ".join(f"{kind} {result.originals[kind]}" for kind in _TYPES),
        "Tolti: "
        + " · ".join(
            f"{why} {result.dropped[why]}"
            for why in ("non PDF", "sotto 2 KB", "doppioni", "issue vecchie")
        ),
        f"Documenti candidati (ultima issue): {result.documents}",
    ]
    if result.sources:
        lines.append(f"Fonti delle stampe: {result.sources} · trovate su S3 {result.sources_found}")
    lines += [
        f"Già nel campione QA: {result.present} PDF EJ200 (obiettivo {target})",
        f"Da aggiungere: {len(result.chosen)} · "
        + " · ".join(f"{t} {tiers[t]}" for t in ("citati", "cartelle dei citati", "ultima issue"))
        + " · per tipo "
        + " · ".join(f"{group} {kinds[group]}" for _f, group in QA_GROUPS)
        + f" · {size:.0f} MB",
    ]
    return lines


def copy_selection(store: Any, result: Selection, sample: str) -> list[str]:
    """Copia i file scelti nel campione QA, ognuno nella cartella del suo tipo. Gli originali
    non si toccano; un file già presente non si ricopia."""
    there = set(store.list_keys(sample.rstrip("/") + "/"))
    copied = 0
    for _tier, item in result.chosen:
        target = qa_target(sample, item.key)
        if target is None or target in there:
            continue
        store.put_bytes(target, store.get_bytes(item.key))
        there.add(target)
        copied += 1
    counts = Counter(
        group
        for key in store.list_keys(sample.rstrip("/") + "/")
        for _folder, group in QA_GROUPS
        if key.lower().endswith(".pdf") and key.startswith(f"{sample.rstrip('/')}/{group}/raw/")
    )
    return [
        f"Copiati: {copied}",
        "Campione QA, PDF EJ200 per tipo: "
        + " · ".join(f"{group} {counts[group]}" for _f, group in QA_GROUPS),
    ]
