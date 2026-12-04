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
civili · 4 prove dal frontend · 5 dopo una nuova ingestion · 6 QA.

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
  `runs\manuali-da-ingestionare.txt`, `data\pc.env`.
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

**Dove siamo**

| | Tappa | Stato |
|---|---|---|
| ✅ | Preparare, provare e migliorare la v2 (anche EJ200 sul PC) | entro il 29-11 |
| ✅ | v2 più veloce (−18%), ordinata come gli altri servizi | 2-12 e 3-12 |
| ✅ | Macchine attive lette dal PC (3269), nessun testo EJ200 rimasto, tempi come il 2-12 | 3-12 |
| 👉 | Prove dal frontend, QA | **adesso** |
| ⬜ | EJ200: più copie cieche (MG42) | dopo le prove dal frontend |
| ⬜ | Grande ingestion | dopo |
| ⬜ | Produzione | quando `V1_CONTRO_V2.md` è tutto ✅ |

**Piano per il responsabile (4-11 dicembre)**

- **Venerdì 4:** chiudo il codice, con lo stesso standard degli altri servizi aziendali.
- **Lunedì 7:** porto le due pipeline in QA e faccio le prime prove dal frontend.
- **Martedì 8:** festa.
- **Mercoledì 9:** verifico in QA su cicli MOS e DR veri, confrontando i risultati con la v1.
- **Giovedì 10:** margine per verifiche e punti rimasti aperti.
- **Venerdì 11:** integrazione finale e preparazione al rilascio.

**Una regola:** se Claude dice di aver cambiato il codice, prima fai **Aggiornare** (2.1).

### 👉 I passi, in ordine

Ogni passo ha: **Cosa fa**, il blocco da lanciare, **Deve uscire** (cosa devi vedere) e
**Mandami** (la foto da mandare a Claude).

---

#### Passo A · Analisi a mano del ciclo «errori da kaizen» (adesso)

**Cosa fa:** trovi tu, a mano, gli errori veri del ciclo. Così sappiamo se v1 e v2 hanno
ragione. **Costa:** 0 $ (niente modello).

**A1. Prepara il foglio.** Fai prima **Aggiornare** (2.1). Poi lancia questo blocco: cerca il
PDF, prende la conoscenza e scrive il foglio `runs/analisi/kaizen.md`, poi lo apre in VS Code.

```powershell
[Console]::OutputEncoding = [Text.Encoding]::UTF8; $env:PYTHONIOENCODING = "utf-8"
$foto = (Get-ChildItem eval/casi/aziendali/conoscenza -Directory -Filter "foto-*" | Sort-Object Name | Select-Object -Last 1).FullName
$kb = "$foto/Manufacturing AI/ingestion-v2-test-qa-output/knowledge/civil/"; $v = $kb + (Get-Content ($kb + "current.json") | ConvertFrom-Json).path
$pdf = Get-ChildItem (Resolve-Path "..\..").Path, "$HOME\Downloads", "$HOME\Desktop" -Recurse -Filter "*kaizen*.pdf" -ErrorAction SilentlyContinue | Select-Object -First 1
"PDF: " + $pdf.Name; "conoscenza: " + $v
uv run cycle-validation leggi $pdf.FullName --testi $v --analisi runs/analisi/kaizen.md
code runs/analisi/kaizen.md
```

- **Deve uscire:** `PDF: errori da kaizen.pdf`, poi `12 operazioni · foglio scritto in
  runs\analisi\kaizen.md` (il numero può essere diverso), e si apre il file in VS Code.
  Se `PDF:` è vuoto, il PDF è in un'altra cartella: copialo in `Downloads` e rilancia.
- **Mandami:** la foto delle righe nel terminale (non del foglio: ha i codici veri).

**A2. Com'è fatto il foglio.** In alto, **Fonti**: i manuali citati dalla stampa, chiamati
M1, M2… Poi un pezzo per ogni operazione, con:

- **Descrizione** (italiano e inglese), **Targa**, **Task citati**, **Scheda** e **SP.ORIG**;
- **nella conoscenza: sì/no** per targa e scheda (se è «no», o il codice è sbagliato o manca
  nella conoscenza);
- **Task NON trovati** (se ci sono): quei codici non esistono nel manuale;
- **La v2:** cosa fa la v2 con quell'operazione;
- **Testi da aprire:** i pezzi di manuale giusti. **Ctrl+clic** sul testo tra `[ ]` e il
  manuale si apre alla riga giusta;
- **Errore trovato:** qui scrivi tu.

**A3. Come aprire un manuale a mano** (se il link non va, o vuoi cercare un altro codice):

1. Nel foglio, a fine riga, c'è `file <nome>.md`: è il nome del manuale.
2. Premi **Ctrl+P**, scrivi il nome del file, premi Invio: si apre il manuale.
3. Premi **Ctrl+G**, scrivi il numero della riga (quella dopo «righe»), Invio.
4. Per cercare un codice in tutti i manuali: **Ctrl+Shift+F**, scrivi il codice (per esempio
   un task o una sezione) e, sotto, in «files to include», scrivi `documents`. Clicca un
   risultato per aprirlo.

I manuali sono file di testo: `<!-- page 12 -->` vuol dire «qui comincia la pagina 12 del PDF».

**A4. Le operazioni, una alla volta.** Tieni aperti il PDF e il foglio. Per **ogni**
operazione guarda queste sei cose, poi scrivi nel foglio, alla riga «Errore trovato», `sì` e
cosa, oppure `no`.

1. **Italiano e inglese:** dicono la stessa cosa? Numeri, misure, codici, sezioni.
2. **Targa:** «nella conoscenza: sì»? Fa il lavoro giusto (la funzione)? Se l'operazione
   continua alla pagina dopo, la targa è la stessa?
3. **Task:** completo (non solo la sezione)? Della sezione giusta per lo stadio (stadio 6 =
   sezione che finisce con 31, stadio 7 = con 32)? Nessun «Task NON trovati»?
4. **Scheda:** «nella conoscenza: sì»? Il trattamento va con la descrizione? Il motore è
   quello del ciclo? Lo SP.ORIG accanto è completo?
5. **Rimandi** («identificati in op.10»): l'operazione citata esiste ed è quella che fa
   davvero la cosa (non la riga NOTE)?
6. **Contro il manuale:** apri i «Testi da aprire» e confronta misure, limiti, aree permesse e
   divieti con la descrizione.

**A5. Dove guardare meglio in questo ciclo** (cose segnalate da v1 o v2, da confermare):

| Operazione | Cosa guardare |
|---|---|
| 010 | è la riga NOTE: nessun lavoro da fare |
| 020 | è l'identificazione dei difetti: tienila a mente per 060 e 070 |
| 060 | task solo con la sezione (manca il numero)? «op.10» è giusto o doveva essere 020? |
| 070 | la targa è giusta per questo lavoro? «op.10» come nella 060 |
| 090, 130 | la v1 segnala avvisi: guarda se c'è davvero qualcosa |
| 100, 110 | la scheda: trattamento e motore giusti? lo SP.ORIG esiste? |
| 140 | italiano e inglese dicono la stessa cosa? il task con la virgola è giusto? |
| 030, 150, 160 | le sei cose di A4, come le altre |

**A6. Alla fine.**

- **Mandami:** solo una riga per operazione, con il **numero** e `errore` o `ok`. Per gli
  errori, in parole semplici, **di che tipo** (targa, scheda, task, lingue, rimando, contro il
  manuale), **senza codici**. Per esempio: `070 errore: targa` · `150 ok`.
- **Non mandare** la foto del foglio: ha i codici veri.

---

#### Passo 0 · Ciclo «errori da kaizen» e chat EJ200 (MG119, MG121–MG126)

**Cosa fa:** riprova il ciclo «errori da kaizen» con le migliorie del 4-12 (task con la
virgola MG121, task incompleto MG123, pulizia citata MG122, rimando «op.10» MG124, confronto con
la fonte se il task manca MG125, SP.ORIG accanto alla scheda MG126), poi la chat EJ200 dopo F5.
**Costa:** pochi centesimi. Fallo **dopo** il passo A (prima trovi tu gli errori, poi guardi la v2).

1. **Aggiornare** (2.1).
2. Riavvia «CV v2» e aspetta `Application startup complete`.
3. In una chat nuova (civile, «No — MOS cycle»), carica di nuovo `errori da kaizen.pdf`.
4. Premi il pulsante militare, apri una chat EJ200 nuova e carica una stampa EJ200 finta (da
   `C:\stampe-ej200`). Quando ha finito, ricarica la pagina (**F5**) e clicca la chat EJ200
   nella barra a sinistra.

- **Deve uscire:**
  - al punto 3:
    - **140:** Task Code senza «Valore non ritrovato nel PDF»; Error su italiano e inglese come
      prima;
    - **060:** Task Code «Task code incompleto: c'è solo la sezione …»; nella colonna
      Operazione un Warning «Rimando a un'altra operazione da guardare» (op.10 è la riga NOTE),
      oppure un Error del confronto con la fonte seguito da «Inoltre: …»;
    - **070:** Error sulla targa come prima; nella colonna Operazione il rimando a op.10 come
      nella 060;
    - **090 e 130:** nella colonna Operazione non più «Il manuale non basta», se la pulizia del
      manuale è nella conoscenza (se esce ancora, dimmelo);
    - **100 e 110:** Error sulla scheda come prima, forse con «Inoltre: il task scritto
      accanto alla scheda … non è nella conoscenza»;
  - al punto 4, dopo F5 la chat EJ200 è ancora nella barra e si riapre con i suoi messaggi.
- **Mandami:** la riga 140 del punto 3; la barra a sinistra e la chat riaperta del punto 4.
- **Dimmi anche:** dal passo A, se «op.10» nella 060 e nella 070 è un errore vero: se sì, il
  Warning del rimando diventa un Error (MG124).

---

#### Passo 1 · Le prove dal frontend

**Cosa fa:** provi la v2 come la userà un utente: le 7 prove della **sezione 4** (la 7 è EJ200).
**Prima:** riavvia «CV v2» (legge le impostazioni solo quando parte). **Costa:** pochi centesimi.

Un ciclo civile dura circa 14 secondi: nel terminale di «CV v2» ogni ciclo scrive
`Validazione ... finita in X s`. Queste due cose **vanno bene**, non sono errori:

- un Warning «Il manuale non tratta questa operazione, ma la descrizione ha un divieto o un
  limite»;
- un OK verde con sotto «Da guardare a mano: …» (per esempio su c5ff3cd6 030).

- **Deve uscire:** quello che dice ogni prova della sezione 4.
- **Mandami:** la foto dell'intestazione dei risultati di ogni prova (per EJ200 solo
  l'intestazione con i numeri) e la foto delle righe `Validazione ... finita in X s`.

---

#### Passo 2 · Preparare la QA

**Cosa fa:** rifà il Dockerfile aziendale e copia le impostazioni provate sul PC in
`config/settings.azienda.yaml`. I cicli militari restano spenti. **Costa:** niente. **Prima:**
Claude deve aver chiarito quale tabella delle macchine usare in QA (MG108): oggi `qa` prende
quella del codice della v1, che dal PC non risponde.

```powershell
uv run cycle-validation qa --conoscenza-civile "Manufacturing AI/ingestion-v2-test-qa-output/knowledge/civil/current.json"
```

- **Deve uscire:**
  - `buildspec: percorsi spostati sulla v2: N.` (anche 0 va bene);
  - `Dockerfile scritto (valori aziendali coperti):` con sotto le righe del Dockerfile;
  - nessun `Errore`.

  Tra le righe del Dockerfile devono esserci `requirements.txt`, `pip check`, `app_backend.py`
  e `uvicorn_worker.UvicornWorker`. Non deve esserci `pyproject.toml`.
- **Mandami:** la foto (i valori aziendali sono già nascosti).

---

#### Passo 3 · Salvare

**Cosa fa:** salva la v2 nel repository aziendale. Lancia i due blocchi della **sezione 2.2**.

- **Deve uscire:** nell'elenco anche `app_backend.py`, `requirements.txt`, `Dockerfile`,
  `config/settings.azienda.yaml` e i file di `src/cycle_validation/api/` e `api_utils/`; alla
  fine nessun `[ahead ...]`.
- **Mandami:** la foto della parte finale.

---

#### Passo 4 · QA

**Cosa fa:** porta la v2 nell'ambiente di prova dell'azienda. Segui la **sezione 6**, punto 1,
quando lo decidi tu.

---

### ⬜ Dopo: la grande ingestion

1. **Ingestion** di tutti i documenti civili, con le 2 schede LEAP di M5. Cosa manca, secondo
   l'elenco del 1-12 sul PC (`runs\manuali-da-ingestionare.txt`):
   - M4, M5 e M6: mancano, e i PDF non sono sul PC;
   - M3: manca il capitolo di 1 task;
   - M1: 3 task ci sono nel testo ma non come titolo (MEMORIA sezione 10).
2. **Sezione 5:** blocchi A e B, poi archiviare le prove (3.3), scegliere i cicli veri (3.1) e
   una prova della base sul grande (3.2, 0,25 $).
   - **Mandami:** la riga finale e il riepilogo.
3. Dimmi quale conoscenza hai scelto; poi Salvare (2.2) e QA (sezione 6).

**Quando hai tempo:** dimmi se la guida agli unit test la vuoi in Markdown o in Word.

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

## 4.1 Controllare un ciclo a mano

Serve per sapere quali errori ci sono davvero, e così dire se la v1 e la v2 hanno ragione.
Apri il PDF e prendi un foglio con tre colonne: **operazione**, **cosa non va**, **dove**.

1. **Testata (pagina 1).** Leggi motore e stadio, riparazione (per esempio A4) e la NOTE (la
   sezione del manuale e la REPAIR). Lo stadio deve andare con la sezione: sulle pale LPT viste,
   stadio 6 = sezione che finisce con 31, stadio 7 = con 32.
2. **Piè di pagina (dopo l'ultima operazione).** La riparazione (`RIP`) deve essere la stessa
   della testata; `OEM` è il manuale.
3. **Ogni operazione, una alla volta:**
   1. **Targa** (prima colonna): se l'operazione continua alla pagina dopo, la targa deve
      essere la stessa.
   2. **Italiano e inglese:** devono dire la stessa cosa. Confronta soprattutto numeri,
      misure, codici e sezioni.
   3. **Task citati:** devono essere completi (`NN-NN-NN-NNN-NNN`, oppure la sezione con
      `REPAIR`, `INSPECTION` o `CLEANING` e il numero) e della sezione giusta per lo stadio.
   4. **Rimandi** («identificati in op.10», «nell'operazione 70»): l'operazione citata deve
      esistere e fare davvero quella cosa (non una riga NOTE).
   5. **Scheda** (`SCHEDA :` in basso a sinistra): adatta al materiale della descrizione (per
      esempio gamma TiAl) e al motore (GENX, non LEAP). Il codice `SP.ORIG.` accanto deve essere
      completo.
   6. **Numeri:** se ci sono pollici e millimetri, devono corrispondere (1 inch = 25,4 mm).
4. **Contro il manuale** (solo le operazioni con limiti, per esempio la raccordatura): apri il
   task del manuale citato e confronta misure, aree permesse e divieti.
5. **Contro un ciclo simile** (per esempio la combinata): le differenze sono da guardare, ma
   attenzione: un altro stadio può avere targhe e schede diverse.
6. **Alla fine:** per ogni riga del foglio guarda se la v1 e la v2 l'hanno trovata. Mandami
   solo i **numeri delle operazioni** con «trovato» o «non trovato», e gli errori segnalati che
   non ci sono (falsi).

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

