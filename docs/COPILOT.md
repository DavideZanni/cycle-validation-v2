# Lavorare sul PC aziendale

**Tu** lanci i blocchi e mandi la foto; **Claude** scrive il codice e dice il passo dopo;
**Copilot** sempre su **Ask**. Come funziona il programma: `DOCUMENTAZIONE.md`.

## 0. Prima di iniziare

### 0.1 Le cartelle

VS Code è aperto sulla cartella dei progetti (`CV_PROGETTI`). Dentro:

| Cartella | Repository | Ramo |
|---|---|---|
| `app_cycle_validation_v2` | cycle validation, trattini bassi | `develop` (DT: `feature/dt`, 2.3) |
| `ingestion_v2` | cycle validation, trattini normali | `develop` |
| `login` | login | `main` |
| `app_frontend_react` (guida «HOW TO RUN…») | frontend | `main` |

Il repository dell'infrastruttura non si tocca. Quello personale lo scarica Aggiornare (2.1).
Stampe: civili in `C:\stampe-civili`, EJ200 e DT in `C:\stampe-ej200`.

**Entrare nella v2:**

```powershell
$c = @(Get-ChildItem $env:CV_PROGETTI -Directory -Depth 1 -Filter app_cycle_validation_v2)
if ($c.Count -eq 1) { Set-Location $c[0].FullName; "Sei nella v2, ramo " + (git branch --show-current) } else { "FERMO: cartelle app_cycle_validation_v2 trovate: " + $c.Count }
```

**Entrare nell'ingestion:**

```powershell
$c = @(Get-ChildItem $env:CV_PROGETTI -Directory -Depth 1 -Filter ingestion_v2)
if ($c.Count -eq 1) { Set-Location $c[0].FullName; "Sei in ingestion_v2, ramo " + (git branch --show-current) } else { "FERMO: cartelle ingestion_v2 trovate: " + $c.Count }
```

- **Deve uscire:** `Sei nella v2, ramo develop` (o `feature/dt`, gruppo D) oppure `Sei in
  ingestion_v2, ramo develop`. Con `FERMO`: foto a Claude.

### 0.2 Come si lancia un blocco

Terminale di VS Code → entra nella cartella (0.1) → copia il blocco, **Ctrl+V**, **Invio** →
controlla **Deve uscire** → manda **Mandami**.

**Regole:** mai foto di `runs\mutazioni\errori.yaml`, `data\errori-nascosti.yaml`,
`data\nascosti\`, `data\pc.env`, `report.md`, `prestazioni.md` interi, `transcripts`,
`runs\manuali-da-ingestionare.txt`. Nei messaggi niente codici veri. Mai `--force`.

| Cosa vedi | Cosa fare |
|---|---|
| `Token has expired`, `SSO session`, `costo 0.00 $` | `aws sso login`, rilancia (e riavvia «CV v2») |
| errore sui certificati (`SELF_SIGNED_CERT_IN_CHAIN`, `local issuer`) | chiudi e riapri VS Code; se resta, foto a Claude |
| `FERMO: ...` | niente è cambiato: leggi il motivo, foto a Claude |
| `failed`, `Errore` in rosso, terminale fermo da minuti | **Ctrl+C** e foto a Claude |

---

## 1. Da fare, in ordine

Un passo alla volta. Dopo ogni **Mandami** aspetta Claude: segna ✅ e dice il passo dopo. I
passi fatti sono nella cronologia di git.

| Ordine | Gruppo | Passi | Stato |
|:-:|---|---|---|
| 1 | A · La v2 nuova in QA (`develop`) | 1-2 (Aggiornare e salvare, pipeline e deploy) | **adesso** |
| 2 | A · Prove in QA | 3-5 | dopo A2 |
| 3 | P · Produzione di agente e PVRM340 (`main`) | P1-P2 (solo lettura) anche subito; P3-P5 dopo 3-5 | 22-12 |
| 4 | D · Il DT sul PC (`feature/dt`) | 6-14 (anche mentre aspetti P) | scade 22-12 |
| 5 | D · Il DT in QA | 15 | dopo P e 6-14 |
| — | R · Le risposte (presentazione) | R1-R2 (R3 se Claude lo chiede) | quando serve |
| — | E · Altre prove in QA | 16-18 | dopo |

**Rami del repository aziendale:** `develop` = QA, si prova lì; `main` = produzione, solo dopo
le prove (gruppo P). Aggiornare (2.1) non cambia ramo: copia il codice nel ramo in cui sei.
Salvare (2.2) fa il push solo da `develop`, mai su `main`. Il ramo giusto lo dice **0.1
«Entrare nella v2»**, non la barra in basso di VS Code (può essere di un'altra cartella).

### A · La v2 nuova in QA (ramo `develop`)

Risposte corte (MG195) in QA ✅ 21-12. Codice nuovo da portare: nel Task Code EJ200 «Nel
catalogo: …» si vede (prima si perdeva) e «Già segnalato» dice la colonna, non `machine_tag`
(MG197). In QA il lavaggio resta spento.

**1. Aggiornare e salvare.** Nella v2: **0.1 «Entrare nella v2»**.
- Con `ramo develop`: **2.1 Aggiornare**, poi **2.2** Blocco 1 e Blocco 2.
- Con un altro ramo: **2.3 Blocco 2** (porta su `develop` e mette da parte le modifiche), poi
  **2.1 Aggiornare**, poi **2.2** Blocco 1 e Blocco 2.
- **Deve uscire:** `## develop...origin/develop` senza `[ahead ...]`. **Mandami:** la fine.

**2. Pipeline e deploy.** **4.1**, punti 1-3.
- **Deve uscire:** nel log del task nuovo `Knowledge loaded in N s` e `Configurazione: modello
  …, sessioni insieme …, EJ200 acceso`.
- **Mandami:** pipeline verde, immagine nuova, riga `Configurazione`.

**3. Prova QA «A3 errori»** (`e9b74c84`).
- **Deve uscire:** 3 Error; Task Code della 025 «Task code non nel manuale, probabilmente
  sbagliato: …350-070; il ciclo cita …350-029.»; 035 OK o N/A «Controllo visivo del lavoro
  dell'operazione 25»; 020 N/A «presa in carico del pezzo da perizia»; targhe OK. Nel log una
  riga `modello: op. … risposta …` per sessione, fino a `4/4 fine`.
- **Targhe Warning** con `Server refuses SSL` nel log: Redshift in pausa. Chiedi al collega,
  non riprenderlo tu.
- **Mandami:** intestazione, righe 020, 025, 035 e il log da `0/4` a `4/4`.

**4. Prova QA «stadio 5 A1».**
- **Deve uscire:** 010 N/A «prelievo e identificazione del pezzo»; 0 Error.
- **Mandami:** intestazione e riga 010.

**5. Prova QA «EJ200 A3»** (parte EJ200).
- **Deve uscire:** 070 Warning «[da guardare] Codici in un documento non citato dal ciclo.
  Nel catalogo: … pag. N (non in …).» (oppure «[non controllabile] Codici non trovati»); negli OK «Trovato
  in …, pag. N» col paragrafo. Nel log `Codici cercati in tutto il catalogo EJ200: …`.
- **Mandami:** intestazione, righe 050, 070, 080 e la riga `Codici cercati`.

`Failed to publish CloudWatch metric … AccessDenied` nel log non ferma niente.

### R · Le risposte (nella v2, per la presentazione)

**R1. La prova in locale.** Run and Debug → **«CV v2»** → play. Nel browser
`http://localhost:3000`, pulsante **SSO**, un ciclo di `C:\stampe-civili\MOS`.
- **Deve uscire:** «Validation Passed» o «Completed with Errors» con le righe.
- **Con «Configured debug type 'debugpy' is not supported»:** **Install debugpy Extension**
  (Microsoft), poi quadrato rosso e di nuovo play su «CV v2».
- **Mandami:** la foto del risultato.

**R2. Le risposte di un CSV del frontend** (se il frontend lo fa scaricare; 0 $). Il blocco
chiede il percorso del CSV.

```powershell
if ($true) {
  [Console]::OutputEncoding = [Text.Encoding]::UTF8; $env:PYTHONIOENCODING = "utf-8"
  $csv = (Read-Host "Percorso del CSV (Ctrl+V, Invio)").Trim().Trim('"')
  if (-not (Test-Path -LiteralPath $csv)) { "FERMO: file non trovato, ricopia il percorso." } else { uv run cycle-validation risposte $csv }
}
```

- **Deve uscire e Mandami:** come R3.

**R3. Rifare l'analisi delle risposte** (solo quando Claude lo chiede; modello vero: qualche
centesimo e qualche minuto a ciclo). Chiede quanti cicli di `C:\stampe-civili\MOS` (Invio = 3;
**0 = usa quelli già validati**), li valida in `runs/risposte` (resta sul PC, non si manda) e
stampa i testi delle celle per colonna, senza codici (diventano `#`, le citazioni `«…»`).

```powershell
if ($true) {
  [Console]::OutputEncoding = [Text.Encoding]::UTF8; $env:PYTHONIOENCODING = "utf-8"
  uv run cycle-validation risposte --help *> $null; $cmd = -not $LASTEXITCODE
  $foto = (Get-ChildItem $env:CV_CONOSCENZA -Directory -Filter "foto-*" | Sort-Object Name | Select-Object -Last 1).FullName
  $pdfs = @(Get-ChildItem "C:\stampe-civili\MOS" -Recurse -File -Filter *.pdf -ErrorAction SilentlyContinue | Sort-Object Name)
  if (-not $cmd) { "FERMO: manca il comando risposte: prima 2.1 Aggiornare." } elseif (-not $foto) { "FERMO: manca la fotografia della conoscenza civile." } elseif (-not $pdfs) { "FERMO: nessuna stampa in C:\stampe-civili\MOS: scaricale dal bucket (cartella cicli MOS)." } else {
    $q = Read-Host "Quanti cicli (Invio = 3, 0 = quelli gia validati)"; $q = if ($q -match '^\d+$') { [int]$q } else { 3 }
    if ($q -gt 0) {
      $kb = "$foto/Manufacturing AI/ingestion-v2-test-qa-output/knowledge/civil/"; $v = $kb + (Get-Content ($kb + "current.json") | ConvertFrom-Json).path
      $m = if (Test-Path data/macchine_attive.json) { @("--machines", "data/macchine_attive.json") } else { @() }
      Remove-Item -Recurse -Force runs/risposte -ErrorAction SilentlyContinue; $i = 0
      foreach ($p in ($pdfs | Select-Object -First $q)) { $i++; "== ciclo $i"; uv run cycle-validation run $p.FullName --profile mos --knowledge $v --config data/settings.yaml --out "runs/risposte/ciclo-$i" @m }
    }
    uv run cycle-validation risposte runs/risposte
  }
}
```

- **Deve uscire:** per ogni ciclo `Ciclo …: N corretti, N warning, …`; poi `Risposte: N celle,
  N testi diversi.` e, per colonna, righe come `[D1] 12× No errors found. Trovato in #, pag. #.`
  con `dove: …`; in fondo `Frasi ripetute …` e `Stesso testo in più colonne …`.
- **Mandami:** tutta l'uscita da `Risposte:` in giù (più foto, scorrendo). Se vedi un codice
  vero, coprilo.

### P · Produzione (agente e PVRM340; il DT no)

Si passa in produzione solo con le prove **3-5** in QA andate bene. P1 e P2 **leggono e basta**:
si possono fare subito, così vediamo che cosa manca. Da P3 in poi aspetta Claude.

**P1. Che cosa andrebbe in produzione** (0 $, nella v2; non cambia niente).

```powershell
if ($true) {
  git fetch --quiet origin main develop
  if ($LASTEXITCODE -ne 0) { "FERMO: non riesco a leggere il repository aziendale." } else {
    foreach ($r in "main", "develop") {
      $b = @(git show "origin/${r}:buildspec.yml" 2>$null)
      "${r}: ultimo commit " + (git log -1 --format=%ad --date=short "origin/$r") + "; il buildspec costruisce la v2: " + $(if ($b -match "app_cycle_validation_v2") { "sì" } else { "no" })
    }
    "commit da portare in main: " + (git rev-list --count origin/main..origin/develop) + "; solo su main: " + (git rev-list --count origin/develop..origin/main)
    "file diversi, per cartella:"
    git diff --name-only origin/main origin/develop | Group-Object { ($_ -split "/")[0] } | ForEach-Object { "  " + $_.Name + ": " + $_.Count }
    git merge-tree --write-tree origin/main origin/develop *> $null
    "unione di develop in main: " + $(switch ($LASTEXITCODE) { 0 { "senza conflitti" } 1 { "CON CONFLITTI" } default { "non controllata (git vecchio)" } })
  }
}
```

- **Deve uscire:** due righe `main: …` e `develop: …`, i conteggi, le cartelle e `senza
  conflitti`.
- **Mandami:** la foto (copri i nomi di cartella con dentro il nome dell'azienda, se ci sono).

**P2. Il secret e la conoscenza di produzione** (0 $, nella v2; legge soltanto, mai valori a
schermo). Usa il profilo AWS di produzione solo per questo controllo, poi rimette quello di QA.

```powershell
if ($true) {
  [Console]::OutputEncoding = [Text.Encoding]::UTF8; $env:PYTHONIOENCODING = "utf-8"
  $p = @(aws configure list-profiles | Where-Object { $_ -match "prod" -and $_ -notmatch "no-?prod" })
  if ($p.Count -ne 1) { "FERMO: profili AWS di produzione trovati: " + $p.Count + ". Niente controllato." } else {
    $qa = $env:AWS_PROFILE
    try {
      $env:AWS_PROFILE = $p[0]
      aws sts get-caller-identity *> $null
      if ($LASTEXITCODE -ne 0) { aws sso login *> $null }
      uv run cycle-validation controlla-qa --regione eu-south-1
    } finally { $env:AWS_PROFILE = $qa }
  }
}
```

- **Deve uscire:** le righe da `1.` a `6.` e l'`Esito`. `DA SISTEMARE` è normale: dice quali
  chiavi mancano nel secret di produzione. Dove scrive «QA» o «develop» leggi «produzione».
- **`Conoscenza civile: … ` e `EJ200: catalogo con N documenti`:** devono esserci tutte e due.
  In produzione il bucket è un altro: se non ci sono, la conoscenza va prima portata lì.
- **Con `FERMO … trovati: 0`:** apri il portale AWS e dimmi se vedi un account di produzione.
- **Con `Secret di ambiente …: non leggibile`:** o non hai il permesso, o in produzione il
  secret ha un altro nome (il nome è nel Dockerfile, uguale per i due ambienti).
- **Mandami:** la foto di tutto.

**P3. Secret e conoscenza.** Con P1 e P2 Claude scrive quali chiavi aggiungere (solo i nomi) e
come portare la conoscenza nel bucket di produzione.

**P4. Unire `develop` in `main`.** Su GitHub, **Pull request** da `develop` a `main`. Non prima
che Claude dica «P3 a posto»: l'unione può far partire la pipeline di produzione.

**P5. Deploy e prova.** Come **4.1** ma con l'account di produzione, poi una stampa MOS e una
EJ200. Se la v2 non parte: **Revert** della Pull request e foto a Claude.

### D · Il lavaggio con il DT (ramo `feature/dt`, in QA solo al passo 15)

Agente e PVRM340 stanno su `develop` (gruppo A); il dettaglio tecnico solo su `feature/dt`,
finché non è provato con un DT vero.

**6. Andare su `feature/dt`:** **2.3 Blocco 1**.
- **Deve uscire:** `Sei nella v2, ramo feature/dt`. Niente foto.

**7. Aggiornare:** **2.1** (sul ramo scarica la versione `dt`).
- **Deve uscire:** `versione: …`, `... passed`. **Mandami:** le due righe.

**8. Come la v2 legge il DT** (0 $). Il blocco chiede il percorso del DT.

```powershell
if ($true) {
  [Console]::OutputEncoding = [Text.Encoding]::UTF8; $env:PYTHONIOENCODING = "utf-8"
  $dt = (Read-Host "Percorso del DT (Ctrl+V, Invio)").Trim().Trim('"')
  if (-not (Test-Path -LiteralPath $dt)) { "FERMO: file non trovato, ricopia il percorso." } else {
    uv run cycle-validation leggi-dt $dt
    uv run cycle-validation leggi-dt $dt --struttura 1
  }
}
```

- **Deve uscire:** `pagine 6, operazione 020, righe N`; la riga `cartiglio: …` (dimmi i `no` e
  i `non letta`);
  una riga per pezzo `riga 1 (pag. 1): RN 1, P/N 1, data module sì, metodo A`. Con `non letto`
  o `righe 0` fermati.
- **Mandami:** le due uscite e quanti pezzi vedi tu nel DT, per pagina.

**9. Il DT contro gli RN su S3** (0 $, stesso terminale). Chiede il percorso della stampa del
lavaggio.

```powershell
if ($true) {
  [Console]::OutputEncoding = [Text.Encoding]::UTF8; $env:PYTHONIOENCODING = "utf-8"
  $ciclo = (Read-Host "Percorso della stampa del lavaggio (Ctrl+V, Invio)").Trim().Trim('"')
  if (-not (Test-Path -LiteralPath $ciclo)) { "FERMO: file non trovato, ricopia il percorso." } elseif (-not $dt) { "FERMO: manca il DT: prima il passo 8." } else {
    uv run cycle-validation prova-ej200 $ciclo --dt $dt --diagnosi --bucket (Get-Content data/bucket.txt) --conoscenza-ej200 "Manufacturing AI/ingestion-v2-test-qa-output/knowledge/ej200/current.json" --regione eu-south-1
  }
}
```

- **Deve uscire:** `data del DT («D.T.») scritta sopra le operazioni: 020 …` (se dice
  `nessuna`, guarda sulla stampa dove sta la data del DT e dimmelo);
  `ciclo di lavaggio …: sì` (con `no`: torna al 6); per ogni riga `RN 1:
  righe …, sezioni Cleaning 1 …; P/N 1 pag. 1; data module …`.
- **Mandami:** l'uscita dopo la riga `Catalogo`.

**10. La validazione** (0 $, stesso terminale).

```powershell
uv run cycle-validation prova-ej200 $ciclo --dt $dt --bucket (Get-Content data/bucket.txt) --conoscenza-ej200 "Manufacturing AI/ingestion-v2-test-qa-output/knowledge/ej200/current.json" --regione eu-south-1
```

- **Deve uscire:** righe `technical_sheet` (CORRETTO, ERRATO o WARNING); `CARTELLINO_MANCANTE`
  dove manca il DT. Con `DT_DATA_DIVERSA`: guarda tu se la data «D.T.» della stampa è quella
  della revisione, quella dell'emissione o un'altra. **Mandami:** i conteggi e cosa hai visto.

**11. Il frontend in locale su `develop`** (lì ci sono i pulsanti DT e DM; 0 $, terminale).
Cambia ramo solo se nel frontend non ci sono modifiche; se `package.json` cambia, `npm install`.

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

- **Deve uscire:** `Frontend, ramo develop; dt_files nel codice: sì`. **Mandami:** la riga (ed
  eventuali errori di `npm install`).

**12. Dal frontend in locale.** Riavvia il frontend (Run and Debug), poi «CV v2»,
`http://localhost:3000`, parte EJ200: stampa del lavaggio, il DT in «Dettaglio tecnico (DT)», se
puoi un DM.
- **Deve uscire:** nella colonna DT l'esito del cartellino; sulle altre righe `Warning: [non
  controllabile] Manca il cartellino …`. Nel terminale `cartellini 1, data module 1`.
- **Mandami:** la tabella e le righe `Ciclo …` del terminale.

**13. Salvare sul ramo.** Ferma «CV v2», **2.2 Blocco 1**, poi **2.3 Blocco 3**.
- **Deve uscire:** `## feature/dt...origin/feature/dt` senza `[ahead ...]`. **Mandami:** la fine.

**14. Tornare su `develop`.** **2.3 Blocco 2**, poi **2.1**.
- **Deve uscire:** `Sei nella v2, ramo develop`, `... passed`. Niente foto.

**15. Il DT in QA.** Solo quando 8-12 vanno bene **e** la produzione (P) è fatta, se no il DT
finisce in produzione con il resto. Me lo dici tu: Claude unisce `dt` in `main`, poi rifai
**A1** e **A2** e in QA carichi la stampa del lavaggio con il suo DT.
- **Deve uscire:** come al passo 12. **Mandami:** la tabella.

### E · Altre prove in QA (un ciclo alla volta, controllo a mano: 3.1, 3.2)

**16. Il ciclo MOS più lungo.** Deve finire in meno di **10 minuti**. **Mandami:**
intestazione, minuti, e per ogni Warning o Error «giusto», «sbagliato» o «da capire».

**17. Un DR scegliendo MOS.** Deve uscire «Modulo sbagliato». **Mandami:** la foto.

**18. La prima validazione di una chat nuova.** Senza blocchi; se si blocca, F12 → **Network**
→ la riga rossa. **Mandami:** l'intestazione (o la riga di Network).

**Dopo, quando Claude lo dice:** ingestion su ECS (5.3, 5.4) e grande ingestion civile.

---

## 2. Aggiornare e salvare (cartella della v2)

### 2.1 Aggiornare il codice sul PC

Ogni volta che Claude cambia qualcosa. Scarica il repository personale (`main`; su
`feature/dt` il ramo `dt`), toglie i file che non ci sono più, copia, lancia i test. Non tocca
`data/`, `runs/`, `eval/casi/aziendali/`, `Dockerfile`, `vendor/`, `uv.lock`.

```powershell
$ramo = git branch --show-current; if ($ramo -eq "feature/dt" -and -not $versione) { $versione = "dt" }
$tmp = Join-Path $env:TEMP "cv2-aggiornamento"; Remove-Item -Recurse -Force $tmp -ErrorAction SilentlyContinue
git clone --quiet --depth 1 https://github.com/DavideZanni/cycle-validation-v2.git $tmp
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

- **Deve uscire:** forse qualche `tolto: ...`, poi `... passed`, nessun `failed`. Con `FERMO`:
  sei nella cartella sbagliata (0.1).
- **Mandami:** l'ultima riga e le righe `tolto:` (con `failed`: l'elenco `FAILED`).

### 2.2 Salvare nel repository aziendale

Dopo un Aggiornare andato bene. **Il push su `develop` fa partire la pipeline di QA** (poi 4.1).
Su `feature/dt`: Blocco 1 uguale, push con 2.3 Blocco 3.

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

**Blocco 2: push** (controlla ramo e file; unisce prima le novità del collega).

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
- **Con `FERMO` o push rifiutato:** niente `--force`, foto a Claude.

### 2.3 Il ramo del cartellino (`feature/dt`)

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

## 3. Prove dal frontend e controllo a mano

**In locale:** Run and Debug → **«CV v2»**, `http://localhost:3000`. **In QA:** il frontend di
QA (qualche centesimo a ciclo). Un OK con «Da guardare a mano» e i Warning `[da guardare]` o
`[non controllabile]` vanno bene.

- **DR:** «è un DR?» **sì**; serial e condition dalla stampa (dopo «APPLY ON S/N») o `-`.
- **EJ200:** parte EJ200 del frontend, al massimo 20 MB e 60 pagine.
- **Log:** righe `Ciclo <8 caratteri>: 0/4 …` fino a `4/4 fine`, o `FALLITA dopo N s: …`.

### 3.1 Controllare un ciclo a mano (0 $)

**Ciclo civile.** Il blocco chiede il percorso della stampa e apre il foglio di analisi
(descrizioni, targhe, task, schede e link ai manuali; resta in `runs/`, non si manda).

```powershell
if ($true) {
  [Console]::OutputEncoding = [Text.Encoding]::UTF8; $env:PYTHONIOENCODING = "utf-8"
  $pdf = (Read-Host "Percorso della stampa (Ctrl+V, Invio)").Trim().Trim('"')
  $foto = (Get-ChildItem $env:CV_CONOSCENZA -Directory -Filter "foto-*" | Sort-Object Name | Select-Object -Last 1).FullName
  if (-not (Test-Path -LiteralPath $pdf)) { "FERMO: file non trovato, ricopia il percorso." } elseif (-not $foto) { "FERMO: manca la fotografia della conoscenza civile." } else {
    $kb = "$foto/Manufacturing AI/ingestion-v2-test-qa-output/knowledge/civil/"; $v = $kb + (Get-Content ($kb + "current.json") | ConvertFrom-Json).path
    New-Item -ItemType Directory -Force runs/analisi | Out-Null; $out = "runs/analisi/" + [IO.Path]::GetFileNameWithoutExtension($pdf) + ".md"
    uv run cycle-validation leggi $pdf --testi $v --analisi $out; code $out
  }
}
```

Per ogni Warning o Error: leggi l'operazione nel foglio, Ctrl+clic sul manuale e confronta
numeri, limiti e materiali; task «NON trovati»: Ctrl+Shift+F nella cartella `documents`.

**Ciclo EJ200.** Niente foglio: confronta con i documenti citati da dove li consulti di
solito, senza salvarli sul PC. Le schede `PG …` guardale tu.

- **Mandami:** per numero di operazione «giusto», «sbagliato» o «da capire». Niente foto del
  foglio.

### 3.2 Controllare a mano un DR

Regole in `DOCUMENTAZIONE.md` 6.6. Il blocco chiede un codice alla volta (dalla stampa; Invio
vuoto per finire) e dice in quale documento della conoscenza sta.

```powershell
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$foto = (Get-ChildItem $env:CV_CONOSCENZA -Directory -Filter "foto-*" | Sort-Object Name | Select-Object -Last 1).FullName
$kb = "$foto/Manufacturing AI/ingestion-v2-test-qa-output/knowledge/civil/"; $v = $kb + (Get-Content ($kb + "current.json") | ConvertFrom-Json).path
$man = (Get-Content "$v/manifest.json" -Raw -Encoding UTF8 | ConvertFrom-Json).documents
while (($t = Read-Host "Codice (Invio vuoto per finire)")) {
  $hits = Get-ChildItem "$v/documents" -File | Select-String -SimpleMatch $t
  if (-not $hits) { "  non è nella conoscenza"; continue }
  $hits | Group-Object Path | ForEach-Object {
    $leaf = Split-Path $_.Name -Leaf
    $d = $man | Where-Object { (Split-Path $_.file -Leaf) -eq $leaf } | Select-Object -First 1
    $marks = @(Select-String -Path $_.Name -Pattern '<!-- page (\d+) -->')
    $pages = foreach ($h in $_.Group) { $m = $marks | Where-Object LineNumber -le $h.LineNumber | Select-Object -Last 1; if ($m) { $m.Matches[0].Groups[1].Value } }
    "  {0} · {1} · versione {2} · {3}" -f $d.kind, $d.code, $d.version, $d.title
    "    pagine {0} · righe {1} · {2}" -f (($pages | Sort-Object -Unique) -join ", "), (($_.Group.LineNumber | Select-Object -First 8) -join ", "), $_.Name
  }
}
```

1. Dalla stampa: serial, condition, numero del DR, quante operazioni.
2. Dal documento del DR: per quel serial e quella condition `Repair`, `Reject` o `Accept as is`?
3. Frontend: «è un DR?» **sì**, serial e condition (o `-`).
4. La riga del DR deve dire quello del punto 2: `Repair` → OK; `Reject`/`Accept as is` → Info
   azzurro; Error «nessuna corrispondenza»; Warning `DR_NON_VERIFICATA` se mancano i dati.
5. Ogni Error e Warning si guarda sul manuale; degli OK 2-3 a caso.

- **Mandami:** intestazione, riga del DR, righe Error e Warning, e cosa hai visto ai punti 2 e
  5 (giusto / errore falso / errore mancato), senza codici.

---

## 4. QA

QA = ramo `develop`; produzione = `main`, solo dopo una prova QA riuscita.

### 4.1 La pipeline e il nuovo deploy

1. **Pipeline** (account **CI/CD**, `eu-south-1`): tutti i passi verdi (10-20 minuti).
2. **ECR** (account **QA**): in cima un'immagine **nuova** con `latest` e il commit di
   `develop`.
3. **ECS** (account **QA**): servizio della cycle validation → **Update** → **Force new
   deployment**; aspetta il task nuovo *Running*. Nel log: `Knowledge loaded in N s`.

- **Passo rosso:** foto delle ultime righe del log (copri i secret). Non rifare Salvare.

### 4.2 Se la v2 in QA non parte

Foto dell'errore a Claude: dà il blocco per tornare alla v1 (`git revert` su `develop`). Dopo
una grande ingestion: nuovi puntatori nel secret e **Force new deployment**, senza Salvare.

---

## 5. Ingestion (`ingestion_v2`, ramo `develop`)

Copilot su **Ask**; solo per una correzione **Agent**, in una finestra con **solo**
`ingestion_v2`, niente «Allow all». I blocchi per salvare le correzioni li scrive Claude quando
servono. L'ingestion è un task: mai **Stop** a mano.

### 5.3 Controllo cartelle e task definition

Sola lettura, dopo `aws sso login`. Chiede il nome del bucket senza mostrarlo.

```powershell
$r = "eu-south-1"; $b = Read-Host "Nome del bucket (non si vede)" -MaskInput; $q = "Manufacturing AI/ingestion-v2-test-qa"
function Conta($k) { $t = aws s3 ls "s3://$b/$k" --recursive --summarize --region $r 2>$null | Select-String "Total Objects"; if ($t) { ($t.ToString() -split ":")[-1].Trim() + " file" } else { "ERRORE (cartella inesistente, accesso negato o login scaduto)" } }
foreach ($p in "DR/landing_area/", "SP/landing_area/", "SPM/landing_area/", "TM/landing_area/", "RM/manuali/", "RDR/raw/RDR - ", "RN/raw/RN/", "RI/raw/EF/") { "campione " + $p + ": " + (Conta "$q/$p") }
"output di test: " + (Conta "$q-output/"); "puntatore civile: " + $(if (aws s3 ls "s3://$b/$q-output/knowledge/civil/current.json" --region $r 2>$null) { "c'è" } else { "manca" })
$tds = @((aws ecs list-task-definitions --region $r --status ACTIVE --query "taskDefinitionArns" --output text) -split "\s+" | Where-Object { $_ -match "ingestion|cycle-validation-task" } | Group-Object { ($_.Split('/')[-1] -split ':')[0] } | ForEach-Object { $_.Group | Sort-Object { [int](($_ -split ':')[-1]) } | Select-Object -Last 1 })
"Task definition (ultima versione): " + $tds.Count
foreach ($t in $tds) { "- " + $t.Split('/')[-1]; aws ecs describe-task-definition --task-definition $t --region $r --query "taskDefinition.containerDefinitions[0].[image, environment[?contains(name,'PREFIX') || contains(name,'POINTER') || name=='EJ200_VALIDATION_ENABLED'].[name,value]]" --output text }
```

- **Deve uscire:** un numero di file per cartella (non `ERRORE`), `puntatore civile: c'è`, le
  task definition con immagine e variabili.
- **Mandami:** la foto di tutto.

### 5.4 Dopo `develop`: immagine e primo giro

Console AWS, `eu-south-1`. Tu **non crei niente**: se manca un pezzo, foto a Claude.

1. **Pipeline** (account **CI/CD**): tutta verde.
2. **ECR** (account QA): repository con `cycle-validation-ingestion`, immagine di adesso.
3. **ECS:** se c'è un servizio dell'ingestion, niente Force new deployment (foto a Claude).
   Altrimenti *Task definitions* → ingestion **civile** → **Deploy** → **Run task** sul cluster
   dell'ingestion (Fargate, rete dei job QA, niente IP pubblico). Aspetta *Stopped* con **exit
   code 0**.
4. **Log (CloudWatch):** ultima riga con `run_id` e `published` o `unchanged`; niente
   `AccessDenied`.

- **Mandami:** una foto per passo.
