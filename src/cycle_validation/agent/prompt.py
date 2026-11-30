"""Prompt e schema dell'output per il giudizio su un'operazione."""

import hashlib
import json
import re
from collections.abc import Sequence
from enum import StrEnum
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from cycle_validation.config import AgentSettings
from cycle_validation.domain.cycle import Cycle, Operation
from cycle_validation.errors import ConfigError
from cycle_validation.kb.documents import numbered_lines
from cycle_validation.kb.port import TaskLocation
from cycle_validation.verdict.citations import Citation

OPERATION_PROMPT_FILE = "operation_check.md"


class Judgement(StrEnum):
    COERENTE = "coerente"
    CONTRADDETTO = "contraddetto"
    NON_VERIFICABILE = "non_verificabile"
    # solo con `agent.out_of_scope` (I16): il testo non tratta il tipo di operazione
    FUORI_TEMA = "fuori_tema"


# Il modello a volte scrive dentro `rationale` il resto della chiamata allo strumento
# («</rationale> <parameter name="citations">[...]»): il testo si taglia lì e le citazioni
# scritte così si recuperano. Un percorso intero (con la cartella dell'utente) diventa il solo
# nome del file: la spiegazione va al frontend.
_LEAKED_MARKUP = re.compile(r"</?\s*(?:rationale|parameter|invoke|function_calls)\b", re.IGNORECASE)
_LEAKED_CITATIONS = re.compile(r'<parameter\s+name="citations"\s*>\s*(\[.*\])', re.DOTALL)
_FULL_PATH = re.compile(
    r"(?:[A-Za-z]:[\\/]|/(?:tmp|home|root|var|opt|app|Users)/)"
    r"(?:[^\s\"'<>|\\/]+[\\/])*(?P<name>[^\s\"'<>|\\/]+)"
)


def clean_rationale(text: str) -> str:
    """La spiegazione del modello senza pezzi della chiamata allo strumento né percorsi interi."""
    cut = _LEAKED_MARKUP.search(text)
    if cut is not None:
        text = text[: cut.start()]
    text = _FULL_PATH.sub(lambda match: match.group("name"), text).strip()
    return text or "Nessuna spiegazione."


def _leaked_citations(text: str) -> list[Any]:
    found = _LEAKED_CITATIONS.search(text)
    if found is None:
        return []
    raw = found.group(1)
    for end in range(len(raw), 0, -1):  # fino all'ultima «]» che chiude un JSON valido
        if raw[end - 1] != "]":
            continue
        try:
            value = json.loads(raw[:end])
        except json.JSONDecodeError:
            continue
        return [item for item in value if isinstance(item, dict)] if isinstance(value, list) else []
    return []


class OperationJudgement(BaseModel):
    model_config = ConfigDict(extra="ignore")

    judgement: Judgement
    rationale: str = Field(min_length=1)
    citations: list[Citation] = Field(default_factory=list)
    # MG101 (`agent.shop_details`): i dettagli della descrizione che il testo non nomina
    unchecked: str = ""

    @model_validator(mode="before")
    @classmethod
    def _recover_citations(cls, data: Any) -> Any:
        if (
            isinstance(data, dict)
            and isinstance(data.get("rationale"), str)
            and not data.get("citations")
        ):
            leaked = _leaked_citations(data["rationale"])
            if leaked:
                data = {**data, "citations": leaked}
        return data

    @field_validator("rationale")
    @classmethod
    def _clean(cls, value: str) -> str:
        return clean_rationale(value)


def judgement_schema(out_of_scope: bool = False, shop_details: bool = False) -> dict[str, Any]:
    """Schema JSON dell'output: chiuso, senza campi opzionali, adatto all'output strutturato.
    `fuori_tema` si può rispondere solo con `out_of_scope` (`agent.out_of_scope`, I16);
    `unchecked` c'è solo con `shop_details` (MG101)."""
    allowed = [item.value for item in Judgement if out_of_scope or item is not Judgement.FUORI_TEMA]
    extra: dict[str, Any] = {"unchecked": {"type": "string"}} if shop_details else {}
    return {
        "type": "object",
        "additionalProperties": False,
        "required": ["judgement", "rationale", "citations", *extra],
        "properties": {
            "judgement": {"type": "string", "enum": allowed},
            "rationale": {"type": "string"},
            **extra,
            "citations": {
                "type": "array",
                "items": {
                    "type": "object",
                    "additionalProperties": False,
                    "required": ["file", "line", "quote"],
                    "properties": {
                        "file": {"type": "string"},
                        "line": {"type": "integer"},
                        "quote": {"type": "string"},
                    },
                },
            },
        },
    }


class LanguagesVerdict(StrEnum):
    UGUALI = "uguali"
    DIVERSE = "diverse"


class LanguagesJudgement(BaseModel):
    """Le due lingue della descrizione dicono la stessa cosa? (`agent.compare_languages`)"""

    model_config = ConfigDict(extra="ignore")

    languages: LanguagesVerdict
    rationale: str = Field(min_length=1)

    @field_validator("rationale")
    @classmethod
    def _clean(cls, value: str) -> str:
        return clean_rationale(value)

    italian_quote: str = ""
    english_quote: str = ""
    # solo nella versione stretta (`agent.compare_languages_strict`)
    kind: str = ""


# Tipi di differenza della versione stretta: solo questi possono diventare ERRATO.
STRICT_KINDS = ("negazione", "limite", "nessuna")


def languages_schema(strict: bool = False) -> dict[str, Any]:
    """Schema JSON del confronto tra le due lingue: chiuso, come `judgement_schema`. Nella
    versione stretta anche il tipo della differenza."""
    schema: dict[str, Any] = {
        "type": "object",
        "additionalProperties": False,
        "required": ["languages", "rationale", "italian_quote", "english_quote"],
        "properties": {
            "languages": {"type": "string", "enum": [item.value for item in LanguagesVerdict]},
            "rationale": {"type": "string"},
            "italian_quote": {"type": "string"},
            "english_quote": {"type": "string"},
        },
    }
    if strict:
        schema["required"].append("kind")
        schema["properties"]["kind"] = {"type": "string", "enum": list(STRICT_KINDS)}
    return schema


LANGUAGES_SYSTEM_PROMPT = (
    "Controlli i cicli di lavorazione per la riparazione di motori aeronautici. La descrizione "
    "di un'operazione è scritta in italiano e in inglese, e le due lingue devono dare "
    "all'operatore le stesse istruzioni. Confronti solo le due lingue tra loro: non hai il "
    "manuale e non ti serve. Rispondi solo con l'output strutturato richiesto."
)


def build_strict_languages_prompt(italian: str, english: str) -> str:
    """La domanda della versione stretta (variante `lingue_stretta`, 27-11): solo negazioni e
    limiti al contrario. Le parole copiate devono contenere la negazione o i due limiti: il
    codice li ritrova lì (`checks/languages.strict_difference`)."""
    return (
        f"## Descrizione in italiano\n\n{italian.strip()}\n\n"
        f"## Descrizione in inglese\n\n{english.strip()}\n\n"
        "## Domanda\n\n"
        "Una delle due lingue dice all'operatore il **contrario** dell'altra? Cerca solo due "
        "cose:\n"
        "- `negazione`: una negazione o un divieto che c'è in una lingua sola («non», «mai», "
        "«vietato», «not», «never», «do not»), che cambia quello che l'operatore deve fare;\n"
        "- `limite`: un limite al contrario (minimo in una lingua e massimo nell'altra, "
        "«almeno» e «al massimo», «superiore a» e «not to exceed», sopra e sotto).\n\n"
        "Tutto il resto **non** è una differenza da segnalare: traduzioni libere, titoli e "
        "nomi delle operazioni detti in modo diverso, una lingua più dettagliata dell'altra, "
        "frasi o note in una lingua sola, sinonimi, un nome generico e uno specifico dello "
        "stesso materiale o attrezzo, codici scritti con o senza lettere davanti, numeri e "
        "unità di misura (li controlla già il programma). Nel dubbio rispondi `uguali` e "
        "`nessuna`.\n\n"
        "Se rispondi `diverse`, scrivi in `kind` il tipo (`negazione` o `limite`) e copia in "
        "`italian_quote` e in `english_quote` le poche parole delle due lingue che non "
        "coincidono, identiche al testo qui sopra e **con** la parola della negazione o del "
        "limite. Scrivi in `rationale` che cosa cambia per l'operatore. Se rispondi `uguali`, "
        "`kind` è `nessuna` e le due citazioni restano vuote."
    )


def languages_batch_schema(strict: bool = False) -> dict[str, Any]:
    """MG55: più operazioni in una sessione. Un elemento per operazione, con il suo numero."""
    item = languages_schema(strict)
    item = {
        **item,
        "required": ["operation", *item["required"]],
        "properties": {"operation": {"type": "string"}, **item["properties"]},
    }
    return {
        "type": "object",
        "additionalProperties": False,
        "required": ["operations"],
        "properties": {"operations": {"type": "array", "items": item}},
    }


def build_batch_languages_prompt(
    items: Sequence[tuple[str, str, str]], strict: bool = False
) -> str:
    """MG55: la stessa domanda del confronto tra le lingue, per più operazioni (`items`:
    numero, italiano, inglese). Ogni operazione si giudica da sola."""
    build = build_strict_languages_prompt if strict else build_languages_prompt
    question = build("", "").split("## Domanda\n\n", 1)[1]
    parts = []
    for number, italian, english in items:
        parts.append(
            f"# Operazione {number}\n\n"
            f"## Descrizione in italiano\n\n{italian.strip()}\n\n"
            f"## Descrizione in inglese\n\n{english.strip()}"
        )
    return (
        "\n\n".join(parts)
        + "\n\n# Domanda, per ogni operazione\n\n"
        + question
        + "\n\nGiudica ogni operazione da sola, confrontando solo le sue due lingue: non "
        "mescolare testi di operazioni diverse. Rispondi con un elemento di `operations` per "
        "ogni operazione qui sopra, con `operation` uguale al suo numero e le citazioni prese "
        "solo dalla sua descrizione."
    )


def build_languages_prompt(italian: str, english: str) -> str:
    """La domanda del confronto tra le due lingue (variante `lingue_tra_loro`, 26-11 sera)."""
    return (
        f"## Descrizione in italiano\n\n{italian.strip()}\n\n"
        f"## Descrizione in inglese\n\n{english.strip()}\n\n"
        "## Domanda\n\n"
        "Le due lingue danno all'operatore le stesse istruzioni tecniche? Rispondi `diverse` "
        "solo se una lingua chiede qualcosa di diverso dall'altra, per esempio:\n"
        "- una negazione o un divieto che c'è in una lingua sola («non», «not», «do not», "
        "«never»);\n"
        "- un limite al contrario (minimo e massimo, almeno e al massimo, sopra e sotto);\n"
        "- un materiale, un prodotto, un pezzo, una zona, un attrezzo o una lavorazione "
        "diversi;\n"
        "- un valore, una classe, una quantità o un codice diversi.\n\n"
        "Non sono differenze: una traduzione libera, un ordine diverso delle parole, "
        "abbreviazioni e sinonimi, unità di misura convertite, un riferimento (per esempio "
        "«vedi op. 25») o una nota scritti in una lingua sola, refusi che non cambiano il "
        "senso. Nel dubbio rispondi `uguali`.\n\n"
        "Se rispondi `diverse`, copia in `italian_quote` e in `english_quote` le poche parole "
        "delle due lingue che non coincidono, identiche al testo qui sopra, e scrivi in "
        "`rationale` che cosa cambia. Se rispondi `uguali`, lascia vuote le due citazioni."
    )


def load_prompt(prompts_dir: Path, name: str) -> str:
    path = prompts_dir / name
    try:
        return path.read_text(encoding="utf-8").strip()
    except OSError as exc:
        raise ConfigError(f"Prompt non trovato: {path} ({exc})") from exc


def prompt_version(*texts: str) -> str:
    """Impronta dei prompt usati: entra nel report e rende confrontabili i run."""
    digest = hashlib.sha256("\n---\n".join(texts).encode("utf-8"))
    return digest.hexdigest()[:12]


LANGUAGES_NOTE = (
    "La descrizione è la stessa operazione scritta in due lingue. Confronta con il testo di "
    "riferimento **ognuna delle due parti, separatamente**: se anche una sola delle due dice "
    "qualcosa di incompatibile con il testo (un valore diverso, una negazione aggiunta o tolta, "
    "una parola che cambia la lavorazione o il materiale), il giudizio è `contraddetto`: nella "
    "spiegazione scrivi quale lingua e che cosa cambia, e cita la frase del testo che lo "
    "dimostra. Una traduzione con parole diverse ma con lo stesso contenuto tecnico non è una "
    "contraddizione."
)


ITEMS_NOTE = (
    "Prima di giudicare, scomponi la descrizione nei suoi elementi tecnici: la lavorazione, "
    "ogni valore con la sua unità, ogni limite (minimo, massimo, almeno, al massimo), ogni "
    "divieto o negazione, i materiali e gli attrezzi. Per **ognuno** cerca nel testo di "
    "riferimento che cosa dice. Se anche un solo elemento è incompatibile con il testo (un "
    "valore diverso, un limite invertito, un divieto diventato un permesso o il contrario, un "
    "materiale diverso), il giudizio è `contraddetto`: nella spiegazione scrivi quale elemento "
    "e cita la frase che lo dimostra. Un elemento che il testo non nomina non è una "
    "contraddizione."
)


GENERAL_DEFINITIONS_NOTE = (
    "Attenzione alle **definizioni generali** del testo di riferimento, cioè le regole scritte "
    "per tutti i casi (per esempio che cosa si intende per indicazione lineare, o un rapporto "
    "tra lunghezza e larghezza). Un manuale di pratiche standard vale solo dove non ci sono "
    "limiti specifici: il ciclo può prendere i suoi criteri dal manuale d'ispezione del motore o "
    "da una D.R., che valgono di più. Se l'unica differenza tra la descrizione e il testo è un "
    "criterio diverso da una definizione generale, rispondi `non_verificabile` e scrivi nella "
    "spiegazione quale definizione è diversa. Resta `contraddetto` se il testo dà un limite "
    "specifico per questa operazione o per questo pezzo, e se una delle due lingue dice "
    "qualcosa di diverso dall'altra (una negazione, un valore, un materiale)."
)


DR_PROCEDURE_NOTE = (
    "Il ciclo è una **D.R.** (deroga): tra i testi di riferimento c'è la procedura della D.R. "
    "per questo pezzo, che vale più del manuale. Se il manuale vieta, limita o manda a "
    "sostituire qualcosa che la procedura della D.R. autorizza o descrive in altro modo, vale "
    "la procedura della D.R.: non è una contraddizione. Resta `contraddetto` se la descrizione "
    "contraddice la procedura della D.R., o il manuale dove la D.R. non dice niente."
)


INSPECTION_NOTE = (
    "Tra i testi di riferimento c'è la **sezione d'ispezione del manuale del motore** (titolo "
    "con INSPECTION). Per i criteri d'ispezione (che cosa è un'indicazione, i limiti, i "
    "rapporti tra lunghezza e larghezza, le zone) vale questa: le definizioni generali di un "
    "manuale di pratiche standard valgono solo dove il manuale del motore non dice niente. "
    "Resta `contraddetto` se la descrizione contraddice la sezione d'ispezione, o se una delle "
    "due lingue dice qualcosa di diverso dall'altra."
)


BOUNDARY_NOTE = (
    "Un limite scritto con «almeno N» (at least N) in un punto e con «più di N» (more than N) "
    "in un altro, cioè una differenza **solo sul caso uguale a N**, non è una contraddizione: "
    "giudica gli altri elementi come se dicessero la stessa cosa. Resta `contraddetto` se il "
    "numero è diverso o se il limite è al contrario (almeno contro al massimo, più di contro "
    "meno di)."
)


OUT_OF_SCOPE_NOTE = (
    "Se il testo di riferimento **non tratta affatto il tipo di operazione** descritto (per "
    "esempio la descrizione è una presa in carico, una movimentazione, un versamento, una "
    "preservazione o la compilazione di documenti, e il testo parla di una lavorazione o di "
    "un'ispezione), rispondi `fuori_tema`: non c'è niente da confrontare. Nella spiegazione "
    "scrivi di che cosa parla il testo. Usa invece `non_verificabile` se il testo parla della "
    "stessa lavorazione o della stessa ispezione ma non basta per decidere un elemento. Mai "
    "`fuori_tema` se il testo dice qualcosa di incompatibile con la descrizione."
)


SHOP_DETAILS_NOTE = (
    "Le descrizioni dei cicli hanno spesso **dettagli dell'officina** che il manuale non "
    "nomina: provini e loro P/N, moduli e checklist, zone da proteggere, prove di collaudo, "
    "movimentazione del pezzo. Questi dettagli da soli non bastano per `non_verificabile`. Se il "
    "testo di riferimento sostiene la lavorazione principale (che cosa si fa, su quale parte, "
    "con quale materiale), rispondi `coerente`, cita la frase che lo dimostra e scrivi in "
    "`unchecked`, in al massimo 15 parole, i dettagli che il testo non nomina. Resta "
    "`non_verificabile` se il testo non sostiene la lavorazione principale, o se un valore, un "
    "limite o un divieto della descrizione non è nel testo. Resta `contraddetto` se un elemento "
    "è incompatibile con il testo. Se non manca niente, `unchecked` è una stringa vuota."
)

# MG102 (`agent.shop_values`, insieme a `shop_details`): anche i valori che il testo non ha
SHOP_VALUES_NOTE = (
    "Le descrizioni dei cicli hanno spesso **dettagli dell'officina** che il manuale non "
    "nomina: provini e loro P/N, moduli e checklist, zone da proteggere, prove di collaudo, "
    "movimentazione del pezzo, e anche valori, limiti o divieti che il testo non scrive (per "
    "esempio un raggio o una quota). Questi da soli non bastano per `non_verificabile`. Se il "
    "testo di riferimento sostiene la lavorazione principale (che cosa si fa, su quale parte, "
    "con quale materiale), rispondi `coerente`, cita la frase che lo dimostra e scrivi in "
    "`unchecked`, in al massimo 15 parole, che cosa il testo non nomina, con i valori della "
    "descrizione (per esempio «raggio massimo 0,5 mm»). Resta `non_verificabile` se il testo "
    "non sostiene la lavorazione principale. Resta `contraddetto` se il testo dà un valore, un "
    "limite o un divieto diverso, o se un elemento è incompatibile con il testo. Se non manca "
    "niente, `unchecked` è una stringa vuota."
)


def _header(
    cycle: Cycle,
    operation: Operation,
    facts: Sequence[str],
    missing_tasks: Sequence[str],
    languages: tuple[str, str] | None = None,
    itemized: bool = False,
    general_definitions: bool = False,
    dr_procedure: bool = False,
    inspection: bool = False,
    out_of_scope: bool = False,
    boundary: bool = False,
    shop_details: bool = False,
    shop_values: bool = False,
) -> list[str]:
    lines = [
        f"Operazione {operation.operation_number}",
        f"Descrizione nel ciclo: {operation.operation_description}",
    ]
    if languages is not None:
        italian, english = languages
        lines += [f"Parte in italiano: {italian}", f"Parte in inglese: {english}", LANGUAGES_NOTE]
    if itemized:
        lines.append(ITEMS_NOTE)
    if general_definitions:
        lines.append(GENERAL_DEFINITIONS_NOTE)
    if dr_procedure:
        lines.append(DR_PROCEDURE_NOTE)
    if inspection:
        lines.append(INSPECTION_NOTE)
    if out_of_scope:
        lines.append(OUT_OF_SCOPE_NOTE)
    if boundary:
        lines.append(BOUNDARY_NOTE)
    if shop_details:
        lines.append(SHOP_VALUES_NOTE if shop_values else SHOP_DETAILS_NOTE)
    if operation.task_codes:
        lines.append(f"Task code citati: {', '.join(operation.task_codes)}")
    if missing_tasks:
        lines.append(
            f"I task code citati ({', '.join(missing_tasks)}) non sono nel manuale. Il testo di "
            "riferimento qui sotto è quello dei task delle fonti del ciclo: giudica la "
            "descrizione su questo testo, la differenza di codice è già segnalata a parte."
        )
    if cycle.engine_model:
        lines.append(f"Motore: {cycle.engine_model}")
    if facts:
        lines.append("Fatti già verificati dal codice (non vanno cercati):")
        lines.extend(f"- {fact}" for fact in facts)
    return lines


SECOND_SEARCH_NOTE = (
    "Una prima verifica, solo sul testo del task citato dall'operazione, non ha trovato il "
    "passo che parla di questa operazione. Qui hai **tutti i documenti citati dal ciclo**: "
    "cerca con Grep le parole chiave della descrizione (la lavorazione, i valori con la loro "
    "unità, i materiali, gli attrezzi; in inglese, se il documento è in inglese) e giudica sul "
    "passo che trovi. Se nemmeno così trovi un passo che ne parli, rispondi `non_verificabile`."
)


def _where(location: TaskLocation) -> str:
    label = f"task {location.task}" if location.task else "documento intero"
    return f"{location.document.path} ({label}, righe {location.line_start}-{location.line_end})"


def reference_lines(locations: Sequence[TaskLocation]) -> list[str]:
    """Il testo di riferimento delle sessioni senza tool, con i numeri di riga."""
    lines = ["Testo di riferimento, con il numero di riga di ciascun file:"]
    for location in locations:
        lines.append("")
        lines.append(f"File: {_where(location)}")
        lines.extend(numbered_lines(location.document.path, location.line_start, location.line_end))
    return lines


def build_operation_prompt(
    cycle: Cycle,
    operation: Operation,
    facts: Sequence[str],
    locations: Sequence[TaskLocation],
    *,
    inline: bool,
    settings: AgentSettings,
    missing_tasks: Sequence[str] = (),
    languages: tuple[str, str] | None = None,
    second_search: bool = False,
    dr_procedure: bool = False,
    inspection: bool = False,
    reference_apart: bool = False,
) -> str:
    """`reference_apart` (MG59, `AgentSettings.shared_reference_first`): con `inline`, il testo
    di riferimento non è nel prompt ma va mandato prima, a parte (`reference_lines`).
    `languages`: le due parti della descrizione, se vanno giudicate separatamente
    (`AgentSettings.separate_languages`). `second_search`: è la seconda ricerca, nei documenti
    interi, dopo un primo giudizio «non verificabile» (`AgentSettings.search_when_unverifiable`).
    `dr_procedure`: tra i testi c'è la procedura della D.R. insieme ai task
    (`AgentSettings.dr_procedure_always`). `inspection`: tra i testi c'è la sezione d'ispezione
    del manuale del motore (`AgentSettings.inspection_source`)."""
    lines = _header(
        cycle,
        operation,
        facts,
        missing_tasks,
        languages,
        itemized=settings.itemized_check,
        general_definitions=settings.general_definitions_note,
        dr_procedure=dr_procedure,
        inspection=inspection,
        out_of_scope=settings.out_of_scope,
        boundary=settings.boundary_limits_note,
        shop_details=settings.shop_details,
        shop_values=settings.shop_values,
    )
    if second_search:
        lines.append(SECOND_SEARCH_NOTE)
    lines.append("")
    if inline and reference_apart:
        lines.append(
            "Il testo di riferimento, con il numero di riga di ciascun file, è nel blocco prima "
            "di queste istruzioni. Non hai tool: giudica su quel testo."
        )
    elif inline:
        lines.extend(reference_lines(locations))
        lines.append("")
        lines.append("Non hai tool: giudica sul testo qui sopra.")
    else:
        lines.append("Documenti di riferimento, da consultare con Grep e Read:")
        lines.extend(f"- {_where(location)}" for location in locations)
        lines.append("")
        lines.append(
            "Cerca con Grep (path = file), poi leggi con Read solo il paragrafo: "
            f"offset = riga del match - {settings.read_before}, limit = {settings.read_window}."
        )
    lines.append("Nelle citazioni usa il percorso del file così come è scritto qui.")
    return "\n".join(lines)
