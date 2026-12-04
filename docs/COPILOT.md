# Lavorare sul PC aziendale

Cosa fare sul PC, un passo alla volta. Come funziona il programma: `DOCUMENTAZIONE.md`.

👉 **Cosa fare adesso: [sezione 1](#1-cosa-fare-adesso).**

| Chi | Cosa fa |
|---|---|
| **Tu** | lanci i blocchi sul PC e mandi a Claude la foto dello schermo |
| **Claude** | scrive il codice, legge le foto, dice il passo dopo; i passi per cercare nei manuali li scrive in chat |
| **Copilot** | sempre in **Ask**: non cambia mai il codice |

---

## 0. Prima di iniziare

### 0.1 Le parole che servono

| Parola | Cosa vuol dire |
|---|---|
| **v1 / v2** | v1 = il programma di oggi, non si tocca. v2 = quello nuovo, nella cartella `app_cycle_validation_v2` |
| **Blocco** | i comandi dentro un riquadro grigio di questo file: si copiano tutti insieme |
| **Impronta** | 8 caratteri calcolati dal PDF: si usano al posto del nome, così nelle foto non ci sono codici veri |
| **Conoscenza** | i manuali preparati (ingestion) con cui la v2 confronta il ciclo. Sta su S3; sul PC ce n'è una copia (la fotografia) |
| **Esiti** | **OK** (corretto), **Error** (c'è un errore), **Warning** (da controllare a mano), **N/A** |

### 0.2 Come si lancia un blocco

1. VS Code → **Terminal → New Terminal**.
2. La riga deve **finire con** `app_cycle_validation_v2>`. Se no: `cd` + il percorso della
   cartella, Invio.
3. Copia il blocco (pulsante in alto a destra del riquadro), incolla con **Ctrl+V**, **Invio**.
4. Aspetta che torni `app_cycle_validation_v2>`, guarda **Deve uscire**, manda la foto di
   **Mandami**.

### 0.3 Le regole

- **Copilot sempre in Ask**, mai Agent o Autopilot.
- **Mai foto di:** `runs\mutazioni\errori.yaml`, `data\errori-nascosti.yaml`, `data\nascosti\`, i
  `report.md`, i `prestazioni.md` interi, i `transcripts`, `runs\manuali-da-ingestionare.txt`,
  `data\pc.env`, i fogli di `runs\analisi\` (hanno i codici veri).
- **Niente codici veri nei messaggi:** usa le impronte, i numeri di operazione, M1, M2…
- **Mai `--force`** in git. **Non cambiare i blocchi**, tranne i valori che il testo indica.

### 0.4 Se qualcosa va storto

| Cosa vedi | Cosa fare |
|---|---|
| `Token has expired`, `ExpiredToken`, `SSO session`, `costo 0.00 $` | `aws sso login`, poi rilancia il blocco |
| `SELF_SIGNED_CERT_IN_CHAIN`, `unable to get local issuer certificate` | lancia la riga qui sotto, poi rilancia il blocco |
| `FERMO: ...` | niente è cambiato: leggi il motivo (di solito la cartella), correggi, rilancia |
| `failed` nei test o `Errore` in rosso | **fermati** e manda la foto a Claude |
| il terminale resta fermo molti minuti | **Ctrl+C** e foto a Claude |

```powershell
$env:NODE_EXTRA_CA_CERTS = (Resolve-Path ..\app_cycle_validation\zscaler.pem).Path; $env:AWS_CA_BUNDLE = $env:NODE_EXTRA_CA_CERTS
```

---

## 1. Cosa fare adesso

**Dove siamo:** v2 pronta e provata sul PC (✅ fino al 3-12). 👉 **Adesso:** analisi a mano,
prove dal frontend, QA. ⬜ Dopo: grande ingestion, EJ200 (più copie cieche), produzione (quando
`V1_CONTRO_V2.md` è tutto ✅).

**Piano per il responsabile (4-11 dicembre)**

- **Venerdì 4:** chiudo il codice, con lo stesso standard degli altri servizi aziendali.
- **Lunedì 7:** porto le due pipeline in QA e faccio le prime prove dal frontend.
- **Martedì 8:** festa.
- **Mercoledì 9:** verifico in QA su cicli MOS e DR veri, confrontando i risultati con la v1.
- **Giovedì 10:** margine per verifiche e punti rimasti aperti.
- **Venerdì 11:** integrazione finale e preparazione al rilascio.

**Una regola:** se Claude dice di aver cambiato il codice, prima fai **Aggiornare** (2.1).

### 👉 I passi, in ordine

---

#### Passo A · Analisi a mano del ciclo «errori da kaizen»

**A1. Prepara il foglio** (gratis). Lancia il blocco: cerca il PDF, scrive il foglio in
`runs/analisi/` e lo apre in VS Code. **Per un altro ciclo** cambia solo `$nome` (una parola
del nome del PDF).

```powershell
$nome = "kaizen"
[Console]::OutputEncoding = [Text.Encoding]::UTF8; $env:PYTHONIOENCODING = "utf-8"
$foto = (Get-ChildItem eval/casi/aziendali/conoscenza -Directory -Filter "foto-*" | Sort-Object Name | Select-Object -Last 1).FullName
$kb = "$foto/Manufacturing AI/ingestion-v2-test-qa-output/knowledge/civil/"; $v = $kb + (Get-Content ($kb + "current.json") | ConvertFrom-Json).path
$pdf = Get-ChildItem (Resolve-Path "..\..").Path, "$HOME\Downloads", "$HOME\Desktop" -Recurse -Filter "*$nome*.pdf" -ErrorAction SilentlyContinue | Select-Object -First 1
"PDF: " + $pdf.Name; "conoscenza: " + $v
uv run cycle-validation leggi $pdf.FullName --testi $v --analisi "runs/analisi/$nome.md"
code "runs/analisi/$nome.md"
```

- **Deve uscire:** `PDF: errori da kaizen.pdf`, poi `12 operazioni · foglio scritto in
  runs\analisi\kaizen.md`, e si apre il foglio. Se `PDF:` è vuoto: copia il PDF in
  `Downloads` e rilancia.

**A2. Controlla le operazioni** con `docs/CONTROLLI.md`. Come cercare nei manuali: chiedilo a
Claude, te lo scrive in chat.

**A3. Dove guardare meglio:** 060 e 070 («op.10» è giusto o doveva essere 020? targa della
070); 100 e 110 (scheda: trattamento, motore, SP.ORIG); 140 (italiano e inglese).

- **Mandami:** una riga per operazione, senza codici (sezione 5 di `CONTROLLI.md`). Per
  esempio: `070 targa: trovato` · `060 rimando: trovato` · `il resto ok`.

---

#### Passo B · Analisi a mano del ciclo «A3 con errori»

La v1 dice «Validation Passed»; la v2 trova 2 Error (005 e 035).

**B1.** Il blocco di **A1** con la prima riga `$nome = "A3 con errori"`.
**B2.** Controlla le operazioni come in A2; i passi per i manuali sono nella chat con Claude.

- **Deve uscire:** `9 operazioni · foglio scritto in runs\analisi\A3 con errori.md`.
- **Mandami:** una riga per operazione, senza codici, e quale dei due subtask SPM della riga
  NOTE è giusto (quello che finisce con 035 o con 029).

---

#### Passo C · La pulizia di 1 riga, il tempo, la chat EJ200

1. Nel foglio `runs/analisi/kaizen.md`, operazione **090**, sotto «Testi da aprire»: **Ctrl+clic**
   sul link con `CLEANING`. Il manuale si apre su quella riga.
2. Nella finestra di «CV v2» cerca l'ultima riga `Validazione … finita in X s`.
3. Frontend: pulsante militare, chat EJ200 nuova, carica una stampa finta da
   `C:\stampe-ej200`; alla fine premi **F5** e clicca la chat nella barra a sinistra.

- **Deve uscire:** il manuale aperto su una riga con «CLEANING»; un numero di secondi; la chat
  EJ200 ancora nella barra, con i suoi messaggi.
- **Mandami:** la foto del manuale (la riga della pulizia in alto e le 30 righe sotto); il
  numero X; le foto della chat EJ200.

---

#### Passo D · Le prove dal frontend

Le 7 prove della **sezione 4**. **Prima:** riavvia «CV v2». Vanno bene: un OK con sotto «Da
guardare a mano: …» e un Warning «Il manuale non tratta questa operazione, ma la descrizione ha
un divieto o un limite».

- **Mandami:** l'intestazione dei risultati di ogni prova e le righe `Validazione ... finita in
  X s`.

---

#### Passo E · Preparare la QA

**Prima:** Claude deve aver chiarito quale tabella delle macchine usare in QA (MG108).

```powershell
uv run cycle-validation qa --conoscenza-civile "Manufacturing AI/ingestion-v2-test-qa-output/knowledge/civil/current.json"
```

- **Deve uscire:** `buildspec: percorsi spostati sulla v2: N.`, `Dockerfile scritto (valori
  aziendali coperti):` con le righe del Dockerfile (con `requirements.txt`, `pip check`,
  `app_backend.py`, `uvicorn_worker.UvicornWorker`; senza `pyproject.toml`), nessun `Errore`.
- **Mandami:** la foto.

---

#### Passo F · Salvare e Passo G · QA

**F:** i due blocchi della **sezione 2.2**. **G:** la **sezione 6**, quando lo decidi tu.

---

### ⬜ Dopo: la grande ingestion

1. Ingestion di tutti i documenti civili (mancano M4, M5, M6; a M3 un capitolo; a M1 3 task).
2. **Sezione 5** (fotografia e lista dei manuali), poi 3.3, 3.1 e 3.2 (la base sul grande).
3. Dimmi quale conoscenza hai scelto; poi Salvare (2.2) e QA (sezione 6).

---

## 2. Aggiornare e salvare

### 2.1 Aggiornare il codice sul PC

**Quando:** ogni volta che Claude dice di aver cambiato qualcosa. **Costa:** niente.

**Cosa fa:** scarica il repository personale; controlla di essere nella cartella
`app_cycle_validation_v2` (se no scrive `FERMO` e non tocca niente); toglie i file che non ci sono
più (`tolto: ...`); copia `app_backend.py`, `requirements.txt`, codice, test, prompt,
impostazioni, varianti, campagna, errori noti e documenti; lancia i test. **Non tocca** `data/`,
`runs/`, `eval/casi/aziendali/`, `Dockerfile`, `vendor/`, `config/settings.azienda.yaml`.

```powershell
$tmp = Join-Path $env:TEMP "cv2-aggiornamento"; Remove-Item -Recurse -Force $tmp -ErrorAction SilentlyContinue
git clone --quiet --depth 1 https://github.com/DavideZanni/cycle-validation-v2.git $tmp
$qui = (Get-Location).ProviderPath; $mirror = "src", "tests", "prompts", "eval\varianti", "examples"
$ok = (Test-Path "$tmp\src\cycle_validation\pipeline.py") -and ((Split-Path -Leaf $qui) -eq "app_cycle_validation_v2"); if (-not $ok) { "FERMO: download non riuscito o terminale non nella cartella app_cycle_validation_v2. Niente cambiato." }
if ($ok) { $tolti = @(foreach ($d in $mirror) { if (Test-Path $d) { Get-ChildItem $d -Recurse -File | Where-Object { $_.FullName -notmatch '\\__pycache__\\' -and -not (Test-Path -LiteralPath (Join-Path $tmp $_.FullName.Substring($qui.Length + 1))) } } }) + @(Get-ChildItem docs -File -Filter *.md | Where-Object { -not (Test-Path -LiteralPath "$tmp\docs\$($_.Name)") }); $tolti | ForEach-Object { "tolto: " + $_.FullName.Substring($qui.Length + 1); Remove-Item -LiteralPath $_.FullName -Force } }
if ($ok) { foreach ($d in $mirror) { robocopy "$tmp\$d" $d /MIR /XD __pycache__ /NFL /NDL /NJH /NJS /NP | Out-Null }; foreach ($d in "docs", "config") { robocopy "$tmp\$d" $d /E /NFL /NDL /NJH /NJS /NP | Out-Null } }
if ($ok) { Copy-Item "$tmp\app_backend.py", "$tmp\requirements.txt", "$tmp\pyproject.toml", "$tmp\uv.lock", "$tmp\README.md", "$tmp\.gitignore" . -Force; Copy-Item "$tmp\eval\errori-noti.yaml", "$tmp\eval\campagna.yaml" eval -Force }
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
git add app_backend.py requirements.txt src tests docs examples eval/errori-noti.yaml eval/campagna.yaml eval/varianti config prompts pyproject.toml uv.lock README.md .gitignore .python-version Dockerfile ../buildspec.yml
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
$fuori = git show --name-only --format= HEAD | Where-Object { $_ -and $_ -notmatch '^app_cycle_validation_v2/(src|tests|docs|examples|eval/casi/sintetici|eval/varianti|eval/modelli|config|prompts|vendor)/|^app_cycle_validation_v2/(app_backend\.py|requirements\.txt|pyproject\.toml|uv\.lock|README\.md|\.gitignore|\.python-version|Dockerfile|eval/errori-noti\.yaml|eval/campagna\.yaml)$|^buildspec\.yml$' }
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

### 2.3 Rileggere le macchine attive

**Quando:** quando vuoi l'elenco aggiornato (per esempio prima di una presentazione).
**Costa:** niente. **Prima:** `aws sso login`, se non l'hai fatto oggi. Il nome della tabella
sta in `data\pc.env` (riga `REDSHIFT_TABLE=`): sta in `data\`, fuori da git, e Copilot non lo
legge. Mai foto di quel file. Poi riavvia «CV v2», che legge `data/macchine_attive.json`
(`MACHINES_SOURCE` e `MACHINES_FILE` in `launch.json`).

```powershell
foreach ($r in Get-Content data\pc.env) { if ($r -match '^\s*([A-Z_]+)\s*=\s*(.+?)\s*$') { Set-Item "env:$($Matches[1])" $Matches[2] } }; "Tabella nel file: " + $(if ($env:REDSHIFT_TABLE) { "sì" } else { "NO" })
foreach ($file in Get-ChildItem "$env:APPDATA\DBeaverData" -Recurse -Filter "data-sources*.json" -ErrorAction SilentlyContinue) { $j = Get-Content $file.FullName -Raw | ConvertFrom-Json; foreach ($p in $j.connections.PSObject.Properties) { $k = $p.Value.configuration; if ("$($p.Value.driver) $($k.url)" -match "(?i)redshift") { $h = $k.host; if (-not $h -and $k.url -match "//([^:/;?]+)") { $h = $Matches[1] }; $porta = if ($k.port) { $k.port } else { "5439" }; $db = $k.database; "DBeaver: database " + $(if ($db) { "trovato" } else { "NON trovato" }) } } }
if (-not $h) { "FERMO: collegamento Redshift di DBeaver non trovato" } else { $extra = @(); if ($db) { $extra += "--database", $db }; uv run --with redshift_connector cycle-validation macchine --v1 ../app_cycle_validation --host $h --porta $porta @extra --out data/macchine_attive.json }
```

- **Deve uscire:** `Tabella nel file: sì`, `DBeaver: database trovato`, `Tabella data: diversa
  da quella della v1.`, `Macchine attive: N (...)` con N circa 3269. Con `Tabella nel file: NO`:
  apri il file con `code data\pc.env`, il nome va subito dopo l'uguale, Ctrl+S.
- **Mandami:** la foto delle ultime righe.

---

## 3. Prove sui cicli civili

Servono dopo la grande ingestion (sezione 1, «Dopo»). Come funzionano: `DOCUMENTAZIONE.md` 15.2.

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
`http://localhost:3000`. **Costa:** qualche centesimo per ciclo. Le targhe si controllano con
le macchine del file (`MACHINES_SOURCE=file`; per rileggerle: 2.3). Le righe rosse
`ECONNREFUSED` nel terminale del frontend (altri progetti spenti) non contano. EJ200 è acceso in
`launch.json`; se l'upload EJ200 risponde `501`: MEMORIA, tabella dei problemi.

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

**Mandami:** la foto dell'intestazione dei risultati di ogni prova e delle righe
`Validazione ... finita in X s`. Se qualcosa non va: foto del frontend e del log di «CV v2».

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

La conoscenza: nei blocchi c'è quella di prova; quando scegli la tua (dopo la grande ingestion)
Claude cambia il puntatore qui. Se Claude dice che il comando `qa` è cambiato: rilancia lo
stesso comando (senza `--ej200` finché i cicli militari sono spenti), poi Salvare.

