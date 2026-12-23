"""Controllo `process_sheet`: la scheda esiste ed è applicabile alla famiglia del motore.

La scheda deve anche essere coerente con l'operazione (H18), deciso dal codice: ERRATO se è di un'altra famiglia di motore, se il materiale
del suo trattamento non è quello scritto nella descrizione («materiale base: ...»), se il task
scritto accanto alla scheda non c'è nel manuale (che ha però task della stessa famiglia), o se
l'indice non ha la scheda ma ne ha altre con lo stesso prefisso. Nelle stampe con errori
messi a mano la v1 trova così le schede cambiate: un'altra lega, un altro motore, una cifra del
task cambiata.
"""

import re

from cycle_validation.checks.base import CheckContext, make_result, per_operation
from cycle_validation.checks.languages import LANGUAGE_SEPARATOR
from cycle_validation.checks.uncertainty import describe, is_doubtful, trusted_for_errors
from cycle_validation.domain.check import (
    CheckName,
    CheckResult,
    Evidence,
    Reason,
    Target,
    Verdict,
)
from cycle_validation.domain.cycle import Operation
from cycle_validation.errors import SourceUnavailableError
from cycle_validation.kb.documents import read_lines
from cycle_validation.kb.port import ProcessSheetEntry, TaskLocation, process_sheets
from cycle_validation.resolve.civil import (
    locate_task,
    manuals_for_operation,
    missing_source_tasks,
    partial_manual_note,
    spm_code_not_in_spm,
    task_family,
    wrong_code_siblings,
)
from cycle_validation.text import normalize_code, sheet_key

CHECK = CheckName.PROCESS_SHEET


def engine_family(engine_model: str | None, families: list[str]) -> str | None:
    """Famiglia del motore riconosciuta nel modello (per esempio GENX in "GENX-1B")."""
    if engine_model is None:
        return None
    model = normalize_code(engine_model)
    return next((family for family in families if normalize_code(family) in model), None)


# Una parte del trattamento scritto da knowledge-index quando le righe con lo stesso codice
# hanno motori diversi: `testo [GENX, LEAP]`, con l'eventuale ` (ed. X)` dopo.
_ENGINE_PART = re.compile(r"^(?P<text>.*?)\s*\[(?P<families>[^\[\]]*)\](?P<rest>.*)$")
_SEPARATOR = "; "


def treatment_for_family(treatment: str | None, family: str | None) -> str | None:
    """Le sole parti del trattamento legate alla famiglia del motore (`A [GENX]; B [LEAP]`
    con GENX dà `A`). Senza famiglia, o se nessuna parte la nomina, il trattamento intero:
    meglio tutti i valori che nessuno."""
    if family is None or not treatment:
        return treatment
    wanted = normalize_code(family)
    kept: list[str] = []
    for part in treatment.split(_SEPARATOR):
        match = _ENGINE_PART.match(part)
        if match is None:
            continue
        families = {normalize_code(item) for item in match["families"].split(",")}
        if wanted in families:
            kept.append(f"{match['text']}{match['rest']}".strip())
    return _SEPARATOR.join(kept) if kept else treatment


# Processi speciali (P6, decisa il 26-11): lì la scheda di processo è obbligatoria. Si
# riconoscono dalla descrizione, in italiano o in inglese. Attacco chimico e liquidi
# penetranti contano sempre; rivestimento e lubrificante secco solo se l'operazione non è
# un'ispezione (MG95: «ispezione visiva dell'area rivestita» non applica un rivestimento).
_ALWAYS = (
    r"attacco\s+chimic\w*|liquidi\s+penetranti|penetrant\w*|chemical\s+etch\w*|etching|\bFPI\b"
)
_APPLIED = (
    r"lubrificant\w*\s+secc\w*|rivestiment\w*|dry[\s-]+film|dry\s+lubricant\w*|coating\w*"
    # MG145 (7-12): spruzzatura termica; e la descrizione che rimanda alla scheda di processo
    r"|metallizzazion\w*|thermal\s+spray\w*|plasma\s+spray\w*|spruzzatur\w*\s+(?:termic|al\s+plasma)\w*"
    r"|(?:secondo|come\s+(?:da|indicato\s+nella))\s+(?:la\s+)?scheda\s+di\s+processo"
    r"|(?:as\s+(?:indicated|specified|stated)\s+in|according\s+to|per)\s+(?:the\s+)?process\s+sheet"
)
_SPECIAL_PROCESS = re.compile(f"{_ALWAYS}|{_APPLIED}", re.IGNORECASE)
_SPECIAL_IN_INSPECTION = re.compile(_ALWAYS, re.IGNORECASE)
# Un'operazione che comincia con un controllo (dopo l'eventuale data «D.T. ...» e «eseguire»).
# MG199: anche il prelievo e l'identificazione del pezzo, che non applicano un rivestimento
_INSPECTION = re.compile(
    r"^(?:D\.T\.\s*[\d-]+\s*)?(?:(?:eseguire|effettuare|perform|do)\s+(?:(?:a|an|the)\s+)?)?"
    r"(?:ispezion|controll|collaud|verific|inspect|visual|check|examin|preliev|identific)",
    re.IGNORECASE,
)
# Frasi che nominano il processo per dire di non farlo o di non rovinarlo (MG95): «non
# danneggiare i coatings», «penetrant inspection is not required»
_PRECAUTION = re.compile(
    r"danneggi\w*|damag\w*|attenzione|attention|evitar\w*|avoid\w*|not\s+required"
    r"|not\s+necessary|non\s+(?:è\s+|sono\s+)?(?:richiest|necessari)\w*"
    # MG182 (QA, 11-12): la nota sul tempo fino all'operazione dopo («time between grit blast
    # and thermal spray must not exceed two hours») nomina il processo dell'operazione dopo
    r"|time\s+between|tempo\s+(?:tra|fra)|successiv\w*\s+operazion\w*|next\s+operation",
    re.IGNORECASE,
)
_SENTENCE = re.compile(r"(?<=[.!?;])\s+")
# MG144 (7-12): «ATTENZIONE: VERIFICARE CHE IL COATING SIA RIMOSSO» / «CAUTION: VERIFY THAT …»
# è un'ispezione: l'avvertenza davanti non conta per capire come comincia l'operazione.
_WARNING_LEAD = re.compile(
    r"^\s*(?:attenzione|attention|caution|warning|avvertenza|importante|important)\s*[:!.\-]\s*",
    re.IGNORECASE,
)


def special_process(description: str | None) -> str | None:
    """La parola del processo speciale nella descrizione, se c'è. Non contano le frasi di
    precauzione né, nelle ispezioni, rivestimento e lubrificante (MG95)."""
    parts = [part.strip() for part in (description or "").split(LANGUAGE_SEPARATOR)]
    inspection = any(_INSPECTION.match(_WARNING_LEAD.sub("", part)) for part in parts)
    pattern = _SPECIAL_IN_INSPECTION if inspection else _SPECIAL_PROCESS
    for part in parts:
        for sentence in _SENTENCE.split(part):
            if _PRECAUTION.search(sentence):
                continue
            if (found := pattern.search(sentence)) is not None:
                return found.group(0)
    return None


# Materiali (H18): gruppo → parole in italiano e in inglese. Il gamma TiAl è una lega di
# titanio: una scheda per il titanio non è un materiale diverso.
_MATERIALS: dict[str, re.Pattern[str]] = {
    "gamma TiAl": re.compile(
        r"gamma\s*-?\s*ti\s*-?\s*al\b|\btial\b|titanium\s+aluminide|alluminur\w*\s+di\s+titanio",
        re.IGNORECASE,
    ),
    "titanio": re.compile(r"\btitan(?:ium|io)\b|\bti[\s-]+(?:alloy|base)", re.IGNORECASE),
    "nichel": re.compile(
        r"\bnickel\b|\bnichel\b|\bni[\s-]+(?:based|base|alloy)|\binconel", re.IGNORECASE
    ),
    "cobalto": re.compile(r"\bcobalt\w*", re.IGNORECASE),
    "alluminio": re.compile(r"\balumin(?:um|ium|io)\b", re.IGNORECASE),
    "acciaio": re.compile(r"\bsteel\b|\bacciai[oi]\b", re.IGNORECASE),
}
_SAME_FAMILY = {"gamma TiAl": {"titanio"}, "titanio": {"gamma TiAl"}}
# «materiale base: gamma tial», «base material: ...»: fino al punto o alla parola dopo
_STATED_MATERIAL = re.compile(
    r"\b(?:base\s+)?materia(?:l|le)(?:\s+base)?\s*:\s*(?P<what>[^.;:/]{2,60})", re.IGNORECASE
)


def materials(text: str | None) -> set[str]:
    """I gruppi di materiale nominati nel testo."""
    return {name for name, pattern in _MATERIALS.items() if pattern.search(text or "")}


def stated_materials(description: str | None) -> set[str]:
    """I materiali scritti dopo «materiale base:» o «base material:» nella descrizione. Solo
    lì: altrove una descrizione può nominare un materiale per altri motivi (attrezzi, divieti)."""
    found: set[str] = set()
    for match in _STATED_MATERIAL.finditer(description or ""):
        found |= materials(match["what"])
    return found


def material_mismatch(description: str | None, treatment: str | None) -> tuple[set[str], set[str]]:
    """(materiali della descrizione, materiali della scheda) se non hanno niente in comune;
    insiemi vuoti se uno dei due non dice il materiale o se sono compatibili."""
    stated, sheet = stated_materials(description), materials(treatment)
    if not stated or not sheet:
        return set(), set()
    compatible = stated | {other for name in stated for other in _SAME_FAMILY.get(name, ())}
    return (stated, sheet) if not compatible & sheet else (set(), set())


_LETTERS = re.compile(r"^[A-Z]+")

# MG152 (7-12): liquidi penetranti locali («spot», «LOCAL REMOVER») o sul pezzo intero. Nei 14
# cicli noti il task FPI locale va sempre con la scheda locale, quello del pezzo intero con
# l'altra.
_PENETRANT = re.compile(r"penetrant|\bFPI\b", re.IGNORECASE)
_LOCAL = re.compile(r"\bspot\b|\blocal\w*", re.IGNORECASE)


def task_title(location: TaskLocation) -> str:
    """La riga del titolo del task nel suo documento ("" se il file non si legge)."""
    try:
        lines = read_lines(location.document.path)
    except SourceUnavailableError:
        return ""
    return lines[location.line_start - 1] if 0 < location.line_start <= len(lines) else ""


def local_mismatch(treatment: str | None, title: str) -> tuple[bool, bool] | None:
    """(scheda locale, task locale) se una scheda dei liquidi penetranti e il task SP.ORIG
    sono uno locale e l'altro no; None se coerenti o se non si parla di penetranti."""
    if not treatment or not title:
        return None
    if not (_PENETRANT.search(treatment) or _PENETRANT.search(title)):
        return None
    sheet_local, task_local = bool(_LOCAL.search(treatment)), bool(_LOCAL.search(title))
    return (sheet_local, task_local) if sheet_local != task_local else None


def _kind_of(local: bool) -> str:
    return "locale" if local else "su tutto il pezzo"


def same_prefix_sheets(code: str, sheets: list[ProcessSheetEntry]) -> list[str]:
    """Le schede dell'indice con le stesse lettere iniziali (`ZZ` per `ZZ101-AA`), se
    l'indice non ha quella cercata."""
    prefix = _LETTERS.match(sheet_key(code))
    if prefix is None:
        return []
    wanted = sheet_key(code)
    if any(sheet_key(entry.code) == wanted for entry in sheets):
        return []
    found = {
        entry.code
        for entry in sheets
        if (other := _LETTERS.match(sheet_key(entry.code))) and other[0] == prefix[0]
    }
    return sorted(found)


def _sheet_task(ctx: CheckContext, target: Target, operation: Operation) -> CheckResult | None:
    """ERRATO se il task scritto accanto alla scheda (colonna SP.ORIG) non c'è nei manuali
    collegati, che hanno però task della stessa famiglia."""
    task = normalize_code(operation.original_task or "")
    if task_family(task) is None or ctx.profile.reference_mode == "document":
        return None
    manuals = manuals_for_operation(ctx.cycle, operation)
    if locate_task(ctx.kb, manuals, task) is not None:
        return None
    siblings = wrong_code_siblings(ctx.kb, manuals, task)
    if not siblings and (header := spm_code_not_in_spm(ctx.kb, ctx.cycle, operation, task)):
        return make_result(
            CHECK,
            target,
            Reason.TASK_INESISTENTE,
            f"Il task della scheda ({task}) non esiste nell'SPM, nemmeno la sua sezione; per "
            f"questa lavorazione la testata cita {header}.",
        )
    if not siblings:
        return None  # nessun fratello: lo dice `_sheet_task_missing` (MG126)
    if missing_source_tasks(ctx.kb, ctx.cycle, operation, task):
        return None  # MG142: manuale solo in parte, lo dice `_sheet_task_missing`
    return make_result(
        CHECK,
        target,
        Reason.TASK_INESISTENTE,
        f"Il task della scheda ({task}) non esiste nel manuale, che ha {', '.join(siblings[:5])}: "
        "codice probabilmente sbagliato.",
    )


def _sheet_task_missing(ctx: CheckContext, operation: Operation) -> str | None:
    """MG126: il task scritto accanto alla scheda (SP.ORIG) non è nei manuali collegati né
    nell'SPM, che non hanno nemmeno task della stessa famiglia. La frase da aggiungere, o None."""
    task = normalize_code(operation.original_task or "")
    if (
        operation.process_sheet is None
        or task_family(task) is None
        or ctx.profile.reference_mode == "document"
    ):
        return None
    manuals = manuals_for_operation(ctx.cycle, operation)
    if locate_task(ctx.kb, manuals, task) is not None:
        return None
    missing = f"Il task scritto accanto alla scheda (SP.ORIG {task}) non è nella conoscenza."
    siblings = wrong_code_siblings(ctx.kb, manuals, task)
    if siblings and (sources := missing_source_tasks(ctx.kb, ctx.cycle, operation, task)):
        missing += " " + partial_manual_note(sources, siblings)
    return missing


def _with_sheet_task(
    ctx: CheckContext, target: Target, operation: Operation, result: CheckResult
) -> CheckResult:
    """MG126: il task della scheda che manca. Prende il posto di un OK (WARNING
    `FONTE_ASSENTE`, il resto scritto dopo); a un ERRATO o a un avviso si aggiunge in coda."""
    if result.reason is Reason.TASK_INESISTENTE:
        return result  # è già il task della scheda, con i fratelli
    missing = _sheet_task_missing(ctx, operation)
    if missing is None or result.verdict is Verdict.NON_APPLICABILE:
        return result
    if result.verdict is Verdict.CORRETTO:
        return make_result(
            CHECK,
            target,
            Reason.FONTE_ASSENTE,
            f"{missing} {result.rationale}",
            evidence=result.evidence,
        )
    return result.model_copy(update={"rationale": f"{result.rationale} Inoltre: {missing}"})


def _check_one(ctx: CheckContext, target: Target, operation: Operation) -> CheckResult:
    return _with_sheet_task(ctx, target, operation, _check_sheet(ctx, target, operation))


def _check_sheet(ctx: CheckContext, target: Target, operation: Operation) -> CheckResult:
    """La scheda di un'operazione: se manca dove serve, se esiste, se vale per quel motore."""
    sheet = operation.process_sheet
    if sheet is None:
        # una riga NOTE è una nota sul ciclo, non un'operazione: non chiede la scheda (MG95)
        process = None if operation.note_row else special_process(operation.operation_description)
        if operation.sheet_row_empty and not operation.note_row:
            # la riga SCHEDA c'è ma è vuota: avviso come la P6 (deciso dall'utente il 3-12)
            return make_result(
                CHECK,
                target,
                Reason.SCHEDA_FORSE_MANCANTE,
                "Scheda mancante: la riga SCHEDA c'è ma il codice della scheda è vuoto.",
            )
        if process is not None:
            # un avviso, mai ERRATO (regola P6, confermata dall'utente il 27-11 sera)
            return make_result(
                CHECK,
                target,
                Reason.SCHEDA_FORSE_MANCANTE,
                f"Scheda mancante: operazione di processo speciale («{process}») senza scheda "
                "di processo.",
            )
        return make_result(CHECK, target, Reason.CAMPO_ASSENTE, "Nessuna scheda indicata.")
    if not ctx.profile.verify_process_sheet:
        return make_result(
            CHECK,
            target,
            Reason.NON_VERIFICATO_PER_PROFILO,
            f"Le schede non sono verificate per il profilo {ctx.profile.name}.",
        )
    code = normalize_code(sheet.code)
    excluded = next(
        (p for p in ctx.profile.excluded_sheet_prefixes if code.startswith(normalize_code(p))),
        None,
    )
    if excluded is not None:
        return make_result(
            CHECK,
            target,
            Reason.ESCLUSO_DA_REGOLA,
            f"Le schede con prefisso {excluded} sono escluse dal controllo.",
        )
    if (wrong_task := _sheet_task(ctx, target, operation)) is not None:
        return wrong_task
    entry = ctx.kb.find_process_sheet(sheet.code)
    if entry is None:
        others = same_prefix_sheets(sheet.code, process_sheets(ctx.kb))
        if others:
            return make_result(
                CHECK,
                target,
                Reason.SCHEDA_INESISTENTE,
                f"La scheda {sheet.code} non esiste nell'indice delle schede, che ha "
                f"{', '.join(others[:5])}: codice probabilmente sbagliato.",
            )
        return make_result(
            CHECK,
            target,
            Reason.FONTE_ASSENTE,
            f"Scheda {sheet.code} non presente nei dati delle schede di processo: controllo non "
            "possibile.",
        )
    family = engine_family(ctx.cycle.engine_model, ctx.profile.engine_families)
    allowed = {normalize_code(item) for item in entry.engine_families}
    doubtful = is_doubtful(entry.uncertain)
    trusted = trusted_for_errors(entry.uncertain)
    if family is not None and allowed and normalize_code(family) not in allowed:
        return make_result(
            CHECK,
            target,
            Reason.SCHEDA_ALTRO_MOTORE if trusted else Reason.EVIDENZA_NON_TROVATA,
            f"La scheda {entry.code} non risulta applicabile alla famiglia {family} "
            f"(famiglie previste: {', '.join(entry.engine_families)}).",
        )
    if trusted:
        stated, written = material_mismatch(
            operation.operation_description, treatment_for_family(entry.treatment, family)
        )
        if stated:
            return make_result(
                CHECK,
                target,
                Reason.SCHEDA_MATERIALE_DIVERSO,
                f"La scheda {entry.code} è per {', '.join(sorted(written))}, la descrizione dice "
                f"materiale {', '.join(sorted(stated))}: scheda probabilmente sbagliata.",
                evidence=[Evidence(document_key="SP", quote=f"{entry.code}: {entry.treatment}")],
            )
        if (kind := _sheet_kind_mismatch(ctx, operation, entry, family)) is not None:
            return make_result(
                CHECK,
                target,
                Reason.SCHEDA_TIPO_DA_GUARDARE,
                kind,
                evidence=[Evidence(document_key="SP", quote=f"{entry.code}: {entry.treatment}")],
            )
    edition = f" edizione {entry.edition}" if entry.edition else ""
    # L'applicabilità si afferma solo se è stata confrontata: serve la famiglia del motore e
    # l'elenco delle famiglie della scheda. Altrimenti è provata soltanto la presenza.
    if family is not None and allowed:
        applicability = f"è presente e applicabile alla famiglia {family}"
    else:
        applicability = "è presente (applicabilità non verificata: " + (
            "la scheda non elenca famiglie di motore)"
            if family is not None
            else "famiglia del motore non riconosciuta)"
        )
    return make_result(
        CHECK,
        target,
        Reason.DATO_INCERTO if doubtful else Reason.VERIFICATO,
        f"La scheda {entry.code}{edition} {applicability}." + describe(entry.uncertain),
        evidence=[Evidence(document_key="SP", quote=f"{entry.code}: {entry.treatment or ''}")],
    )


def _sheet_kind_mismatch(
    ctx: CheckContext, operation: Operation, entry: ProcessSheetEntry, family: str | None
) -> str | None:
    """MG152: la frase dell'avviso se la scheda e il task SP.ORIG sono di tipo diverso."""
    task = normalize_code(operation.original_task or "")
    if task_family(task) is None:
        return None
    location = locate_task(ctx.kb, manuals_for_operation(ctx.cycle, operation), task)
    if location is None:
        return None
    found = local_mismatch(treatment_for_family(entry.treatment, family), task_title(location))
    if found is None:
        return None
    sheet_local, task_local = found
    return (
        f"La scheda {entry.code} è per i liquidi penetranti {_kind_of(sheet_local)}, il task "
        f"SP.ORIG {task} {_kind_of(task_local)}: una delle due è probabilmente sbagliata."
    )


def check_process_sheets(ctx: CheckContext) -> list[CheckResult]:
    """Il controllo delle schede di processo: una riga per operazione."""
    return per_operation(ctx, CHECK, _check_one)
