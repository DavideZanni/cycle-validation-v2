# Lavorare sul PC aziendale

Cosa fare sul PC, un passo alla volta. Come funziona il programma: `DOCUMENTAZIONE.md`.
**Tu** lanci i blocchi e mandi la foto; **Claude** scrive il codice e dice il passo dopo (come
cercare nei manuali lo scrive in chat); **Copilot** in **Ask** (su **Agent** solo per la
code review dell'ingestion, sezione 7).

## 0. Prima di iniziare

**Come si lancia un blocco:** VS Code → **Terminal → New Terminal**; la riga deve finire con
`app_cycle_validation_v2>` (se no `cd` + il percorso); copia il blocco, **Ctrl+V**, **Invio**;
aspetta, guarda **Deve uscire**, manda la foto di **Mandami**.

**Regole:** Copilot mai su Agent, tranne la sezione 7 (solo nel repository dell'ingestion). Mai foto di `runs\mutazioni\errori.yaml`,
`data\errori-nascosti.yaml`, `data\nascosti\`, `report.md`, `prestazioni.md` interi,
`transcripts`, `runs\manuali-da-ingestionare.txt`, `data\pc.env`. Nei messaggi niente codici veri
(impronte, numeri di operazione, M1, M2…). Mai `--force`. I blocchi non si cambiano, tranne i
valori indicati.

| Cosa vedi | Cosa fare |
|---|---|
| `Token has expired`, `SSO session`, `costo 0.00 $` | `aws sso login`, rilancia (e riavvia «CV v2») |
| `SELF_SIGNED_CERT_IN_CHAIN`, `unable to get local issuer certificate` | la riga qui sotto, poi rilancia |
| `FERMO: ...` | niente è cambiato: leggi il motivo, correggi, rilancia |
| `failed` nei test, `Errore` in rosso, terminale fermo da minuti | fermati (**Ctrl+C**) e foto a Claude |

```powershell
$env:NODE_EXTRA_CA_CERTS = (Resolve-Path ..\app_cycle_validation\zscaler.pem).Path; $env:AWS_CA_BUNDLE = $env:NODE_EXTRA_CA_CERTS
```

---

## 1. Cosa fare adesso

**Dove siamo:** v2 pronta e provata sul PC. 👉 **Adesso:** ultime prove dal frontend, poi QA.
⬜ Dopo: grande ingestion, EJ200, produzione (quando `V1_CONTRO_V2.md` è tutto ✅).

**Piano per il responsabile (4-11 dicembre)**

- **Venerdì 4:** chiudo il codice, con lo stesso standard degli altri servizi aziendali.
- **Lunedì 7:** porto le due pipeline in QA e faccio le prime prove dal frontend.
- **Martedì 8:** festa.
- **Mercoledì 9:** verifico in QA su cicli MOS e DR veri, confrontando i risultati con la v1.
- **Giovedì 10:** margine per verifiche e punti rimasti aperti.
- **Venerdì 11:** integrazione finale e preparazione al rilascio.

**Una regola:** se Claude dice di aver cambiato il codice, prima fai **Aggiornare** (2.1).

**Passo A · Ultime prove dal frontend:** la **sezione 4**; per capire se un ciclo ha errori veri, l'analisi a mano della **4.1**.

**Passo A2 · Prova dopo il cambio dell'accesso** (7-12: solo i 3 middleware della libreria,
requirements senza hash). Dopo Aggiornare (2.1), avvia «CV v2» (sezione 4) e dal frontend:
login, un ciclo civile MOS, un ciclo EJ200 delle prove, l'elenco delle chat a sinistra.
- **Deve uscire:** nessun 401 o 403 dopo il login; il civile e l'EJ200 con il risultato come
  prima; le chat salvate si vedono. Nel terminale di «CV v2» nessun `Errore interno`.
- **Mandami:** la foto del risultato del civile e dell'EJ200 (copri nomi dei file e SSO), e del
  terminale se c'è un errore.

**Passo B · Preparare la QA** (da rilanciare: il Dockerfile è cambiato il 7-12):

```powershell
uv run cycle-validation qa --conoscenza-civile "Manufacturing AI/ingestion-v2-test-qa-output/knowledge/civil/current.json"
```

- **Deve uscire:** `Tabella del PC (data/pc.env): uguale a quella della v1.` (uscito così il 4-12;
  se dice «diversa»: fermati e foto a Claude), `buildspec: percorsi spostati sulla v2: N.` (0 se erano già spostati), `Dockerfile scritto (valori
  aziendali coperti):` con le righe del Dockerfile (**una sola** riga `pip install -r
  requirements.txt "./vendor/…[auth]"`, niente `--require-hashes`, `pip check`, `app_backend.py`,
  `uvicorn_worker.UvicornWorker`; senza `pyproject.toml`), nessun `Errore`.
- **Mandami:** la foto.

**Passo C · Salvare** (sezione 2.2), poi **QA** (sezione 6: merge su `develop`, pipeline, prova dal frontend QA).

**Dopo: la grande ingestion.** Ingestion di tutti i documenti civili (mancano M4, M5, M6; a M3
un capitolo; a M1 3 task); poi sezione 5, poi 3.3, 3.1 e 3.2; dimmi quale conoscenza hai
scelto; poi Salvare e QA.

---

## 2. Aggiornare e salvare

### 2.1 Aggiornare il codice sul PC

**Quando:** ogni volta che Claude cambia qualcosa. Scarica il repository personale, toglie i
file che non ci sono più (`tolto: ...`), copia codice, test e documenti, lancia i test. **Non
tocca** `data/`, `runs/`, `eval/casi/aziendali/`, `Dockerfile`, `vendor/`.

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

- **Deve uscire:** forse qualche `tolto: ...`, poi `... passed` (qualche `skipped` va bene),
  **nessun** `failed`. Con `FERMO` o `Failed to spawn: pytest`: terminale nella cartella
  sbagliata, entra e rilancia.
- **Mandami:** la foto dell'ultima riga e delle righe `tolto:` (con `failed`: l'elenco `FAILED`).

### 2.2 Salvare nel repository aziendale

**Quando:** dopo un Aggiornare andato bene. Salva la v2 sul ramo `feature/cycle-validation-v2`
(`develop` e `main` non cambiano; i dati aziendali restano fuori). Due blocchi: commit e push.
Di `docs/` va nel repository aziendale **solo** `DOCUMENTAZIONE.md`: gli altri documenti
(COPILOT, MEMORIA, MIGLIORIE, i confronti, la guida) restano sul PC, ma fuori da git.

**Blocco 1: commit**

```powershell
git rm -r -q --ignore-unmatch eval/casi/sintetici eval/modelli
git rm -r -q --cached --ignore-unmatch docs
git add app_backend.py requirements.txt src tests docs/DOCUMENTAZIONE.md examples eval/errori-noti.yaml eval/campagna.yaml eval/varianti config prompts pyproject.toml uv.lock README.md .gitignore .python-version Dockerfile ../buildspec.yml
if (Test-Path vendor) { git add vendor }
git status --short
git commit -m "v2: aggiornamento dal repository personale"
```

- **Deve uscire:** righe `M`/`A`/`D` solo sotto le cartelle del `git add`, **niente** sotto
  `data/` o `runs/`; sotto `docs/` solo `DOCUMENTAZIONE.md`. Poi il riepilogo del commit.
  `nothing to commit` va bene: lancia lo stesso il blocco 2.

**Blocco 2: push** (controlla da solo ramo e file; se qualcosa non torna scrive `FERMO` e non
manda niente; i file tolti non contano, conta quello che entra)

```powershell
$branch = git branch --show-current
$fuori = git show --name-only --diff-filter=d --format= HEAD | Where-Object { $_ -and $_ -notmatch '^app_cycle_validation_v2/(src|tests|examples|eval/varianti|config|prompts|vendor)/|^app_cycle_validation_v2/(app_backend\.py|requirements\.txt|pyproject\.toml|uv\.lock|README\.md|\.gitignore|\.python-version|Dockerfile|docs/DOCUMENTAZIONE\.md|eval/errori-noti\.yaml|eval/campagna\.yaml)$|^buildspec\.yml$' }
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

**Quando:** per avere l'elenco aggiornato. **Prima:** `aws sso login`. Il nome della tabella è
in `data\pc.env` (`REDSHIFT_TABLE=`; mai foto). Dopo, riavvia «CV v2».

```powershell
foreach ($r in Get-Content data\pc.env) { if ($r -match '^\s*([A-Z_]+)\s*=\s*(.+?)\s*$') { Set-Item "env:$($Matches[1])" $Matches[2] } }; "Tabella nel file: " + $(if ($env:REDSHIFT_TABLE) { "sì" } else { "NO" })
foreach ($file in Get-ChildItem "$env:APPDATA\DBeaverData" -Recurse -Filter "data-sources*.json" -ErrorAction SilentlyContinue) { $j = Get-Content $file.FullName -Raw | ConvertFrom-Json; foreach ($p in $j.connections.PSObject.Properties) { $k = $p.Value.configuration; if ("$($p.Value.driver) $($k.url)" -match "(?i)redshift") { $h = $k.host; if (-not $h -and $k.url -match "//([^:/;?]+)") { $h = $Matches[1] }; $porta = if ($k.port) { $k.port } else { "5439" }; $db = $k.database; "DBeaver: database " + $(if ($db) { "trovato" } else { "NON trovato" }) } } }
if (-not $h) { "FERMO: collegamento Redshift di DBeaver non trovato" } else { $extra = @(); if ($db) { $extra += "--database", $db }; uv run --with redshift_connector cycle-validation macchine --v1 ../app_cycle_validation --host $h --porta $porta @extra --out data/macchine_attive.json }
```

- **Deve uscire:** `Tabella nel file: sì`, `DBeaver: database trovato`, `Tabella data: uguale
  a quella della v1.`, `Macchine attive: N (...)` con N circa 3269. Con `Tabella nel file: NO`:
  apri il file con `code data\pc.env`, il nome va subito dopo l'uguale, Ctrl+S.
- **Mandami:** la foto delle ultime righe.

---

## 3. Prove sui cicli civili

Servono dopo la grande ingestion. Come funzionano: `DOCUMENTAZIONE.md` 15.2.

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

**Come si avvia:** VS Code → **Run and Debug** → **«CV v2»**; nel browser `http://localhost:3000`.
Costa qualche centesimo per ciclo. Le righe rosse `ECONNREFUSED` del frontend non contano.
Vanno bene: un OK con «Da guardare a mano: …» e i Warning `[da guardare]` o
`[non controllabile]`.

1. **I tre cicli «con errori»** (MOS): gli Error devono essere quelli noti.
2. **Il ciclo MOS più lungo:** risultato in meno di **10 minuti**.
3. **DR:** «è un DR?» **sì**. Con **`-`** e la stampa «SENZA sn» fatto (4-12): giusto.
   Restano: una stampa DR con il serial (dopo «APPLY ON S/N») e **`-`**; poi serial e condition
   da `dr_recommendations.json`. Esito DR: OK = `Repair`; Error «nessuna corrispondenza» = serial
   o condition senza recommendation; Info azzurro «Riparazione non prevista dal DR» = `Reject` o
   `Accept as is` (con il riquadro in alto e senza «1 error»).
4. **File sbagliato:** un DR scegliendo MOS → «Modulo sbagliato».
5. **Storico:** riapri una chat, rinominala, cancellala. **Download** del CSV.
6. **EJ200:** militare, carica una stampa finta da `C:\stampe-ej200`. Nel terminale di «CV v2»
   `upload ... 200 OK` (con `501`: MEMORIA, problemi).

**Mandami:** l'intestazione dei risultati di ogni prova e le righe `Validazione ... finita in X
s` del terminale di «CV v2». Se qualcosa non va: foto del frontend e del log.

### 4.1 Analizzare un ciclo a mano (MOS e DR)

**Cosa fa:** trovi tu gli errori veri di un ciclo, operazione per operazione, e poi guardi se
la v2 (e la v1) li hanno trovati. **Costa:** 0 $ (niente modello). Si fa così per ogni ciclo,
MOS o DR.

**A. Prepara il foglio.** In `$nome` scrivi un pezzo del nome del PDF (per esempio `A6`), o
la fine del nome con `.pdf` (per esempio `rip.A6.pdf`) quando ci sono più copie dello stesso
ciclo: allora prende solo i nomi che finiscono così. Il blocco cerca il PDF, prende l'ultima
fotografia della conoscenza (sezione 5, blocco A) e scrive il foglio `runs/analisi/ciclo.md`,
poi lo apre in VS Code.

```powershell
$nome = "rip.A6.pdf"
[Console]::OutputEncoding = [Text.Encoding]::UTF8; $env:PYTHONIOENCODING = "utf-8"
$foto = (Get-ChildItem eval/casi/aziendali/conoscenza -Directory -Filter "foto-*" | Sort-Object Name | Select-Object -Last 1).FullName
$kb = "$foto/Manufacturing AI/ingestion-v2-test-qa-output/knowledge/civil/"; $v = $kb + (Get-Content ($kb + "current.json") | ConvertFrom-Json).path
$filtro = if ($nome -like "*.pdf") { "*$nome" } else { "*$nome*.pdf" }
$pdfs = @(Get-ChildItem (Resolve-Path "..\..").Path, "$HOME\Downloads", "$HOME\Desktop" -Recurse -Filter $filtro -ErrorAction SilentlyContinue)
$nomi = @($pdfs | ForEach-Object Name | Sort-Object -Unique); "PDF trovati: " + $nomi.Count; $nomi | ForEach-Object { "  " + $_ }
if ($nomi.Count -ne 1) { 'FERMO: serve un solo nome. Scrivi in $nome la fine del nome giusto, con .pdf.' }
if ($nomi.Count -eq 1) { uv run cycle-validation leggi $pdfs[0].FullName --testi $v --analisi runs/analisi/ciclo.md; code runs/analisi/ciclo.md }
```

- **Deve uscire:** `PDF trovati: 1` con sotto il nome che vuoi, poi `N operazioni · foglio
  scritto in runs\analisi\ciclo.md`, e si apre il foglio. Con `FERMO` il foglio non si fa:
  con `0` scrivi in `$nome` un pezzo diverso del nome (o copia il PDF in `Downloads`); con più
  nomi (per esempio la stampa e le copie «SENZA sn» e «CON sn») scrivi in `$nome` la fine del
  nome giusto con `.pdf` e rilancia tutto il blocco.
- **Mandami:** niente (il foglio ha i codici veri: resta sul PC).

**B. Il foglio.** In alto le **Fonti** (i manuali, M1, M2…). Poi, per ogni operazione:
descrizione in italiano e inglese, targa, task, scheda e SP.ORIG con **«nella conoscenza:
sì/no»**, i **task NON trovati**, cosa fa la v2 e i **testi da aprire** (Ctrl+clic sul testo
tra `[ ]` apre il manuale alla riga giusta; se non va: Ctrl+P con il nome del file, poi Ctrl+G
con il numero di riga). Alla riga **«Errore trovato»** scrivi tu.

**C. Le domande, per ogni operazione.** Tieni aperti il PDF e il foglio.

1. **Italiano e inglese** dicono la stessa cosa? Numeri, misure, «sopra/sotto», «ammesso/non
   ammesso», codici e rimandi: devono esserci in tutte e due le lingue.
2. **Targa:** «nella conoscenza: sì»? Fa il lavoro dell'operazione? Se l'operazione continua
   alla pagina dopo, è la stessa?
3. **Task:** completo (non solo la sezione)? Della sezione giusta per lo stadio? Niente «task
   NON trovati»?
4. **Scheda:** «nella conoscenza: sì»? Trattamento e motore giusti? SP.ORIG completo?
5. **Rimandi** («indicati in op.010»): l'operazione citata esiste e fa davvero quella cosa?
6. **Contro il manuale:** apri i testi e confronta misure, limiti, aree e divieti.

**Solo per i DR, in più:**

7. **Il numero del DR** è lo stesso in tutte le operazioni che lo citano?
8. **Serial e condition:** la stampa dice il serial («APPLY ON S/N»)? Se no, rifai la prova dal
   frontend con il serial e la condition presi da `dr_recommendations.json` (la riga con lo
   stesso numero di DR del ciclo): la riga DR deve diventare OK (`Repair`) o Info azzurro
   (`Accept as is`, `Reject`).
9. **Contro il DR:** le misure della riparazione (profondità, aree) sono quelle del DR?

**D. Confronta.** Per ogni operazione segna: errore vero sì/no; la v2 lo ha trovato
(Error, o Warning `[da guardare]`)? la v1 lo ha trovato? Un Error della v2 dove non c'è
errore è un **falso errore**: è la cosa più grave.

- **Mandami:** una riga per operazione, con il **numero** e `errore` o `ok`; per gli errori il
  **tipo** in parole semplici (lingue, targa, task, scheda, rimando, manuale, DR), **senza
  codici**. Per esempio: `060 errore: lingue · v2 sì · v1 no`.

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

## 6. QA

QA è l'ambiente di prova dell'azienda (ramo `develop`). Quando la v2 arriva su `develop`, la
pipeline costruisce il Docker della v2 (il buildspec punta già alla v2) e QA passa alla v2.
**Su `main` passa anche la produzione:** solo dopo una prova QA riuscita.

**6.1 Portare la v2 su `develop`** (la merge la fai tu dal PC). Dopo Salvare (2.2, push
fatto). Il blocco controlla prima tutto e, se qualcosa non torna, scrive `FERMO` e non cambia
niente: ramo giusto, niente commit da mandare, niente file modificati non salvati, e che la
merge porti **solo** la cartella della v2 e il `buildspec.yml`. Poi fa la merge **squash** di
`feature/cycle-validation-v2` in `develop`: su `develop` arriva **un solo commit** con la v2 com'è
adesso, senza la storia del ramo feature (e quindi senza i documenti che c'erano prima). La
manda (`push`), torna sul ramo feature e ci porta `develop` (così la merge dopo non dà
conflitti). Se ci sono conflitti annulla la merge e torna indietro.

```powershell
git fetch --quiet origin develop feature/cycle-validation-v2
$branch = git branch --show-current; $avanti = git rev-list --count origin/feature/cycle-validation-v2..HEAD
$sporchi = git status --porcelain --untracked-files=no
$fuori = git diff --name-only origin/develop...origin/feature/cycle-validation-v2 | Where-Object { $_ -notmatch '^app_cycle_validation_v2/|^buildspec\.yml$' }
if ($branch -ne "feature/cycle-validation-v2") {
  "FERMO: sei sul branch '$branch'. Niente cambiato."
} elseif ($avanti -ne "0") {
  "FERMO: $avanti commit non ancora mandati: prima Salvare, blocco 2. Niente cambiato."
} elseif ($sporchi) {
  "FERMO: file modificati e non salvati: prima Salvare. Niente cambiato:"; $sporchi
} elseif ($fuori) {
  "FERMO: la merge porterebbe file fuori dalla v2. Niente cambiato:"; $fuori
} else {
  git checkout --quiet develop; git merge --quiet --ff-only origin/develop
  if ($LASTEXITCODE -ne 0) {
    git checkout --quiet feature/cycle-validation-v2; "FERMO: develop sul PC ha commit che origin non ha. Niente cambiato."
  } else {
    git merge --squash origin/feature/cycle-validation-v2
    if ($LASTEXITCODE -ne 0) {
      git reset --quiet --merge; git checkout --quiet feature/cycle-validation-v2; "FERMO: conflitti con develop, merge annullata. Niente cambiato."
    } else {
      git diff --cached --quiet
      if ($LASTEXITCODE -eq 0) {
        git checkout --quiet feature/cycle-validation-v2; "Niente da portare: develop ha già questa v2."
      } else {
        git commit --quiet -m "v2: aggiornamento da feature/cycle-validation-v2"
        git push origin develop; git log --oneline -1; git status -sb | Select-Object -First 1
        git checkout --quiet feature/cycle-validation-v2; git merge --quiet --no-edit develop; git push --quiet origin feature/cycle-validation-v2
      }
    }
  }
}
```

- **Deve uscire:** `Squash commit -- not updating HEAD` (o `Automatic merge went well`), la
  riga del push verso `develop`, l'ultimo commit (`v2: aggiornamento da
  feature/cycle-validation-v2`) e `## develop...origin/develop` **senza** `[ahead ...]`. Alla
  fine il terminale è di nuovo su `feature/cycle-validation-v2`, senza altri messaggi.
- **Con `FERMO` o push rifiutato:** non insistere, niente `--force`: foto a Claude.
- **Mandami:** la foto della parte finale.

**Una volta sola, dopo la prima merge squash riuscita: togliere la storia vecchia.** I commit
vecchi del ramo feature contengono ancora COPILOT, MEMORIA e gli altri documenti. Il blocco
controlla che la v2 su `develop` sia uguale a quella del ramo feature, poi cancella il ramo
feature dal repository aziendale e lo rifà partire da `develop` (stesso nome, senza la storia
vecchia). Sul PC i file su disco non cambiano.

```powershell
git fetch --quiet origin develop feature/cycle-validation-v2
$branch = git branch --show-current; $avanti = git rev-list --count origin/feature/cycle-validation-v2..HEAD
$sporchi = git status --porcelain --untracked-files=no
git diff --quiet origin/develop origin/feature/cycle-validation-v2 -- . ../buildspec.yml; $uguali = $LASTEXITCODE -eq 0
if ($branch -ne "feature/cycle-validation-v2") {
  "FERMO: sei sul branch '$branch'. Niente cambiato."
} elseif ($avanti -ne "0" -or $sporchi) {
  "FERMO: ci sono commit non mandati o file non salvati: prima Salvare. Niente cambiato."
} elseif (-not $uguali) {
  "FERMO: la v2 su develop non è uguale a quella del ramo feature: prima 6.1. Niente cambiato."
} else {
  git push origin --delete feature/cycle-validation-v2
  git checkout --quiet -B feature/cycle-validation-v2 origin/develop
  git push -u origin feature/cycle-validation-v2; git log --oneline -1; git status -sb | Select-Object -First 1
}
```

- **Deve uscire:** `[deleted] feature/cycle-validation-v2`, poi `[new branch]
  feature/cycle-validation-v2`, l'ultimo commit uguale a quello di `develop` (`v2: aggiornamento
  da feature/cycle-validation-v2`) e `## feature/cycle-validation-v2...origin/feature/cycle-validation-v2`
  **senza** `[ahead ...]`.
- **Se il server rifiuta la cancellazione** (ramo protetto): niente cambiato, foto a Claude.
- **Mandami:** la foto della parte finale.

**6.2 La pipeline.** Il push su `develop` fa partire la pipeline di QA (come per la v1). Nella
console AWS (SSO, `eu-south-1`) apri la pipeline della cycle validation e aspetta che tutti i
passi siano verdi.

- **Deve uscire:** tutti i passi verdi. Nel log del build, dopo `pip check`: `No broken
  requirements found.`
- **Se un passo è rosso:** apri il log del passo e mandami la foto delle **ultime righe**
  (niente secret: se ne vedi uno, coprilo). Non rifare la merge.
- **Mandami:** la foto della pipeline verde.

**6.3 La prova dal frontend QA.** Un ciclo MOS e un DR (con serial e condition, come il 7-12).
In QA le targhe si controllano davvero, dalla stessa tabella della v1.

- **Deve uscire:** risultati come in locale (A6 con condition 1: 1 Error sulla 060), targhe
  attive OK.
- **Mandami:** la foto dell'intestazione dei risultati e delle righe con Error o Warning.

**6.4 Se la v2 in QA non parte o dà errori su tutti i cicli:** si torna alla v1, poi Salvare
(2.2) e di nuovo la merge su `develop` (6.1).

```powershell
uv run cycle-validation qa --torna-alla-v1
```

**6.5 Cicli militari** (solo dopo una prova QA riuscita), poi Salvare (2.2) e la merge su `develop` (6.1):

```powershell
uv run cycle-validation qa --conoscenza-civile "Manufacturing AI/ingestion-v2-test-qa-output/knowledge/civil/current.json" --ej200 --conoscenza-ej200 "Manufacturing AI/ingestion-v2-test-qa-output/knowledge/ej200/current.json"
```

La conoscenza: nei blocchi c'è quella di prova; quando scegli la tua (dopo la grande ingestion)
Claude cambia il puntatore qui. Se Claude dice che il comando `qa` è cambiato: rilancia lo
stesso comando (senza `--ej200` finché i cicli militari sono spenti), poi Salvare.

---

## 7. Code review dell'ingestion e dell'indice (Copilot su Agent)

**Dove:** nel repository dell'ingestion e dell'indice, non in questo. Copilot su **Agent**: legge
il codice, lo corregge da solo e lancia i test. Fa tutto in locale: niente commit, push o
comandi AWS. Il commit e il push li fai tu. Questi prompt per ora stanno qui; un giorno si
spostano nel repository dell'ingestion.

**Prima di iniziare:**
- apri in VS Code **solo** il repository dell'ingestion (File → Open Folder) e fai un commit di
  quello che c'è, così puoi tornare indietro;
- nella chat di Copilot scegli **Agent**;
- **niente «Allow all»:** approva i comandi uno alla volta. Rifiuta tutto quello che usa `aws`,
  `git push`, `git commit`, cancella file fuori dal codice o legge `data/`.

**Prompt A · Code review e correzioni.** Copia tutto il blocco nella chat di Copilot.

```text
#codebase Sei un revisore senior Python. Fai una code review completa e severa di questo repository (ingestion e indice della conoscenza per Cycle Validation v2), poi correggi tu il codice. Lavora in due fasi e non saltarne nessuna.

REGOLE PER TUTTO IL LAVORO
- Non aprire e non citare data/, output pubblicati, testi dei manuali, file .env, secret. Nel rapporto non scrivere nomi di bucket, account, ARN, host, codici di manuali, serial o numeri DR: scrivi <bucket>, <manuale>.
- Solo comandi locali: test, lint, controllo dei tipi, lettura del codice. Niente comandi aws, niente chiamate a S3 o ad altri servizi, niente git commit, git push o git reset.
- Ogni affermazione con percorso:riga. Se non sei sicuro scrivi «da verificare» e come verificarlo. Niente ipotesi presentate come fatti.

FASE 1: ANALISI (non modificare ancora niente)

1. Mappa
- Punti di ingresso (CLI, handler SageMaker/Lambda/Glue, script, buildspec, Dockerfile), moduli e chi li chiama, configurazione (variabili d'ambiente, file), test e come si lanciano.
- Il flusso completo: da dove si leggono i PDF, conversione in testo, divisione in task, schede, targhe, recommendation DR, scrittura su S3, puntatore current.json.

2. Correttezza (la parte più importante)
Il servizio Cycle Validation v2 legge l'output così. Verifica che il codice lo produca sempre esattamente così:
- <prefisso>/knowledge/civil/current.json = {"version": "...", "path": "v/<versione>/"}, scritto per ULTIMO, solo dopo che tutta la versione è scritta e controllata. Una versione già pubblicata non si riscrive mai.
- In v/<versione>/:
  - manifest.json: per ogni documento key, file, lines, version, code, kind (SPM, DR_PROC…);
  - documents/*.md: testo a righe, con <!-- page N --> a ogni pagina;
  - tasks.json: manual = key del documento; line_start e line_end dentro il documento, con le stesse righe del .md;
  - machine_tags.json: targhe con la funzione;
  - process_sheets.json: edizione, trattamento, famiglie di motore;
  - dr_recommendations.json: serial_number, conditions (lista di interi), procedure, reference, manual, tasks;
  - uncertainty.json: con "format": 1.
- Il tipo del documento lo decide la cartella (RDR, RN; EF si chiama RI).
- Con oltre il 10% di documenti in meno rispetto alla versione precedente, la pubblicazione si ferma.
- EJ200, se c'è: knowledge/ej200/v/<versione>/ con catalog.json, uncertainty.json e i testi in <document_id>/<content_hash>.md. I dati EJ200 restano in AWS EU: mai in log o file locali.
Cerca in particolare:
- righe spostate di 1 tra tasks.json e i .md;
- task che si sovrappongono o restano fuori;
- lo stesso task in due manuali;
- codici normalizzati in modi diversi (spazi, trattini, maiuscole);
- titoli come «72-00-01 REPAIR 001» non registrati come task;
- testo rovinato dall'OCR (parole spezzate su più righe);
- voci RDR «OTHER», nomi e alias dei manuali;
- eccezioni ingoiate (except: pass);
- file scritti a metà, e la ripresa dopo un errore;
- liste S3 senza paginazione (più di 1000 oggetti);
- encoding UTF-8, date e fusi orari.

3. Qualità
- Codice morto: funzioni, classi, import, parametri, rami e file mai usati. Per ognuno dimmi come l'hai verificato (riferimenti cercati, punti di ingresso indiretti).
- Duplicazioni, funzioni troppo lunghe, nomi poco chiari, commenti sbagliati o mancanti, docstring dove servono, valori fissi nel codice che devono stare in configurazione (bucket, prefissi, regione).
- Log: mai testo dei documenti né secret; messaggi d'errore chiari.
- Test: cosa coprono, cosa manca (in ordine di rischio), test che non provano niente.
- Dipendenze: versioni fissate, dipendenze inutili, problemi di sicurezza.

4. Rapporto della fase 1
- Tabella dei problemi: gravità (Bloccante / Importante / Minore), file:riga, cosa, perché è un problema, correzione proposta.
- Elenco del codice morto, con la prova che non è usato.
- I comandi esatti per lanciare test, lint e controllo dei tipi; lanciali e scrivi il risultato («prima»).

FASE 2: CORREZIONI (le fai tu)

Applica le correzioni in quest'ordine: Bloccanti, Importanti, codice morto, Minori.
- Una correzione alla volta. Dopo ognuna rilancia test, lint e tipi. Se qualcosa si rompe, annulla quella correzione e scrivilo.
- Non cambiare il formato dell'output descritto al punto 2: la v2 lo legge così. Se una correzione lo cambierebbe, NON farla: scrivila tra i punti aperti.
- Non togliere codice usato in modo indiretto (punti di ingresso, buildspec, Dockerfile, configurazione, nomi letti da stringhe) senza la prova che non serve.
- Per ogni bug corretto, aggiungi un test che senza la correzione fallisce.
- Commenti e docstring brevi e veri: dicono perché, non ripetono il codice. Niente commenti su codice tolto.
- Se il repository ha documenti (README, docs/), aggiornali quando cambia come si usa il codice.

RAPPORTO FINALE
- I file cambiati, con una riga ciascuno.
- Test, lint e tipi «prima» e «dopo».
- I problemi corretti e quelli lasciati aperti, con il motivo.
- Checklist «Pronto per QA», ognuna con ✅/❌ e il motivo: test verdi; lint e tipi; configurazione solo da ambiente o secret, nessun valore aziendale nel codice; permessi AWS minimi; pubblicazione atomica; rilanciare due volte non rompe niente; tempi e memoria con tutti i documenti; cosa succede se una sorgente non risponde.
- In fondo: «Pronto per QA: sì/no», con i bloccanti.
```

- **Deve uscire:** il rapporto della fase 1, poi le correzioni una alla volta, poi il rapporto
  finale con test, lint e tipi verdi «dopo» e la riga «Pronto per QA».
- **Mandami:** la foto della tabella dei problemi e del rapporto finale. Se vedi un nome di
  bucket o un codice vero, coprilo prima della foto.

**Prompt B · Controllo delle modifiche.** Nella stessa chat, dopo il prompt A.

```text
Rileggi tutte le modifiche che hai fatto (git diff, senza fare commit). Per ogni file cambiato controlla:
- la modifica fa quello che il rapporto diceva, e niente di più;
- il formato dell'output (current.json, manifest.json, documents/*.md, tasks.json, machine_tags.json, process_sheets.json, dr_recommendations.json, uncertainty.json) è uguale a prima;
- nessun codice tolto è usato da qualche parte (cerca i riferimenti, anche come stringa);
- commenti e docstring sono veri;
- non ci sono valori aziendali, secret o testi dei manuali.
Se trovi un errore, correggilo e rilancia test, lint e tipi. Alla fine scrivi: file controllati, errori trovati e corretti, risultato di test, lint e tipi, e «Pronto per QA: sì/no».
```

- **Deve uscire:** l'elenco dei file controllati, test, lint e tipi verdi, «Pronto per QA: sì».
- **Mandami:** la foto della fine.

**Dopo, in ordine:**
1. Guarda tu le modifiche in **Source Control**, file per file. Se una non ti convince, chiedi
   a Copilot di spiegarla o di annullarla.
2. Commit e push nel repository dell'ingestion, come scritto nel suo `docs/COPILOT.md`.
3. **Prompt R** (qui sotto), poi le risposte alle **domande aperte**: con quelle Claude scrive
   il prompt C, che chiude i punti rimasti prima di QA.

**Prompt R · Ricognizione su `ingestion_v2`** (il codice completo, sul PC). Copilot su **Ask**,
con aperta **solo** la cartella `ingestion_v2` (File → Open Folder). Non cambia niente.

```text
#codebase Sei su Ask: non modificare niente, leggi solo il codice. Questa cartella è ingestion_v2 (ingestion e indice della conoscenza per Cycle Validation v2). Non aprire data/, .env, output, PDF o testi dei manuali. Nelle risposte niente nomi di bucket, account, ARN, host, regioni, id dei modelli, codici di manuali o serial: scrivi <bucket>, <prefisso>, <regione>, <modello>, <manuale>. Ogni risposta con percorso:riga; se nel codice non c'è, scrivi «non nel codice».
Rispondi a queste domande, una per una:
1. Come parte in QA e in produzione: punto di ingresso (handler SageMaker, Lambda, Glue, script), buildspec, Dockerfile, chi lo lancia (a mano, pianificato, evento) e con quali argomenti.
2. I moduli: elenca cartelle e file Python (solo i nomi) con una riga su cosa fa ognuno. Segna quelli che vanno dai PDF ai record (lettori dei PDF, estrattori, batch, pipeline, config, runtime).
3. Configurazione: tutte le variabili d'ambiente e i file di configurazione letti, con nome e file:riga. Quali valori sono scritti nel codice (regione, id dei modelli, bucket, prefissi): solo il nome e il file:riga, mai il valore.
4. Modelli: quali modelli Bedrock usa e per quale passo (classificazione, estrazione, trascrizione…), e da dove legge id e regione.
5. AWS: ogni chiamata AWS (servizio e azione, per esempio s3:GetObject, s3:PutObject, s3:ListBucket, s3:DeleteObject, bedrock:InvokeModel), su quali percorsi (<bucket>/<prefisso>/…), con file:riga. Alla fine la lista minima delle azioni IAM.
6. EJ200: da dove legge i documenti EJ200 (S3? in quale regione, <regione>? cartella locale?), dove scrive, e se scrive testi o codici EJ200 su disco locale o nei log.
7. Dipendenze: pyproject.toml o requirements, versione di Python, quali versioni non sono fissate.
8. Memoria e tempi: dove tiene in memoria tutti i testi; istanza, memoria e timeout del job, se sono scritti nel buildspec o nel codice.
9. Testo dal PDF: dove si converte il PDF in testo e come si trattano le parole spezzate a fine riga (OCR).
Alla fine una tabella: numero della domanda, risposta in una riga, file:riga.
```

- **Deve uscire:** le 9 risposte e la tabella finale.
- **Mandami:** la foto della tabella (copri nomi veri, se ne vedi).

**Domande aperte prima di QA** (dal rapporto del prompt A; tra parentesi la proposta di Claude):
1. Dove sta il codice che va in QA? (Nel repository privato, completo: si copiano da
   `ingestion_v2` solo i file che mancano, senza dati, così restano le correzioni di Copilot.)
2. Modelli e regione: (gli stessi della v2, letti da variabili d'ambiente; nel codice nessun
   valore, nemmeno come segnaposto.)
3. Permessi AWS: quale ruolo lancia l'ingestion in QA? (Si confronta con la lista del prompt R,
   domanda 5; niente `s3:DeleteObject` se vale la 4.)
4. Versioni orfane dopo un errore: (restano su S3, il puntatore non le vede; in più un blocco
   all'inizio, così due giri con la stessa `--versione` non scrivono insieme.)
5. Memoria (picco di circa 820 MB su 2000 documenti finti): (va bene; si misura nella grande
   ingestion.)
6. Registro della spesa con una riga scritta a metà: (la riga si salta, con un avviso.)
7. DR identici: (si tiene una copia sola.) Issue EJ200 «02» e «2»: (si confrontano uguali, si
   scrive come nella fonte; formato invariato.)
8. Dipendenze: (tutte fissate con `==` e `uv.lock`, come la v2.)
9. EJ200: (prima QA solo civile, come la v2; EJ200 dopo, con le fonti su S3 in AWS EU.)
10. OCR: (si corregge nel lettore dei PDF, con test su testi finti; formato invariato.)
4. Rimetti Copilot su **Ask**.
5. Nuova ingestion, poi qui la sezione 5 (blocchi A e B): la v2 deve leggere la nuova
   conoscenza. **Deve uscire:** una `versione pubblicata` nuova, `kb-check` senza righe
   `Errore:` e nella lista dei manuali i numeri «mancano» e «task che mancano» più bassi.
