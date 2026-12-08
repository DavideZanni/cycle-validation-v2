# Lavorare sul PC aziendale

Cosa fare sul PC, un passo alla volta. Come funziona il programma: `DOCUMENTAZIONE.md`.
**Tu** lanci i blocchi e mandi la foto; **Claude** scrive il codice e dice il passo dopo;
**Copilot** sempre in **Ask** (su **Agent** solo per correggere l'ingestion, sezione 7).

## 0. Prima di iniziare

### 0.1 Le cartelle

VS Code è aperto su `ProgettoDocumenti` (sul Desktop) e il terminale parte da lì. Dentro ci
sono i repository aziendali. Ne servono due, in due repository diversi:

| Cartella | Ramo | Sezioni |
|---|---|---|
| `app_cycle_validation_v2` (accanto a `app_cycle_validation` e `buildspec.yml`) | `feature/cycle-validation-v2` | 2-6 |
| `ingestion_v2` (accanto a `indexing`) | `feature/ingestion-v2` | 7 |

**Prima di ogni blocco entra nella cartella giusta** con uno di questi due blocchi (la trovano
da soli; con `FERMO` niente è cambiato: foto a Claude).

**Entrare nella v2:**

```powershell
$c = @(Get-ChildItem "$HOME\Desktop\ProgettoDocumenti" -Directory -Depth 1 -Filter app_cycle_validation_v2)
if ($c.Count -eq 1) { Set-Location $c[0].FullName; "Sei nella v2, ramo " + (git branch --show-current) } else { "FERMO: cartelle app_cycle_validation_v2 trovate: " + $c.Count }
```

**Entrare nell'ingestion:**

```powershell
$c = @(Get-ChildItem "$HOME\Desktop\ProgettoDocumenti" -Directory -Depth 1 -Filter ingestion_v2 | Where-Object { git -C $_.FullName rev-parse --quiet --verify refs/remotes/origin/feature/ingestion-v2 2>$null })
if ($c.Count -eq 1) { Set-Location $c[0].FullName; "Sei in ingestion_v2, ramo " + (git branch --show-current) } else { "FERMO: cartelle ingestion_v2 con il ramo feature/ingestion-v2 trovate: " + $c.Count }
```

- **Deve uscire:** `Sei nella v2, ramo feature/cycle-validation-v2` oppure `Sei in
  ingestion_v2, ramo feature/ingestion-v2` (prima della 7.3 può essere `pulizia-ingestion`).

### 0.2 Come si lancia un blocco

VS Code → **Terminal → New Terminal** → entra nella cartella (0.1) → copia il blocco,
**Ctrl+V**, **Invio** → aspetta → guarda **Deve uscire** → manda la foto di **Mandami**.

**Regole:** Copilot su **Ask** (Agent solo nella sezione 7). Mai foto di
`runs\mutazioni\errori.yaml`, `data\errori-nascosti.yaml`, `data\nascosti\`, `report.md`,
`prestazioni.md` interi, `transcripts`, `runs\manuali-da-ingestionare.txt`, `data\pc.env`. Nei
messaggi niente codici veri (impronte, numeri di operazione, M1, M2…). Mai `--force`. I
blocchi non si cambiano, tranne i valori indicati.

| Cosa vedi | Cosa fare |
|---|---|
| `Token has expired`, `SSO session`, `costo 0.00 $` | `aws sso login`, rilancia (e riavvia «CV v2») |
| `SELF_SIGNED_CERT_IN_CHAIN`, `unable to get local issuer certificate` | la riga qui sotto, poi rilancia |
| `FERMO: ...` | niente è cambiato: leggi il motivo, correggi, rilancia |
| `failed` nei test, `Errore` in rosso, terminale fermo da minuti | fermati (**Ctrl+C**) e foto a Claude |

```powershell
$env:NODE_EXTRA_CA_CERTS = (Get-ChildItem "$HOME\Desktop\ProgettoDocumenti" -Depth 2 -Filter zscaler.pem | Select-Object -First 1).FullName; $env:AWS_CA_BUNDLE = $env:NODE_EXTRA_CA_CERTS
```

---

## 1. Checklist: cosa fare adesso

**Obiettivo (9-12):** ingestion v2 e Cycle Validation v2 in `develop`. Un punto alla volta, in
ordine; il numero tra parentesi è il paragrafo con il blocco. Prima di ogni blocco entra nella
cartella giusta (0.1).

✅ Fatti l'8-12: un solo ramo `feature/ingestion-v2` (7.3); v2 aggiornata e salvata (2.1, 2.2);
il collega ha finito sul ramo `feature/cycle-validation-v2`. Le prove dal frontend in locale
sono fatte: si rifanno in QA (punto 7, deciso dall'utente).

**A. Ingestion in `develop`** (cartella `ingestion_v2`)

- [x] ✅ **1. Prompt G** (8-12): manca il buildspec, il Dockerfile va sistemato; su AWS non c'è
  niente.
- [x] ✅ **2. Prompt H** (8-12): buildspec nuovo, Dockerfile, policy senza `s3:DeleteObject`,
  documentazione; 2099 test verdi, ruff e mypy verdi; `docker build` non provato (sul PC non c'è
  Docker): la prima build vera è quella di CodeBuild.
- [ ] **3. Salvare** (7.2, blocchi 1 e 2). *Deve uscire:* nel blocco 1 righe solo sotto
  `ingestion_v2/` (`buildspec.yml`, `Dockerfile`, `.gitignore`, gli allegati delle policy, i
  documenti del deploy), **niente** `ca-certificates.crt`; nel blocco 2 la riga del push e niente
  `[ahead ...]`. *Mandami:* le due fini.
- [ ] **4. In `develop`** (7.5). *Mandami:* la fine.
- [ ] **4b. Deploy a mano su AWS** (7.6), quando vuoi. *Mandami:* una foto per passo.

**B. Cycle Validation v2 in `develop`** (cartella `app_cycle_validation_v2`)

- [ ] **5. Portare su `develop`** (6.1). *Deve uscire:* `## develop...origin/develop` senza
  `[ahead ...]`. *Mandami:* la fine.
- [ ] **6. Pipeline** (6.2): tutti i passi verdi, poi **Force new deployment** del servizio QA.
  *Mandami:* la pipeline e il servizio.
- [ ] **7. Prove dal frontend QA** (6.3 e sezione 4): il MOS più lungo (meno di 10 minuti), un
  DR con serial e condition, un file sbagliato («Modulo sbagliato»), storico e CSV. *Mandami:* le
  intestazioni e le righe con Error o Warning.
- [ ] **8. Una volta sola: togliere la storia vecchia** (6.1, «Una volta sola»). Prima dillo al
  collega: dopo deve riscaricare il ramo. *Mandami:* la fine.

**C. Dopo**

- [ ] **9. Grande ingestion:** mancano M4, M5, M6; a M3 un capitolo; a M1 3 task.
- [ ] **10. Sezione 5** (blocchi A, B, C e i controlli di 7.1), poi 3.3, 3.1 e 3.2. Dimmi quale
  conoscenza hai scelto.
- [ ] **11. Salvare** (2.2) e **QA** (punti 5-7).

---

## 2. Aggiornare e salvare

**Cartella:** `app_cycle_validation_v2` (0.1), come nelle sezioni 3-6.

### 2.1 Aggiornare il codice sul PC

**Quando:** ogni volta che Claude cambia qualcosa. Scarica il repository personale, toglie i
file che non ci sono più (`tolto: ...`), copia codice, test e documenti, lancia i test. **Non
tocca** `data/`, `runs/`, `eval/casi/aziendali/`, `Dockerfile`, `vendor/`, `app_backend.py` (del
collega) e `uv.lock` (lo rifà `uv` sul PC con la libreria vera di `vendor/`).

```powershell
$tmp = Join-Path $env:TEMP "cv2-aggiornamento"; Remove-Item -Recurse -Force $tmp -ErrorAction SilentlyContinue
git clone --quiet --depth 1 https://github.com/DavideZanni/cycle-validation-v2.git $tmp
if ($versione) { git -C $tmp fetch --quiet --depth 1 origin $versione; git -C $tmp checkout --quiet FETCH_HEAD; "versione: " + (git -C $tmp rev-parse --short HEAD) }
$qui = (Get-Location).ProviderPath; $mirror = "src", "tests", "prompts", "eval\varianti", "examples"
$ok = (Test-Path "$tmp\src\cycle_validation\pipeline.py") -and ((Split-Path -Leaf $qui) -eq "app_cycle_validation_v2"); if (-not $ok) { "FERMO: download non riuscito o terminale non nella cartella app_cycle_validation_v2. Niente cambiato." }
if ($ok) { $tolti = @(foreach ($d in $mirror) { if (Test-Path $d) { Get-ChildItem $d -Recurse -File | Where-Object { $_.FullName -notmatch '\\__pycache__\\' -and -not (Test-Path -LiteralPath (Join-Path $tmp $_.FullName.Substring($qui.Length + 1))) } } }) + @(Get-ChildItem docs -File -Filter *.md | Where-Object { -not (Test-Path -LiteralPath "$tmp\docs\$($_.Name)") }); $tolti | ForEach-Object { "tolto: " + $_.FullName.Substring($qui.Length + 1); Remove-Item -LiteralPath $_.FullName -Force } }
if ($ok) { foreach ($d in $mirror) { robocopy "$tmp\$d" $d /MIR /XD __pycache__ /NFL /NDL /NJH /NJS /NP | Out-Null }; foreach ($d in "docs", "config") { robocopy "$tmp\$d" $d /E /NFL /NDL /NJH /NJS /NP | Out-Null } }
if ($ok) { Copy-Item "$tmp\requirements.txt", "$tmp\pyproject.toml", "$tmp\README.md", "$tmp\.gitignore" . -Force; Copy-Item "$tmp\eval\errori-noti.yaml", "$tmp\eval\campagna.yaml" eval -Force }
if ($ok) { Remove-Item -Recurse -Force eval\casi\sintetici, eval\modelli -ErrorAction SilentlyContinue; Get-ChildItem src, tests -Recurse -Directory -Filter __pycache__ | Remove-Item -Recurse -Force; Remove-Item -Recurse -Force .pytest_cache, .mypy_cache, .ruff_cache -ErrorAction SilentlyContinue }
if ($ok) { Set-Content .python-version "3.14" -Encoding ascii }
Remove-Item -Recurse -Force $tmp -ErrorAction SilentlyContinue; Remove-Variable versione -ErrorAction SilentlyContinue
if ($ok) { uv run pytest -q }
```

Di solito scarica l'ultima versione. Solo se un passo lo dice, prima si scrive `$versione` (un
commit preciso; il blocco poi la dimentica).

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

✅ Fatte il 7-12: login, civile, EJ200, chat e i cicli «con errori». Restano:

1. **Il ciclo MOS più lungo:** risultato in meno di **10 minuti**.
2. **DR:** «è un DR?» **sì**; serial e condition dalla stampa (dopo «APPLY ON S/N») oppure
   **`-`**, o presi da `dr_recommendations.json`. Esito DR: OK = `Repair`; Error «nessuna
   corrispondenza» = serial o condition senza recommendation; Info azzurro «Riparazione non
   prevista dal DR» = `Reject` o `Accept as is`.
3. **File sbagliato:** un DR scegliendo MOS → «Modulo sbagliato».
4. **Storico:** riapri una chat, rinominala, cancellala. **Download** del CSV.
5. **Log del caricamento** (nuovi, 7-12): a ogni caricamento, nel terminale di «CV v2» (pannello
   in basso, **DEBUG CONSOLE** o **TERMINAL**), righe `Ciclo <8 caratteri>: 0/4 caricamento
   ricevuto`, `1/4 letto: pagine …`, `2/4 estratte N operazioni`, `3/4 controlli finiti: …`,
   `4/4 fine: run …, stato …, esiti …, costo …`. Se qualcosa va storto: `FALLITA dopo N s:
   <motivo>`, e la riga prima dice a che passo. Fai anche la prova 3 (file sbagliato): deve
   uscire `FALLITA … WrongModuleError`. Le 8 lettere sono l'impronta del file, non il nome.

**Mandami:** l'intestazione dei risultati di ogni prova e le righe `Ciclo …` del terminale di
«CV v2» (dall'`0/4` al `4/4` o al `FALLITA`). Nelle righe c'è anche il tuo `[sso: …]`: va bene
in foto, io non lo ripeto. Se qualcosa non va: foto del frontend e del log.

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

**D. Confronta.** Per ogni operazione: errore vero sì/no; trovato dalla v2 (Error o Warning
`[da guardare]`)? e dalla v1? Un Error dove non c'è errore è un **falso errore**: il più grave.

- **Mandami:** una riga per operazione, con il **numero** e `errore` o `ok`; per gli errori il
  **tipo** in parole semplici (lingue, targa, task, scheda, rimando, manuale, DR), **senza
  codici**. Per esempio: `060 errore: lingue · v2 sì · v1 no`.

---

## 5. Dopo una nuova ingestion

**Quando:** dopo aver caricato manuali nuovi nella conoscenza civile. **In ordine:** blocchi A,
B e C, archiviare le prove (3.3), cicli veri (3.1), una prova della base sul grande (3.2).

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

**C. Task falsi nell'indice** (gratis): un codice del capitolo 70 dentro un manuale motore, o
un altro codice dentro un SPM (MG155; il 7-12 erano 5 su 28).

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

- **Deve uscire:** `Task sospetti: 0 su N`. Se no, fino a 40 righe (codice, righe, file).
- **Mandami:** la foto.

---

## 6. QA

QA è l'ambiente di prova dell'azienda (ramo `develop`). Quando la v2 arriva su `develop`, la
pipeline costruisce il Docker della v2 (il buildspec punta già alla v2) e QA passa alla v2.
**Su `main` passa anche la produzione:** solo dopo una prova QA riuscita.

**6.0 Preparare la QA** (fatto il 7-12): solo se Claude dice che `qa` è cambiato, poi Salvare.

```powershell
uv run cycle-validation qa --conoscenza-civile "Manufacturing AI/ingestion-v2-test-qa-output/knowledge/civil/current.json"
```

- **Deve uscire:** `Tabella del PC (data/pc.env): uguale a quella della v1.` (se «diversa»:
  fermati, foto a Claude), `buildspec: percorsi spostati sulla v2: N.`, `Dockerfile scritto
  (valori aziendali coperti):`, nessun `Errore`.
- **Mandami:** la foto.

**6.1 Portare la v2 su `develop`** (dopo Salvare 2.2, push fatto). Controlla tutto e con un
problema scrive `FERMO` senza cambiare niente; poi merge **squash** del ramo feature in
`develop` (un solo commit, senza la storia), push, e riporta `develop` nel ramo feature. Con
conflitti annulla la merge.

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

**Una volta sola, dopo la prima merge squash riuscita: togliere la storia vecchia** (i commit
vecchi del ramo feature hanno ancora COPILOT, MEMORIA e gli altri documenti). Solo quando il
collega ha finito e lo sa: dopo deve riscaricare il ramo (`git fetch` e `git reset --hard
origin/feature/cycle-validation-v2`). Il blocco controlla che la v2 su `develop` sia uguale a
quella del ramo feature, poi rifà partire il ramo feature da `develop`. I file sul PC non cambiano.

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
- **Dopo la pipeline verde:** il buildspec non aggiorna il servizio ECS (Prompt G, 8-12): la
  nuova immagine `latest` parte solo con un nuovo deploy. Nella console ECS: cluster → servizio
  della cycle validation QA → **Update** → **Force new deployment**; aspetta che il task nuovo
  sia *Running*.
- **Mandami:** la foto della pipeline verde e del servizio con il task nuovo.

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

Nei blocchi c'è la conoscenza di prova: dopo la grande ingestion Claude cambia il puntatore qui.

---

## 7. Ingestion (`ingestion_v2`)

**Cartella:** `ingestion_v2` (0.1). **Ramo:** `feature/ingestion-v2`; ci lavori solo tu, poi va
in `develop` (7.5). ✅ Fatte (7-12 e 8-12): code review e correzioni (prompt A-F); un solo ramo
(7.3, 8-12: `pulizia-ingestion` cancellato).

**Copilot:** su **Ask**. Solo per una correzione: **Agent**, in una finestra nuova con **solo**
`ingestion_v2` (File → Open Folder), **niente «Allow all»**; poi salvare (7.2) e di nuovo **Ask**.

### 7.1 Dopo la prossima ingestion

Sezione 5: nel blocco C `Task sospetti: 0 su N`; nel blocco B «task che mancano» **non deve
salire** (se sale, la correzione ha tolto anche task veri: foto a Claude). Il primo giro pubblica
una versione nuova anche se i dati non cambiano (due file nuovi): è normale.

### 7.2 Salvare le correzioni

Ogni volta che Copilot cambia qualcosa. Due blocchi.

**Blocco 1** (prepara, non salva):

```powershell
if ((git branch --show-current) -ne "feature/ingestion-v2") { "FERMO: ramo sbagliato. Niente preparato." } else { git add -A -- .; git status --short -- .; git diff --cached --stat | Select-Object -Last 1 }
```

- **Deve uscire:** righe `M`/`A`/`D` di codice, test e documenti; **niente** `.env`, `data/`,
  output, PDF, `.zip`, `.venv`. Se ne vedi: `git reset -q`, poi foto a Claude.

**Blocco 2** (controlla, poi commit e push):

```powershell
$fuori = git diff --cached --name-only | Where-Object { $_ -notmatch '^ingestion_v2/' -or $_ -match '(^|/)(data|output|outputs|runs|\.venv)/|\.env$|\.zip$|\.pdf$' }
if ((git branch --show-current) -ne "feature/ingestion-v2") { "FERMO: ramo sbagliato. Niente salvato." } elseif ($fuori) { "FERMO: file da non salvare. Niente salvato:"; $fuori } else { git commit -q -m "ingestion_v2: correzioni"; git push -u origin feature/ingestion-v2; git log --oneline -1; git status -sb | Select-Object -First 1 }
```

- **Deve uscire:** la riga del push, l'ultimo commit e
  `## feature/ingestion-v2...origin/feature/ingestion-v2` senza `[ahead ...]`.
- **Mandami:** la foto della fine.

### 7.3 Un solo ramo: `feature/ingestion-v2`

Porta `feature/ingestion-v2` avanti fino a `pulizia-ingestion` (solo in avanti, senza merge), lo
manda, resta su `feature/ingestion-v2` e cancella `pulizia-ingestion` (sul PC e su GitHub). Va
bene da tutti e due i rami. Se è già fatto scrive `Già fatto`. Con un problema scrive `FERMO`
e non cambia niente.

```powershell
git fetch --quiet --prune origin
$ramo = git branch --show-current; $sporchi = git status --porcelain --untracked-files=no
$p = git rev-parse --quiet --verify refs/remotes/origin/pulizia-ingestion; $loc = git rev-parse --quiet --verify refs/heads/pulizia-ingestion
if (-not $p) {
  "Già fatto: pulizia-ingestion non c'è più su GitHub."
} elseif ($ramo -notin "pulizia-ingestion", "feature/ingestion-v2") {
  "FERMO: sei sul ramo '$ramo'. Niente cambiato."
} elseif ($sporchi) {
  "FERMO: file modificati non salvati: prima 7.2. Niente cambiato."
} elseif ($loc -and $loc -ne $p) {
  "FERMO: pulizia-ingestion sul PC è diverso da GitHub: foto a Claude. Niente cambiato."
} elseif ((git rev-list --count origin/pulizia-ingestion..origin/feature/ingestion-v2) -ne "0") {
  "FERMO: feature/ingestion-v2 ha commit che pulizia-ingestion non ha: foto a Claude. Niente cambiato."
} else {
  git checkout --quiet feature/ingestion-v2
  if ((git rev-list --count origin/feature/ingestion-v2..HEAD) -ne "0") {
    "FERMO: feature/ingestion-v2 sul PC ha commit non mandati: foto a Claude. Niente mandato."
  } else {
    git merge --quiet --ff-only origin/feature/ingestion-v2; git merge --ff-only origin/pulizia-ingestion
    if ($LASTEXITCODE -ne 0) {
      "FERMO: non si sposta in avanti: foto a Claude. Niente mandato."
    } else {
      git push origin feature/ingestion-v2
      if ($LASTEXITCODE -eq 0) { if ($loc) { git branch -d pulizia-ingestion }; git push origin --delete pulizia-ingestion }
    }
  }
}
git log --oneline -1; git status -sb | Select-Object -First 1
```

- **Deve uscire:** `Fast-forward`, la riga del push, `Deleted branch pulizia-ingestion`,
  `[deleted] pulizia-ingestion` (oppure solo `Già fatto`), poi l'ultimo commit e
  `## feature/ingestion-v2...origin/feature/ingestion-v2` senza `[ahead ...]`.
- **Con `FERMO` o push rifiutato:** non insistere, niente `--force`: foto a Claude.
- **Mandami:** la foto della fine.

### 7.4 Prompt H · Buildspec e Dockerfile per il deploy (Copilot su **Agent**)

✅ Prompt G (8-12, risposta di Copilot): la cycle validation ha il buildspec nella radice del suo
repository (login a ECR, build, push con tag SHA e `latest`); la pipeline è creata su AWS; ECR, ECS,
ruoli e log sono in Terraform nel repository dell'infrastruttura. Per `ingestion_v2`: **manca il
buildspec**; il Dockerfile c'è ma va sistemato (versione di `uv`, immagini base, certificati);
task definition e policy ci sono solo come allegati JSON (la policy ha ancora `s3:DeleteObject`,
manca KMS); nel repository dell'infrastruttura non c'è niente. È un giro che parte e finisce:
su ECS un **task** (Run new task, poi EventBridge Scheduler), non un servizio. Il deploy su AWS e
nel repository dell'infrastruttura lo fa l'utente a mano (7.6).

**Il prompt** (Copilot su **Agent** nella finestra con **solo** `ingestion_v2`, niente «Allow
all»; dopo: 7.2 e di nuovo **Ask**):

```text
Lavora solo dentro ingestion_v2. Obiettivo: dopo la merge in develop una build CodeBuild costruisce l'immagine di ingestion_v2 e la manda in ECR. Pipeline, ECR, ruoli e task definition su AWS li faccio io a mano.
1. Crea ingestion_v2/buildspec.yml sul modello del buildspec della cycle validation: installa uv, lancia i test (se uno fallisce la build si ferma), login a ECR, docker build con ingestion_v2/Dockerfile, push con tag SHA corto e latest. Account, regione e nome del repository ECR solo da variabili d'ambiente di CodeBuild: nessun valore scritto nel file. La build parte dalla radice del repository: i percorsi devono funzionare da lì.
2. Dockerfile: versione di uv che legge l'uv.lock di adesso, la stessa usata in locale; immagini base da public.ecr.aws come la cycle validation; certificati aziendali copiati come fa la cycle validation. Se sul PC c'è Docker prova docker build, se no scrivilo.
3. Allegati del deploy: nella policy del ruolo del task togli s3:DeleteObject e aggiungi kms:Decrypt e kms:GenerateDataKey (risorse come segnaposto, niente valori veri); log a 14 giorni come la cycle validation.
4. Documentazione: aggiorna il paragrafo 10 di DOCUMENTAZIONE_TECNICA_INGESTION_V2.md e DEPLOY_QA.md con i passi del deploy a mano: pipeline da develop con buildspec ingestion_v2/buildspec.yml, ECR, ruoli, task definition, primo giro con Run new task sul cluster esistente, secondo giro che deve saltare tutti i file.
5. Lancia test, lint e controllo dei tipi del progetto: tutto verde. Non fare commit.
Alla fine scrivi: file cambiati, comandi lanciati con l'esito, e "Pronto per develop: sì/no". Niente valori aziendali, account o nomi di bucket.
```

- **Deve uscire:** l'elenco dei file cambiati, test verdi, `Pronto per develop: sì`.
- **Mandami:** la foto della fine della risposta.

### 7.5 Portare `feature/ingestion-v2` in `develop`

**Solo dopo** il Prompt H salvato con la 7.2.
Come la 6.1: controlla tutto (con un problema `FERMO`, niente cambiato), merge **squash** in
`develop` (un solo commit), push, poi riporta `develop` nel ramo. Con conflitti annulla la
merge. Finché la pipeline dell'ingestion non esiste (7.6), il push su `develop` non fa partire niente.

```powershell
git fetch --quiet origin develop feature/ingestion-v2
$avanti = git rev-list --count origin/feature/ingestion-v2..HEAD; $sporchi = git status --porcelain --untracked-files=no
$fuori = git diff --name-only origin/develop...origin/feature/ingestion-v2 | Where-Object { $_ -notmatch '^ingestion_v2/' }
if ((git branch --show-current) -ne "feature/ingestion-v2") {
  "FERMO: non sei su feature/ingestion-v2. Niente cambiato."
} elseif ($avanti -ne "0" -or $sporchi) {
  "FERMO: commit non mandati o file non salvati: prima 7.2. Niente cambiato."
} elseif ($fuori) {
  "FERMO: la merge porterebbe file fuori da ingestion_v2. Niente cambiato:"; $fuori
} else {
  git checkout --quiet develop; git merge --quiet --ff-only origin/develop
  if ($LASTEXITCODE -ne 0) {
    git checkout --quiet feature/ingestion-v2; "FERMO: develop sul PC ha commit che GitHub non ha. Niente cambiato."
  } else {
    git merge --squash origin/feature/ingestion-v2
    if ($LASTEXITCODE -ne 0) {
      git reset --quiet --merge; git checkout --quiet feature/ingestion-v2; "FERMO: conflitti con develop, merge annullata. Niente cambiato."
    } else {
      git diff --cached --quiet
      if ($LASTEXITCODE -eq 0) {
        git checkout --quiet feature/ingestion-v2; "Niente da portare: develop ha già questa ingestion."
      } else {
        git commit --quiet -m "ingestion_v2: aggiornamento da feature/ingestion-v2"
        git push origin develop; git log --oneline -1; git status -sb | Select-Object -First 1
        git checkout --quiet feature/ingestion-v2; git merge --quiet --no-edit develop; git push --quiet origin feature/ingestion-v2
      }
    }
  }
}
```

- **Deve uscire:** `Squash commit -- not updating HEAD` (o `Automatic merge went well`), la riga
  del push verso `develop`, l'ultimo commit (`ingestion_v2: aggiornamento da
  feature/ingestion-v2`) e `## develop...origin/develop` senza `[ahead ...]`. Alla fine il
  terminale è di nuovo su `feature/ingestion-v2`.
- **Con `FERMO` o push rifiutato:** non insistere, niente `--force`: foto a Claude.
- **Mandami:** la foto della fine.

### 7.6 Il deploy a mano su AWS (lo fai tu)

Dopo la 7.5. Nella console AWS (`eu-south-1`) e nel repository dell'infrastruttura. Ogni passo:
foto a Claude quando è fatto (copri account e nomi).

1. **ECR:** il repository dell'immagine dell'ingestion (controlla se c'è già).
2. **Pipeline:** CodePipeline + CodeBuild dal ramo `develop`, buildspec `ingestion_v2/buildspec.yml`,
   variabili d'ambiente `AWS_ACCOUNT_ID`, `AWS_REGION`, `ECR_REPO_NAME` (se ne manca una la build si
   ferma) e modalità **Privileged** attiva (se no `docker build` non parte). Il primo build è la
   prima prova vera dell'immagine: se è rosso, foto delle ultime righe del log.
3. **Ruoli e log:** ruolo del task con la policy dell'allegato (**senza** `s3:DeleteObject`, con
   KMS), ruolo di esecuzione, log group a 14 giorni.
4. **Task definition:** dall'allegato JSON, con le variabili obbligatorie (anche
   `INGESTION_MODEL_REGION`, che deve iniziare con `eu-`).
5. **Primo giro:** «Run new task» sul cluster già esistente (quello della cycle validation),
   seguendo `DEPLOY_QA.md`. Poi un **secondo giro**: deve saltare tutti i file.
6. **Solo dopo l'approvazione:** EventBridge Scheduler e immagine di produzione da `main`.

