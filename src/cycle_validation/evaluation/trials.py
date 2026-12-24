"""Prove sui cicli veri: punteggio contro gli errori noti, report di ogni prova, riepilogo.

Una *prova* è un giro della v2 sugli stessi cicli (quelli «con errori», con gli errori messi
apposta e conosciuti, e le stampe giuste da cui sono stati fatti). Per ogni prova si scrivono
`prova.json` (i numeri) e `prestazioni.md` (il report da leggere); il riepilogo
`riepilogo.md` mette insieme tutte le prove della cartella.

Gli errori noti stanno in un file YAML (`eval/errori-noti.yaml`): per ogni ciclo, indicato con
le prime 8 cifre dell'impronta SHA-256 del PDF, le operazioni sbagliate apposta con una breve
descrizione, oppure `giusto: true` per una stampa senza errori. Niente codici veri: solo
impronte, numeri di operazione e descrizioni generiche. Un ciclo che non è nel file è un
ciclo *vero* (una stampa in uso, scelta da `eval scegli`): non ha errori noti, i suoi ERRATO
sono da verificare e i suoi WARNING contano nel lavoro a mano.
"""

import hashlib
import re
from collections import Counter
from collections.abc import Iterable, Iterator, Sequence
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict, Field

from cycle_validation.domain.check import CheckName, Reason, TargetKind, Verdict
from cycle_validation.domain.report import PipelineError, Report
from cycle_validation.evaluation.blind import CODE_KINDS

TRIAL_FILE = "prova.json"
TRIAL_REPORT = "prestazioni.md"
SUMMARY_REPORT = "riepilogo.md"
_RATIONALE_CHARS = 200


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class KnownCycle(_Strict):
    """Un ciclo della prova: gli errori messi apposta (operazione → descrizione) o giusto."""

    errori: dict[str, str] = Field(default_factory=dict)
    giusto: bool = False
    # per una stampa giusta: l'impronta della stampa «con errori» fatta da lei
    di: str | None = None
    # False per gli errori che chi scrive le migliorie non conosce (mutazioni cieche,
    # gruppo nascosto): i report ne danno solo il tipo e i conteggi
    visto: bool = True
    # operazioni il cui esito giusto aspetta una risposta delle persone (operazione → domanda):
    # un ERRATO lì non è né trovato né falso, si conta a parte
    in_attesa: dict[str, str] = Field(default_factory=dict)


class KnownErrors(_Strict):
    """Gli errori noti per impronta (`eval/errori-noti.yaml`)."""

    cicli: dict[str, KnownCycle]

    def cycle(self, fingerprint: str) -> KnownCycle | None:
        return self.cicli.get(fingerprint)


def load_known_errors(path: Path | Sequence[Path]) -> KnownErrors:
    """Uno o più file; un ciclo in più file vale l'ultimo."""
    paths = [path] if isinstance(path, Path) else list(path)
    cycles: dict[str, KnownCycle] = {}
    for one in paths:
        cycles.update(_known_cycles(one))
    return KnownErrors(cicli=cycles)


def _known_cycles(path: Path) -> dict[str, KnownCycle]:
    raw = yaml.safe_load(path.read_text("utf-8")) or {}
    cycles: dict[str, KnownCycle] = {}
    for key, value in (raw.get("cicli") or {}).items():
        value = value or {}
        ops = {
            field: {op_key(op): str(text) for op, text in (value.get(field) or {}).items()}
            for field in ("errori", "in_attesa")
        }
        cycles[str(key).lower()] = KnownCycle.model_validate({**value, **ops})
    return cycles


def op_key(label: object) -> str:
    """Numero di operazione confrontabile: `5`, `05`, `0005` → `005`."""
    text = str(label).strip()
    return f"{int(text):03d}" if text.isdigit() else text


class Finding(_Strict):
    """Un ERRATO della v2 su un'operazione."""

    op: str
    check: str
    reason: str
    rationale: str = ""
    # descrizione dell'errore noto, se l'ERRATO ne trova uno
    known: str | None = None


class Missed(_Strict):
    """Un errore noto che la v2 non ha segnato, con quello che ha detto su quell'operazione."""

    op: str
    known: str
    said: str = ""


class CycleScore(_Strict):
    """Un ciclo di una prova: errori trovati, mancati, in più, WARNING, costo, tempo."""

    fingerprint: str
    kind: str  # "errori" | "giusto" | "vero"
    status: str
    counts: dict[str, int] = Field(default_factory=dict)
    found: list[Finding] = Field(default_factory=list)
    missed: list[Missed] = Field(default_factory=list)
    extra: list[Finding] = Field(default_factory=list)
    # ERRATO su operazioni in attesa di una risposta (`KnownCycle.in_attesa`): non contano
    pending: list[Finding] = Field(default_factory=list)
    # tutte le operazioni in attesa del ciclo (operazione → che cosa aspetta), trovate o no
    waiting: dict[str, str] = Field(default_factory=dict)
    # WARNING del ciclo per motivo (`Reason`, tutti i controlli): da dove viene il lavoro a mano
    warnings: dict[str, int] = Field(default_factory=dict)
    # MG83 (28-11): i WARNING delle operazioni, operazione → motivi (solo numeri e motivi): dice
    # quali operazioni lasciano lavoro a mano, per tagliare le cause più frequenti
    warning_ops: dict[str, list[str]] = Field(default_factory=dict)
    cost_usd: float = 0.0
    tokens: int = 0
    cache_read_tokens: int = 0  # token di input riletti dalla cache (prompt caching, H10)
    duration_ms: int = 0
    failure: str | None = None
    # il primo guasto tecnico del ciclo (servizio che non risponde, accesso scaduto), senza
    # testo del ciclo né dei manuali: dice perché una prova non vale (`Trial.unusable`)
    technical: str = ""
    # controlli fatti dal modello e, tra questi, quelli finiti in errore tecnico (il modello
    # non ha risposto): dicono se la prova misura qualcosa (`Trial.unusable`)
    # (None nelle prove scritte prima del 25-11: lì vale il conto dei WARNING per errore tecnico)
    model_checks: int | None = None
    model_failures: int = 0
    seen: bool = True  # errori noti a chi scrive le migliorie (vedi `KnownCycle.visto`)


class Proposal(_Strict):
    """La proposta della variante (`eval/varianti/<nome>.yaml`): cosa cambia, perché, cosa ci si
    aspetta. Vuota quando la prova gira senza variante (per esempio la base)."""

    change: str = ""
    hypothesis: str = ""
    expected: str = ""

    def __bool__(self) -> bool:
        return bool(self.change or self.hypothesis or self.expected)


class Trial(_Strict):
    """Una prova: la variante, i cicli e i loro punteggi."""

    name: str
    started_at: datetime
    proposal: Proposal = Field(default_factory=Proposal)
    model: str = ""
    knowledge_version: str = ""
    prompt_version: str = ""
    tool_version: str = ""
    cycles: list[CycleScore] = Field(default_factory=list)

    def _errors(self, seen: bool | None) -> list[CycleScore]:
        return [c for c in self.cycles if c.kind == "errori" and (seen is None or c.seen == seen)]

    @property
    def seen_total(self) -> int:
        """Errori noti e già visti (cicli con errori): trovati più mancati."""
        return sum(len(c.found) + len(c.missed) for c in self._errors(True))

    @property
    def seen_found(self) -> int:
        """Errori noti e già visti trovati."""
        return sum(len(c.found) for c in self._errors(True))

    def _unseen(self, found_only: bool, model: bool) -> int:
        """Errori mai visti (trovati, o trovati e mancati) del modello o del codice."""
        return sum(
            generalizes(text) == model
            for c in self._errors(False)
            for text in _known_texts(c, found_only)
        )

    @property
    def unseen_total(self) -> int:
        """Errori mai visti che deve trovare il modello (copie cieche dei tipi in
        `MODEL_KINDS`, gruppo nascosto): misurano la generalizzazione."""
        return self._unseen(found_only=False, model=True)

    @property
    def unseen_found(self) -> int:
        """Errori mai visti trovati dal modello (vedi `unseen_total`)."""
        return self._unseen(found_only=True, model=True)

    def unseen_ops(self) -> set[tuple[str, str]]:
        """Le operazioni (impronta, numero) con un errore mai visto trovato dal modello."""
        return {
            (c.fingerprint, f.op)
            for c in self._errors(False)
            for f in c.found
            if generalizes(f.known)
        }

    @property
    def code_unseen_total(self) -> int:
        """Errori mai visti dei tipi che trova il codice con la stessa regola che li ha messi:
        dicono solo che non si è rotto niente, non che la v2 generalizza."""
        return self._unseen(found_only=False, model=False)

    @property
    def code_unseen_found(self) -> int:
        """Errori mai visti trovati dal codice (vedi `code_unseen_total`)."""
        return self._unseen(found_only=True, model=False)

    @property
    def known_total(self) -> int:
        """Tutti gli errori noti dei cicli con errori: trovati più mancati."""
        return sum(len(c.found) + len(c.missed) for c in self._errors(None))

    @property
    def known_found(self) -> int:
        """Tutti gli errori noti trovati."""
        return sum(len(c.found) for c in self._errors(None))

    @property
    def false_errors(self) -> int:
        """ERRATO nei cicli giusti: falsi errori."""
        return sum(len(c.extra) for c in self.cycles if c.kind == "giusto")

    @property
    def pending_errors(self) -> int:
        """ERRATO su operazioni in attesa di una risposta delle persone: non contano."""
        return sum(len(c.pending) for c in self.cycles)

    @property
    def extra_errors(self) -> int:
        """ERRATO da verificare: nei cicli con errori fuori lista e nei cicli veri."""
        return sum(len(c.extra) for c in self.cycles if c.kind != "giusto")

    @property
    def real_errors(self) -> int:
        """La parte di `extra_errors` nei cicli veri (non rivisti)."""
        return sum(len(c.extra) for c in self.cycles if c.kind == "vero")

    @property
    def real_cycles(self) -> int:
        """Quanti cicli veri (non rivisti) ha la prova."""
        return sum(1 for c in self.cycles if c.kind == "vero")

    @property
    def cycle_set(self) -> str:
        """Impronta dell'insieme dei cicli: si confrontano solo prove sugli stessi cicli."""
        names = ",".join(sorted(c.fingerprint for c in self.cycles))
        return hashlib.sha256(names.encode()).hexdigest()[:6]

    @property
    def cost_usd(self) -> float:
        return sum(c.cost_usd for c in self.cycles)

    @property
    def tokens(self) -> int:
        return sum(c.tokens for c in self.cycles)

    @property
    def cache_read_tokens(self) -> int:
        return sum(c.cache_read_tokens for c in self.cycles)

    @property
    def duration_ms(self) -> int:
        return sum(c.duration_ms for c in self.cycles)

    @property
    def failures(self) -> int:
        """Quanti cicli non sono stati eseguiti."""
        return sum(1 for c in self.cycles if c.failure)

    @property
    def model_failures(self) -> int:
        """Controlli del modello finiti in errore tecnico: il modello non ha risposto."""
        return sum(c.model_failures for c in self.cycles)

    @property
    def unusable(self) -> bool:
        """La prova non misura niente: il modello non ha risposto (accesso AWS scaduto, rete,
        quota). Il 25-11 una prova con l'accesso scaduto ha dato «costo 0.00 $» e solo
        WARNING per errore tecnico, e contava come fatta. Non vale se più di
        `MAX_TECHNICAL_SHARE` dei controlli del modello è finita in errore tecnico (almeno
        `MIN_TECHNICAL`). Gli errori tecnici del codice (un servizio, una fonte) non contano."""
        # un ciclo non eseguito non ha il conto dei controlli: non fa della prova una prova
        # vecchia (27-11: prima la regola vecchia la teneva come buona)
        if any(c.model_checks is None and c.failure is None for c in self.cycles):
            # prova scritta prima del 25-11, senza il conto dei controlli del modello: non vale
            # solo se il modello non ha letto né scritto niente (zero token). Contare tutti i
            # WARNING per errore tecnico era sbagliato: sul PC le targhe (Redshift non
            # raggiungibile) ne danno circa 8 per ciclo, e il 25-11 le prove buone del 24-11
            # sono state tolte per questo
            technical = sum(c.warnings.get("ERRORE_TECNICO", 0) for c in self.cycles)
            return self.tokens == 0 and technical >= MIN_TECHNICAL
        failures = self.model_failures
        checks = sum(c.model_checks or 0 for c in self.cycles)
        return failures >= MIN_TECHNICAL and failures > MAX_TECHNICAL_SHARE * checks

    @property
    def technical_detail(self) -> str:
        """Il primo guasto tecnico della prova, per capire perché non vale."""
        return next((c.technical for c in self.cycles if c.technical), "")

    def found_ops(self) -> set[tuple[str, str]]:
        """Le operazioni (impronta, numero) con un errore noto trovato."""
        return {(c.fingerprint, f.op) for c in self.cycles for f in c.found}

    @property
    def precision(self) -> float:
        """Errori noti trovati / tutti gli ERRATO dati sulle operazioni (1 se nessun ERRATO)."""
        given = self.known_found + self.false_errors + self.extra_errors
        return self.known_found / given if given else 1.0

    @property
    def false_ok(self) -> int:
        """Errori noti mancati dove la v2 ha detto CORRETTO: l'operatore si fida (devono essere 0)."""
        return sum(m.said.startswith("CORRETTO") for c in self.cycles for m in c.missed)

    def _clean(self) -> list[CycleScore]:
        """I cicli eseguiti senza errori noti (giusti e veri)."""
        return [c for c in self.cycles if c.kind in ("giusto", "vero") and not c.failure]

    @property
    def clean_warnings(self) -> float:
        """WARNING per ciclo senza errori noti (giusti e veri): il lavoro a mano che la v2
        lascia su un ciclo senza errori."""
        clean = self._clean()
        return sum(c.counts.get("warning", 0) for c in clean) / len(clean) if clean else 0.0

    def clean_warning_reasons(self) -> dict[str, float]:
        """WARNING per ciclo senza errori noti, per motivo, dal più frequente."""
        clean = self._clean()
        totals: dict[str, int] = {}
        for cycle in clean:
            for reason, count in cycle.warnings.items():
                totals[reason] = totals.get(reason, 0) + count
        return {
            reason: count / len(clean)
            for reason, count in sorted(totals.items(), key=lambda item: -item[1])
        }

    def clean_warning_ops(self) -> list[tuple[str, str, str, int]]:
        """MG83: i WARNING dei cicli senza errori noti per (ciclo, operazione, controllo e
        motivo), dal più frequente: quante volte compare nella prova."""
        rows: dict[tuple[str, str, str], int] = {}
        for cycle in self._clean():
            for op, reasons in cycle.warning_ops.items():
                for reason in reasons:
                    key = (cycle.fingerprint, op, reason)
                    rows[key] = rows.get(key, 0) + 1
        return [
            (fingerprint, op, reason, count)
            for (fingerprint, op, reason), count in sorted(
                rows.items(), key=lambda item: (item[0][2], item[0][0], item[0][1])
            )
        ]

    def _run(self) -> int:
        """Quanti cicli sono stati eseguiti."""
        return sum(1 for c in self.cycles if not c.failure)

    @property
    def cost_per_cycle(self) -> float:
        run = self._run()
        return self.cost_usd / run if run else 0.0

    @property
    def mean_ms(self) -> int:
        run = self._run()
        return round(self.duration_ms / run) if run else 0

    @property
    def max_ms(self) -> int:
        return max((c.duration_ms for c in self.cycles), default=0)


def _short(text: str, limit: int = _RATIONALE_CHARS) -> str:
    flat = " ".join(text.split())
    return flat if len(flat) <= limit else flat[: limit - 1] + "…"


# Una prova in cui più di questa parte dei controlli è un errore tecnico non vale (vedi
# `Trial.unusable`). Una prova normale ne ha pochi o nessuno.
MIN_TECHNICAL = 5
MAX_TECHNICAL_SHARE = 0.2
_SECRET_LIKE = (re.compile(r"arn:[^\s'\"]+"), re.compile(r"\b\d{12}\b"))


def technical_message(errors: Sequence[PipelineError]) -> str:
    """Il primo guasto, corto e senza ARN né numeri di account (finisce nelle foto)."""
    if not errors:
        return ""
    text = f"{errors[0].stage}: {errors[0].message}"
    for pattern in _SECRET_LIKE:
        text = pattern.sub("…", text)
    return text[:200]


@dataclass(frozen=True)
class _Entry:
    """Che cosa dicono gli errori noti di un ciclo."""

    kind: str  # "errori" | "giusto" | "vero" (non è negli errori noti)
    expected: dict[str, str]  # errori noti da trovare (operazione → descrizione)
    waiting: dict[str, str]  # operazioni in attesa di una risposta
    seen: bool

    @classmethod
    def of(cls, known: KnownErrors, fingerprint: str) -> "_Entry":
        entry = known.cycle(fingerprint)
        if entry is None:
            return cls("vero", {}, {}, True)
        # un errore noto in attesa (documento mancante, regola da chiedere) oggi non si può
        # trovare: resta fuori dal conto, come un ERRATO in attesa su una stampa giusta
        expected = {op: text for op, text in entry.errori.items() if op not in entry.in_attesa}
        kind = "giusto" if entry.giusto else "errori"
        return cls(kind, expected, entry.in_attesa, entry.visto)


def score_cycle(report: Report, known: KnownErrors, fingerprint: str | None = None) -> CycleScore:
    """Punteggio di un ciclo: ERRATO sulle operazioni confrontati con gli errori noti.
    `fingerprint` sostituisce l'impronta del PDF (una copia con un errore cieco ha il PDF del
    ciclo vero, ma un'impronta sua)."""
    fingerprint = (fingerprint or report.meta.pdf_sha256[:8]).lower()
    entry = _Entry.of(known, fingerprint)
    expected, waiting = entry.expected, entry.waiting
    errato: dict[str, Finding] = {}
    said: dict[str, str] = {}
    warnings: dict[str, int] = {}
    warning_ops: dict[str, list[str]] = {}
    model_checks = model_failures = 0
    for result in report.results:
        if result.decided_by == "agent":
            model_checks += 1
            model_failures += result.reason is Reason.ERRORE_TECNICO
        if result.verdict is Verdict.WARNING:
            warnings[result.reason.value] = warnings.get(result.reason.value, 0) + 1
        if result.target.kind is not TargetKind.OPERATION:
            continue
        op = op_key(result.target.label)
        if result.verdict is Verdict.WARNING:
            warning_ops.setdefault(op, []).append(f"{result.check.value}:{result.reason.value}")
        if result.verdict is Verdict.ERRATO and op not in errato:
            errato[op] = Finding(
                op=op,
                check=result.check.value,
                reason=result.reason.value,
                rationale=_short(result.rationale),
                known=expected.get(op),
            )
        if result.check is CheckName.OPERATION_DESCRIPTION:
            said[op] = f"{result.verdict.value} {result.reason.value}: {_short(result.rationale)}"
    usage = report.usage
    return CycleScore(
        fingerprint=fingerprint,
        kind=entry.kind,
        status=report.status.value,
        counts={
            "corretto": report.counts.corretto,
            "warning": report.counts.warning,
            "errato": report.counts.errato,
            "non_applicabile": report.counts.non_applicabile,
        },
        found=[errato[op] for op in sorted(errato) if op in expected],
        missed=[
            Missed(op=op, known=text, said=said.get(op, ""))
            for op, text in sorted(expected.items())
            if op not in errato
        ],
        extra=[errato[op] for op in sorted(errato) if op not in expected and op not in waiting],
        pending=[
            errato[op].model_copy(update={"known": waiting[op]})
            for op in sorted(errato)
            if op not in expected and op in waiting
        ],
        cost_usd=usage.cost_usd,
        tokens=usage.input_tokens + usage.output_tokens,
        cache_read_tokens=usage.cache_read_tokens,
        duration_ms=report.timings_ms.get("total", usage.wall_ms),
        seen=entry.seen,
        technical=technical_message(report.pipeline_errors),
        model_checks=model_checks,
        model_failures=model_failures,
        waiting=dict(waiting),
        warnings=warnings,
        warning_ops=warning_ops,
    )


def failed_cycle(fingerprint: str, known: KnownErrors, failure: str) -> CycleScore:
    """Un ciclo che la v2 non ha validato: i suoi errori noti contano come mancati."""
    entry = _Entry.of(known, fingerprint)
    return CycleScore(
        fingerprint=fingerprint,
        kind=entry.kind,
        status="non eseguito",
        missed=[Missed(op=op, known=text) for op, text in sorted(entry.expected.items())],
        failure=_short(failure),
        seen=entry.seen,
        waiting=dict(entry.waiting),
    )


def build_trial(
    name: str,
    started_at: datetime,
    reports: Sequence[Report],
    cycles: Sequence[CycleScore],
    proposal: Proposal | None = None,
) -> Trial:
    """La prova: i punteggi dei cicli, nell'ordine «con errori», giusti, sconosciuti."""
    order = {"errori": 0, "giusto": 1, "vero": 2}
    meta = reports[0].meta if reports else None
    return Trial(
        name=name,
        started_at=started_at,
        proposal=proposal or Proposal(),
        model=meta.model if meta else "",
        knowledge_version=meta.knowledge_version if meta else "",
        prompt_version=meta.prompt_version if meta else "",
        tool_version=meta.tool_version if meta else "",
        cycles=sorted(cycles, key=lambda c: (order.get(c.kind, 3), c.fingerprint)),
    )


def read_report(folder: Path) -> Report | None:
    """Il `report.json` di un ciclo già validato; None se non c'è o non si legge."""
    try:
        return Report.model_validate_json((folder / "report.json").read_text("utf-8"))
    except (OSError, ValueError):
        return None


def percent(part: int, whole: int) -> str:
    return f"{round(100 * part / whole)}%" if whole else "-"


def _seconds(ms: int) -> str:
    seconds = round(ms / 1000)
    return f"{seconds // 60} min {seconds % 60:02d} s" if seconds >= 60 else f"{seconds} s"


def _cell(text: str) -> str:
    return text.replace("|", "/").replace("\n", " ")


def error_kind(text: str | None) -> str:
    """Il tipo di un errore mai visto: `[numero_manuale] ...` → `numero_manuale`; senza
    parentesi (gruppo nascosto) → `nascosto`."""
    text = text or ""
    if text.startswith("[") and "]" in text:
        return text[1 : text.index("]")]
    return "nascosto"


def generalizes(text: str | None) -> bool:
    """Se un errore mai visto misura la generalizzazione: sì, se lo deve trovare il modello
    (gruppo nascosto e copie cieche dei tipi in `MODEL_KINDS`); no per i tipi in `CODE_KINDS`,
    che il codice trova con la stessa regola che li ha messi."""
    return error_kind(text) not in CODE_KINDS


def _known_texts(cycle: CycleScore, found_only: bool = False) -> list[str | None]:
    """Le descrizioni degli errori noti del ciclo: i trovati e, se non `found_only`, i mancati."""
    texts: list[str | None] = [f.known for f in cycle.found]
    return texts if found_only else texts + [m.known for m in cycle.missed]


def unseen_by_kind(trial: Trial) -> dict[str, tuple[int, int]]:
    """Tipo → (trovati, totali) degli errori mai visti."""
    counts: dict[str, list[int]] = {}
    for cycle in trial.cycles:
        if cycle.kind != "errori" or cycle.seen:
            continue
        for text in _known_texts(cycle, found_only=True):
            counts.setdefault(error_kind(text), [0, 0])[0] += 1
        for text in _known_texts(cycle):
            counts.setdefault(error_kind(text), [0, 0])[1] += 1
    return {kind: (found, total) for kind, (found, total) in sorted(counts.items())}


def _answer(missed: Missed) -> str:
    """Che cosa ha detto la v2 su un errore mancato, solo esito e motivo (senza spiegazione)."""
    return missed.said.split(":", 1)[0].strip()


def unseen_answers(trial: Trial) -> dict[str, str]:
    """Tipo → cosa ha risposto la v2 sugli errori mai visti mancati, solo esito e motivo
    contati (per esempio «CORRETTO 12, WARNING EVIDENZA_NON_TROVATA 4»): dice perché li manca
    senza dire quali sono."""
    answers: dict[str, dict[str, int]] = {}
    for cycle in trial.cycles:
        if cycle.kind != "errori" or cycle.seen:
            continue
        for missed in cycle.missed:
            said = "ciclo non eseguito" if cycle.failure else _answer(missed) or "nessun esito"
            bucket = answers.setdefault(error_kind(missed.known), {})
            bucket[said] = bucket.get(said, 0) + 1
    return {
        kind: ", ".join(f"{said} {n}" for said, n in sorted(counts.items(), key=lambda i: -i[1]))
        for kind, counts in answers.items()
    }


WARNING_MEANING = {
    "TARGA_SCONOSCIUTA": "targa non trovata tra le macchine (sul PC Redshift non si raggiunge: "
    "esce sempre)",
    "FONTE_ASSENTE": "il manuale o il task citato non è nella conoscenza",
    "EVIDENZA_NON_TROVATA": "il modello non ha trovato nel testo la frase che decide",
    "GIUDIZIO_INSTABILE": "un ERRATO non confermato dalle sessioni di conferma",
    "CITAZIONE_NON_VERIFICATA": "la citazione del modello non è nel file",
    "DATO_INCERTO": "voce incerta nell'indice della conoscenza",
    "RIFERIMENTO_AMBIGUO": "il riferimento porta a più documenti",
    "VERSIONE_DIVERSA": "il ciclo cita una revisione diversa del manuale",
    "ESTRAZIONE_NON_CONFERMATA": "il valore letto non compare nel PDF",
    "ERRORE_TECNICO": "un servizio non ha risposto",
    "BUDGET_ESAURITO": "la sessione ha finito i passi o il tempo",
    "DR_NON_VERIFICATA": "DR senza serial number o condition",
    "SCHEDA_FORSE_MANCANTE": "processo speciale senza scheda di processo",
    "SCHEDA_TIPO_DA_GUARDARE": "scheda locale con task del pezzo intero, o il contrario",
    "FIGURA_DIVERSA": "ciclo EJ200 e documento citano due figure con numeri diversi",
    "MANUALE_DIVERSO_DALLA_FONTE": "l'operazione cita un manuale diverso da quello del ciclo",
    "LINGUE_DA_GUARDARE": "lo stesso punto dell'elenco diverso tra le due lingue",
    "CODICE_IN_ALTRO_DOCUMENTO": "codice EJ200 non nel documento citato, ma in un'altra "
    "pubblicazione del catalogo",
    "CODICE_NON_NELLA_RN": "un codice EJ200 non è nella RN che l'operazione nomina",
    "RN_PER_ALTRO_PN": "nessuna RN del ciclo EJ200 ha il P/N della stampa",
    "MARCATURA_NON_RICHIESTA": "il ciclo EJ200 marca il pezzo, la RDR dice di no",
    "MARCATURA_NON_LETTA": "non si legge se la RDR chiede la marcatura",
}


def _render_warnings(trial: Trial) -> list[str]:
    """Da dove vengono i WARNING sui cicli senza errori noti: dice quali si tolgono con la
    conoscenza (manuali), quali sono del PC (targhe) e quali sono dubbi del modello."""
    reasons = trial.clean_warning_reasons()
    if not reasons:
        return []
    return [
        "## WARNING per motivo (cicli senza errori noti)",
        "",
        "| Motivo | Per ciclo | Cosa vuol dire |",
        "|---|---|---|",
        *(
            f"| `{reason}` | {per_cycle:.1f} | {WARNING_MEANING.get(reason, '-')} |"
            for reason, per_cycle in reasons.items()
        ),
        "",
    ]


def _render_proposal(proposal: Proposal) -> list[str]:
    """La proposta in cima al report: così risultati e motivo della prova stanno insieme."""
    if not proposal:
        return [
            "## La proposta",
            "",
            "Nessuna variante: le impostazioni di `--config`, così come sono.",
            "",
        ]
    rows = (
        ("Cosa cambia", proposal.change),
        ("Perché (ipotesi)", proposal.hypothesis),
        ("Cosa ci si aspetta", proposal.expected),
    )
    return [
        "## La proposta",
        "",
        "| | |",
        "|---|---|",
        *(f"| {label} | {_cell(text or '-')} |" for label, text in rows),
        "",
        "La decisione (si tiene o no) è nel riepilogo; le considerazioni in `docs/MEMORIA.md`.",
        "",
    ]


def render_trial(trial: Trial) -> str:
    """Il report di una prova, da leggere."""
    when = trial.started_at.strftime("%d-%m-%Y %H:%M")
    lines = [
        f"# Prova «{trial.name}» del {when}",
        "",
        f"Modello `{trial.model or '-'}` · prompt `{trial.prompt_version or '-'}` · "
        f"v2 `{trial.tool_version or '-'}` · conoscenza `{trial.knowledge_version or '-'}`",
        "",
        *_render_proposal(trial.proposal),
        "## Punteggio",
        "",
        "Tre numeri da leggere separati: non si sommano, misurano cose diverse.",
        "",
        "| Misura | Valore | Cosa dice |",
        "|---|---|---|",
        f"| **Errori visti trovati** | **{trial.seen_found} su {trial.seen_total}** "
        f"({percent(trial.seen_found, trial.seen_total)}) | gli errori noti che oggi si "
        "possono trovare (quelli in attesa sono a parte) |",
        f"| **Errori mai visti trovati (modello)** | **{trial.unseen_found} su "
        f"{trial.unseen_total}** ({percent(trial.unseen_found, trial.unseen_total)}) | "
        "errori che nessuno ha usato per scrivere le migliorie: se la v2 **generalizza** |",
        f"| **Falsi errori nei cicli giusti** | **{trial.false_errors}** | ERRATO su una stampa "
        "senza errori: deve essere 0 |",
        f"| Controlli del codice | {trial.code_unseen_found} su {trial.code_unseen_total} "
        f"({percent(trial.code_unseen_found, trial.code_unseen_total)}) | copie cieche che il "
        "codice trova con la stessa regola che le ha fatte: solo un controllo che non si rompe "
        "niente |",
        f"| Tutti insieme | {trial.known_found} su {trial.known_total} | solo per contare: "
        "mescola cose diverse |",
        f"| ERRATO in attesa di una risposta delle persone (non contano) | "
        f"{trial.pending_errors} |",
        f"| ERRATO da verificare (fuori lista; nei {trial.real_cycles} cicli veri: "
        f"{trial.real_errors}) | {trial.extra_errors} |",
        f"| Precisione (trovati / tutti gli ERRATO) | {round(100 * trial.precision)}% |",
        f"| WARNING per ciclo senza errori noti (giusti e veri) | {trial.clean_warnings:.1f} |",
        f"| Cicli non eseguiti | {trial.failures} |",
        f"| Costo per ciclo | {trial.cost_per_cycle:.4f} $ |",
        f"| Tempo per ciclo (medio / il più lento) | {_seconds(trial.mean_ms)} / "
        f"{_seconds(trial.max_ms)} |",
        f"| Costo | {trial.cost_usd:.2f} $ |",
        f"| Token (input + output) | {trial.tokens:,}".replace(",", ".") + " |",
        f"| Token di input riletti dalla cache (a parte; costano circa un decimo) | "
        f"{trial.cache_read_tokens:,}".replace(",", ".")
        + " |",
        f"| Tempo totale | {_seconds(trial.duration_ms)} |",
        "",
        *_render_warnings(trial),
        *_render_reasons(trial),
        *_render_cycles(trial),
        *_render_unseen(trial),
        *_render_known(trial),
        *_render_extra(trial),
    ]
    failed = [c for c in trial.cycles if c.failure]
    if failed:
        lines += ["", "## Cicli non eseguiti", ""]
        lines += [f"- {c.fingerprint}: {_cell(c.failure or '')}" for c in failed]
    return "\n".join(lines) + "\n"


def _hidden(cycle: CycleScore) -> bool:
    """Un ciclo con un errore mai visto: nel report solo i conteggi."""
    return cycle.kind == "errori" and not cycle.seen


def _render_reasons(trial: Trial) -> list[str]:
    reasons = Counter(finding.reason for cycle in trial.cycles for finding in cycle.found)
    if not reasons:
        return []
    found = ", ".join(f"`{reason}` {count}" for reason, count in sorted(reasons.items()))
    return [f"**Come li ha trovati:** {found}", ""]


def _render_cycles(trial: Trial) -> list[str]:
    """La tabella dei cicli; quelli con errori mai visti in una riga sola, con i totali."""
    lines = [
        "## Ciclo per ciclo",
        "",
        "| Ciclo | Tipo | Esito | Corretti / warning / errati / N.A. | Trovati | Mancati | "
        "ERRATO in più | Costo | Tempo |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    hidden = [c for c in trial.cycles if _hidden(c)]
    for c in trial.cycles:
        if _hidden(c):
            continue
        counts = (
            f"{c.counts.get('corretto', 0)} / {c.counts.get('warning', 0)} / "
            f"{c.counts.get('errato', 0)} / {c.counts.get('non_applicabile', 0)}"
            if c.counts
            else "-"
        )
        lines.append(
            f"| {c.fingerprint} | {c.kind} | {c.status} | {counts} | "
            f"{', '.join(f.op for f in c.found) or '-'} | "
            f"{', '.join(m.op for m in c.missed) or '-'} | "
            f"{', '.join(f.op for f in c.extra) or '-'} | {c.cost_usd:.2f} $ | "
            f"{_seconds(c.duration_ms)} |"
        )
    if hidden:
        lines.append(
            f"| {len(hidden)} copie con errori mai visti | errori | - | - | - | - | - | "
            f"{sum(c.cost_usd for c in hidden):.2f} $ | "
            f"{_seconds(sum(c.duration_ms for c in hidden))} |"
        )
    return lines


def _render_unseen(trial: Trial) -> list[str]:
    by_kind = unseen_by_kind(trial)
    if not by_kind:
        return []
    answers = unseen_answers(trial)
    return [
        "",
        "## Errori mai visti, per tipo",
        "",
        "Solo i conteggi: quali sono non si mostra, così chi scrive le migliorie non li "
        "impara. Se gli errori visti sono trovati molto più spesso di questi, la v2 ha "
        "imparato la lista e non generalizza. Le migliorie si scelgono sui tipi «modello» "
        "trovati peggio; i tipi «codice» li trova il codice con la stessa regola che li ha "
        "messi: servono solo a vedere che non si rompe niente.",
        "",
        "| Tipo | Chi lo deve trovare | Trovati | Cosa ha risposto la v2 sui mancati |",
        "|---|---|---|---|",
        *(
            f"| {kind} | {'modello' if kind not in CODE_KINDS else 'codice'} | "
            f"{found} su {total} ({percent(found, total)}) | {answers.get(kind, '-')} |"
            for kind, (found, total) in by_kind.items()
        ),
    ]


def _render_known(trial: Trial) -> list[str]:
    lines = [
        "",
        "## Errori noti",
        "",
        "| Ciclo | Op | Errore | Trovato | Come / cosa ha detto la v2 |",
        "|---|---|---|---|---|",
    ]
    for c in trial.cycles:
        if _hidden(c):
            continue
        for f in c.found:
            lines.append(
                f"| {c.fingerprint} | {f.op} | {_cell(f.known or '')} | **sì** | "
                f"`{f.reason}` ({f.check}) |"
            )
        for m in c.missed:
            lines.append(
                f"| {c.fingerprint} | {m.op} | {_cell(m.known)} | no | {_cell(m.said) or '-'} |"
            )
    return lines


def _render_extra(trial: Trial) -> list[str]:
    extra = [(c, f) for c in trial.cycles if not _hidden(c) for f in c.extra]
    if not extra:
        return []
    return [
        "",
        "## ERRATO in più",
        "",
        "Nei cicli giusti sono **falsi errori**; nei cicli con errori sono da guardare (un "
        "errore vero non messo nella lista, o un falso errore); nei cicli veri (stampe in "
        "uso, non rivisti) sono quasi sempre falsi errori: si guardano e, se l'errore c'è "
        "davvero, il ciclo va in `eval/errori-noti.yaml`.",
        "",
        "| Ciclo | Tipo | Op | Controllo | Motivo | Spiegazione (inizio) |",
        "|---|---|---|---|---|---|",
        *(
            f"| {c.fingerprint} | {c.kind} | {f.op} | {f.check} | `{f.reason}` | "
            f"{_cell(f.rationale)} |"
            for c, f in extra
        ),
    ]


def write_trial(trial: Trial, folder: Path) -> None:
    """Il file della prova si scrive accanto e poi si rinomina: una campagna in un altro
    terminale che legge la cartella in quel momento non trova mai un file a metà."""
    folder.mkdir(parents=True, exist_ok=True)
    (folder / TRIAL_REPORT).write_text(render_trial(trial), "utf-8")
    partial = folder / f"{TRIAL_FILE}.scrittura"
    partial.write_text(trial.model_dump_json(indent=2), "utf-8")
    partial.replace(folder / TRIAL_FILE)


def _read_trials(paths: Iterable[Path]) -> Iterator[tuple[Path, Trial]]:
    """Le prove che si leggono. Un file che non si legge (scritto a metà da una versione
    vecchia, rovinato) si salta invece di fermare tutto."""
    for path in paths:
        try:
            trial = Trial.model_validate_json(path.read_text("utf-8"))
        except (OSError, ValueError):
            continue
        yield path, trial


def trial_folders(root: Path) -> list[tuple[Path, Trial]]:
    """Le prove valide della cartella con la loro cartella, dalla più vecchia. Una prova in cui
    il modello non ha risposto (`Trial.unusable`) si salta: non misura niente."""
    found = [
        (path.parent, trial)
        for path, trial in _read_trials(root.glob(f"*/{TRIAL_FILE}"))
        if not trial.unusable
    ]
    return sorted(found, key=lambda item: item[1].started_at)


def load_trials(root: Path) -> list[Trial]:
    """Tutte le prove valide della cartella, dalla più vecchia (`trial_folders`)."""
    return [trial for _, trial in trial_folders(root)]


def rescore_trials(root: Path, known: KnownErrors) -> int:
    """Ricalcola, nelle prove già fatte, il punteggio dei cicli che sono negli errori noti,
    dal loro `report.json`: serve quando la lista degli errori noti cambia (27-11: errori
    trovati nel testo delle stampe). Gli altri cicli (copie cieche, gruppo nascosto, cicli
    veri) tengono il punteggio e prendono solo i WARNING per operazione (MG83, 28-11); i cicli
    non eseguiti restano come sono. Restituisce quanti punteggi sono cambiati."""
    changed = 0
    for path, trial in _read_trials(sorted(root.glob(f"*/{TRIAL_FILE}"))):
        cycles: list[CycleScore] = []
        for cycle in trial.cycles:
            new = cycle
            report = read_report(path.parent / cycle.fingerprint)
            if report is not None and known.cycle(cycle.fingerprint) is not None:
                new = score_cycle(report, known, cycle.fingerprint)
            elif report is not None:
                # copie cieche e cicli veri: il punteggio resta (gli errori delle copie cieche
                # non sono in questa lista); si aggiungono solo i WARNING per operazione (MG83)
                ops = score_cycle(report, KnownErrors(cicli={}), cycle.fingerprint).warning_ops
                new = cycle.model_copy(update={"warning_ops": ops})
            changed += new != cycle
            cycles.append(new)
        if cycles != trial.cycles:
            write_trial(trial.model_copy(update={"cycles": cycles}), path.parent)
    return changed


def unusable_trials(root: Path) -> list[Path]:
    """Le cartelle delle prove in cui il modello non ha risposto: la campagna le toglie e le
    rifà."""
    paths = sorted(root.glob(f"*/{TRIAL_FILE}"))
    return [path.parent for path, trial in _read_trials(paths) if trial.unusable]


# --- Metriche e scelta della variante migliore -------------------------------------------
#
# Una *variante* è l'insieme delle prove con lo stesso nome (le ripetizioni). Regole, in ordine:
# 1. scartata se dà anche un solo falso errore nei cicli giusti, se un ciclo non è eseguito, se
#    un ciclo supera `MAX_CYCLE_MS` (il frontend aspetta 11 minuti) o se costa per ciclo più di
#    `MAX_COST_RATIO` volte la base;
# 2. servono almeno `MIN_REPETITIONS` prove: il modello non risponde sempre uguale;
# 3. classifica: errori trovati in tutte le ripetizioni (stabili), poi il minimo e la media dei
#    trovati, poi meno ERRATO da verificare, meno WARNING per ciclo senza errori noti, meno costo, meno tempo;
# 4. si tiene se è valida, ripetuta abbastanza, non dà più falsi OK della base (28-11: errori
#    noti detti CORRETTO), non perde errori stabili né mai visti e: trova
#    più errori stabili della base, oppure trova gli stessi e fa risparmiare davvero (costo
#    almeno `MIN_COST_SAVING` in meno, tempo almeno `MIN_TIME_SAVING` in meno, almeno
#    `MIN_WARNING_SAVING` WARNING per ciclo in meno). Con gli stessi errori e differenze più
#    piccole è «pari alla base»: con 2 prove sono rumore (24-11: quattro varianti «si tenevano»
#    per 0,2 WARNING o 3% di costo). La scelta migliore è la prima valida della classifica.

MIN_REPETITIONS = 2
MIN_COST_SAVING = 0.10
MIN_TIME_SAVING = 0.20
MIN_WARNING_SAVING = 1.0
MAX_CYCLE_MS = 10 * 60 * 1000
MAX_COST_RATIO = 2.0
BASE_NAME = "base"
BASELINE_NAME = "baseline"  # la variante radice: la base quando non ci sono prove «base»


class Variant(_Strict):
    """Le prove di una variante messe insieme, per la classifica e la decisione."""

    name: str
    repetitions: int
    known_total: int
    stable: int
    unseen_total: int = 0
    unseen_stable: int = 0  # errori mai visti trovati in tutte le ripetizioni
    found_min: int
    found_mean: float
    false_errors: int
    # errori noti mancati con CORRETTO, in media per prova (28-11): non devono crescere
    false_ok: float = 0.0
    extra_max: int
    precision_min: float
    clean_warnings: float
    cost_per_cycle: float
    mean_ms: int
    max_ms: int
    failures: int
    decision: str = ""
    proposal: Proposal = Field(default_factory=Proposal)

    def rank_key(self) -> tuple[float, ...]:
        """Più grande = migliore."""
        return (
            self.stable,
            self.found_min,
            self.found_mean,
            -self.extra_max,
            -round(self.clean_warnings, 1),
            -round(self.cost_per_cycle, 2),
            -self.mean_ms,
        )

    def exclusion(self, base: "Variant | None") -> str | None:
        if self.false_errors:
            return f"{self.false_errors} falsi errori nei cicli giusti"
        if self.failures:
            return f"{self.failures} cicli non eseguiti"
        if self.max_ms > MAX_CYCLE_MS:
            return f"un ciclo dura {_seconds(self.max_ms)} (massimo {_seconds(MAX_CYCLE_MS)})"
        if (
            base is not None
            and base.cost_per_cycle > 0
            and self.cost_per_cycle > MAX_COST_RATIO * base.cost_per_cycle
        ):
            return f"costa più di {MAX_COST_RATIO:g} volte la base per ciclo"
        return None


REFERENCE_FILE = "riferimento.txt"


def load_reference(folder: Path) -> str:
    """La variante con cui si confrontano le altre: la base, oppure quella scritta in
    `riferimento.txt` nella cartella delle prove (la campagna lo scrive dal suo campo
    `riferimento`, 28-11: le prove della base erano fatte con il codice di prima, quelle di
    `quasi_finale` con il codice di oggi)."""
    try:
        name = (folder / REFERENCE_FILE).read_text("utf-8").strip()
    except OSError:
        return BASE_NAME
    return name.casefold() or BASE_NAME


def build_variants(trials: Sequence[Trial], reference: str = BASE_NAME) -> list[Variant]:
    """Le varianti (prove con lo stesso nome), in classifica, con la decisione rispetto alla
    base (o alla variante `reference`)."""
    groups: dict[str, list[Trial]] = {}
    for trial in trials:
        groups.setdefault(trial.name.strip().casefold(), []).append(trial)
    variants = [_aggregate(group) for group in groups.values()]
    base = next((v for v in variants if v.name.casefold() == reference.casefold()), None)
    if base is None and reference.casefold() == BASE_NAME:
        # Senza prove «base» vale la variante radice `baseline` (prove con --variante, MG105).
        base = next((v for v in variants if v.name.casefold() == BASELINE_NAME), None)
    variants.sort(key=lambda v: v.rank_key(), reverse=True)
    for variant in variants:
        variant.decision = _decide(variant, base)
    return variants


def _aggregate(group: list[Trial]) -> Variant:
    """Le ripetizioni di una variante messe insieme (la decisione si aggiunge dopo)."""
    count = len(group)
    return Variant(
        name=group[-1].name,
        repetitions=count,
        known_total=max(t.known_total for t in group),
        stable=len(set.intersection(*(t.found_ops() for t in group))),
        unseen_total=max(t.unseen_total for t in group),
        unseen_stable=len(set.intersection(*(t.unseen_ops() for t in group))),
        found_min=min(t.known_found for t in group),
        found_mean=sum(t.known_found for t in group) / count,
        false_errors=sum(t.false_errors for t in group),
        false_ok=sum(t.false_ok for t in group) / count,
        extra_max=max(t.extra_errors for t in group),
        precision_min=min(t.precision for t in group),
        clean_warnings=sum(t.clean_warnings for t in group) / count,
        cost_per_cycle=sum(t.cost_per_cycle for t in group) / count,
        mean_ms=round(sum(t.mean_ms for t in group) / count),
        max_ms=max(t.max_ms for t in group),
        failures=sum(t.failures for t in group),
        proposal=next((t.proposal for t in reversed(group) if t.proposal), Proposal()),
    )


def _decide(variant: Variant, base: Variant | None) -> str:
    """La decisione a parole, con le regole scritte sopra; comincia sempre con «scartata», «da
    ripetere», «riferimento», «valida», «si tiene» o «non si tiene»."""
    reason = variant.exclusion(base)
    if reason:
        return f"scartata: {reason}"
    if variant.repetitions < MIN_REPETITIONS:
        return f"da ripetere ({variant.repetitions} prova su {MIN_REPETITIONS})"
    if variant is base or base is None:
        return "riferimento" if variant is base else "valida (manca la base)"
    if variant.false_ok > base.false_ok + 1e-9:
        return (
            f"non si tiene: falsi OK {variant.false_ok:.1f} a prova contro "
            f"{base.false_ok:.1f} della base"
        )
    if variant.stable < base.stable:
        return f"non si tiene: errori stabili {variant.stable} contro {base.stable} della base"
    if variant.unseen_stable < base.unseen_stable:
        return (
            f"non si tiene: errori mai visti {variant.unseen_stable} contro "
            f"{base.unseen_stable} della base (non generalizza)"
        )
    if variant.stable > base.stable:
        return f"si tiene: più errori stabili ({variant.stable} contro {base.stable})"
    savings = _savings(variant, base)
    if savings and variant.found_min >= base.found_min:
        return f"si tiene: stessi errori, {savings}"
    return "non si tiene: pari alla base (differenze piccole, dentro il rumore)"


def _savings(variant: Variant, base: Variant) -> str:
    """Il risparmio vero rispetto alla base, a parole; vuoto se non ce n'è."""
    found: list[str] = []
    if base.cost_per_cycle > 0 and variant.cost_per_cycle <= (1 - MIN_COST_SAVING) * (
        base.cost_per_cycle
    ):
        found.append(f"costo -{1 - variant.cost_per_cycle / base.cost_per_cycle:.0%}")
    if base.mean_ms > 0 and variant.mean_ms <= (1 - MIN_TIME_SAVING) * base.mean_ms:
        found.append(f"tempo -{1 - variant.mean_ms / base.mean_ms:.0%}")
    if variant.clean_warnings <= base.clean_warnings - MIN_WARNING_SAVING:
        found.append(f"WARNING per ciclo -{base.clean_warnings - variant.clean_warnings:.1f}")
    return ", ".join(found)


def best_variant(variants: Sequence[Variant]) -> Variant | None:
    """La prima della classifica che si tiene (o la base, se nessuna la batte)."""
    for variant in variants:
        if variant.decision.startswith(("si tiene", "riferimento", "valida")):
            return variant
    return None


METRICS_HELP = (
    "**Metriche.** *Trovati*: errori noti segnati ERRATO (su "
    "`eval/errori-noti.yaml`). *Stabili*: trovati in tutte le ripetizioni. *Falsi errori*: "
    "ERRATO nelle stampe giuste (deve essere 0). *Da verificare*: ERRATO fuori dalla lista "
    "(nei cicli con errori e nei cicli veri). *Precisione*: trovati / tutti gli ERRATO. *Warning per ciclo senza errori*: "
    "lavoro a mano lasciato su un ciclo giusto o vero. *Costo* e *tempo* per ciclo.\n\n"
    "**Regola di scelta.** Scartata con un falso errore, un ciclo non eseguito, un ciclo oltre "
    f"{MAX_CYCLE_MS // 60000} minuti o un costo per ciclo oltre {MAX_COST_RATIO:g} volte la "
    f"base; servono almeno {MIN_REPETITIONS} prove con lo stesso nome. Classifica: stabili, "
    "trovati (minimo, poi media), meno da verificare, meno warning per ciclo senza errori noti, meno "
    "costo, meno tempo. Si tiene se non perde errori stabili, né errori **mai visti per il "
    "modello** (copie cieche che deve trovare il modello e gruppo nascosto: dicono se la v2 "
    "generalizza o ha imparato la lista) e trova più errori stabili della base, oppure gli "
    f"stessi con un risparmio vero (costo almeno {MIN_COST_SAVING:.0%} in meno, tempo almeno "
    f"{MIN_TIME_SAVING:.0%} in meno, almeno {MIN_WARNING_SAVING:g} WARNING per ciclo in meno). "
    "Con gli stessi errori e differenze più piccole è «pari alla base»: con 2 prove è rumore."
)


def _baseline(trials: Sequence[Trial], index: int) -> Trial | None:
    """La prova di confronto: l'ultima «base» prima di questa, altrimenti la prima."""
    before = trials[:index]
    bases = [t for t in before if t.name.casefold().startswith("base")]
    if bases:
        return bases[-1]
    return trials[0] if index > 0 else None


def _by_name(trials: Sequence[Trial]) -> dict[str, list[Trial]]:
    """Le prove per nome (esatto), nell'ordine in cui il nome compare la prima volta."""
    groups: dict[str, list[Trial]] = {}
    for trial in trials:
        groups.setdefault(trial.name, []).append(trial)
    return groups


def _render_control_metrics(trials: Sequence[Trial]) -> list[str]:
    """Metriche per vedere se il sistema funziona davvero, oltre agli errori trovati (27-11
    notte, chieste dall'utente). Per variante, su tutte le sue prove; solo conteggi."""
    lines = [
        "",
        "## Metriche di controllo",
        "",
        "- **Falsi OK**: errori noti mancati dove la v2 ha detto CORRETTO. Sono i più pericolosi:"
        " l'operatore si fida. Devono essere 0.",
        "- **Mancati come WARNING / N/A**: errori noti mancati, ma con un avviso o «non "
        "applicabile»: l'operatore li guarda comunque (WARNING) o no (N/A).",
        "- **Esiti decisi**: nei cicli giusti e veri, la parte dei controlli con OK o ERRATO; il "
        "resto è lavoro a mano (WARNING, N/A).",
        "- **Errori tecnici**: controlli del modello finiti senza risposta (rete, servizio).",
        f"- **Ciclo peggiore**: il più lento e il più caro (il limite è {MAX_CYCLE_MS // 60000} minuti e 0,05 $).",
        "",
        "| Variante | Falsi OK | Mancati come WARNING | Mancati come N/A | Esiti decisi | "
        "Errori tecnici | Ciclo più lento | Ciclo più caro |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for name, runs in _by_name(trials).items():
        missed = [m for t in runs for c in t.cycles for m in c.missed]

        def said(verdict: str, items: list[Missed] = missed) -> int:
            return sum(m.said.startswith(verdict) for m in items)

        clean = [c for t in runs for c in t.cycles if c.kind in ("giusto", "vero")]
        total = sum(sum(c.counts.values()) for c in clean)
        decided = sum(c.counts.get("corretto", 0) + c.counts.get("errato", 0) for c in clean)
        checks = sum(c.model_checks or 0 for t in runs for c in t.cycles)
        failures = sum(c.model_failures for t in runs for c in t.cycles)
        cycles = [c for t in runs for c in t.cycles]
        slowest = max((c.duration_ms for c in cycles), default=0)
        dearest = max((c.cost_usd for c in cycles), default=0.0)
        lines.append(
            f"| {_cell(name)} | {said('CORRETTO')} su {len(missed)} | {said('WARNING')} | "
            f"{said('NON_APPLICABILE')} | {100 * decided / total if total else 0:.0f}% | "
            f"{failures} su {checks} | {_seconds(slowest)} | {dearest:.3f} $ |"
        )
    return lines


def _render_to_check(trials: Sequence[Trial]) -> list[str]:
    """Gli ERRATO fuori dalla lista (cicli veri e cicli con errori), operazione per operazione:
    in quante prove di ogni variante. Solo impronta, operazione e motivo, senza testo: la
    tabella si fotografa e una persona guarda quelle operazioni sul ciclo (25-11: sul grande
    `elementi_e_lingue` ne dava 4 contro 2 della base, e non si sapeva quali)."""
    groups = _by_name(trials)
    found: dict[tuple[str, str, str], dict[str, int]] = {}
    reasons: dict[tuple[str, str, str], set[str]] = {}
    for trial in trials:
        for cycle in trial.cycles:
            if cycle.kind == "giusto":
                continue  # sono i falsi errori, nella sezione sopra
            for finding in cycle.extra:
                key = (cycle.fingerprint, cycle.kind, finding.op)
                counts = found.setdefault(key, {})
                counts[trial.name] = counts.get(trial.name, 0) + 1
                reasons.setdefault(key, set()).add(finding.reason)
    lines = [
        "",
        "## ERRATO da verificare",
        "",
        "ERRATO fuori dalla lista degli errori noti, nei cicli veri e nei cicli con errori: "
        "possono essere errori veri che nessuno conosceva o falsi errori. Si guardano sul ciclo "
        "(per variante: in quante delle sue prove). Il motivo dice quale controllo lo dà.",
        "",
    ]
    if not found:
        return [*lines, "Nessuno."]
    lines += [
        "| Ciclo | Tipo | Op | Motivo | " + " | ".join(_cell(n) for n in groups) + " |",
        "|---|---|---|---|" + "---|" * len(groups),
    ]
    for (fingerprint, kind, op), counts in sorted(found.items()):
        cells = " | ".join(
            f"{counts[n]} su {len(runs)}" if counts.get(n) else "-" for n, runs in groups.items()
        )
        why = ", ".join(f"`{r}`" for r in sorted(reasons[fingerprint, kind, op]))
        lines.append(f"| {fingerprint} | {kind} | {op} | {why} | {cells} |")
    return lines


def render_summary(trials: Sequence[Trial], reference: str = BASE_NAME) -> str:
    """Il riepilogo di tutte le prove: tabella delle prove ed errore per errore."""
    if not trials:
        return "# Riepilogo delle prove\n\nNessuna prova.\n"
    first, last = trials[0].started_at, trials[-1].started_at
    variants = build_variants(trials, reference)
    cycle_sets = len({t.cycle_set for t in trials})
    lines = [
        "# Riepilogo delle prove",
        "",
        f"{len(trials)} prove in {len(variants)} varianti, dal {first:%d-%m-%Y %H:%M} al "
        f"{last:%d-%m-%Y %H:%M}.",
        "",
        *(
            [
                "**Attenzione:** le prove di questa cartella non sono tutte sugli stessi cicli "
                f"({cycle_sets} insiemi, colonna «Cicli»): il confronto "
                "vale solo tra prove con lo stesso insieme. Usa una cartella per insieme "
                "(`--cartella`).",
                "",
            ]
            if cycle_sets > 1
            else []
        ),
        *_render_ranking(variants),
        METRICS_HELP,
        "",
        *_render_proposals(variants),
        *_render_trials(trials),
        *_render_known_errors(trials),
        *_render_false_errors(trials),
        *_render_to_check(trials),
        *_render_control_metrics(trials),
        *_render_pending(trials),
    ]
    return "\n".join(lines) + "\n"


def _render_ranking(variants: Sequence[Variant]) -> list[str]:
    best = best_variant(variants)
    lines = [
        "## Scelta migliore",
        "",
        (
            f"**«{best.name}»**: {best.stable} errori trovati in tutte le "
            f"{best.repetitions} prove (su {best.known_total}; mai visti per il modello "
            f"{best.unseen_stable} su {best.unseen_total}), 0 falsi errori, "
            f"{best.cost_per_cycle:.4f} $ e {_seconds(best.mean_ms)} per ciclo."
            if best is not None
            else "Nessuna variante valida: mancano ripetizioni o ci sono falsi errori."
        ),
        "",
        "## Classifica delle varianti",
        "",
        "| Pos. | Variante | Prove | Stabili | Mai visti stabili | Trovati min / medio | "
        "Falsi errori | "
        "Da verificare | Precisione | Warning per ciclo senza errori | Costo per ciclo | "
        "Tempo per ciclo (max) | Decisione |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for position, v in enumerate(variants, start=1):
        lines.append(
            f"| {position} | {_cell(v.name)} | {v.repetitions} | **{v.stable}** su "
            f"{v.known_total} | {v.unseen_stable} su {v.unseen_total} | "
            f"{v.found_min} / {v.found_mean:.1f} | {v.false_errors} | "
            f"{v.extra_max} | {round(100 * v.precision_min)}% | {v.clean_warnings:.1f} | "
            f"{v.cost_per_cycle:.4f} $ | {_seconds(v.mean_ms)} ({_seconds(v.max_ms)}) | "
            f"{v.decision} |"
        )
    return [*lines, ""]


def _render_proposals(variants: Sequence[Variant]) -> list[str]:
    return [
        "## Le proposte e la decisione",
        "",
        "Cosa voleva provare ogni variante (dal suo file in `eval/varianti/`) accanto a quello "
        "che è successo. Le considerazioni si scrivono in `docs/MEMORIA.md`.",
        "",
        "| Variante | Cosa cambia | Perché (ipotesi) | Cosa ci si aspetta | Decisione |",
        "|---|---|---|---|---|",
        *(
            f"| {_cell(v.name)} | {_cell(v.proposal.change or '-')} | "
            f"{_cell(v.proposal.hypothesis or '-')} | {_cell(v.proposal.expected or '-')} | "
            f"{v.decision} |"
            for v in variants
        ),
        "",
    ]


def _render_trials(trials: Sequence[Trial]) -> list[str]:
    lines = [
        "## Le prove",
        "",
        "| Data | Prova | Cicli | Trovati | Mai visti | Falsi errori | Da verificare | "
        "Rispetto alla base | Costo | Tempo | Modello | Prompt | v2 |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for index, trial in enumerate(trials):
        base = _baseline(trials, index)
        if base is None:
            delta = "-"
        else:
            diff = trial.known_found - base.known_found
            delta = f"{diff:+d} trovati, {trial.false_errors - base.false_errors:+d} falsi"
        lines.append(
            f"| {trial.started_at:%d-%m %H:%M} | {_cell(trial.name)} | "
            f"{len(trial.cycles)} ({trial.cycle_set}) | {trial.known_found} su {trial.known_total} "
            f"({percent(trial.known_found, trial.known_total)}) | "
            f"{trial.unseen_found} su {trial.unseen_total} | {trial.false_errors} | "
            f"{trial.extra_errors} | {delta} | {trial.cost_usd:.2f} $ | "
            f"{_seconds(trial.duration_ms)} | {trial.model or '-'} | "
            f"{trial.prompt_version or '-'} | {trial.tool_version or '-'} |"
        )
    return lines


def _render_known_errors(trials: Sequence[Trial]) -> list[str]:
    """Ogni errore noto (dei cicli visti) nelle colonne delle prove, e l'esito dell'ultima."""
    lines = [
        "",
        "## Errore per errore",
        "",
        "Per ogni errore noto: in quali prove è stato trovato (✓) e in quante. Un errore trovato "
        "solo in alcune prove con la stessa versione è un giudizio instabile del modello.",
        "",
    ]
    known: dict[tuple[str, str], str] = {}
    for trial in trials:
        for cycle in trial.cycles:
            if cycle.kind != "errori" or not cycle.seen:
                continue
            pairs = [(f.op, f.known or "") for f in cycle.found]
            pairs += [(m.op, m.known) for m in cycle.missed]
            for op, text in pairs:
                known.setdefault((cycle.fingerprint, op), text)
    header = (
        "| Ciclo | Op | Errore | "
        + " | ".join(f"{i + 1}" for i in range(len(trials)))
        + " | Trovato in | Ultimo esito |"
    )
    lines += [
        "Colonne numerate come le prove della tabella sopra (1 = la più vecchia). «Ultimo "
        "esito»: che cosa ha detto la v2 su quell'operazione nell'ultima prova (solo esito e "
        "motivo): dice perché un errore viene mancato.",
        "",
        header,
        "|---|---|---|" + "---|" * len(trials) + "---|---|",
    ]
    last_said: dict[tuple[str, str], str] = {}
    for cycle in trials[-1].cycles:
        for finding in cycle.found:
            last_said[(cycle.fingerprint, finding.op)] = f"ERRATO {finding.reason}"
        for missed in cycle.missed:
            last_said[(cycle.fingerprint, missed.op)] = _answer(missed) or (
                "ciclo non eseguito" if cycle.failure else "nessun esito"
            )
    found_sets = [trial.found_ops() - trial.unseen_ops() for trial in trials]
    for (fingerprint, op), text in sorted(known.items()):
        marks = ["✓" if (fingerprint, op) in found else "·" for found in found_sets]
        count = marks.count("✓")
        lines.append(
            f"| {fingerprint} | {op} | {_cell(text)} | " + " | ".join(marks) + f" | "
            f"{count} su {len(trials)} | {last_said.get((fingerprint, op), '-')} |"
        )
    return lines


def _render_false_errors(trials: Sequence[Trial]) -> list[str]:
    false_rows = [
        (trial, cycle, finding)
        for trial in trials
        for cycle in trial.cycles
        if cycle.kind == "giusto"
        for finding in cycle.extra
    ]
    lines = ["", "## Falsi errori nei cicli giusti", ""]
    if not false_rows:
        return [*lines, "Nessuno."]
    return [
        *lines,
        "| Prova | Ciclo | Op | Motivo | Spiegazione (inizio) |",
        "|---|---|---|---|---|",
        *(
            f"| {_cell(t.name)} | {c.fingerprint} | {f.op} | `{f.reason}` | {_cell(f.rationale)} |"
            for t, c, f in false_rows
        ),
    ]


def _render_pending(trials: Sequence[Trial]) -> list[str]:
    """Le operazioni in attesa di una risposta e, per variante, in quante prove sono uscite
    ERRATO (26-11 sera: con il totale non si sapeva quale variante toglieva un falso errore)."""
    pending = sorted(
        {(c.fingerprint, f.op, f.known or "") for t in trials for c in t.cycles for f in c.pending}
        | {
            (c.fingerprint, op, why)
            for t in trials
            for c in t.cycles
            for op, why in c.waiting.items()
        }
    )
    lines = [
        "",
        "## In attesa di una risposta",
        "",
        "Operazioni che oggi non si possono giudicare (`in_attesa` negli errori noti): l'esito "
        "giusto aspetta una domanda alle persone, oppure l'errore noto si trova solo con un "
        "documento che non è nella conoscenza. Un ERRATO lì non conta né come trovato né come "
        "falso errore, e un errore noto lì non conta come mancato.",
        "",
    ]
    if not pending:
        return [*lines, "Nessuna."]
    groups = _by_name(trials)
    lines += [
        "| Ciclo | Op | Che cosa aspetta | "
        + " | ".join(f"ERRATO {_cell(n)}" for n in groups)
        + " |",
        "|---|---|---|" + "---|" * len(groups),
    ]
    for name, op, question in pending:
        cells = []
        for runs in groups.values():
            hits = sum(
                any(f.op == op for c in t.cycles if c.fingerprint == name for f in c.pending)
                for t in runs
            )
            cells.append(f"{hits} su {len(runs)}")
        lines.append(f"| {name} | {op} | {_cell(question)} | {' | '.join(cells)} |")
    return lines


def write_summary(root: Path) -> Path:
    """Riscrive `riepilogo.md` con tutte le prove della cartella."""
    path = root / SUMMARY_REPORT
    root.mkdir(parents=True, exist_ok=True)
    path.write_text(render_summary(load_trials(root), load_reference(root)), "utf-8")
    return path
