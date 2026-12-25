"""I data module che servono a ogni cartellino operativo (DT) e quali file ci sono (MG250).

Un DT scrive il codice del data module sotto la scheda; il file scaricato lo scrive dentro, accanto
a «DMC:», e attaccato nel nome. Qui si abbinano per codice: quello scritto **dentro** il file. Solo
a schermo, con i codici veri, sul PC dell'utente: niente S3, niente modello.
"""

import re
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path

from cycle_validation.checks.technical_sheet import other_engine, spans
from cycle_validation.domain.cycle import Cycle
from cycle_validation.errors import CycleValidationError
from cycle_validation.extract.data_module import DataModule, parse_data_module
from cycle_validation.extract.technical_sheet import DATA_MODULE, TechnicalSheet

# Il codice attaccato, come nel nome dei file e in qualche stampa
_ATTACHED = re.compile(
    r"(?<![A-Z0-9])(?:DMC-?)?(E2)([A-Z])(\d\d)(\d\d)(\d\d)(\d\d[A-Z])(\d{3}[A-Z])([A-Z])(?![A-Z0-9])",
    re.IGNORECASE,
)
_ISSUE = re.compile(r"_(\d{1,3})$")
_FOLDER = re.compile(r"(?:data[ _-]?modules?|dm)", re.IGNORECASE)
_PARTS = 8  # `E2-A-11-22-33-01A-300B-D`


@dataclass(frozen=True)
class ModuleFile:
    """Un file di data module: il codice scritto dentro, se no quello del nome."""

    name: str
    module: DataModule
    issue: str = ""
    note: str = ""


@dataclass
class _Need:
    """Un data module che serve a un'operazione: in quali righe del DT, o nella stampa."""

    code: str
    rows: list[int] = field(default_factory=list)
    sheet: TechnicalSheet | None = None


def module_folder(root: Path) -> Path | None:
    """La cartella dei data module accanto ai lavaggi («data module», «DM»)."""
    return next(
        (p for p in sorted(root.iterdir()) if p.is_dir() and _FOLDER.fullmatch(p.name.strip())),
        None,
    )


def _dashed(code: str) -> str:
    """Il codice con tutti i suoi trattini: la stampa a volte ne dimentica uno
    (`E2-A-11-22-33-01A300B-D`). Un codice incompleto resta com'è."""
    whole = _ATTACHED.fullmatch(code.replace("-", ""))
    return "-".join(whole.groups()).upper() if whole else code.upper().rstrip("-")


def codes_in(text: str) -> list[str]:
    """I codici dei data module di un testo, con i trattini anche se sono scritti attaccati."""
    attached = (match.group(0) for match in _ATTACHED.finditer(text))
    return list(dict.fromkeys(map(_dashed, [*DATA_MODULE.findall(text), *attached])))


def read_module_files(paths: Sequence[Path]) -> tuple[list[ModuleFile], list[str]]:
    """I file dei data module letti, e una riga per ognuno che non si può usare."""
    from cycle_validation.ingest.pdf import read_pdf
    from cycle_validation.pipeline import SHEET_LIMITS

    files: list[ModuleFile] = []
    unread: list[str] = []
    for path in paths:
        named = next(iter(codes_in(path.stem)), None)
        try:
            module = parse_data_module(read_pdf(path, SHEET_LIMITS))
        except CycleValidationError as error:
            unread.append(f"  {path.name}: non si legge ({type(error).__name__})")
            continue
        note = ""
        if module.code is None:
            if named is None:
                unread.append(f"  {path.name}: codice non trovato, né dentro né nel nome")
                continue
            module = DataModule(named, module.pages, module.engine, module.versions)
            note = "codice preso dal nome del file"
        elif named and not module.is_cited(named):
            note = f"ATTENZIONE: il nome del file dice {named}, dentro c'è {module.code}"
        issue = _ISSUE.search(path.stem)
        files.append(ModuleFile(path.name, module, issue[1] if issue else "", note))
    return files, unread


def _needs(sheet: TechnicalSheet) -> list[_Need]:
    found: dict[str, _Need] = {}
    for row in sheet.rows:
        for code in row.modules:
            code = _dashed(code)
            need = found.setdefault(code, _Need(code, sheet=sheet))
            need.rows.append(row.number)
    return list(found.values())


def _without_a_part(code: str, files: Sequence[ModuleFile]) -> ModuleFile | None:
    """Il file con il codice del DT, a cui però manca un pezzo in mezzo. Se più file vanno bene
    non si tira a indovinare."""
    cited = code.split("-")
    found = []
    for file in files:
        own = (file.module.code or "").split("-")
        if any(own[:n] + own[n + 1 :] == cited for n in range(len(own))):
            found.append(file)
    return found[0] if len(found) == 1 else None


def _near(code: str, files: Sequence[ModuleFile]) -> str:
    """Lo stesso numero con un'altra lettera (04A e 04E): è un altro data module."""
    cited = code.split("-")
    for file in files:
        own = (file.module.code or "").split("-")
        changed = [(a, b) for a, b in zip(cited, own, strict=False) if a != b]
        if len(own) == len(cited) and len(changed) == 1:
            wanted, there = changed[0]
            if wanted[:2] == there[:2]:
                return f" (hai {there}, qui serve {wanted}: è un altro data module)"
    return " (codice incompleto)" if len(cited) < _PARTS else ""


def _right_files(code: str, files: Sequence[ModuleFile]) -> list[ModuleFile]:
    """I file di quel data module; se ci sono più issue, solo la più recente."""
    found = [file for file in files if file.module.is_cited(code)]
    latest = max((int(file.issue or 0) for file in found), default=0)
    return [file for file in found if int(file.issue or 0) == latest]


def _washing_needs(
    sheets: Sequence[TechnicalSheet], cycles: Sequence[Cycle]
) -> list[tuple[str, list[_Need]]]:
    """Per operazione, i data module scritti nei DT e quelli scritti solo nelle stampe."""
    entries = [(sheet.operation or "?", _needs(sheet)) for sheet in sheets]
    in_sheets = {(operation, need.code) for operation, needs in entries for need in needs}
    for cycle in cycles:
        for op in cycle.operations:
            text = " ".join((op.operation_description, *op.task_codes, op.original_task or ""))
            codes = [c for c in codes_in(text) if (op.operation_number, c) not in in_sheets]
            if codes:
                entries.append((op.operation_number, [_Need(code) for code in codes]))
    return sorted(entries, key=lambda entry: entry[0])


def match_modules(
    groups: Sequence[tuple[str, Sequence[TechnicalSheet], Sequence[Cycle]]],
    files: Sequence[ModuleFile],
) -> list[str]:
    """Per ogni lavaggio (nome, DT, stampe) e operazione il file giusto, o che cosa manca; poi
    che cosa caricare con ogni ciclo, dove serve ogni file e i data module da cercare."""
    lines: list[str] = []
    missing: dict[str, list[str]] = {}  # codice → posti dove serve
    used: dict[str, list[str]] = {}  # nome del file → posti dove serve
    for name, sheets, cycles in groups:
        lines.append(name)
        load: list[str] = []
        for operation, needs in _washing_needs(sheets, cycles):
            if not needs:
                lines.append(f"  {operation}  nessun data module nel DT")
            place = f"{name} op. {operation}"
            for need in needs:
                where = "stampa"
                if need.rows:
                    where = f"{'riga' if len(need.rows) == 1 else 'righe'} {spans(need.rows)}"
                start = f"  {operation}  {need.code} ({where}): "
                right = _right_files(need.code, files)
                if not right:
                    if whole := _without_a_part(need.code, files):
                        lines.append(f"{start}al codice manca un pezzo, forse è {whole.name}")
                    else:
                        lines.append(f"{start}MANCA{_near(need.code, files)}")
                        _add(missing.setdefault(need.code, []), place)
                for file in right:
                    different = need.sheet and other_engine(file.module, need.sheet)
                    lines.append(
                        f"{start}{file.name}"
                        + (" (ATTENZIONE: motore o versione diversi dal DT)" if different else "")
                    )
                    _add(load, file.name)
                    _add(used.setdefault(file.name, []), place)
        lines.append(f"  DA CARICARE CON QUESTO CICLO: {', '.join(load) or 'nessuno'}")
    lines += _files_used(files, used)
    lines.append(f"DATA MODULE DA CERCARE: {len(missing)}")
    lines += [f"  {code}   ({'; '.join(places)})" for code, places in sorted(missing.items())]
    return lines


def _add(items: list[str], item: str) -> None:
    if item not in items:
        items.append(item)


def _files_used(files: Sequence[ModuleFile], used: dict[str, list[str]]) -> list[str]:
    """Per ogni file dove serve, o perché non serve."""
    latest = {file.name for f in files for file in _right_files(f.module.code or "", files)}
    lines = [f"I TUOI DATA MODULE: {len(files)}"]
    for file in files:
        issue = f", issue {file.issue}" if file.issue else ""
        note = f" [{file.note}]" if file.note else ""
        said = "; ".join(used.get(file.name, [])) or "nessun DT lo scrive"
        if file.name not in latest:
            said = "non serve, hai un'issue più recente"
        lines.append(f"  {file.name}{issue}: {said}{note}")
    return lines


def _same(file: ModuleFile, other: ModuleFile) -> bool:
    return file.module.code == other.module.code and int(file.issue or 0) == int(other.issue or 0)


def check_folders(
    groups: Sequence[tuple[str, Sequence[TechnicalSheet], Sequence[ModuleFile] | None]],
    files: Sequence[ModuleFile],
) -> list[str]:
    """MG253: la cartella «DM» di ogni lavaggio contro i suoi DT: che cosa è giusto, che cosa
    manca (e quale file copiare, se è altrove), che cosa è di troppo. `None` = non c'è."""
    lines = ["LE CARTELLE DM DEI LAVAGGI:"]
    for name, sheets, own in groups:
        if own is None:
            lines.append(f"  {name}: la cartella DM non c'è")
            continue
        places: dict[str, list[str]] = {}
        for sheet in sheets:
            for need in _needs(sheet):
                places.setdefault(need.code, []).append(sheet.operation or "?")
        good: list[ModuleFile] = []
        to_fix: list[str] = []
        to_find: list[str] = []
        for code, operations in sorted(places.items()):
            where = f"op. {', '.join(dict.fromkeys(operations))}"
            best = _right_files(code, files)
            there = _right_files(code, own)
            if not best and (whole := _without_a_part(code, files)):
                best = [whole]  # al codice del DT manca un pezzo
                there = [file for file in own if _same(file, whole)]
            if not best:
                to_find.append(f"    da scaricare: {code} ({where})")
            elif any(_same(file, best[0]) for file in there):
                good += [file for file in there if file not in good]
            else:
                old = f", al posto di {there[0].name}" if there else ""
                to_fix.append(f"    MANCA: copia {best[0].name} ({where}){old}")
                good += there  # l'issue vecchia è già detta
        extra = [file for file in own if file not in good]
        to_fix += [f"    DI TROPPO: {file.name}, nessun DT di questo lavaggio" for file in extra]
        said = "DA CORREGGERE" if to_fix else "giusta"
        if to_find and not to_fix:
            said = "giusta, ma manca ancora qualcosa da scaricare"
        lines.append(f"  {name}: {said} ({len(own)} file)")
        lines += [*to_fix, *to_find]
    return lines
