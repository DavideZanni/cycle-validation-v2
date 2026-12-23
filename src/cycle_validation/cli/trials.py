"""Comandi delle prove sui cicli (`eval ...`): scegliere i cicli, copie cieche, una prova,
la campagna, la prova senza modello, il banco, le regole finali rigiocate, il riepilogo, i
tempi, la fotografia della conoscenza e la chiamata di prova a Bedrock."""

import asyncio
import re
import shutil
from collections import Counter
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Annotated, Any

import typer
import yaml

from cycle_validation.agent.session import AgentSession, SessionRequest
from cycle_validation.cli.common import (
    build_dependencies,
    eval_app,
    fail,
    fingerprint_of,
    kind_label,
    latest_knowledge,
    pc_config,
    pdfs_in,
    pdfs_of,
    read_print_cycles,
    trial_profile,
)
from cycle_validation.config import Settings, load_profile, load_settings
from cycle_validation.domain.cycle import Cycle
from cycle_validation.domain.report import Report
from cycle_validation.errors import CycleValidationError
from cycle_validation.evaluation.blind import DESCRIPTIONS as BLIND_DESCRIPTIONS
from cycle_validation.evaluation.blind import KINDS as BLIND_KINDS
from cycle_validation.evaluation.blind import PER_CYCLE as BLIND_PER_CYCLE
from cycle_validation.evaluation.blind import blind_mutations
from cycle_validation.evaluation.campaign import REPORT as CAMPAIGN_REPORT
from cycle_validation.evaluation.campaign import (
    CampaignFile,
    Outcome,
    Step,
    done,
    folder_for,
    load_campaign,
    plan,
    render_campaign,
    write_reference,
)
from cycle_validation.evaluation.no_model import ModelFreeSession, model_free_settings
from cycle_validation.evaluation.replay import (
    extra_rules,
    false_ok_quotes,
    other_changes,
    replay_trials,
    write_replay,
)
from cycle_validation.evaluation.snapshot import snapshot_version, take_snapshot
from cycle_validation.evaluation.timing import render_cycle_times, render_trial_times, trial_times
from cycle_validation.evaluation.trials import (
    BASE_NAME,
    SUMMARY_REPORT,
    TRIAL_REPORT,
    CycleScore,
    KnownErrors,
    Proposal,
    Trial,
    build_trial,
    build_variants,
    failed_cycle,
    load_known_errors,
    load_trials,
    rescore_trials,
    score_cycle,
    unusable_trials,
    write_summary,
    write_trial,
)
from cycle_validation.evaluation.variant import Variant, load_variant
from cycle_validation.extract.from_file import FileCycleExtractor
from cycle_validation.extract.pvrm320 import parse_pvrm320
from cycle_validation.ingest.pdf import read_pdf_bytes
from cycle_validation.kb.local import load_local_knowledge
from cycle_validation.module_kind import EJ200, detect_module_kind
from cycle_validation.pipeline import RunRequest, run_validation
from cycle_validation.report.manuals import (
    CycleSeen,
    cycle_coverage,
)

DEFAULT_TRIAL_LIST = Path("runs/prove/cicli.txt")
KNOWN_ERRORS_FILE = Path("eval/errori-noti.yaml")
VARIANTS_DIR = Path("eval/varianti")


@eval_app.command("scegli")
def eval_choose(
    percorsi: Annotated[list[Path], typer.Argument(help="Cartelle (o PDF) con le stampe.")],
    knowledge: Annotated[Path, typer.Option(help="Versione della conoscenza (cartella).")],
    quanti: Annotated[
        int, typer.Option(help="Cicli nella lista, compresi quelli noti. 0 = tutti.")
    ] = 30,
    copertura: Annotated[
        float, typer.Option(help="Parte minima delle operazioni confrontabili (0-1).")
    ] = 0.8,
    attesi: Annotated[Path, typer.Option(help="YAML degli errori noti.")] = KNOWN_ERRORS_FILE,
    out: Annotated[Path, typer.Option(help="Lista dei PDF (resta sul PC).")] = DEFAULT_TRIAL_LIST,
    config: Annotated[Path | None, typer.Option(help="settings.yaml.")] = None,
) -> None:
    """Sceglie i cicli di una prova più grande (zero token): prima i cicli di `--attesi` (con
    errori e giusti), poi cicli veri civili con almeno `--copertura` delle operazioni
    confrontabili con la conoscenza, in ordine di impronta (sempre gli stessi), fino a
    `--quanti`. Scrive i percorsi in `--out`; sullo schermo solo impronte e numeri."""
    try:
        settings = load_settings(config)
        load_profile("mos", settings.paths.profiles_dir)
        known = load_known_errors(attesi)
        kb = load_local_knowledge(knowledge)
    except (CycleValidationError, OSError, ValueError) as error:
        raise fail(error) from error
    pdfs = pdfs_of(percorsi)
    cycles: dict[str, CycleSeen] = {}
    names: dict[str, list[str]] = {}
    hash_of: dict[str, str] = {}
    unread = read_print_cycles(pdfs, settings, cycles, names, hash_of)
    first: dict[str, Path] = {}
    for pdf in pdfs:
        first.setdefault(hash_of.get(str(pdf), ""), pdf)
    noted = [name for name in sorted(cycles) if known.cycle(name) is not None]
    chosen = list(noted)
    skipped = Counter[str]()
    lines: list[str] = []
    for name in sorted(cycles):
        seen = cycles[name]
        if name in noted:
            continue
        if seen.military:
            skipped["EJ200 (la sua conoscenza resta su AWS)"] += 1
            continue
        covered, total = cycle_coverage(seen, kb)
        if not total or covered / total < copertura:
            skipped["poche operazioni confrontabili"] += 1
            continue
        if quanti and len(chosen) >= quanti:
            skipped["oltre il numero richiesto"] += 1
            continue
        chosen.append(name)
        lines.append(
            f"{name} vero ({kind_label(seen.kind)}): {covered} operazioni confrontabili su {total}"
        )
    missing = [entry for entry in known.cicli if entry not in cycles]
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(str(first[name]) for name in chosen) + "\n", encoding="utf-8")
    typer.echo(
        f"Stampe: {len(pdfs)} file, cicli letti {len(cycles)}, non letti {unread}. "
        f"Scelti {len(chosen)}: noti {len(noted)}, veri {len(chosen) - len(noted)}. "
        f"Per tipo: MOS {sum(kind_label(cycles[n].kind) == 'MOS' for n in chosen)}, "
        f"DR {sum(kind_label(cycles[n].kind) == 'DR' for n in chosen)}."
    )
    for line in lines:
        typer.echo(line)
    for reason, count in sorted(skipped.items()):
        typer.echo(f"lasciati fuori ({reason}): {count}")
    if missing:
        typer.echo(f"cicli di {attesi.name} non trovati: {', '.join(sorted(missing))}")
    typer.echo(f"Lista: {out}")


def _list_entries(lists: list[Path]) -> list[tuple[Path, Path | None]]:
    """Righe dei file `--lista`: `pdf`, oppure `pdf<TAB>ciclo.json` (copia con un errore
    cieco: si valida il ciclo del JSON, il PDF serve per la testata)."""
    entries: list[tuple[Path, Path | None]] = []
    for lista in lists:
        # `utf-8-sig`: su Windows alcuni editor mettono il BOM davanti alla prima riga
        for line in lista.read_text(encoding="utf-8-sig").splitlines():
            pdf, _, cycle = line.strip().partition("\t")
            if pdf:
                entries.append((Path(pdf), Path(cycle) if cycle else None))
    return entries


@eval_app.command("muta")
def eval_blind(
    lista: Annotated[Path, typer.Option(help="PDF dei cicli veri, uno per riga (eval scegli).")],
    knowledge: Annotated[Path, typer.Option(help="Versione della conoscenza (cartella).")],
    quanti: Annotated[int, typer.Option(help="Copie con un errore cieco.")] = 60,
    seme: Annotated[int, typer.Option(help="Seme: un seme nuovo dà errori nuovi.")] = 1,
    per_ciclo: Annotated[
        int, typer.Option(help="Copie al massimo da uno stesso ciclo vero.")
    ] = BLIND_PER_CYCLE,
    attesi: Annotated[Path, typer.Option(help="YAML degli errori noti.")] = KNOWN_ERRORS_FILE,
    out: Annotated[Path, typer.Option(help="Cartella delle copie (resta sul PC).")] = Path(
        "runs/mutazioni"
    ),
    config: Annotated[Path | None, typer.Option(help="settings.yaml.")] = None,
) -> None:
    """Copie dei cicli veri con **un** errore messo dal programma (zero token): numero cambiato
    in una lingua, numero del manuale cambiato in tutte e due, negazione tolta in una lingua,
    codice di task che non esiste. Scrive in `--out` le copie (`<impronta>.json`), gli errori
    (`errori.yaml`, segnati come mai visti) e la lista per `eval prova` (`lista.txt`). Sullo
    schermo solo i conteggi per tipo: quali errori sono non si mostra."""
    try:
        settings = load_settings(config)
        limits = load_profile("mos", settings.paths.profiles_dir).file_limits
        known = load_known_errors(attesi)
        kb = load_local_knowledge(knowledge)
        entries = _list_entries([lista])
    except (CycleValidationError, OSError, ValueError) as error:
        raise fail(error) from error
    cycles: list[tuple[str, Cycle]] = []
    pdf_of: dict[str, Path] = {}
    skipped = 0
    for pdf_path, _ in entries:
        try:
            data = pdf_path.read_bytes()
            name = fingerprint_of(data)
            entry = known.cycle(name)
            if name in pdf_of or (entry is not None and not entry.giusto):
                continue  # doppione, o ciclo che ha già i suoi errori
            pdf = read_pdf_bytes(data, pdf_path.name, limits)
            if detect_module_kind(pdf.text, settings.module_check) == EJ200:
                skipped += 1
                continue
            cycles.append((name, parse_pvrm320(pdf)))
            pdf_of[name] = pdf_path
        except (CycleValidationError, OSError):
            skipped += 1
    mutations = blind_mutations(cycles, kb, count=quanti, seed=seme, per_cycle=per_ciclo)
    out.mkdir(parents=True, exist_ok=True)
    errors: dict[str, Any] = {}
    lines: list[str] = []
    kinds: Counter[str] = Counter()
    for mutation in mutations:
        text = mutation.cycle.model_dump_json(indent=2)
        fingerprint = fingerprint_of(text.encode("utf-8"))
        path = out / f"{fingerprint}.json"
        # byte esatti: su Windows `write_text` scrive \r\n e l'impronta del file non sarebbe
        # più quella scritta in errori.yaml (24-11: le copie uscivano come cicli veri)
        path.write_bytes(text.encode("utf-8"))
        op = mutation.operation
        errors[fingerprint] = {
            "visto": False,
            "di": mutation.source,
            "errori": {op: f"[{mutation.kind}] {BLIND_DESCRIPTIONS[mutation.kind]}"},
        }
        lines.append(f"{pdf_of[mutation.source].resolve()}\t{path.resolve()}")
        kinds[mutation.kind] += 1
    (out / "errori.yaml").write_text(
        "# Errori ciechi (eval muta): non guardarli, servono a misurare la generalizzazione.\n"
        + yaml.safe_dump({"seme": seme, "cicli": errors}, allow_unicode=True, sort_keys=True),
        encoding="utf-8",
    )
    (out / "lista.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    typer.echo(
        f"Cicli veri letti: {len(cycles)} (non letti o EJ200: {skipped}). Copie con un errore "
        f"cieco: {len(mutations)} su {quanti} chieste, seme {seme}."
    )
    for kind in BLIND_KINDS:
        typer.echo(f"  {kind}: {kinds.get(kind, 0)}")
    typer.echo(f"Lista: {out / 'lista.txt'} · errori: {out / 'errori.yaml'}")


def _new_folder(root: Path, name: str, started: datetime) -> Path:
    """La cartella della prova, data e nome: due prove nello stesso secondo (campagna su pochi
    cicli) non si sovrascrivono."""
    safe = re.sub(r"[^\w.-]+", "-", name).strip("-") or "prova"
    folder = root / f"{started:%Y%m%d-%H%M%S}-{safe}"
    copy = 2
    while folder.exists():
        folder = root / f"{started:%Y%m%d-%H%M%S}-{copy}-{safe}"
        copy += 1
    return folder


def _score_line(fingerprint: str, score: CycleScore, profile: str) -> str:
    """Com'è andato un ciclo, in una riga; di un errore mai visto solo se è stato trovato, non
    dove sta."""
    if score.kind == "errori" and not score.seen:
        return f"{fingerprint} mai visto: {'trovato' if score.found else 'mancato'}"
    return (
        f"{fingerprint} {score.kind} ({profile.upper()}): trovati "
        f"{', '.join(f.op for f in score.found) or '-'}"
        f" · mancati {', '.join(m.op for m in score.missed) or '-'}"
        f" · ERRATO in più {', '.join(f'{f.op} ({f.reason})' for f in score.extra) or '-'}"
        + (f" · in attesa {', '.join(f.op for f in score.pending)}" if score.pending else "")
    )


def _run_trial(
    entries: list[tuple[Path, Path | None]],
    known: KnownErrors,
    settings: Settings,
    profile: str,
    knowledge: Path,
    nome: str,
    proposal: Proposal,
    cartella: Path,
    session: AgentSession | None = None,
) -> tuple[Trial, Path]:
    """Una prova: valida ogni ciclo, lo confronta con gli errori noti, scrive il report della
    prova e il riepilogo della cartella. La usano `eval prova`, `eval campagna` ed `eval
    senza-modello` (con `session`)."""
    started = datetime.now()
    folder = _new_folder(cartella, nome, started)
    reports: list[Report] = []
    scores: list[CycleScore] = []
    seen: set[str] = set()
    profiles: dict[Path, str] = {}
    for pdf, cycle_file in entries:
        if not pdf.is_file() or (cycle_file is not None and not cycle_file.is_file()):
            typer.echo(f"File non trovato: {(cycle_file or pdf).name}")
            continue
        source = cycle_file if cycle_file is not None else pdf
        data = source.read_bytes()
        if cycle_file is not None:
            data = data.replace(b"\r\n", b"\n")  # copie scritte su Windows prima del 24-11
        fingerprint = fingerprint_of(data)
        if fingerprint in seen:
            continue
        seen.add(fingerprint)
        out = folder / fingerprint
        extractor = FileCycleExtractor(cycle_file) if cycle_file is not None else None
        chosen = trial_profile(pdf, settings, profiles) if profile == "auto" else profile
        try:
            deps = build_dependencies(
                settings,
                chosen,
                kb_dir=knowledge,
                machines_file=None,
                extractor=extractor,
                out_dir=out,
                session=session,
            )
            # una copia cieca viene dal suo file: il controllo di integrità contro il PDF
            # originale la declasserebbe (vedi `RunRequest.check_integrity`)
            request = RunRequest(pdf_path=pdf, check_integrity=cycle_file is None)
            report = run_validation(request, deps, out)
        except CycleValidationError as error:
            scores.append(failed_cycle(fingerprint, known, str(error)))
            typer.echo(f"{fingerprint} non eseguito")
            continue
        reports.append(report)
        score = score_cycle(report, known, fingerprint)
        scores.append(score)
        typer.echo(_score_line(fingerprint, score, chosen))
    trial = build_trial(nome, started, reports, scores, proposal)
    write_trial(trial, folder)
    write_summary(cartella)
    typer.echo(
        f"Prova «{nome}»: visti {trial.seen_found} su {trial.seen_total} · mai visti per il "
        f"modello {trial.unseen_found} su {trial.unseen_total} · falsi errori "
        f"{trial.false_errors} · controlli del codice {trial.code_unseen_found} su "
        f"{trial.code_unseen_total} · da verificare {trial.extra_errors} · in attesa "
        f"{sum(len(c.waiting) for c in trial.cycles)} · costo {trial.cost_usd:.2f} $"
    )
    if trial.unusable:
        typer.echo(
            f"ATTENZIONE: prova non valida, il modello non ha risposto ({trial.model_failures} "
            f"controlli con errore tecnico). Primo errore: {trial.technical_detail or '-'}"
        )
    return trial, folder


def _proposal(variant: Variant) -> Proposal:
    """La proposta scritta nella variante: cosa cambia, perché, cosa ci si aspetta."""
    return Proposal(
        change=variant.description, hypothesis=variant.hypothesis, expected=variant.expected
    )


@eval_app.command("prova")
def eval_trial(
    pdfs: Annotated[
        list[Path] | None, typer.Argument(help="PDF dei cicli (oppure --lista).")
    ] = None,
    knowledge: Annotated[Path | None, typer.Option(help="Cartella della knowledge base.")] = None,
    nome: Annotated[
        str | None, typer.Option(help="Nome della prova. Vuoto = nome della variante.")
    ] = None,
    variante: Annotated[
        Path | None, typer.Option(help="Variante (eval/varianti/...yaml) sopra --config.")
    ] = None,
    lista: Annotated[
        list[Path] | None,
        typer.Option(help="File con i PDF, uno per riga (eval scegli, eval muta). Ripetibile."),
    ] = None,
    attesi: Annotated[
        list[Path] | None,
        typer.Option(help="YAML degli errori noti (ripetibile). Vuoto = eval/errori-noti.yaml."),
    ] = None,
    config: Annotated[Path | None, typer.Option(help="settings.yaml.")] = None,
    profile: Annotated[
        str, typer.Option(help="auto (MOS o DR dalla testata di ogni ciclo) | mos | dr | ej200")
    ] = "auto",
    cartella: Annotated[Path, typer.Option(help="Cartella delle prove.")] = Path("runs/prove"),
) -> None:
    """Valida i cicli, li confronta con gli errori noti e scrive il report della prova
    (`prestazioni.md`) e il riepilogo di tutte le prove (`riepilogo.md`). Con `--variante` le
    impostazioni sono quelle di `--config` più le modifiche della variante."""
    try:
        if knowledge is None:
            raise CycleValidationError("Manca --knowledge.")
        proposal = Proposal()
        if variante is not None:
            loaded = load_variant(variante, config_override=config)
            settings = loaded.settings
            nome = nome or loaded.name
            proposal = _proposal(loaded)
        else:
            settings = load_settings(config)
        if not nome:
            raise CycleValidationError("Manca --nome (o --variante).")
        known = load_known_errors(attesi or [KNOWN_ERRORS_FILE])
        entries: list[tuple[Path, Path | None]] = [(pdf, None) for pdf in pdfs_of(pdfs or [])]
        entries += _list_entries(lista or [])
        if not entries:
            raise CycleValidationError("Nessun PDF: dai i PDF o --lista.")
    except (CycleValidationError, OSError, ValueError) as error:
        raise fail(error) from error
    _, folder = _run_trial(entries, known, settings, profile, knowledge, nome, proposal, cartella)
    summary = cartella / SUMMARY_REPORT
    typer.echo(f"Report della prova: {folder / TRIAL_REPORT}")
    typer.echo(f"Riepilogo di tutte le prove: {summary}")


@eval_app.command("chiamata-diretta")
def eval_direct_call(
    config: Annotated[Path | None, typer.Option(help="settings.yaml.")] = None,
) -> None:
    """Prova la chiamata diretta a Bedrock (MG54) con una domanda finta, senza testi aziendali:
    una sessione, meno di un centesimo. Dice se modello, regione, accesso e strumento di
    risposta funzionano, prima di una campagna."""

    from cycle_validation.agent.direct_session import DirectBedrockSession

    try:
        settings = load_settings(pc_config(config))
    except (CycleValidationError, OSError, ValueError) as error:
        raise fail(error) from error
    agent = settings.agent
    request = SessionRequest(
        session_id="prova-diretta",
        system_prompt="Rispondi solo con l'oggetto richiesto.",
        prompt="Il testo «PULIRE CON SOLVENTE» e il testo «CLEAN WITH SOLVENT» dicono la stessa "
        "cosa? Rispondi `uguali` o `diverse`.",
        output_schema={
            "type": "object",
            "properties": {"risposta": {"type": "string", "enum": ["uguali", "diverse"]}},
            "required": ["risposta"],
        },
    )
    outcome = asyncio.run(DirectBedrockSession(agent).run(request))
    usage = outcome.usage
    model = agent.model
    if outcome.status.value != "ok":
        typer.echo(
            f"Chiamata diretta NON riuscita ({model}): {outcome.status.value} {outcome.error}"
        )
        raise typer.Exit(code=1)
    typer.echo(
        f"Chiamata diretta: ok ({model}) · risposta {outcome.output} · token "
        f"{usage.input_tokens}+{usage.output_tokens} · costo {usage.cost_usd:.5f} $ · "
        f"{usage.wall_ms / 1000:.1f} s"
    )


@eval_app.command("senza-modello")
def eval_without_model(
    insiemi: Annotated[str, typer.Option(help="piccolo, grande o tutti e due.")] = "piccolo,grande",
    knowledge: Annotated[
        Path | None, typer.Option(help="Conoscenza. Vuoto = l'ultima fotografia.")
    ] = None,
    config: Annotated[Path | None, typer.Option(help="settings.yaml.")] = None,
    variante: Annotated[
        Path | None,
        typer.Option(
            help="Variante (eval/varianti/...yaml): dopo la base si prova anche lei e si "
            "stampa la differenza."
        ),
    ] = None,
    runs: Annotated[Path, typer.Option("--cartella", help="Cartella dei risultati.")] = Path(
        "runs"
    ),
) -> None:
    """Gli stessi cicli della campagna, solo con i controlli del codice: 0 $, pochi minuti.
    Al posto del modello una risposta fissa («non verificabile»). Dice quanti errori noti
    trova il codice da solo e se dà falsi errori: per provare una regola nuova del codice
    prima di una campagna. Con `--variante` prova anche la variante e stampa che cosa cambia
    (28-11). Le prove vanno in `runs/senza-modello-<insieme>`, fuori dalle cartelle della
    campagna."""
    try:
        kb = knowledge or latest_knowledge()
        sets = _campaign_sets(runs, KNOWN_ERRORS_FILE)
        chosen = _chosen_sets(insiemi, sets)
        runs_of: list[tuple[str, str, Settings, Proposal]] = [
            (
                "senza-modello",
                "Senza modello",
                model_free_settings(load_settings(config)),
                Proposal(),
            )
        ]
        if variante is not None:
            loaded = load_variant(variante, config_override=config)
            runs_of.append(
                (
                    f"senza-modello {loaded.name}",
                    f"Senza modello con {loaded.name}",
                    model_free_settings(loaded.settings),
                    _proposal(loaded),
                )
            )
    except (CycleValidationError, OSError, ValueError) as error:
        raise fail(error) from error
    for name in chosen:
        cycles = sets[name]
        done_trials: list[Trial] = []
        for label, shown, settings, proposal in runs_of:
            typer.echo(f"--- {name} ({label}) ---")
            trial, _ = _run_trial(
                cycles.entries,
                cycles.known,
                settings,
                "auto",
                kb,
                label,
                proposal,
                runs / f"senza-modello-{name}",
                session=ModelFreeSession(),
            )
            done_trials.append(trial)
            typer.echo(
                f"{shown}, {name}: errori trovati dal codice {trial.known_found} "
                f"su {trial.known_total} · falsi errori {trial.false_errors} · da verificare "
                f"{trial.extra_errors} · WARNING per ciclo {_warnings_per_cycle(trial):.1f}"
                f" · costo {trial.cost_usd:.2f} $"
            )
        if len(done_trials) == 2:
            typer.echo(_no_model_difference(name, *done_trials))


def _warnings_per_cycle(trial: Trial) -> float:
    warnings = sum(sum(c.warnings.values()) for c in trial.cycles)
    return warnings / max(len(trial.cycles), 1)


def _seen_found(trial: Trial) -> set[tuple[str, str]]:
    """Gli errori trovati nei cicli noti a Claude: delle copie cieche e del gruppo nascosto
    solo il numero, mai dove sono."""
    return {
        (c.fingerprint, f.op)
        for c in trial.cycles
        if c.kind == "errori" and c.seen
        for f in c.found
    }


def _no_model_difference(set_name: str, base: Trial, variant: Trial) -> str:
    """`eval senza-modello --variante`: che cosa cambia la variante, in una riga."""
    gained = sorted(_seen_found(variant) - _seen_found(base))
    lost = sorted(_seen_found(base) - _seen_found(variant))

    def ops(items: list[tuple[str, str]]) -> str:
        return ", ".join(f"{fp} {op}" for fp, op in items) or "-"

    if variant.false_errors > base.false_errors or variant.known_found < base.known_found:
        verdict = "da scartare"
    elif variant.extra_errors > base.extra_errors:
        verdict = "da guardare: ERRATO nuovi fuori dalla lista (righe sopra, «ERRATO in più»)"
    elif variant.known_found > base.known_found:
        verdict = "si può tenere: trova di più"
    else:
        verdict = "nessuna differenza (nessun danno)"
    return (
        f"Differenza sul {set_name}: errori trovati {base.known_found} → {variant.known_found}"
        f" (in più {ops(gained)}; persi {ops(lost)}) · falsi errori {base.false_errors} → "
        f"{variant.false_errors} · da verificare {base.extra_errors} → {variant.extra_errors}"
        f" · {verdict}"
    )


@eval_app.command("banco")
def eval_bench(
    knowledge: Annotated[
        Path | None, typer.Option(help="Conoscenza. Vuoto = l'ultima fotografia.")
    ] = None,
    config: Annotated[Path | None, typer.Option(help="settings.yaml.")] = None,
    giri: Annotated[int, typer.Option(help="Giri con semi diversi.")] = 5,
) -> None:
    """Banco di prova sulle 14 stampe vere (`tests/fixtures/CONFRONTO_V1_14_CICLI.md`): il programma mette
    un errore alla volta su ogni operazione possibile e conta quanti ne trovano i controlli del
    codice, per tipo, e i falsi allarmi; poi la lettura della stampa contro la v1. 0 $, pochi
    secondi. A schermo solo impronte, operazioni e conteggi."""
    from cycle_validation.evaluation.bench import render_bench, run_bench

    try:
        settings = model_free_settings(load_settings(config))
        kb = load_local_knowledge(knowledge or latest_knowledge())
        profile = load_profile("mos", settings.paths.profiles_dir)
        result = run_bench(kb, settings.agent, profile, rounds=giri)
    except (CycleValidationError, OSError, ValueError) as error:
        raise fail(error) from error
    for line in render_bench(result):
        typer.echo(line)


CAMPAIGN_FILE = Path("eval/campagna.yaml")


@dataclass
class _CampaignSet:
    entries: list[tuple[Path, Path | None]]
    known: KnownErrors


def _campaign_sets(runs: Path, known_file: Path) -> dict[str, _CampaignSet]:
    """I due insiemi come li fa la prova a mano (`eval prova`): il grande è la lista di `eval scegli`; il
    piccolo sono i cicli noti di quella lista, le copie cieche e il gruppo nascosto."""
    big_list = runs / "prove-grande" / "cicli.txt"
    if not big_list.is_file():
        raise CycleValidationError(f"Manca {big_list}: prima la scelta dei cicli (`eval scegli`).")
    known = load_known_errors(known_file)
    big = _list_entries([big_list])
    noted: list[tuple[Path, Path | None]] = [
        (pdf, None)
        for pdf, _ in big
        if pdf.is_file() and known.cycle(fingerprint_of(pdf.read_bytes()))
    ]
    small = list(noted)
    small_known = [known_file]
    blind = runs / "mutazioni"
    if (blind / "lista.txt").is_file() and (blind / "errori.yaml").is_file():
        small += _list_entries([blind / "lista.txt"])
        small_known.append(blind / "errori.yaml")
    hidden, hidden_known = Path("data/nascosti"), Path("data/errori-nascosti.yaml")
    if hidden.is_dir() and hidden_known.is_file():
        small += [(pdf, None) for pdf in pdfs_in(hidden)]
        small_known.append(hidden_known)
    return {
        "piccolo": _CampaignSet(small, load_known_errors(small_known)),
        "grande": _CampaignSet(big, known),
    }


def _chosen_sets(insiemi: str, sets: dict[str, _CampaignSet]) -> list[str]:
    """I nomi di `--insiemi`, controllati."""
    chosen = _split(insiemi) or []
    unknown = [name for name in chosen if name not in sets]
    if unknown or not chosen:
        raise CycleValidationError(f"Insiemi: piccolo, grande (non {', '.join(unknown)}).")
    return chosen


def _campaign_settings(
    name: str, model_id: str | None, config: Path | None
) -> tuple[Settings, Proposal]:
    """Le impostazioni di una prova della campagna: la base sono quelle di `--config`; una
    variante le cambia con il suo file; il modello della campagna vale per tutte."""
    proposal = Proposal()
    if name.casefold() == BASE_NAME:
        settings = load_settings(config)
    else:
        loaded = load_variant(VARIANTS_DIR / f"{name}.yaml", config_override=config)
        settings = loaded.settings
        proposal = _proposal(loaded)
    if model_id:
        agent = settings.agent.model_copy(update={"model": model_id})
        settings = settings.model_copy(update={"agent": agent})
    return settings, proposal


class _CampaignStop(Exception):
    """Fine anticipata della campagna (tetto di spesa, nessun ciclo eseguito)."""


def _split(value: str | None) -> list[str] | None:
    return [item.strip() for item in value.split(",") if item.strip()] if value else None


def _narrowed(
    campaign: CampaignFile,
    varianti: str | None,
    modelli: str | None,
    insiemi: str | None,
    ripetizioni: int | None,
    grande: str | None,
    massimo_dollari: float | None,
) -> CampaignFile:
    """La campagna del file ristretta (o cambiata) dalle opzioni di `eval campagna`."""
    updates: dict[str, Any] = {}
    if (names := _split(varianti)) is not None:
        updates["varianti"] = names
    if (chosen := _split(modelli)) is not None:
        unknown = [m for m in chosen if m not in campaign.modelli]
        if unknown:
            raise CycleValidationError(
                f"Modelli non nel file: {', '.join(unknown)}. Ci sono: "
                f"{', '.join(campaign.modelli)}."
            )
        updates["modelli"] = {m: campaign.modelli[m] for m in chosen}
    if (set_names := _split(insiemi)) is not None:
        updates["insiemi"] = set_names
    if ripetizioni is not None:
        updates["ripetizioni"] = ripetizioni
    if grande is not None:
        updates["grande"] = grande
    if massimo_dollari is not None:
        updates["massimo_dollari"] = massimo_dollari
    return CampaignFile.model_validate({**campaign.model_dump(), **updates})


def _print_plan(
    campaign: CampaignFile,
    models: list[str],
    all_models: list[str],
    runs: Path,
    sets: dict[str, _CampaignSet],
    kb: Path,
) -> None:
    """`eval campagna --piano`: cosa farebbe, senza lanciare niente."""
    typer.echo(
        f"Piano (gratis, niente viene lanciato). Piccolo: {len(sets['piccolo'].entries)} "
        f"cicli e copie; grande: {len(sets['grande'].entries)} cicli. Conoscenza: {kb.name}."
    )
    for model in models:
        for set_name in campaign.insiemi:
            steps = plan(campaign, runs, set_name=set_name, model=model, order=all_models)
            note = (
                " (le varianti del grande dipendono dal piccolo: qui quelle che si tengono adesso)"
                if set_name == "grande" and campaign.grande == "se_si_tiene"
                else ""
            )
            typer.echo(f"{model} · {set_name}{note}:")
            for step in steps:
                state = f"{step.missing} da fare" if step.missing else "già fatte"
                typer.echo(f"  {step.name}: {state} → {step.folder.as_posix()}")


def _drop_unusable(
    campaign: CampaignFile, models: list[str], all_models: list[str], runs: Path
) -> None:
    """Le prove in cui il modello non ha risposto (accesso scaduto) non contano: si tolgono e
    la campagna le rifà."""
    for model in models:
        for set_name in campaign.insiemi:
            folder = folder_for(all_models, model, set_name, runs)
            dropped = unusable_trials(folder)
            for bad in dropped:
                shutil.rmtree(bad, ignore_errors=True)
                typer.echo(f"Tolta la prova non valida (il modello non aveva risposto): {bad.name}")
            if dropped:
                write_summary(folder)


def _run_campaign(
    campaign: CampaignFile,
    models: list[str],
    all_models: list[str],
    runs: Path,
    sets: dict[str, _CampaignSet],
    kb: Path,
    config: Path | None,
    outcome: Outcome,
) -> None:
    """Le prove che mancano, in fila. Si ferma con `_CampaignStop` (tetto di spesa, prova che
    non misura niente). Il piano del grande si fa dopo il piccolo: dipende da com'è andato."""
    for model in models:
        for set_name in campaign.insiemi:
            for step in plan(campaign, runs, set_name=set_name, model=model, order=all_models):
                for _ in range(step.missing):
                    if outcome.spent >= campaign.massimo_dollari:
                        outcome.stopped = f"raggiunto il tetto di {campaign.massimo_dollari:.0f} $"
                        raise _CampaignStop
                    settings, proposal = _campaign_settings(
                        step.name, campaign.modelli[model], config
                    )
                    typer.echo(
                        f"=== {model} · {set_name} · {step.name} · prova "
                        f"{done(step.folder, step.name) + 1} di {campaign.ripetizioni} · "
                        f"spesa finora {outcome.spent:.2f} $"
                    )
                    chosen_set = sets[set_name]
                    trial, folder = _run_trial(
                        chosen_set.entries,
                        chosen_set.known,
                        settings,
                        "auto",
                        kb,
                        step.name,
                        proposal,
                        step.folder,
                    )
                    _count_trial(trial, folder, step, outcome)


def _count_trial(trial: Trial, folder: Path, step: Step, outcome: Outcome) -> None:
    """Conta una prova della campagna. Una prova che non misura niente si toglie (non deve
    contare come fatta) e ferma la campagna."""
    outcome.spent += trial.cost_usd
    outcome.run += 1
    if trial.cycles and trial.failures == len(trial.cycles):
        # nessun ciclo è partito (accesso AWS scaduto, rete)
        shutil.rmtree(folder, ignore_errors=True)
        write_summary(step.folder)
        outcome.stopped = (
            "nessun ciclo eseguito nell'ultima prova (accesso AWS scaduto? `aws sso login`)"
        )
        raise _CampaignStop
    if trial.unusable:
        # il modello non ha risposto: la prova non misura niente
        shutil.rmtree(folder, ignore_errors=True)
        write_summary(step.folder)
        outcome.stopped = (
            f"il modello non ha risposto ({trial.model_failures} "
            "controlli con errore tecnico; accesso AWS scaduto? "
            f"`aws sso login`). Primo errore: {trial.technical_detail or '-'}"
        )
        raise _CampaignStop
    if trial.failures:
        outcome.errors.append(
            f"{step.model} · {step.set_name} · {step.name}: {trial.failures} cicli non "
            "eseguiti (la variante risulterà scartata)"
        )


@eval_app.command("campagna")
def eval_campaign(
    file: Annotated[Path, typer.Option("--file", help="Elenco degli esperimenti.")] = CAMPAIGN_FILE,
    varianti: Annotated[
        str | None, typer.Option(help="Solo queste varianti, separate da virgola.")
    ] = None,
    modelli: Annotated[
        str | None, typer.Option(help="Solo questi modelli del file (haiku, sonnet).")
    ] = None,
    insiemi: Annotated[str | None, typer.Option(help="piccolo, grande o tutti e due.")] = None,
    ripetizioni: Annotated[int | None, typer.Option(help="Prove per variante.")] = None,
    grande: Annotated[
        str | None, typer.Option(help="se_si_tiene | sempre | mai (sul grande).")
    ] = None,
    massimo_dollari: Annotated[float | None, typer.Option(help="Tetto di spesa.")] = None,
    knowledge: Annotated[
        Path | None, typer.Option(help="Conoscenza. Vuoto = l'ultima fotografia.")
    ] = None,
    config: Annotated[
        Path | None, typer.Option(help="settings.yaml. Vuoto = data/settings.yaml se c'è.")
    ] = None,
    piano: Annotated[bool, typer.Option(help="Mostra solo cosa farebbe (gratis).")] = False,
    solo_report: Annotated[
        bool,
        typer.Option(help="Scrive solo il report con le prove che ci sono (gratis)."),
    ] = False,
    runs: Annotated[Path, typer.Option("--cartella", help="Cartella dei risultati.")] = Path(
        "runs"
    ),
) -> None:
    """Tutti gli esperimenti in fila: per ogni modello (Haiku, poi Sonnet) la base e le varianti
    sul piccolo, poi sul grande quelle che si tengono; le prove già fatte si saltano. Alla fine
    il report unico `runs/campagna.md`. Le opzioni restringono l'elenco di `eval/campagna.yaml`.

    Con `--modelli` si possono lanciare due campagne insieme, una per modello, in due terminali:
    le cartelle sono diverse e ognuna scrive il suo report (`runs/campagna-<modello>.md`), che
    contiene comunque tutti i modelli del file con le prove che ci sono. Il tetto di spesa vale
    per ogni terminale."""
    try:
        whole = load_campaign(file)
        campaign = _narrowed(
            whole, varianti, modelli, insiemi, ripetizioni, grande, massimo_dollari
        )
        # le cartelle del primo modello del file restano quelle di sempre anche se lo si salta
        all_models = list(whole.modelli)
        models = list(campaign.modelli)
        config = pc_config(config)
        for name in campaign.varianti:
            if not (VARIANTS_DIR / f"{name}.yaml").is_file():
                raise CycleValidationError(f"Variante non trovata: eval/varianti/{name}.yaml")
        kb = knowledge or latest_knowledge()
        sets = _campaign_sets(runs, KNOWN_ERRORS_FILE)
        # il riferimento delle decisioni (28-11): in tutte le cartelle, anche dei modelli saltati
        write_reference(
            whole,
            [folder_for(all_models, m, s, runs) for m in all_models for s in ("piccolo", "grande")],
        )
    except (CycleValidationError, OSError, ValueError) as error:
        raise fail(error) from error
    outcome = Outcome()

    # lanciata solo per una parte (un terminale per modello o per insieme) scrive un report suo:
    # due terminali non si sovrascrivono
    parts = [
        *(models if models != all_models else []),
        *(campaign.insiemi if set(campaign.insiemi) != {"piccolo", "grande"} else []),
    ]
    report = runs / (
        CAMPAIGN_REPORT if not parts or solo_report else f"campagna-{'-'.join(parts)}.md"
    )
    started = datetime.now()

    def write_report() -> None:
        runs.mkdir(parents=True, exist_ok=True)
        report.write_text(
            render_campaign(
                campaign,
                runs,
                outcome,
                when=f"{started:%d-%m-%Y %H:%M}",
                models=all_models,
                launched=[] if solo_report else models,
            ),
            encoding="utf-8",
        )

    if solo_report:
        write_report()
        typer.echo(f"Report scritto (niente lanciato): {report}")
        return
    if piano:
        _print_plan(campaign, models, all_models, runs, sets, kb)
        return
    _drop_unusable(campaign, models, all_models, runs)
    try:
        _run_campaign(campaign, models, all_models, runs, sets, kb, config, outcome)
    except _CampaignStop:
        pass
    except (CycleValidationError, OSError, ValueError) as error:
        outcome.stopped = f"errore: {error}"
    finally:
        write_report()
    typer.echo(
        f"Campagna {'fermata: ' + outcome.stopped if outcome.stopped else 'finita'}. "
        f"Prove fatte ora: {outcome.run} · spesa {outcome.spent:.2f} $."
    )
    typer.echo(f"Report finale: {report}")


@eval_app.command("rigioca")
def eval_replay(
    variante: Annotated[str, typer.Option(help="Nome della variante (eval/varianti/<nome>.yaml).")],
    riferimento: Annotated[
        str | None,
        typer.Option(help="Le prove da rigiocare. Vuoto = il riferimento di eval/campagna.yaml."),
    ] = None,
    insiemi: Annotated[str, typer.Option(help="piccolo, grande o tutti e due.")] = "piccolo,grande",
    file: Annotated[Path, typer.Option("--file", help="Elenco degli esperimenti.")] = CAMPAIGN_FILE,
    config: Annotated[
        Path | None, typer.Option(help="settings.yaml. Vuoto = data/settings.yaml se c'è.")
    ] = None,
    runs: Annotated[Path, typer.Option("--cartella", help="Cartella dei risultati.")] = Path(
        "runs"
    ),
) -> None:
    """Una regola finale (MG83) sulle prove già fatte del riferimento: 0 $, pochi secondi.
    Rifà il conto delle prove di riferimento con gli errori noti di adesso e delle stesse
    prove con le regole della variante, e decide con le regole della campagna. Solo per una
    variante che cambia soltanto `agent.final_rules`. Le prove rigiocate vanno in
    `runs/rigioca-<variante>-<insieme>` (rifatta da capo ogni volta; una cartella per variante,
    così due varianti rigiocate una dopo l'altra non si cancellano), fuori dalle cartelle della
    campagna."""
    try:
        campaign = load_campaign(file)
        reference = (riferimento or campaign.riferimento or BASE_NAME).casefold()
        config = pc_config(config)
        models = list(campaign.modelli)
        model_id = campaign.modelli[models[0]]
        ref_settings, _ = _campaign_settings(reference, model_id, config)
        var_settings, proposal = _campaign_settings(variante, model_id, config)
        changes = other_changes(ref_settings, var_settings)
        if changes:
            raise CycleValidationError(
                f"La variante {variante} cambia anche {', '.join(changes[:4])}: si rigioca solo "
                "una variante che cambia le regole finali (agent.final_rules). Per il codice "
                "dei controlli: eval senza-modello --variante; per il modello o il prompt: la "
                "campagna."
            )
        rules = extra_rules(ref_settings, var_settings)
        sets = _campaign_sets(runs, KNOWN_ERRORS_FILE)
        chosen = _chosen_sets(insiemi, sets)
    except (CycleValidationError, OSError, ValueError) as error:
        raise fail(error) from error
    name = variante if variante.casefold() != reference else f"{variante} rigiocata"
    for set_name in chosen:
        folder = folder_for(models, models[0], set_name, runs)
        pairs = replay_trials(folder, reference, name, rules, sets[set_name].known, proposal)
        if not pairs:
            typer.echo(f"{set_name}: nessuna prova di {reference} in {folder}")
            continue
        summary = write_replay(runs / f"rigioca-{variante}-{set_name}", reference, pairs)
        variants = build_variants([t for pair in pairs for t in pair], reference)
        old = next(v for v in variants if v.name.casefold() == reference)
        new = next(v for v in variants if v.name.casefold() == name.casefold())
        typer.echo(
            f"Rigiocate {len(pairs)} prove di {reference} con {variante}, {set_name}: errori "
            f"stabili {old.stable} → {new.stable} · falsi OK a prova {old.false_ok:.1f} → "
            f"{new.false_ok:.1f} · falsi errori {old.false_errors} → {new.false_errors} · da "
            f"verificare {old.extra_max} → {new.extra_max} · WARNING per ciclo "
            f"{old.clean_warnings:.1f} → {new.clean_warnings:.1f} · {new.decision}"
        )
        typer.echo(f"Riepilogo: {summary}")
        for line in false_ok_quotes(folder, reference, sets[set_name].known):
            typer.echo(f"Falso OK, riga citata: {line}")


@eval_app.command("riepilogo")
def eval_trials_summary(
    cartella: Annotated[Path, typer.Option(help="Cartella delle prove.")] = Path("runs/prove"),
    attesi: Annotated[
        list[Path] | None,
        typer.Option(
            help="Errori noti aggiornati: ricalcola le prove già fatte dai loro report.json "
            "(solo i cicli che sono in questi file; gratis, nessuna chiamata al modello)."
        ),
    ] = None,
) -> None:
    """Riscrive `riepilogo.md` con tutte le prove della cartella e stampa la tabella."""
    if attesi:
        changed = rescore_trials(cartella, load_known_errors(attesi))
        typer.echo(f"Ricalcolati con gli errori noti di adesso: {changed} cicli cambiati")
    trials = load_trials(cartella)
    summary = write_summary(cartella)
    for trial in trials:
        typer.echo(
            f"{trial.started_at:%d-%m %H:%M} {trial.name}: {trial.known_found} su "
            f"{trial.known_total} · falsi {trial.false_errors} · in più {trial.extra_errors} · "
            f"{trial.cost_usd:.2f} $"
        )
    typer.echo(f"Riepilogo: {summary}")


@eval_app.command("tempi")
def eval_times(
    cartella: Annotated[Path, typer.Option(help="Cartella delle prove.")] = Path("runs/prove"),
) -> None:
    """Dove va il tempo delle prove della cartella (MG105), dai loro report.json: gratis."""
    trials = trial_times(cartella)
    if not trials:
        raise fail(CycleValidationError(f"Nessuna prova in {cartella}."))
    for trial in trials:
        for line in render_trial_times(trial):
            typer.echo(line)
    typer.echo("Per ciclo, dal più lento (mediana delle ripetizioni):")
    for line in render_cycle_times(trials):
        typer.echo(line)


@eval_app.command("fotografia")
def eval_snapshot(
    bucket: Annotated[str, typer.Option(help="Bucket S3 della conoscenza.")],
    prefisso: Annotated[list[str], typer.Option(help="Prefisso da copiare (ripetibile).")],
    out: Annotated[Path, typer.Option(help="Cartella nuova della fotografia.")],
    regione: Annotated[str | None, typer.Option(help="Regione AWS. Vuoto = ambiente.")] = None,
) -> None:
    """Copia i prefissi S3 della conoscenza in una cartella datata (credenziali dell'ambiente)."""
    try:
        import boto3
    except ImportError as error:
        raise fail(
            CycleValidationError("Serve boto3: installare l'extra aws (uv sync --extra aws).")
        ) from error
    from cycle_validation.kb.stores import S3ObjectStore

    store = S3ObjectStore(boto3.client("s3", region_name=regione), bucket)
    try:
        count = take_snapshot(store, prefisso, out, source=f"s3://{bucket}")
    except CycleValidationError as error:
        raise fail(error) from error
    typer.echo(f"Fotografia in {out}: {count} oggetti ({snapshot_version(out)}).")
