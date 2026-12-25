"""Impostazioni e profili, validati al caricamento con messaggi che dicono cosa correggere."""

import re
from pathlib import Path
from typing import Any, Literal

import yaml
from chatbot_ai_sdk.logging import get_logger
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator, model_validator

from cycle_validation.domain.check import CheckName
from cycle_validation.errors import ConfigError

logger = get_logger(__name__)


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


# Impostazioni tolte dal codice: le prove sono finite e ognuna è diventata codice fisso (sempre
# accesa) oppure è stata scartata (docs/MEMORIA.md). Un `data/settings.yaml` vecchio sul PC
# può ancora averle: si ignorano invece di fermare l'avvio, con un avviso nel log.
RETIRED_AGENT_KEYS = frozenset(
    {
        "boundary_limits_note",
        "compare_languages",
        "compare_languages_strict",
        "direct_cache",
        "direct_transport",
        "dr_consistency",
        "dr_procedure_always",
        "general_definitions_note",
        "inspection_source",
        "itemized_check",
        "languages_from_code",
        "missing_task_note",
        "out_of_scope",
        "prudent_out_of_scope",
        "search_when_unverifiable",
        "separate_languages",
        "session_backend",
        "shared_reference_first",
        "sheet_consistency",
        "shop_details",
        "shop_values",
        "skip_missing_task",
        "special_process_sheet",
        "task_stage_check",
        "use_bedrock",
    }
)


class AgentSettings(_Strict):
    """Come si usa il modello: quale, quanto ragiona, quante sessioni, tempi, prezzi, regole."""

    @model_validator(mode="before")
    @classmethod
    def _drop_retired(cls, data: Any) -> Any:
        """Toglie (con un avviso nel log) le impostazioni che non esistono più, così un file vecchio
        non ferma l'avvio."""
        if not isinstance(data, dict):
            return data
        retired = sorted(key for key in data if key in RETIRED_AGENT_KEYS)
        if retired:
            logger.warning("Impostazioni tolte, ignorate: %s", ", ".join(retired))
        kept = {key: value for key, value in data.items() if key not in RETIRED_AGENT_KEYS}
        # `direct_model` (vecchio nome) vince su `model`, come prima: un solo id da cambiare
        direct = kept.pop("direct_model", None)
        if direct:
            kept["model"] = direct
        return kept

    # --- Il modello ---
    # Id del modello o del profilo di inferenza Bedrock (sul PC e in azienda: `eu.anthropic...`,
    # scritto in `data/settings.yaml`). `haiku` è solo un segnaposto: Bedrock non lo accetta.
    model: str = "haiku"
    # Ragionamento dei controlli (low: meno costo, stessi esiti) e della lettura del PDF (high:
    # con low la lettura era peggiore). None = predefinito del modello.
    effort: Literal["low", "medium", "high"] | None = "low"
    extraction_effort: Literal["low", "medium", "high"] | None = "high"
    # Regione Bedrock. None = quella dell'ambiente (AWS_REGION).
    aws_region: str | None = None
    # Prezzi in dollari per milione di token, per il costo nel report (listino di Haiku). La
    # scrittura in cache costa 1,25 volte l'ingresso, la lettura 0,1 volte.
    direct_input_price: float = Field(default=0.10, ge=0)
    direct_output_price: float = Field(default=0.50, ge=0)

    # --- Pagine fotografate o PDF senza testo ---
    # Modello che le trascrive (None = solo PDF con testo) e quante pagine insieme.
    transcribe_model: str | None = None
    transcribe_concurrency: int = Field(default=4, ge=1, le=16)

    # --- Sessioni ---
    # Passi massimi: con ricerca (Grep e Read), con il testo nel messaggio, lettura del PDF.
    max_turns: int = Field(default=10, ge=1, le=50)
    inline_max_turns: int = Field(default=3, ge=1, le=10)
    extraction_max_turns: int = Field(default=3, ge=1, le=10)
    # Sessioni insieme, nuovi tentativi dopo un guasto e dopo una risposta fuori schema.
    concurrency: int = Field(default=12, ge=1, le=32)  # MG105
    retries: int = Field(default=2, ge=0, le=5)
    retry_backoff_s: float = Field(default=2.0, ge=0)
    invalid_output_retries: int = Field(default=1, ge=0, le=3)
    # Tempo massimo di una sessione dei controlli e della lettura del PDF: oltre, WARNING per
    # errore tecnico invece di un'attesa senza fine. None = nessun limite.
    session_timeout_s: float | None = Field(default=90, gt=0, le=600)
    extraction_timeout_s: float | None = Field(default=300, gt=0, le=1800)
    # Tempo massimo dei controlli con il modello di una validazione (MG53), sotto i 600 s del
    # backend: le sessioni che non finiscono diventano WARNING e il report esce con quello che
    # c'è. None = nessun limite.
    validation_timeout_s: float | None = Field(default=480, gt=0)
    # Sessioni dei controlli che un ciclo può aprire in tutto, contro una spesa fuori controllo: le
    # operazioni oltre il massimo diventano WARNING. Vuoto = nessun massimo.
    max_sessions: int | None = Field(default=None, ge=1)
    # Confronti tra le lingue di più operazioni in una sessione sola (MG55). 0 = uno per
    # operazione.
    language_batch_size: int = Field(default=8, ge=0, le=30)

    # --- Lettura dei documenti (GRASP) ---
    # Righe massime per Read, finestra consigliata, righe prima del match, contesto del Grep.
    read_limit: int = Field(default=40, ge=5, le=200)
    read_window: int = Field(default=30, ge=5, le=200)
    read_before: int = Field(default=15, ge=0, le=100)
    grep_max_context: int = Field(default=10, ge=0, le=50)
    # Fino a questo numero di righe il testo del task va nel messaggio, senza strumenti.
    inline_max_lines: int = Field(default=150, ge=0, le=2000)
    # Tolleranza in righe tra la riga citata dal modello e quella vera.
    citation_window: int = Field(default=3, ge=0, le=20)

    # --- Regole ---
    # Un ERRATO del modello si rifà altre N volte: resta ERRATO solo se lo ritrovano tutte,
    # altrimenti WARNING GIUDIZIO_INSTABILE. 0 = nessuna conferma.
    confirm_contradiction: int = Field(default=2, ge=0, le=5)
    # MG130: «il manuale non basta» si rifà una volta prima di dare il WARNING, perché il
    # modello non risponde sempre uguale. False = il WARNING subito.
    repeat_not_enough: bool = True
    # Regole finali, sugli esiti già fatti (`verdict/final_rules.py`). Si provano sulle prove
    # già fatte con `eval rigioca` (0 $).
    final_rules: list[str] = Field(
        default_factory=lambda: [
            "fonte_assente_una_volta",
            "parola_limite_contro_citazione",
            "limite_contro_citazione",
            "marcatura_nei_codici",
            "solo_la_figura",
        ]
    )
    # MG125: un'operazione che cita un task che il manuale non ha va lo stesso al modello, con
    # il testo delle fonti del ciclo (l'avviso sul task resta nella colonna Task code). False =
    # come prima: WARNING `FONTE_ASSENTE` subito, senza modello.
    compare_without_task: bool = True
    # MG93: toglie l'inglese dalle descrizioni dei cicli civili, come se fossero EJ200. Solo una
    # misura (variante `solo_italiano`), mai nel servizio.
    italian_only: bool = False

    @field_validator("final_rules")
    @classmethod
    def _known_rules(cls, value: list[str]) -> list[str]:
        from cycle_validation.verdict.final_rules import RULES  # qui: niente import circolari

        unknown = [name for name in value if name not in RULES]
        if unknown:
            raise ValueError(f"regole finali sconosciute: {', '.join(unknown)}")
        return value

    # Testo delle sessioni su disco: contiene cicli e manuali. Spento nel servizio, acceso
    # negli esperimenti (eval/varianti/baseline.yaml).
    save_transcripts: bool = False


class PathSettings(_Strict):
    """Percorsi relativi alla cartella da cui si lancia lo strumento."""

    profiles_dir: Path = Path("config/profiles")
    prompts_dir: Path = Path("prompts")
    knowledge_dir: Path = Path("data/knowledge")
    runs_dir: Path = Path("runs")
    machines_file: Path | None = None


class ModuleCheckSettings(_Strict):
    """Riconoscimento del tipo di ciclo dalla testata, per rifiutare il modulo sbagliato."""

    enabled: bool = True
    # Valori del campo PROGETTO che identificano un ciclo militare e uno civile.
    military_projects: list[str] = Field(default_factory=lambda: ["EJ200"])
    civil_projects: list[str] = Field(default_factory=lambda: ["GENX", "LEAP"])
    # Espressioni regolari che, in testata, identificano un ciclo DR. Vuoto = MOS e DR
    # non vengono distinti. Sull'unica stampa DR reale vista (16/11/2026) la testata non dice
    # "DR": lo distingue il numero di segnalazione difetti in NOTE (`Saa/nnnnn-...`), dove
    # un MOS porta il task del manuale. Da riconfermare su altri DR.
    dr_markers: list[str] = Field(
        default_factory=lambda: [
            r"\bDR\b",
            r"DEPARTURE\s+RECOMMENDATION",
            r"\bS\d{2}/\d{4,6}\b",
        ]
    )

    @field_validator("dr_markers")
    @classmethod
    def _valid_patterns(cls, value: list[str]) -> list[str]:
        for pattern in value:
            try:
                re.compile(pattern)
            except re.error as exc:
                raise ValueError(f"espressione regolare non valida '{pattern}': {exc}") from exc
        return value


class Settings(_Strict):
    """Tutte le impostazioni: modello (`agent`), percorsi (`paths`), riconoscimento del tipo di ciclo."""

    agent: AgentSettings = Field(default_factory=AgentSettings)
    paths: PathSettings = Field(default_factory=PathSettings)
    module_check: ModuleCheckSettings = Field(default_factory=ModuleCheckSettings)


class FileLimits(_Strict):
    """I limiti sul file caricato (dimensione, pagine, testo minimo, parole obbligatorie)."""

    require_pdf_header: bool = True
    max_bytes: int | None = Field(default=None, ge=1)
    max_pages: int | None = Field(default=None, ge=1)
    # Tetto delle pagine da trascrivere con il modello (scansioni): vale anche per i profili
    # senza `max_pages`, perché ogni pagina è un rendering e una chiamata a pagamento.
    max_transcribed_pages: int = Field(default=60, ge=1)
    min_chars: int = Field(default=100, ge=0)
    required_text: list[str] = Field(default_factory=list)
    # MG205: espressioni che da sole bastano al posto di `required_text`
    accepted_patterns: list[str] = Field(default_factory=list)
    # MG247: legge anche le celle delle tabelle dalle linee della pagina (i cartellini)
    read_cells: bool = False


class ProfileConfig(_Strict):
    """Un profilo dichiara limiti sul file, controlli attivi e regole di dominio."""

    name: str
    enabled: bool = True
    disabled_reason: str = ""
    file_limits: FileLimits = Field(default_factory=FileLimits)
    checks: list[CheckName]
    blocking_checks: list[CheckName] = Field(default_factory=list)
    requires_selectors: bool = False
    reference_mode: Literal["task", "document"] = "task"
    document_order: list[str] = Field(default_factory=list)
    verify_process_sheet: bool = True
    # Ciclo di lavaggio (EJ200, 15-12): la descrizione del ciclo ha una di queste parole.
    # Allora si controllano anche i cartellini contro gli RN (`checks/technical_sheet.py`).
    washing_words: list[str] = Field(default_factory=list)
    # MG257: in un lavaggio senza un DT che serve, la validazione si ferma e dice quali caricare
    stop_without_sheets: bool = False
    # MG206 (22-12): un numero, un limite, un materiale o un codice della descrizione che i
    # documenti non dicono dà un WARNING, non un OK con la nota (`checks/missing_details.py`)
    missing_details_warning: bool = False
    excluded_sheet_prefixes: list[str] = Field(default_factory=list)
    engine_families: list[str] = Field(default_factory=list)
    extraction_prompt: str = "extract_cycle.md"
    layout_extractor: Literal["none", "pvrm320"] = "none"


def _describe(error: ValidationError, origin: Path) -> str:
    lines = [f"Configurazione non valida in {origin}:"]
    for item in error.errors():
        field = ".".join(str(part) for part in item["loc"]) or "(radice)"
        lines.append(f"  - {field}: {item['msg']}")
    return "\n".join(lines)


def _read_yaml(path: Path) -> dict[str, Any]:
    try:
        loaded = yaml.safe_load(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise ConfigError(f"Impossibile leggere {path}: {exc}") from exc
    except yaml.YAMLError as exc:
        raise ConfigError(f"YAML non valido in {path}: {exc}") from exc
    if loaded is None:
        return {}
    if not isinstance(loaded, dict):
        raise ConfigError(f"{path} deve contenere una mappa chiave: valore.")
    return loaded


def load_settings(path: Path | None = None) -> Settings:
    """Carica le impostazioni. Senza file valgono i valori predefiniti."""
    if path is None:
        return Settings()
    if not path.is_file():
        raise ConfigError(f"File di configurazione non trovato: {path}")
    try:
        return Settings.model_validate(_read_yaml(path))
    except ValidationError as exc:
        raise ConfigError(_describe(exc, path)) from exc


def available_profiles(profiles_dir: Path) -> list[str]:
    """I nomi dei profili della cartella (mos, dr, ej200)."""
    return sorted(item.stem for item in profiles_dir.glob("*.yaml"))


def load_profile(name: str, profiles_dir: Path) -> ProfileConfig:
    """Un profilo (`config/profiles/<nome>.yaml`), con i controlli e le loro regole."""
    path = profiles_dir / f"{name}.yaml"
    if not path.is_file():
        known = ", ".join(available_profiles(profiles_dir)) or "nessuno"
        raise ConfigError(f"Profilo '{name}' non trovato in {profiles_dir}. Disponibili: {known}.")
    try:
        profile = ProfileConfig.model_validate(_read_yaml(path))
    except ValidationError as exc:
        raise ConfigError(_describe(exc, path)) from exc
    unknown = [check for check in profile.blocking_checks if check not in profile.checks]
    if unknown:
        names = ", ".join(unknown)
        raise ConfigError(f"{path}: blocking_checks cita controlli non attivi: {names}.")
    return profile
