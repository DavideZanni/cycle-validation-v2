"""Parti comuni dei comandi: l'applicazione Typer (`app`, `eval_app`), la sessione del modello
(`make_session`, che i test sostituiscono), le dipendenze di una validazione, la ricerca dei PDF
delle stampe e l'impronta di un file."""

import hashlib
import json
import os
from pathlib import Path

import typer

from cycle_validation.agent.factory import make_agent_session
from cycle_validation.agent.prompt import OPERATION_PROMPT_FILE, load_prompt, prompt_version
from cycle_validation.agent.session import AgentSession
from cycle_validation.config import AgentSettings, Settings, load_profile
from cycle_validation.errors import CycleValidationError, aws_error_code
from cycle_validation.extract.base import CycleExtractor
from cycle_validation.extract.factory import make_pdf_extractor
from cycle_validation.extract.pvrm320 import parse_pvrm320
from cycle_validation.ingest.pdf import read_pdf_bytes
from cycle_validation.ingest.transcribe import MANUAL_PROMPT, make_transcriber
from cycle_validation.kb.local import load_local_knowledge
from cycle_validation.kb.port import KnowledgeBase
from cycle_validation.module_kind import DR, EJ200, detect_module_kind
from cycle_validation.pipeline import Dependencies
from cycle_validation.report.manuals import (
    CycleSeen,
    from_cycle,
)
from cycle_validation.services.machines import load_machine_registry

app = typer.Typer(no_args_is_help=True, add_completion=False, help="Validazione dei cicli.")
eval_app = typer.Typer(
    no_args_is_help=True,
    help="Esperimenti: varianti provate sugli stessi cicli, rigiocate e confrontate.",
)
app.add_typer(eval_app, name="eval")


def make_session(settings: AgentSettings, transcripts_dir: Path | None) -> AgentSession:
    """Punto di sostituzione: i test iniettano una sessione finta."""
    return make_agent_session(settings, transcripts_dir)


def aws_error(error: Exception) -> str:
    """Il codice dell'errore AWS o il tipo dell'errore, mai il messaggio."""
    return aws_error_code(error) or type(error).__name__


def aws_reason(error: Exception) -> str:
    """MG254: il motivo vero di una lettura non riuscita, cioè il primo errore della catena, e che
    cosa fare se si capisce. Solo nomi di errori: niente bucket, account o testo dei documenti."""
    first: BaseException = error
    while first.__cause__ is not None:
        first = first.__cause__
    name = aws_error(first) if isinstance(first, Exception) else type(first).__name__
    if any(word in name for word in ("SSO", "Token", "Credential")):
        return f"{name}: accesso AWS scaduto, lancia `aws sso login` e poi rilancia"
    if name in ("NoSuchKey", "404", "ObjectNotFoundError"):
        return f"{name}: il file non è dove dice il comando, foto a Claude"
    if any(word in name for word in ("SSL", "Connect", "Timeout")):
        return f"{name}: rete o certificati, chiudi e riapri VS Code e poi rilancia"
    return name


PC_SETTINGS = Path("data/settings.yaml")


def pc_config(config: Path | None) -> Path | None:
    """Il file di impostazioni dato, se no quello del PC (`data/settings.yaml`) se c'è: ha l'id
    completo del modello, che la chiamata diretta vuole (l'alias «haiku» non basta)."""
    return config or (PC_SETTINGS if PC_SETTINGS.is_file() else None)


def fail(error: Exception) -> typer.Exit:
    """Scrive l'errore e chiude il comando con codice 1."""
    typer.echo(f"Errore: {error}")
    return typer.Exit(code=1)


def build_dependencies(
    settings: Settings,
    profile_name: str,
    *,
    kb_dir: Path | None,
    machines_file: Path | None,
    extractor: CycleExtractor | None,
    out_dir: Path | None,
    kb: KnowledgeBase | None = None,
    session: AgentSession | None = None,
) -> Dependencies:
    """Senza `extractor` il ciclo si estrae dal PDF con una sessione LLM a output strutturato.
    Senza `out_dir` nessun transcript; con `kb` la conoscenza è già pronta (EJ200); con
    `session` al posto del modello c'è quella (prova senza modello)."""
    profile = load_profile(profile_name, settings.paths.profiles_dir)
    if kb is None:
        kb = load_local_knowledge(kb_dir or settings.paths.knowledge_dir)
    system_prompt = load_prompt(settings.paths.prompts_dir, OPERATION_PROMPT_FILE)
    if session is None:
        session = make_session(settings.agent, out_dir / "transcripts" if out_dir else None)
    extraction_prompt = ""
    if extractor is None:
        extractor, extraction_prompt = make_pdf_extractor(
            profile, settings.agent, session, settings.paths.prompts_dir
        )
    return Dependencies(
        settings=settings,
        profile=profile,
        kb=kb,
        machines=load_machine_registry(machines_file or settings.paths.machines_file),
        extractor=extractor,
        session=session,
        system_prompt=system_prompt,
        prompt_version=prompt_version(system_prompt, extraction_prompt),
        transcriber=make_transcriber(settings.agent),
        manual_transcriber=make_transcriber(settings.agent, MANUAL_PROMPT),
    )


_SKIPPED_FOLDERS = frozenset({"node_modules", ".venv", "venv", ".git", "__pycache__"})


def pdfs_in(folder: Path) -> list[Path]:
    """I PDF di una cartella e delle sottocartelle, saltando quelle di programmi e librerie."""
    found: list[Path] = []
    for root, dirs, files in os.walk(folder):
        dirs[:] = sorted(d for d in dirs if d not in _SKIPPED_FOLDERS)
        found.extend(Path(root) / name for name in sorted(files) if name.lower().endswith(".pdf"))
    return found


def pdfs_of(paths: list[Path]) -> list[Path]:
    """I PDF dati e quelli delle cartelle date (`eval scegli`, `eval prova`)."""
    return [pdf for path in paths for pdf in (pdfs_in(path) if path.is_dir() else [path])]


def must_exist(paths: list[Path], what: str = "percorso") -> None:
    """Ferma il comando sul primo percorso che non c'è. L'ha scritto l'utente: si può mostrare."""
    for path in paths:
        if not path.exists():
            raise fail(CycleValidationError(f"Il {what} «{path}» non esiste."))


def existing_pdfs(paths: list[Path]) -> list[Path]:
    """I PDF dei percorsi dati; ferma il comando se un percorso non c'è o se non c'è nessun PDF."""
    must_exist(paths)
    pdfs = pdfs_of(paths)
    if not pdfs:
        raise fail(CycleValidationError("Nessun PDF nei percorsi dati."))
    return pdfs


def fingerprint_of(data: bytes) -> str:
    """L'impronta di un file: le prime 8 cifre del suo sha256 (nomi delle cartelle, errori noti)."""
    return hashlib.sha256(data).hexdigest()[:8]


# una stampa di ciclo pesa poco: i PDF più grandi (manuali, scansioni lunghe) non si leggono
_CYCLE_MAX_BYTES = 20 * 1024 * 1024


def read_print_cycles(
    pdfs: list[Path],
    settings: Settings,
    cycles: dict[str, CycleSeen],
    names: dict[str, list[str]],
    hash_of: dict[str, str],
) -> int:
    """Legge le stampe con il parser (zero token): `cycles` per impronta, `names` i nomi dei
    file di ogni impronta, `hash_of` l'impronta di ogni percorso. Ritorna i PDF non letti (non
    cicli PVRM320 o troppo grandi). Un'impronta già in `cycles` non si rilegge."""
    limits = load_profile("mos", settings.paths.profiles_dir).file_limits
    unread = 0
    for pdf_path in pdfs:
        try:
            if pdf_path.stat().st_size > (limits.max_bytes or _CYCLE_MAX_BYTES):
                unread += 1  # troppo grande per un ciclo (per esempio un manuale)
                continue
            data = pdf_path.read_bytes()
        except OSError:
            unread += 1
            continue
        name = fingerprint_of(data)
        names.setdefault(name, []).append(pdf_path.name)
        hash_of[str(pdf_path)] = name
        if name in cycles:
            continue
        try:
            pdf = read_pdf_bytes(data, pdf_path.name, limits)
            kind = detect_module_kind(pdf.text, settings.module_check) or ""
            cycles[name] = from_cycle(name, parse_pvrm320(pdf), military=kind == EJ200, kind=kind)
        except CycleValidationError:
            unread += 1
    return unread


def kind_label(kind: str) -> str:
    """MOS o DR per lo schermo; una testata civile che non dice DR conta come MOS."""
    return "DR" if kind == DR else "MOS"


def trial_profile(pdf: Path, settings: Settings, seen: dict[Path, str]) -> str:
    """Il profilo di un ciclo di prova letto dalla testata (zero token): `dr` per una stampa
    DR, altrimenti `mos`. Così un DR nella lista non si ferma con «Modulo sbagliato»."""
    if pdf not in seen:
        try:
            limits = load_profile("mos", settings.paths.profiles_dir).file_limits
            text = read_pdf_bytes(pdf.read_bytes(), pdf.name, limits).text
            seen[pdf] = "dr" if detect_module_kind(text, settings.module_check) == DR else "mos"
        except (CycleValidationError, OSError):
            seen[pdf] = "mos"  # il run dirà lui cosa non va
    return seen[pdf]


KNOWLEDGE_SNAPSHOTS = Path("eval/casi/aziendali/conoscenza")


def knowledge_snapshots() -> Path:
    """Dove stanno le fotografie: `CV_CONOSCENZA` se c'è, se no `eval/casi/aziendali/conoscenza`.

    Sul PC aziendale nuovo (21-12) la cartella della v2 è lunga e con le cartelle della conoscenza
    si passano i 260 caratteri di Windows: le fotografie vanno in una cartella corta."""
    return Path(os.environ.get("CV_CONOSCENZA") or KNOWLEDGE_SNAPSHOTS)


def latest_knowledge(root: Path | None = None) -> Path:
    """La versione pubblicata della conoscenza civile nell'ultima fotografia (comando `eval fotografia`),
    come la trovano i blocchi PowerShell: `.../knowledge/civil/current.json` → `path`."""
    root = root or knowledge_snapshots()
    snapshots = sorted(p for p in root.glob("foto-*") if p.is_dir()) if root.is_dir() else []
    if not snapshots:
        raise CycleValidationError(
            f"Nessuna fotografia della conoscenza in {root} (comando `eval fotografia`)."
        )
    pointers = sorted(snapshots[-1].rglob("current.json"))
    civil = [p for p in pointers if p.parent.name == "civil"] or pointers
    if not civil:
        raise CycleValidationError(f"Nessun current.json in {snapshots[-1]}.")
    pointer = json.loads(civil[0].read_text("utf-8-sig"))
    return civil[0].parent / str(pointer["path"])
