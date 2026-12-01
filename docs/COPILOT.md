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
civili · 4 prove dal frontend · 5 dopo una nuova ingestion · 6 ingestion e indice (guida e pulizia) · 7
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
| 👉 | 4b · Prove a mano dal frontend: MOS, DR ed EJ200 (sezione 4) | oggi, 1-12 |
| ⬜ | 4c · EJ200: copie cieche fino a 30 (MG42) | dopo le prove dal frontend |
| ⬜ | 5 · Grande ingestion, prova di controllo, QA | dopo |
| ⬜ | 6 · Produzione (`develop` → `main`) | quando i cancelli di `V1_CONTRO_V2.md` sono ✅ |

---

**👉 Adesso (1-12), in ordine**

Fatti oggi: `prova-ej200` (MG91 vista), classifica dei manuali (MG61), campagna di MG93 (0
falsi errori), MG103 nella base, pulizia del codice (MG104), revisione del codice, EJ200 dal
frontend in locale (MG88); Aggiornare e Salvare (push riuscito, 16:06); le due righe EJ200 in
`launch.json`. Sera: dal frontend 5 validazioni EJ200 e 2 civili, tutte `200 OK`, nessun errore
nel log.

1. **Nessun testo EJ200 rimasto sul PC (MG88).** Con «CV v2» ferma o senza validazioni in
   corso, nel terminale (0 $):

   ```powershell
   $d = Join-Path $env:TEMP "cycle-validation\knowledge\ej200"; "file EJ200 rimasti: " + @(Get-ChildItem $d -Recurse -File -ErrorAction SilentlyContinue).Count
   ```

   - **Deve uscire:** `file EJ200 rimasti: 0`.
   - **Mandami:** la foto della riga.
2. **Le prove dal frontend** (sezione 4, dalla prova 1 alla 7; la 7 è EJ200). Se vedi un
   Warning «Il manuale non tratta questa operazione, ma la descrizione ha un divieto o un
   limite» è MG99: va bene. Più OK verdi con «Da guardare a mano: …» (per esempio su c5ff3cd6
   030) è MG102: va bene.
   - **Deve uscire:** quello che dice ogni prova della sezione 4.
   - **Mandami:** le foto dell'intestazione dei risultati (per EJ200 solo l'intestazione con i
     conteggi, niente operazioni) e i tempi delle prove 2 e 7 a parole. I log del terminale non
     bastano: dicono solo che la v2 ha risposto.

Con i risultati sistemiamo i cancelli di `V1_CONTRO_V2.md` e si va in QA.

**⬜ Passo 5 · Grande ingestion e QA** (per ultima)

1. Ingestion di tutti i documenti civili, con le 2 schede LEAP di M5.
   Dalla classifica del 1-12 (`runs\manuali-da-ingestionare.txt`, sul PC): M4, M5 e M6 mancano
   e i loro PDF non sono sul PC, vanno presi; a M3 manca il capitolo di 1 task; i 3 task di M1
   sono nel testo ma non come titolo (correzione dell'indice, MEMORIA sezione 10).
2. Sezione [5](#5-dopo-una-nuova-ingestion): blocchi A e B, archiviare (3.3), cicli veri (3.1)
   e una prova della base sul grande (3.2, 0,25 $).
   - **Mandami:** riga finale e riepilogo.
3. Dimmi il puntatore della conoscenza scelta; poi Salvare (2.2) e QA (sezione 7).

**Quando hai tempo:** dimmi se la guida agli unit test la vuoi in Markdown o in Word; il prompt
della guida allo studio dell'ingestion e dell'indice (6.1); la pulizia del codice di ingestion e
indice (6.2, prima della grande ingestion: Copilot su Agent solo lì).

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

## 6. Ingestion e indice: guida e pulizia

### 6.1 Prompt per Copilot: la guida allo studio dell'ingestion e dell'indice

**A cosa serve:** hai già la guida allo studio della Cycle Validation (`GUIDA_STUDIO.pdf`, fatta
da Claude). Questa è la **seconda guida**, con lo stesso stile, per l'altra metà del sistema:
**l'ingestion** (il progetto knowledge-index), **l'indice** (la conoscenza pubblicata su S3 che
la v2 legge) e tutto quello che c'è dietro (SageMaker, S3, permessi, pubblicazione). La scrive
Copilot, che vede il codice sul PC. **Resta solo sul tuo PC**: per questo può avere i valori
veri (nomi di cartelle, bucket, codici dei manuali).

**Dove si salva:** in un file `GUIDA_STUDIO_INGESTION.md` **fuori da tutte le cartelle git**
(per esempio in Documenti). Mai nel repository personale (è pubblico) e **non mandarla a
Claude**: ha i valori veri. A Claude manda solo l'**appendice per Claude** (la chiede il prompt,
senza valori veri).

**Come leggerla:** in VS Code apri il file e premi `Ctrl+Shift+V` (anteprima). Per il PDF:
nell'anteprima, tasto destro → «Open in browser» se c'è, poi in Chrome `Ctrl+P` → «Salva come
PDF»; altrimenti leggila nell'anteprima.

**Quando:** quando hai tempo (non costa niente, ma è lungo). Copilot **in modalità Ask**: non
deve modificare niente. Apri in VS Code una cartella che contenga l'ingestion (e, se c'è,
`app_cycle_validation_v2`).

```text
Sei un insegnante tecnico. Lavori in sola lettura: NON modificare, creare o cancellare file, NON
lanciare comandi che scrivono qualcosa. Non leggere la cartella data/ (è esclusa) e non
aggirare l'esclusione. Non leggere il contenuto dei documenti EJ200: solo il codice.

OBIETTIVO
Scrivi una GUIDA ALLO STUDIO completa dell'INGESTION e dell'INDICE, per una persona che non sa
niente del progetto. L'ingestion è il progetto knowledge-index (o la cartella del workspace che
lo contiene): prende i documenti (manuali, TM, schede di processo, RDR, RN, EF, documenti
EJ200) e pubblica su S3 l'indice, cioè la conoscenza che Cycle Validation v2 legge per
controllare i cicli. Alla fine chi studia deve saper spiegare e far funzionare da solo
l'ingestion: cosa fa ogni passo, perché, dove sta nel codice, come si lancia, come si
controlla, cosa fare quando qualcosa va storto. La validazione dei cicli NON va spiegata (ha
già la sua guida): basta un capitolo su cosa la v2 si aspetta dall'indice.
La guida è solo per uso personale, sul PC: puoi usare i valori veri (nomi di cartelle S3,
bucket, prefissi, nomi dei file, codici di manuali e di documenti, nomi dei comandi). MAI
valori di password, token, chiavi o secret: al loro posto scrivi <valore del secret>.

COSA LEGGERE
1. Tutto il codice dell'ingestion: passi, comandi, file di regole (per esempio regole.json),
   configurazione, stato.yaml e le decisioni (D-...), test, notebook o script per SageMaker,
   permessi e risorse AWS che usa.
2. Se c'è app_cycle_validation_v2: docs/DOCUMENTAZIONE.md sezione 10 «La conoscenza» (come la
   v2 legge l'indice) e docs/MEMORIA.md sezione 10 «Da correggere nell'indice».

COME DEVE ESSERE FATTA (lo stesso stile della guida della Cycle Validation)
- In italiano molto semplice, frasi corte. Ogni parola tecnica si spiega la prima volta che
  compare. I capitoli seguono l'ordine in cui conviene imparare, non quello del codice; ogni
  capitolo usa solo parole già spiegate prima.
- In testa: titolo, una riga su cosa copre, la data, l'indice dei capitoli diviso in parti, poi
  il capitolo 00 «Come studiare questa guida» con una tabella «Parte · Capitoli · Alla fine
  sai…» e due percorsi: «Se hai 1 ora» (quali capitoli) e «Se hai mezza giornata».
- Ogni capitolo è numerato (01, 02, …) e comincia con «Cosa imparerai: …» in una riga. Poi
  paragrafi brevi con titoletti, tabelle dove servono, esempi concreti presi dal codice e dai
  file veri. Finisce con un «Riassunto» di 2-3 righe e 2-3 «Domanda: … / Risposta: …» di
  verifica.
- Diagrammi a blocchi in testo (frecce ->) dove aiutano: almeno uno per il giro completo e uno
  per i passi dell'ingestion.
- Per ogni cosa del codice: il file e la funzione dove sta.

I CAPITOLI (adattali a quello che trovi nel codice, ma non togliere niente)
Parte I · Il contesto
  01 Il problema: perché serve l'ingestion, cosa sarebbe la v2 senza indice.
  02 Il quadro generale: i pezzi (S3, SageMaker o dove gira, l'ingestion, l'indice, la v2), chi
     fa cosa, il giro completo in un diagramma.
Parte II · I documenti
  03 I documenti in ingresso: da dove arrivano (cartelle S3 vere), quali tipi, come si decide il
     tipo (cartella o contenuto), civili ed EJ200, cosa si scarta e perché.
  04 Leggere un PDF: testo, tabelle, pagine, codifica dei caratteri, i problemi tipici.
Parte III · L'ingestion, passo per passo
  05 I passi nell'ordine in cui girano: per ognuno cosa fa, file e funzione, cosa riceve, cosa
     produce, regole e soglie, cosa succede se fallisce.
  06 Trovare i task (dove iniziano e finiscono), le targhe e la loro funzione, le schede di
     processo (edizione, trattamento, famiglie di motore), le recommendation DR, i riferimenti
     tra documenti, gli alias dei manuali.
  07 Le voci incerte e i controlli di qualità prima di pubblicare.
  08 EJ200: cosa cambia (catalogo, issue, testi, regione AWS, chi può vederli).
Parte IV · L'indice
  09 L'indice file per file: manifest.json, documents/*.md, tasks.json, machine_tags.json,
     process_sheets.json, dr_recommendations.json, uncertainty.json, aliases.json se c'è,
     catalog.json di EJ200, current.json. Ogni campo, il tipo, da dove viene il valore, un
     esempio vero.
  10 Le versioni: come si pubblica una versione nuova, come si torna a una vecchia, quando la
     pubblicazione si ferma (per esempio se i documenti scendono troppo).
  11 Cosa la v2 si aspetta dall'indice (dalla sezione 10 di DOCUMENTAZIONE.md) e dove oggi
     l'ingestion non lo dà.
Parte V · Usarla
  12 Come si lancia: dove, i comandi con le opzioni, variabili d'ambiente, permessi, quanto
     costa, quanto dura.
  13 Le operazioni di tutti i giorni: aggiungere un manuale, ripubblicare un documento solo,
     controllare l'indice a mano prima di pubblicarlo, rifare tutto da zero.
  14 Se qualcosa va storto: errori tipici, cosa vogliono dire, cosa fare.
Parte VI · Dietro le quinte
  15 Le decisioni prese (stato.yaml, D-...): le più importanti, con il perché.
  16 Cose implicite o nascoste: valori scritti nel codice, ordine dei file, casi che saltano un
     passo, differenze tra civili ed EJ200 e tra QA e produzione.
  17 Limiti di oggi e problemi già visti (anche quelli della sezione 10 di MEMORIA.md): per
     ognuno, se il codice di oggi li ha già corretti.
  18 Domande aperte: quello che non si capisce dal codice e va chiesto a una persona.
  19 Glossario: tutte le parole tecniche, in ordine alfabetico, una riga ciascuna.

APPENDICE PER CLAUDE (in fondo, separata, SENZA nessun valore vero)
Un elenco corto da mandare a Claude per aggiornare la sezione 10 di DOCUMENTAZIONE.md: ogni
punto in cui quella sezione dice una cosa diversa dal codice dell'ingestion (cosa dice, cosa fa
il codice, file e funzione, il testo corretto), cosa manca, e lo stato dei problemi della
sezione 10 di MEMORIA.md. Qui mai: nomi di bucket, account, ARN, host, nomi di persone, nome
dell'azienda o del repository aziendale, codici veri di manuali (chiamali M1, M2...), numeri
DR, serial, part number, codici di ciclo, di schede o di targhe veri, niente di EJ200. Usa
segnaposto: <bucket>, M1, SN-0001.

FORMATO DELLA RISPOSTA
Markdown, dentro un unico blocco di codice, così si copia tutto insieme. È lungo: dividi in
parti («Parte 1 di N», un capitolo o due per parte) e aspetta che io scriva «continua».
L'appendice per Claude va in una parte a sé, l'ultima.
```

**Deve uscire:** la guida in più parti; tra una parte e l'altra scrivi «continua». L'ultima
parte è l'appendice per Claude.

**Mandami:** solo l'**appendice per Claude**, copiata e incollata. **Prima di mandarla
controlla** che non ci siano nomi o codici veri: se ce ne sono, cancellali. La guida intera
resta sul tuo PC.

### 6.2 Prompt per Copilot: pulizia del codice di ingestion e indice

**A cosa serve:** la stessa pulizia fatta il 1-12 sulla v2 (MG104), ma sul progetto
knowledge-index: l'**ingestion** (dai documenti al testo e ai dati) e l'**indice** (il codice che
costruisce, controlla e pubblica `tasks.json`, `machine_tags.json`, `current.json`…). Resta solo
la pipeline che serve, pulita, commentata e funzionante; l'indice prodotto deve restare uguale.

**Prima di iniziare:**

1. Qui Copilot deve **modificare file**: per questo lavoro, e solo nella cartella del progetto
   knowledge-index, mettilo su **Agent** con **«Allow all» spento** (ogni comando lo approvi
   tu). Finito il lavoro, di nuovo **Ask**.
2. Copilot lavora su un ramo nuovo (`pulizia-ingestion`) e **non fa mai push**: il risultato lo
   guardi tu prima di unirlo.
3. Va a fasi e **si ferma dopo ognuna**: scrivi «vai» solo dopo aver letto cosa propone.

```text
Lavori nel progetto knowledge-index aperto in VS Code: l'INGESTION (dai documenti al testo e
ai dati) e l'INDICE (il codice che costruisce, controlla e pubblica la conoscenza che Cycle
Validation v2 legge). Obiettivo: una pulizia completa del codice, come una code review
estrema. Deve restare solo quello che serve davvero alla pipeline di oggi, pulito, ordinato,
commentato e funzionante. Il comportamento NON deve cambiare: stessi documenti in ingresso →
stesso indice in uscita.

REGOLE (sempre)
- Lavora solo su un ramo nuovo `pulizia-ingestion`. Mai push, mai merge, mai `--force`.
- Non leggere la cartella data/ (è esclusa) e non leggere il contenuto dei documenti EJ200.
- Mai scrivere su S3, mai pubblicare una versione, mai cambiare current.json, mai toccare
  `raw/` o il campione QA. Le prove solo in locale, su una cartella di output temporanea.
- Non cambiare le regole decise in stato.yaml (le decisioni D-...) né il formato dei file
  dell'indice (manifest.json, documents/*.md, tasks.json, machine_tags.json,
  process_sheets.json, dr_recommendations.json, uncertainty.json, aliases.json, catalog.json,
  current.json): la v2 li legge così.
- Niente password, token o secret nei file o nella chat.
- Ogni comando che lanci lo devo approvare io: spiegalo in una riga prima.
- Alla fine di ogni fase FERMATI e aspetta che io scriva «vai».

FASE 1 · Inventario (non modificare niente)
1. Elenca le cartelle e i file con una riga ciascuno: a cosa servono, se sono ingestion o
   indice.
2. Trova i punti di ingresso (comandi, notebook o script per SageMaker) e disegna i passi in
   ordine, dall'arrivo dei documenti alla pubblicazione dell'indice (diagramma con ->).
3. Elenca le cose che sembrano in più, ognuna con la prova del perché:
   - codice mai chiamato (funzioni, classi, file, comandi);
   - opzioni o impostazioni sempre uguali (sempre accese o sempre spente) e i rami di codice
     che non partono mai;
   - esperimenti finiti, prove vecchie, script usati una volta sola, copie di file, codice
     commentato;
   - duplicati (la stessa cosa fatta in due posti, per esempio tra ingestion e indice);
   - dipendenze in pyproject/requirements non usate;
   - test che provano cose che non esistono più.
4. Elenca i problemi di una code review: bug possibili, errori ignorati in silenzio, nomi poco
   chiari, file troppo lunghi, parti difficili da capire.
5. Elenca a parte, senza correggerli, i difetti dell'indice che cambiano i dati (titoli dei
   task «72-00-01 REPAIR 001», funzioni delle targhe con caratteri rovinati, voci RDR «OTHER»,
   alias dei manuali): quelli si correggono dopo, con la grande ingestion, non in questa
   pulizia.
6. Dimmi come si lanciano i test e come lanciare la pipeline in locale su un campione piccolo
   SENZA pubblicare. Lancia i test e dimmi quanti passano.
7. Proponi il piano della pulizia, in passi piccoli, ognuno con: cosa togli o sposti, perché,
   rischio (basso/medio/alto). Poi FERMATI.

FASE 2 · Il riferimento (prima di toccare il codice)
Lancia la pipeline in locale sul campione piccolo e salva l'indice prodotto in una cartella
fuori dal repository (`riferimento-prima`). Servirà a confrontare. FERMATI.

FASE 3 · La pulizia, un passo alla volta
Per ogni passo del piano approvato:
- fai la modifica;
- le impostazioni sempre accese diventano codice fisso; quelle mai usate si tolgono. Se un
  file di configurazione vecchio può ancora avere una chiave tolta, ignorala con un avviso nel
  log invece di fermare l'avvio;
- i file troppo lunghi si dividono per argomento; ingestion e indice in cartelle separate se
  oggi sono mescolati;
- lancia i test: devono passare tutti;
- un commit per passo, con un messaggio che dice cosa e perché.
Se un test fallisce o non sei sicuro che una cosa sia inutile: NON toglierla, chiedimelo.

FASE 4 · Commenti e ordine
- In cima a ogni file: una riga che dice cosa fa.
- Ogni cartella ha un file (README.md o __init__.py) che elenca i suoi file con una riga
  ciascuno, così basta aprire le cartelle per capire tutto.
- Ogni funzione e classe pubblica ha una docstring breve: cosa fa, cosa riceve, cosa
  restituisce. Commenti solo dove il codice non si spiega da solo, in italiano semplice.
- Niente date né storia nei commenti (quella sta in git).
- Lancia i test e un controllo di stile se il progetto lo ha (ruff, flake8, mypy...).

FASE 5 · Verifica e riepilogo
1. Rilancia la pipeline sullo stesso campione in `riferimento-dopo` e confronta file per file
   con `riferimento-prima`: devono essere uguali (se cambia solo un orario o un id, dimmelo).
   Se c'è una differenza vera, fermati e spiegamela.
2. Riepilogo finale: righe e file prima e dopo, cosa è stato tolto, spostato, unito, i problemi
   della code review (corretti o lasciati, con il perché), i difetti dell'indice del punto 1.5,
   i test, il confronto.
3. Aggiorna il README del progetto con la struttura nuova e come si lancia.
NON fare push: il ramo lo controllo io.
```

- **Deve uscire:** dopo la fase 1 l'inventario e il piano, poi Copilot si ferma; alla fine il
  riepilogo con il confronto «prima/dopo uguale».
- **Mandami:** i titoli dei passi del piano (senza valori veri), prima di scrivere «vai»; alla
  fine la riga del confronto e il riepilogo (righe e file prima e dopo). Non mandare nomi di
  bucket, percorsi veri o codici dei manuali.

---

## 7. QA (più avanti)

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
