# Lavorare sul PC aziendale

Cosa fare sul PC, un passo alla volta, con i comandi pronti. Come funziona il programma:
`DOCUMENTAZIONE.md`.

👉 **Cosa fare adesso: [sezione 1](#1-cosa-fare-adesso).**

| Chi | Cosa fa |
|---|---|
| **Tu** | lanci i blocchi sul PC e mandi a Claude la foto dello schermo |
| **Claude** | scrive tutto il codice, legge le foto, dice il passo dopo |
| **Copilot** | sempre in **Ask**: legge e lancia prove, **non cambia mai il codice** |

Sezioni: 0 prima di iniziare · 1 cosa fare adesso · 2 aggiornare e salvare · 3 prove sui cicli
civili · 4 prove dal frontend · 5 dopo una nuova ingestion · 6
QA.

---

## 0. Prima di iniziare

### 0.1 Le parole che servono

| Parola | Cosa vuol dire |
|---|---|
| **v1 / v2** | v1 = il programma di oggi, usato dagli utenti: non si tocca. v2 = quello nuovo, nella cartella `app_cycle_validation_v2` |
| **Repository personale / aziendale** | personale = dove scrive Claude (pubblico, mai dati aziendali). Aziendale = quello dell'azienda; la v2 sta sul ramo `feature/cycle-validation-v2` (`develop` = QA, `main` = produzione) |
| **Blocco** | i comandi dentro un riquadro grigio di questo file. Si copia tutto insieme |
| **Ciclo** (o **stampa**) | il PDF PVRM320 di un ciclo di lavorazione. Tipi: **MOS** (civile), **DR** (civile con Deviation Request), **EJ200** (militare) |
| **Impronta** | 8 caratteri calcolati dal PDF (es. `aaaa1111`): si usa al posto del nome, così nelle foto non ci sono codici veri |
| **Conoscenza / fotografia** | i manuali preparati (ingestion) con cui la v2 confronta il ciclo. Sta su AWS; sul PC ce n'è una copia, la fotografia (solo civile) |
| **Campione QA** | la cartella S3 da cui parte l'ingestion di prova (`Manufacturing AI/ingestion-v2-test-qa/`); gli originali stanno in `Manufacturing AI/raw/` e non si toccano |
| **Esiti** | **CORRETTO**, **ERRATO** (c'è un errore), **WARNING** (serve un controllo a mano) |
| **Prova** | un giro della v2 su un insieme di cicli: conta errori trovati, falsi errori, costo e tempo |
| **Modalità Ask** | in basso nella chat di Copilot deve esserci scritto **Ask**, non *Agent* né *Autopilot* |

### 0.2 Come si lancia un blocco

1. VS Code → menu **Terminal → New Terminal**.
2. La riga del terminale deve **finire con** `app_cycle_validation_v2>`. Se no: `cd` + il
   percorso della cartella `app_cycle_validation_v2`, Invio.
3. Copia il blocco (pulsante di copia in alto a destra del riquadro).
4. Incolla nel terminale con **Ctrl+V** (conferma se chiede di incollare più righe) e premi
   **Invio**.
5. Aspetta che torni `app_cycle_validation_v2>`, confronta con **Deve uscire**, manda la foto
   come dice **Mandami**.

### 0.3 Le regole

- **Copilot sempre in modalità Ask**, mai Agent o Autopilot. Il codice lo cambia solo Claude.
- **Mai foto di:** `runs\mutazioni\errori.yaml`, `data\errori-nascosti.yaml`, le stampe in
  `data\nascosti\`, i `report.md`, i `prestazioni.md` interi, i file in `transcripts`,
  `runs\manuali-da-ingestionare.txt`.
- **Si possono fotografare:** il terminale, i `riepilogo.md`, le tabelle che Claude chiede.
- **Niente codici veri nei messaggi** (manuali, DR, serial e part number, cicli, bucket,
  account): usa le impronte o le parole.
- **Mai `--force`** in git. **Non cambiare i blocchi**, tranne i valori che il testo indica.

### 0.4 Se qualcosa va storto

| Cosa vedi | Cosa vuol dire | Cosa fare |
|---|---|---|
| `Token has expired`, `ExpiredToken`, `SSO session`, oppure `costo 0.00 $` in una prova | accesso AWS scaduto | `aws sso login`, accedi dal browser, rilancia lo stesso blocco |
| `SELF_SIGNED_CERT_IN_CHAIN`, `unable to get local issuer certificate`, `certificato (filtro di rete?)` | il filtro di rete (Zscaler) blocca il certificato | lancia la riga qui sotto e rilancia il blocco (vale fino alla chiusura del terminale) |
| `FERMO: ...` | il blocco si è fermato prima di fare danni: niente è cambiato | leggi il motivo (di solito la cartella del terminale), correggi, rilancia |
| `failed` nei test o una scritta rossa `Errore` | qualcosa non va | **fermati** e manda la foto a Claude |
| il terminale resta fermo molti minuti | di solito una ricerca su S3 troppo grande | **Ctrl+C** e foto a Claude |

```powershell
$env:NODE_EXTRA_CA_CERTS = (Resolve-Path ..\app_cycle_validation\zscaler.pem).Path; $env:AWS_CA_BUNDLE = $env:NODE_EXTRA_CA_CERTS
```

---

## 1. Cosa fare adesso

| | Tappa | Stato |
|---|---|---|
| ✅ | 1-3 · Preparare, campagne, migliorie | 28-11: versione finale salvata sul ramo (0 falsi errori, 42-43/45 e 31/31, 0,006-0,010 $ e 10-13 s a ciclo) |
| ✅ | 4 · EJ200 sul PC (passo 4q) | 29-11: gira su 3 stampe su 3, 0 errati; copie cieche (MG92) 6 trovate su 7, 1 da guardare, 0 sfuggite |
| 👉 | 4b · Base con MG105, prove dal frontend (sezione 4), poi QA | oggi, 2-12 |
| ⬜ | 4c · EJ200: copie cieche fino a 30 (MG42) | dopo le prove dal frontend |
| ⬜ | 5 · Grande ingestion, prova di controllo, QA | dopo |
| ⬜ | 6 · Produzione (`develop` → `main`) | quando i cancelli di `V1_CONTRO_V2.md` sono ✅ |

---

**👉 Adesso (2-12), in ordine: dalla base nuova alla QA**

Fatto oggi: **velocità (MG105)**, con 8 prove sugli stessi 14 cicli (`runs\prove-velocita`;
`eval tempi` per vedere dove va il tempo). 12 sessioni insieme invece di 6: sempre 28 errori su
28, 0 falsi, 0 errori tecnici, stesso costo; **16,7 → 13,7 s a ciclo (−18%)**. Il 99% del tempo
è attesa del modello. Un ciclo ha 8-10 sessioni e con 12 partono tutte subito: il ciclo dura
quanto la sessione più lenta (6-18 s). Conferme e seconda ricerca solo in 1-2 cicli su 14.
Le prossime idee (MG106, MG107) danno poco: dopo la produzione. ✅ Impostazioni del PC pulite.

1. **Nessun testo EJ200 rimasto sul PC (MG88).** Con «CV v2» ferma o senza validazioni in
   corso, nel terminale (0 $):

   ```powershell
   $d = Join-Path $env:TEMP "cycle-validation\knowledge\ej200"; "file EJ200 rimasti: " + @(Get-ChildItem $d -Recurse -File -ErrorAction SilentlyContinue).Count
   ```

   - **Deve uscire:** `file EJ200 rimasti: 0`.
   - **Mandami:** la foto della riga.
2. **Le prove dal frontend** (sezione 4, dalla prova 1 alla 7; la 7 è EJ200). Prima **riavvia
   «CV v2»** (Run and Debug): le impostazioni si leggono all'avvio. Un ciclo civile ora dura
   circa 14 s. Se vedi un Warning «Il manuale non tratta questa operazione, ma la descrizione ha
   un divieto o un limite» è MG99: va bene. Più OK verdi con «Da guardare a mano: …» (per
   esempio su c5ff3cd6 030) è MG102: va bene.
   - **Deve uscire:** quello che dice ogni prova della sezione 4.
   - **Mandami:** le foto dell'intestazione dei risultati (per EJ200 solo l'intestazione con i
     conteggi, niente operazioni) e i tempi delle prove 2 e 7 a parole.
3. **Preparare la QA** (0 $): rifà il Dockerfile e copia le impostazioni appena pulite in
   `config/settings.azienda.yaml` (con 12 sessioni). Cicli militari spenti, come la prima volta.

   ```powershell
   uv run cycle-validation qa --conoscenza-civile "Manufacturing AI/ingestion-v2-test-qa-output/knowledge/civil/current.json"
   ```

   - **Deve uscire:** `buildspec: percorsi spostati sulla v2: N.` (0 va bene se erano già
     spostati) e `Dockerfile scritto (valori aziendali coperti):` con le righe, senza `Errore`.
   - **Mandami:** la foto (i valori aziendali sono già coperti).
4. **Salvare** (2.2, blocco 1 e blocco 2).
   - **Deve uscire:** tra le righe `M` anche `config/settings.azienda.yaml`; il push senza
     `[ahead ...]`.
   - **Mandami:** la foto della parte finale.
5. **QA** (sezione 6, punto 1): la pull request verso `develop` quando lo decidi tu; poi dal
   frontend QA un MOS e un DR.
6. **Macchine attive (MG60): dove sono e come ci si collega** (0 $). Oggi dal PC le targhe escono
   N/A, perché Redshift non si raggiunge. Si cerca un file con le macchine attive, leggibile dal
   PC, e come si collegano a Redshift la v1 e gli altri progetti. Due parti.

   **6a. Domanda a Copilot.** Copilot su **Ask** (non Agent), chat nuova; apri dal workspace
   anche gli altri progetti di `ProgettoDocumenti`, così Copilot li vede. Incolla tutto il testo:

   ```text
   #codebase Lavora solo in lettura: non modificare nessun file e non lanciare comandi. Cerca in
   tutto il workspace (tutti i progetti di ProgettoDocumenti, anche la v1 app_cycle_validation,
   notebook, script, pipeline, job pianificati, Lambda, Glue, Step Functions, Terraform o
   CloudFormation, buildspec, Dockerfile, docker-compose, .env.example, launch.json, README) e
   rispondi alle domande qui sotto.

   Parole da cercare: redshift, redshift_connector, redshift-data, psycopg2, sqlalchemy, 5439,
   UNLOAD, COPY, work_center, work_center_cd, work_center_usage_cd, verify_active_TM, TM,
   macchine, machines, active, targa, export, nightly, cron, schedule, EventBridge.

   1. File delle macchine attive: c'è un posto dove le macchine attive (o tutti i work center)
      vengono scritte in un file (CSV, Parquet, JSON, Excel), per esempio un UNLOAD da Redshift
      su S3, un export notturno o un job pianificato? Per ognuno: progetto, file e numero di
      riga del codice che lo scrive; dove finisce il file (percorso con il bucket coperto); ogni
      quanto viene scritto; formato e nomi delle colonne; se c'è la colonna work_center_usage_cd
      o un'altra che dice «attiva».
   2. Letture da Redshift: ogni posto del codice che legge da Redshift. Per ognuno: progetto,
      file e funzione; come si collega (redshift_connector diretto, Redshift Data API, JDBC,
      SQLAlchemy); da dove prende host, porta, database, utente e password (nome della
      variabile d'ambiente, chiave del secret di Secrets Manager, file di configurazione, ruolo
      IAM); se è un cluster o un workgroup serverless; le colonne lette e il filtro della query.
   3. Rete e permessi: dove gira chi legge da Redshift (ECS, Lambda, SageMaker, PC); quali
      permessi IAM servono (per esempio secretsmanager:GetSecretValue,
      redshift-data:ExecuteStatement, redshift:GetClusterCredentials); se ci sono VPC, subnet o
      security group per raggiungere Redshift; se c'è un modo previsto per collegarsi dal PC
      (tunnel, bastion, VPN, script ensure-*-tunnels).
   4. Collegamenti salvati nel workspace: connessioni SQL salvate in .vscode/settings.json
      (SQLTools), file .sql, notebook con connessioni a Redshift.

   Regole per la risposta: scrivi solo nomi di progetti, file, funzioni, variabili, colonne e
   numeri di riga. Al posto di ogni valore vero scrivi VALORE_SUL_PC: host, account, bucket,
   ARN, nome del secret, nome del database, schema e tabella, utenti, password, codici di
   macchine. Se una cosa non la trovi, scrivi «non trovato» e dove hai cercato. Alla fine una
   tabella: cosa, dove (progetto/file:riga), come.
   ```

   **6b. I collegamenti salvati sul PC** (fuori dal workspace: Copilot non li vede). Stampa solo
   se ci sono, quanti e con quale driver; mai host, utenti o password.

   ```powershell
   $dbeaver = Get-ChildItem "$env:APPDATA\DBeaverData" -Recurse -Filter "data-sources*.json" -ErrorAction SilentlyContinue
   foreach ($f in $dbeaver) { $c = (Get-Content $f.FullName -Raw | ConvertFrom-Json).connections; "DBeaver: " + @($c.PSObject.Properties).Count + " collegamenti, driver: " + ((@($c.PSObject.Properties.Value.driver) | Sort-Object -Unique) -join ", ") }
   if (-not $dbeaver) { "DBeaver: nessun collegamento salvato" }
   $vs = "$env:APPDATA\Code\User\settings.json"; if (Test-Path $vs) { $t = Get-Content $vs -Raw; "VS Code: SQLTools " + $(if ($t -match '"sqltools\.connections"') { "con collegamenti" } else { "senza collegamenti" }) + ", la parola redshift compare " + ([regex]::Matches($t, "(?i)redshift")).Count + " volte" }
   "ODBC: " + ((Get-OdbcDsn -ErrorAction SilentlyContinue | ForEach-Object { $_.DriverName } | Sort-Object -Unique) -join ", ")
   "pgpass: " + $(if (Test-Path "$env:APPDATA\postgresql\pgpass.conf") { "c'è" } else { "non c'è" })
   $n = aws redshift describe-clusters --query "length(Clusters)" --output text 2>$null; "cluster Redshift visibili: " + $(if ($LASTEXITCODE -eq 0) { $n } else { "nessun accesso" })
   $n = aws redshift-serverless list-workgroups --query "length(workgroups)" --output text 2>$null; "workgroup serverless visibili: " + $(if ($LASTEXITCODE -eq 0) { $n } else { "nessun accesso" })
   ```

   - **Deve uscire:** da Copilot le risposte 1-4 e la tabella finale, con `VALORE_SUL_PC` al posto
     dei valori veri. Dal blocco sei righe: `DBeaver: ...`, `VS Code: ...`, `ODBC: ...`,
     `pgpass: ...`, poi cluster e workgroup: un numero oppure `nessun accesso` (il tuo accesso
     AWS non li può vedere: va bene, è una risposta). Prima del blocco fai `aws sso login` (0.4),
     così `nessun accesso` non vuol dire solo accesso scaduto. Il blocco non stampa i messaggi
     di errore di AWS, che contengono l'account.
   - **Mandami:** le foto della risposta di Copilot e del blocco. Se nella risposta di Copilot
     vedi un valore vero (bucket, host, nome di una tabella), coprilo prima della foto.

**⬜ Passo 5 · Grande ingestion e QA** (per ultima)

1. Ingestion di tutti i documenti civili, con le 2 schede LEAP di M5.
   Dalla classifica del 1-12 (`runs\manuali-da-ingestionare.txt`, sul PC): M4, M5 e M6 mancano
   e i loro PDF non sono sul PC, vanno presi; a M3 manca il capitolo di 1 task; i 3 task di M1
   sono nel testo ma non come titolo (correzione dell'indice, MEMORIA sezione 10).
2. Sezione [5](#5-dopo-una-nuova-ingestion): blocchi A e B, archiviare (3.3), cicli veri (3.1)
   e una prova della base sul grande (3.2, 0,25 $).
   - **Mandami:** riga finale e riepilogo.
3. Dimmi il puntatore della conoscenza scelta; poi Salvare (2.2) e QA (sezione 6).

**Quando hai tempo:** dimmi se la guida agli unit test la vuoi in Markdown o in Word.

---

## 2. Aggiornare e salvare

### 2.1 Aggiornare il codice sul PC

**Quando:** ogni volta che Claude dice di aver cambiato qualcosa. **Costa:** niente.

**Cosa fa:** scarica il repository personale; controlla di essere nella cartella
`app_cycle_validation_v2` (se no scrive `FERMO` e non tocca niente); toglie i file che non ci sono
più (`tolto: ...`); copia codice, test, prompt, impostazioni, varianti, campagna, errori noti e
documenti; lancia i test. **Non tocca** `data/`, `runs/`, `eval/casi/aziendali/`, `Dockerfile`,
`vendor/`, `config/settings.azienda.yaml`.

```powershell
$tmp = Join-Path $env:TEMP "cv2-aggiornamento"; Remove-Item -Recurse -Force $tmp -ErrorAction SilentlyContinue
git clone --quiet --depth 1 https://github.com/DavideZanni/cycle-validation-v2.git $tmp
$qui = (Get-Location).ProviderPath; $mirror = "src", "tests", "prompts", "eval\varianti", "examples"
$ok = (Test-Path "$tmp\src\cycle_validation\pipeline.py") -and ((Split-Path -Leaf $qui) -eq "app_cycle_validation_v2"); if (-not $ok) { "FERMO: download non riuscito o terminale non nella cartella app_cycle_validation_v2. Niente cambiato." }
if ($ok) { $tolti = @(foreach ($d in $mirror) { if (Test-Path $d) { Get-ChildItem $d -Recurse -File | Where-Object { $_.FullName -notmatch '\\__pycache__\\' -and -not (Test-Path -LiteralPath (Join-Path $tmp $_.FullName.Substring($qui.Length + 1))) } } }) + @(Get-ChildItem docs -File -Filter *.md | Where-Object { -not (Test-Path -LiteralPath "$tmp\docs\$($_.Name)") }); $tolti | ForEach-Object { "tolto: " + $_.FullName.Substring($qui.Length + 1); Remove-Item -LiteralPath $_.FullName -Force } }
if ($ok) { foreach ($d in $mirror) { robocopy "$tmp\$d" $d /MIR /XD __pycache__ /NFL /NDL /NJH /NJS /NP | Out-Null }; foreach ($d in "docs", "config") { robocopy "$tmp\$d" $d /E /NFL /NDL /NJH /NJS /NP | Out-Null } }
if ($ok) { Copy-Item "$tmp\pyproject.toml", "$tmp\uv.lock", "$tmp\README.md", "$tmp\.gitignore" . -Force; Copy-Item "$tmp\eval\errori-noti.yaml", "$tmp\eval\campagna.yaml" eval -Force }
if ($ok) { Remove-Item -Recurse -Force eval\casi\sintetici, eval\modelli -ErrorAction SilentlyContinue; Get-ChildItem src, tests -Recurse -Directory -Filter __pycache__ | Remove-Item -Recurse -Force; Remove-Item -Recurse -Force .pytest_cache, .mypy_cache, .ruff_cache -ErrorAction SilentlyContinue }
if ($ok) { Set-Content .python-version "3.14" -Encoding ascii }
Remove-Item -Recurse -Force $tmp -ErrorAction SilentlyContinue
if ($ok) { uv run pytest -q }
```

- **Deve uscire:** forse qualche `tolto: ...`; poi puntini e, in fondo, `... passed` (qualche
  `skipped` va bene) e **nessun** `failed`. Con `FERMO` niente è cambiato e i test non
  partono: entra nella cartella (0.2) e rilancia tutto il blocco. (`error: Failed to spawn:
  pytest` vuol dire la stessa cosa: terminale nella cartella sbagliata.)
- **Mandami:** la foto dell'ultima riga (e delle righe `tolto:`). Se c'è `failed`: la foto
  dell'elenco `FAILED`.

### 2.2 Salvare nel repository aziendale

**Quando:** dopo un Aggiornare andato bene, quando Claude lo dice. **Costa:** niente. Salva la v2
sul ramo `feature/cycle-validation-v2`; `develop` e `main` non cambiano. I dati aziendali restano
fuori (git li ignora). Due blocchi: commit, poi push.

**Blocco 1: commit**

```powershell
git rm -r -q --ignore-unmatch eval/casi/sintetici eval/modelli
git add src tests docs examples eval/errori-noti.yaml eval/campagna.yaml eval/varianti config prompts pyproject.toml uv.lock README.md .gitignore .python-version Dockerfile ../buildspec.yml
if (Test-Path vendor) { git add vendor }
git status --short
git commit -m "v2: aggiornamento dal repository personale"
```

- **Deve uscire:** righe `M`/`A`/`D` solo sotto le cartelle del `git add`, **niente** sotto
  `data/` o `runs/`; poi il riepilogo del commit. `nothing to commit` va bene: lancia lo stesso
  il blocco 2.

**Blocco 2: push** (controlla da solo ramo e file; se qualcosa non torna scrive `FERMO` e non
manda niente)

```powershell
$branch = git branch --show-current
$fuori = git show --name-only --format= HEAD | Where-Object { $_ -and $_ -notmatch '^app_cycle_validation_v2/(src|tests|docs|examples|eval/casi/sintetici|eval/varianti|eval/modelli|config|prompts|vendor)/|^app_cycle_validation_v2/(pyproject\.toml|uv\.lock|README\.md|\.gitignore|\.python-version|Dockerfile|eval/errori-noti\.yaml|eval/campagna\.yaml)$|^buildspec\.yml$' }
if ($branch -ne "feature/cycle-validation-v2") {
  "FERMO: sei sul branch '$branch', non su feature/cycle-validation-v2. Niente push."
} elseif ($fuori) {
  "FERMO: nell'ultimo commit ci sono file fuori dalle cartelle previste. Niente push:"; $fuori
} else {
  git push origin feature/cycle-validation-v2; git log --oneline -1; git status -sb | Select-Object -First 1
}
```

- **Deve uscire:** la riga del push, l'ultimo commit e
  `## feature/cycle-validation-v2...origin/feature/cycle-validation-v2` **senza** `[ahead ...]`.
- **Se esce `FERMO` o il push è rifiutato:** non insistere, niente `--force`: foto a Claude.
- **Mandami:** la foto della parte finale.

---

## 3. Prove sui cicli civili

Servono dopo la grande ingestion (passo 5). Come funzionano: `DOCUMENTAZIONE.md` 15.2.

### 3.1 Scegliere i cicli veri

**Cosa fa:** sceglie i cicli del grande (i noti e i veri civili con almeno l'80% delle
operazioni confrontabili). **Quando:** dopo una nuova ingestion. **Costa:** niente. I percorsi restano in `runs\prove-grande\cicli.txt`; a schermo solo impronte.

```powershell
[Console]::OutputEncoding = [Text.Encoding]::UTF8; $env:PYTHONIOENCODING = "utf-8"
$foto = (Get-ChildItem eval/casi/aziendali/conoscenza -Directory -Filter "foto-*" | Sort-Object Name | Select-Object -Last 1).FullName
$kb = "$foto/Manufacturing AI/ingestion-v2-test-qa-output/knowledge/civil/"; $v = $kb + (Get-Content ($kb + "current.json") | ConvertFrom-Json).path
uv run cycle-validation eval scegli (Resolve-Path "..\..").Path --knowledge $v --quanti 0 --out runs/prove-grande/cicli.txt
```

- **Deve uscire:** `Stampe: ... Scelti N: noti 14, veri M. Per tipo: MOS ..., DR ....` e una riga
  per ciclo. Se N è più di 100: foto a Claude (si mette `--quanti 100`).
- **Mandami:** la foto.

### 3.2 Una prova a mano

**Quando:** quando un passo lo dice. **Cosa cambiare:** nella terza
riga `$nome` (`"base"` o il nome di una variante) e `$insieme` (`"piccolo"` o `"grande"`).
**Costa:** circa 0,17 $ il piccolo con Haiku.

```powershell
[Console]::OutputEncoding = [Text.Encoding]::UTF8; $env:PYTHONIOENCODING = "utf-8"
$nome = "base"; $insieme = "piccolo"
$foto = (Get-ChildItem eval/casi/aziendali/conoscenza -Directory -Filter "foto-*" | Sort-Object Name | Select-Object -Last 1).FullName
$kb = "$foto/Manufacturing AI/ingestion-v2-test-qa-output/knowledge/civil/"; $v = $kb + (Get-Content ($kb + "current.json") | ConvertFrom-Json).path
$variante = if (Test-Path "eval/varianti/$nome.yaml") { @("--variante", "eval/varianti/$nome.yaml") } else { @() }
$dieci = Get-ChildItem (Resolve-Path "..\..").Path -Recurse -Filter "*.pdf" -ErrorAction SilentlyContinue | Where-Object { $_.Name -like "*errori*" -or (Get-FileHash $_.FullName).Hash.Substring(0, 8).ToLower() -in @("4e64d49a", "8bdb25d5", "04ecaabe", "5ff17062", "895167b9", "22f586bb", "737dec71", "2d724fba") } | Group-Object { (Get-FileHash $_.FullName).Hash } | ForEach-Object { $_.Group[0] }
$cicli = @("--attesi", "eval/errori-noti.yaml")
if ($insieme -eq "grande") { $cicli += @("--lista", "runs/prove-grande/cicli.txt") } else { $cicli += @($dieci.FullName); if (Test-Path runs/mutazioni/lista.txt) { $cicli += @("--lista", "runs/mutazioni/lista.txt", "--attesi", "runs/mutazioni/errori.yaml") }; if (Test-Path data/errori-nascosti.yaml) { $cicli += @("data/nascosti", "--attesi", "data/errori-nascosti.yaml") } }
"prova «$nome» sull'insieme $insieme" + $(if ($variante) { " con la variante" } else { "" })
uv run cycle-validation eval prova @cicli --nome $nome --knowledge $v --config data/settings.yaml @variante --cartella "runs/prove-$insieme"
```

- **Deve uscire:** una riga per ciclo (`<impronta> errori|giusto|vero (MOS|DR): trovati ... ·
  mancati ... · ERRATO in più ...`; per le copie cieche solo `mai visto: trovato|mancato`), poi
  `Prova «...»: visti ... · costo ... $`. Se esce `ATTENZIONE: prova non valida`: sezione 0.4.
- **Mandami:** la foto della riga finale.

### 3.3 Togliere e archiviare le prove

**Togliere una prova:** cancella la sua cartella in `runs\prove-...`, poi rifai il riepilogo
(gratis):

```powershell
uv run cycle-validation eval riepilogo --cartella runs/prove-piccolo
```

**Archiviare** (quando cambia la conoscenza: le prove vecchie non si confrontano più con le
nuove). Sposta `runs\prove-piccolo` e `runs\prove-grande` in `runs\archivio-<data>-...` (restano
da leggere) e rimette al suo posto la lista dei cicli scelti.

```powershell
$d = Get-Date -Format "yyyyMMdd-HHmm"; "piccolo", "grande" | ForEach-Object { if (Test-Path "runs/prove-$_") { Move-Item "runs/prove-$_" "runs/archivio-$d-$_" } }
New-Item -ItemType Directory -Force runs/prove-grande | Out-Null; Copy-Item "runs/archivio-$d-grande/cicli.txt" runs/prove-grande/cicli.txt; Get-ChildItem runs -Directory | Select-Object Name
```

---

## 4. Prove dal frontend

**Come si avvia:** VS Code → **Run and Debug** → **«CV v2»** → avvia; poi nel browser
`http://localhost:3000`. **Costa:** qualche centesimo per ciclo. Le targhe escono sempre
N/A (dal PC il database delle macchine non si raggiunge): è normale. Le righe rosse
`ECONNREFUSED` nel terminale del frontend (altri progetti spenti) non contano.

**Prima volta con EJ200 (MG88):** in `.vscode\launch.json`, nella voce «CV v2 (porta 8003)»,
dentro `"env"`, cambia `"EJ200_VALIDATION_ENABLED": "false"` in `"true"` e aggiungi sotto:

```json
"EJ200_KNOWLEDGE_POINTER": "Manufacturing AI/ingestion-v2-test-qa-output/knowledge/ej200/current.json",
```

A mano (Copilot non deve modificarlo); poi ferma e riavvia «CV v2». I testi dei manuali EJ200
stanno sul PC solo mentre una validazione EJ200 è in corso e si cancellano alla fine; niente
transcript. Con `false` il caricamento EJ200 risponde `501 Not Implemented`.

Le prove, in ordine:

1. **I tre cicli «con errori»** (MOS): gli ERRATO devono essere quelli delle prove.
2. **Il ciclo MOS più lungo:** tempo fino al risultato sotto i **10 minuti**.
3. **Un DR con serial number e condition**, poi lo stesso **senza** (se Confirm non si accende,
   salta: il frontend non si fa cambiare, è un limite noto).
4. **File sbagliato:** un DR scegliendo MOS → deve uscire «Modulo sbagliato».
5. **Storico:** riapri una chat, rinominala, cancellala.
6. **Download** del CSV dei risultati.
7. **EJ200:** scegli militare e carica una stampa EJ200 delle prove. Nel terminale di CV v2
   `upload ... 200 OK` (non `501`); gli ERRATO devono essere quelli noti della stampa.

**Mandami:** la foto dell'intestazione dei risultati di ogni prova e il tempo delle prove 2 e
7 a parole. Se qualcosa non va: foto del frontend e del log di CV v2.

---

## 5. Dopo una nuova ingestion

**Quando:** dopo aver caricato manuali nuovi nella conoscenza civile. **In ordine:** blocco A
(fotografia), blocco B (lista dei manuali), archiviare le prove (3.3), cicli veri (3.1), una
prova della base sul grande (3.2).

**A. Fotografia della conoscenza** (scarica e controlla la conoscenza civile di prova)

```powershell
$foto = "eval/casi/aziendali/conoscenza/foto-" + (Get-Date -Format "yyyyMMdd-HHmm")
uv run cycle-validation eval fotografia --bucket (Get-Content data/bucket.txt) --prefisso "Manufacturing AI/ingestion-v2-test-qa-output/knowledge/civil/" --out $foto --regione eu-south-1
$kb = "$foto/Manufacturing AI/ingestion-v2-test-qa-output/knowledge/civil/"; "versione pubblicata: " + (Get-Content ($kb + "current.json") | ConvertFrom-Json).path; uv run cycle-validation kb-check ($kb + (Get-Content ($kb + "current.json") | ConvertFrom-Json).path)
```

- **Deve uscire:** `Fotografia in ...`, una `versione pubblicata` **diversa** da
  `v/20261123T142517Z/` e i conteggi di `kb-check` senza righe `Errore:`.

**B. La lista dei manuali** (gratis; a schermo i manuali si chiamano M1, M2...; i codici veri
restano in `runs\manuali-da-ingestionare.txt`)

```powershell
[Console]::OutputEncoding = [Text.Encoding]::UTF8; $env:PYTHONIOENCODING = "utf-8"
$foto = (Get-ChildItem eval/casi/aziendali/conoscenza -Directory -Filter "foto-*" | Sort-Object Name | Select-Object -Last 1).FullName
$kb = "$foto/Manufacturing AI/ingestion-v2-test-qa-output/knowledge/civil/"; $v = $kb + (Get-Content ($kb + "current.json") | ConvertFrom-Json).path; "conoscenza: " + (Split-Path -Leaf $foto) + " · " + (Get-Content ($kb + "current.json") | ConvertFrom-Json).path
uv run cycle-validation manuali (Resolve-Path "..\..").Path --conoscenza $v --errori 298bc28e=005,035 --errori c5ff3cd6=030,040 --errori f355dc3c=010,030,040,050 --errori 5ff17062=010,030,040,050 --errori 895167b9=010,030,050,060 --errori 22f586bb=010,030,050,060 --errori 38960731=050 --errori 8d3c673c=140 --errori e9b74c84=025
```

- **Deve uscire:** `Manuali citati: N; da ingestionare (mancano): M; già dentro ma con task che
  mancano: K.` e una riga per manuale (`M1: ...`). Con i file nuovi i numeri devono scendere
  (prima: M1 con 3 task mancanti, l'SPM con 1, M4 e M5 mancanti).
- **Mandami:** la foto dello **schermo**. Il file `runs\manuali-da-ingestionare.txt` ha i codici
  veri e i percorsi: serve a te per l'ingestion, **non fotografarlo**.

---

## 6. QA (più avanti)

QA è l'ambiente di prova dell'azienda (ramo `develop`). Dockerfile e buildspec della v2 sono già
sul ramo feature. Finché il ramo non arriva su `develop`, QA resta sulla v1. **Quando arriva su
`main`, anche la produzione passa alla v2:** prima serve una prova QA riuscita.

1. **Pull request** da `feature/cycle-validation-v2` verso `develop`. Quando è unita: dal
   frontend QA un ciclo MOS e un DR (in QA le targhe si controllano davvero). Mandami la foto
   dell'intestazione dei risultati.
2. **Se la v2 in QA non parte:** torna alla v1, poi Salvare (2.2) e pull request.

```powershell
uv run cycle-validation qa --torna-alla-v1
```

3. **Cicli militari** (solo dopo una prova QA riuscita), poi Salvare (2.2) e pull request:

```powershell
uv run cycle-validation qa --conoscenza-civile "Manufacturing AI/ingestion-v2-test-qa-output/knowledge/civil/current.json" --ej200 --conoscenza-ej200 "Manufacturing AI/ingestion-v2-test-qa-output/knowledge/ej200/current.json"
```

La conoscenza: nei blocchi c'è quella di prova; quando scegli la tua (passo 5 della sezione 1)
Claude cambia il puntatore qui. Se Claude dice che il comando `qa` è cambiato: rilancia lo
stesso comando (senza `--ej200` finché i cicli militari sono spenti), poi Salvare.

