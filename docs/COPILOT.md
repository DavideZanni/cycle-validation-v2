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

Un punto alla volta. Il numero tra parentesi è il paragrafo con i passi. Prima di ogni blocco
entra nella cartella giusta (0.1).

**A. Ingestion** (cartella `ingestion_v2`)

- [x] ✅ Buildspec, Dockerfile e policy pronti e salvati (8-12, commit `ac34df4`).
- [ ] **1. Unire `develop` nel ramo** (7.2b): blocco 1, poi Prompt J (Agent), poi 7.1 (salvare).
  In `develop` ci sono 4 commit tuoi del 19-24 novembre che il ramo non ha. *Mandami:* la fine di
  ogni passo.
- [ ] **1b. In `develop`** (7.2), dopo il punto 1: ora senza conflitti. *Mandami:* la fine.
- [ ] **2. Prompt I** (7.3, Copilot su **Ask**, finestra normale): bucket, cartelle, come parte,
  come si attiva. *Mandami:* tutta la risposta.
- [ ] **3. Cosa gira su AWS** (7.4, blocco di sola lettura). *Mandami:* tutto.
- [ ] **4. Deploy su AWS a mano** (7.5), dopo che Claude ha visto i punti 2 e 3. *Mandami:* una
  foto per passo.

**B. Cycle Validation v2** (cartella `app_cycle_validation_v2`) — 9-12

- [ ] **5. In `develop`** (6.1). *Mandami:* la fine.
- [ ] **6. Pipeline e nuovo deploy** (6.2). *Mandami:* la pipeline verde e il servizio.
- [ ] **7. Prove dal frontend QA** (6.3). *Mandami:* le intestazioni e le righe con Error o
  Warning.
- [ ] **8. Togliere la storia vecchia** (6.4), dopo averlo detto al collega. *Mandami:* la fine.

**C. Dopo**

- [ ] **9. Grande ingestion:** mancano M4, M5, M6; a M3 un capitolo; a M1 3 task. Poi 7.6.
- [ ] **10. Sezione 5**, poi 3.3, 3.1 e 3.2. Dimmi quale conoscenza hai scelto.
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
(2.2) e di nuovo la merge su `develop` (6.1).

```powershell
uv run cycle-validation qa --torna-alla-v1
```

**6.6 Cicli militari** (solo dopo una prova QA riuscita), poi Salvare (2.2) e la merge su `develop` (6.1):

```powershell
uv run cycle-validation qa --conoscenza-civile "Manufacturing AI/ingestion-v2-test-qa-output/knowledge/civil/current.json" --ej200 --conoscenza-ej200 "Manufacturing AI/ingestion-v2-test-qa-output/knowledge/ej200/current.json"
```

Nei blocchi c'è la conoscenza di prova: dopo la grande ingestion Claude cambia il puntatore qui.

---

## 7. Ingestion (`ingestion_v2`)

**Cartella:** `ingestion_v2` (0.1). **Ramo:** `feature/ingestion-v2` (ci lavori solo tu).
**Copilot:** su **Ask**; solo per una correzione **Agent**, in una finestra con **solo**
`ingestion_v2`, niente «Allow all»; poi 7.1 e di nuovo **Ask**.

L'ingestion è un **giro che parte e finisce**: su ECS è un **task** (lanciato a mano o a orari
fissi), **non** un servizio sempre acceso. Su AWS non c'è ancora niente: lo crei tu (7.5). I
dettagli sono anche in `ingestion_v2/docs/DEPLOY_QA.md`.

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
solo commit), push, poi riporta `develop` nel ramo. Con conflitti annulla la merge. Finché la
pipeline (7.3) non c'è, il push non fa partire niente.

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

### 7.2b Unire `develop` nel ramo (prima della 7.2)

✅ Guardato l'8-12 (blocco di sola lettura): il ramo è pulito. In `develop` ci sono **4 commit tuoi**
su `ingestion_v2` (19-24 novembre) che il ramo non ha: Python 3.13, RM/manuali nel batch
(`batch.py` e test), policy, decisioni D-140…D-143 in `metodo/stato.yaml`, e tolti tre documenti
(`CHECKLIST_DEPLOY_QA.md`, `DEPLOY_QA.md`, `Guida_avvio_test_ingestion.md`). **Non vanno persi.**
Quindi prima si porta `develop` dentro il ramo, poi la 7.2 diventa pulita.

**Scelta sui tre documenti:** `DEPLOY_QA.md` **resta** (riscritto dal Prompt H, è la guida del
deploy); `CHECKLIST_DEPLOY_QA.md` e `Guida_avvio_test_ingestion.md` si **tolgono** (come in
`develop`).

**Blocco 1** (unisce sul PC, **non manda niente**; si può annullare con `git merge --abort`):

```powershell
git fetch --quiet origin develop feature/ingestion-v2
if ((git branch --show-current) -ne "feature/ingestion-v2" -or (git status --porcelain --untracked-files=no) -or (git rev-list --count origin/feature/ingestion-v2..HEAD) -ne "0") { "FERMO: ramo sbagliato, file non salvati o commit non mandati. Niente cambiato." } else { git merge --no-ff --no-commit origin/develop; git rm -q --ignore-unmatch docs/CHECKLIST_DEPLOY_QA.md docs/Guida_avvio_test_ingestion.md; git add docs/DEPLOY_QA.md; "File fuori da ingestion_v2: " + @(git diff --cached --name-only HEAD | Where-Object { $_ -notmatch '^ingestion_v2/' }).Count; "Da unire con Copilot:"; git diff --name-only --diff-filter=U }
```

- **Deve uscire:** righe `CONFLICT`, poi `File fuori da ingestion_v2: 0` e sotto «Da unire con
  Copilot» due file: `DOCUMENTAZIONE_TECNICA_INGESTION_V2.md` e `metodo/stato.yaml`.
- **Mandami:** la foto della fine.

**Blocco 2 · Prompt J** (Copilot su **Agent** nella finestra con solo `ingestion_v2`, niente «Allow
all»):

```text
C'è una merge in corso: origin/develop dentro feature/ingestion-v2. Risolvi i conflitti rimasti in ingestion_v2/docs/DOCUMENTAZIONE_TECNICA_INGESTION_V2.md e ingestion_v2/metodo/stato.yaml tenendo TUTTE E DUE le parti: da develop le modifiche del 19-24 novembre (Python 3.13, RM/manuali nel batch, policy, decisioni D-140...D-143); dal ramo le correzioni recenti (uncertainty.json, task falsi, documenti incompleti pubblicati, buildspec e deploy a mano del paragrafo 10). In stato.yaml nessuna decisione va persa e gli id non si ripetono. CHECKLIST_DEPLOY_QA.md e Guida_avvio_test_ingestion.md sono tolti: togli i riferimenti a loro; DEPLOY_QA.md resta. Controlla anche i file uniti da soli (batch.py, test_run_batch.py, pyproject.toml, uv.lock, le policy): coerenti con il Dockerfile e il buildspec (Python 3.12)? Lancia test, lint, mypy e uv lock --check: tutto verde. Non fare commit e non chiudere la merge. Alla fine scrivi: file risolti, cosa hai tenuto da ognuna delle due parti, esito dei comandi, "Pronto per il commit: sì/no". Niente valori aziendali.
```

- **Deve uscire:** i due file risolti, comandi verdi, `Pronto per il commit: sì`.
- **Mandami:** la foto della fine della risposta. Poi: **7.1** (blocchi 1 e 2: il commit chiude la
  merge), Copilot di nuovo su **Ask**, e la **7.2**.

### 7.3 Prompt I · Come è fatta l'ingestion e cosa c'è su AWS (Copilot su **Ask**)

Per sapere bucket, cartelle, avvio e attivazione prima del deploy. Copilot su **Ask**, nella
**finestra normale** (tutto `ProgettoDocumenti`, così vede anche gli altri repository).

```text
Non cambiare niente: rispondi soltanto. Leggi il codice e i documenti di ingestion_v2 (anche docs/, allegati_deploy_qa, avvio_sagemaker.ipynb) e degli altri repository della workspace (infrastruttura, cycle validation). Nella risposta NON scrivere valori veri: niente nomi di bucket, account, ARN, host, chiavi. Al loro posto usa nomi descrittivi (per esempio "bucket A: originali", "bucket B: conoscenza") e di' se sono gli stessi della cycle validation.
1. Bucket e cartelle: quali bucket e prefissi l'ingestion legge (originali civile ed EJ200, campione QA) e scrive (conoscenza civil ed ej200, current.json, versioni v/..., report, lucchetto, store). Per ognuno: variabile d'ambiente che lo imposta, file in cui compare, e se la cycle validation v2 legge proprio quella cartella.
2. Come parte un giro: comando, argomenti, variabili obbligatorie. Come sceglie i file (solo nuovi o cambiati? come lo sa?). Cosa succede al secondo giro. Tetto di spesa, lucchetto di 24 ore, codici di uscita.
3. Oggi: come si lancia da SageMaker (il notebook) e cosa cambia su ECS.
4. Partenza automatica: le possibilità (EventBridge Scheduler che lancia il task ECS a orari fissi, evento S3 quando arriva un file nuovo, Step Functions), cosa dicono i documenti (Guida_job_settimanali_ECS_PROD.md e le tre schedule), quale consigli e cosa serve (ruolo dello scheduler, permessi ecs:RunTask e iam:PassRole).
5. Attivare l'ingestion la prima volta in QA: i passi in ordine, dal primo build al primo giro riuscito, e come capire che è andato bene (codice di uscita, log, file scritti in S3).
6. Risorse AWS scritte nei repository (Terraform, template, documenti) per cycle validation e ingestion: cluster e servizi ECS, ECR, CodeBuild, CodePipeline, schedule, SNS, KMS, log. Per ognuna: ambiente (develop/QA o PROD), account (QA o PROD, senza numero) e repository o file.
Rispondi con una tabella per punto, poi 5 righe: cosa devo fare per attivare l'ingestion in QA. Niente valori veri.
```

- **Deve uscire:** sei tabelle e le 5 righe, nessun file cambiato, nessun valore vero.
- **Mandami:** la foto di tutta la risposta.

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

### 7.5 Deploy su AWS (a mano, nella console)

**Solo dopo** che Claude ha visto il Prompt I (7.3) e il blocco 7.4: i passi possono cambiare.
Console AWS con SSO, regione **`eu-south-1`**. Dove puoi, **copia le impostazioni della cycle
validation QA** (stessa console, stesso cluster, stessa rete). Nelle foto copri account e nomi
di bucket.

1. **ECR** → *Create repository* (privato) per l'immagine dell'ingestion. Se c'è già, usa quello.
   Segna il nome: serve al passo 2.
2. **CodeBuild** → *Create project*:
   - sorgente: il repository dell'ingestion, ramo **`develop`**;
   - buildspec: **`ingestion_v2/buildspec.yml`**;
   - ambiente: immagine standard Linux, **Privileged** acceso (se no `docker build` non parte);
   - variabili: **`AWS_ACCOUNT_ID`**, **`AWS_REGION`** = `eu-south-1`, **`ECR_REPO_NAME`** = il
     nome del passo 1;
   - ruolo: deve poter fare push nel repository ECR del passo 1.
3. **CodePipeline** → *Create pipeline* (o *Clone* di quella della cycle validation QA):
   sorgente = repository dell'ingestion, ramo `develop`; build = il progetto del passo 2; **niente
   passo di deploy** (è un task, non un servizio).
4. **Primo build:** nella pipeline *Release change*. Deve diventare verde e in ECR devono
   comparire due tag: il commit corto e `latest`. Se è rosso: foto delle ultime righe del log.
5. **CloudWatch** → *Log groups* → *Create*: un gruppo per l'ingestion, conservazione **14
   giorni**.
6. **IAM** → ruolo del task (*trusted entity*: ECS task) con la policy di
   `ingestion_v2/docs/allegati_deploy_qa/civil/3_policy-ruolo-task-run.json` (al posto dei
   segnaposto i valori veri; **senza** `s3:DeleteObject`). Ruolo di esecuzione: lo stesso della
   cycle validation.
7. **ECS** → *Task definitions* → *Create new with JSON*: incolla
   `ingestion_v2/docs/allegati_deploy_qa/civil/4_task-definition.json` e metti al posto dei
   segnaposto: immagine (`<repository ECR>:latest`), i due ruoli del passo 6, il log group del
   passo 5, le variabili (`INGESTION_MODEL_REGION` deve iniziare con `eu-`).
8. **Primo giro:** ECS → cluster della cycle validation → *Tasks* → **Run new task**: Fargate, la
   task definition del passo 7, **stessa rete** (subnet e security group) del servizio della
   cycle validation. Aspetta *Stopped*: codice di uscita **0** = riuscito (1 = incompleto, 2 =
   configurazione, 3 = errore). I log sono nel gruppo del passo 5.
9. **Secondo giro:** rifai il passo 8: deve **saltare tutti i file** (niente da rifare).

Dopo l'approvazione: orari fissi con **EventBridge Scheduler** e immagine di produzione da `main`.

- **Mandami:** una foto per passo (copri account e bucket); per i passi 8 e 9 il codice di uscita
  e le ultime righe del log.

### 7.6 Dopo la prossima ingestion

Sezione 5: nel blocco C `Task sospetti: 0 su N`; nel blocco B «task che mancano» **non deve
salire** (se sale: foto a Claude). Il primo giro pubblica una versione nuova anche se i dati non
cambiano: è normale.
