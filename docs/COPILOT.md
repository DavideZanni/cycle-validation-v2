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

**Una regola:** se Claude dice di aver cambiato il codice, prima **Aggiornare** (2.1).

0. **Adesso: le modifiche del collega** (2.4): ✅ passi 1-5 (portate); ora passi 6-10.
1. **Prove dal frontend** rimaste (sezione 4), con **i log del caricamento** (prova 5); per
   capire se un ciclo ha errori veri, la 4.1.
2. **QA** (sezione 6), quando il collega ha finito e le sue modifiche sono portate (2.4): 6.1,
   «Una volta sola», 6.2 e 6.3.
3. **Ingestion** (sezione 7): prompt D, C e B nella stessa chat di `ingestion_v2`, poi 7.4.
4. **Dopo:** la grande ingestion (mancano M4, M5, M6; a M3 un capitolo; a M1 3 task), poi la
   sezione 5; dimmi quale conoscenza hai scelto; poi Salvare e QA.

---

## 2. Aggiornare e salvare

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

### 2.4 Portare a Claude le modifiche del collega

**Attenzione:** dal passo 3 fino a «portate» (passo 5), **niente Aggiornare e niente Salvare**:
cancellerebbero le modifiche del collega. ✅ = fatto.

**✅ Passo 1 · Aggiornare** (2.1). Deve uscire `passed`.

**✅ Passo 2 · Prima della pull** (non cambia niente: guarda e si segna il commit di adesso).

```powershell
$branch = git branch --show-current; $sporchi = @(git status --porcelain --untracked-files=no)
if ($branch -ne "feature/cycle-validation-v2") { "FERMO: sei sul branch '$branch'. Niente cambiato." } else {
  New-Item -ItemType Directory -Force runs/pull | Out-Null; git rev-parse HEAD | Set-Content runs/pull/prima.txt
  git fetch --quiet origin feature/cycle-validation-v2
  "Commit nuovi del collega: " + (git rev-list --count HEAD..origin/feature/cycle-validation-v2)
  "Miei commit non mandati: " + (git rev-list --count origin/feature/cycle-validation-v2..HEAD)
  "File modificati e non salvati: " + $sporchi.Count; $sporchi
}
```

- **Deve uscire:** `Commit nuovi del collega: N` (più di 0), `Miei commit non mandati: 0`, `File
  modificati e non salvati: 0`. Se uno degli ultimi due non è 0: **fermati**, foto a Claude.

**✅ Passo 2 bis · Solo se Claude te lo dice.** I file modificati e non salvati sono le versioni
del repository personale messe dall'ultimo Aggiornare: Claude le ha già, quindi si tolgono (prima
se ne tiene una copia in `runs\pull\miei.diff`). Così la pull porta solo le modifiche del collega.

```powershell
git diff --output=runs/pull/miei.diff; git restore -- app_backend.py docs/DOCUMENTAZIONE.md src/cycle_validation/api/auth.py tests/api_support.py tests/test_api_sdk_auth.py
"File modificati e non salvati: " + @(git status --porcelain --untracked-files=no).Count
```

- **Deve uscire:** `File modificati e non salvati: 0`.

**✅ Passo 3 · La pull e il foglio delle differenze.** Fa la pull (solo se non ci sono conflitti),
scrive i commit del collega, quali file ha cambiato nella v2 e fuori (il front-end), lancia i
test e apre in VS Code `runs\pull\collega.diff` con tutte le modifiche alla v2 (senza
`Dockerfile`, che ha i valori aziendali).

```powershell
$prima = Get-Content runs/pull/prima.txt; $sporchi = @(git status --porcelain --untracked-files=no)
if ((git branch --show-current) -ne "feature/cycle-validation-v2" -or $sporchi.Count) { "FERMO: ramo sbagliato o file non salvati. Niente cambiato." } else {
  git pull --ff-only --quiet origin feature/cycle-validation-v2
  if ($LASTEXITCODE -ne 0) { "FERMO: la pull non è andata: foto a Claude." } else {
    "== Commit del collega"; git log --oneline "$prima..HEAD"
    "== File della v2"; git diff --stat=110 $prima HEAD -- . ':!Dockerfile'
    "== Fuori dalla v2 (front-end e altro)"; git -C .. diff --stat=110 $prima HEAD -- . ':!app_cycle_validation_v2'
    git diff --output=runs/pull/collega.diff $prima HEAD -- . ':!Dockerfile'; code runs/pull/collega.diff
    uv run pytest -q | Select-Object -Last 3
  }
}
```

- **Deve uscire:** l'elenco dei commit, i file della v2 con `+` e `-`, i file fuori dalla v2,
  la riga dei test (`passed`, magari qualche `failed`), e si apre `collega.diff`.
- **Mandami:** la foto del terminale. Del front-end basta l'elenco dei file.

**✅ Passo 4 · Le foto di `collega.diff`** (tutte, fino alla riga 3985).

**✅ Passo 4 bis · Il resto del terminale** (7-12): niente fuori dalla v2; commit di
`app_backend.py`: quello della pull e, prima, «Middleware configuration» del collega (già sul PC
prima della pull, quindi non è nel diff); `app_backend.py` 555 righe, `tests/test_api.py` 546.
Mancava la riga dei test: è nel passo 4 quater.

**✅ Passo 4 ter · Le foto dei due file interi** (al posto delle foto mosse del diff). Lancia una
riga alla volta; si apre il file in VS Code:

```powershell
code tests/test_api.py
```

```powershell
code app_backend.py
```

Per ognuno: **Ctrl+0**, poi **Ctrl+-** una volta, **Ctrl+Home**; una foto per schermata e
**PagGiù** fino alla fine. Telefono fermo e dritto, tocca il testo sul telefono per mettere a
fuoco. Si guarda e basta: niente scritto nei file (se per sbaglio sì: **Ctrl+Z**, non salvare).

**✅ Passo 4 quater · Il commit «Middleware configuration» e i test** (7-12: solo una riga di
`app_backend.py`, foglio vuoto, test tutti con il punto fino al 100%). Scrive quali file ha
cambiato quel commit, fa il foglio delle sue modifiche (senza `app_backend.py`, già fotografato
intero) e lancia i test.

```powershell
git show --stat=110 --format='%h %ad %s' --date=format:'%d-%m %H:%M' ec19d0e
git show --format= --output=runs/pull/middleware.diff ec19d0e -- . ':!app_backend.py' ':!Dockerfile'
"Righe di middleware.diff: " + (Get-Content runs/pull/middleware.diff).Count
uv run pytest -q | Select-Object -Last 3
```

- **Deve uscire:** il commit con l'elenco dei file, le righe del foglio, la riga dei test
  (`passed`; aspetta che finisca, ci vuole qualche minuto).
- **Mandami:** la foto del terminale. Se le righe del foglio non sono 0: `code
  runs/pull/middleware.diff`, **Ctrl+Home**, una foto per schermata con **PagGiù** fino alla fine.

**✅ Passo 5 · Claude** ha portato le modifiche nel repository personale (7-12): «portate».

Dopo «portate» Claude ha aggiunto i log del caricamento e le migliorie: per controllare il
porting si scarica prima **la versione «portate»** (passi 6-8), poi l'ultima (passi 9-10).
Così nel repository aziendale restano due commit: prima il porting, poi le migliorie.

**Passo 6 · Aggiornare alla versione «portate».** Prima questa riga, poi il blocco di 2.1 (quello
di adesso: non copia più `app_backend.py` e `uv.lock`):

```powershell
$versione = "d95a91975cd10160ba11b3e99587e86f9551decc"
```

- **Deve uscire:** `versione: d95a919`, poi `passed`, nessun `failed` (i test ora durano meno
  di un minuto).
- **Attenzione:** dopo questo passo `docs\COPILOT.md` sul PC è quello vecchio. Fino al passo 9
  segui questi passi dal messaggio di Claude (o da GitHub).

**Passo 7 · Il controllo.** Deve dare **solo** `tests/conftest.py` (i test senza attese) e
`tests/test_copilot_blocks.py` (Aggiornare non copia `app_backend.py` e `uv.lock`); forse anche
`pyproject.toml` con poche righe:

```powershell
git diff --stat HEAD -- src tests prompts config examples app_backend.py requirements.txt pyproject.toml
```

- **Mandami:** la foto. Se c'è `pyproject.toml` anche la foto di `git diff pyproject.toml`. Se
  esce qualche altro file: foto a Claude, niente Salvare.

**Passo 8 · Salvare** (2.2), solo se il passo 7 è andato bene.

**Passo 9 · Aggiornare** (2.1) **all'ultima versione:** il blocco senza la riga `$versione`.
Porta i log del caricamento e le migliorie (MIGLIORIE: MG142-MG155). Deve uscire `passed`.

**Passo 10 · Salvare** (2.2). Poi sezione 1.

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

Fatte il 7-12: login, civile, EJ200, chat e i cicli «con errori». Restano (salta quelle già
fatte):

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

Nei blocchi c'è la conoscenza di prova: dopo la grande ingestion Claude cambia il puntatore qui.

---

## 7. Correzioni dell'ingestion (`ingestion_v2`, Copilot su Agent)

**Fatto il 7-12:** prompt A (ricognizione, code review, correzioni: 34 file, test, lint e tipi
verdi, niente commit). Si continua **nella stessa chat**, nella finestra con **solo**
`ingestion_v2`. **Niente «Allow all»:** approva i comandi uno alla volta; rifiuta `aws`,
`git commit`, `git push`, `git reset` e le letture di `data\`, `eval\`, `runs\`. Se c'è il
riquadro «files changed» con **Keep/Undo**: **Keep** (le modifiche le guardi nella 7.4).

### 7.1 Prompt D · Risposte alle domande e `uncertainty.json`

```text
Risposte alle tue domande. Applica e correggi, una cosa alla volta, con test.
1. uncertainty.json: lo schema non va bene. Cycle Validation v2 lo legge con uno schema rigido (un campo in più o un tipo diverso: tutto il file viene ignorato). Deve essere esattamente così, senza altri campi:
   - civile: {"format": 1, "machine_tags": {"<targa>": ["motivo", ...]}, "process_sheets": {"<scheda>": ["motivo", ...]}, "dr_recommendations": [{"serial_number": "...", "conditions": [1, 2], "procedure": "...", "reasons": ["motivo", ...]}]}. machine_tags e process_sheets sono dizionari codice → lista di motivi (non liste); ogni lista di motivi ha almeno un motivo; i codici devono essere quelli scritti in machine_tags.json e process_sheets.json.
   - EJ200: {"format": 1, "catalog": [{"code": "...", "issue": "..." oppure null, "document_id": "...", "reasons": ["motivo", ...]}]}.
   - "documents", "dropped" e "not_read" non vanno in uncertainty.json: mettili in un file a parte nella stessa versione, per esempio ingestion_report.json (v2 non lo legge).
   Aggiungi un test che controlla che il file scritto abbia solo questi campi e questi tipi.
2. Codice delle riparazioni: «72-00-01 REPAIR 001» va bene (v2 toglie spazi e maiuscole; senza CIR e senza virgola), anche quando il titolo è nella forma CIR.
3. Testi EJ200: v2 li legge in <versione>/text/<document_id>/<content_hash>.md. Il codice è giusto: la mia descrizione era sbagliata. Non cambiarlo.
4. review, rollback e publish/: non toglierli adesso. Se ne riparla dopo la QA.
5. CONVERTER_VERSION: non cambiarla adesso. Si cambia alla prossima grande ingestion: dimmi solo quanti documenti verrebbero rielaborati e quante chiamate al modello servirebbero, più o meno.
Alla fine: file cambiati, test aggiunti, test, lint e tipi.
```

- **Deve uscire:** `uncertainty.json` con lo schema giusto e il file a parte, un test nuovo,
  la stima del punto 5, test, lint e tipi verdi.
- **Mandami:** la foto della fine.

### 7.2 Prompt C · Task falsi in `tasks.json` (nella stessa chat, dopo la 7.1)

Il 7-12 il blocco 5 C ha trovato 5 task falsi su 28: ogni volta una riga «TASK <codice> (TITOLO» che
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
- **Mandami:** la foto della spiegazione e della fine.

### 7.3 Prompt B · Controllo delle modifiche

Nella stessa chat, dopo il prompt C.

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
