"""Montaggio di produzione: dall'ambiente ai servizi, senza codice da scrivere in azienda.

Oltre alle variabili di `settings.py` servono solo queste:

| Variabile | Se manca | Cosa fa |
|---|---|---|
| `MACHINES_SOURCE` | dedotta | `diretta`, `data_api`, `file` o `nessuna` (sotto) |
| `MACHINES_FILE` | — | JSON delle macchine attive (lista di targhe o `{"active": [...]}`) |
| `REDSHIFT_DATABASE` | — | il database di Redshift (con `diretta` e `data_api`) |
| `REDSHIFT_SECRET_NAME` | `SECRET_NAME` | con `diretta`: il secret di Redshift della v1 |
| `REDSHIFT_HOST`, `REDSHIFT_PORT` | dal secret | con `diretta`: host e porta al posto di quelli del secret (sul PC quelli di DBeaver) |
| `REDSHIFT_SSL` | `si` | `no`: senza SSL, per un host che risponde «Server refuses SSL» (DBeaver sul PC; in QA il 12-12) |
| `REDSHIFT_WORKGROUP` | — | Redshift Serverless; oppure `REDSHIFT_CLUSTER_ID` per un cluster |
| `REDSHIFT_DB_USER`, `REDSHIFT_SECRET_ARN` | — | per un cluster: utente (credenziali IAM) o secret |
| `MACHINES_QUERY` | query standard | la query, prima colonna = targa |
| `REDSHIFT_TABLE` | — | senza `MACHINES_QUERY`: la tabella, con la query della v1 (sul PC da `data/pc.env`) |
| `MACHINES_TTL_S` | 900 | ogni quanti secondi si rilegge l'elenco da Redshift |
| `CYCLE_VALIDATION_CONFIG` | `config/settings.yaml` | il file delle impostazioni |
| `CV_BEDROCK_MODEL_ID` | dal file | il modello (al posto di `agent.model`) |
| `CV_BEDROCK_REGION` | dal file | la regione di Bedrock (al posto di `agent.aws_region`) |
| `CV_TRANSCRIBE_MODEL_ID` | dal file | il modello che trascrive (al posto di `agent.transcribe_model`) |
| `KNOWLEDGE_WORKDIR` | cartella temporanea | dove si scarica la conoscenza pubblicata |

Una sola sorgente delle macchine, obbligatoria: senza, ogni targa uscirebbe WARNING.

- `diretta`: come la v1. Connessione a Redshift con `redshift_connector` e host, porta, utente
  e password del secret (lo stesso `SECRET_NAME` della v1). Va bene dove gira la v1 (su AWS).
  Sul PC l'host del secret non si raggiunge: con `REDSHIFT_HOST` (e `REDSHIFT_PORT`) si usa
  quello di DBeaver, con le stesse credenziali del secret (MG60); quell'host non accetta SSL:
  `REDSHIFT_SSL=no`.
- `data_api`: Redshift Data API (HTTPS), con `REDSHIFT_WORKGROUP` o `REDSHIFT_CLUSTER_ID`.
- `file`: `MACHINES_FILE`.
- `nessuna`: solo per le prove in locale. Ogni targa esce WARNING «non verificabile».

In azienda queste variabili arrivano dal secret di ambiente (`CV_ENV_SECRET`): il Dockerfile
ha solo il nome del secret. Una variabile vuota lascia il valore del file. Il secret è quello
della v1, dove `BEDROCK_MODEL_ID` e `MODEL_ID` sono già usati dalla v1: per questo le chiavi
del modello della v2 cominciano con `CV_`.

Senza `MACHINES_SOURCE` vale `file` se c'è `MACHINES_FILE`, altrimenti `data_api` se c'è
`REDSHIFT_DATABASE`.
"""

import atexit
import json
import tempfile
import threading
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from chatbot_ai_sdk.logging import get_logger

from cycle_validation.agent.factory import make_agent_session
from cycle_validation.agent.prompt import OPERATION_PROMPT_FILE, load_prompt, prompt_version
from cycle_validation.agent.session import AgentSession
from cycle_validation.api.runner import PipelineRunner
from cycle_validation.api.services import ApiServices
from cycle_validation.api.settings import AppConfig
from cycle_validation.config import AgentSettings, Settings, load_profile, load_settings
from cycle_validation.errors import ConfigError, CycleValidationError
from cycle_validation.extract.factory import make_pdf_extractor
from cycle_validation.ingest.figures import BedrockFigureReader, FigureReader
from cycle_validation.ingest.originals import OriginalPdfs
from cycle_validation.ingest.transcribe import MANUAL_PROMPT, make_transcriber
from cycle_validation.kb.ej200 import Ej200Catalog, Ej200KnowledgeBase
from cycle_validation.kb.port import KnowledgeBase
from cycle_validation.kb.published import PublishedKnowledgeBase
from cycle_validation.kb.stores import WritableObjectStore
from cycle_validation.pipeline import Dependencies
from cycle_validation.services.machines import (
    MachineRegistry,
    UnavailableMachineRegistry,
    load_machine_registry,
)
from cycle_validation.services.redshift import (
    DEFAULT_QUERY,
    DEFAULT_TTL_S,
    data_api_registry,
    machines_query,
    redshift_machine_registry,
    secret_connection,
)

SessionFactory = Callable[[AgentSettings, Path | None], AgentSession]
SOURCES = ("diretta", "data_api", "file", "nessuna")
NO_MACHINES = (
    "Registro delle macchine attive non collegato (MACHINES_SOURCE=nessuna, solo per le prove "
    "in locale): stato non verificabile."
)


@dataclass(frozen=True)
class RedshiftTarget:
    """Dove leggere le macchine attive su Redshift (Data API) e ogni quanto rileggerle."""

    database: str
    workgroup: str | None = None
    cluster: str | None = None
    db_user: str | None = None
    secret_arn: str | None = None
    query: str = DEFAULT_QUERY
    ttl_s: float = DEFAULT_TTL_S

    def parameters(self) -> dict[str, str]:
        """I parametri di `execute_statement`, senza la query."""
        names = {
            "Database": self.database,
            "WorkgroupName": self.workgroup,
            "ClusterIdentifier": self.cluster,
            "DbUser": self.db_user,
            "SecretArn": self.secret_arn,
        }
        return {name: value for name, value in names.items() if value}


@dataclass(frozen=True)
class DirectRedshift:
    """Come la v1: connessione diretta con le credenziali del secret di Redshift."""

    database: str
    secret_name: str
    query: str = DEFAULT_QUERY
    ttl_s: float = DEFAULT_TTL_S
    host: str | None = None  # al posto di quello del secret (sul PC, MG60)
    port: int | None = None
    ssl: bool = True  # spento con REDSHIFT_SSL=no: l'host risponde «Server refuses SSL»


@dataclass(frozen=True)
class ProductionConfig:
    """La configurazione del servizio in azienda, dalle variabili d'ambiente."""

    settings_file: Path | None = Path("config/settings.yaml")
    knowledge_workdir: Path = Path(tempfile.gettempdir()) / "cycle-validation" / "knowledge"
    machines_file: Path | None = None
    redshift: RedshiftTarget | None = None
    direct: DirectRedshift | None = None
    no_machines: bool = False
    model: str | None = None  # CV_BEDROCK_MODEL_ID
    region: str | None = None  # CV_BEDROCK_REGION
    transcribe_model: str | None = None  # CV_TRANSCRIBE_MODEL_ID

    def apply(self, settings: Settings) -> Settings:
        """Le impostazioni del file con modello e regione dell'ambiente, se ci sono."""
        names = {
            "model": self.model,
            "aws_region": self.region,
            "transcribe_model": self.transcribe_model,
        }
        update = {name: value for name, value in names.items() if value}
        if not update:
            return settings
        return settings.model_copy(update={"agent": settings.agent.model_copy(update=update)})


def _text(environ: Mapping[str, str], name: str) -> str | None:
    """La variabile senza spazi; None se manca o è vuota."""
    return (environ.get(name) or "").strip() or None


def _ttl(environ: Mapping[str, str], problems: list[str]) -> float:
    raw_ttl = _text(environ, "MACHINES_TTL_S")
    if raw_ttl is None:
        return DEFAULT_TTL_S
    try:
        return float(raw_ttl)
    except ValueError:
        problems.append(f"MACHINES_TTL_S: atteso un numero di secondi, trovato {raw_ttl!r}.")
        return DEFAULT_TTL_S


def _redshift(environ: Mapping[str, str], problems: list[str]) -> RedshiftTarget | None:
    """La Data API di Redshift; None se non c'è il database. I dati che mancano vanno in
    `problems`."""
    database = _text(environ, "REDSHIFT_DATABASE")
    if database is None:
        return None
    workgroup = _text(environ, "REDSHIFT_WORKGROUP")
    cluster = _text(environ, "REDSHIFT_CLUSTER_ID")
    user = _text(environ, "REDSHIFT_DB_USER")
    secret = _text(environ, "REDSHIFT_SECRET_ARN")
    if (workgroup is None) == (cluster is None):
        problems.append(
            "REDSHIFT_WORKGROUP o REDSHIFT_CLUSTER_ID: serve uno dei due (Serverless o cluster)."
        )
    if cluster and not (user or secret):
        problems.append("REDSHIFT_CLUSTER_ID: serve anche REDSHIFT_DB_USER o REDSHIFT_SECRET_ARN.")
    return RedshiftTarget(
        database=database,
        workgroup=workgroup,
        cluster=cluster,
        db_user=user,
        secret_arn=secret,
        query=_query(environ, problems),
        ttl_s=_ttl(environ, problems),
    )


def _direct(environ: Mapping[str, str], problems: list[str]) -> DirectRedshift | None:
    """La connessione diretta a Redshift, come la v1; quello che manca o è sbagliato va in
    `problems`."""
    database = _text(environ, "REDSHIFT_DATABASE")
    secret = _text(environ, "REDSHIFT_SECRET_NAME") or _text(environ, "SECRET_NAME")
    if database is None:
        problems.append("MACHINES_SOURCE=diretta: serve REDSHIFT_DATABASE.")
    if secret is None:
        problems.append(
            "MACHINES_SOURCE=diretta: serve il secret di Redshift (REDSHIFT_SECRET_NAME, oppure "
            "SECRET_NAME come nella v1)."
        )
    raw_port = _text(environ, "REDSHIFT_PORT")
    if raw_port is not None and not raw_port.isdigit():
        problems.append(f"REDSHIFT_PORT: atteso un numero di porta, trovato {raw_port!r}.")
    raw_ssl = (_text(environ, "REDSHIFT_SSL") or "si").lower()
    if raw_ssl not in {"si", "sì", "no"}:
        problems.append(f"REDSHIFT_SSL: atteso si o no, trovato {raw_ssl!r}.")
    # 12-12: in QA anche l'host del secret risponde «Server refuses SSL», come quello di
    # DBeaver sul PC: REDSHIFT_SSL=no vale per tutti e due (all'avvio il log lo dice)
    host = _text(environ, "REDSHIFT_HOST")
    if database is None or secret is None:
        return None
    return DirectRedshift(
        database=database,
        secret_name=secret,
        query=_query(environ, problems),
        ttl_s=_ttl(environ, problems),
        host=host,
        port=int(raw_port) if raw_port and raw_port.isdigit() else None,
        ssl=raw_ssl != "no",
    )


def _query(environ: Mapping[str, str], problems: list[str]) -> str:
    """La query delle macchine: `MACHINES_QUERY`, se no quella della v1 sulla tabella di
    `REDSHIFT_TABLE` (sul PC sta in `data/pc.env`), se no quella standard. Un nome di tabella non
    valido va nell'elenco dei problemi della configurazione."""
    if query := _text(environ, "MACHINES_QUERY"):
        return query
    if table := _text(environ, "REDSHIFT_TABLE"):
        try:
            return machines_query(table.replace('"', ""))
        except CycleValidationError:
            problems.append("REDSHIFT_TABLE: nome della tabella non valido (schema.tabella).")
    return DEFAULT_QUERY


def _source(environ: Mapping[str, str], problems: list[str]) -> str | None:
    given = _text(environ, "MACHINES_SOURCE")
    if given is None:
        if _text(environ, "MACHINES_FILE"):
            return "file"
        return "data_api" if _text(environ, "REDSHIFT_DATABASE") else None
    source = given.casefold()
    if source not in SOURCES:
        problems.append(f"MACHINES_SOURCE: usa {', '.join(SOURCES)}; trovato {given!r}.")
        return None
    return source


def load_production_config(environ: Mapping[str, str]) -> ProductionConfig:
    """Come `load_app_config`: tutti i problemi insieme, con il nome della variabile."""
    problems: list[str] = []
    source = _source(environ, problems)
    machines_file = _text(environ, "MACHINES_FILE")
    redshift = _redshift(environ, problems) if source == "data_api" else None
    direct = _direct(environ, problems) if source == "diretta" else None
    if source is None and not problems:
        problems.append(
            "Macchine attive: imposta MACHINES_SOURCE (diretta come la v1), oppure MACHINES_FILE "
            "o REDSHIFT_DATABASE con REDSHIFT_WORKGROUP o REDSHIFT_CLUSTER_ID."
        )
    database = _text(environ, "REDSHIFT_DATABASE")
    if source and ((machines_file and source != "file") or (database and source == "file")):
        problems.append(
            f"MACHINES_SOURCE={source} ma c'è anche "
            f"{'MACHINES_FILE' if source != 'file' else 'REDSHIFT_DATABASE'}: "
            "una sola sorgente delle macchine."
        )
    if source == "file" and not machines_file:
        problems.append("MACHINES_SOURCE=file: serve MACHINES_FILE.")
    if problems:
        raise ConfigError(
            "Configurazione di produzione non valida:\n  - " + "\n  - ".join(problems)
        )
    default = ProductionConfig()
    settings_file = _text(environ, "CYCLE_VALIDATION_CONFIG")
    workdir = _text(environ, "KNOWLEDGE_WORKDIR")
    return ProductionConfig(
        settings_file=Path(settings_file) if settings_file else default.settings_file,
        knowledge_workdir=Path(workdir) if workdir else default.knowledge_workdir,
        machines_file=Path(machines_file) if machines_file else None,
        redshift=redshift,
        direct=direct,
        no_machines=source == "nessuna",
        model=_text(environ, "CV_BEDROCK_MODEL_ID"),
        region=_text(environ, "CV_BEDROCK_REGION"),
        transcribe_model=_text(environ, "CV_TRANSCRIBE_MODEL_ID"),
    )


def _profile_dependencies(
    name: str,
    settings: Settings,
    kb: KnowledgeBase,
    machines: MachineRegistry,
    session: AgentSession,
    figures: FigureReader | None = None,
) -> Dependencies:
    """Tutto quello che serve alle validazioni di un profilo: prompt, estrattore, trascrizione."""
    profile = load_profile(name, settings.paths.profiles_dir)
    system_prompt = load_prompt(settings.paths.prompts_dir, OPERATION_PROMPT_FILE)
    extractor, extraction_prompt = make_pdf_extractor(
        profile, settings.agent, session, settings.paths.prompts_dir
    )
    return Dependencies(
        settings=settings,
        profile=profile,
        kb=kb,
        machines=machines,
        extractor=extractor,
        session=session,
        system_prompt=system_prompt,
        prompt_version=prompt_version(system_prompt, extraction_prompt),
        transcriber=make_transcriber(settings.agent),
        figures=figures,
        manual_transcriber=make_transcriber(settings.agent, MANUAL_PROMPT),
    )


logger = get_logger(__name__)


def settings_summary(settings: Settings, ej200: bool) -> str:
    """Le impostazioni che contano per seguire il servizio, per il log dell'avvio: mai account,
    ARN, host o valori del secret."""
    agent = settings.agent
    model = "profilo di inferenza (ARN)" if agent.model.startswith("arn:") else agent.model
    return (
        f"modello {model}, sessioni insieme {agent.concurrency}, tempo per sessione "
        f"{agent.session_timeout_s or '-'} s, per ciclo {agent.validation_timeout_s or '-'} s, "
        f"nuovi tentativi {agent.retries}, EJ200 {'acceso' if ej200 else 'spento'}"
    )


def machines_source(production: ProductionConfig) -> str:
    """Da dove si leggono le macchine attive, per il log dell'avvio: mai host, utente né nomi
    dei secret, così la riga si può fotografare."""
    if production.no_machines:
        return "nessuna (ogni targa WARNING)"
    if production.direct is not None:
        where = "host dato a parte" if production.direct.host else "host del secret"
        ssl = "" if production.direct.ssl else ", senza SSL"
        return f"Redshift diretto (secret della v1, {where}{ssl})"
    if production.redshift is not None:
        kind = "Serverless" if production.redshift.workgroup else "cluster"
        return f"Redshift Data API ({kind})"
    return "file" if production.machines_file else "nessun file"


def _machines(
    production: ProductionConfig,
    redshift_data: Any | None,
    secrets: Any | None,
    redshift_driver: Any | None,
) -> MachineRegistry:
    """La sorgente delle macchine attive scelta da `MACHINES_SOURCE`: nessuna, Redshift diretto,
    Data API o file."""
    logger.info("Macchine attive da: %s", machines_source(production))
    if production.no_machines:
        return UnavailableMachineRegistry(NO_MACHINES, disabled=True)
    if production.direct is not None:
        if secrets is None or redshift_driver is None:
            raise ConfigError(
                "MACHINES_SOURCE=diretta ma manca il client secretsmanager o redshift_connector."
            )
        direct = production.direct

        def read_secret() -> dict[str, Any]:
            loaded = json.loads(
                secrets.get_secret_value(SecretId=direct.secret_name)["SecretString"]
            )
            return loaded if isinstance(loaded, dict) else {}

        return redshift_machine_registry(
            secret_connection(
                read_secret,
                redshift_driver,
                direct.database,
                host=direct.host,
                port=direct.port,
                ssl=direct.ssl,
            ),
            direct.query,
            ttl_s=direct.ttl_s,
        )
    if production.redshift is not None:
        if redshift_data is None:
            raise ConfigError("REDSHIFT_DATABASE impostata ma nessun client redshift-data.")
        target = production.redshift
        return data_api_registry(
            redshift_data, target.parameters(), target.query, ttl_s=target.ttl_s
        )
    return load_machine_registry(production.machines_file)


def assemble_services(
    config: AppConfig,
    production: ProductionConfig,
    *,
    store: WritableObjectStore,
    redshift_data: Any | None = None,
    secrets: Any | None = None,
    redshift_driver: Any | None = None,
    session_factory: SessionFactory = make_agent_session,
) -> ApiServices:
    """I servizi con client già costruiti: qui nessun accesso alla rete. La conoscenza si
    scarica nel `warmup`, all'avvio: un file pubblicato non valido ferma lì il servizio (per
    EJ200 spegne solo EJ200, MG44)."""
    if config.civil_knowledge_pointer is None:
        raise ConfigError(
            "CIVIL_KNOWLEDGE_POINTER vuota: il servizio legge la conoscenza pubblicata da "
            "knowledge-index (current.json)."
        )
    settings = production.apply(load_settings(production.settings_file))
    logger.info("Configurazione: %s", settings_summary(settings, config.ej200_enabled))
    session = session_factory(settings.agent, settings.paths.runs_dir / "transcripts")
    machines = _machines(production, redshift_data, secrets, redshift_driver)
    civil = PublishedKnowledgeBase(
        store, config.civil_knowledge_pointer, production.knowledge_workdir / "civil"
    )
    knowledge: dict[str, KnowledgeBase] = {"mos": civil, "dr": civil}
    sessions: dict[str, AgentSession] = {}
    after_last: dict[str, Callable[[], None]] = {}
    figures: dict[str, FigureReader] = {}
    if config.ej200_enabled:
        catalog = (
            Ej200Catalog(store, pointer_key=config.ej200_knowledge_pointer)
            if config.ej200_knowledge_pointer
            else Ej200Catalog(store, key=config.ej200_catalog_key)
        )
        ej200 = Ej200KnowledgeBase(
            "ej200",
            catalog,
            production.knowledge_workdir / "ej200",
            store,
            tags=civil.machine_tags,
            originals=OriginalPdfs(store, config.ej200_originals),
        )
        if config.ej200_originals:  # MG217
            figures["ej200"] = FigureReader(ej200.page_views, BedrockFigureReader(settings.agent))
        knowledge["ej200"] = ej200
        # MG88, come `prova-ej200`: i testi EJ200 stanno su disco solo durante le validazioni
        # (si cancellano dopo l'ultima in corso, all'avvio se rimasti da un arresto forzato e
        # all'uscita) e le sessioni EJ200 non scrivono mai i transcript.
        ej200.forget()
        atexit.register(ej200.forget)
        after_last["ej200"] = ej200.forget
        sessions["ej200"] = session_factory(settings.agent, None)
    built: dict[str, Dependencies] = {}
    lock = threading.Lock()

    def deps_for(profile: str) -> Dependencies:
        if profile not in knowledge:
            raise ConfigError(f"Profilo '{profile}' non attivo in questo servizio.")
        with lock:
            if profile not in built:
                built[profile] = _profile_dependencies(
                    profile,
                    settings,
                    knowledge[profile],
                    machines,
                    sessions.get(profile, session),
                    figures.get(profile),
                )
            return built[profile]

    runner = PipelineRunner(deps_for, after_last=after_last)
    return ApiServices(
        config=config,
        store=store,
        runner=runner,
        warmup=lambda: runner.preload(list(knowledge), optional=("ej200",)),
    )
