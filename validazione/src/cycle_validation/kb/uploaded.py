"""La conoscenza EJ200 di una sola validazione, fatta con i documenti caricati a mano (MG260).

Deciso con il cliente (23-12): chi carica RN, RI e RDR insieme al ciclo vuole che si usino **solo
quei file**, senza cercare tra quelli ingestionati. I controlli chiedono i documenti a una
`KnowledgeBase` e non sanno da dove arriva: qui se ne costruisce una con i file caricati.

Il documento si riconosce da quello che c'è scritto nella pagina, **mai dal nome del file**. Il suo
codice è quello della testata, ripetuto su ogni pagina; quelli che cita stanno nel testo.
"""

import hashlib
import re
from collections import Counter
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field

from cycle_validation.checks.marking import is_marking
from cycle_validation.checks.repair_notes import RepairNotes
from cycle_validation.checks.task_code import code_pattern
from cycle_validation.domain.cycle import Cycle
from cycle_validation.extract.technical_sheet import RN_CODE
from cycle_validation.ingest.document import page_views
from cycle_validation.ingest.pdf import is_pdf, visual_rows
from cycle_validation.ingest.uploaded import ReadDocument, as_text
from cycle_validation.kb.ej200 import CatalogEntry, Ej200KnowledgeBase, compact_code
from cycle_validation.resolve.civil import other_issue
from cycle_validation.text import normalize_code, without_issue

# La forma dei codici EJ200: con un trattino e due cifre in fondo se c'è anche la issue
_SHAPES: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("RN", re.compile(r"(?<![A-Z0-9-])RN(?:-[A-Z0-9]+){1,5}(?![A-Z0-9])")),
    ("EF", re.compile(r"(?<![A-Z0-9-])EF-?\d[A-Z0-9]*(?:-\d{1,2})?(?![A-Z0-9])")),
    (
        "RDR",
        re.compile(
            r"(?<![A-Z0-9-])(?:RDR-?\d[A-Z0-9]*|EJ\d{4,}[A-Z]{0,2})(?:-\d{1,2})?(?![A-Z0-9])"
        ),
    ),
    ("DM", re.compile(r"(?<![A-Z0-9])E2(?:-[A-Z0-9]+){4,}(?![A-Z0-9])")),
    ("OEM", re.compile(r"(?<![A-Z0-9-])EJ-[A-Z]\d{3}(?![A-Z0-9])")),
)
_KIND = (
    ("RN", re.compile(r"RN")),
    ("EF", re.compile(r"EF-?\d")),
    ("RDR", re.compile(r"RDR|EJ\d")),
    ("DM", re.compile(r"E2-?[A-Z]")),
    ("OEM", re.compile(r"EJ-[A-Z]\d")),
)
# Come si chiama il documento nella sua prima pagina
_TITLES = {
    "RN": re.compile(r"\bREPAIR\s+NOTE\b"),
    "EF": re.compile(r"\bREPAIR\s+INSTRUCTIONS?\b"),
    "RDR": re.compile(r"\bRDR\b"),
    "DM": re.compile(r"\bDMC\b|\bDATA\s+MODULE\b"),
    "OEM": re.compile(r"\bMANUAL\b"),
}
# Subito prima del proprio codice
_LABEL = re.compile(
    r"(?:\bREPAIR\s+(?:NOTE|INSTRUCTION)|\bRDR|\bDMC|\b(?:DOC(?:UMENT)?|REPORT|PUBLICATION|PUB))"
    r"(?:\s*(?:NO|N|NR|NUMBER|CODE|REF))?[\s.:°#|]*$"
)
# Subito prima di un codice citato: non è il suo
_CITED = re.compile(
    r"\b(?:REFER|REF|SEE|ACCORDANCE|IAW|ACC|PER|WITH|FROM|USE|SUPERSED\w*|REPLAC\w*)\b[^\n]{0,20}$"
)
_ISSUE = re.compile(
    r"\bISS(?:UE)?\b\.?\s*(?:NO|N|NR|NUMBER)?\b[\s.:°|]*(\d{1,3})(?![\d/]|\s*[-./]\s*\d)"
)
_REVISION = re.compile(
    r"\bREV(?:ISION)?\b\.?\s*(?:NO|N|NR|NUMBER)?\b[\s.:°|]*(\d{1,3})(?![\d/]|\s*[-./]\s*\d)"
)
_HEAD, _FOOT = 14, 5  # le righe della testata e del piè di pagina
_FIRST = 25  # quelle della testata della prima pagina, che è più alta
_ENOUGH = 4  # sotto questo punteggio il documento non è riconosciuto
_SHOWN = 6  # quanti documenti si scrivono in una nota


@dataclass(frozen=True)
class Identity:
    """Che documento è: tipo, codice come lo scrive il documento e issue (None se non si legge)."""

    kind: str
    code: str
    issue: str | None


@dataclass
class _Candidate:
    """Un codice scritto nel documento e gli indizi che sia il suo."""

    kind: str
    code: str
    first_head: bool = False
    first_page: bool = False
    labelled: bool = False
    expected: bool = False
    pages: set[int] = field(default_factory=set)  # dove sta nella testata o nel piè di pagina
    issues: Counter[str] = field(default_factory=Counter)


@dataclass(frozen=True)
class Cited:
    """Un documento che il ciclo cita."""

    name: str  # come lo scrive il ciclo
    issue: str | None = None

    @property
    def shown(self) -> str:
        """Il codice, con la issue se il ciclo la scrive a parte."""
        return f"{normalize_code(self.name)}{f' issue {self.issue}' if self.issue else ''}"


def kind_of(code: str) -> str:
    """RN, EF (= RI), RDR, DM o OEM dalla forma del codice; vuoto se non si capisce."""
    plain = normalize_code(code)
    return next((kind for kind, shape in _KIND if shape.match(plain)), "")


def cited_documents_of(cycle: Cycle, repair_notes: Iterable[str] = ()) -> list[Cited]:
    """I documenti che il ciclo cita: le fonti, le RN scritte nelle operazioni (testo e «Task») e
    quelle dei cartellini (`repair_notes`). Lo stesso documento una volta sola."""
    found: dict[str, Cited] = {}
    named = [Cited(source.manual, source.issue) for source in cycle.sources if not source.second]
    for operation in cycle.operations:
        texts = [operation.operation_description, *operation.task_codes]
        named += [Cited(code) for text in texts for code in RN_CODE.findall(text or "")]
    named += [Cited(code) for code in repair_notes]
    for item in named:
        key = compact_code(without_issue(item.name))
        known = found.get(key)
        # vale la citazione che dice anche la issue
        if known is None or (known.shown == normalize_code(known.name) and item.issue):
            found[key] = item
    return list(found.values())


def marking_codes_of(cycle: Cycle) -> list[str]:
    """I data module delle operazioni di marcatura: nessuna RN, RI o RDR ne scrive il codice, quindi
    vanno caricati anche loro."""
    found = [
        code
        for operation in cycle.operations
        if is_marking(operation)
        for code in operation.task_codes
        if kind_of(code) == "DM"
    ]
    return list(dict.fromkeys(found))


def _split_issue(code: str, kind: str, expected: set[str]) -> tuple[str, str | None]:
    """«RN-XX-100-02» → («RN-XX-100», «02»). Un codice citato proprio così resta intero."""
    if kind in ("DM", "OEM") or compact_code(code) in expected:
        return code, None
    match = re.fullmatch(r"(.*[A-Z0-9])-(\d{1,2})", code)
    # «RN-12»: è il numero della RN, non la issue
    if match is None or not any(char.isdigit() for char in match[1]):
        return code, None
    return match[1], match[2]


def _written(code: str) -> re.Pattern[str]:
    """Il codice citato, con qualunque separatore tra lettere e cifre («RN XX/100»)."""
    parts = re.findall(r"[A-Z]+|\d+", normalize_code(code))
    body = r"[\s./_-]{0,3}".join(map(re.escape, parts))
    return re.compile(rf"(?<![A-Z0-9]){body}(?:\s?-\s?(?P<issue>\d{{1,2}}))?(?![A-Z0-9])")


def _dashed(text: str) -> str:
    """Il testo maiuscolo con un solo tipo di trattino."""
    return re.sub(r"[\u2010-\u2015\u2212]", "-", text).upper()


def identify(pages: Sequence[str], cited: Sequence[Cited] = ()) -> Identity | None:
    """Che documento è. Il suo codice sta nella testata della prima pagina e, di solito, in quella di
    tutte le altre; i codici che cita stanno nel testo. Se due codici sono alla pari non si sceglie:
    meglio «non riconosciuto» che il documento sbagliato."""
    names = {compact_code(without_issue(item.name)): item for item in cited}
    candidates = _candidates(pages, cited, set(names))
    first = _dashed("\n".join(pages[:1]))
    scores = {key: _score(item, len(pages), first) for key, item in candidates.items()}
    ranked = sorted(scores, key=lambda key: scores[key], reverse=True)
    if not ranked:
        return None
    best = candidates[ranked[0]]
    alone = len(ranked) == 1 and best.first_page
    if scores[ranked[0]] < _ENOUGH and not alone:
        return None
    if len(ranked) > 1 and scores[ranked[1]] == scores[ranked[0]]:
        return None
    if best.issues:
        issue: str | None = max(best.issues, key=lambda item: best.issues[item])
    else:
        issue = _issue_in_head(pages)
    return Identity(best.kind, best.code, _as_cited(issue, names.get(ranked[0])))


def _candidates(
    pages: Sequence[str], cited: Sequence[Cited], expected: set[str]
) -> dict[str, _Candidate]:
    """I codici scritti nel documento con i loro indizi: tutto il testo delle prime due pagine,
    solo testata e piè di pagina delle altre."""
    shapes = [
        *((kind_of(item.name) or "DM", _written(without_issue(item.name))) for item in cited),
        *_SHAPES,
    ]
    candidates: dict[str, _Candidate] = {}
    for number, page in enumerate(pages):
        lines = [line for line in _dashed(page).splitlines() if line.strip()]
        top = _FIRST if number == 0 else _HEAD
        for index in range(len(lines)):
            zone = index < top or index >= len(lines) - _FOOT
            if number > 1 and not zone:
                continue
            _collect(candidates, lines, index, number, zone, shapes, expected)
    return candidates


def _issue_in_head(pages: Sequence[str]) -> str | None:
    """La issue (o la revisione) scritta in testa alle prime due pagine, lontana dal codice."""
    head = "\n".join(_dashed("\n".join(pages[:2])).splitlines()[: 2 * _FIRST])
    match = _ISSUE.search(head) or _REVISION.search(head)
    return match[1] if match else None


def _as_cited(issue: str | None, cited: Cited | None) -> str | None:
    """La issue scritta come nel ciclo se è lo stesso numero («2» e «02»)."""
    if issue is None or cited is None:
        return issue
    wanted = cited.issue or normalize_code(cited.name)[len(without_issue(cited.name)) :].strip("-")
    same = wanted and wanted.isdigit() and int(wanted) == int(issue)
    return wanted if same else issue


def _collect(
    candidates: dict[str, _Candidate],
    lines: list[str],
    index: int,
    number: int,
    zone: bool,
    shapes: Sequence[tuple[str, re.Pattern[str]]],
    expected: set[str],
) -> None:
    """Aggiunge a `candidates` i codici della riga `index` della pagina `number`, con gli indizi:
    dove sta (`zone`: testata o piè di pagina), se ha un'etichetta davanti, la issue accanto."""
    line = lines[index]
    taken: list[tuple[int, int]] = []
    for kind, shape in shapes:
        for match in shape.finditer(line):
            if any(start < match.end() and match.start() < end for start, end in taken):
                continue  # già letto come uno dei codici che il ciclo cita
            if not any(char.isdigit() for char in match[0]):
                continue  # «RN-REPAIR»
            taken.append(match.span())
            before = f"{lines[index - 1] if index else ''}\n{line[: match.start()]}"
            groups = match.groupdict()
            if "issue" in groups:
                issue = groups["issue"]
                code = match[0][: match.start("issue") - match.start()] if issue else match[0]
                code = code.rstrip(" -")
            else:
                code, issue = _split_issue(match[0], kind, expected)
            key = compact_code(code)
            item = candidates.setdefault(key, _Candidate(kind, " ".join(code.split())))
            item.expected = key in expected
            if issue:
                item.issues[issue] += 1
            quoted = _CITED.search(line[: match.start()]) is not None
            item.first_page |= number == 0
            if zone and not quoted:
                item.pages.add(number)
                item.first_head |= number == 0
                item.labelled |= _LABEL.search(before) is not None


def _score(item: _Candidate, count: int, first: str) -> float:
    title = _TITLES.get(item.kind)
    return (
        4 * item.first_head
        + (4 * len(item.pages) / count if count > 2 else 0)
        + 3 * item.labelled
        + item.expected
        + (title is not None and title.search(first) is not None)
    )


class UploadedOriginals:
    """I PDF caricati, per guardarne disegni e caselle: come `OriginalPdfs`, senza S3."""

    def __init__(self, files: dict[str, bytes]) -> None:
        self._files = files

    def page(
        self, document_id: str, key: str, page: int, text: str
    ) -> list[tuple[bytes, str]] | None:
        """Le immagini della pagina; None se il file caricato è una foto."""
        data = self._files.get(document_id)
        return page_views(data, "caricato", page - 1) if data and is_pdf(data) else None

    def rows(self, document_id: str, key: str, page: int, text: str) -> list[str] | None:
        """Le righe della pagina come si vedono."""
        data = self._files.get(document_id)
        return visual_rows(data, "caricato", page - 1) if data and is_pdf(data) else None


@dataclass(frozen=True)
class UploadedKnowledge:
    """La conoscenza fatta con i file caricati e quello che c'è da dire all'utente."""

    kb: Ej200KnowledgeBase
    cited: tuple[Cited, ...]
    problems: tuple[str, ...]  # file non letti, non riconosciuti o letti in parte
    log: tuple[str, ...]  # una riga per file, senza codici
    marking: tuple[str, ...] = ()  # i data module delle operazioni di marcatura

    def missing(self) -> list[Cited]:
        """I documenti che il ciclo cita e nessuno ha caricato (un'altra issue vale: lo dice la riga
        della fonte) e i data module della marcatura che non sono scritti in nessun file. Il manuale
        OEM no: è grande e non si carica con il ciclo, lo dice già la riga della sua fonte."""
        absent = [
            item
            for item in self.cited
            if kind_of(item.name) != "OEM"
            and not self.kb.find_manuals(item.name)
            and other_issue(item.name, self.kb) is None
        ]
        written = self.kb.codes_elsewhere({c: code_pattern(c) for c in self.marking}, set())
        return absent + [Cited(code) for code in self.marking if not written[code]]

    def unused(self) -> list[str]:
        """I documenti caricati che il ciclo non cita, nemmeno passando da un'altra RN. I data module
        no: il ciclo ne cita i codici."""
        notes = RepairNotes(self.kb)
        used: set[str] = set()
        for item in self.cited:
            other = other_issue(item.name, self.kb)
            for document in self.kb.find_manuals(item.name) or ([other] if other else []):
                used |= {found.document.key for found in notes.chain_from(document)}
        return [e.key for e in self.kb.catalog_entries() if e.kind != "DM" and e.key not in used]

    def notes(self) -> list[str]:
        """Le frasi per il riquadro in alto: al massimo due, una su quello che manca e una sui file con
        un problema. Quello che non serve si dice solo se manca qualcosa: può essere uno scambio."""
        said: list[str] = []
        if missing := self.missing():
            text = f"Documenti da caricare con il ciclo: {_listed([m.shown for m in missing])}."
            if unused := self.unused():
                text += f" Caricati ma non citati: {_listed(unused)}."
            said.append(text)
        if self.problems:
            more = len(self.problems) - _SHOWN
            shown = "; ".join(self.problems[:_SHOWN]) + (f"; e altri {more}" if more > 0 else "")
            said.append(f"Documenti caricati con un problema: {shown}.")
        return said


def _listed(names: Sequence[str]) -> str:
    more = len(names) - _SHOWN
    return ", ".join(names[:_SHOWN]) + (f" e altri {more}" if more > 0 else "")


def version_of(files: Iterable[bytes]) -> str:
    """La versione della conoscenza: cambia se cambia un file, non se cambia l'ordine."""
    prints = sorted({hashlib.sha256(data).hexdigest() for data in files})
    return f"caricati-{hashlib.sha256(''.join(prints).encode()).hexdigest()[:12]}"


def uploaded_knowledge(
    base: Ej200KnowledgeBase,
    documents: Sequence[ReadDocument],
    cited: Sequence[Cited],
    marking: Sequence[str] = (),
) -> UploadedKnowledge:
    """La conoscenza con i soli file caricati; le targhe restano quelle di `base`."""
    count = len(documents)
    problems: list[str] = []
    log: list[str] = []
    entries: list[CatalogEntry] = []
    texts: dict[str, str] = {}
    files: dict[str, bytes] = {}
    spelled: dict[str, str] = {}
    for position, document in enumerate(documents, 1):
        label = f"{position} di {count}"
        mark = document.sha256[:8]
        if document.problem:
            problems.append(f"{label} non letto ({document.problem})")
            log.append(f"{mark}: non letto, {document.problem}")
            continue
        if document.sha256 in files:
            log.append(f"{mark}: caricato due volte")
            continue
        files[document.sha256] = document.data
        identity = identify(document.pages, cited)
        log.append(
            f"{mark}: {identity.kind if identity else 'non riconosciuto'}, issue "
            f"{'sì' if identity and identity.issue else 'no'}, pagine {len(document.pages)}, "
            f"scansionate {document.scanned}, non lette {len(document.unread)}, "
            f"{document.seconds:.1f} s"
        )
        if identity is None:
            problems.append(f"{label} non riconosciuto (il codice nella testata non si legge)")
            continue
        if document.unread:
            problems.append(f"{label}: pagine non lette {_ranges(document.unread)}")
        if identity.issue is None and identity.kind in ("RN", "EF", "RDR"):
            problems.append(f"{label}: la issue non si legge")
        code = spelled.setdefault(compact_code(identity.code), identity.code)
        entry = CatalogEntry(
            code=code,
            kind=identity.kind,
            issue=identity.issue,
            document_id=document.sha256,
            content_hash=document.sha256[:16],
            partial=bool(document.unread),
        )
        text = as_text(document.pages)
        twin = next((n for n, other in enumerate(entries) if other.key == entry.key), None)
        if twin is not None:
            if texts[entries[twin].document_id].split() != text.split():
                doubt = ("catalog_duplicate_differs",)
                entries[twin] = entries[twin].model_copy(update={"uncertain": doubt})
            continue
        entries.append(entry)
        texts[document.sha256] = text
    kb = base.only_with(
        version_of(document.data for document in documents),
        entries,
        texts,
        UploadedOriginals(files),
    )
    return UploadedKnowledge(kb, tuple(cited), tuple(problems), tuple(log), tuple(marking))


def _ranges(numbers: Sequence[int]) -> str:
    """1, 2, 3, 7 → «1-3, 7»."""
    runs: list[list[int]] = []
    for number in numbers:
        if runs and number == runs[-1][1] + 1:
            runs[-1][1] = number
        else:
            runs.append([number, number])
    return ", ".join(str(a) if a == b else f"{a}-{b}" for a, b in runs)
