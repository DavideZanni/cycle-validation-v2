# Lavorare sul PC aziendale

**Tu** lanci i blocchi e mandi la foto; **Claude** dice il passo dopo; **Copilot** sempre su
**Ask**. Un passo alla volta.

## 1. Da fare, in fila

| | Passo | Quando |
|:-:|---|---|
| 1 | Deploy in QA: frase tolta dalla marcatura | **adesso** |
| 2 | Prova QA: A3 e supporto cuscinetto | dopo il deploy |
| 3 | Messaggio al cliente | in chiamata |
| 4 | Due targhe da aggiungere ai dati TM | quando senti chi cura i dati |
| 5 | Il DT in locale (D1-D8) | dopo 1 e 2, con un DT vero |

✅ 23-12: deploy con la marcatura e prove dei sei cicli EJ200, tutte come attese (10:42-10:48), deploy e riavvio del servizio (10:09), prova di D1 con 022 e 035 OK (10:14), prove di A3, C3, supporto
cuscinetto, C1 e C2 (9:50-9:55 e 10:11-10:15).

✅ 22-12: righe del log (18:55), prove di supporto cuscinetto, D1, stadio 5 e stadio 7 (18:47-18:52), prova di «A3 errori» (18:36), deploy delle quattro correzioni e prove di C3, A3, D1, supporto cuscinetto, stadio 5, 6 e 7 (18:26-18:32), domanda a Copilot sulle figure (18:14), deploy con i disegni e prove di C3, A3, D1, supporto cuscinetto, «A3 errori», stadio 5, 6 e 7 (17:59-18:09), foto della RDR di C3, chat EJ200 di nuovo nella barra (17:36), deploy delle 17:35, PDF originali trovati (693 su 693), chat contate su S3 e domanda a Copilot sul frontend (si salvano), giro di ingestion della RN, deploy delle 15:48, prove di D1, C3 e A3, «Completed with
Warnings» online. **Non adesso:** produzione, DT in QA, data module, manuale OEM.

I numeri delle stampe sono in `docs\DOCUMENTI_MANCANTI.txt`, in fondo, paragrafo «CICLI».

**1. Deploy in QA:** 2.1 (Aggiornare), 2.2 (Salvare), 2.3 (Deploy in QA), in quest'ordine.
- **Deve uscire:** quello scritto in ogni blocco.
- **Mandami:** l'ultima riga dei test e la riga `Configurazione` con l'ora.

**2. Due prove** (EJ200), una validazione nuova per ognuna:
- **A3.** **Deve uscire:** nella colonna Task Code della 070, OK «La RDR chiede la marcatura: YES (pag. 3).» e
  basta. **Mandami:** quella riga.
- **Supporto cuscinetto** (alle 10:46 era giusto, ma prima la risposta cambiava da una prova all'altra).
  **Deve uscire:** 067 e 069 OK con la pagina della RN. **Mandami:** quelle due righe.

**3. Messaggio al cliente:** i documenti di `docs\DOCUMENTI_MANCANTI.txt`, paragrafo «Da chiedere al
cliente» (copia anche le righe da 1 a 5, con i codici).
- **Mandami:** che cosa hai avuto e con che issue.

**4. Due targhe.** Chiedi a chi cura i dati delle macchine di controllare e aggiungere la targa della 010 di
D1 e quella della 035 di D1 (le stesse di C1, C2 e supporto cuscinetto).
- **Deve uscire:** sono giuste per quelle operazioni e sono nei dati TM.
- **Mandami:** sì o no per ognuna, senza scrivere la sigla.

**5. Il DT in locale** (ramo `feature/dt`, non va in QA). Serve almeno un DT vero con la sua stampa: un
ciclo di lavaggio, o una riparazione che dice «vedi DT». Tieni i DT con le stampe in `C:\stampe-ej200`,
fuori dalle cartelle git.

**D1. Andare su `feature/dt`:** 2.2 Blocco 1 se hai file da salvare, poi 2.4 Blocco 1.
- **Deve uscire:** `Sei nella v2, ramo feature/dt`. Niente foto.

**D2. Aggiornare:** 2.1 (su questo ramo scarica da solo la versione `dt`).
- **Deve uscire:** `versione: …`, poi `... passed`.
- **Mandami:** le due righe.

**D3. Come la v2 legge il DT** (0 $).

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

- **Deve uscire:** il numero dell'operazione giusto e, nella riga `cartiglio:`, ciclo, descrizione, revisione
  ed emissione `sì`. In un DT di riparazione `righe 0` va bene.
- **Mandami:** tutta l'uscita (non ha codici) e dimmi se l'operazione è quella giusta.

**D4. Il DT contro la stampa e gli RN** (0 $, stesso terminale, dopo D3).

```powershell
if ($true) {
  [Console]::OutputEncoding = [Text.Encoding]::UTF8; $env:PYTHONIOENCODING = "utf-8"
  $ciclo = (Read-Host "Percorso della stampa di quel DT (Ctrl+V, Invio)").Trim().Trim('"')
  if (-not (Test-Path -LiteralPath $ciclo -PathType Leaf)) { "FERMO: file non trovato, ricopia il percorso." } elseif (-not $dt) { "FERMO: manca il DT: prima il passo D3." } else {
    uv run cycle-validation prova-ej200 $ciclo --dt $dt --diagnosi --bucket (Get-Content data/bucket.txt) --conoscenza-ej200 "Manufacturing AI/ingestion-v2-test-qa-output/knowledge/ej200/current.json" --regione eu-south-1
  }
}
```

- **Deve uscire:** `contro il ciclo: codice del ciclo uguale sì; data scritta nella …: quella della revisione`
  (o `quella dell'emissione`). Con `un'altra` fermati: la data «D.T.» della stampa va capita prima.
- **Mandami:** l'uscita dalla riga `Cartellino 1 di 1` in giù e la riga `ciclo di lavaggio`.

**D5. Il frontend in locale su `develop`** (lì c'è il pulsante per il DT).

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
- **Mandami:** la riga.

**D6. La prova dal frontend.** Run and Debug → il frontend, poi **«CV v2»**, `http://localhost:3000`, pulsante
**SSO**, parte EJ200: carica la stampa e il DT in «Dettaglio tecnico (DT)». Una riparazione costa come una
validazione normale, un lavaggio 0 $.
- **Deve uscire, riparazione:** nella colonna DT di quell'operazione `No errors found. Intestazione del DT
  uguale al ciclo: …`; `N/A` nelle altre righe; le altre colonne come sempre.
- **Deve uscire, lavaggio:** nella colonna DT l'esito del cartellino; dove manca, `Warning: … Manca il
  cartellino`.
- **Mandami:** la tabella.

**D7. Salvare sul ramo.** Ferma «CV v2», 2.2 Blocco 1, poi 2.4 Blocco 3.
- **Deve uscire:** `## feature/dt...origin/feature/dt` senza `[ahead ...]`.
- **Mandami:** la fine.

**D8. Tornare su `develop`:** 2.4 Blocco 2, poi 2.1.
- **Deve uscire:** `Sei nella v2, ramo develop`, poi `... passed`. Niente foto.

---

## 2. I blocchi (terminale di VS Code)

**Entrare nella v2:**

```powershell
$c = @(Get-ChildItem $env:CV_PROGETTI -Directory -Depth 1 -Filter app_cycle_validation_v2)
if ($c.Count -eq 1) { Set-Location $c[0].FullName; "Sei nella v2, ramo " + (git branch --show-current) } else { "FERMO: cartelle app_cycle_validation_v2 trovate: " + $c.Count }
```

- **Deve uscire:** `Sei nella v2, ramo develop`. Con un altro ramo: fermati e dimmelo.

### 2.1 Aggiornare il codice sul PC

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

**Il push su `develop` fa partire la pipeline di QA.**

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
  `nothing to commit` va bene: vai al Blocco 2.

**Blocco 2: push**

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
- **Mandami:** la riga `Configurazione` con l'ora.

### 2.4 Il ramo del cartellino (`feature/dt`)

Lì il lavaggio è acceso; il push non va in QA. Prima di andare su `feature/dt` si salva (2.2
Blocco 1).

**Blocco 1: andare su `feature/dt`** (la prima volta lo crea):

```powershell
$sporchi = git status --short --untracked-files=no
if ($sporchi) { "FERMO: file cambiati e non salvati (prima 2.2 Blocco 1). Niente cambiato:"; $sporchi } else {
  git fetch --quiet origin
  if (git rev-parse --quiet --verify refs/remotes/origin/feature/dt) { git checkout --quiet feature/dt; git merge --quiet --ff-only origin/feature/dt }
  else { git checkout --quiet develop; git merge --quiet --ff-only origin/develop; git checkout --quiet -b feature/dt; git push --quiet -u origin feature/dt }
  "Sei nella v2, ramo " + (git branch --show-current)
}
```

**Blocco 2: tornare su `develop`** (da qualunque ramo; poi 2.1). I file cambiati e non
salvati (per esempio copiati da Aggiornare) li mette da parte con `git stash`: non si perdono,
e 2.1 li ricopia.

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

**Blocco 3: push su `feature/dt`:**

```powershell
git fetch --quiet origin develop
$branch = git branch --show-current
$fuori = git diff --name-only --diff-filter=d origin/develop...HEAD | Where-Object { $_ -and $_ -notmatch '^app_cycle_validation_v2/(src|tests|examples|eval/varianti|config|prompts|vendor)/|^app_cycle_validation_v2/(app_backend\.py|requirements\.txt|pyproject\.toml|uv\.lock|README\.md|\.gitignore|\.python-version|Dockerfile|docs/(DOCUMENTAZIONE|NUOVE_FUNZIONALITA)\.md|docs/Appunti[^/]*/[^/]+|eval/errori-noti\.yaml|eval/campagna\.yaml)$|^buildspec\.yml$' }
if ($branch -ne "feature/dt") { "FERMO: sei sul branch '$branch', non su feature/dt. Niente push." }
elseif ($fuori) { "FERMO: nei tuoi commit ci sono file fuori dalle cartelle previste. Niente push:"; $fuori }
else { git push -u origin feature/dt; git log --oneline -1; git status -sb | Select-Object -First 1 }
```

- **Deve uscire:** `Sei nella v2, ramo …`; dopo il push `## feature/dt...origin/feature/dt`
  senza `[ahead ...]`.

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
