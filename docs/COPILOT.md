# Lavorare sul PC aziendale

**Tu** lanci i blocchi e mandi la foto; **Claude** dice il passo dopo; **Copilot** sempre su
**Ask**. Un passo alla volta.

## 0. Prima di iniziare

**Entrare nella v2** (terminale di VS Code; dice anche il ramo):

```powershell
$c = @(Get-ChildItem $env:CV_PROGETTI -Directory -Depth 1 -Filter app_cycle_validation_v2)
if ($c.Count -eq 1) { Set-Location $c[0].FullName; "Sei nella v2, ramo " + (git branch --show-current) } else { "FERMO: cartelle app_cycle_validation_v2 trovate: " + $c.Count }
```

- **Deve uscire:** `Sei nella v2, ramo develop` (o `feature/dt` nei passi 6-13). La barra in
  basso di VS Code può essere di un'altra cartella.

**Regole:** mai foto di `runs\mutazioni\errori.yaml`, `data\errori-nascosti.yaml`,
`data\nascosti\`, `data\pc.env`, `report.md`, `prestazioni.md` interi, `transcripts`,
`runs\manuali-da-ingestionare.txt`. Nei messaggi niente codici veri. Mai `--force`.

| Cosa vedi | Cosa fare |
|---|---|
| `Token has expired`, `SSO session`, `costo 0.00 $` | `aws sso login`, rilancia (e riavvia «CV v2») |
| errore sui certificati | chiudi e riapri VS Code; se resta, foto a Claude |
| `FERMO: ...`, `failed`, `Errore` in rosso | foto a Claude |

---

## 1. Da fare, in ordine

| Ordine | Cosa | Passi | Stato |
|:-:|---|---|---|
| 1 | La v2 nuova in QA | 1-2 | MG208 ✅; **adesso** MG209 |
| 2 | Prove in QA | 3-5 | dopo il passo 2 |
| 2b | La scritta «Completed with Warnings»: la fa e la mette online il collega | F2, quando è online | il collega ci lavora |
| 3 | Ingestion dei documenti EJ200 che mancano | I1-I2 anche subito, I3-I5 dopo | I1 cercati ✅; **I2, poi la RN**; chiedere le 3 RI |
| 4 | Produzione (agente e PVRM340) | P1-P2 anche subito, P3-P5 dopo 5 | 22-12 |
| 5 | Il DT sul PC (resta nel branch) | 6-14 | prima di presentarlo |
| 6 | Il DT in QA | 15 | solo quando lo dici tu |

`develop` = QA; `main` = produzione; `feature/dt` = il DT.

### La v2 nuova in QA e le prove

**1. Aggiornare e salvare** (codice nuovo: MG209; fino a MG208 è già in QA ✅). **0 «Entrare nella v2»**.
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
  dell'operazione 25»; 020 N/A «presa in carico del pezzo»; targhe OK. Nel log una
  riga `modello: op. … risposta …` per sessione, fino a `4/4 fine`.
- **Targhe Warning** con `Server refuses SSL` nel log: Redshift in pausa. Chiedi al collega,
  non riprenderlo tu.
- **Mandami:** intestazione, righe 020, 025, 035 e il log da `0/4` a `4/4`.

**4. Prova QA «stadio 5 A1».**
- **Deve uscire:** 010 N/A «prelievo e identificazione del pezzo»; 0 Error.
- **Mandami:** intestazione e riga 010.

**5. Prova QA «EJ200»: D1, C3 e A3** (C2 e supporto cuscinetto ✅ con MG208 il 22-12: si rifanno solo
in I5).
- **Deve uscire:** D1 025, C3 037 e A3 050 Op. «No errors found» (prima «Punto non trovato»); A3
  020 e 040 Op. «No errors found … Calcolo del manuale: 1,25 × 0,25 mm = 0,31 mm», se il documento
  scrive la profondità di 0,25 mm; D1 020, se è Error o «Verifiche in disaccordo», dice cosa c'è nel
  ciclo e cosa nel manuale. Restano Warning C3 020 e 035 e A3 070: quei numeri nel testo non ci sono.
- **Mandami:** queste righe. Per D1 anche la stampa alla 020, 022 e 040 (che tabella e figura
  cita) e la pagina 3 della RI, con le tabelle 1 e 2 e la figura 4.

`Failed to publish CloudWatch metric … AccessDenied` nel log non ferma niente.

### F · La scritta «Completed with Warnings» (la fa il collega del frontend)

**F1. Chiesto al collega** ✅ (22-12, ha detto sì). Resta da mandargli il nome del campo:

```text
Per i Warning puoi usare il campo cycle_warnings_count, che la v2 manda accanto a
cycle_errors_count. Se cycle_errors_count è 0, _pipeline_errors è vuoto e cycle_warnings_count è
maggiore di 0: "Completed with Warnings". Se il campo manca, resta tutto come oggi.
Il deploy del frontend lo fai tu, giusto? Io faccio quello della cycle validation. Mi scrivi quando è
online?
```

**F2. Guardare la scritta** (quando il collega dice che il frontend nuovo è online, e il passo 2 è
fatto). Il frontend lo modifica e lo mette online il collega, non l'utente. Ricarica la pagina con
**Ctrl+F5** e rifai C2.
- **Deve uscire:** «Completed with Warnings». **Mandami:** la foto della testata.

### I · Ingestion dei documenti EJ200 che mancano

L'elenco è in `docs\DOCUMENTI_MANCANTI.txt`. L'ingestion li fai tu. Il DT non si ingestiona mai.

| Documento trovato | Si può ingestionare adesso? |
|---|---|
| RN, issue 15 | **sì**, dopo I2: la cartella c'è |
| 2 data module | **non ancora**: manca la cartella e il tipo nell'ingestion (I2, domanda 5) |
| Manuale OEM, issue 57 | **non ancora**: come i data module |

**Non** metterli nella cartella di un altro tipo: il tipo lo decide la cartella, e la v2 li
scriverebbe con il tipo sbagliato.

**I1. Cercare i 7 documenti** ✅ 22-12: su S3 nessuno; sui dischi di rete i 2 data module, il manuale
OEM solo con la issue 57, la RN solo con la issue 15. Resta:
1. Chiedi a chi ha il gestionale le **3 RI** (n. 1, 2 e 3 dell'elenco), con la issue scritta lì.
2. Chiedi a un tecnico: il ciclo cita la RN alla issue **09**, noi abbiamo la **15**. Va bene la 15?
- **Mandami:** quali RI hai avuto, con che issue, e la risposta sulla RN.

**I2. Quanto rifà un giro** (Copilot su **Ask**, cartella `ingestion_v2`, ramo `develop`):

```text
Modalità Ask: non modificare file, non lanciare comandi, non leggere data/ né documenti EJ200.
Guarda solo il codice di ingestion_v2 e rispondi corto, con file e riga.
1. Aggiungo 1 PDF (una RN) al campione EJ200 e rilancio il programma "ej200": i file già fatti si saltano?
   Anche quelli "da rivedere", "blocked" e incompleti?
2. Come vedo, senza spendere, quanti file lavorerà il giro prima di lanciarlo?
3. L'indice pubblicato tiene tutti i documenti di prima?
4. Come abbasso il tetto di spesa solo per questo giro?
5. Voglio aggiungere due tipi EJ200: "OEM" (manuale, cartella OEM/raw/) e "DM" (data module con
   codice "E2-A-...", cartella DM/raw/). Elenca i file e le righe da cambiare, senza cambiarli:
   cartelle lette, tipo, codice e issue presi dal nome o dal testo, controlli prima di pubblicare.
6. I file .htm si leggono, o servono i PDF?
7. C'è nel codice un limite al numero di PDF del campione (400, D-146)? Con più file si ferma?
```

- **Deve uscire:** 7 risposte. La più importante è la 1: se i «da rivedere» si rifanno tutti, un
  giro per un solo file può costare come quello grande (circa 100 $).
- **Mandami:** la risposta. Chiedi anche al responsabile l'ok scritto per i file in più:
  l'autorizzazione (D-146) arriva a 400 PDF e il campione ne ha già 700.

**I3. Mettere i documenti nel campione di test** (dopo l'ok di Claude su I2). Adesso la **RN**; le
3 RI quando arrivano; manuale OEM e data module quando l'ingestion ha le loro cartelle.
1. Prendi i documenti trovati in I1. Il nome del file deve avere il codice e l'issue.
2. Console AWS, account **QA** → **S3** → il bucket → `Manufacturing AI/` →
   `ingestion-v2-test-qa/` → per le RI `RI/` → `raw/` → `EF/`, per la RN `RN/` → `raw/` → `RN/`
   → **Upload**. **Mai** in `Manufacturing
   AI/raw/`: lì ci sono gli originali.
3. Se li avevi copiati sul PC, cancellali, anche dal cestino.
- **Deve uscire:** `Upload succeeded`. **Mandami:** solo «fatto»: la pagina ha codici e bucket.

**I4. Il giro da SageMaker** (dopo l'ok di Claude). Apri `avvio_sagemaker.ipynb` in
`ingestion_v2`.
1. Cella 1: `PROGRAM = "ej200"`, `WORKERS = 2`. Poi le celle 2, 3 e 4, una alla volta.
   *Deve uscire* nella 4: `Lucchetto: assente, si può lanciare.`
2. Cella 5: il giro. Tieni aperta la scheda. Per fermarlo solo **Interrupt**, mai chiudere il
   kernel. Se lavora molti più file di quelli che hai aggiunto: **Interrupt** e dimmelo.
3. Cella 6. *Deve uscire:* `Indice: published`, `Versione nuova: sì`, costo e conteggi.
4. **Edit → Clear All Outputs**, salva, poi **Stop** dello spazio.
- **Mandami:** la foto della **sola cella 6** (le celle 3, 5 e 7 hanno bucket o nomi di file).

**I5. Rifare in QA i cicli dei documenti aggiunti.** Aspetta 10 minuti: la v2 prende da sola la conoscenza nuova, senza
deploy.
- **Dopo la RN** (supporto cuscinetto). *Deve uscire:* fonte RN Warning «Edizione del documento
  diversa da quella citata» (09 contro 15, giusto); 067 e 069 controllate sulla RN. Un Error lì va
  guardato: può essere solo la differenza tra le due issue.
- **Dopo le 3 RI** (C1, C2, C3, supporto cuscinetto). *Deve uscire:* fonte RI trovata e operazioni
  controllate su quella; C3 010 senza «documento non caricato».
- **Mandami:** intestazione e righe di quei cicli (di C3 solo la 010).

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
  i `non letta`); una riga per pezzo `riga 1 (pag. 1): RN 1, P/N 1, data module sì, metodo A`.
  Con `non letto` o `righe 0` fermati.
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
i passi **1** e **2** e in QA carichi la stampa del lavaggio con il suo DT.
- **Deve uscire:** come al passo 12. **Mandami:** la tabella.

---

## 2. Aggiornare e salvare (cartella della v2)

### 2.1 Aggiornare il codice sul PC

Ogni volta che Claude cambia qualcosa. Scarica il repository personale (`main`; su
`feature/dt` il ramo `dt`), toglie i file che non ci sono più, copia, lancia i test. Non tocca
`data/`, `runs/`, `eval/casi/aziendali/`, `Dockerfile`, `vendor/`, `uv.lock`.

Il repository è **privato** dal 22-12: la prima volta si apre la finestra di GitHub. Scegli
**Sign in with your browser** ed entra con l'account **personale**, non quello aziendale. Se la
finestra non si apre o esce `Repository not found`: niente è cambiato, foto a Claude.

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

- **Deve uscire:** forse qualche `tolto: ...`, poi `... passed`, nessun `failed`. Con `FERMO`:
  sei nella cartella sbagliata (0).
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

## 3. Provare dal frontend

- **In locale:** Run and Debug → **«CV v2»** → play, `http://localhost:3000`, pulsante **SSO**.
  Se chiede `debugpy`: **Install debugpy Extension** (Microsoft) e di nuovo play.
- **EJ200:** parte EJ200 del frontend, al massimo 20 MB e 60 pagine.
- **Stampe:** civili in `C:\stampe-civili`, EJ200 e DT in `C:\stampe-ej200`.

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
