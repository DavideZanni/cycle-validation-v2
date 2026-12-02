"""Prove sui cicli veri: punteggio, report della prova, riepilogo (dati inventati)."""

from datetime import UTC, datetime
from pathlib import Path

from cycle_validation.checks.base import make_result
from cycle_validation.domain.check import CheckName, Reason, Target, Usage
from cycle_validation.domain.cycle import Cycle, Operation
from cycle_validation.domain.report import Report, RunMeta
from cycle_validation.evaluation.trials import (
    build_trial,
    failed_cycle,
    load_known_errors,
    load_trials,
    render_summary,
    render_trial,
    rescore_trials,
    score_cycle,
    write_summary,
    write_trial,
)
from cycle_validation.report.builder import build_report, write_outputs

KNOWN = """
cicli:
  aaaa1111:
    errori:
      5: numero cambiato
      "030": frase cambiata
  bbbb2222:
    giusto: true
    di: aaaa1111
"""


def _cycle() -> Cycle:
    return Cycle(
        operations=[
            Operation(operation_number=number, operation_description="TESTO")
            for number in ("005", "010", "030")
        ]
    )


def _report(fingerprint: str, errato: list[str]) -> Report:
    cycle = _cycle()
    results = []
    for index, operation in enumerate(cycle.operations):
        wrong = operation.operation_number in errato
        results.append(
            make_result(
                CheckName.OPERATION_DESCRIPTION,
                Target.operation(index, operation),
                Reason.INCOERENZA_LINGUE if wrong else Reason.EVIDENZA_NON_TROVATA,
                "numeri diversi" if wrong else "non trovato",
                usage=Usage(cost_usd=0.01, input_tokens=100, output_tokens=10),
            )
        )
    meta = RunMeta(
        run_id="r",
        started_at=datetime(2030, 1, 1, tzinfo=UTC),
        pdf_name="x.pdf",
        pdf_sha256=fingerprint + "0" * 56,
        profile="mos",
        knowledge_version="kb",
        model="modello",
        prompt_version="p1",
        tool_version="0.1",
    )
    return build_report(
        meta, cycle, results, timings_ms={"total": 2000}, pipeline_errors=[], blocked=False
    )


def _known(tmp_path: Path):  # type: ignore[no-untyped-def]
    path = tmp_path / "errori.yaml"
    path.write_text(KNOWN, "utf-8")
    return load_known_errors(path)


def test_a_cycle_is_scored_against_the_known_errors(tmp_path: Path) -> None:
    known = _known(tmp_path)
    score = score_cycle(_report("aaaa1111", ["005", "010"]), known)
    assert score.kind == "errori"
    assert [f.op for f in score.found] == ["005"]
    assert score.found[0].known == "numero cambiato"
    assert [m.op for m in score.missed] == ["030"]
    assert "EVIDENZA_NON_TROVATA" in score.missed[0].said
    assert [f.op for f in score.extra] == ["010"]
    clean = score_cycle(_report("bbbb2222", ["030"]), known)
    assert clean.kind == "giusto" and [f.op for f in clean.extra] == ["030"]


def test_trial_report_and_summary(tmp_path: Path) -> None:
    known = _known(tmp_path)
    root = tmp_path / "prove"
    for name, hour, errato in (("base", 9, []), ("lingue", 10, ["005"])):
        reports = [_report("aaaa1111", errato), _report("bbbb2222", [])]
        scores = [score_cycle(r, known) for r in reports]
        scores.append(failed_cycle("cccc3333", known, "PDF illeggibile"))
        trial = build_trial(name, datetime(2030, 1, 1, hour), reports, scores)
        write_trial(trial, root / f"2030-{name}")
    trials = load_trials(root)
    assert [t.name for t in trials] == ["base", "lingue"]
    last = trials[-1]
    assert (last.known_found, last.known_total, last.false_errors, last.failures) == (1, 2, 0, 1)
    text = render_trial(last)
    assert "**1 su 2** (50%)" in text
    assert "`INCOERENZA_LINGUE` 1" in text
    assert "| aaaa1111 | 030 | frase cambiata | no |" in text
    # da dove vengono i WARNING dei cicli senza errori (qui: la stampa giusta, 3 operazioni)
    assert "## WARNING per motivo (cicli senza errori noti)" in text
    assert "| `EVIDENZA_NON_TROVATA` | 3.0 |" in text
    summary = render_summary(trials)
    assert "+1 trovati, +0 falsi" in summary
    assert (
        "| aaaa1111 | 005 | numero cambiato | · | ✓ | 1 su 2 | ERRATO INCOERENZA_LINGUE |"
        in summary
    )
    # l'errore mancato: che cosa ha detto la v2 nell'ultima prova, senza la spiegazione
    assert "| 0 su 2 | WARNING EVIDENZA_NON_TROVATA |" in summary
    assert "Nessuno." in summary
    assert write_summary(root).read_text("utf-8") == summary


def _trial(tmp_path: Path, name: str, hour: int, errato: list[str], clean: list[str] | None = None):  # type: ignore[no-untyped-def]
    known = _known(tmp_path)
    reports = [_report("aaaa1111", errato), _report("bbbb2222", clean or [])]
    scores = [score_cycle(r, known) for r in reports]
    return build_trial(name, datetime(2030, 1, 1, hour), reports, scores)


def test_the_rule_picks_the_best_variant(tmp_path: Path) -> None:
    from cycle_validation.evaluation.trials import best_variant, build_variants

    trials = [
        _trial(tmp_path, "base", 1, []),
        _trial(tmp_path, "base", 2, []),
        _trial(tmp_path, "lingue", 3, ["005"]),
        _trial(tmp_path, "lingue", 4, ["005", "030"]),
        _trial(tmp_path, "rumorosa", 5, ["005", "030"], clean=["010"]),
        _trial(tmp_path, "rumorosa", 6, ["005", "030"]),
        _trial(tmp_path, "una-volta", 7, ["005", "030"]),
    ]
    variants = {v.name: v for v in build_variants(trials)}
    assert variants["base"].decision == "riferimento"
    lingue = variants["lingue"]
    # stabile solo lo 005: lo 030 è trovato in una prova su due
    assert (lingue.stable, lingue.found_min, lingue.found_mean) == (1, 1, 1.5)
    assert lingue.decision == "si tiene: più errori stabili (1 contro 0)"
    assert variants["rumorosa"].decision == "scartata: 1 falsi errori nei cicli giusti"
    assert variants["una-volta"].decision.startswith("da ripetere")
    best = best_variant(build_variants(trials))
    assert best is not None and best.name == "lingue"
    summary = render_summary(trials)
    assert "## Scelta migliore" in summary and "**«lingue»**" in summary


def test_without_base_trials_the_baseline_variant_is_the_reference(tmp_path: Path) -> None:
    from cycle_validation.evaluation.trials import build_variants

    trials = [
        _trial(tmp_path, "baseline", 1, ["005"]),
        _trial(tmp_path, "baseline", 2, ["005"]),
        _trial(tmp_path, "altra", 3, ["005"]),
        _trial(tmp_path, "altra", 4, ["005"]),
    ]
    variants = {v.name: v for v in build_variants(trials)}
    # prima diceva «valida (manca la base)» per tutte e due (riepilogo di MG105, 2-12)
    assert variants["baseline"].decision == "riferimento"
    assert variants["altra"].decision.startswith("non si tiene: pari alla base")


def test_a_variant_that_loses_a_stable_error_is_not_kept(tmp_path: Path) -> None:
    from cycle_validation.evaluation.trials import build_variants

    trials = [
        _trial(tmp_path, "base", 1, ["005"]),
        _trial(tmp_path, "base", 2, ["005"]),
        _trial(tmp_path, "altra", 3, ["030"]),
        _trial(tmp_path, "altra", 4, ["030"]),
    ]
    variants = {v.name: v for v in build_variants(trials)}
    # stessi numeri (1 stabile), ma non è meglio: si resta sulla base
    assert variants["altra"].decision.startswith("non si tiene: pari alla base")


def test_a_real_cycle_has_no_known_errors_and_counts_apart(tmp_path: Path) -> None:
    known = _known(tmp_path)
    reports = [_report("aaaa1111", ["005"]), _report("dddd4444", ["010"])]
    scores = [score_cycle(r, known) for r in reports]
    assert scores[1].kind == "vero" and [f.op for f in scores[1].extra] == ["010"]
    trial = build_trial("base", datetime(2030, 1, 1, 9), reports, scores)
    assert (trial.false_errors, trial.extra_errors, trial.real_errors) == (0, 1, 1)
    assert trial.real_cycles == 1
    assert "nei 1 cicli veri: 1) | 1 |" in render_trial(trial)


def test_the_summary_warns_when_trials_use_different_cycles(tmp_path: Path) -> None:
    known = _known(tmp_path)
    small = _trial(tmp_path, "base", 9, ["005"])
    reports = [_report("aaaa1111", ["005"]), _report("dddd4444", [])]
    big = build_trial(
        "base", datetime(2030, 1, 1, 10), reports, [score_cycle(r, known) for r in reports]
    )
    assert small.cycle_set != big.cycle_set
    assert "non sono tutte sugli stessi cicli" in render_summary([small, big])
    assert "non sono tutte sugli stessi cicli" not in render_summary([small, small])


def test_errors_the_code_puts_and_finds_do_not_count_as_generalization(tmp_path: Path) -> None:
    path = tmp_path / "ciechi.yaml"
    path.write_text(
        "cicli:\n  eeee5555:\n    visto: false\n    errori:\n"
        "      5: '[numero_una_lingua] un numero cambiato in una lingua sola'\n"
        "      10: '[numero_manuale] un numero del manuale cambiato'\n"
        "  ffff6666:\n    visto: false\n    errori:\n      30: frase al contrario\n",
        "utf-8",
    )
    known = load_known_errors(path)
    reports = [_report("eeee5555", ["005"]), _report("ffff6666", ["030"])]
    trial = build_trial(
        "base", datetime(2030, 1, 1, 9), reports, [score_cycle(r, known) for r in reports]
    )
    # il numero in una lingua sola lo trova il codice: è solo un controllo
    assert (trial.code_unseen_found, trial.code_unseen_total) == (1, 1)
    # per il modello: numero del manuale (mancato) e gruppo nascosto (trovato)
    assert (trial.unseen_found, trial.unseen_total) == (1, 2)
    assert trial.unseen_ops() == {("ffff6666", "030")}
    text = render_trial(trial)
    assert "| numero_una_lingua | codice | 1 su 1 (100%) |" in text
    assert "| numero_manuale | modello | 0 su 1 (0%) |" in text
    # sui mancati solo esito e motivo contati, mai l'operazione o la spiegazione
    assert "| numero_manuale | modello | 0 su 1 (0%) | WARNING EVIDENZA_NON_TROVATA 1 |" in text
    assert "non trovato" not in text.split("## Errori mai visti, per tipo")[1].split("##")[0]
    assert "| nascosto | modello | 1 su 1 (100%) |" in text


def test_the_proposal_sits_next_to_the_results(tmp_path: Path) -> None:
    from cycle_validation.evaluation.trials import Proposal

    known = _known(tmp_path)
    root = tmp_path / "prove"
    proposal = Proposal(
        change="più ragionamento",
        hypothesis="vede le frasi | al contrario",
        expected="più errori stabili",
    )
    for name, hour, extra in (
        ("base", 9, None),
        ("base", 10, None),
        ("medio", 11, proposal),
        ("medio", 12, proposal),
    ):
        reports = [_report("aaaa1111", ["005"]), _report("bbbb2222", [])]
        scores = [score_cycle(r, known) for r in reports]
        trial = build_trial(name, datetime(2030, 1, 1, hour), reports, scores, extra)
        write_trial(trial, root / f"2030-{hour}-{name}")
    trials = load_trials(root)
    assert trials[-1].proposal == proposal  # si rilegge da prova.json
    text = render_trial(trials[-1])
    assert "| Cosa cambia | più ragionamento |" in text
    assert "| Perché (ipotesi) | vede le frasi / al contrario |" in text
    assert "Nessuna variante" in render_trial(trials[0])
    summary = render_summary(trials)
    assert "## Le proposte e la decisione" in summary
    assert (
        "| medio | più ragionamento | vede le frasi / al contrario | più errori stabili | "
        "non si tiene: pari alla base" in summary
    )
    assert "| base | - | - | - | riferimento |" in summary


def test_an_old_trial_file_without_proposal_still_loads(tmp_path: Path) -> None:
    trial = _trial(tmp_path, "base", 1, [])
    raw = trial.model_dump(mode="json")
    del raw["proposal"]
    folder = tmp_path / "vecchia"
    folder.mkdir()
    import json

    (folder / "prova.json").write_text(json.dumps(raw), "utf-8")
    assert not load_trials(tmp_path)[0].proposal


def test_an_errato_waiting_for_an_answer_is_not_a_false_error(tmp_path: Path) -> None:
    path = tmp_path / "errori.yaml"
    path.write_text(
        KNOWN + '    in_attesa:\n      "010": "domanda P9: quale regola vale"\n', "utf-8"
    )
    known = load_known_errors(path)
    trials = []
    for hour in (1, 2):
        reports = [_report("aaaa1111", ["005"]), _report("bbbb2222", ["010"])]
        scores = [score_cycle(r, known) for r in reports]
        trials.append(build_trial("base", datetime(2030, 1, 1, hour), reports, scores))
    clean = trials[0].cycles[1]
    assert clean.kind == "giusto" and not clean.extra
    assert [(f.op, f.known) for f in clean.pending] == [("010", "domanda P9: quale regola vale")]
    assert (trials[0].false_errors, trials[0].pending_errors) == (0, 1)
    assert "| ERRATO in attesa di una risposta delle persone (non contano) | 1 |" in render_trial(
        trials[0]
    )
    summary = render_summary(trials)
    assert "| bbbb2222 | 010 | domanda P9: quale regola vale | 2 su 2 |" in summary
    assert "**«base»**" in summary  # la base resta valida: nessun falso errore


def test_a_known_error_waiting_for_a_document_is_not_counted_as_missed(tmp_path: Path) -> None:
    """24-11: un errore noto che si trova solo con un documento che manca (o una regola da
    chiedere) non deve abbassare il punteggio dei visti."""
    path = tmp_path / "errori.yaml"
    path.write_text(
        KNOWN.replace(
            '      "030": frase cambiata\n',
            '      "030": frase cambiata\n    in_attesa:\n      "030": "manca il manuale"\n',
        ),
        "utf-8",
    )
    known = load_known_errors(path)
    reports = [_report("aaaa1111", ["005"]), _report("bbbb2222", [])]
    trial = build_trial(
        "base", datetime(2030, 1, 1, 9), reports, [score_cycle(r, known) for r in reports]
    )
    assert (trial.seen_found, trial.seen_total) == (1, 1)  # il 030 è fuori dal conto
    assert trial.cycles[0].waiting == {"030": "manca il manuale"}
    assert "**Errori visti trovati** | **1 su 1** (100%)" in render_trial(trial)
    assert "| aaaa1111 | 030 | manca il manuale | 0 su 1 |" in render_summary([trial])


def test_same_errors_are_kept_only_for_a_real_saving(tmp_path: Path) -> None:
    """24-11: con gli stessi errori quattro varianti «si tenevano» per 0,2 WARNING o il 3% di
    costo in meno. Ora serve un risparmio vero; sotto è pari alla base."""
    from cycle_validation.evaluation.trials import build_variants

    trials = [_trial(tmp_path, n, h, ["005"]) for h, n in enumerate(["base", "base", "a", "a"])]
    for trial in trials[2:]:
        trial.cycles[0].cost_usd = trials[0].cycles[0].cost_usd
    variants = {v.name: v for v in build_variants(trials)}
    assert variants["a"].decision.startswith("non si tiene: pari alla base")
    for trial in trials:  # la base costa 1 $ a ciclo, la variante 0,5 $
        for cycle in trial.cycles:
            cycle.cost_usd = 1.0 if trial.name == "base" else 0.5
    variants = {v.name: v for v in build_variants(trials)}
    assert variants["a"].decision == "si tiene: stessi errori, costo -50%"


def _answers(tmp_path: Path, failed: int, total: int, *, by: str = "agent"):  # type: ignore[no-untyped-def]
    """Un ciclo con `total` controlli del modello, `failed` finiti in errore tecnico."""
    from cycle_validation.domain.report import PipelineError

    operations = [
        Operation(operation_number=f"{n:03d}", operation_description="T") for n in range(total)
    ]
    cycle = Cycle(operations=operations)
    results = [
        make_result(
            CheckName.OPERATION_DESCRIPTION,
            Target.operation(index, operation),
            Reason.ERRORE_TECNICO if index < failed else Reason.EVIDENZA_NON_TROVATA,
            "guasto" if index < failed else "non trovato",
            decided_by=by,  # type: ignore[arg-type]
        )
        for index, operation in enumerate(operations)
    ]
    meta = RunMeta(
        run_id="r",
        started_at=datetime(2030, 1, 1, tzinfo=UTC),
        pdf_name="x.pdf",
        pdf_sha256="c" * 64,
        profile="mos",
        knowledge_version="kb",
        model="modello",
        prompt_version="p1",
        tool_version="0.1",
    )
    errors = [
        PipelineError(
            stage="controllo",
            message="ExpiredTokenException (arn:aws:sts::000000000000:assumed-role/finto) "
            "conto 000000000000",
        )
    ]
    report = build_report(
        meta, cycle, results, timings_ms={"total": 1}, pipeline_errors=errors, blocked=False
    )
    score = score_cycle(report, _known(tmp_path), "cccc3333")
    return build_trial("base", datetime(2030, 1, 1), [report], [score])


def test_a_trial_where_the_model_did_not_answer_does_not_count(tmp_path: Path) -> None:
    """25-11: accesso AWS scaduto, «costo 0.00 $», e la prova contava come fatta."""
    dead = _answers(tmp_path, failed=20, total=20)
    assert dead.unusable and dead.model_failures == 20
    # il primo guasto si vede, senza ARN né numero di account
    assert "ExpiredTokenException" in dead.technical_detail
    assert "arn:" not in dead.technical_detail and "000000000000" not in dead.technical_detail
    # qualche guasto in una prova normale (una risposta persa) non la butta via
    assert not _answers(tmp_path, failed=2, total=20).unusable
    assert not _answers(tmp_path, failed=4, total=4).unusable  # troppo pochi per dirlo
    # gli errori tecnici del codice (una fonte, un servizio) non dicono che il modello è giù
    assert not _answers(tmp_path, failed=20, total=20, by="code").unusable
    # e non entra nel riepilogo
    write_trial(dead, tmp_path / "prove" / "1-base")
    write_trial(_answers(tmp_path, failed=0, total=20), tmp_path / "prove" / "2-base")
    assert len(load_trials(tmp_path / "prove")) == 1


def test_an_old_trial_with_answers_is_kept_even_with_many_technical_warnings(
    tmp_path: Path,
) -> None:
    """25-11: la regola per le prove di prima contava tutti i WARNING per errore tecnico; sul PC
    le targhe ne danno circa 8 per ciclo, e le prove buone del 24-11 sono state tolte. Ora una
    prova vecchia non vale solo se il modello non ha letto né scritto niente."""
    import json

    good = _answers(tmp_path, failed=0, total=20)
    data = json.loads(good.model_dump_json())
    for cycle in data["cycles"]:
        cycle.pop("model_checks")
        cycle["warnings"] = {"ERRORE_TECNICO": 50}
        cycle["tokens"] = 1000
    from cycle_validation.evaluation.trials import Trial

    assert not Trial.model_validate(data).unusable
    for cycle in data["cycles"]:
        cycle["tokens"] = 0
    assert Trial.model_validate(data).unusable


def test_the_summary_lists_the_errato_to_check_operation_by_operation(tmp_path: Path) -> None:
    """25-11: sul grande una variante dava 4 ERRATO da verificare contro 2 della base, e non si
    sapeva quali. Ora il riepilogo li elenca per ciclo e operazione, con il motivo, senza testo."""
    trials = [_trial(tmp_path, "base", 1, ["010"]), _trial(tmp_path, "base", 2, [])]
    text = render_summary(trials)
    assert "## ERRATO da verificare" in text
    assert "| aaaa1111 | errori | 010 | `INCOERENZA_LINGUE` | 1 su 2 |" in text
    assert "## ERRATO da verificare\n" in text and "Nessuno." in render_summary(trials[1:])


def test_the_waiting_table_counts_the_errato_per_variant(tmp_path: Path) -> None:
    """26-11 sera: con il solo totale non si sapeva quale variante dava l'ERRATO in attesa."""
    path = tmp_path / "errori.yaml"
    path.write_text(
        KNOWN.replace(
            '      "030": frase cambiata\n',
            '      "030": frase cambiata\n    in_attesa:\n      "030": "domanda P7"\n',
        ),
        "utf-8",
    )
    known = load_known_errors(path)
    with_errato = [_report("aaaa1111", ["030"]), _report("bbbb2222", [])]
    without = [_report("aaaa1111", []), _report("bbbb2222", [])]
    trials = [
        build_trial(
            name, datetime(2030, 1, 1, 9 + n), reports, [score_cycle(r, known) for r in reports]
        )
        for n, (name, reports) in enumerate((("base", with_errato), ("variante", without)))
    ]
    summary = render_summary(trials)
    assert "| Ciclo | Op | Che cosa aspetta | ERRATO base | ERRATO variante |" in summary
    assert "| aaaa1111 | 030 | domanda P7 | 1 su 1 | 0 su 1 |" in summary


def test_a_failed_cycle_does_not_hide_that_the_model_did_not_answer(tmp_path: Path) -> None:
    """27-11 (revisione del codice): un ciclo non eseguito non ha il conto dei controlli del
    modello, e la prova passava alla regola delle prove vecchie: restava buona e la variante
    risultava scartata per «cicli non eseguiti» invece di rifare la prova."""
    dead = _answers(tmp_path, failed=20, total=20)
    broken = failed_cycle("dddd4444", _known(tmp_path), "guasto")
    with_failed = dead.model_copy(update={"cycles": [*dead.cycles, broken]})
    assert with_failed.unusable
    good = _answers(tmp_path, failed=0, total=20)
    assert not good.model_copy(update={"cycles": [*good.cycles, broken]}).unusable


def test_old_trials_are_rescored_when_the_known_errors_change(tmp_path: Path) -> None:
    # 27-11: errori trovati dopo nel testo delle stampe; le prove fatte si ricalcolano dai
    # loro report.json, senza rifarle
    known = _known(tmp_path)
    root = tmp_path / "prove"
    folder = root / "2030-base"
    reports = [_report("aaaa1111", ["005", "010"]), _report("bbbb2222", [])]
    for report in reports:
        write_outputs(report, folder / report.meta.pdf_sha256[:8])
    scores = [score_cycle(r, known) for r in reports]
    scores.append(failed_cycle("cccc3333", known, "PDF illeggibile"))
    write_trial(build_trial("base", datetime(2030, 1, 1, 9), reports, scores), folder)
    assert load_trials(root)[0].extra_errors == 1  # la 010 non era nella lista
    assert rescore_trials(root, known) == 0
    more = tmp_path / "piu.yaml"
    more.write_text(
        KNOWN.replace(
            '"030": frase cambiata', '"030": frase cambiata\n      "010": codice cambiato'
        ),
        "utf-8",
    )
    assert rescore_trials(root, load_known_errors(more)) == 1
    trial = load_trials(root)[0]
    assert (trial.known_found, trial.known_total, trial.extra_errors) == (2, 3, 0)
    assert trial.failures == 1  # il ciclo non eseguito resta com'era


def test_the_summary_counts_the_false_ok(tmp_path: Path) -> None:
    """27-11 notte: un errore noto mancato con CORRETTO è il caso peggiore (l'operatore si
    fida): il riepilogo lo conta a parte, per variante."""
    trial = _trial(tmp_path, "base", 1, [])
    missed = trial.cycles[0].missed
    missed[0] = missed[0].model_copy(update={"said": "CORRETTO VERIFICATO: uguale al manuale"})
    text = render_summary([trial])
    assert "## Metriche di controllo" in text
    assert f"| base | 1 su {len(missed)} |" in text


def test_the_warnings_are_kept_operation_by_operation(tmp_path: Path) -> None:
    """MG83 (28-11): i WARNING dei cicli senza errori noti, per operazione, per sapere quali
    tagliare. Anche le prove vecchie li prendono dal loro report.json, con il ricalcolo."""
    known = _known(tmp_path)
    clean = _report("bbbb2222", [])
    score = score_cycle(clean, known)
    assert score.warning_ops == {
        op: ["operation_description:EVIDENZA_NON_TROVATA"] for op in ("005", "010", "030")
    }
    root = tmp_path / "prove"
    old = score.model_copy(update={"warning_ops": {}})  # prova scritta prima del 28-11
    trial = build_trial("base", datetime(2030, 1, 1, 9), [clean], [old])
    write_trial(trial, root / "2030-base")
    folder = root / "2030-base" / "bbbb2222"
    folder.mkdir(parents=True)
    (folder / "report.json").write_text(clean.model_dump_json(), "utf-8")
    rescore_trials(root, load_known_errors_empty())
    (trial,) = load_trials(root)
    assert trial.clean_warning_ops() == [
        ("bbbb2222", op, "operation_description:EVIDENZA_NON_TROVATA", 1)
        for op in ("005", "010", "030")
    ]


def load_known_errors_empty():  # type: ignore[no-untyped-def]
    from cycle_validation.evaluation.trials import KnownErrors

    return KnownErrors(cicli={})


def test_the_variants_can_be_compared_with_another_reference(tmp_path: Path) -> None:
    """28-11: la base aveva prove fatte con il codice di prima; con `riferimento.txt` le
    decisioni si prendono contro un'altra variante (per esempio `quasi_finale`)."""
    from cycle_validation.evaluation.trials import REFERENCE_FILE, build_variants, load_reference

    known = _known(tmp_path)
    trials = []
    for name, errato in (("base", []), ("nuova", ["005"]), ("prova", [])):
        for hour in (9, 10):
            reports = [_report("aaaa1111", errato), _report("bbbb2222", [])]
            scores = [score_cycle(r, known) for r in reports]
            trials.append(build_trial(name, datetime(2030, 1, 1, hour), reports, scores))
    assert load_reference(tmp_path) == "base"
    (tmp_path / REFERENCE_FILE).write_text("nuova\n", "utf-8")
    assert load_reference(tmp_path) == "nuova"
    decided = {v.name: v.decision for v in build_variants(trials, "nuova")}
    assert decided["nuova"] == "riferimento"
    assert decided["prova"].startswith("non si tiene: errori stabili 0 contro 1")
    assert build_variants(trials)[0].decision.startswith("si tiene")  # contro la base
