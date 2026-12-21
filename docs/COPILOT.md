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
Stampe: civili in `C:\stampe-civili` (R1), EJ200 e DT in `C:\stampe-ej200`.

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

Un passo alla volta. Dopo ogni **Mandami** aspetta Claude: segna ✅ e dice il passo dopo. Il PC
nuovo è pronto (21-12): i blocchi fatti sono nella cronologia di git.

| Gruppo | Passi | Stato |
|---|---|---|
| A · La v2 nuova in QA | 1-2 (Aggiornare, Salvare) | ✅ 21-12 |
| A · La v2 nuova in QA | 2b (Salvare di nuovo), 3 (pipeline e deploy) | **adesso** |
| R · Le risposte (per la presentazione) | R1-R2.1 ✅ 21-12 · R3-R4 | dopo A3 |
| A · La v2 nuova in QA | 4-6 | dopo R |
| P · Produzione | Claude scrive i passi | 22-12 |
| B · Stampe PVRM340 | 7, quando arriva una stampa | scade 22-12 |
| C · Domande a Copilot sul frontend | 8-9.1 ✅ 21-12 | fatto |
| D · Il lavaggio con il DT (`feature/dt`) | 10-17 | scade 22-12 |
| E · Altre prove in QA | 18-20 | dopo |

### A · La v2 nuova in QA (ramo `develop`)

Codice nuovo: «presa in carico da perizia» N/A (MG192); codici EJ200 cercati in tutto il
catalogo (MG189); al modello EJ200 solo le pagine con i codici (MG190); paragrafo in «Trovato
in» (MG191). In QA il lavaggio resta spento.

**1. Aggiornare.** ✅ 21-12

**2. Salvare.** ✅ 21-12 (push su `develop`: la pipeline parte da sola)

**2b. Salvare di nuovo** (porta in QA le risposte nuove MG195 e la scheda senza «–»). Nella
v2: **2.1 Aggiornare**, poi **2.2** Blocco 1 e Blocco 2.
- **Deve uscire:** `## develop...origin/develop` senza `[ahead ...]`. **Mandami:** la fine.

**3. Pipeline e deploy.** **4.1**, punti 1-3.
- **Deve uscire:** nel log del task nuovo `Knowledge loaded in N s` e `Configurazione: modello
  …, sessioni insieme …, EJ200 acceso`.
- **Mandami:** pipeline verde, immagine nuova, riga `Configurazione`.

**4. Prova QA «A3 errori»** (`e9b74c84`).
- **Deve uscire:** 3 Error; Task Code della 025 «Task code non nel manuale, probabilmente
  sbagliato: …350-070; il ciclo cita …350-029.»; 035 OK o N/A «Controllo visivo del lavoro
  dell'operazione 25»; 020 N/A «presa in carico del pezzo da perizia»; targhe OK. Nel log una
  riga `modello: op. … risposta …` per sessione, fino a `4/4 fine`.
- **Targhe Warning** con `Server refuses SSL` nel log: Redshift in pausa. Chiedi al collega,
  non riprenderlo tu.
- **Mandami:** intestazione, righe 020, 025, 035 e il log da `0/4` a `4/4`.

**5. Prova QA «stadio 5 A1».**
- **Deve uscire:** 010 N/A «prelievo e identificazione del pezzo»; 0 Error.
- **Mandami:** intestazione e riga 010.

**6. Prova QA «EJ200 A3»** (parte EJ200).
- **Deve uscire:** 070 Warning «[da guardare] Codici in un documento non citato dal ciclo» con
  «Nel catalogo: … pag. N» (oppure «[non controllabile] Codici non trovati»); negli OK «Trovato
  in …, pag. N» col paragrafo. Nel log `Codici cercati in tutto il catalogo EJ200: …`.
- **Mandami:** intestazione, righe 050, 070, 080 e la riga `Codici cercati`.

`Failed to publish CloudWatch metric … AccessDenied` nel log non ferma niente.

### R · Rivedere le risposte (nella v2)

Tutti i testi che la v2 scrive nelle celle, per colonna, **senza codici** (diventano `#`, le
citazioni `«…»`): quante volte si ripete ogni testo e dove, le frasi dette due volte nella
stessa cella, lo stesso testo in più colonne. Poi li guardiamo uno per uno e Claude li migliora.

**R1. Scaricare le stampe di esempio** (cartelle `cicli MOS` e `cicli DR` del bucket di QA; una
volta, 0 $). Vanno in `C:\stampe-civili\MOS` e `C:\stampe-civili\DR`, fuori dai repository
(percorso corto per i 260 caratteri). Si può rilanciare: scarica solo quello che manca.

```powershell
if ($true) {
  $b = Get-Content data/bucket.txt -ErrorAction SilentlyContinue; $d = "C:\stampe-civili"
  if (-not $b) { "FERMO: manca data/bucket.txt. Niente scaricato." } else {
    foreach ($p in ([ordered]@{ "cicli MOS" = "MOS"; "cicli DR" = "DR" }).GetEnumerator()) {
      aws s3 sync "s3://$b/Manufacturing AI/$($p.Key)/" "$d\$($p.Value)" --region eu-south-1 --only-show-errors
      $e = if ($LASTEXITCODE) { " · ERRORE (aws sso login?)" } else { "" }
      $p.Value + ": " + @(Get-ChildItem "$d\$($p.Value)" -Recurse -File -Filter *.pdf -ErrorAction SilentlyContinue).Count + " PDF in $d\" + $p.Value + $e
    }
  }
}
```

- **Deve uscire:** `MOS: N PDF in C:\stampe-civili\MOS` e `DR: N PDF …`, senza `ERRORE`.
- **Mandami:** le due righe.

**R2. Le risposte su qualche ciclo MOS** (modello vero: qualche centesimo e qualche minuto a
ciclo). Prima **2.1 Aggiornare** (porta il comando `risposte`). Chiede quanti cicli (Invio = 3;
**0 = usa quelli già validati**), li valida uno dopo l'altro in `runs/risposte` (resta sul PC,
non si manda) e stampa le risposte senza codici. 21-12: 5 cicli validati, mancava Aggiornare:
dopo 2.1 rilancia e scrivi **0**.

```powershell
if ($true) {
  [Console]::OutputEncoding = [Text.Encoding]::UTF8; $env:PYTHONIOENCODING = "utf-8"
  uv run cycle-validation risposte --help *> $null; $cmd = -not $LASTEXITCODE
  $foto = (Get-ChildItem $env:CV_CONOSCENZA -Directory -Filter "foto-*" | Sort-Object Name | Select-Object -Last 1).FullName
  $pdfs = @(Get-ChildItem "C:\stampe-civili\MOS" -Recurse -File -Filter *.pdf -ErrorAction SilentlyContinue | Sort-Object Name)
  if (-not $cmd) { "FERMO: manca il comando risposte: prima 2.1 Aggiornare." } elseif (-not $foto) { "FERMO: manca la fotografia della conoscenza civile." } elseif (-not $pdfs) { "FERMO: nessuna stampa in C:\stampe-civili\MOS: prima R1." } else {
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

**R2.1 Le risposte dopo le modifiche** ✅ 21-12 (MG195: da 51 a 24 testi diversi). **2.1 Aggiornare**, poi di nuovo **R2**
con **Invio** (3 cicli nuovi: i testi cambiano solo nei cicli validati di nuovo).
- **Deve uscire:** meno testi diversi nella Descrizione; negli OK `Da guardare a mano` solo con
  numeri o limiti; le preservazioni tutte `N/A - Preservazione del componente secondo la
  scheda tecnica, …`.
- **Mandami:** le righe `Risposte:` e `== Descrizione:` e le prime righe di ogni colonna.

**R3. Le risposte di un CSV del frontend** (se il frontend lo fa scaricare; 0 $). Il blocco
chiede il percorso del CSV.

```powershell
if ($true) {
  [Console]::OutputEncoding = [Text.Encoding]::UTF8; $env:PYTHONIOENCODING = "utf-8"
  $csv = (Read-Host "Percorso del CSV (Ctrl+V, Invio)").Trim().Trim('"')
  if (-not (Test-Path -LiteralPath $csv)) { "FERMO: file non trovato, ricopia il percorso." } else { uv run cycle-validation risposte $csv }
}
```

- **Deve uscire e Mandami:** come R2.

**R4. La prova in locale** (per la presentazione). Run and Debug → **«CV v2»** → play. Nel
browser `http://localhost:3000`, pulsante **SSO**, un ciclo di `C:\stampe-civili\MOS`.
- **Deve uscire:** «Validation Passed» o «Completed with Errors» con le righe.
- **Con «Configured debug type 'debugpy' is not supported»:** **Install debugpy Extension**
  (Microsoft), poi quadrato rosso e di nuovo play su «CV v2».
- **Mandami:** la foto del risultato.

### P · Produzione (22-12)

I passi li scrive Claude il 22-12. Da ricordare: in produzione il bucket con la conoscenza
ingestionata è un altro, quindi i puntamenti alla conoscenza vanno cambiati. Oggi niente.

### B · Stampe PVRM340 (sul PC)

**7. Come la v2 legge una PVRM340** (quando arriva la stampa). Nella v2; il blocco chiede il
percorso (Esplora file: tasto destro sul PDF, «Copia come percorso»).

```powershell
if ($true) {
  [Console]::OutputEncoding = [Text.Encoding]::UTF8; $env:PYTHONIOENCODING = "utf-8"
  $pdf = (Read-Host "Percorso della stampa PVRM340 (Ctrl+V, Invio)").Trim().Trim('"')
  if (-not (Test-Path -LiteralPath $pdf)) { "FERMO: file non trovato, ricopia il percorso." } else {
    uv run cycle-validation leggi $pdf --breve
    uv run cycle-validation leggi $pdf --struttura 1
  }
}
```

- **Deve uscire:** con `--breve` numero di operazioni e parser; con `--struttura 1` le righe
  della pagina 1.
- **Mandami:** le due uscite (`--struttura` fino alla riga di `=`).

### C · Domande a Copilot sul frontend (Copilot su **Ask**, cartella del frontend)

**8. Il trattino sotto la scheda.** ✅ 21-12 (con `task` null il frontend scrive «–»: ora la v2
manda `""`). Incolla:

```text
Nel frontend Cycle Validation, tabella Operations, colonna Scheda: cosa viene scritto sotto il
codice della scheda (campo scheda.tabNumber)? Da quali campi dell'oggetto scheda (task, class,
sp_orig, altri) e cosa mostra quando il campo è null, quando manca del tutto e quando è una
stringa vuota? Rispondi con il nome del file, le righe e il codice che lo disegna. Non
modificare niente.
```

**9. I file DT e DM.** ✅ 21-12: nel frontend della cartella non ci sono (niente `dt_files`,
`dm_files`, `technicalDetail`; solo `/validation` con `file`). Poi **9.1**. Incolla:

```text
Nel frontend Cycle Validation, con le modifiche per i file DT e DM: 1) a quali rotte del
backend vengono mandati dt_files e dm_files (EJ200 /upload, /validation, civili)? 2) nella
colonna «Dettaglio tecnico (DT)» che tipo si aspetta technicalDetail (testo o oggetto) e come
sceglie il colore (prefissi «No errors found», «Error found», «Warning», «N/A» come le altre
colonne?) 3) la colonna c'è anche nei cicli civili? Rispondi con file, righe e codice. Non
modificare niente.
```

- **Deve uscire:** file, righe e codice. **Mandami:** la foto di ogni risposta.

**9.1 Dove sono le modifiche DT e DM del frontend** ✅ 21-12: solo sul ramo `develop` del
frontend. Per provarle in locale (15) il frontend va su `develop`: Claude scrive il passo. (0 $, terminale, nella cartella del
frontend). Cerca `dt_files` in tutti i rami scaricati, senza cambiare ramo.

```powershell
if ($true) {
  $fe = @(Get-ChildItem $env:CV_PROGETTI -Directory -Depth 1 -Filter app_frontend_react)
  if ($fe.Count -ne 1) { "FERMO: cartelle app_frontend_react trovate: " + $fe.Count } else {
    Push-Location $fe[0].FullName; git fetch --all --prune --quiet
    "ramo attuale: " + (git branch --show-current)
    $c = @(git log --all --format="%h %ad" --date=short -S dt_files)
    if (-not $c) { "dt_files: in nessun ramo" } else { "dt_files compare in " + $c.Count + " commit, il primo: " + $c[-1]; "rami che lo contengono:"; git branch -a --contains ($c[-1].Split(" ")[0]) }
    Pop-Location
  }
}
```

- **Deve uscire:** `ramo attuale: main` e o `dt_files: in nessun ramo` o l'elenco dei rami.
- **Mandami:** la foto (copri i nomi di persone, se ci sono nei rami).

### D · Il lavaggio con il DT (ramo `feature/dt`, non va in QA)

**10. Andare su `feature/dt`:** **2.3 Blocco 1**.
- **Deve uscire:** `Sei nella v2, ramo feature/dt`. Niente foto.

**11. Aggiornare:** **2.1** (sul ramo scarica la versione `dt`).
- **Deve uscire:** `versione: …`, `... passed`. **Mandami:** le due righe.

**12. Come la v2 legge il DT** (0 $). Il blocco chiede il percorso del DT.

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

- **Deve uscire:** `pagine 6, operazione 020, righe N`; la riga `cartiglio: …` (dimmi i `no`);
  una riga per pezzo `riga 1 (pag. 1): RN 1, P/N 1, data module sì, metodo A`. Con `non letto`
  o `righe 0` fermati.
- **Mandami:** le due uscite e quanti pezzi vedi tu nel DT, per pagina.

**13. Il DT contro gli RN su S3** (0 $, stesso terminale). Chiede il percorso della stampa del
lavaggio.

```powershell
if ($true) {
  [Console]::OutputEncoding = [Text.Encoding]::UTF8; $env:PYTHONIOENCODING = "utf-8"
  $ciclo = (Read-Host "Percorso della stampa del lavaggio (Ctrl+V, Invio)").Trim().Trim('"')
  if (-not (Test-Path -LiteralPath $ciclo)) { "FERMO: file non trovato, ricopia il percorso." } elseif (-not $dt) { "FERMO: manca il DT: prima il compito 12." } else {
    uv run cycle-validation prova-ej200 $ciclo --dt $dt --diagnosi --bucket (Get-Content data/bucket.txt) --conoscenza-ej200 "Manufacturing AI/ingestion-v2-test-qa-output/knowledge/ej200/current.json" --regione eu-south-1
  }
}
```

- **Deve uscire:** `ciclo di lavaggio …: sì` (con `no`: torna al 10); per ogni riga `RN 1:
  righe …, sezioni Cleaning 1 …; P/N 1 pag. 1; data module …`.
- **Mandami:** l'uscita dopo la riga `Catalogo`.

**14. La validazione** (0 $, stesso terminale).

```powershell
uv run cycle-validation prova-ej200 $ciclo --dt $dt --bucket (Get-Content data/bucket.txt) --conoscenza-ej200 "Manufacturing AI/ingestion-v2-test-qa-output/knowledge/ej200/current.json" --regione eu-south-1
```

- **Deve uscire:** righe `technical_sheet` (CORRETTO, ERRATO o WARNING); `CARTELLINO_MANCANTE`
  dove manca il DT. **Mandami:** i conteggi.

**15. Dal frontend in locale** (serve il frontend con DT e DM: 9.1). «CV v2», `http://localhost:3000`, parte EJ200: stampa del
lavaggio, il DT in «Dettaglio tecnico (DT)», se puoi un DM.
- **Deve uscire:** nella colonna DT l'esito del cartellino; sulle altre righe `Warning: [non
  controllabile] Manca il cartellino …`. Nel terminale `cartellini 1, data module 1`.
- **Mandami:** la tabella e le righe `Ciclo …` del terminale.

**16. Salvare sul ramo.** Ferma «CV v2», **2.2 Blocco 1**, poi **2.3 Blocco 3**.
- **Deve uscire:** `## feature/dt...origin/feature/dt` senza `[ahead ...]`. **Mandami:** la fine.

**17. Tornare su `develop`.** **2.3 Blocco 2**, poi **2.1**.
- **Deve uscire:** `Sei nella v2, ramo develop`, `... passed`. Niente foto.

### E · Altre prove in QA (un ciclo alla volta, controllo a mano: 3.1, 3.2)

**18. Il ciclo MOS più lungo.** Deve finire in meno di **10 minuti**. **Mandami:**
intestazione, minuti, e per ogni Warning o Error «giusto», «sbagliato» o «da capire».

**19. Un DR scegliendo MOS.** Deve uscire «Modulo sbagliato». **Mandami:** la foto.

**20. La prima validazione di una chat nuova.** Senza blocchi; se si blocca, F12 → **Network**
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

Lì il lavaggio è acceso; il push non va in QA. Prima di cambiare ramo si salva (2.2 Blocco 1).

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

**Blocco 2: tornare su `develop`** (poi 2.1):

```powershell
$sporchi = git status --short --untracked-files=no
if ($sporchi) { "FERMO: file cambiati e non salvati (prima 2.2 Blocco 1). Niente cambiato:"; $sporchi } else { git fetch --quiet origin develop; git checkout --quiet develop; git merge --quiet --ff-only origin/develop; "Sei nella v2, ramo " + (git branch --show-current) }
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
