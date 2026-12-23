"""Comandi EJ200 sul PC: `prova-ej200` (cicli EJ200 senza tracce: testi in una cartella
temporanea cancellata alla fine, a schermo solo esiti e conteggi) , `ej200-manuali` (i manuali
citati dalle stampe, cercati su S3) ed `ej200-scegli` / `ej200-aggiungi` (i file per la grande ingestion)."""

from datetime import datetime
from pathlib import Path
from typing import Annotated, Any

import typer

from cycle_validation.cli.common import (
    app,
    aws_reason,
    build_dependencies,
    fail,
    latest_knowledge,
    pdfs_of,
)
from cycle_validation.config import load_profile, load_settings
from cycle_validation.domain.report import Report
from cycle_validation.errors import CycleValidationError
from cycle_validation.evaluation.trials import (
    load_known_errors,
)
from cycle_validation.extract.from_file import FileCycleExtractor
from cycle_validation.kb.local import load_local_knowledge
from cycle_validation.kb.port import KnowledgeBase
from cycle_validation.pipeline import Dependencies, RunRequest, UploadedSheet, run_validation


def _s3_store(bucket: str, region: str | None) -> Any:
    """Lo store S3 con le credenziali dell'ambiente (punto di sostituzione dei test)."""
    try:
        import boto3
    except ImportError as error:
        raise CycleValidationError(
            "Serve boto3: installare l'extra aws (uv sync --extra aws)."
        ) from error
    from cycle_validation.kb.stores import S3ObjectStore

    return S3ObjectStore(boto3.client("s3", region_name=region), bucket)


def _ej200_copies(
    reports: dict[Path, Report], deps: Dependencies, kb: KnowledgeBase, count: int, seed: int
) -> list[str]:
    """MG92: le copie cieche delle stampe appena validate, in memoria; solo conteggi."""
    from dataclasses import replace

    from cycle_validation.evaluation.blind_ej200 import (
        described_ok,
        ej200_copies,
        render_copies,
        run_copies,
    )
    from cycle_validation.evaluation.ej200_local import fingerprint
    from cycle_validation.extract.from_file import MemoryCycleExtractor

    pdf_of = {fingerprint(pdf): pdf for pdf in reports}
    cycles = [
        (fingerprint(pdf), report.cycle, described_ok(report)) for pdf, report in reports.items()
    ]
    copies = ej200_copies(cycles, kb, deps.profile.document_order, count=count, seed=seed)

    def validate(copy: Any) -> Report:
        one = replace(deps, extractor=MemoryCycleExtractor(copy.cycle))
        # il valore cambiato non è nel PDF: il controllo di integrità lo declasserebbe
        request = RunRequest(pdf_path=pdf_of[copy.source], check_integrity=False)
        return run_validation(request, one, None)

    eligible = sum(len(ok) for _, _, ok in cycles)
    return render_copies(run_copies(copies, validate, seed=seed, asked=count, eligible=eligible))


@app.command("prova-ej200")
def ej200_trial(
    cicli: Annotated[list[Path], typer.Argument(help="PDF dei cicli EJ200 o cartelle.")],
    bucket: Annotated[str, typer.Option(help="Bucket S3 della conoscenza EJ200.")],
    conoscenza_ej200: Annotated[
        str, typer.Option(help="Chiave S3 del current.json della conoscenza EJ200.")
    ],
    regione: Annotated[str | None, typer.Option(help="Regione AWS. Vuoto = ambiente.")] = None,
    targhe: Annotated[
        Path | None,
        typer.Option(help="Conoscenza civile per le targhe. Vuoto = l'ultima fotografia."),
    ] = None,
    machines: Annotated[Path | None, typer.Option(help="JSON delle macchine attive.")] = None,
    config: Annotated[
        Path | None, typer.Option(help="settings.yaml. Vuoto = data/settings.yaml se c'è.")
    ] = None,
    cycle_json: Annotated[
        Path | None, typer.Option(help="Ciclo già estratto (JSON), per le prove.", hidden=True)
    ] = None,
    attesi: Annotated[
        Path | None,
        typer.Option(help="Errori noti delle stampe EJ200 (come eval/errori-noti.yaml)."),
    ] = None,
    diagnosi: Annotated[
        bool,
        typer.Option(
            help="0 $: solo lettura delle stampe e ricerca delle fonti nel catalogo, a forme."
        ),
    ] = False,
    cartella: Annotated[
        Path,
        typer.Option(
            help="Dove resta il riepilogo della prova (una sottocartella con data e ora)."
        ),
    ] = Path("runs/ej200"),
    copie_cieche: Annotated[
        int,
        typer.Option(
            help="MG92: dopo la prova, copie con un errore messo dal programma sulle "
            "operazioni uscite CORRETTO (solo conteggi). 0 = nessuna."
        ),
    ] = 0,
    seme: Annotated[
        int, typer.Option(help="Seme delle copie cieche: uno nuovo dà errori nuovi.")
    ] = 1,
    dt: Annotated[
        list[Path] | None,
        typer.Option(
            help="Cartellino operativo (DT), o cartella di DT, da dare ai cicli (ripetibile): si "
            "collega all'operazione dal numero nel cartiglio."
        ),
    ] = None,
    dm: Annotated[
        list[Path] | None,
        typer.Option(help="Data module, o cartella di data module, dei DT (ripetibile)."),
    ] = None,
    doc: Annotated[
        list[Path] | None,
        typer.Option(
            help="MG260: RN, RI, RDR del ciclo, file o cartella (ripetibile): la validazione usa "
            "solo questi e non quelli ingestionati."
        ),
    ] = None,
) -> None:
    """Valida cicli EJ200 sul PC: conoscenza letta da S3, testi dei manuali in una cartella
    temporanea cancellata alla fine; a schermo e nel riepilogo (`--cartella`) solo esiti,
    conteggi e numeri di operazione. Con `--copie-cieche` misura anche quanti errori messi
    dal programma trova (MG92)."""
    import logging

    from cycle_validation.evaluation.ej200_local import (
        catalog_lines,
        cycles_of,
        diagnose_pdf,
        diagnose_sheets,
        remove_leftovers,
        render,
        run_cycles,
        temporary_workdir,
        write_summary,
    )
    from cycle_validation.extract.pvrm320 import parse_pvrm320
    from cycle_validation.extract.technical_sheet import sheet_files
    from cycle_validation.kb.ej200 import Ej200Catalog, Ej200KnowledgeBase

    for path in cicli:
        # 28-11: lanciato con «<cartella EJ200>» copiato dall'esempio, usciva solo «prova non
        # partita (OSError)». Il percorso l'ha scritto l'utente: si può mostrare.
        if "<" in str(path) or ">" in str(path):
            raise fail(
                CycleValidationError(
                    f"«{path}» è l'esempio del comando: al suo posto scrivi il percorso vero "
                    "della cartella con le stampe EJ200 (per esempio C:\\stampe-ej200)."
                )
            )
        if not path.exists():
            raise fail(CycleValidationError(f"Il percorso «{path}» non esiste."))
    pdfs = pdfs_of(cicli)
    if not pdfs:
        raise fail(CycleValidationError("Nessun PDF nei percorsi dati."))
    for path in [*(dt or []), *(dm or [])]:
        if not path.exists():
            raise fail(CycleValidationError(f"Il file «{path}» non esiste."))
    dt, dm = sheet_files(dt or []), sheet_files(dm or [])
    sheets = tuple(UploadedSheet(path.name, path.read_bytes()) for path in dt)
    modules = tuple(UploadedSheet(path.name, path.read_bytes()) for path in dm)
    for path in doc or []:
        if not path.exists():
            raise fail(CycleValidationError(f"Il percorso «{path}» non esiste."))
    documents = tuple(UploadedSheet(path.name, path.read_bytes()) for path in pdfs_of(doc or []))
    leftovers = remove_leftovers()
    if leftovers:
        typer.echo(f"Cancellate {leftovers} cartelle temporanee di una prova interrotta.")
    blind: list[str] = []
    # i messaggi del log possono citare codici EJ200: spenti durante la prova
    logging.disable(logging.CRITICAL)
    try:
        # 28-11: senza --config il modello è l'alias «haiku», che vale solo per l'SDK; con la
        # chiamata diretta (la base) serve l'id completo, che sul PC sta in data/settings.yaml
        if config is None and Path("data/settings.yaml").is_file():
            config = Path("data/settings.yaml")
        settings = load_settings(config)
        settings = settings.model_copy(
            update={"agent": settings.agent.model_copy(update={"save_transcripts": False})}
        )
        known = load_known_errors(attesi) if attesi else None
        civil = load_local_knowledge(targhe or latest_knowledge())
        store = _s3_store(bucket, regione)
        with temporary_workdir() as workdir:
            catalog = Ej200Catalog(store, pointer_key=conoscenza_ej200)
            kb = Ej200KnowledgeBase("ej200", catalog, workdir, store, tags=civil.machine_tags)
            kb.preload()
            printed = [
                f"Conoscenza EJ200 {kb.version}: "
                + ", ".join(f"{name} {count}" for name, count in kb.stats().items())
            ]
            typer.echo(printed[0])
            if diagnosi:
                profile = load_profile("ej200", settings.paths.profiles_dir)
                lines = catalog_lines(catalog.entries())
                for pdf in pdfs:
                    lines += diagnose_pdf(
                        pdf, catalog, profile.file_limits, parse_pvrm320, profile.washing_words
                    )
                lines += diagnose_sheets(
                    dt, kb, cycles_of(pdfs if dt else [], profile.file_limits, parse_pvrm320), dm
                )
                for line in lines:
                    typer.echo(line)
                printed += lines
                outcomes = []
            else:
                deps = build_dependencies(
                    settings,
                    "ej200",
                    kb_dir=None,
                    machines_file=machines,
                    extractor=FileCycleExtractor(cycle_json) if cycle_json else None,
                    out_dir=None,
                    kb=kb,
                )
                reports: dict[Path, Report] = {}

                def validate(pdf: Path) -> Report:
                    request = RunRequest(
                        pdf_path=pdf,
                        technical_sheets=sheets,
                        data_modules=modules,
                        documents=documents,
                    )
                    reports[pdf] = run_validation(request, deps, None)
                    return reports[pdf]

                outcomes = run_cycles(pdfs, validate, known)
                if copie_cieche > 0:
                    blind = _ej200_copies(reports, deps, kb, copie_cieche, seme)
        cleaned = not workdir.exists()
    except Exception as error:  # il messaggio può contenere testo EJ200
        raise fail(CycleValidationError(f"prova non partita ({aws_reason(error)})")) from None
    finally:
        logging.disable(logging.NOTSET)
    for line in [*render(outcomes), *blind] if not diagnosi else []:
        typer.echo(line)
        printed.append(line)
    summary = write_summary(cartella, printed, outcomes, datetime.now())
    typer.echo(
        "Cartella temporanea dei manuali cancellata."
        if cleaned
        else "Attenzione: la cartella temporanea non si è cancellata (vedi DOCUMENTAZIONE)."
    )
    typer.echo(f"Riepilogo: {summary}")


@app.command("rn-dei-dt")
def sheet_rns(
    bucket: Annotated[str, typer.Option(help="Bucket S3 della conoscenza EJ200.")],
    conoscenza_ej200: Annotated[
        str, typer.Option(help="Chiave S3 del current.json della conoscenza EJ200.")
    ],
    cartellini: Annotated[
        list[Path] | None, typer.Argument(help="Cartellini operativi (DT), o la cartella dei DT.")
    ] = None,
    ciclo: Annotated[
        Path | None, typer.Option(help="La stampa del ciclo: aggiunge gli RN della voce «Task».")
    ] = None,
    lavaggi: Annotated[
        Path | None,
        typer.Option(
            help="La cartella di tutti i lavaggi: una sottocartella per ciclo, con la stampa e "
            "una cartella «DT» dentro."
        ),
    ] = None,
    regione: Annotated[str | None, typer.Option(help="Regione AWS. Vuoto = ambiente.")] = None,
) -> None:
    """MG240: gli RN che servono ai DT, con i codici veri: quali cercare e ingestionare e quali
    sono già nella conoscenza. 0 $, non scrive file."""
    from cycle_validation.evaluation.ej200_local import (
        WashingFiles,
        cycles_of,
        needed_rns,
        washing_folders,
    )
    from cycle_validation.extract.pvrm320 import parse_pvrm320
    from cycle_validation.extract.technical_sheet import parse_technical_sheet, sheet_files
    from cycle_validation.ingest.pdf import read_pdf
    from cycle_validation.kb.ej200 import Ej200Catalog
    from cycle_validation.pipeline import SHEET_LIMITS

    given = [*(cartellini or []), *([ciclo] if ciclo else [])]
    for path in [*given, *([lavaggi] if lavaggi else [])]:
        if not path.exists():
            raise fail(CycleValidationError(f"Il percorso «{path}» non esiste."))
    if lavaggi:
        if given or not lavaggi.is_dir():
            text = "`--lavaggi` vuole solo la cartella di tutti i lavaggi."
            raise fail(CycleValidationError(text))
        groups = washing_folders(lavaggi)
    else:
        files = tuple(sheet_files(cartellini or []))
        groups = [WashingFiles("", files, (ciclo,) if ciclo else ())]
    if not any(group.sheets for group in groups):
        raise fail(CycleValidationError("Nella cartella non c'è nessun PDF dei DT."))
    read = []
    for group in groups:
        if group.name:
            typer.echo(group.name)
        sheets = []
        for position, path in enumerate(group.sheets, 1):
            label = f"Cartellino {position} di {len(group.sheets)}"
            try:
                sheet = parse_technical_sheet(read_pdf(path, SHEET_LIMITS))
            except CycleValidationError as error:
                typer.echo(f"{label}: non letto ({type(error).__name__})")
                continue
            sheets.append(sheet)
            typer.echo(
                f"{label}: operazione {sheet.operation or 'non trovata'}, RN {len(sheet.rns)}"
            )
        cycles = cycles_of(group.prints, SHEET_LIMITS, parse_pvrm320)
        if (group.prints or group.name) and not cycles:
            typer.echo("La stampa non si legge: mancano gli RN della voce «Task».")
        read.append((group.name, sheets, cycles))
    try:
        catalog = Ej200Catalog(_s3_store(bucket, regione), pointer_key=conoscenza_ej200)
        lines = needed_rns(read, catalog)
    except Exception as error:  # il messaggio può avere bucket e account
        raise fail(CycleValidationError(f"conoscenza non letta ({aws_reason(error)})")) from None
    for line in lines:
        typer.echo(line)


@app.command("dm-dei-dt")
def sheet_modules(
    lavaggi: Annotated[
        Path,
        typer.Argument(
            help="La cartella di tutti i lavaggi: una sottocartella per ciclo, con la stampa e "
            "una cartella «DT» dentro."
        ),
    ],
    dm: Annotated[
        Path | None,
        typer.Option(help="La cartella dei data module. Vuoto = «data module» accanto ai lavaggi."),
    ] = None,
) -> None:
    """MG250: per ogni lavaggio e ogni DT il file del data module giusto tra quelli che ci sono, e
    quali mancano, con i codici veri. Se i lavaggi hanno una cartella «DM», dice anche se dentro ci
    sono i file giusti (MG253). Tutto sul PC: 0 $, niente AWS, non scrive file."""
    from cycle_validation.evaluation.ej200_local import cycles_of, washing_folders
    from cycle_validation.evaluation.module_match import (
        check_folders,
        match_modules,
        module_folder,
        read_module_files,
    )
    from cycle_validation.extract.pvrm320 import parse_pvrm320
    from cycle_validation.extract.technical_sheet import parse_technical_sheet, sheet_files
    from cycle_validation.ingest.pdf import read_pdf
    from cycle_validation.pipeline import SHEET_LIMITS

    if not lavaggi.is_dir():
        raise fail(CycleValidationError(f"La cartella «{lavaggi}» non esiste."))
    groups = washing_folders(lavaggi)
    if not any(group.sheets for group in groups):
        text = "Nessun lavaggio con una cartella «DT»: serve la cartella che li contiene tutti."
        raise fail(CycleValidationError(text))
    folder = dm or module_folder(lavaggi)
    folders = {group.name: module_folder(lavaggi / group.name) for group in groups}
    if (folder is None or not folder.exists()) and (dm or not any(folders.values())):
        raise fail(CycleValidationError("Cartella dei data module non trovata: indicala con --dm."))
    files, unread = read_module_files(sheet_files([folder]) if folder else [])
    # le cartelle «DM» dentro i lavaggi: anche quei file contano, una volta sola
    own = {}
    for name, inside in folders.items():
        if inside is not None:
            own[name], bad = read_module_files(sheet_files([inside]))
            unread += [f"  {name}, {line.strip()}" for line in bad]
            files += [f for f in own[name] if f.name not in {file.name for file in files}]
    read = []
    for group in groups:
        sheets = []
        for path in group.sheets:
            try:
                sheets.append(parse_technical_sheet(read_pdf(path, SHEET_LIMITS)))
            except CycleValidationError as error:
                unread.append(f"  {group.name}, {path.name}: non si legge ({type(error).__name__})")
        cycles = cycles_of(group.prints, SHEET_LIMITS, parse_pvrm320)
        if not cycles:
            unread.append(f"  {group.name}: la stampa non si legge, valgono solo i DT")
        read.append((group.name, sheets, cycles))
    for line in match_modules(read, files):
        typer.echo(line)
    if unread:
        typer.echo("DA GUARDARE:")
        for line in unread:
            typer.echo(line)
    if own:
        for line in check_folders([(n, sheets, own.get(n)) for n, sheets, _ in read], files):
            typer.echo(line)


@app.command("prova-cartelle")
def try_folders(
    cartella: Annotated[
        Path,
        typer.Argument(
            help="La cartella di un ciclo (la stampa, e dentro «DT», «DM», «RN»…) o quella che "
            "contiene tutti i cicli."
        ),
    ],
) -> None:
    """MG262: ogni ciclo EJ200 con i documenti della sua cartella, come se li caricassi dal frontend:
    fonti, task code e cartellini, **con i codici veri**. Senza modello e senza AWS: 0 $; non scrive
    file. Le descrizioni no: per quelle serve il modello."""
    import logging

    from cycle_validation.evaluation.ej200_local import remove_leftovers, temporary_workdir
    from cycle_validation.evaluation.folder_trial import cycle_folders, try_folder

    if not cartella.is_dir():
        raise fail(CycleValidationError(f"La cartella «{cartella}» non esiste."))
    folders = cycle_folders(cartella)
    if not folders:
        text = "Nessun ciclo: ogni cartella vuole la stampa (un PDF) accanto a «DT», «DM», «RN»."
        raise fail(CycleValidationError(text))
    remove_leftovers()
    settings = load_settings(None)
    profile = load_profile("ej200", settings.paths.profiles_dir)
    logging.disable(logging.CRITICAL)
    try:
        for folder in folders:
            with temporary_workdir() as workdir:
                for line in try_folder(folder, settings, profile, workdir):
                    typer.echo(line)
    finally:
        logging.disable(logging.NOTSET)


@app.command("leggi-documenti")
def read_documents(
    documenti: Annotated[list[Path], typer.Argument(help="PDF di RN, RI, RDR o cartelle.")],
) -> None:
    """MG260: come si leggono i documenti da caricare con il ciclo, 0 $ e senza rete: tipo, codice,
    issue, pagine, scansioni e tempo. Niente codici a schermo: solo se sono quelli del nome del file."""
    from cycle_validation.ingest.uploaded import read_uploaded
    from cycle_validation.kb.ej200 import compact_code
    from cycle_validation.kb.uploaded import identify

    for path in documenti:
        if not path.exists():
            raise fail(CycleValidationError(f"Il percorso «{path}» non esiste."))
    pdfs = pdfs_of(documenti)
    if not pdfs:
        raise fail(CycleValidationError("Nessun PDF nei percorsi dati."))
    good = 0
    for number, path in enumerate(pdfs, 1):
        [document] = read_uploaded([path.read_bytes()], None)
        found = identify(document.pages)
        if document.problem:
            typer.echo(f"{number}. {document.sha256[:8]}: NON LETTO ({document.problem})")
            continue
        same = found is not None and compact_code(found.code) in compact_code(path.stem)
        good += found is not None
        tables = sum(line.startswith("| ") for page in document.pages for line in page.split("\n"))
        typer.echo(
            f"{number}. {document.sha256[:8]}: {found.kind if found else 'NON RICONOSCIUTO'}, "
            f"codice {'uguale al' if same else 'diverso dal'} nome del file, issue "
            f"{found.issue if found and found.issue else 'non letta'}, pagine "
            f"{len(document.pages)}, da trascrivere {len(document.unread)}, righe di tabella "
            f"{tables}, {document.seconds:.1f} s"
        )
    typer.echo(f"Riconosciuti {good} su {len(pdfs)}.")


@app.command("ej200-manuali")
def ej200_manuals(
    cicli: Annotated[list[Path], typer.Argument(help="PDF dei cicli EJ200 o cartelle.")],
    bucket: Annotated[str, typer.Option(help="Bucket S3.")],
    cerca: Annotated[
        list[str],
        typer.Option(
            help="Percorso S3 dove cercare i manuali (ripetibile), per esempio la cartella dove "
            "arrivano i documenti nuovi. Obbligatorio: tutto il bucket è troppo grande."
        ),
    ],
    copia_in: Annotated[
        str | None,
        typer.Option(
            help="Radice del campione QA dell'ingestion militare: ogni file va in "
            "<radice>/<RDR|RN|RI>/raw/<percorso dopo raw>. Vuoto = solo cercare."
        ),
    ] = None,
    conoscenza_ej200: Annotated[
        str | None,
        typer.Option(help="current.json della conoscenza EJ200, per dire se c'è già."),
    ] = None,
    regione: Annotated[str | None, typer.Option(help="Regione AWS. Vuoto = ambiente.")] = None,
    config: Annotated[
        Path | None, typer.Option(help="settings.yaml. Vuoto = data/settings.yaml se c'è.")
    ] = None,
) -> None:
    """I manuali citati dalle stampe EJ200, cercati su S3 per nome (0 $, niente modello).
    Senza `--copia-in` cerca soltanto; con `--copia-in` copia i file trovati nella cartella
    dell'ingestion militare. A schermo solo forme e conteggi, mai i nomi dei file."""
    from cycle_validation.evaluation.ej200_local import fingerprint, read_cycle, search_manuals
    from cycle_validation.extract.pvrm320 import parse_pvrm320
    from cycle_validation.kb.ej200 import Ej200Catalog

    if copia_in is not None and ("SCRIVI-QUI" in copia_in.upper() or "<" in copia_in):
        raise fail(
            CycleValidationError(
                "In --copia-in c'è ancora l'esempio: scrivi la radice del campione QA "
                "dell'ingestion militare su S3 (la parte dopo il nome del bucket)."
            )
        )
    if copia_in is not None and any(
        copia_in.rstrip("/") + "/" == prefix.rstrip("/") + "/"
        or (copia_in.rstrip("/") + "/").startswith(prefix.rstrip("/") + "/")
        for prefix in cerca
        if prefix
    ):
        # 28-11: scrivere sotto raw/ vuol dire toccare gli originali di produzione
        raise fail(
            CycleValidationError(
                "--copia-in sta dentro un percorso di --cerca: lì ci sono gli originali, che non "
                "si toccano. Scrivi la radice del campione QA."
            )
        )
    for path in cicli:
        if not path.exists():
            raise fail(CycleValidationError(f"Il percorso «{path}» non esiste."))
    pdfs = pdfs_of(cicli)
    if not pdfs:
        raise fail(CycleValidationError("Nessun PDF nei percorsi dati."))
    try:
        if config is None and Path("data/settings.yaml").is_file():
            config = Path("data/settings.yaml")
        settings = load_settings(config)
        limits = load_profile("ej200", settings.paths.profiles_dir).file_limits
        store = _s3_store(bucket, regione)
        catalog = Ej200Catalog(store, pointer_key=conoscenza_ej200) if conoscenza_ej200 else None
        cycles = []
        for pdf in pdfs:
            try:
                name = fingerprint(pdf)
            except OSError:
                name = "????????"
            cycles.append((name, read_cycle(pdf, limits, parse_pvrm320)))
        lines = search_manuals(cycles, store, cerca, copia_in, catalog)
    except Exception as error:  # il messaggio può contenere un nome di file EJ200
        raise fail(CycleValidationError(f"ricerca non riuscita ({type(error).__name__})")) from None
    for line in lines:
        typer.echo(line)


@app.command("ej200-scegli")
def ej200_choose(
    bucket: Annotated[str, typer.Option(help="Bucket S3.")],
    originali: Annotated[
        list[str],
        typer.Option(
            help="Percorso S3 degli originali EJ200 (ripetibile): le cartelle RDR, RN, EF sotto "
            "raw/. Si leggono soltanto."
        ),
    ],
    campione: Annotated[
        str,
        typer.Option(
            help="Radice del campione QA che legge l'ingestion: ogni file va in "
            "<radice>/<RDR|RN|RI>/raw/<percorso dopo raw>."
        ),
    ],
    stampe: Annotated[
        list[Path] | None,
        typer.Option(help="Stampe EJ200 (PDF o cartelle): i documenti citati vengono prima."),
    ] = None,
    quanti: Annotated[int, typer.Option(help="PDF EJ200 nel campione alla fine.")] = 350,
    copia: Annotated[bool, typer.Option(help="Copia davvero. Senza: solo i conteggi.")] = False,
    regione: Annotated[str | None, typer.Option(help="Regione AWS. Vuoto = ambiente.")] = None,
    config: Annotated[
        Path | None, typer.Option(help="settings.yaml. Vuoto = data/settings.yaml se c'è.")
    ] = None,
) -> None:
    """MG158: sceglie i file EJ200 più importanti per la grande ingestion (0 $, niente modello)
    e con `--copia` li copia nel campione QA che l'ingestion legge da SageMaker. Solo percorso,
    byte e data dei file; a schermo solo conteggi, mai i nomi."""
    _choose_and_copy(
        bucket, originali, campione, stampe, quanti, copia, regione, config, ("RDR", "RN", "EF")
    )


@app.command("ej200-aggiungi")
def ej200_add(
    bucket: Annotated[str, typer.Option(help="Bucket S3.")],
    originali: Annotated[
        list[str], typer.Option(help="Percorso S3 degli originali EJ200 (ripetibile).")
    ],
    campione: Annotated[str, typer.Option(help="Radice del campione QA.")],
    tipo: Annotated[
        list[str] | None, typer.Option(help="Tipi da aggiungere (ripetibile): RDR, RN, EF.")
    ] = None,
    stampe: Annotated[
        list[Path] | None,
        typer.Option(help="Stampe EJ200 (PDF o cartelle): i documenti citati vengono prima."),
    ] = None,
    quanti: Annotated[int, typer.Option(help="PDF EJ200 nel campione alla fine.")] = 400,
    copia: Annotated[bool, typer.Option(help="Copia davvero. Senza: solo i conteggi.")] = False,
    regione: Annotated[str | None, typer.Option(help="Regione AWS. Vuoto = ambiente.")] = None,
    config: Annotated[
        Path | None, typer.Option(help="settings.yaml. Vuoto = data/settings.yaml se c'è.")
    ] = None,
) -> None:
    """MG158: come `ej200-scegli`, ma aggiunge al campione solo i tipi chiesti (di base RN ed
    EF) fino a `--quanti` PDF EJ200 in tutto; i file già nel campione restano e contano."""
    kinds = tuple(dict.fromkeys(kind.strip().upper() for kind in tipo or ["RN", "EF"]))
    if not kinds or any(kind not in ("RDR", "RN", "EF") for kind in kinds):
        raise fail(CycleValidationError("--tipo: solo RDR, RN o EF."))
    _choose_and_copy(bucket, originali, campione, stampe, quanti, copia, regione, config, kinds)


def _choose_and_copy(
    bucket: str,
    originali: list[str],
    campione: str,
    stampe: list[Path] | None,
    quanti: int,
    copia: bool,
    regione: str | None,
    config: Path | None,
    kinds: tuple[str, ...],
) -> None:
    from cycle_validation.evaluation.ej200_local import read_cycle
    from cycle_validation.evaluation.ej200_selection import (
        choose,
        copy_selection,
        selection_lines,
    )
    from cycle_validation.extract.pvrm320 import parse_pvrm320

    if "SCRIVI-QUI" in campione.upper() or "<" in campione:
        raise fail(CycleValidationError("In --campione c'è ancora l'esempio: scrivi la radice."))
    root = campione.rstrip("/") + "/"
    for prefix in originali:
        if root.startswith(prefix) or prefix.startswith(root):
            raise fail(
                CycleValidationError(
                    "--campione e --originali si sovrappongono: gli originali non si toccano."
                )
            )
    if not 1 <= quanti <= 1000:
        raise fail(CycleValidationError("--quanti tra 1 e 1000."))
    pdfs = pdfs_of(stampe or [])
    try:
        cycles = []
        if pdfs:
            if config is None and Path("data/settings.yaml").is_file():
                config = Path("data/settings.yaml")
            settings = load_settings(config)
            limits = load_profile("ej200", settings.paths.profiles_dir).file_limits
            cycles = [read_cycle(pdf, limits, parse_pvrm320) for pdf in pdfs]
        store = _s3_store(bucket, regione)
        entries = [entry for prefix in originali for entry in store.list_entries(prefix)]
        present = set(store.list_keys(root))
        result = choose(entries, cycles, present, campione, quanti, kinds)
        lines = selection_lines(result, quanti)
        if copia:
            lines += copy_selection(store, result, campione)
        else:
            lines.append("Niente copiato: per copiare, lo stesso comando con --copia.")
    except Exception as error:  # il messaggio può contenere un nome di file EJ200
        raise fail(CycleValidationError(f"scelta non riuscita ({type(error).__name__})")) from None
    for line in lines:
        typer.echo(line)
