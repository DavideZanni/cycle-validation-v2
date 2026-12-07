# Lavorare sul PC aziendale

Cosa fare sul PC, un passo alla volta. Come funziona il programma: `DOCUMENTAZIONE.md`.
**Tu** lanci i blocchi e mandi la foto; **Claude** scrive il codice e dice il passo dopo (come
cercare nei manuali lo scrive in chat); **Copilot** in **Ask** (su **Agent** solo per la
code review dell'ingestion, sezione 7).

## 0. Prima di iniziare

**Come si lancia un blocco:** VS Code → **Terminal → New Terminal**; la riga deve finire con
`app_cycle_validation_v2>` (se no `cd` + il percorso); copia il blocco, **Ctrl+V**, **Invio**;
aspetta, guarda **Deve uscire**, manda la foto di **Mandami**.

**Regole:** Copilot mai su Agent, tranne la sezione 7 (solo nella cartella `ingestion_v2`). Mai foto di `runs\mutazioni\errori.yaml`,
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

**In ordine:**

1. **Ultime prove dal frontend:** la **sezione 4** (il 7-12 dopo il cambio dell'accesso:
   login, civile, EJ200 e chat a posto); per capire se un ciclo ha errori veri, la **4.1**.
   I dubbi dei cicli del 7-12: la **4.2**.
2. **QA** (sezione 6), quando il collega ha finito: prima la pull delle sue modifiche sul ramo
   feature (e dimmi cosa ha cambiato), poi merge squash su `develop` (6.1) e il blocco «Una
   volta sola», pipeline, prova dal frontend QA. Il 7-12 i documenti vecchi erano solo nel
   ramo feature (30 commit): basta il blocco «Una volta sola».
3. **Ingestion** (sezione 7): code review e correzioni di `ingestion_v2`, perché vada in QA.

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
  `Prova «...»: visti ... · costo ... $`. Se esce `ATTENZIONE: prova non valida`: foto a Claude.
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
3. **DR:** «è un DR?» **sì**; serial e condition dalla stampa (dopo «APPLY ON S/N») oppure
   **`-`**, o presi da `dr_recommendations.json`. Esito DR: OK = `Repair`; Error «nessuna corrispondenza» = serial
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

### 4.2 I dubbi del 7-12 (stadio 5, A3 stadio 7, ispezione a 10X)

**Costa:** 0 $ (niente modello, niente AWS). I testi escono solo a schermo. Copilot non serve.

**A. Targhe e schede di un ciclo.** Prima fai la **4.1 A** con `$nome = "160-2 A1.pdf"` (lo
stadio 5); poi questo blocco. Legge il foglio `runs/analisi/ciclo.md` e scrive, per ogni
operazione, la targa con la sua funzione e la scheda con il suo trattamento; sotto, le targhe
della conoscenza che sembrano di presa in carico.

```powershell
[Console]::OutputEncoding = [Text.Encoding]::UTF8; $env:PYTHONIOENCODING = "utf-8"
$foto = (Get-ChildItem eval/casi/aziendali/conoscenza -Directory -Filter "foto-*" | Sort-Object Name | Select-Object -Last 1).FullName
$kb = "$foto/Manufacturing AI/ingestion-v2-test-qa-output/knowledge/civil/"; $v = $kb + (Get-Content ($kb + "current.json") | ConvertFrom-Json).path
$md = Get-Content runs/analisi/ciclo.md -Raw -Encoding UTF8
foreach ($s in ($md -split '(?m)^## Operazione ') | Select-Object -Skip 1) {
    $n = ($s -split '\s')[0]
    $tg = [regex]::Match($s, '- Targa: (.*)').Groups[1].Value.Trim(); $fz = [regex]::Match($s, 'targa nella conoscenza: (.*)').Groups[1].Value.Trim()
    $sc = [regex]::Match($s, '- Scheda: (.*)').Groups[1].Value.Trim(); $tr = [regex]::Match($s, 'scheda nella conoscenza: (.*)').Groups[1].Value.Trim()
    "$n · targa $tg ($fz) · scheda $sc ($tr)"
}
$t = Get-Content "$v/machine_tags.json" -Raw | ConvertFrom-Json
"Targhe di presa in carico nella conoscenza:"
$t | Where-Object { $_.function -match 'presa|carico|ricev|accett|receiv|receipt|handling|incoming' } | ForEach-Object { "  " + $_.tag + " · " + $_.function }
```

- **Deve uscire:** una riga per operazione (`020 · targa … (sì · funzione: …) · scheda - ()`),
  poi `Targhe di presa in carico nella conoscenza:` con qualche riga sotto (anche nessuna).
- **Mandami:** la foto delle righe.

**B. Cercare parole dentro un task del manuale.** Cambia solo le due righe in alto. Il blocco
trova il task in `tasks.json`, scrive le righe del task che contengono le parole e apre il
manuale in VS Code all'inizio del task.

1. **A3 stadio 7, FPI dopo la rimozione del metallo in rilievo:**
   `$cerca = "32-200-801"` e `$parole = "penetrant|FPI|fluoresc|high metal"`.
2. **Ispezione a 10X della 060 (stadio 5):** `$cerca = "31-220-001"` e
   `$parole = "10X|magnif|blend|limit|serviceable"`.

```powershell
$cerca = "32-200-801"
$parole = "penetrant|FPI|fluoresc|high metal"
[Console]::OutputEncoding = [Text.Encoding]::UTF8; $env:PYTHONIOENCODING = "utf-8"
$foto = (Get-ChildItem eval/casi/aziendali/conoscenza -Directory -Filter "foto-*" | Sort-Object Name | Select-Object -Last 1).FullName
$kb = "$foto/Manufacturing AI/ingestion-v2-test-qa-output/knowledge/civil/"; $v = $kb + (Get-Content ($kb + "current.json") | ConvertFrom-Json).path
$m = (Get-Content "$v/manifest.json" -Raw | ConvertFrom-Json).documents
$tk = @(Get-Content "$v/tasks.json" -Raw | ConvertFrom-Json | Where-Object { $_.task -like "*$cerca*" }); "Task trovati: " + $tk.Count
foreach ($r in $tk) {
    $d = $m | Where-Object { ($_.key -replace '\s', '') -eq ($r.manual -replace '\s', '') } | Select-Object -First 1
    $f = Join-Path $v $d.file; $righe = Get-Content $f -Encoding UTF8
    "== task " + $r.task + " · righe " + $r.line_start + "-" + $r.line_end + " · " + (Split-Path $f -Leaf)
    for ($i = $r.line_start; $i -le $r.line_end; $i++) { if ($righe[$i - 1] -match $parole) { "  " + $i + ": " + $righe[$i - 1].Trim() } }
    code -g ($f + ":" + $r.line_start)
}
```

- **Deve uscire:** `Task trovati: 1` (o più), poi `== task …` con sotto le righe che hanno le
  parole; si apre il manuale. Con `Task trovati: 0` il task non è nella conoscenza: dimmelo.
- **Mandami:** la foto delle righe a schermo e della prima schermata del task aperto (con la
  rotella fino alla fine del task, se è lungo).

**D. Dove l'indice taglia i task di un manuale.** Per il task in `$cerca`, elenca i task
dell'indice (`tasks.json`) dello stesso file vicini a lui: righe, codice e con cosa comincia la
prima riga. Serve a vedere se un task finisce a metà frase perché la riga dopo comincia con un
rimando «TASK …» (MG155). Prima con `$cerca = "32-200-801"`, poi con `$cerca = "31-220-001"`.

```powershell
$cerca = "32-200-801"
[Console]::OutputEncoding = [Text.Encoding]::UTF8; $env:PYTHONIOENCODING = "utf-8"
$foto = (Get-ChildItem eval/casi/aziendali/conoscenza -Directory -Filter "foto-*" | Sort-Object Name | Select-Object -Last 1).FullName
$kb = "$foto/Manufacturing AI/ingestion-v2-test-qa-output/knowledge/civil/"; $v = $kb + (Get-Content ($kb + "current.json") | ConvertFrom-Json).path
$m = (Get-Content "$v/manifest.json" -Raw | ConvertFrom-Json).documents; $all = @(Get-Content "$v/tasks.json" -Raw | ConvertFrom-Json)
$r = @($all | Where-Object { $_.task -like "*$cerca*" })[0]; $man = $r.manual -replace '\s', ''
$d = $m | Where-Object { ($_.key -replace '\s', '') -eq $man } | Select-Object -First 1; $righe = Get-Content (Join-Path $v $d.file) -Encoding UTF8
"File: " + (Split-Path $d.file -Leaf) + " · " + $righe.Count + " righe"
$all | Where-Object { ($_.manual -replace '\s', '') -eq $man -and [int]$_.line_start -ge ([int]$r.line_start - 20) -and [int]$_.line_start -le ([int]$r.line_end + 150) } | Sort-Object { [int]$_.line_start } | ForEach-Object {
    $t = $righe[[int]$_.line_start - 1].Trim(); if ($t.Length -gt 60) { $t = $t.Substring(0, 60) }
    "  {0}-{1} · {2} · comincia con: {3}" -f $_.line_start, $_.line_end, $_.task, $t
}
```

- **Deve uscire:** `File: … · N righe`, poi una riga per task (righe, codice, inizio).
- **Mandami:** la foto, per tutti e due i `$cerca`.

**E. Quanti task falsi ci sono nell'indice.** Cerca in tutto `tasks.json` i task che non
tornano: un codice del capitolo 70 (SPM) dentro un manuale motore, o un altro codice dentro un
SPM (MG155). Ne scrive fino a 40, con le righe e il file.

```powershell
[Console]::OutputEncoding = [Text.Encoding]::UTF8; $env:PYTHONIOENCODING = "utf-8"
$foto = (Get-ChildItem eval/casi/aziendali/conoscenza -Directory -Filter "foto-*" | Sort-Object Name | Select-Object -Last 1).FullName
$kb = "$foto/Manufacturing AI/ingestion-v2-test-qa-output/knowledge/civil/"; $v = $kb + (Get-Content ($kb + "current.json") | ConvertFrom-Json).path
$m = (Get-Content "$v/manifest.json" -Raw | ConvertFrom-Json).documents; $all = @(Get-Content "$v/tasks.json" -Raw | ConvertFrom-Json)
$file = @{}; foreach ($d in $m) { $file[($d.key -replace '\s', '')] = Split-Path $d.file -Leaf }
$sosp = @($all | Where-Object { $n = $file[($_.manual -replace '\s', '')]; ($n -like 'SPM*') -ne ($_.task -like '70-*') })
"Task sospetti: " + $sosp.Count + " su " + $all.Count
$sosp | Select-Object -First 40 | ForEach-Object { "  {0} · righe {1}-{2} · {3}" -f $_.task, $_.line_start, $_.line_end, $file[($_.manual -replace '\s', '')] }
```

- **Deve uscire:** `Task sospetti: N su M`, poi fino a 40 righe (codice, righe, file).
- **Mandami:** la foto.

**C. (Se c'è tempo) Gamma TiAl nei manuali.** Per capire se il passo di 0,05 mm «of a titanium
part» vale anche per il gamma TiAl: dove i manuali nominano il gamma TiAl, fino a 3 righe per
file.

```powershell
[Console]::OutputEncoding = [Text.Encoding]::UTF8; $env:PYTHONIOENCODING = "utf-8"
$foto = (Get-ChildItem eval/casi/aziendali/conoscenza -Directory -Filter "foto-*" | Sort-Object Name | Select-Object -Last 1).FullName
$kb = "$foto/Manufacturing AI/ingestion-v2-test-qa-output/knowledge/civil/"; $v = $kb + (Get-Content ($kb + "current.json") | ConvertFrom-Json).path
Select-String -Path (Join-Path $v "documents/*.md") -Pattern 'aluminide|gamma ti|\bTiAl\b' | Group-Object Filename | ForEach-Object { $_.Name + " · " + $_.Count + " righe"; $_.Group | Select-Object -First 3 | ForEach-Object { "  " + $_.LineNumber + ": " + $_.Line.Trim() } }
```

- **Deve uscire:** per ogni file un titolo con il numero di righe e fino a 3 righe sotto.
- **Mandami:** la foto.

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

**6.0 Preparare la QA** (fatto il 7-12; da rilanciare solo se Claude dice che `qa` è
cambiato, poi Salvare):

```powershell
uv run cycle-validation qa --conoscenza-civile "Manufacturing AI/ingestion-v2-test-qa-output/knowledge/civil/current.json"
```

- **Deve uscire:** `Tabella del PC (data/pc.env): uguale a quella della v1.` (se dice «diversa»:
  fermati e foto a Claude), `buildspec: percorsi spostati sulla v2: N.` (0 se erano già
  spostati), `Dockerfile scritto (valori aziendali coperti):` con una sola riga `pip install -r
  requirements.txt "./vendor/…[auth]"`, `pip check`, `uvicorn_worker.UvicornWorker`; nessun
  `Errore`.
- **Mandami:** la foto.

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

**Una volta sola, dopo la prima merge squash riuscita: togliere la storia vecchia.** Solo quando
il collega che lavora sul ramo feature ha finito e lo sa: dopo, deve riscaricare il ramo
(`git fetch` e `git reset --hard origin/feature/cycle-validation-v2`), se no un suo push
riporta la storia vecchia. I commit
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

## 7. Code review e correzioni dell'ingestion (`ingestion_v2`, Copilot su Agent)

**Dove:** la cartella `ingestion_v2` sul PC: il codice completo dell'ingestion e dell'indice che
la v2 legge da S3. La copia nel repository privato non si usa più (7-12). Copilot su **Agent**:
legge il codice, dice come avviene l'ingestion e se è completa, lo corregge e lancia i test.
Tutto in locale: niente commit, push o comandi AWS.

### 7.1 Prima di iniziare

1. In VS Code: **File → Open Folder → `ingestion_v2`** (una finestra con **solo** quella
   cartella). Terminale: **Terminal → New Terminal** (si apre dentro `ingestion_v2`).
2. Il blocco fa una copia di sicurezza (fuori da git, in Documenti) e dice se la cartella è in
   git, su quale ramo e quanti file sono già modificati.

```powershell
$ing = (Get-Location).ProviderPath; $zip = Join-Path ([Environment]::GetFolderPath("MyDocuments")) "ingestion_v2-prima-della-review.zip"
if ((Split-Path -Leaf $ing) -eq "ingestion_v2") { Get-ChildItem -Force | Where-Object { $_.Name -notin ".venv", ".pytest_cache", ".ruff_cache", ".mypy_cache" } | Compress-Archive -DestinationPath $zip -Force; "Copia di sicurezza fatta: " + (Test-Path $zip) } else { "FERMO: il terminale non è nella cartella ingestion_v2." }
$radice = git rev-parse --show-toplevel 2>$null; if ($radice) { "In git. Ramo: " + (git branch --show-current) + " · file già modificati qui: " + @(git status --short -- .).Count } else { "ingestion_v2 non è in git." }
```

- **Deve uscire:** `Copia di sicurezza fatta: True`, poi `ingestion_v2 non è in git.` oppure il
  ramo e il numero di file già modificati.
- **Mandami:** la foto.

3. Nella chat di Copilot **di questa finestra** (non quella del workspace con più cartelle:
   lì `#codebase` legge anche gli altri repository): **Agent**. **Niente «Allow all»:** approva i comandi uno alla volta.
   Rifiuta tutto quello che usa `aws`, `git commit`, `git push`, `git reset`, cancella file fuori
   dal codice o legge `data/`. **Letture fuori da `ingestion_v2`** («Allow reading file outside
   of workspace?»): **Skip**, tranne i `.py` di `app_cycle_validation_v2\src\cycle_validation\kb\`
   (come la v2 legge la conoscenza). Mai `eval\`, `runs\`, `data\`: lì ci sono testi veri.

### 7.2 Prompt A · Ricognizione, code review e correzioni

Le **decisioni** dentro il prompt sono le proposte di Claude (7-12): se una non ti va, cambiala
nel testo prima di incollarlo. Copia tutto il blocco nella chat di Copilot.

```text
#codebase Sei un revisore senior Python. Questa cartella è ingestion_v2: l'ingestion e l'indice della conoscenza che Cycle Validation v2 legge da S3. Devi dirmi come avviene l'ingestion e se è completa, fare una code review severa e poi correggere tu il codice, perché vada in QA. Lavora in tre fasi e non saltarne nessuna.

REGOLE PER TUTTO IL LAVORO
- Leggi AGENTS.md e CLAUDE.md della cartella, ma se dicono altro valgono queste regole.
- Non aprire e non citare data/, output pubblicati, testi dei manuali, PDF, file .env, secret. Nel rapporto niente nomi di bucket, account, ARN, host, regioni, id dei modelli, codici di manuali, serial o numeri DR: scrivi <bucket>, <prefisso>, <regione>, <modello>, <manuale>.
- Solo comandi locali: test, lint, controllo dei tipi, lettura del codice. Niente comandi aws, niente chiamate a S3 o ad altri servizi, niente git commit, git push o git reset.
- Ogni affermazione con percorso:riga. Se non sei sicuro scrivi «da verificare» e come verificarlo. Niente ipotesi presentate come fatti.

DECISIONI GIÀ PRESE (applicale, non chiedere)
- Modelli e regione: gli stessi di Cycle Validation v2, letti da variabili d'ambiente. Nel codice nessun valore, nemmeno come segnaposto; se una variabile manca, errore chiaro all'avvio con il suo nome.
- Permessi AWS: il ruolo esiste già. Scrivi solo la lista minima delle azioni IAM che il codice usa, per confrontarla. Niente s3:DeleteObject.
- Versioni scritte a metà dopo un errore: restano su S3 (il puntatore non le vede). All'inizio di un giro un blocco con scrittura condizionata (If-None-Match), così due giri con la stessa versione non scrivono insieme.
- Memoria: per ora va bene tenere tutto in memoria; misura il picco su un carico finto e scrivilo.
- Registro della spesa: una riga scritta a metà si salta con un avviso.
- DR identici: se ne tiene una copia sola. Issue EJ200 «02» e «2»: uguali nel confronto, scritte come nella fonte.
- Dipendenze: tutte fissate con == in pyproject.toml, con uv.lock.
- EJ200: la prima QA è solo civile. Il codice EJ200 resta, ma legge le fonti solo da S3 in AWS EU e non scrive mai testi o codici EJ200 su disco locale o nei log.
- Testo dal PDF: le parole spezzate a fine riga (OCR) si correggono nel lettore dei PDF, con test su testi finti; il formato dell'output non cambia.

FASE 1: RICOGNIZIONE (non modificare niente)
1. Come parte in QA e in produzione: punto di ingresso (SageMaker, avvio_sagemaker.ipynb, Lambda, Glue, script), Dockerfile, buildspec, chi lo lancia (a mano, pianificato, evento) e con quali argomenti.
2. Il flusso completo, passo per passo, con file:riga: da dove si leggono i PDF, tipo del documento, conversione in testo, divisione in task, schede, targhe, recommendation DR, catalogo EJ200, scrittura su S3, puntatore current.json. Per ogni passo: c'è, manca o è incompleto. Poi «Ingestion completa: sì/no» e cosa manca.
3. Configurazione: tutte le variabili d'ambiente e i file letti, con nome e file:riga. Quali valori sono scritti nel codice (regione, modelli, bucket, prefissi): solo il nome e il file:riga, mai il valore.
4. Modelli: quali modelli Bedrock usa e per quale passo, e da dove legge id e regione.
5. AWS: ogni chiamata AWS (servizio e azione), su quali percorsi (<bucket>/<prefisso>/...), con file:riga. Alla fine la lista minima delle azioni IAM.
6. EJ200: da dove legge i documenti, dove scrive, se scrive testi o codici EJ200 su disco locale o nei log.
7. Dipendenze e versione di Python; memoria e tempi (istanza, memoria, timeout del job, se scritti).

FASE 2: ANALISI (non modificare ancora niente)
Correttezza (la parte più importante). Cycle Validation v2 legge l'output così; verifica che il codice lo produca sempre esattamente così:
- <prefisso>/knowledge/civil/current.json = {"version": "...", "path": "v/<versione>/"}, scritto per ULTIMO, solo dopo che tutta la versione è scritta e controllata. Una versione già pubblicata non si riscrive mai.
- In v/<versione>/: manifest.json (per ogni documento key, file, lines, version, code, kind); documents/*.md (testo a righe, con <!-- page N --> a ogni pagina); tasks.json (manual = key del documento; line_start e line_end dentro il documento, con le stesse righe del .md); machine_tags.json (targhe con la funzione); process_sheets.json (edizione, trattamento, famiglie di motore); dr_recommendations.json (serial_number, conditions come lista di interi, procedure, reference, manual, tasks); uncertainty.json con "format": 1.
- Il tipo del documento lo decide la cartella (RDR, RN; EF si chiama RI).
- Con oltre il 10% di documenti in meno rispetto alla versione precedente, la pubblicazione si ferma.
- EJ200: knowledge/ej200/v/<versione>/ con catalog.json, uncertainty.json e i testi in <document_id>/<content_hash>.md.
Cerca in particolare: un rimando andato a capo preso come inizio di un task (caso vero: nel manuale motore delle pale stadio 7 la riga «TASK 70-42-00-350-002 (BLENDING AND REMOVAL OF HIGH METAL» è il seguito di «Refer to» della riga prima, ed è diventata in tasks.json un task dalla riga 162 alla fine del file, tagliando l'ispezione alla riga 161 a metà frase: una riga «TASK <codice>» apre un task solo se è un titolo, non se continua una frase o ha il titolo tra parentesi; e un codice del capitolo 70 non è un task di un manuale motore); righe spostate di 1 tra tasks.json e i .md; task che si sovrappongono o restano fuori; lo stesso task in due manuali; codici normalizzati in modi diversi (spazi, trattini, maiuscole); testo rovinato dall'OCR; eccezioni ingoiate; file scritti a metà e ripresa dopo un errore; liste S3 senza paginazione; encoding UTF-8, date e fusi orari.
In una copia parziale di questo codice erano stati trovati questi problemi: controlla se ci sono anche qui.
- uncertainty.json non scritto, né civile né EJ200.
- Titoli «72-00-01 REPAIR 001» e «CIR 72-00-01, REPAIR 002» non registrati come task; il task prima si allungava fin dentro la sezione dopo.
- Comandi che per EJ200 scrivono testi o codici su file locali.
- Puntatore spostato senza controllare che la versione sia completa; indice vuoto pubblicato se non c'era ancora un puntatore.
- Voce RDR «OTHER» confrontata con maiuscole diverse.
- Schede uguali per la v2 (X-1 e X1) che diventano due righe; doppioni EJ200 cercati con un codice diverso da quello della v2 (codice senza issue).
- Manuale indicato dal DR cercato solo per chiave esatta, mentre la v2 cerca anche per codice e alias.
- needs_review dei record persi.
- Errore inatteso stampato con il traceback (il messaggio di S3 può contenere bucket e chiavi): solo il tipo dell'errore.
- Condizioni DR: 1.9 diventava 1 e True diventava 1, in silenzio.
- Body letto da S3 non chiuso; prefisso aziendale vero in esempi e help; os.name che fa fallire mypy su Windows; funzioni private importate da altri moduli.
Qualità: codice morto (con la prova che non è usato, anche in modo indiretto); duplicazioni; funzioni troppo lunghe; nomi poco chiari; commenti sbagliati; valori fissi che devono stare in configurazione; log senza testo dei documenti né secret; test mancanti in ordine di rischio; dipendenze non fissate o inutili.
Rapporto della fase 2: tabella dei problemi (gravità Bloccante/Importante/Minore, file:riga, cosa, perché, correzione proposta); codice morto con la prova; comandi esatti di test, lint e tipi, lanciati, con il risultato «prima».

FASE 3: CORREZIONI (le fai tu)
- Applica le DECISIONI e correggi in quest'ordine: Bloccanti, Importanti, codice morto, Minori.
- Una correzione alla volta. Dopo ognuna rilancia test, lint e tipi. Se qualcosa si rompe, annulla quella correzione e scrivilo.
- Non cambiare il formato dell'output descritto sopra: la v2 lo legge così. Se una correzione lo cambierebbe, NON farla: scrivila tra i punti aperti.
- Non togliere codice usato in modo indiretto (punti di ingresso, notebook, Dockerfile, buildspec, configurazione, nomi letti da stringhe) senza la prova che non serve.
- Per ogni bug corretto, un test che senza la correzione fallisce.
- Commenti e docstring brevi e veri. Aggiorna README e docs/ quando cambia come si usa il codice.

RAPPORTO FINALE
- Come avviene l'ingestion, in 10 righe, e «Ingestion completa: sì/no» con cosa manca.
- I file cambiati, una riga ciascuno. Test, lint e tipi «prima» e «dopo».
- I problemi corretti e quelli lasciati aperti, con il motivo.
- La lista minima delle azioni IAM e le variabili d'ambiente da impostare nel job (solo i nomi).
- Checklist «Pronto per QA», ognuna con ✅/❌ e il motivo: test verdi; lint e tipi; configurazione solo da ambiente; permessi AWS minimi; pubblicazione atomica; rilanciare due volte non rompe niente; tempi e memoria; cosa succede se una sorgente non risponde.
- «Pronto per QA: sì/no», con i bloccanti. Poi le domande per me: solo quelle che il codice non può risolvere.
```

- **Deve uscire:** la ricognizione con «Ingestion completa: sì/no», la tabella dei problemi, le
  correzioni una alla volta, il rapporto finale con test, lint e tipi verdi «dopo».
- **Mandami:** le foto della ricognizione (punti 1 e 2), della tabella dei problemi e del
  rapporto finale. Se vedi un nome di bucket o un codice vero, coprilo prima della foto.

### 7.3 Prompt B · Controllo delle modifiche

Nella stessa chat, dopo il prompt A.

```text
Rileggi tutte le modifiche che hai fatto (senza commit). Per ogni file cambiato controlla:
- la modifica fa quello che il rapporto diceva, e niente di più;
- il formato dell'output (current.json, manifest.json, documents/*.md, tasks.json, machine_tags.json, process_sheets.json, dr_recommendations.json, uncertainty.json, catalog.json) è uguale a prima;
- nessun codice tolto è usato da qualche parte (cerca i riferimenti, anche come stringa e nel notebook);
- commenti e docstring sono veri;
- non ci sono valori aziendali, secret o testi dei manuali.
Se trovi un errore, correggilo e rilancia test, lint e tipi. Alla fine scrivi: file controllati, errori trovati e corretti, risultato di test, lint e tipi, e «Pronto per QA: sì/no».
```

- **Deve uscire:** l'elenco dei file controllati, test, lint e tipi verdi, «Pronto per QA».
- **Mandami:** la foto della fine.

### 7.3 bis Prompt C · Task falsi in `tasks.json` (dopo A e B, nella stessa chat)

Il 7-12 la 4.2 E ha trovato 5 task falsi su 28: ogni volta una riga «TASK <codice> (TITOLO» che
continua il «Refer to» della riga prima è stata presa come inizio di un task, e il task vero
prima di lei è finito a metà frase.

```text
Ho trovato un errore vero in tasks.json, che la code review non ha visto. In 5 casi su 28 una riga che comincia con «TASK <codice> (TITOLO …» è stata presa come inizio di un task, ma è il seguito di un rimando della riga prima, che finisce con «Refer to» o «Refer to the»: il task vero prima di lei finisce a metà frase e quello falso va fino alla fine del file. Casi: tre volte un codice 70-42-00-350-002 in tre manuali motore (dalla riga 162, 75 e 164 fino alla fine del file) e due volte 70-23-00-100-001 in due file di riparazione (righe 95-277 e 103-202).
1. Trova nel codice dove si decide l'inizio di un task e spiegami perché succede.
2. Correggi: una riga «TASK <codice>» apre un task solo se è un titolo vero (la riga prima non finisce con «Refer to», «per», una virgola o una parola a metà frase; il codice non è seguito da un titolo tra parentesi; in un manuale motore il codice è del suo capitolo, non del capitolo 70). Non cambiare il formato di tasks.json.
3. Aggiungi un test con questo caso (testo inventato, niente testi dei manuali) e uno che controlli che un titolo «TASK <codice>» vero apra ancora il task.
4. Rilancia test, lint e tipi. Scrivi: file cambiati, perché succedeva, i test aggiunti e il risultato.
```

- **Deve uscire:** dove nasceva l'errore, la correzione, i due test nuovi, test, lint e tipi
  verdi.
- **Mandami:** la foto della spiegazione e della fine. Poi la 7.4 come sempre.

### 7.4 Dopo

1. Guarda tu le modifiche file per file (Source Control, oppure confronto con la copia di
   sicurezza). Se una non ti convince, chiedi a Copilot di spiegarla o di annullarla.
2. Rimetti Copilot su **Ask**.
3. **Salvare le correzioni** (`ingestion_v2` è in git, ramo `pulizia-ingestion`, 7-12). Nel
   terminale di `ingestion_v2`, due blocchi. **Blocco 1** (prepara, non salva):

   ```powershell
   if ((git branch --show-current) -ne "pulizia-ingestion") { "FERMO: ramo sbagliato. Niente preparato." } else { git add -A -- .; git status --short -- .; git diff --cached --stat | Select-Object -Last 1 }
   ```

   - **Deve uscire:** righe `M`/`A`/`D` di codice, test e documenti; **niente** `.env`, `data/`,
     output, PDF, `.zip`, `.venv`. Se ne vedi: `git reset -q`, poi foto a Claude.

   **Blocco 2** (controlla da solo, poi commit e push sul ramo `pulizia-ingestion`):

   ```powershell
   $fuori = git diff --cached --name-only | Where-Object { $_ -notmatch '^ingestion_v2/' -or $_ -match '(^|/)(data|output|outputs|runs|\.venv)/|\.env$|\.zip$|\.pdf$' }
   if ((git branch --show-current) -ne "pulizia-ingestion") { "FERMO: ramo sbagliato. Niente salvato." } elseif ($fuori) { "FERMO: file da non salvare. Niente salvato:"; $fuori } else { git commit -q -m "ingestion_v2: code review e correzioni"; git push -u origin pulizia-ingestion; git log --oneline -1; git status -sb | Select-Object -First 1 }
   ```

   - **Deve uscire:** la riga del push, l'ultimo commit e `## pulizia-ingestion...origin/pulizia-ingestion`
     senza `[ahead ...]`.
   - **Mandami:** la foto della fine.
4. Le risposte alle domande del rapporto finale, poi i bloccanti rimasti; poi la nuova
   ingestion e qui la sezione 5 (blocchi A e B). **Deve uscire:** una `versione pubblicata`
   nuova, `kb-check` senza righe `Errore:`, nella lista dei manuali «mancano» e «task che
   mancano» più bassi.
