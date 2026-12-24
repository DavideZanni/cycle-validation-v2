"""Il file caricato è del tipo scelto? MOS, DR oppure militare (EJ200).

Il tipo si legge dalla testata della stampa del ciclo, senza modello:

- il campo `PROGETTO` dice se il ciclo è militare (EJ200) o civile (GENX, LEAP);
- per un ciclo civile, un riferimento DR in testata lo distingue da un MOS.

Se il tipo letto è diverso da quello scelto si solleva `WrongModuleError`, prima
dell'estrazione. Dal frontend un MOS e un DR scambiati non fermano niente: `api/runner.py`
continua con il tipo giusto (`switch_to`). Tra civile e militare invece ci si ferma: dati e
permessi sono separati. Se la testata non si riconosce non si blocca nulla (assente non
significa sbagliato): restano i limiti del profilo.

Da confermare sulle stampe reali: come una stampa DR si distingue da una MOS. I marcatori
sono in `config/settings.yaml` (`module_check.dr_markers`); vuoti = MOS e DR non distinti.
"""

import re
from collections.abc import Iterator

from cycle_validation.config import ModuleCheckSettings
from cycle_validation.errors import IngestError, WrongModuleError
from cycle_validation.extract.pvrm320_report import is_pvrm320_report
from cycle_validation.extract.technical_sheet import parse_technical_sheet
from cycle_validation.ingest.pdf import PdfDocument
from cycle_validation.resolve.dr import cited_dr_numbers
from cycle_validation.text import squash

MOS = "mos"
DR = "dr"
EJ200 = "ej200"
CIVIL = "civil"  # civile, senza poter dire se MOS o DR

_LABELS = {
    MOS: "un ciclo civile MOS",
    DR: "un ciclo civile DR",
    EJ200: "un ciclo militare (EJ200)",
    CIVIL: "un ciclo civile",
}
# Che cosa fare quando si scambiano civile e militare
_WHAT_TO_DO = {
    True: "Apri una nuova validazione EJ200 e ricarica il file.",
    False: "Apri una nuova validazione civile e ricarica il file.",
}
# Il pezzo a cui si applica un DR, scritto nella stampa
_APPLY_ON_SERIAL = re.compile(r"APPLY\s+ON\s+S\s*/\s*N", re.IGNORECASE)
NOT_A_CYCLE = (
    "Il file caricato non sembra la stampa di un ciclo: non c'è scritto né CICLO né TARGA. "
    "Carica qui la stampa del ciclo."
)
SHEET_NOT_CYCLE = (
    "Il file caricato è un cartellino operativo (DT), non la stampa del ciclo. "
    "Carica qui la stampa del ciclo."
)
_HEADER_START = re.compile(r"^\s*CICLO\s*:")
_HEADER_END = re.compile(r"^\s*(?:={10,}|TARGA\b)")
_HEADER_MAX_LINES = 10
_PROJECT = re.compile(r"PROGETTO[\s.:]*(.*)$")


def _header_lines(text: str) -> Iterator[str]:
    """Righe delle testate (una per pagina): da `CICLO :` alla riga di separazione o
    all'intestazione della tabella. Il testo delle operazioni resta fuori."""
    remaining = 0
    for line in text.splitlines():
        if _HEADER_START.match(line):
            remaining = _HEADER_MAX_LINES
        elif remaining and _HEADER_END.match(line):
            remaining = 0
        if remaining:
            remaining -= 1
            yield line


def _contains_any(value: str, markers: list[str]) -> bool:
    folded = squash(value)
    return any(squash(marker) in folded for marker in markers if marker.strip())


def detect_module_kind(text: str, rules: ModuleCheckSettings) -> str | None:
    """`mos`, `dr`, `ej200`, `civil` (civile ma MOS/DR non distinguibili) oppure None."""
    header = list(_header_lines(text))
    projects = [match.group(1) for line in header if (match := _PROJECT.search(line))]
    military = any(_contains_any(value, rules.military_projects) for value in projects)
    civil = any(_contains_any(value, rules.civil_projects) for value in projects)
    if military == civil:  # nessun progetto riconosciuto, oppure testate in conflitto
        return None
    if military:
        return EJ200
    if not rules.dr_markers:
        return CIVIL
    patterns = [re.compile(marker, re.IGNORECASE) for marker in rules.dr_markers]
    is_dr = any(pattern.search(line) for line in header for pattern in patterns)
    return DR if is_dr else MOS


def _same(detected: str, chosen: str) -> bool:
    if detected == CIVIL:
        return chosen in (MOS, DR)
    return detected == chosen


def _names_a_dr(text: str) -> bool:
    """La stampa parla di un DR anche se la testata non lo dice: ne scrive il numero o il pezzo a
    cui si applica. A chi ha scelto DR si crede."""
    return bool(cited_dr_numbers(text) or _APPLY_ON_SERIAL.search(text))


def switch_to(chosen: str, detected: str) -> str | None:
    """Il tipo con cui continuare se quello scelto è sbagliato: solo tra MOS e DR."""
    civil = (MOS, DR)
    return detected if chosen in civil and detected in civil and chosen != detected else None


def check_is_a_cycle(pdf: PdfDocument) -> None:
    """Un file che non è un ciclo si dice subito, senza usare il modello: un cartellino, dal suo
    cartiglio (codice del ciclo e operazione), o un testo dove non c'è scritto né CICLO né TARGA né il
    programma della stampa (PVRM…).
    Nel dubbio si va avanti."""
    if is_pvrm320_report(pdf) or any(True for _ in _header_lines(pdf.text)):
        return
    sheet = parse_technical_sheet(pdf)
    if sheet.router and sheet.operation:
        raise IngestError(SHEET_NOT_CYCLE)
    words = squash(pdf.text)
    if not any(squash(word) in words for word in ("CICLO", "TARGA", "PVRM")):
        raise IngestError(NOT_A_CYCLE)


def check_module_kind(text: str, chosen: str, rules: ModuleCheckSettings) -> None:
    """Solleva WrongModuleError se il modulo riconosciuto non è quello scelto."""
    if not rules.enabled or chosen not in (MOS, DR, EJ200):
        return
    detected = detect_module_kind(text, rules)
    if detected is None or _same(detected, chosen):
        return
    if chosen == DR and detected == MOS and _names_a_dr(text):
        return
    message = (
        f"Modulo sbagliato: hai scelto {_LABELS[chosen]}, ma il file caricato è "
        f"{_LABELS[detected]}."
    )
    if EJ200 in (chosen, detected):
        message += f" {_WHAT_TO_DO[detected == EJ200]}"
    raise WrongModuleError(message, detected)
