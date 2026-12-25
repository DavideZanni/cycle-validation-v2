"""I punti della descrizione che i documenti non dicono (MG206, scelta dell'utente del 22-12).

Quando il manuale sostiene la lavorazione ma non scrive un dettaglio, il modello risponde
«coerente» e mette il dettaglio dopo `MANUAL_CHECK`. Nei profili con `missing_details_warning`
un numero, un limite, un materiale o un codice che non si trova dà un WARNING; il resto
(guanti, movimentazione, provini, protezioni) no. Prima dell'avviso il codice cerca il valore
in tutto il testo dei documenti dell'operazione: il modello può averne letto solo una parte.
MG257 (appunti del cliente): quello che i documenti non dicono può stare nel dettaglio tecnico (DT)
caricato con il ciclo, nel testo o in un disegno, o nel data module che l'operazione cita (MG261):
allora non è un avviso."""

import re
from collections.abc import Callable, Sequence
from decimal import ROUND_DOWN, ROUND_HALF_UP, Decimal
from functools import lru_cache

from cycle_validation.checks.base import CheckContext, make_result
from cycle_validation.checks.figures import Drawings, Seen, in_parallel
from cycle_validation.domain.check import (
    COMPUTED,
    FROM_FIGURE,
    IN_BOTH,
    IN_MODULE,
    IN_SHEET,
    MANUAL_CHECK,
    MODEL_NOTE,
    OUT_OF_SCOPE_REFUSED,
    VALUES_TO_CHECK,
    CheckName,
    CheckResult,
    Reason,
)
from cycle_validation.domain.cycle import Operation
from cycle_validation.errors import KnowledgeError, SourceUnavailableError
from cycle_validation.extract.technical_sheet import DATA_MODULE
from cycle_validation.kb.documents import folded_text, page_at, read_lines
from cycle_validation.kb.port import DocumentInfo
from cycle_validation.resolve.civil import other_issue
from cycle_validation.text import normalize_code, normalize_quote, without_issue

_UNIT = (
    r"(?:mm|µm|μm|um|micron\w*|min\b|minut\w*|ore\b|h\b|°\s*[cf]?|%|volte|in\b|inch\w*|bar\b|"
    r"psi\b|nm\b|ra\b)"
)
# MG199: «limitazione alle aree» non è un limite
_MEASURE = re.compile(
    rf"\d+(?:[.,]\d+)?\s*{_UNIT}|\b(?:limit[ei]\b|(?:massim|minim|toller)\w*)", re.IGNORECASE
)
_VALUE = re.compile(rf"(\d+(?:[.,]\d+)?)\s*({_UNIT})", re.IGNORECASE)
# la nota che parla di cosa manca nel ciclo, non nel manuale (MG199)
_ABOUT_THE_CYCLE = re.compile(
    r"\bnella\s+descrizione\b|\bnel\s+ciclo\b|\bsenza\s+valori\b", re.IGNORECASE
)
_NUMBER = re.compile(r"(?<![\w.,])[.,]\d+|\d+(?:[.,]\d+)?")
# MG209 (QA, 22-12): «materiale …» conta solo con il nome, e il nome è nella descrizione;
# «Materiale o reagente non nominati» e «codice SD» senza numero non dicono niente da cercare
# MG227: «materiale della soluzione» non dice nessun materiale: la parola è generica
_MATERIAL = re.compile(
    r"^material[ei]\s+(?:(?:di|del|della|per|base)\s+)*"
    r"(?!(?:o|e|non|base|dell[aeo]?|soluzion[ei]|tampon[ei]|component[ei]|particolar[ei]|pezz[oi]|"
    r"superfic\w+)\b)([\w-]{4,})",
    re.IGNORECASE,
)
# il nome di un'area del disegno non è un numero
_AREA = re.compile(
    r"\b(?:are[ae]|zon[ae]|superfic\w*)\s+[\"«]?[A-Z]{1,2}-?\d+\b"
    r"(?:\s*(?:[-,/]|ed?\b|and\b)\s*[A-Z]{1,2}-?\d+\b)*",
    re.IGNORECASE,
)
# «Tabella 3», «Fig. 2»: si cercano nelle due lingue
_REFERENCE = re.compile(r"\b(tab|fig)[a-z]*\.?\s*(\d+)\b", re.IGNORECASE)
_TIMES = re.compile(r"(\d+(?:[.,]\d+)?)\s*(?:(?:volte|times|x)\b|×)", re.IGNORECASE)
# MG213: il fattore scritto solo nel documento: non «3 x 0,5», che è una misura
_FACTOR = re.compile(
    r"(\d+(?:[.,]\d+)?)\s*(?:(?:volte|times)\b|(?:x\b|×)(?!\s*[\d.,]))", re.IGNORECASE
)
_DEPTH = re.compile(r"\bprofond|\bdepth|\bdeep", re.IGNORECASE)
_RANGE = re.compile(rf"(\d+(?:[.,]\d+)?)\s*[-÷]\s*(\d+(?:[.,]\d+)?)\s*({_UNIT})", re.IGNORECASE)
_ROUGHNESS = re.compile(r"\bra\s*(\d+(?:[.,]\d+)?)", re.IGNORECASE)
_RA_VALUE = re.compile(r"\bra\s*\d|\d\s*ra\b", re.IGNORECASE)
# dettagli dell'officina: un numero qui (scheda, modulo, operazione, timbro) non è un punto tecnico.
# Le schede EJ200 non sono ancora nei dati: il loro avviso aspetta (deciso dall'utente il 22-12)
_SHOP = re.compile(
    r"\b(?:sched[ae]|modul[oi]|check\s*-?\s*list|provin[oi]|timbr\w*|protezion\w*|mascher\w*|"
    r"moviment\w*|op(?:eraz\w*)?\s*\.?\s*\d)",
    re.IGNORECASE,
)
_CODE = re.compile(r"\b(?=[\w/.-]*[A-Za-z])(?=[\w/.-]*\d{2})[\w/.-]{4,}\b")


# MG212: le grandezze della descrizione, per la radice (nelle stampe l'accento può mancare)
_DIMENSIONS = {
    "lunghezz": "lunghezza",
    "larghezz": "larghezza",
    "profondit": "profondità",
    "raggi": "raggio",
    "spessor": "spessore",
    "altezz": "altezza",
    "diametr": "diametro",
    "rugosit": "rugosità",
    "temperatur": "temperatura",
    "pression": "pressione",
    "distanz": "distanza",
    "spigol": "spigoli",
    "quantit": "quantità",
}
_DIMENSION = re.compile(rf"\b({'|'.join(_DIMENSIONS)})\w*", re.IGNORECASE)
_CLAUSE = re.compile(r";|\.(?!\d)")
_TOGETHER = re.compile(r"\s*(?:[,/]|\be\b|\bo\b)\s*", re.IGNORECASE)
_VALUE_BEFORE = re.compile(rf"\d\s*{_UNIT}\s*(?:d[ie]l?\s*)?$", re.IGNORECASE)
_LIMIT_WORD = re.compile(r"\b(min|max|massim|minim)", re.IGNORECASE)
# MG228: «massimo 4 raccordature», «max. 0,5»: un valore anche senza unità
_LIMIT_NUMBER = re.compile(
    r"\b(?:min|max|mas|massim|minim|limit)[a-z]*[\s.:=]*[\d.,]*\d", re.IGNORECASE
)
# MG222: «altezza min 0,75 max 6,5 mm»: il primo dei due limiti, con o senza unità
_FIRST_LIMIT = re.compile(
    rf"\b(min|max|mas)[a-z]*\.?\s*(\d+(?:[.,]\d+)?)\s*({_UNIT})?[\s,/-]*(?:\be\s+)?$",
    re.IGNORECASE,
)
# MG223: «revisione -09», «rev. 15», «issue 15», «file -15»: la issue di un documento
_ISSUE = re.compile(
    r"(?:\b(?:rev(?:ision[ei])?|iss(?:ue)?|ediz(?:ion[ei])?|vers(?:ion[ei])?)\b\.?\s*(?:n\.?\s*)?-?"
    r"|(?<=\s)-)\s?(\d{1,2})\b",
    re.IGNORECASE,
)
_LENS = re.compile(r"\blent[ei]\b|\bingrandiment\w*|\bmagnif\w*", re.IGNORECASE)
_POWER = re.compile(r"(\d+(?:[.,]\d+)?)\s*[x×]\b", re.IGNORECASE)


def _dimensions_with_a_number(description: str) -> set[str]:
    """Le grandezze che nella descrizione hanno un numero: dopo («raggio: min 6 mm»), subito prima
    («6 mm di raggio») o insieme a un'altra («lunghezza e larghezza 5 mm»). MG229: «Ra 1,6» è
    una rugosità."""
    found: set[str] = set()
    for clause in _CLAUSE.split(description):
        names = list(_DIMENSION.finditer(clause))
        following = False
        for position in range(len(names) - 1, -1, -1):
            name = names[position]
            last = position == len(names) - 1
            after = clause[name.end() : len(clause) if last else names[position + 1].start()]
            has = (
                bool(_numbers(after))
                or (following and _TOGETHER.fullmatch(after) is not None)
                or _VALUE_BEFORE.search(clause[: name.start()]) is not None
            )
            if has:
                found.add(name[1].lower())
            following = has
    if _RA_VALUE.search(description):
        found.add("rugosit")
    return found


def _writes_a_value(description: str) -> bool:
    """La descrizione scrive un valore («0,5 mm», «Ra 1,6», «massimo 4») o dice che i limiti sono
    in una tabella o in una figura."""
    return (
        _VALUE.search(description) is not None
        or _ROUGHNESS.search(description) is not None
        or _LIMIT_NUMBER.search(description) is not None
        or (has_measure(description) and _REFERENCE.search(description) is not None)
    )


def _limit_without_a_number(part: str, description: str) -> bool:
    """MG212 (scelta dell'utente, 22-12): «lunghezza e larghezza minime non quantificate», ma il
    ciclo scrive solo «il minimo necessario»: non c'è un numero da cercare. Si guarda ogni
    grandezza della nota: nessuna ha un numero nella sua frase della descrizione.
    MG228: anche «limite residui non quantificato», senza grandezze, se la descrizione non scrive
    nessun valore."""
    if _numbers(part):
        return False
    names = {name.lower() for name in _DIMENSION.findall(part)}
    if not names:
        return (
            has_measure(part)
            and _MATERIAL.search(part) is None
            and not _writes_a_value(description)
        )
    return not names & _dimensions_with_a_number(description)


def _only_the_lens(part: str, note: str, description: str) -> bool:
    """MG212 (scelta dell'utente, 22-12): la lente del ciclo che il manuale non nomina è un
    attrezzo. Se la nota scrive anche un altro ingrandimento, conta."""
    powers = _numbers(" ".join(_POWER.findall(part)))
    return (
        _LENS.search(part) is not None
        and not has_measure(part)
        and _numbers(part) == powers
        and _numbers(" ".join(_POWER.findall(note)))
        <= _numbers(" ".join(_POWER.findall(description)))
    )


def _other_issues(ctx: CheckContext) -> list[tuple[str, set[Decimal]]]:
    """MG223: i documenti del ciclo caricati con un'altra issue: il codice e le due issue."""
    if ctx.profile.reference_mode != "document":
        return []
    found = []
    for source in ctx.cycle.sources:
        try:
            other = other_issue(source.manual, ctx.kb)
        except (SourceUnavailableError, KnowledgeError):
            continue  # la riga della fonte dice già il guasto
        if other is not None and other.version is not None:
            code = without_issue(source.manual)
            cited = normalize_code(source.manual).removeprefix(code)
            found.append((code, _numbers(f"{cited} {other.version}")))
    return found


def _only_the_issue(part: str, issues: Sequence[tuple[str, set[Decimal]]]) -> bool:
    """MG223 (scelta dell'utente, 22-12): il punto dice solo che la issue citata non è quella
    caricata: lo dice già la fonte, con il suo Warning. Un altro numero nel punto conta."""
    if has_measure(part) or _MATERIAL.search(part) or _REFERENCE.search(part):
        return False
    for code, numbers in issues:
        rest = re.sub(rf"{re.escape(code)}(?!\d)", " issue ", part, flags=re.IGNORECASE)
        said = _numbers(" ".join(_ISSUE.findall(rest)))
        if said and said <= numbers and not _numbers(_ISSUE.sub(" ", rest)):
            return True
    return False


def has_measure(text: str) -> bool:
    """La nota parla di un numero con la sua unità o di un limite."""
    return _MEASURE.search(text) is not None


def note_parts(text: str) -> list[str]:
    """Le parti della nota del modello (separate da «;») che parlano di cosa manca nel manuale."""
    parts = [part.strip(" .") for part in " ".join(text.split()).split(";")]
    return [part for part in parts if part and not _ABOUT_THE_CYCLE.search(part)]


def _numbers(text: str) -> set[Decimal]:
    return {Decimal(number.replace(",", ".")) for number in _NUMBER.findall(text)}


def matters(part: str, description: str) -> bool:
    """Un numero, un limite, un materiale o un codice che la descrizione scrive (MG209: se no la
    nota parla del manuale); non un dettaglio dell'officina."""
    part = _AREA.sub(" ", part)
    numbers = _numbers(part)
    if numbers and not numbers & _numbers(description):
        return False
    if has_measure(part):
        return True
    if _SHOP.search(part) is not None:
        return False
    material = _MATERIAL.search(part)
    named = material is not None and material[1].lower() in description.lower()
    return bool(numbers) or named


def _values(text: str) -> frozenset[tuple[Decimal, str]]:
    """I valori con l'unità di `text`: il numero e l'unità scritta sempre allo stesso modo."""
    found = set()
    text = _ROUGHNESS.sub(r"\1 ra", _RANGE.sub(r"\1 \3 \2 \3", text))
    for number, unit in _VALUE.findall(text):
        name = re.sub(r"\s", "", unit.lower())
        if name in ("µm", "μm", "um", "ra") or name.startswith("micron"):
            name = "micron"
        elif name.startswith("minut"):
            name = "min"
        elif name.startswith("inch"):
            name = "in"
        found.add((Decimal(number.replace(",", ".")), name))
    return frozenset(found)


@lru_cache(maxsize=64)
def _document_values(text: str) -> frozenset[tuple[Decimal, str]]:
    """`_values` di un documento intero, che si guarda per ogni punto di ogni operazione. I testi
    corti non passano di qui: sono tanti e farebbero dimenticare i documenti."""
    return _values(text)


def values_not_in(text: str, others: Sequence[str]) -> list[str]:
    """MG257: i valori con l'unità di `text`, com'è scritto, che nessun altro testo ha. Un valore
    dato anche in un'altra unità («0,5 mm (0.02 in)») conta una volta: basta una delle due."""
    there = set().union(*map(_document_values, others)) if others else set()
    missing: list[str] = []
    for line in text.splitlines():
        found = [(match[0], _values(match[0])) for match in _VALUE.finditer(line)]
        if len({unit for _, values in found for _, unit in values} & {"mm", "in"}) == 2:
            if any(values <= there for _, values in found):
                continue
            found = [item for item in found if all(unit != "in" for _, unit in item[1])]
        missing += [value for value, values in found if not values <= there]
    return list(dict.fromkeys(" ".join(value.split()) for value in missing))


def _written(part: str, texts: Sequence[str]) -> bool:
    """I valori e i codici della parte ci sono tutti nei documenti, anche lontano dal passo che
    il modello ha letto. Una parte senza valori né codici non si può cercare: False."""
    values = _values(part)
    rest = _RANGE.sub(" ", _VALUE.sub(" ", part))
    codes = {normalize_code(code) for code in _CODE.findall(rest)}
    references = {(kind.lower(), number) for kind, number in _REFERENCE.findall(rest)}
    if not values and not codes and not references:
        return False
    for kind, number in references:
        name = re.compile(rf"\b{kind}[a-z]*\.?\s*{number}\b", re.IGNORECASE)
        if not any(name.search(text) for text in texts):
            return False
    there = set().union(*map(_document_values, texts)) if values and texts else set()
    if not values <= there:
        return False
    squashed = [normalize_code(text) for text in texts] if codes else []
    return all(any(code in text for text in squashed) for code in codes)


def _in_the_sheets(part: str, sheets: Sequence[str]) -> bool:
    """MG257: il DT scrive i valori e i codici della parte, o il materiale che nomina."""
    if _written(part, sheets):
        return True
    material = _MATERIAL.search(part)
    if material is None or _values(part) or _CODE.search(part):
        return False
    name = normalize_quote(material[1])
    return any(name in text for text in sheets)


def _sheet_texts(ctx: CheckContext, index: int) -> list[str]:
    """Il testo dei DT dell'operazione, riga per riga come quello dei documenti."""
    return [
        "\n".join(map(normalize_quote, sheet.text.splitlines()))
        for sheet in ctx.technical_sheets.get(index, ())
    ]


def module_texts(ctx: CheckContext, index: int) -> list[str]:
    """MG261: il testo dei data module che l'operazione o il suo DT citano, se sono stati caricati o
    sono nella conoscenza. Un data module che non c'è non cambia niente."""
    rows = [row for sheet in ctx.technical_sheets.get(index, ()) for row in sheet.rows]
    cited = [
        *ctx.cycle.operations[index].task_codes,
        *(code for row in rows for code in row.modules),
    ]
    codes = list(dict.fromkeys(code for code in cited if DATA_MODULE.fullmatch(code.rstrip("-"))))
    texts = [
        "\n".join(map(normalize_quote, module.text.splitlines()))
        for module in ctx.data_modules
        if any(map(module.is_cited, codes))
    ]
    for code in codes:
        try:
            texts += read_texts(ctx.kb.find_manuals(code))
        except SourceUnavailableError:
            continue
    return texts


def values_elsewhere(ctx: CheckContext, index: int, texts: Sequence[str] = ()) -> str:
    """La frase «Scritto nel DT: …» se tutti i valori della descrizione sono nei DT o nei data module
    dell'operazione (o in `texts`, i documenti già letti); vuota se ne manca anche uno solo."""
    wanted = ctx.cycle.operations[index].operation_description
    left = _values(wanted)
    leads = []
    for lead, more in ((IN_SHEET, _sheet_texts(ctx, index)), (IN_MODULE, module_texts(ctx, index))):
        there = set().union(*map(_document_values, more))
        if left & there:
            leads.append(lead)
            left -= there
    if not leads or left - set().union(*map(_document_values, texts)):
        return ""
    said = _values_to_check(wanted, texts) or ", ".join(
        dict.fromkeys(match[0] for match in _VALUE.finditer(wanted))
    )
    lead = leads[0] if len(leads) == 1 else IN_BOTH
    return f"{lead}{said}."


def _computed(part: str, note: str, texts: Sequence[str], description: str) -> str | None:
    """MG193: il valore è un conto del manuale. «1,25 volte la profondità» e un difetto di 0,25
    mm fanno 0,31 mm. Il fattore è nei documenti («1.25 times»), nella nota o vicino a una
    profondità (MG213: la nota del modello cambia da una volta all'altra); la misura è una
    profondità scritta nella descrizione o in una riga dei documenti: se bastasse un numero
    qualunque, un valore sbagliato tornerebbe per caso. Restituisce il conto scritto, o None."""
    if not _DEPTH.search(part):
        return None

    def times(text: str, pattern: re.Pattern[str] = _TIMES) -> set[Decimal]:
        return {Decimal(factor.replace(",", ".")) for factor in pattern.findall(text)}

    factors = times(note) & {factor for text in texts for factor in times(text)}
    for text in texts:
        rows = text.splitlines()
        for at, row in enumerate(rows):
            # la frase può andare a capo tra il fattore e «depth»
            if not _LENS.search(row) and _DEPTH.search(" ".join(rows[max(at - 1, 0) : at + 2])):
                factors |= times(row, _FACTOR)
    lines = [line for text in texts for line in text.splitlines() if _DEPTH.search(line)]
    bases = {
        value for text in (*lines, description) for value, unit in _values(text) if unit == "mm"
    }
    values = _values(part)
    wanted = {value for value, unit in values if unit == "mm"}
    others = {item for item in values if item[1] not in ("mm", "volte")}
    if not wanted or not others <= set().union(*map(_document_values, texts)):
        return None
    for value in sorted(wanted, reverse=True):
        for factor in sorted(factors):
            for base in sorted(bases - {value}):
                product = factor * base
                # la nota può scrivere anche la misura di partenza («1,25 × difetto 0,25 mm»)
                if (
                    factor > 1
                    and wanted <= {value, base}
                    and value
                    in (
                        product.quantize(value, ROUND_HALF_UP),
                        product.quantize(value, ROUND_DOWN),
                    )
                ):
                    return f"{factor} × {base} mm = {value} mm".replace(".", ",")
    return None


def _in_a_figure(note: str, description: str, documents: Sequence[DocumentInfo]) -> str:
    """MG210: il modello dice che il valore può stare in una figura del documento: quale, e a che
    pagina se si trova la sua didascalia. Le figure non si leggono: si guardano sul PDF."""
    said = {number for kind, number in _REFERENCE.findall(note) if kind.lower() == "fig"}
    said -= {number for kind, number in _REFERENCE.findall(description) if kind.lower() == "fig"}
    if len(said) != 1:
        return ""
    number = said.pop()
    caption = re.compile(rf"^\W*fig(?:ure|ura)?\.?\s*{number}\b", re.IGNORECASE)
    pages = set()
    for document in documents:
        try:
            lines = read_lines(document.path)
            pages |= {
                page_at(document.path, line)
                for line, text in enumerate(lines, start=1)
                if caption.match(text)
            }
        except SourceUnavailableError:
            continue
    where = f", pag. {next(iter(pages))}" if len(pages) == 1 and None not in pages else ""
    return f" Il valore può essere nella figura {number}{where}: guardala sul PDF."


def _introduces_the_cycle(index: int, operation: Operation) -> bool:
    """La prima riga («riparazione secondo …»): i suoi numeri si controllano dopo (MG199)."""
    return index == 0 and not (
        operation.machine_tag or operation.task_codes or operation.process_sheet
    )


def _bound(word: str) -> str:
    return "min" if word[:3].lower() == "min" else "max"


def _unit_name(unit: str) -> str:
    return {"ra": "Ra", "nm": "Nm"}.get(unit.lower(), unit.lower())


def _values_to_check(description: str, texts: Sequence[str]) -> str:
    """MG212: i valori della descrizione, con la grandezza («rugosità 1,6 Ra»), per l'avviso «il
    manuale non basta»: quelli che i documenti non scrivono o, se ci sono tutti, tutti. Al più 3."""
    found: dict[str, bool] = {}
    for clause in _CLAUSE.split(description):
        since = 0
        for value in _VALUE.finditer(clause):
            before = clause[: value.start()]
            names = list(_DIMENSION.finditer(before))
            if not names:
                continue
            limits = list(_LIMIT_WORD.finditer(before, max(names[-1].end(), since)))
            unit = _unit_name(value[2])
            number = value[1].replace(".", ",")
            name = _DIMENSIONS[names[-1][1].lower()]
            written = _written(value[0], texts)
            bound = f"{_bound(limits[-1][1])} " if limits else ""
            first = (
                _FIRST_LIMIT.search(before[names[-1].end() : limits[-1].start()])
                if limits
                else None
            )
            if first is not None and _unit_name(first[3] or value[2]) == unit:
                other = f"{_bound(first[1])} {first[2].replace('.', ',')}"
                found.pop(f"{name} {other} {unit}", None)
                bound = f"{other} {bound}"
                written = written and _written(f"{first[2]} {unit}", texts)
            found.setdefault(f"{name} {bound}{number} {unit}", written)
            since = value.end()
    missing = [text for text, written in found.items() if not written] or list(found)
    return ", ".join(missing[:3])


def values_to_check(description: str, documents: Sequence[DocumentInfo]) -> str:
    """I valori della descrizione da guardare a mano, letti i documenti (`_values_to_check`)."""
    return _values_to_check(description, read_texts(documents))


def read_texts(documents: Sequence[DocumentInfo]) -> list[str]:
    """Il testo dei documenti che si leggono."""
    texts = []
    for document in documents:
        try:
            texts.append(folded_text(document.path))
        except SourceUnavailableError:
            continue
    return texts


def with_missing_details(
    ctx: CheckContext,
    results: list[CheckResult],
    documents: Callable[[int], Sequence[DocumentInfo]],
    drawings: Drawings | None = None,
) -> list[CheckResult]:
    """Il CORRETTO del modello con un punto tecnico non trovato diventa WARNING. `documents`:
    i documenti letti per l'operazione. MG212: «il manuale non basta» dice quali valori guardare.
    MG217: con `drawings` un valore che non è nel testo si cerca prima nei disegni."""
    if not ctx.profile.missing_details_warning:
        return results

    issues: list[tuple[str, set[Decimal]]] = []
    if any(MANUAL_CHECK in result.rationale for result in results):
        issues = _other_issues(ctx)

    def checked(result: CheckResult) -> CheckResult:
        index = result.target.index
        if index is None:
            return result
        if (
            result.reason is Reason.EVIDENZA_NON_TROVATA
            and result.check is CheckName.OPERATION_DESCRIPTION
            and result.decided_by == "agent"
            and not result.rationale.startswith(OUT_OF_SCOPE_REFUSED)
        ):
            return _manual_not_enough(ctx, index, result, documents(index))
        if result.reason is Reason.VERIFICATO and MANUAL_CHECK in result.rationale:
            return _with_open_points(ctx, index, result, documents, issues, drawings)
        return result

    if drawings is None:
        return [checked(result) for result in results]
    return in_parallel(checked, results)


def _manual_not_enough(
    ctx: CheckContext, index: int, result: CheckResult, documents: Sequence[DocumentInfo]
) -> CheckResult:
    """«Il manuale non basta»: OK se i valori sono tutti nel DT o nel data module (MG257, MG261),
    se no lo stesso avviso con i valori da guardare (MG212)."""
    if elsewhere := values_elsewhere(ctx, index):
        return make_result(
            result.check,
            result.target,
            Reason.VERIFICATO,
            f"{elsewhere}{MODEL_NOTE}{result.rationale}",
            evidence=result.evidence,
            usage=result.usage,
        )
    values = values_to_check(ctx.cycle.operations[index].operation_description, documents)
    if not values:
        return result
    text = f"{result.rationale}{VALUES_TO_CHECK}{values}."
    return result.model_copy(update={"rationale": text})


def _search_elsewhere(
    ctx: CheckContext,
    index: int,
    parts: list[str],
    note: str,
    documents: Sequence[DocumentInfo],
) -> tuple[list[str], list[str]]:
    """I punti della nota che non sono scritti da nessuna parte, e le frasi su quelli che si sono
    trovati fuori dal passo del modello: un conto del manuale (MG193), il DT, il data module. Un
    punto scritto altrove nei documenti non dice niente: va bene e basta."""
    description = ctx.cycle.operations[index].operation_description
    texts = read_texts(documents)
    parts = [part for part in parts if not _written(part, texts)]
    counted = {part: _computed(part, note, texts, description) for part in parts}
    sums = dict.fromkeys(text for text in counted.values() if text is not None)
    said = [f"{COMPUTED}{'; '.join(sums)}."] if sums else []
    parts = [part for part in parts if counted[part] is None]
    for lead, more in ((IN_SHEET, _sheet_texts), (IN_MODULE, module_texts)):
        if parts and (others := more(ctx, index)):
            there = [part for part in parts if _in_the_sheets(part, others)]
            said += [f"{lead}{'; '.join(there)}."] if there else []
            parts = [part for part in parts if part not in there]
    return parts, said


def _with_open_points(
    ctx: CheckContext,
    index: int,
    result: CheckResult,
    documents: Callable[[int], Sequence[DocumentInfo]],
    issues: list[tuple[str, set[Decimal]]],
    drawings: Drawings | None,
) -> CheckResult:
    """Un OK del modello con dei punti da guardare a mano (dopo `MANUAL_CHECK`): resta OK se il
    codice li trova tutti o se non contano, se no diventa WARNING con quelli che mancano."""
    head, _, note = result.rationale.partition(MANUAL_CHECK)
    if not note:
        return result
    operation = ctx.cycle.operations[index]
    description = operation.operation_description
    every = note_parts(note)
    empty = [part for part in every if _limit_without_a_number(part, description)]
    parts = [
        part
        for part in every
        if part not in empty
        and matters(part, description)
        and not _only_the_issue(part, issues)
        and not _only_the_lens(part, note, description)
    ]
    elsewhere: list[str] = []
    if parts and _introduces_the_cycle(index, operation):
        parts = []
    elif parts:
        parts, elsewhere = _search_elsewhere(ctx, index, parts, note, documents(index))
    if not parts and elsewhere:
        text = f"{head}{' '.join(elsewhere)}{MODEL_NOTE}{note}"
        return result.model_copy(update={"rationale": text})
    if not parts and empty:  # la nota resta nel report, non nella cella
        left = "; ".join(part for part in every if part not in empty)
        text = f"{head}{MANUAL_CHECK}{left}." if left else head.rstrip()
        return result.model_copy(update={"rationale": f"{text}{MODEL_NOTE}{note}"})
    if not parts:
        return result
    seen: list[Seen] = []
    read = ""
    if drawings is not None:
        readable = [part if _only_values(part) else "" for part in parts]
        looked, used = drawings.look(
            readable,
            note,
            description,
            documents(index),
            result.evidence,
            ctx.technical_sheets.get(index, ()),
        )
        result = result.model_copy(update={"usage": result.usage + used})
        found = [item.text for item in looked if item.found]
        parts = [part for part, item in zip(parts, looked, strict=True) if not item.found]
        seen = [item for item in looked if not item.found]
        read = f"{FROM_FIGURE}{'; '.join(dict.fromkeys(found))}." if found else ""
        if not parts:
            text = f"{head}{' '.join([*elsewhere, read])}{MODEL_NOTE}{note}"
            return result.model_copy(update={"rationale": text})
    text = f"{'; '.join(parts)}.{_what_the_drawing_says(seen)}"
    if read:
        text += f" {read}"
    elif not any(item.looked for item in seen):
        text += _in_a_figure(note, description, documents(index))
    sheet = operation.process_sheet
    if sheet is not None and sheet.code and not ctx.profile.verify_process_sheet:
        text += f" Può essere nella scheda {sheet.code}, che non si controlla."
    return make_result(
        result.check,
        result.target,
        Reason.DETTAGLIO_NON_TROVATO,
        text,
        evidence=result.evidence,
        usage=result.usage,
    )


def _only_values(part: str) -> bool:
    """La parte parla solo di misure: un materiale o un codice un disegno non lo conferma."""
    rest = _RANGE.sub(" ", _VALUE.sub(" ", part))
    return _MATERIAL.search(part) is None and _CODE.search(rest) is None


def _what_the_drawing_says(seen: Sequence[Seen]) -> str:
    """MG217: il disegno guardato non conferma il valore: cosa c'è scritto, o che non si legge."""
    other = list(dict.fromkeys(item.text for item in seen if item.text))
    if other:
        return f" Nel disegno si legge altro: {'; '.join(other)}."
    where = list(dict.fromkeys(item.looked for item in seen if item.looked))
    return (
        f" Guardato: {', '.join(where)}; il valore non si legge: guardalo sul PDF." if where else ""
    )
