# Lavorare sul PC aziendale

**Tu** lanci i blocchi e mandi la foto; **Claude** dice il passo dopo; **Copilot** sempre su **Ask**.
Un passo alla volta, nell'ordine.

## 1. Da fare

| | Che cosa | Blocco | Quando |
|:-:|---|:-:|---|
| | **A · Sul PC: i DT del lavaggio** | | |
| 1 | Aggiornare il codice | 2.1 | **adesso** |
| 2 | Salvare su `feature/dt` | 2.2 | dopo l'1 |
| 3 | Ingestionare le RN 1001 e 1006 (DT della 030) | 2.3 | dopo il 2 |
| 4 | Tutti i DT contro la stampa | 2.4 | dopo il 3 |
| 5 | Ingestionare le altre RN dei DT | 2.3 | dopo la risposta di Claude al 4 |
| 6 | Prova dal frontend in locale | 2.5 | dopo il 5 |
| 7 | Tornare su `develop` | 2.6 | dopo il 6 |
| | **B · Da chiedere agli altri** | | |
| 8 | Messaggio al cliente | – | quando vuoi |
| 9 | Due targhe | – | quando vuoi |
| | **C · Da decidere (basta un sì o un no)** | | |
| 10 | Controllare anche il file del data module | – | quando vuoi |
| 11 | I tempi fuori dalle descrizioni anche in QA | – | quando vuoi |

La parte A resta sul ramo `feature/dt`: **niente va in QA**. **Più avanti:** produzione, DT in QA, manuale OEM.

### A · Sul PC

**1. Aggiornare.** Blocco «Entrare nella v2» (se il terminale è nuovo), poi 2.1.
- **Deve uscire:** `versione: …`, poi `... passed` e nessun `failed`.
- **Mandami:** l'ultima riga. Con `failed` **non salvare**: manda l'elenco `FAILED`.

**2. Salvare.** 2.2 Blocco 1, poi Blocco 2.
- **Deve uscire:** `## feature/dt...origin/feature/dt` senza `[ahead ...]`.
- **Mandami:** niente, se è uguale.

**3. Ingestionare le RN della 030** (1001 e 1006, l'ultima issue). 2.3. I DT e i data module **non** si ingestionano.
- **Deve uscire:** `Indice: published`, `Versione nuova: sì`.
- **Mandami:** la foto della **sola cella 6**.

**4. Tutti i DT contro la stampa** (0 $). 2.4: prima chiede la **cartella** dei DT, poi il **file** PDF della stampa.
- **Deve uscire:** da `Cartellino 1 di 6` a `6 di 6`, e in ognuno `codice del ciclo uguale sì`.
  - 020: `righe 36`; i P/N delle 9 pagine: `1 4 1 2 | 2 1 1 1 | 2 1 1 1 | 2 1 1 1 | 1 1 2 2 | 1 1 1 1 | 1 1 1 1 |
    2 1 2 1 1 | 1 2`, e nella riga 36 `1`.
  - 030: `righe 2`, P/N `2` e `1`, `RN dell'operazione nel DT 2 su 2`. Nella riga 1 il data module `non trovato` è
    giusto: il DT scrive 04E, la RN 04A.
  - `RN non nella conoscenza` nelle altre operazioni è previsto: sono le RN del passo 5.
  - 045 e 055 (preservazione): può uscire `righe 0`. Manda la foto lo stesso.
- **Mandami:** da `Cartellino 1 di 6` in giù e la riga `ciclo di lavaggio`: una o due foto.

**5. Ingestionare le altre RN.** Come il 3, con le RN che ti dice Claude dopo il 4 (sono nella prima colonna dei DT).
- **Deve uscire** e **mandami:** come nel 3.

**6. Prova dal frontend** (costa come una validazione normale). 2.5, poi Run and Debug → il frontend e **«CV v2»**,
`http://localhost:3000`, **SSO**, parte EJ200. Carica la stampa del lavaggio e i 6 DT in «Dettaglio tecnico (DT)».
- **Deve uscire:** nella colonna DT l'esito di ogni cartellino, `N/A` nella 010 e nella 060. Le altre colonne hanno i
  loro esiti, come in QA.
- **Mandami:** la tabella.

**7. Tornare su `develop`.** Ferma «CV v2», poi 2.6 Blocco 1.
- **Deve uscire:** `Sei nella v2, ramo develop`. **Mandami:** questa riga.

### B · Da chiedere agli altri

**8. Al cliente** (i codici sono in `docs\DOCUMENTI_MANCANTI.txt`, righe da 1 a 5):
- le 3 RI che mancano; la più importante è la n. 1;
- la RN n. 4: serve la issue 09, o va bene la 15?
- il manuale OEM n. 5: serve la change 56, o va bene la 57?
- DT della 030: è fermo alla RN 1001 issue 10, adesso c'è la 15. Il data module giusto è 04E o 04A?
- DT della 020: il ciclo cita la RN 1049, che nel DT non c'è. È un errore del ciclo o del DT?

**Mandami:** le risposte, e la issue dei documenti che ti danno.

**9. Due targhe.** Chi cura i dati delle macchine controlla quella della 010 e quella della 035 di D1.
**Mandami:** sì o no per ognuna, senza la sigla.

### C · Da decidere

**10. Il file del data module** che carichi oggi si riceve ma non si controlla. Vuoi che si controlli che sia quello
scritto nel DT e che contenga il «METODO» indicato?

**11. I tempi** nelle stampe «CON TEMPI» finiscono nel titolo e nelle descrizioni. È corretto solo sul ramo `dt`: vuoi
la correzione anche su `main`, per il prossimo deploy in QA?

---

## 2. I blocchi (terminale di VS Code)

**Entrare nella v2** (se il terminale è nuovo):

```powershell
$c = @(Get-ChildItem $env:CV_PROGETTI -Directory -Depth 1 -Filter app_cycle_validation_v2)
if ($c.Count -eq 1) { Set-Location $c[0].FullName; "Sei nella v2, ramo " + (git branch --show-current) } else { "FERMO: cartelle app_cycle_validation_v2 trovate: " + $c.Count }
```

- **Deve uscire:** `Sei nella v2, ramo feature/dt`. Con `ramo develop`: 2.6 Blocco 2.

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

**Blocco 2: push** su `feature/dt` (non va in QA)

```powershell
git fetch --quiet origin develop
$branch = git branch --show-current
$fuori = git diff --name-only --diff-filter=d origin/develop...HEAD | Where-Object { $_ -and $_ -notmatch '^app_cycle_validation_v2/(src|tests|examples|eval/varianti|config|prompts|vendor)/|^app_cycle_validation_v2/(app_backend\.py|requirements\.txt|pyproject\.toml|uv\.lock|README\.md|\.gitignore|\.python-version|Dockerfile|docs/(DOCUMENTAZIONE|NUOVE_FUNZIONALITA)\.md|docs/Appunti[^/]*/[^/]+|eval/errori-noti\.yaml|eval/campagna\.yaml)$|^buildspec\.yml$' }
if ($branch -ne "feature/dt") {
  "FERMO: sei sul branch '$branch', non su feature/dt. Niente push."
} elseif ($fuori) {
  "FERMO: nei tuoi commit ci sono file fuori dalle cartelle previste. Niente push:"; $fuori
} else {
  git push -u origin feature/dt; git log --oneline -1; git status -sb | Select-Object -First 1
}
```

- **Deve uscire:** `## feature/dt...origin/feature/dt` senza `[ahead ...]`. `Everything up-to-date` va bene.

### 2.3 Ingestionare le RN (SageMaker)

1. Console AWS, account **QA** → **S3**: il bucket → `Manufacturing AI/` → `ingestion-v2-test-qa/` → `RN/` → `raw/` →
   `RN/` → **Upload** dei PDF delle RN (il nome ha codice e issue). **Mai** in `Manufacturing AI/raw/`: lì ci sono gli originali.
2. Apri `avvio_sagemaker.ipynb` in `ingestion_v2`. **Niente pull** e niente cella 8.
3. Cella 1: `PROGRAM = "ej200"`, `WORKERS = 2`. Poi le celle 2, 3 e 4, una alla volta. *Deve uscire* nella 2
   `Codice: develop @ a5e00b7` (con un altro codice **fermati** e dimmelo), nella 4 `Lucchetto: assente, si può lanciare.`
4. Cella 5: il giro (pochi minuti; una RN il 22-12 è costata 0,71 $). Tieni aperta la scheda.
   Dopo 15 minuti ancora in corso: **Interrupt** sulla cella 5, mai chiudere il kernel, e dimmelo.
5. Cella 6. *Deve uscire:* `Indice: published`, `Versione nuova: sì`, circa 700 saltati.
6. **Edit → Clear All Outputs**, salva, **Stop** dello spazio.

### 2.4 Tutti i DT contro la stampa

```powershell
if ($true) {
  [Console]::OutputEncoding = [Text.Encoding]::UTF8; $env:PYTHONIOENCODING = "utf-8"
  $dt = (Read-Host "Cartella dei DT (Ctrl+V, Invio)").Trim().Trim('"')
  $ciclo = (Read-Host "File PDF della stampa (Ctrl+V, Invio)").Trim().Trim('"')
  if (-not (Test-Path -LiteralPath $dt)) { "FERMO: DT non trovati, ricopia il percorso." } elseif (-not (Test-Path -LiteralPath $ciclo -PathType Leaf)) { "FERMO: la stampa dev'essere un file PDF, ricopia il percorso." } else {
    uv run cycle-validation prova-ej200 $ciclo --dt $dt --diagnosi --bucket (Get-Content data/bucket.txt) --conoscenza-ej200 "Manufacturing AI/ingestion-v2-test-qa-output/knowledge/ej200/current.json" --regione eu-south-1
  }
}
```

- Il percorso si copia da Esplora file con **Ctrl+Shift+C** sulla cartella o sul file. Va bene anche un DT solo.
- **Deve uscire:** `data scritta nella …: quella dell'ultima modifica` (o `della revisione`, o `dell'emissione`). Con
  `un'altra` manda la foto.

### 2.5 Il frontend in locale su `develop`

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

### 2.6 Cambiare ramo

**Blocco 1: tornare su `develop`** (i file non salvati li mette da parte con `git stash`, non si perdono)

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

**Blocco 2: andare su `feature/dt`** (prima salva: 2.2 Blocco 1)

```powershell
$sporchi = git status --short --untracked-files=no
if ($sporchi) { "FERMO: file cambiati e non salvati (prima 2.2 Blocco 1). Niente cambiato:"; $sporchi } else {
  git fetch --quiet origin
  if (git rev-parse --quiet --verify refs/remotes/origin/feature/dt) { git checkout --quiet feature/dt; git merge --quiet --ff-only origin/feature/dt }
  else { git checkout --quiet develop; git merge --quiet --ff-only origin/develop; git checkout --quiet -b feature/dt; git push --quiet -u origin feature/dt }
  "Sei nella v2, ramo " + (git branch --show-current)
}
```

- **Deve uscire:** `Sei nella v2, ramo …` con il ramo giusto.

---

## 3. Se qualcosa non va

| Cosa vedi | Cosa fare |
|---|---|
| `Token has expired`, `SSO session` | `aws sso login`, poi rilancia |
| errore sui certificati | chiudi e riapri VS Code; se resta, foto a Claude |
| `FERMO: ...`, `failed`, push rifiutato, `Repository not found` | foto a Claude; mai `--force` |
| la v2 in QA non parte | foto a Claude: dà il blocco per tornare indietro (`git revert` su `develop`) |
| targhe Warning, `Server refuses SSL` nel log | Redshift in pausa: chiedi al collega |
| `Failed to publish CloudWatch metric` nel log | niente, non ferma nulla |

**Mai foto di:** `runs\mutazioni\errori.yaml`, `data\errori-nascosti.yaml`, `data\nascosti\`,
`data\pc.env`, `report.md`, `prestazioni.md` interi, `transcripts`,
`runs\manuali-da-ingestionare.txt`, pagine AWS con bucket o account. Nei messaggi a Claude niente
codici veri.
