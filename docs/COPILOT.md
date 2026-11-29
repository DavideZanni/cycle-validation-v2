# Lavorare sul PC aziendale

Cosa fare sul PC aziendale, un passo alla volta, con i comandi pronti da copiare. Solo quello
che serve ancora: la storia è in `MEMORIA.md`, come funziona il programma in
`DOCUMENTAZIONE.md`.

👉 **Cosa fare adesso: [sezione 1](#1-cosa-fare-adesso).**

| Chi | Cosa fa |
|---|---|
| **Tu** | lanci i blocchi sul PC e mandi a Claude la foto dello schermo |
| **Claude** | scrive tutto il codice, legge le foto, dice il passo dopo |
| **Copilot** | sempre in modalità **Ask**: legge i file e lancia i comandi di prova, **non cambia mai il codice** |

| Sezione | Cosa c'è |
|---|---|
| **0. Prima di iniziare** | parole, come si lancia un blocco, regole, cosa fare se va storto |
| **1. Cosa fare adesso** | le tappe e i passi |
| **2. Aggiornare e salvare** | 2.1 Aggiornare il codice · 2.2 Salvare nel repository aziendale |
| **3. Prove sui cicli civili** | 3.1 Scegliere i cicli veri · 3.2 Una prova a mano · 3.3 Togliere e archiviare le prove |
| **4. Prove dal frontend** | la v2 dalla pagina web |
| **5. Dopo una nuova ingestion** | fotografia della conoscenza, lista dei manuali |
| **6. Le persone** | messaggio per il collega del frontend, prompt per la documentazione completa |
| **7. QA** | la pubblicazione nell'ambiente di prova |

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

La riga `$env:UV_PYTHON = "3.14"` all'inizio dei blocchi serve: non toglierla.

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
| ✅ | 4 · EJ200 sul PC (passo 4q) | 29-11: gira su 3 stampe su 3, 0 errati; da misurare quando ci sono gli errori e le fonti |
| 👉 | 4b · Prove a mano dal frontend (sezione 4), altre prove EJ200 con `prova-ej200` | 30-11 mattina |
| ⬜ | 5 · Grande ingestion, prova di controllo, QA | dopo |
| ⬜ | 6 · Produzione (`develop` → `main`) | quando i cancelli di `V1_CONTRO_V2.md` sono ✅ |

---

**👉 Domani mattina (30-11)**

1. **Aggiornare** (2.1).
2. **Prove dal frontend in locale, MOS e DR** (sezione 4, in ordine). EJ200 dal frontend in
   locale **no**: la v2 scaricherebbe i testi EJ200 sul PC.
3. **EJ200: la prova vera con le copie cieche (MG92)**, pochi centesimi. Valida le stampe
   come il 29-11; poi il programma mette da solo un errore (un numero, un «non», massimo ↔
   minimo) sulle operazioni uscite CORRETTO e conta quanti ne trova la v2. Le copie restano in
   memoria; a schermo solo conteggi. Se hai altre stampe finte, mettile nella stessa cartella.

```powershell
$env:UV_PYTHON = "3.14"
[Console]::OutputEncoding = [Text.Encoding]::UTF8; $env:PYTHONIOENCODING = "utf-8"
cls
uv run cycle-validation prova-ej200 "C:\stampe-ej200" --config data/settings.yaml --bucket (Get-Content data/bucket.txt) --conoscenza-ej200 "Manufacturing AI/ingestion-v2-test-qa-output/knowledge/ej200/current.json" --regione eu-south-1 --copie-cieche 20 --seme 1
```

   - **Deve uscire:** le righe delle stampe come il 29-11, poi `Copie cieche (seme 1): … su
     20 chieste, da … operazioni con la descrizione CORRETTO`, una riga per tipo
     (`numero_manuale`, `negazione`, `limite_invertito`) e `Totale: trovati … su …`. In fondo
     `Cartella temporanea dei manuali cancellata.`
   - **Mandami:** la foto dello schermo dalla riga `Conoscenza EJ200` alla fine.
   - Con l'elenco degli errori messi apposta nelle stampe Claude prepara anche `--attesi`.

**✅ Passo 4q · EJ200: i manuali, l'ingestion, la prova** (fatto il 29-11)

Fatto: ricerca in `raw` e copia nel campione QA (28-11: 2 fonti trovate su 6, copiati 3 file
RDR, campione RDR 23 · RN 20 · RI 6); decisione D-140 in `stato.yaml` (29-11). Mancano su S3:
l'EF citato da due stampe, una RN, e per fbd143b3 la **issue citata** dell'RDR (ci sono solo
2 file di altre issue).

1. **Aggiornare** (2.1).
   - **Deve uscire:** in fondo `... passed` e nessun `failed`.
   - **Mandami:** la foto dell'ultima riga.
2. **Ricerca in tutta `Manufacturing AI/`**: fatta il 29-11 (19:58). I file utili sono **già
   tutti nel campione QA**: per 6e57f7ae l'RDR con la issue giusta, per fbd143b3 le 2 issue
   che ci sono. La issue citata da fbd143b3 **non c'è da nessuna parte** (oltre a `raw` e al
   campione, solo una cartella `exports` con le stesse 2 issue); EF, RN e «EJ-Z999» nemmeno.
   Niente da copiare.
3. **Ingestion militare QA da SageMaker**: fatta il 29-11 (20:25). Giro completo, versione
   nuova pubblicata (non `drop_blocked`): 49 file letti, 45 uguali a prima, le 3 RDR nuove
   lette, 1 duplicato; nell'indice **47 documenti** (prima 44); 0,03 $.
4. **La diagnosi**: fatta il 29-11 (20:31). Conoscenza nuova letta (46 pubblicazioni, 47
   issue); le 3 stampe si leggono tutte (13, 10 e 26 operazioni). Trovata solo l'RDR di
   6e57f7ae. fbd143b3: l'RDR c'è, ma solo in altre issue. 48474272: EF e RN **simili** a voci
   del catalogo (un carattere diverso): errore messo apposta o codice diverso? Da chiedere.
5. **La prova vera**: fatta il 29-11 (20:36). 3 stampe validate su 3: 11 corretti, **0
   errati**, 2 da guardare, 24 non controllabili; 0,025 $. 48474272 non controllata (mancano
   tutte e 3 le sue fonti).

**Da chiedere a chi ti ha dato le stampe:** l'EF che manca (6e57f7ae e 48474272), per
48474272 se l'EF e la RN hanno un carattere sbagliato apposta (sono «simili» a voci del
catalogo), dove si trovano i codici `SP.ORIG.` (nell'RDR non ci sono), e gli errori messi
apposta nelle 3 stampe. Gli errori
scrivimeli a parole (impronta, numero di operazione, che cosa è cambiato, senza codici): ne
faccio `eval/errori-ej200.yaml` e la prova dice anche trovati, mancati e falsi OK.

---

**⬜ Passo 5 · Grande ingestion e QA**

1. Ingestion di tutti i documenti civili, con le 2 schede LEAP di M5.
2. Sezione [5](#5-dopo-una-nuova-ingestion): blocchi A e B, archiviare (3.3), cicli veri (3.1)
   e una prova della base sul grande (3.2, 0,25 $).
   - **Mandami:** riga finale e riepilogo.
3. Dimmi il puntatore della conoscenza scelta; poi Salvare (2.2) e QA (sezione 7).

**Quando hai tempo:** dimmi se la guida agli unit test la vuoi in Markdown o in Word; manda il
messaggio al collega del frontend (6.1); il prompt della documentazione completa (6.2).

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
$env:UV_PYTHON = "3.14"
$tmp = Join-Path $env:TEMP "cv2-aggiornamento"; Remove-Item -Recurse -Force $tmp -ErrorAction SilentlyContinue
git clone --quiet --depth 1 https://github.com/DavideZanni/cycle-validation-v2.git $tmp
$qui = (Get-Location).ProviderPath; $mirror = "src", "tests", "prompts", "eval\casi\sintetici", "eval\varianti", "examples"
$ok = (Test-Path "$tmp\src\cycle_validation\cli.py") -and ((Split-Path -Leaf $qui) -eq "app_cycle_validation_v2"); if (-not $ok) { "FERMO: download non riuscito o terminale non nella cartella app_cycle_validation_v2. Niente cambiato." }
if ($ok) { $tolti = @(foreach ($d in $mirror) { if (Test-Path $d) { Get-ChildItem $d -Recurse -File | Where-Object { $_.FullName -notmatch '\\__pycache__\\' -and -not (Test-Path -LiteralPath (Join-Path $tmp $_.FullName.Substring($qui.Length + 1))) } } }) + @(Get-ChildItem docs -File -Filter *.md | Where-Object { -not (Test-Path -LiteralPath "$tmp\docs\$($_.Name)") }); $tolti | ForEach-Object { "tolto: " + $_.FullName.Substring($qui.Length + 1); Remove-Item -LiteralPath $_.FullName -Force } }
if ($ok) { foreach ($d in $mirror) { robocopy "$tmp\$d" $d /MIR /XD __pycache__ /NFL /NDL /NJH /NJS /NP | Out-Null }; foreach ($d in "docs", "config", "eval\modelli") { robocopy "$tmp\$d" $d /E /NFL /NDL /NJH /NJS /NP | Out-Null } }
if ($ok) { Copy-Item "$tmp\pyproject.toml", "$tmp\uv.lock", "$tmp\README.md", "$tmp\.gitignore" . -Force; Copy-Item "$tmp\eval\errori-noti.yaml", "$tmp\eval\campagna.yaml" eval -Force }
if ($ok) { Get-ChildItem src, tests -Recurse -Directory -Filter __pycache__ | Remove-Item -Recurse -Force; Remove-Item -Recurse -Force .pytest_cache, .mypy_cache, .ruff_cache -ErrorAction SilentlyContinue }
Remove-Item -Recurse -Force $tmp -ErrorAction SilentlyContinue
uv run pytest -q
```

- **Deve uscire:** forse qualche `tolto: ...`; poi puntini e, in fondo, `... passed` (qualche
  `skipped` va bene) e **nessun** `failed`. Con `FERMO` niente è cambiato: controlla la cartella
  del terminale (0.2) e rilancia.
- **Mandami:** la foto dell'ultima riga (e delle righe `tolto:`). Se c'è `failed`: la foto
  dell'elenco `FAILED`.

### 2.2 Salvare nel repository aziendale

**Quando:** dopo un Aggiornare andato bene, quando Claude lo dice. **Costa:** niente. Salva la v2
sul ramo `feature/cycle-validation-v2`; `develop` e `main` non cambiano. I dati aziendali restano
fuori (git li ignora). Due blocchi: commit, poi push.

**Blocco 1: commit**

```powershell
git add src tests docs examples eval/errori-noti.yaml eval/campagna.yaml eval/casi/sintetici eval/varianti eval/modelli config prompts pyproject.toml uv.lock README.md .gitignore Dockerfile ../buildspec.yml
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
$fuori = git show --name-only --format= HEAD | Where-Object { $_ -and $_ -notmatch '^app_cycle_validation_v2/(src|tests|docs|examples|eval/casi/sintetici|eval/varianti|eval/modelli|config|prompts|vendor)/|^app_cycle_validation_v2/(pyproject\.toml|uv\.lock|README\.md|\.gitignore|Dockerfile|eval/errori-noti\.yaml|eval/campagna\.yaml)$|^buildspec\.yml$' }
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

Servono dopo la grande ingestion (passo 5). Le campagne di prova sono finite il 28-11: come
funzionano è in `DOCUMENTAZIONE.md`.

### 3.1 Scegliere i cicli veri

**Cosa fa:** sceglie i cicli del grande (i cicli noti e tutti i cicli veri civili con almeno l'80%
delle operazioni confrontabili). **Quando:** fatto il 24-11; di nuovo dopo una nuova ingestion.
**Costa:** niente. I percorsi restano in `runs\prove-grande\cicli.txt`; a schermo solo impronte.

```powershell
$env:UV_PYTHON = "3.14"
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
$env:UV_PYTHON = "3.14"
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
$env:UV_PYTHON = "3.14"; uv run cycle-validation eval riepilogo --cartella runs/prove-piccolo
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
N/A (dal PC il database delle macchine non si raggiunge; prima del 27-11 uscivano WARNING): è
normale.

Le prove, in ordine:

1. **I tre cicli «con errori»** (MOS): gli ERRATO devono essere quelli delle prove.
2. **Il ciclo MOS più lungo:** tempo fino al risultato sotto i **10 minuti**.
3. **Un DR con serial number e condition**, poi lo stesso **senza** (se Confirm non si accende,
   salta).
4. **File sbagliato:** un DR scegliendo MOS → deve uscire «Modulo sbagliato».
5. **Storico:** riapri una chat, rinominala, cancellala.
6. **Download** del CSV dei risultati.

**Mandami:** la foto dell'intestazione dei risultati di ogni prova e il tempo della prova 2 a
parole. Se qualcosa non va: foto del frontend e del log di CV v2.

---

## 5. Dopo una nuova ingestion

**Quando:** dopo aver caricato manuali nuovi nella conoscenza civile. **In ordine:** blocco A
(fotografia), blocco B (lista dei manuali), archiviare le prove (3.3), cicli veri (3.1), una
prova della base sul grande (3.2).

**A. Fotografia della conoscenza** (scarica e controlla la conoscenza civile di prova)

```powershell
$env:UV_PYTHON = "3.14"
$foto = "eval/casi/aziendali/conoscenza/foto-" + (Get-Date -Format "yyyyMMdd-HHmm")
uv run cycle-validation eval fotografia --bucket (Get-Content data/bucket.txt) --prefisso "Manufacturing AI/ingestion-v2-test-qa-output/knowledge/civil/" --out $foto --regione eu-south-1
$kb = "$foto/Manufacturing AI/ingestion-v2-test-qa-output/knowledge/civil/"; "versione pubblicata: " + (Get-Content ($kb + "current.json") | ConvertFrom-Json).path; uv run cycle-validation kb-check ($kb + (Get-Content ($kb + "current.json") | ConvertFrom-Json).path)
```

- **Deve uscire:** `Fotografia in ...`, una `versione pubblicata` **diversa** da
  `v/20261123T142517Z/` e i conteggi di `kb-check` senza righe `Errore:`.

**B. La lista dei manuali** (gratis; a schermo i manuali si chiamano M1, M2...; i codici veri
restano in `runs\manuali-da-ingestionare.txt`)

```powershell
$env:UV_PYTHON = "3.14"
[Console]::OutputEncoding = [Text.Encoding]::UTF8; $env:PYTHONIOENCODING = "utf-8"
$foto = (Get-ChildItem eval/casi/aziendali/conoscenza -Directory -Filter "foto-*" | Sort-Object Name | Select-Object -Last 1).FullName
$kb = "$foto/Manufacturing AI/ingestion-v2-test-qa-output/knowledge/civil/"; $v = $kb + (Get-Content ($kb + "current.json") | ConvertFrom-Json).path; "conoscenza: " + (Split-Path -Leaf $foto) + " · " + (Get-Content ($kb + "current.json") | ConvertFrom-Json).path
uv run cycle-validation manuali (Resolve-Path "..\..").Path --conoscenza $v --errori 298bc28e=005,035 --errori c5ff3cd6=030,040 --errori f355dc3c=010,030,040,050 --errori 5ff17062=010,030,040,050 --errori 895167b9=010,030,050,060 --errori 22f586bb=010,030,050,060 --errori 38960731=050 --errori 8d3c673c=140 --errori e9b74c84=025
```

- **Deve uscire:** `Manuali citati: N; da ingestionare (mancano): M; già dentro ma con task che
  mancano: K.` e una riga per manuale (`M1: ...`). Il 26-11: M1 con 3 task mancanti, l'SPM con
  1, M4 e M5 mancano: con i file nuovi devono scendere.
- **Mandami:** la foto dello **schermo**. Il file `runs\manuali-da-ingestionare.txt` ha i codici
  veri e i percorsi: serve a te per l'ingestion, **non fotografarlo**.

---

## 6. Le persone

### 6.1 Messaggio per il collega del frontend

Da mandare se non l'hai già fatto, così com'è:

```text
Ciao! Per la v2 di Cycle Validation il serial number e le DR condition diventano facoltativi
(il serial number, se manca, si prende dalla stampa del ciclo).

In CycleValidationPage.tsx il pulsante Confirm resta spento se uno dei due campi è vuoto: si
può lasciarlo attivo anche con i campi vuoti? Le due caselle possono restare, con la scritta
"facoltativo".

Il backend v2 accetta dr_serial_number e dr_condition vuoti (stringa vuota, null o lista
vuota) sia in POST /cycle_validation/conversation sia nel form di
POST /cycle_validation/upload. Tutto il resto resta uguale: stessi indirizzi, stessi campi,
stessa risposta.
```

**Scrivi a Claude** la risposta del collega, a parole.

### 6.2 Prompt per Copilot: la documentazione completa

**A cosa serve:** Copilot vede sul PC quello che Claude non vede: il codice dell'ingestion,
la v1, il frontend, il buildspec, le cartelle su S3 (solo i nomi). Con questo prompt confronta
`docs/DOCUMENTAZIONE.md` con tutto quello che c'è e scrive cosa manca, cosa è sbagliato e
com'è fatta l'ingestion. Claude poi lo mette in `DOCUMENTAZIONE.md` e nella guida allo studio,
così una persona nuova (o un'altra IA) impara tutto da zero leggendo solo quello.

**Quando:** quando hai tempo (non costa niente, ma è lungo).
Copilot **in modalità Ask**: non deve modificare niente.

```text
Sei un revisore tecnico. Lavori in sola lettura: NON modificare, creare o cancellare file, NON
lanciare comandi che scrivono qualcosa. Non leggere la cartella data/ (è esclusa) e non
aggirare l'esclusione.

OBIETTIVO
Il file app_cycle_validation_v2/docs/DOCUMENTAZIONE.md deve permettere a una persona nuova, o
a un'altra intelligenza artificiale, di capire DA ZERO tutto il sistema Cycle Validation v2:
l'ingestion (come nasce la conoscenza dai documenti) e la validazione dei cicli (come la v2
controlla una stampa). Deve essere completo, corretto e senza parti nascoste: anche le regole
implicite nel codice, i valori predefiniti, i casi limite, cosa succede quando qualcosa non va.

COSA LEGGERE
1. docs/DOCUMENTAZIONE.md, tutto, poi docs/MEMORIA.md per la storia.
2. Il codice della v2: app_cycle_validation_v2/src, config, prompts, tests, Dockerfile.
3. Il codice dell'ingestion che pubblica la conoscenza su S3 (knowledge-index o la cartella
   che nel workspace la contiene): tutti i passi, i file di regole (per esempio regole.json),
   i comandi, i formati di uscita.
4. La v1 (app_cycle_validation) e il frontend (la pagina Cycle Validation): solo quello che
   serve a capire come la v2 li sostituisce o li usa.
5. buildspec.yml e i file di pubblicazione: come si passa da develop (QA) a main
   (produzione).

COSA SCRIVERE (in italiano molto semplice, frasi corte, termini tecnici spiegati la prima volta)
Parte A - Errori: ogni punto di DOCUMENTAZIONE.md che il codice smentisce. Per ognuno: sezione,
  cosa dice il documento, cosa fa davvero il codice (file e funzione), il testo corretto.
Parte B - Cosa manca: ogni cosa che il codice fa e il documento non dice (regole, soglie,
  valori predefiniti, rami d'errore, tentativi, tempi massimi, cache, permessi, variabili
  d'ambiente, formati). Per ognuna: in quale sezione va e il testo da aggiungere.
Parte C - L'ingestion, dall'inizio alla fine: da dove arrivano i documenti (cartelle S3 solo
  come forma, per esempio <bucket>/.../landing_area/), quali tipi di documento, come si
  leggono i PDF, come si trovano task, targhe, schede, recommendation DR, come si scrive
  ogni file pubblicato (manifest.json, tasks.json, machine_tags.json, process_sheets.json,
  dr_recommendations.json, uncertainty.json, catalog.json di EJ200, current.json), come si
  lancia, quanto costa, quanto dura, cosa fa se un file non si legge, come si aggiunge un
  manuale, come si ripubblica, i limiti noti. Con un diagramma a blocchi in testo (frecce ->).
Parte D - Il giro completo: dall'utente che carica un PDF nel frontend fino al risultato a
  schermo, passando per il servizio, la conoscenza, Redshift, Bedrock. Con un diagramma in
  testo. Dove sta ogni pezzo in AWS (solo il tipo di risorsa e la regione, mai nomi veri).
Parte E - Cose implicite o nascoste: comportamenti che una persona non si aspetta (valori
  scritti nel codice, condizioni che saltano un controllo, differenze tra QA e produzione,
  differenze tra v1 e v2, cose che dipendono dall'ordine dei file).
Parte F - Domande aperte: quello che non riesci a capire dal codice e va chiesto a una persona.

REGOLE SUI DATI (obbligatorie: il testo finisce in un repository pubblico)
Mai scrivere: nomi di bucket, account AWS, ARN, host, nomi o valori di secret, nomi utente,
matricole, nomi di persone, nome dell'azienda o del repository aziendale, codici veri di
manuali (chiamali M1, M2...), numeri DR, serial number, part number, codici di ciclo, contenuti
o codici EJ200. Al loro posto usa segnaposto: <bucket>, <secret di ambiente>, M1, SN-0001.
Gli esempi di file con valori inventati, la forma deve essere quella vera.

FORMATO DELLA RISPOSTA
Markdown, dentro un unico blocco di codice, così si copia tutto insieme. Se è troppo lungo,
dividi in parti («Parte 1 di N») e aspetta che io scriva «continua».
```

**Mandami:** il testo della risposta (copiato e incollato, non in foto: è lungo). **Prima di
mandarlo, controlla** che non ci siano nomi veri (bucket, persone, codici): se ce ne sono,
cancellali. Claude aggiorna `DOCUMENTAZIONE.md` e la guida allo studio.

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
$env:UV_PYTHON = "3.14"
uv run cycle-validation qa --torna-alla-v1
```

3. **Cicli militari** (solo dopo una prova QA riuscita), poi Salvare (2.2) e pull request:

```powershell
$env:UV_PYTHON = "3.14"
uv run cycle-validation qa --conoscenza-civile "Manufacturing AI/ingestion-v2-test-qa-output/knowledge/civil/current.json" --ej200 --conoscenza-ej200 "Manufacturing AI/ingestion-v2-test-qa-output/knowledge/ej200/current.json"
```

La conoscenza: nei blocchi c'è quella di prova; quando scegli la tua (passo 5 della sezione 1)
Claude cambia il puntatore qui. Se Claude dice che il comando `qa` è cambiato: rilancia lo
stesso comando (senza `--ej200` finché i cicli militari sono spenti), poi Salvare.
