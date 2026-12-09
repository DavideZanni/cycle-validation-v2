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
  ingestion_v2, ramo feature/ingestion-v2`.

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

Un punto alla volta. Il numero tra parentesi è il paragrafo con i passi. Prima di ogni blocco
entra nella cartella giusta (0.1).

**A. Ingestion** (cartella `ingestion_v2`)

- [x] ✅ Buildspec, Dockerfile e policy pronti e salvati (8-12, commit `ac34df4`).
- [x] ✅ Prompt I (7.3) e Prompt J (7.2b) fatti l'8-12 sera.
- [x] ✅ Unione salvata nel ramo (7.2b, `d6edede`) e ingestion in `develop` (7.2, `a5e00b7`),
  8-12 sera.
- [x] ✅ Cosa c'è su AWS (7.4, 8-12 sera): vedi 7.3.
- [x] ✅ Prompt K (9-12): le cartelle QA sono già scelte e coincidono ovunque (7.3).
- [ ] **3. Controllo cartelle e task definition** (7.3, blocco di sola lettura). *Mandami:* la
  foto di tutto.
- [ ] **4. Pipeline, immagine in ECR, primo giro su ECS** (7.5), dopo il punto 3. *Mandami:* una
  foto per passo.

**B. Cycle Validation v2** (cartella `app_cycle_validation_v2`) — 9-12

- [x] ✅ Aggiornare (2.1) fatto il 9-12 (`requirements.txt` senza le condizioni inutili).
- [x] ✅ Copilot ha spostato le variabili nel secret (9-12); il repository personale ora fa lo
  stesso.
- [x] ✅ Secret QA aggiornato (9-12, 6.0 passo 3), con le chiavi del modello `CV_*`.
- [x] ✅ Aggiornare (2.1) fatto il 9-12 pomeriggio: test passati.
- [x] ✅ Passi 2b e 2c (9-12): il commit `3d33f42` (Copilot su Agent, già sul server) ha
  **cancellato tutta la cartella della v1** (98 file, anche il `.whl` e il certificato).
- [ ] **5. Rimettere la v1** (6.0, passo 2d): un commit nuovo che la riprende dal commit prima,
  poi il push. *Mandami:* la foto.
- [ ] **5b. `qa`** (6.0, passo 2), dopo il 5. *Mandami:* la foto.
- [ ] **6. Frontend:** quello sul PC è fermo da 5 settimane e usa le rotte vecchie
  (`flow/start`, `conversation`), che la v2 non ha più dalle modifiche del collega (7-12 sera).
  Serve il frontend del collega che chiama `validation` (4.0). **Da decidere dall'utente:**
  chiedere al collega dov'è. Poi 6.0 passo 4. *Mandami:* la riga `Macchine attive` e la
  risposta del frontend.
- [ ] **7. Salvare** (2.2). *Mandami:* la fine del blocco 2.
- [ ] **8. In `develop`** (6.1), solo dopo il 6: se il frontend di QA usa ancora le rotte
  vecchie, con la v2 in QA non funziona niente (come in locale). *Mandami:* la fine.
- [ ] **9. Pipeline e nuovo deploy** (6.2). *Mandami:* la pipeline verde e il servizio.
- [ ] **10. Prove dal frontend QA** (6.3). *Mandami:* le intestazioni e le righe con Error o
  Warning.
- [ ] **11. Togliere la storia vecchia** (6.4), dopo averlo detto al collega. *Mandami:* la fine.

**C. Dopo**

- [ ] **12. Grande ingestion:** mancano M4, M5, M6; a M3 un capitolo; a M1 3 task. Poi 7.6.
- [ ] **13. Sezione 5**, poi 3.3, 3.1 e 3.2. Dimmi quale conoscenza hai scelto.
- [ ] **14. Salvare** (2.2) e **QA** (punti 8-10).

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

**4.0 Quale frontend gira in locale** (sola lettura). La v2 ha solo `validation`, sessioni e
feedback; le rotte vecchie della v1 (`flow/start`, `conversation`) non ci sono. Se nel log
di «CV v2» escono 404 su `flow/start` o `conversation`, il frontend è quello vecchio. Nel
terminale entra nella cartella del frontend (quella di `app_frontend` in Run and Debug), poi:

```powershell
git branch --show-current; git log -1 --format="%h %cr"; git status -sb | Select-Object -First 1
"rotte vecchie (flow/start): " + @(Get-ChildItem src -Recurse -File | Select-String "flow/start" -List).Count + " file"
"rotta nuova (/validation): " + @(Get-ChildItem src -Recurse -File | Select-String "/validation" -List).Count + " file"
```

- ✅ Fatto il 9-12: ramo `develop`, ultimo commit di 5 settimane fa, tutti e due i conteggi 0
  (gli indirizzi sono scritti in un altro modo, o il codice non è in `src`).

*Secondo blocco* (sola lettura), sempre nella cartella del frontend: cerca le parole in tutti i
file di codice (non in `node_modules`) e mostra i rami del server più recenti.

```powershell
$f = Get-ChildItem . -Recurse -File -Include *.ts,*.tsx,*.js,*.jsx -ErrorAction SilentlyContinue | Where-Object { $_.FullName -notmatch '\\(node_modules|dist|build|\.git)\\' }
"file letti: " + $f.Count; foreach ($p in "cycle_validation", "flow", "conversation", "/validation", "scope") { $p + ": " + @($f | Select-String $p -SimpleMatch -List).Count + " file" }
@($f | Select-String "cycle_validation" -SimpleMatch -List) | ForEach-Object { $_.Path.Substring((Get-Location).Path.Length + 1) } | Select-Object -First 10
git branch -r --sort=-committerdate --format="%(refname:short)  %(committerdate:relative)" | Select-Object -First 8
"--- ultimi cambi di ramo qui:"; git reflog -8 --date=relative --format="%h %gd %gs"
```

- **Deve uscire:** quanti file ha letto, un conteggio per parola, fino a 10 file con
  `cycle_validation`, gli 8 rami del server cambiati più di recente, con la data, e gli ultimi
  cambi di ramo (`checkout: moving from ... to ...`, con quanto tempo fa).
- **Mandami:** la foto. Claude dice quale frontend usare.
- ✅ Fatto il 9-12: 53 file; `cycle_validation` in 3 file (sotto `app_frontend_react`), `flow`
  in 29, `conversation` in 10, `/validation` in 0, `scope` in 5. Sul server nessun ramo
  recente oltre a `develop` (5 settimane fa). È il frontend delle rotte vecchie.

*Terzo blocco* (sola lettura), sempre nella cartella del frontend: file cambiati e non salvati,
modifiche messe da parte, ultimi cambi di ramo, e quale cartella avvia Run and Debug.

```powershell
"--- file cambiati:"; git status --short | Select-Object -First 20; "--- messi da parte:"; git stash list
"--- ultimi cambi di ramo:"; git reflog -8 --date=relative --format="%h %gd %gs"
"--- cartelle di Run and Debug:"; Get-ChildItem .., ..\.. -Filter launch.json -Recurse -Depth 2 -ErrorAction SilentlyContinue | Select-String '"cwd"' | ForEach-Object { $_.Line.Trim() }
```

- **Deve uscire:** le quattro parti (anche vuote). Due giorni fa il frontend chiamava
  `validation`: qui si vede se quelle modifiche sono sparite (file non più cambiati, un cambio
  di ramo di oggi) o se Run and Debug avvia un'altra cartella.
- **Mandami:** la foto.

**In locale:** VS Code → **Run and Debug** → **«CV v2»**; nel browser `http://localhost:3000`.
**In QA:** il frontend di QA. Costa qualche centesimo per ciclo. Vanno bene: un OK con «Da
guardare a mano: …» e i Warning `[da guardare]` o `[non controllabile]`.

1. **Il ciclo MOS più lungo:** risultato in meno di **10 minuti**.
2. **DR:** «è un DR?» **sì**; serial e condition dalla stampa (dopo «APPLY ON S/N») oppure
   **`-`**, o presi da `dr_recommendations.json`. OK = `Repair`; Error «nessuna corrispondenza»
   = serial o condition senza recommendation; Info azzurro = `Reject` o `Accept as is`.
3. **File sbagliato:** un DR scegliendo MOS → «Modulo sbagliato».
4. **Storico:** riapri, rinomina, cancella una chat. **Download** del CSV.
5. **Log** (in locale, terminale di «CV v2»; in QA, i log del servizio): righe `Ciclo <8
   caratteri>: 0/4 …` fino a `4/4 fine: …`, oppure `FALLITA dopo N s: <motivo>` (per il file
   sbagliato `FALLITA … WrongModuleError`).

**Mandami:** l'intestazione dei risultati e le righe `Ciclo …`. Il tuo `[sso: …]` nelle righe va
bene in foto, io non lo ripeto.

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

**6.0 Le variabili nel secret.** Nel `Dockerfile` resta solo `CV_ENV_SECRET`; tutto il resto
(macchine, puntatori, modello e regioni) sta nel secret di ambiente della v1.

- ✅ *Passo 1* (9-12): la v1 usa già `BEDROCK_MODEL_ID` (per gli embedding) e `MODEL_ID`: le
  chiavi del modello della v2 si chiamano `CV_BEDROCK_MODEL_ID`, `CV_BEDROCK_REGION`,
  `CV_TRANSCRIBE_MODEL_ID`.
- ✅ *Passo 3* (9-12): chiavi della v2 aggiunte al secret QA, senza `EJ200_VALIDATION_ENABLED`.
  **Le foto del secret: sempre con i valori coperti.**

*Passo 2, il Dockerfile* (dopo Aggiornare, nella cartella `app_cycle_validation_v2`). Rifà il
`Dockerfile` e `data\cv-env-secret.json` come li scrive il codice; poi cancella le copie del
file con i valori.

```powershell
Remove-Item config\settings.azienda.yaml -ErrorAction SilentlyContinue
uv run cycle-validation qa --conoscenza-civile "Manufacturing AI/ingestion-v2-test-qa-output/knowledge/civil/current.json" --conoscenza-ej200 "Manufacturing AI/ingestion-v2-test-qa-output/knowledge/ej200/current.json"
Remove-Item data\cv-env-secret.json -ErrorAction SilentlyContinue
git status --short
```

- **Deve uscire:** `Variabili per il secret di ambiente in data/cv-env-secret.json (valori non
  mostrati): MACHINES_SOURCE, REDSHIFT_DATABASE, MACHINES_QUERY, CIVIL_KNOWLEDGE_POINTER,
  EJ200_KNOWLEDGE_POINTER, CV_BEDROCK_MODEL_ID, ...` (gli stessi nomi del secret); nel
  Dockerfile stampato **una sola** riga `ENV CV_ENV_SECRET="…"` oltre a quelle di Python e dei
  certificati; in `git status` forse `M Dockerfile` e `D config/settings.azienda.yaml`.
- A mano: cancella anche il `cv-env-secret.json` che Copilot ha lasciato nella cartella
  principale (tasto destro → Elimina).
- **Mandami:** la foto.

*Passo 2b, se `qa` dice `No such file or directory: '..\\app_cycle_validation\\Dockerfile'`*
(sola lettura, nella cartella `app_cycle_validation_v2`). `qa` prende base, certificati e
libreria dal Dockerfile della v1, accanto alla v2: qui si guarda se c'è.

```powershell
"cartella v1: " + (Test-Path ..\app_cycle_validation); "Dockerfile v1: " + (Test-Path ..\app_cycle_validation\Dockerfile)
Get-ChildItem .. -Directory | Select-Object Name
Get-ChildItem ..\app_cycle_validation -File -ErrorAction SilentlyContinue | Select-Object Name
git log --oneline -3 --format="%h %cr %s" -- ../app_cycle_validation/Dockerfile
git branch --show-current; "--- ultimi cambi di ramo qui:"; git reflog -8 --date=relative --format="%h %gd %gs"
```

- **Deve uscire:** gli ultimi cambi di ramo con quanto tempo fa, `True`/`False` per cartella e Dockerfile della v1, le cartelle accanto alla
  v2, i file della v1, gli ultimi commit su quel Dockerfile, il ramo
  `feature/cycle-validation-v2`.
- **Mandami:** la foto. Claude dice come rifare `qa`; intanto niente Salvare.
- ✅ Fatto il 9-12: cartella e Dockerfile della v1 `False`; accanto alla v2 c'è solo `.github`;
  ultimo commit sul Dockerfile della v1: `3d33f42`, di oggi.

*Passo 2c* (sola lettura, nella cartella `app_cycle_validation_v2`): cosa ha fatto il commit
`3d33f42` e se è già sul server.

```powershell
git status -sb | Select-Object -First 1; "--- ultimi commit qui:"; git log --oneline -5 --format="%h %cr %s"
"--- ultimi commit sul server:"; git fetch --quiet origin feature/cycle-validation-v2; git log origin/feature/cycle-validation-v2 --oneline -3 --format="%h %cr %s"
"--- cosa ha cambiato 3d33f42:"; git show --stat=120 --format="%h %cr %s" 3d33f42 | Select-Object -Last 40
```

- **Deve uscire:** il ramo (con o senza `[ahead N]`), gli ultimi 5 commit, gli ultimi 3 sul
  server e l'elenco dei file di `3d33f42` con `+`/`-` (alla fine il totale).
- **Mandami:** la foto. Poi Claude dà il blocco che rimette la cartella della v1 (dal commit
  prima di `3d33f42`), senza toccare la storia.
- ✅ Fatto il 9-12: `3d33f42` è già sul server (prima: `3b2fcba` di 4 ore prima e `859e456`, il
  Salvare dell'8-12); ha cancellato i 98 file di `app_cycle_validation` (13429 righe) e
  cambiato file della v2 (`.gitignore`, `Dockerfile`, `settings.azienda.yaml`, documenti,
  `production.py`, `company.py`, `deploy.py`, test). Le modifiche della v2 le rifà l'Aggiornare
  con il codice di Claude.

*Passo 2d, rimettere la v1* (nella cartella `app_cycle_validation_v2`). Le prime righe
guardano e basta (cosa ha cambiato `3b2fcba`, se `cv-env-secret.json` è in git); poi, solo sul
ramo giusto, riprende la cartella della v1 dal commit prima di `3d33f42`, fa un commit nuovo
con solo quella cartella e il push. La storia non si tocca.

```powershell
"--- 3b2fcba:"; git show --stat=120 --format="%h %cr %s" 3b2fcba | Select-Object -Last 12; "--- cv-env-secret.json in git: " + [bool](git ls-files ../cv-env-secret.json)
$branch = git branch --show-current; if ($branch -ne "feature/cycle-validation-v2") { "FERMO: sei sul ramo '$branch'. Niente cambiato." } else { git checkout 3d33f42~1 -- ../app_cycle_validation; "Dockerfile v1: " + (Test-Path ..\app_cycle_validation\Dockerfile); "file della v1 rimessi: " + @(git diff --cached --name-only -- ../app_cycle_validation).Count; git commit --quiet -m "v1: rimessa la cartella app_cycle_validation (tolta per sbaglio in 3d33f42)" -- ../app_cycle_validation; git push origin feature/cycle-validation-v2; git log --oneline -1 --format="%h %s"; git status -sb | Select-Object -First 1 }
```

- **Deve uscire:** i file di `3b2fcba`; `cv-env-secret.json in git: False`; `Dockerfile v1:
  True`; `file della v1 rimessi: 98`; la riga del push; il commit `v1: rimessa la cartella ...`;
  `## feature/cycle-validation-v2...origin/feature/cycle-validation-v2` senza `[ahead ...]`.
- **Se esce `cv-env-secret.json in git: True`:** fermati e mandami la foto (il file con i
  valori è nel repository).
- **Mandami:** la foto.

*Passo 4, prova in locale* (Run and Debug, voce «CV v2», `DOCUMENTAZIONE.md` 13.7). Il secret
ora ha `MACHINES_SOURCE=diretta` e `REDSHIFT_DATABASE`: nel `launch.json` (voce «CV v2 (porta
8003)») una delle due:

- **Redshift dal PC** (la scelta del 9-12): `"MACHINES_SOURCE": "diretta"`, `REDSHIFT_HOST`,
  `REDSHIFT_PORT` e `REDSHIFT_DATABASE` di DBeaver, `"REDSHIFT_SSL": "no"`, niente
  `MACHINES_FILE`. L'host del secret dal PC non si raggiunge: senza `REDSHIFT_HOST` le
  macchine non si leggono.
- **File** (come prima): `"MACHINES_SOURCE": "file"`, `MACHINES_FILE` e `"REDSHIFT_DATABASE": ""`
  (copre quella del secret; senza, l'avvio si ferma con `una sola sorgente delle macchine`).

I puntatori e `EJ200_VALIDATION_ENABLED` nel `launch.json` non servono più: arrivano dal secret
(EJ200 sempre acceso). Poi valida un ciclo dal frontend.

- **Deve uscire:** nel terminale della v2, alla prima validazione, `Macchine attive: N lette in
  X s` (non `non lette`); nel frontend l'esito, non `Not Found`.
- **Mandami:** la riga `Macchine attive` e la foto del frontend. Le righe con host e porta
  **non** mandarle.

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

**6.2 La pipeline.** Il push su `develop` fa partire la pipeline di QA (come per la v1). Nella
console AWS (SSO, `eu-south-1`) apri la pipeline della cycle validation e aspetta che tutti i
passi siano verdi.

- **Deve uscire:** tutti i passi verdi. Nel log del build, dopo `pip check`: `No broken
  requirements found.`
- **Se un passo è rosso:** apri il log del passo e mandami la foto delle **ultime righe**
  (niente secret: se ne vedi uno, coprilo). Non rifare la merge.
- **Dopo la pipeline verde:** il buildspec non aggiorna il servizio ECS (visto l'8-12): la
  nuova immagine `latest` parte solo con un nuovo deploy. Nella console ECS: cluster → servizio
  della cycle validation QA → **Update** → **Force new deployment**; aspetta che il task nuovo
  sia *Running*.
- **Mandami:** la foto della pipeline verde e del servizio con il task nuovo.

**6.3 Le prove dal frontend QA.** Le prove della sezione 4 sul frontend di QA. In QA le targhe si
controllano davvero, dalla stessa tabella della v1.

- **Deve uscire:** risultati come in locale (A6 con condition 1: 1 Error sulla 060), targhe
  attive OK.
- **Mandami:** la foto dell'intestazione dei risultati e delle righe con Error o Warning.

**6.4 Una volta sola, dopo la prima merge squash riuscita: togliere la storia vecchia** (i commit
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

**6.5 Se la v2 in QA non parte o dà errori su tutti i cicli:** si torna alla v1, poi Salvare
(2.2) e di nuovo la merge su `develop` (6.1). Le chiavi della v2 nel secret possono restare.

```powershell
uv run cycle-validation qa --torna-alla-v1
```

Civile ed EJ200 sono sempre accesi tutti e due (9-12). Nei blocchi c'è la conoscenza di prova:
dopo la grande ingestion si cambiano i due puntatori nel secret e si fa **Force new deployment**
(6.2), senza Salvare.

---

## 7. Ingestion (`ingestion_v2`)

**Cartella:** `ingestion_v2` (0.1). **Ramo:** `feature/ingestion-v2` (ci lavori solo tu).
**Copilot:** su **Ask**; solo per una correzione **Agent**, in una finestra con **solo**
`ingestion_v2`, niente «Allow all»; poi 7.1 e di nuovo **Ask**.

L'ingestion è un **giro che parte e finisce**: su ECS è un **task** (lanciato a mano o a orari
fissi). L'infrastruttura su AWS l'ha creata **un altro team**: tu controlli l'immagine in ECR e
fai partire il deploy su ECS (7.5). I dettagli sono anche in `ingestion_v2/docs/DEPLOY_QA.md`.

### 7.1 Salvare le correzioni

Ogni volta che Copilot cambia qualcosa. **Blocco 1** (prepara, non salva):

```powershell
if ((git branch --show-current) -ne "feature/ingestion-v2") { "FERMO: ramo sbagliato. Niente preparato." } else { git add -A -- .; git status --short -- .; git diff --cached --stat | Select-Object -Last 1 }
```

- **Deve uscire:** righe `M`/`A`/`D` di codice, test e documenti; **niente** `.env`, `data/`,
  output, PDF, `.zip`, `.venv`, `ca-certificates.crt`. Se ne vedi: `git reset -q`, foto a Claude.

**Blocco 2** (controlla, poi commit e push):

```powershell
$fuori = git diff --cached --name-only | Where-Object { $_ -notmatch '^ingestion_v2/' -or $_ -match '(^|/)(data|output|outputs|runs|\.venv)/|\.env$|\.zip$|\.pdf$' }
if ((git branch --show-current) -ne "feature/ingestion-v2") { "FERMO: ramo sbagliato. Niente salvato." } elseif ($fuori) { "FERMO: file da non salvare. Niente salvato:"; $fuori } else { git commit -q -m "ingestion_v2: correzioni"; git push -u origin feature/ingestion-v2; git log --oneline -1; git status -sb | Select-Object -First 1 }
```

- **Deve uscire:** la riga del push e `## feature/ingestion-v2...origin/feature/ingestion-v2`
  senza `[ahead ...]`. **Mandami:** la fine.

### 7.2 Portare l'ingestion in `develop`

Controlla tutto (con un problema `FERMO`, niente cambiato), merge **squash** in `develop` (un
solo commit), push, poi riporta `develop` nel ramo. Con conflitti annulla la merge. Se la
pipeline dell'ingestion c'è, il push la fa partire (7.5).

```powershell
git fetch --quiet origin develop feature/ingestion-v2
$avanti = git rev-list --count origin/feature/ingestion-v2..HEAD; $sporchi = git status --porcelain --untracked-files=no
$fuori = git diff --name-only origin/develop...origin/feature/ingestion-v2 | Where-Object { $_ -notmatch '^ingestion_v2/' }
if ((git branch --show-current) -ne "feature/ingestion-v2") {
  "FERMO: non sei su feature/ingestion-v2. Niente cambiato."
} elseif ($avanti -ne "0" -or $sporchi) {
  "FERMO: commit non mandati o file non salvati: prima 7.1. Niente cambiato."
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
  feature/ingestion-v2`) e `## develop...origin/develop` senza `[ahead ...]`.
- **Con `FERMO` o push rifiutato:** non insistere, niente `--force`: foto a Claude.
- **Mandami:** la foto della fine.

### 7.2b Unire `develop` nel ramo

✅ Fatto l'8-12 sera (`d6edede`): tenuti i 4 commit di `develop` del 19-24 novembre e le
correzioni del ramo; `DEPLOY_QA.md` resta, tolti `CHECKLIST_DEPLOY_QA.md` e
`Guida_avvio_test_ingestion.md`. Poi 7.2 senza conflitti (`a5e00b7`).

### 7.3 Cosa sappiamo (Prompt I, 8-12)

- **Nei repository non c'è infrastruttura dell'ingestion:** solo gli allegati di
  `ingestion_v2/docs/` e un ticket all'altro team. Cosa esiste davvero su AWS lo dice la 7.4.
- **L'ingestion è un task, non un servizio:** si lancia con **Run task** (o a orari fissi). Un
  servizio la riaccenderebbe a ogni fine giro: giri continui e spesa.
- **Mai Stop a mano** su un giro acceso: il lucchetto resta preso 24 ore.
- **Orari fissi:** due (civile, ej200 completo), non tre: un giro con solo RDR si ferma
  (`drop_blocked`). Da dire all'altro team prima di accendere gli orari.
- La v2 QA legge il `current.json` civile dell'output QA ogni 5 minuti. Il primo giro su ECS
  salta quello che SageMaker ha già fatto.
- **7.4 (8-12 sera), account QA:** c'è il **repository ECR** dell'ingestion e un **cluster
  dedicato** all'ingestion (nome con `cycle-validation-ingestion`), vuoto: 0 servizi, 0 task.
  Nessun servizio dell'ingestion, nessun orario fisso dell'ingestion. Nel cluster comune c'è il
  servizio della cycle validation. **Pipeline e CodeBuild non sono nell'account QA**: stanno
  nell'account CI/CD (come per la cycle validation), quindi per vederle serve il login con
  quel profilo.

**Le cartelle (deciso dall'utente l'8-12):** in QA (immagine da `develop`) l'ingestion legge
il **campione di test QA** e scrive nell'**output di test QA**; in PROD si cambiano le cartelle
(si scelgono insieme). Le cartelle stanno nelle variabili della task definition, non nel codice.

**Prompt K (9-12):** le cartelle **QA sono già decise** e uguali in task definition degli
allegati, `batch.py`, notebook, policy e documenti:

- legge il **campione di test** (`…/ingestion-v2-test-qa/`): civil `DR`, `SP`, `SPM`, `TM`
  (ognuna `landing_area/`) e `RM/manuali/`; ej200 `RDR/raw/RDR - `, `RN/raw/RN/`, `RI/raw/EF/`;
- scrive nell'**output di test** (`…/ingestion-v2-test-qa-output/`). Il codice lo obbliga: con il
  campione l'output deve essere quello, altrimenti esce con codice 2 prima di toccare S3;
- la v2 legge `…/ingestion-v2-test-qa-output/knowledge/civil/current.json` (Dockerfile della v2,
  che arriva in `develop` con la 6.1). Una variabile nella task definition della v2 lo
  sovrascriverebbe: lo controlla il blocco qui sotto.

**PROD (più avanti, si sceglie insieme):** cambiano solo le variabili della task definition
(più nuove task definition e ruoli PROD). Possibilità: **A** output in `…/cv3/` (è già il
predefinito della v2, nessun cambio di codice; prima controllare che `cv3/` sia vuoto);
**B** un output PROD dedicato (serve la variabile del puntatore nella v2); **C** come B ma con
una regola nel codice come per il campione; **D** riusare l'output di test: **no** (mescola test
e produzione). Proposta di Claude: **A**. `landing_area/` in PROD fa partire anche altri job: si
legge soltanto.

**Blocco · Controllo cartelle e task definition** (sola lettura, dopo `aws sso login` con il
profilo **QA**). Chiede il nome del bucket senza mostrarlo.

```powershell
$r = "eu-south-1"; $b = Read-Host "Nome del bucket (non si vede)" -MaskInput; $q = "Manufacturing AI/ingestion-v2-test-qa"
function Conta($k) { $t = aws s3 ls "s3://$b/$k" --recursive --summarize --region $r 2>$null | Select-String "Total Objects"; if ($t) { ($t.ToString() -split ":")[-1].Trim() + " file" } else { "ERRORE (cartella inesistente, accesso negato o login scaduto)" } }
foreach ($p in "DR/landing_area/", "SP/landing_area/", "SPM/landing_area/", "TM/landing_area/", "RM/manuali/", "RDR/raw/RDR - ", "RN/raw/RN/", "RI/raw/EF/") { "campione " + $p + ": " + (Conta "$q/$p") }
"output di test: " + (Conta "$q-output/"); "puntatore civile: " + $(if (aws s3 ls "s3://$b/$q-output/knowledge/civil/current.json" --region $r 2>$null) { "c'è" } else { "manca" })
$tds = @((aws ecs list-task-definitions --region $r --status ACTIVE --query "taskDefinitionArns" --output text) -split "\s+" | Where-Object { $_ -match "ingestion|cycle-validation-task" } | Group-Object { ($_.Split('/')[-1] -split ':')[0] } | ForEach-Object { $_.Group | Sort-Object { [int](($_ -split ':')[-1]) } | Select-Object -Last 1 })
"Task definition (ultima versione): " + $tds.Count
foreach ($t in $tds) { "- " + $t.Split('/')[-1]; aws ecs describe-task-definition --task-definition $t --region $r --query "taskDefinition.containerDefinitions[0].[image, environment[?contains(name,'PREFIX') || contains(name,'POINTER') || name=='EJ200_VALIDATION_ENABLED'].[name,value]]" --output text }
```

- **Deve uscire:** per ogni cartella del campione un numero di file (non `ERRORE`), l'output di
  test, `puntatore civile: c'è` (se SageMaker ha già girato), poi le task definition
  dell'ingestion e della cycle validation con immagine e variabili delle cartelle. Se manca la
  task definition dell'ingestion: va chiesta all'altro team (7.5).
- **Mandami:** la foto di tutto (bucket e account non si vedono; i nomi li vedo io e non li
  ripeto).

### 7.4 Cosa gira adesso su AWS (blocco di sola lettura)

Nel terminale (qualsiasi cartella), dopo `aws sso login`. Se il login lo fai con `--profile`, prima
scrivi `$env:AWS_PROFILE = "<il profilo del login>"` (lo stesso nome). **Guarda e basta, non cambia
niente.**
Elenca nella regione `eu-south-1`: cluster ECS con servizi e task accesi, repository ECR, progetti
CodeBuild, pipeline e orari fissi (EventBridge Scheduler). Dell'account mostra solo le ultime 4
cifre. In `develop` non dovrebbero esserci servizi ECS dell'ingestion.

```powershell
$r = "eu-south-1"; $acc = aws sts get-caller-identity --query Account --output text; if (-not $acc) { "FERMO: prima aws sso login." } else { "Account: ...." + $acc.Substring($acc.Length - 4) }
$cl = @((aws ecs list-clusters --region $r --query "clusterArns" --output text) -split "\s+" | Where-Object { $_ }); "Cluster ECS: " + $cl.Count
foreach ($c in $cl) { $sv = @((aws ecs list-services --cluster $c --region $r --query "serviceArns" --output text) -split "\s+" | Where-Object { $_ }); $tk = @((aws ecs list-tasks --cluster $c --region $r --query "taskArns" --output text) -split "\s+" | Where-Object { $_ }); "- cluster " + $c.Split('/')[-1] + ": servizi " + $sv.Count + ", task accesi " + $tk.Count; foreach ($s in $sv) { $d = aws ecs describe-services --cluster $c --services $s --region $r --query "services[0].[serviceName,status,desiredCount,runningCount,taskDefinition]" --output text; $p = $d -split "\s+"; "    servizio " + $p[0] + ": " + $p[1] + ", voluti " + $p[2] + ", accesi " + $p[3] + ", " + $p[4].Split('/')[-1] } }
"Repository ECR:"; aws ecr describe-repositories --region $r --query "repositories[].repositoryName" --output text
"Progetti CodeBuild:"; aws codebuild list-projects --region $r --query "projects" --output text
"Pipeline:"; aws codepipeline list-pipelines --region $r --query "pipelines[].name" --output text
"Orari fissi (EventBridge Scheduler):"; aws scheduler list-schedules --region $r --query "Schedules[].[Name,State]" --output text
```

- **Deve uscire:** `Account: ....` con 4 cifre, il numero di cluster, per ogni cluster i servizi
  (voluti e accesi) e i task accesi, poi gli elenchi. Con `AccessDenied` su una riga: va bene,
  le altre righe servono lo stesso.
- **Mandami:** la foto di tutto (i nomi li vedo io e non li ripeto).

### 7.5 Dopo `develop`: immagine e primo giro

Console AWS con SSO, regione **`eu-south-1`**. Tu **non crei niente**: se manca un pezzo, foto a
Claude (va chiesto all'altro team). Nelle foto copri account e nomi di bucket.

1. **Pipeline:** il push su `develop` (7.2) la fa partire. Sta nell'account **CI/CD** (non in
   QA): entra con quel profilo. In **CodePipeline** aspetta che sia **tutta verde**. Rossa: foto delle
   ultime righe del log del build. Non parte o non c'è: foto a Claude.
2. **ECR** (account QA): repository con `cycle-validation-ingestion` nel nome. In cima
   un'**immagine di adesso** con il tag `latest`.
3. **ECS:** cluster dedicato all'ingestion (`cycle-validation-ingestion` nel nome).
   - **Se c'è un servizio dell'ingestion:** **non** fare Force new deployment. Foto a Claude.
   - Prima controlla che le variabili delle cartelle siano quelle scelte (punto 3 della
     checklist). Se la task definition non c'è: foto a Claude.
   - **Altrimenti:** *Task definitions* → quella dell'ingestion **civile** → **Deploy** → **Run
     task** sul cluster dell'ingestion (Fargate, subnet e security group dei job QA, niente IP pubblico). La
     task definition usa `:latest`, quindi prende l'immagine nuova.
   - Aspetta *Stopped* con **exit code 0** (1 = qualche file fallito; 2 = configurazione). Mai
     **Stop** a mano.
4. **Log (CloudWatch):** l'ultima riga ha `run_id`, i conteggi e la conoscenza `published` o
   `unchanged`; niente `AccessDenied`, `cost_cap` o errori KMS.

- **Mandami:** una foto per passo.

### 7.6 Dopo la prossima ingestion

Sezione 5: nel blocco C `Task sospetti: 0 su N`; nel blocco B «task che mancano» **non deve
salire** (se sale: foto a Claude). Il primo giro pubblica una versione nuova anche se i dati non
cambiano: è normale.
