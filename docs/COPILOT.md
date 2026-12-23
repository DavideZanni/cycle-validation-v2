# Lavorare sul PC aziendale

**Tu** lanci i blocchi e mandi la foto; **Claude** dice il passo dopo; **Copilot** sempre su **Ask**.
Un passo alla volta, nell'ordine. I numeri delle stampe sono in `docs\DOCUMENTI_MANCANTI.txt`, in fondo («CICLI»).

## 1. Da fare, in ordine

| | Passo | Blocco | Stato |
|:-:|---|:-:|:-:|
| | **B · Il DT in locale** | | |
| 4 | Andare su `feature/dt` | 2.4 | ✅ |
| 5 | Aggiornare, di nuovo (il DT in italiano, 23-12) | 2.1 | **adesso** |
| 6 | Leggere il DT | 2.5 | dopo il 5 |
| 7 | Il DT contro la stampa | 2.6 | dopo il 6 |
| 7b | Ingestionare le RN 1001 e 1006 del lavaggio | 2.8 | quando vuoi, prima dell'8 |
| 8 | Frontend in locale e prova | 2.7 | dopo la risposta di Claude al 7 |
| 9 | Salvare sul ramo e tornare su `develop` | 2.2, 2.4 | dopo l'8 |
| | **C · Quando puoi** | | |
| 10 | Messaggio al cliente | – | |
| 11 | Due targhe | – | |

✅ 23-12: parte A finita (deploy delle 11:12, prove di A3 e supporto cuscinetto giuste).

**Non adesso:** produzione, DT in QA, data module, manuale OEM.

### B · Il DT in locale

Serve un DT vero con la sua stampa: C3, D1 o un ciclo di lavaggio. I file stanno in `C:\stampe-ej200`.

**5. Aggiornare** (sul ramo `feature/dt`): 2.1. **Mandami:** l'ultima riga.

**6. Leggere il DT** (0 $): 2.5, con il DT della 030 del lavaggio.
- **Deve uscire:** `operazione 030, righe 2`; nella riga `cartiglio:` ciclo, descrizione, ultima modifica ed
  emissione `sì` (la revisione `no` va bene); nelle righe `scheda sì`, e nella seconda `(alternative 1)`.
- **Mandami:** tutta l'uscita, anche la parte `--struttura`.

**7. Il DT contro la stampa** (0 $): 2.6, stesso terminale.
- **Deve uscire:** `codice del ciclo uguale sì`, `quella dell'ultima modifica`, `RN dell'operazione nel DT 2 su 2`,
  `scheda uguale in 2 righe su 2`, `ciclo di lavaggio …: sì`. `non nella conoscenza` è previsto finché non hai fatto il 7b.
- **Mandami:** da `Cartellino 1 di 1` in giù e la riga `ciclo di lavaggio`.
- Poi rifai 6 e 7 con il DT della 020: `righe 36`, e `RN dell'operazione nel DT 0 su 1`.

**7b. Ingestionare le RN della 030** (1001 e 1006, l'ultima issue): 2.8. Il DT e il data module **non** si ingestionano.
- **Mandami:** la foto della **sola cella 6**. Poi rifai il 7 con il DT della 030: deve uscire `P/N 1 pag. 1` e, per il
  data module della riga 1, `data module non trovato` (il DT scrive 04E, la RN 04A).

**8. Prova dal frontend:** 2.7, poi Run and Debug → il frontend e **«CV v2»**, `http://localhost:3000`, **SSO**,
parte EJ200. Carica la stampa, e il DT in «Dettaglio tecnico (DT)». Costa come una validazione
normale, anche il lavaggio.
- **Deve uscire, riparazione:** nella colonna DT `No errors found. Intestazione del DT uguale al ciclo: …`;
  `N/A` dove non hai caricato un DT; le altre colonne come sempre.
- **Deve uscire, lavaggio:** nella colonna DT l'esito del cartellino, o `Manca il cartellino`; `N/A` dove la
  stampa non cita un DT (010 e 060). Le altre colonne hanno i loro esiti, come in QA.
- **Mandami:** la tabella.

**9. Salvare e tornare:** ferma «CV v2», 2.2 Blocco 1, 2.4 Blocco 3, 2.4 Blocco 2, poi 2.1.
- **Deve uscire:** `## feature/dt...origin/feature/dt` senza `[ahead ...]`, poi `Sei nella v2, ramo develop`.
- **Mandami:** queste due righe.

### C · Quando puoi

**10. Messaggio al cliente:** `docs\DOCUMENTI_MANCANTI.txt`, paragrafo «Da chiedere al cliente» e le righe da 1 a 5.
**Mandami:** che cosa hai avuto e con che issue.

**11. Due targhe:** chiedi a chi cura i dati delle macchine di controllare e aggiungere quella della 010 e quella
della 035 di D1. **Mandami:** sì o no per ognuna, senza la sigla.

---

## 2. I blocchi (terminale di VS Code)

**Entrare nella v2** (se il terminale è nuovo):

```powershell
$c = @(Get-ChildItem $env:CV_PROGETTI -Directory -Depth 1 -Filter app_cycle_validation_v2)
if ($c.Count -eq 1) { Set-Location $c[0].FullName; "Sei nella v2, ramo " + (git branch --show-current) } else { "FERMO: cartelle app_cycle_validation_v2 trovate: " + $c.Count }
```

- **Deve uscire:** `Sei nella v2, ramo feature/dt` per la parte B, se no `ramo develop`.

### 2.1 Aggiornare il codice sul PC

Su `feature/dt` scarica da solo la versione `dt`.

```powershell
$ramo = git branch --show-current; if ($ramo -eq "feature/dt" -and -not $versione) { $versione = "dt" }
$tmp = Join-Path $env:TEMP "cv2-aggiornamento"; Remove-Item -Recurse -Force $tmp -ErrorAction SilentlyContinue
git clone --quiet --depth 1 https://DavideZanni@github.com/DavideZanni/cycle-validation-v2.git $tmp
if ($versione) { git -C $tmp fetch --quiet --depth 1 origin $versione; git -C $tmp checkout --quiet FETCH_HEAD; "versione: " + (git -C $tmp rev-parse --short HEAD) }
$qui = (Get-Location).ProviderPath; $mirror = "src", "tests", "prompts", "eval\varianti", "examples"
$ok = (Test-Path "$tmp\src\cycle_validation\pipeline.py") -and ((Split-Path -Leaf $qui) -eq "app_cycle_validation_v2") -and -not ($versione -eq "dt" -and $ramo -ne "feature/dt"); if (-not $ok) { "FERMO: download non riuscito, terminale non nella cartella app_cycle_validation_v2 o versione dt fuori da feature/dt. Niente cambiato." }
if ($ok) { $tolti = @(foreach ($d in $mirror) { if (Test-Path $d) { Get-ChildItem $d -Recurse -File | Where-Object { $_.FullName -notmatch '\\__pycache__\\' -and -not (Test-Path -LiteralPath (Join-Path $tmp $_.FullName.Substring($qui.Length + 1))) } } }) + @(Get-ChildItem docs -File -Filter *.md | Where-Object { -not (Test-Path -LiteralPath "$tmp\docs\$($_.Name)") -and -not (git ls-files -- "docs/$($_.Name)") }); $tolti | ForEach-Object { "tolto: " + $_.FullName.Substring($qui.Length + 1); Remove-Item -LiteralPath $_.FullName -Force } }
if ($ok) { foreach ($d in $mirror) { robocopy "$tmp\$d" $d /MIR /XD __pycache__ /NFL /NDL /NJH /NJS /NP | Out-Null }; foreach ($d in "docs", "config") { robocopy "$tmp\$d" $d /E /NFL /NDL /NJH /NJS /NP | Out-Null } }
if ($ok) { Copy-Item "$tmp\app_backend.py", "$tmp\requirements.txt", "$tmp\pyproject.toml", "$tmp\README.md", "$tmp\.gitignore" . -Force; Copy-Item "$tmp\eval\errori-noti.yaml", "$tmp\eval\campagna.yaml" eval -Force }
if ($ok) { Remove-Item -Recurse -Force eval\casi\sintetici, eval\modelli -ErrorAction SilentlyContinue; Get-ChildItem src, tests -Recurse -Directory -Filter __pycache__ | Remove-Item -Recurse -Force; Remove-Item -Recurse -Force .pytest_cache, .mypy_cache, .ruff_cache -ErrorAction SilentlyContinue }
if ($ok) { Set-Content .python-version "3.14" -Encoding ascii }
Remove-Item -Recurse -Force $tmp -ErrorAction SilentlyContinue; Remove-Variable versione -ErrorAction SilentlyContinue
if ($ok) { uv run pytest }
```

- **Deve uscire:** forse qualche `tolto: ...`, poi `... passed`, nessun `failed`.
- **Mandami:** l'ultima riga e le righe `tolto:` (con `failed`: l'elenco `FAILED`).

### 2.2 Salvare nel repository aziendale

**Blocco 1: commit**

```powershell
git rm -r -q --ignore-unmatch eval/casi/sintetici eval/modelli
git rm -r -q --cached --ignore-unmatch docs
git add app_backend.py requirements.txt src tests docs/DOCUMENTAZIONE.md examples eval/errori-noti.yaml eval/campagna.yaml eval/varianti config prompts pyproject.toml uv.lock README.md .gitignore .python-version Dockerfile ../buildspec.yml
git add docs
if (Test-Path vendor) { git add vendor }
git status --short
git commit -m "v2: aggiornamento dal repository personale"
```

- **Deve uscire:** righe `M`/`A`/`D` solo nelle cartelle del `git add`, niente `data/` o `runs/`.
  `nothing to commit` va bene: vai avanti.

**Blocco 2: push** su `develop` (fa partire la pipeline di QA)

```powershell
git fetch --quiet origin develop
$branch = git branch --show-current
$fuori = git diff --name-only --diff-filter=d origin/develop...HEAD | Where-Object { $_ -and $_ -notmatch '^app_cycle_validation_v2/(src|tests|examples|eval/varianti|config|prompts|vendor)/|^app_cycle_validation_v2/(app_backend\.py|requirements\.txt|pyproject\.toml|uv\.lock|README\.md|\.gitignore|\.python-version|Dockerfile|docs/(DOCUMENTAZIONE|NUOVE_FUNZIONALITA)\.md|docs/Appunti[^/]*/[^/]+|eval/errori-noti\.yaml|eval/campagna\.yaml)$|^buildspec\.yml$' }
if ($branch -ne "develop") {
  "FERMO: sei sul branch '$branch', non su develop. Niente push."
} elseif ($fuori) {
  "FERMO: nei tuoi commit ci sono file fuori dalle cartelle previste. Niente push:"; $fuori
} else {
  git merge --quiet --no-edit origin/develop
  if ($LASTEXITCODE -ne 0) {
    git merge --abort; "FERMO: su develop ci sono modifiche che si scontrano con le tue. Niente push."
  } else {
    git push origin develop; git log --oneline -1; git status -sb | Select-Object -First 1
  }
}
```

- **Deve uscire:** `## develop...origin/develop` senza `[ahead ...]`. `Everything up-to-date` va
  bene.

### 2.3 Deploy in QA (dopo 2.1 e 2.2, quando lo dice Claude)

1. **Pipeline** (account **CI/CD**, `eu-south-1`): tutti i passi verdi (10-20 minuti).
2. **ECR** (account **QA**): in cima un'immagine **nuova** con `latest`.
3. **ECS** (account **QA**): servizio della cycle validation → **Update** → **Force new
   deployment**; aspetta il task nuovo *Running* e il vecchio fermo.
- **Deve uscire:** `Configurazione: modello …, EJ200 acceso` nel log, con l'ora di adesso.

### 2.4 Il ramo del DT (`feature/dt`, non va in QA)

**Blocco 1: andare su `feature/dt`** (prima salva: 2.2 Blocco 1)

```powershell
$sporchi = git status --short --untracked-files=no
if ($sporchi) { "FERMO: file cambiati e non salvati (prima 2.2 Blocco 1). Niente cambiato:"; $sporchi } else {
  git fetch --quiet origin
  if (git rev-parse --quiet --verify refs/remotes/origin/feature/dt) { git checkout --quiet feature/dt; git merge --quiet --ff-only origin/feature/dt }
  else { git checkout --quiet develop; git merge --quiet --ff-only origin/develop; git checkout --quiet -b feature/dt; git push --quiet -u origin feature/dt }
  "Sei nella v2, ramo " + (git branch --show-current)
}
```

**Blocco 2: tornare su `develop`** (i file non salvati li mette da parte con `git stash`, non si perdono)

```powershell
if ($true) {
  $da = git branch --show-current
  if (git status --short --untracked-files=no) { git stash push --quiet -m "prima di develop, da $da"; "messi da parte i file cambiati su $da (git stash list)" }
  git fetch --quiet origin develop; git checkout --quiet develop
  if ($LASTEXITCODE -ne 0) { "FERMO: non riesco a passare su develop (foto a Claude). Sei ancora su " + (git branch --show-current) } else {
    git merge --quiet --ff-only origin/develop; "Sei nella v2, ramo " + (git branch --show-current)
  }
}
```

**Blocco 3: push su `feature/dt`**

```powershell
git fetch --quiet origin develop
$branch = git branch --show-current
$fuori = git diff --name-only --diff-filter=d origin/develop...HEAD | Where-Object { $_ -and $_ -notmatch '^app_cycle_validation_v2/(src|tests|examples|eval/varianti|config|prompts|vendor)/|^app_cycle_validation_v2/(app_backend\.py|requirements\.txt|pyproject\.toml|uv\.lock|README\.md|\.gitignore|\.python-version|Dockerfile|docs/(DOCUMENTAZIONE|NUOVE_FUNZIONALITA)\.md|docs/Appunti[^/]*/[^/]+|eval/errori-noti\.yaml|eval/campagna\.yaml)$|^buildspec\.yml$' }
if ($branch -ne "feature/dt") { "FERMO: sei sul branch '$branch', non su feature/dt. Niente push." }
elseif ($fuori) { "FERMO: nei tuoi commit ci sono file fuori dalle cartelle previste. Niente push:"; $fuori }
else { git push -u origin feature/dt; git log --oneline -1; git status -sb | Select-Object -First 1 }
```

- **Deve uscire:** `Sei nella v2, ramo …`; dopo il push `## feature/dt...origin/feature/dt` senza `[ahead ...]`.

### 2.5 Leggere il DT

```powershell
if ($true) {
  [Console]::OutputEncoding = [Text.Encoding]::UTF8; $env:PYTHONIOENCODING = "utf-8"
  $dt = (Read-Host "Percorso del DT (Ctrl+V, Invio)").Trim().Trim('"')
  if (-not (Test-Path -LiteralPath $dt -PathType Leaf)) { "FERMO: file non trovato, ricopia il percorso." } else {
    uv run cycle-validation leggi-dt $dt
    uv run cycle-validation leggi-dt $dt --struttura 1
  }
}
```

- **Deve uscire:** l'operazione giusta e, nella riga `cartiglio:`, ciclo, descrizione, emissione e revisione (o
  ultima modifica) `sì`. In un DT di riparazione `righe 0` va bene.

### 2.6 Il DT contro la stampa (dopo 2.5, stesso terminale)

```powershell
if ($true) {
  [Console]::OutputEncoding = [Text.Encoding]::UTF8; $env:PYTHONIOENCODING = "utf-8"
  $ciclo = (Read-Host "Percorso della stampa di quel DT (Ctrl+V, Invio)").Trim().Trim('"')
  if (-not (Test-Path -LiteralPath $ciclo -PathType Leaf)) { "FERMO: file non trovato, ricopia il percorso." } elseif (-not $dt) { "FERMO: manca il DT: prima il blocco 2.5." } else {
    uv run cycle-validation prova-ej200 $ciclo --dt $dt --diagnosi --bucket (Get-Content data/bucket.txt) --conoscenza-ej200 "Manufacturing AI/ingestion-v2-test-qa-output/knowledge/ej200/current.json" --regione eu-south-1
  }
}
```

- **Deve uscire:** `contro il ciclo: codice del ciclo uguale sì; data scritta nella …: quella della revisione` (o
  `quella dell'ultima modifica`, o `quella dell'emissione`). Con `un'altra` fermati e manda la foto.

### 2.7 Il frontend in locale su `develop`

```powershell
if ($true) {
  $fe = @(Get-ChildItem $env:CV_PROGETTI -Directory -Depth 1 -Filter app_frontend_react)
  if ($fe.Count -ne 1) { "FERMO: cartelle app_frontend_react trovate: " + $fe.Count } else {
    Push-Location $fe[0].FullName
    $sporchi = git status --short --untracked-files=no
    if ($sporchi) { "FERMO: nel frontend ci sono file cambiati. Niente cambiato:"; $sporchi } else {
      git fetch --quiet origin develop; $prima = git rev-parse HEAD
      git checkout --quiet develop; git merge --quiet --ff-only origin/develop
      if (git diff --name-only $prima HEAD -- package.json package-lock.json) { npm install }
      "Frontend, ramo " + (git branch --show-current) + "; dt_files nel codice: " + $(if (git grep -q dt_files) { "sì" } else { "no" })
    }
    Pop-Location
  }
}
```

- **Deve uscire:** `Frontend, ramo develop; dt_files nel codice: sì`.

### 2.8 Ingestionare le RN (SageMaker)

1. Console AWS, account **QA** → **S3**: il bucket → `Manufacturing AI/` → `ingestion-v2-test-qa/` → `RN/` → `raw/` →
   `RN/` → **Upload** dei 2 PDF (il nome ha codice e issue). **Mai** in `Manufacturing AI/raw/`: lì ci sono gli originali.
2. Apri `avvio_sagemaker.ipynb` in `ingestion_v2`. **Niente pull** e niente cella 8.
3. Cella 1: `PROGRAM = "ej200"`, `WORKERS = 2`. Poi le celle 2, 3 e 4, una alla volta. *Deve uscire* nella 2
   `Codice: develop @ a5e00b7` (con un altro codice **fermati** e dimmelo), nella 4 `Lucchetto: assente, si può lanciare.`
4. Cella 5: il giro (pochi minuti; il 22-12 è costato 0,71 $). Tieni aperta la scheda. Se dopo 5 minuti gira
   ancora, apri un Terminal di SageMaker e lancia questo (0 $, solo conteggi):

```bash
cd "$(dirname "$(ls -d ~/*/ingestion_v2 | head -1)")/ingestion_v2" && ps -eo etime,time,%cpu,%mem,args | grep "[i]ngestion.cli run" | cut -c1-80; .venv/bin/python - <<'EOF'
import json, boto3, collections, datetime
td = json.load(open("docs/allegati_deploy_qa/ej200/4_task-definition.json"))["containerDefinitions"][0]
env = {e["name"]: e["value"] for e in td["environment"]}
b, p = env["INGESTION_STORE_BUCKET"], env["INGESTION_STORE_PREFIX"]
s3 = boto3.client("s3", region_name=env["INGESTION_MODEL_REGION"])
oggi = datetime.datetime.now(datetime.timezone.utc).date()
conta = collections.Counter()
for page in s3.get_paginator("list_objects_v2").paginate(Bucket=b, Prefix=p):
    for o in page.get("Contents", []):
        if o["LastModified"].date() == oggi:
            conta[o["Key"][len(p):].split("/")[0]] += 1
for k, v in sorted(conta.items()):
    print(f"{v:5}  {k}")
print("Scritti oggi:", sum(conta.values()), "alle", datetime.datetime.now().strftime("%H:%M"))
EOF
```

   Dopo 15 minuti ancora in corso: **Interrupt** sulla cella 5, mai chiudere il kernel, e dimmelo.
5. Cella 6. *Deve uscire:* `Indice: published`, `Versione nuova: sì`, circa 700 saltati.
6. **Edit → Clear All Outputs**, salva, **Stop** dello spazio.

---

## 3. Se qualcosa non va

| Cosa vedi | Cosa fare |
|---|---|
| `Token has expired`, `SSO session` | `aws sso login`, poi rilancia |
| errore sui certificati | chiudi e riapri VS Code; se resta, foto a Claude |
| `FERMO: ...`, `failed`, push rifiutato, `Repository not found` | foto a Claude; mai `--force` |
| pipeline con un passo rosso | foto delle ultime righe del log (copri i secret); non rifare Salvare |
| la v2 in QA non parte | foto a Claude: dà il blocco per tornare indietro (`git revert` su `develop`) |
| targhe Warning, `Server refuses SSL` nel log | Redshift in pausa: chiedi al collega |
| `Failed to publish CloudWatch metric` nel log | niente, non ferma nulla |

**Mai foto di:** `runs\mutazioni\errori.yaml`, `data\errori-nascosti.yaml`, `data\nascosti\`,
`data\pc.env`, `report.md`, `prestazioni.md` interi, `transcripts`,
`runs\manuali-da-ingestionare.txt`, pagine AWS con bucket o account. Nei messaggi a Claude niente
codici veri.
