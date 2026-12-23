# Lavorare sul PC aziendale

**Tu** lanci i blocchi e mandi la foto; **Claude** dice il passo dopo; **Copilot** sempre su **Ask**.
Un passo alla volta, nell'ordine.

## 1. Da fare

| | Che cosa | Blocco | Quando |
|:-:|---|:-:|---|
| | **A · Sul PC: i DT del lavaggio** | | |
| 1 | Aggiornamento; cartelle `DM` giuste in tutti e 5; prova su M01, M03, M04 e M12 | – | ✅ |
| 2 | Salvare nel repository aziendale | 2.2 | **adesso**, se non l'hai già fatto |
| 3 | I 10 data module che mancano: chiederli al cliente (passo 10) | 2.4 Blocco 3 | quando arrivano, non blocca il resto |
| 4 | Tre foto | – | quando vuoi |
| 5 | L'elenco delle RN, tutti i lavaggi insieme | 2.4 Blocco 1 | **adesso** |
| 6 | Cercare e ingestionare le RN dell'elenco | 2.3 | dopo il 5 |
| 7 | Rifare la prova su tutti e 5, con le RN | 2.4 Blocco 2 | dopo il 6 |
| 8 | Prova dal frontend in locale | 2.5 | dopo il 7 |
| 9 | Tornare su `develop` | 2.6 | dopo l'8 |
| | **B · Da chiedere agli altri** | | |
| 10 | Messaggio al cliente | – | quando vuoi |
| 11 | Due targhe | – | quando vuoi |

La parte A resta sul ramo `feature/dt`: **niente va in QA**. **Più avanti:** deploy in QA con i tempi tolti dalle
descrizioni (MG238) e la lettura delle stampe che si fermavano a pagina 3 (MG241), produzione, DT in QA, manuale OEM.

### A · Sul PC

I lavaggi si chiamano con il pezzo che cambia nel nome della cartella: M01, M03, M04, M10, M12.

**2. Salvare.** 2.2 Blocco 1 e Blocco 2.
- **Deve uscire:** `## feature/dt...origin/feature/dt`. **Mandami:** la foto.

**3. I data module che mancano.** Tu hai solo i 5 file di `data module`: gli altri si chiedono al cliente. I codici sono in fondo a 2.4 Blocco 3, righe `da scaricare`: 6 per M03, 1 per
M04, 3 per M12. M01 e M10 sono a posto. Ogni file va in `data module` e nella `DM` di quel lavaggio, poi rilancia.
- Attento alla **lettera**: 13A non è 13E. I tuoi 13E, 17E e 19E nessun DT li scrive: servono 13A, 17A e 19A.
- Uno ha il codice incompleto (M03 050): al DT manca il «70» dopo `E2-A-`.
- Se uno non si trova, vai avanti e dimmelo: la prova si fa lo stesso.
- **Deve uscire:** `giusta` per tutti e 5, senza righe `da scaricare`. **Mandami:** la foto da `LE CARTELLE DM DEI LAVAGGI` in giù.

**4. Tre foto.** Con lo schermo dritto e il testo grande.
- **M01, DT 030, righe da 20 a 33** (le pagine da 6 a 10): la 20 è senza RN, la 33 senza P/N.
- **La RN delle righe da 24 a 32** dello stesso DT, a **pagina 5**: i P/N lì sembrano più lunghi di quelli del DT.
- **Una RN della 040 di M04**, la pagina con **«Cleaning Procedure»**: il programma lì non trova nessun data module.

**5. L'elenco delle RN** (0 $). 2.4 Blocco 1: chiede solo la **cartella che contiene tutti i lavaggi**.
- **Deve uscire:** per ogni lavaggio i suoi DT, poi `DA CERCARE E INGESTIONARE: …` con i codici, e
  `GIÀ NELLA CONOSCENZA: …`. Mai `La stampa non si legge`.
- **Mandami:** la foto dell'elenco.

**6. Cercare e ingestionare le RN** dell'elenco, sempre l'ultima issue, tutte in un giro. 2.3. I DT e i data module
**non** si ingestionano. Se una non si trova, vai avanti con le altre e dimmelo.
- **Deve uscire:** `Indice: published`, `Versione nuova: sì`.
- **Mandami:** la foto della **sola cella 6**.

**7. Rifare la prova su tutti e 5** (0 $). 2.4 Blocco 2, un lavaggio alla volta.
- **Deve uscire:** `P/N … su …` al posto di `RN non nella conoscenza`.
- **Mandami:** da `Cartellino 1` in giù.

**8. Prova dal frontend** (costa come una validazione normale). 2.5, poi Run and Debug → il frontend e **«CV v2»**,
`http://localhost:3000`, **SSO**, parte EJ200. Con il lavaggio M03: la stampa, i 6 DT in «Dettaglio tecnico (DT)» e i data
module in «Data Module (DM)».
- **Deve uscire:** nella colonna DT l'esito di ogni cartellino, `N/A` nella 010 e nella 060. Le altre colonne hanno i
  loro esiti, come in QA.
- **Mandami:** la tabella.

**9. Tornare su `develop`.** Ferma «CV v2», poi 2.6 Blocco 1.
- **Deve uscire:** `Sei nella v2, ramo develop`. **Mandami:** questa riga.

### B · Da chiedere agli altri

**10. Al cliente** (i codici sono in `docs\DOCUMENTI_MANCANTI.txt`, righe da 1 a 5):
- le 3 RI che mancano; la più importante è la n. 1;
- la RN n. 4: serve la issue 09, o va bene la 15?
- il manuale OEM n. 5: serve la change 56, o va bene la 57?
- i 10 data module dei lavaggi (codici in fondo a 2.4 Blocco 3, righe `da scaricare`): ce li date?
- abbiamo 13E, 17E e 19E, ma i DT scrivono 13A, 17A e 19A: la E ha sostituito la A, o sono data module diversi?

Sui lavaggi, chi ha ragione tra la stampa e il DT?

| Lavaggio | Op. | La stampa | Il DT |
|:-:|:-:|---|---|
| M01 | 030 | il testo dice PG116; non ha la RN 3010 | PG115 (come la SCHEDA della stampa); ha la RN 3010 |
| M01 | 030 | – | data module 04A; le sue RN scrivono 01A (in 22 righe): chi è giusto? |
| M03 | 020 | cita la RN 1049 | non ce l'ha |
| M03 | 030 | – | è fermo alla RN 1001 issue 10, c'è la 15: data module 04E o 04A? |
| M03 | 050 | con la tenuta montata: PG100, poi PG115 | PG100 e PG120 |
| M03 | 050 | – | al data module della PG541 manca un pezzo del codice (il «70») |
| M04 | 040 | SCHEDA PG115 | PG120 in tutte e 4 le righe |
| M12 | 030 | cita le RN 7038 e 7041 | non ce le ha |
| M12 | 050 | cita la RN 7045; data 25/05/2026 | non ce l'ha; casella in alto 20/05/2026, tabella in fondo 25/05/2026 |
| M12 | 060 | la RN 7045 è del gruppo 176 | è del gruppo 156, come nel testo della stessa operazione |

**Mandami:** le risposte, e la issue dei documenti che ti danno.

**11. Due targhe.** Chi cura i dati delle macchine controlla quella della 010 e quella della 035 di D1.
**Mandami:** sì o no per ognuna, senza la sigla.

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

**Blocco 1: commit** (il messaggio nell'ultima riga lo scrive Claude ogni volta: dice che cosa cambia)

```powershell
git rm -r -q --ignore-unmatch eval/casi/sintetici eval/modelli
git rm -r -q --cached --ignore-unmatch docs
git add app_backend.py requirements.txt src tests docs/DOCUMENTAZIONE.md examples eval/errori-noti.yaml eval/campagna.yaml eval/varianti config prompts pyproject.toml uv.lock README.md .gitignore .python-version Dockerfile ../buildspec.yml
git add docs
if (Test-Path vendor) { git add vendor }
git status --short
git commit -m "DT: P/N in elenco, avvisi su RN e schede in piu, controllo cartelle DM"
```

- **Deve uscire:** righe `M`/`A`/`D` solo nelle cartelle del `git add`, niente `data/` o `runs/`.
  `nothing to commit` va bene: vai avanti.

**Blocco 2: push** su `feature/dt` (non va in QA)

```powershell
git fetch --quiet origin develop
$branch = git branch --show-current
$fuori = git diff --name-only --diff-filter=d origin/develop...HEAD | Where-Object { $_ -and $_ -notmatch '^app_cycle_validation_v2/(src|tests|examples|eval/varianti|config|prompts|vendor)/|^app_cycle_validation_v2/(app_backend\.py|requirements\.txt|pyproject\.toml|uv\.lock|README\.md|\.gitignore|\.python-version|Dockerfile|docs/(DOCUMENTAZIONE|NUOVE_FUNZIONALITA|REGOLE_CARTELLINI_OPERATIVI)\.md|docs/Appunti[^/]*/[^/]+|eval/errori-noti\.yaml|eval/campagna\.yaml)$|^buildspec\.yml$' }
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

### 2.4 I DT del lavaggio

Il percorso si copia da Esplora file con **Ctrl+Shift+C** sulla cartella o sul file.

**Blocco 1: quali RN servono** (la cartella con dentro tutti i lavaggi, ognuno con la sua cartella `DT`)

```powershell
if ($true) {
  [Console]::OutputEncoding = [Text.Encoding]::UTF8; $env:PYTHONIOENCODING = "utf-8"
  $lavaggi = (Read-Host "Cartella di tutti i lavaggi (Ctrl+V, Invio)").Trim().Trim('"')
  if (-not $lavaggi -or -not (Test-Path -LiteralPath $lavaggi -PathType Container)) { "FERMO: cartella non trovata, ricopia il percorso." } else {
    uv run cycle-validation rn-dei-dt --lavaggi $lavaggi --bucket (Get-Content data/bucket.txt) --conoscenza-ej200 "Manufacturing AI/ingestion-v2-test-qa-output/knowledge/ej200/current.json" --regione eu-south-1
  }
}
```

**Blocco 2: tutti i DT contro la stampa**

```powershell
if ($true) {
  [Console]::OutputEncoding = [Text.Encoding]::UTF8; $env:PYTHONIOENCODING = "utf-8"
  $dt = (Read-Host "Cartella dei DT (Ctrl+V, Invio)").Trim().Trim('"')
  $ciclo = (Read-Host "File PDF della stampa (Ctrl+V, Invio)").Trim().Trim('"')
  $dm = (Read-Host "Cartella dei data module (solo Invio = la DM del lavaggio)").Trim().Trim('"')
  if ($dt -and (Test-Path -LiteralPath "$dt\DT" -PathType Container)) { $dt = "$dt\DT" }
  if (-not $dm -and $dt -and (Test-Path -LiteralPath $dt -PathType Container)) { $sua = Join-Path (Split-Path -Parent $dt) "DM"; if (Test-Path -LiteralPath $sua -PathType Container) { $dm = $sua } }
  $altro = @(); if ($dm) { $altro = @("--dm", $dm) }
  if (-not $dt -or -not (Test-Path -LiteralPath $dt)) { "FERMO: DT non trovati, ricopia il percorso." } elseif (-not $ciclo -or -not (Test-Path -LiteralPath $ciclo -PathType Leaf)) { "FERMO: la stampa dev'essere un file PDF, ricopia il percorso." } elseif ($dm -and -not (Test-Path -LiteralPath $dm)) { "FERMO: data module non trovati, ricopia il percorso." } else {
    uv run cycle-validation prova-ej200 $ciclo --dt $dt @altro --diagnosi --bucket (Get-Content data/bucket.txt) --conoscenza-ej200 "Manufacturing AI/ingestion-v2-test-qa-output/knowledge/ej200/current.json" --regione eu-south-1
  }
}
```

- **Deve uscire:** `data scritta nella …: quella dell'ultima modifica` (o `della revisione`, o `dell'emissione`). Con
  `un'altra` manda la foto.

**Blocco 3: quale data module per ogni DT, e le cartelle `DM`** (la stessa cartella del Blocco 1)

```powershell
if ($true) {
  [Console]::OutputEncoding = [Text.Encoding]::UTF8; $env:PYTHONIOENCODING = "utf-8"
  $lavaggi = (Read-Host "Cartella di tutti i lavaggi (Ctrl+V, Invio)").Trim().Trim('"')
  if (-not $lavaggi -or -not (Test-Path -LiteralPath $lavaggi -PathType Container)) { "FERMO: cartella non trovata, ricopia il percorso." } else {
    uv run cycle-validation dm-dei-dt $lavaggi
  }
}
```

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
