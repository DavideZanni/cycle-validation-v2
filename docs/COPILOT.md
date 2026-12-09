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

## 1. Cosa fare adesso, in ordine

Un passo alla volta. Dopo ogni passo manda la foto a Claude e aspetta la risposta prima del
passo dopo. Copilot sempre su **Ask**.

**Già fatto (9-12 sera):** ✅ Aggiornare e Salvare · ✅ merge in `develop` (solo v2 e
buildspec) · ✅ pipeline verde, immagine nuova in ECR (`latest`, 106 MB) · ✅ Prompt L e M
(decisione D-146: fino a 400 PDF EJ200 nel campione). · ✅ passi 2, 5 e 5b: campione EJ200 a 400 PDF.

### Passo 1 · Entrare nella v2 e controllare il ramo

```powershell
$c = @(Get-ChildItem "$HOME\Desktop\ProgettoDocumenti" -Directory -Depth 1 -Filter app_cycle_validation_v2)
if ($c.Count -eq 1) { Set-Location $c[0].FullName; "Sei nella v2, ramo " + (git branch --show-current) } else { "FERMO: cartelle app_cycle_validation_v2 trovate: " + $c.Count }
```

- **Deve uscire:** `Sei nella v2, ramo feature/cycle-validation-v2`.
- **Se esce `ramo develop`:**

```powershell
git checkout --quiet feature/cycle-validation-v2; git merge --quiet --no-edit origin/develop; git push --quiet origin feature/cycle-validation-v2; git branch --show-current
```

  Deve uscire `feature/cycle-validation-v2`.

### Passo 2 ✅ · Contare i file EJ200 da caricare (gratis, non copia niente)

Prima `aws sso login` con il profilo QA. Terminale nella v2 (passo 1).

```powershell
[Console]::OutputEncoding = [Text.Encoding]::UTF8; $env:PYTHONIOENCODING = "utf-8"
$o = "Manufacturing AI/raw/"; $ej = @("--originali", "${o}RDR - ", "--originali", "${o}RN/", "--originali", "${o}EF/", "--campione", "Manufacturing AI/ingestion-v2-test-qa", "--stampe", "C:\stampe-ej200", "--quanti", "350")
uv run cycle-validation ej200-scegli --bucket (Get-Content data/bucket.txt) --regione eu-south-1 @ej
```

- **Deve uscire:** `Originali EJ200 in raw: …`, `Tolti: …`, `Documenti candidati: …`, `Fonti
  delle stampe: …`, `Già nel campione QA: …`, `Da aggiungere: …` e alla fine `Niente copiato`.
- **Mandami:** la foto. **Non copiare** finché Claude non dice ok.

### Passo 3 · Accendere la v2 in QA (Force new deployment)

Console AWS, profilo **QA**, regione `eu-south-1`:

1. **Elastic Container Service** → **Clusters** → il cluster della cycle validation QA.
2. Tab **Services** → il servizio della cycle validation → **Update**.
3. Spunta **Force new deployment** → **Update** in fondo alla pagina.
4. Tab **Tasks**: aspetta che il task nuovo sia **Running** e quello vecchio sparisca (5-10
   minuti).
5. Clicca il task nuovo → **Logs**: cerca `Knowledge loaded in N s`.

- **Mandami:** la foto del servizio con il task nuovo e delle prime righe del log.

### Passo 4 · Prove dal frontend QA

Sul frontend di QA, «CV v2»: un ciclo **MOS** (il più lungo), un **DR** («è un DR?» **sì**,
serial e condition dalla stampa o `-`), un **EJ200**, e un DR scegliendo MOS (deve dire
«Modulo sbagliato»). Dettagli nella sezione 4.

- **Deve uscire:** risultati in meno di 10 minuti; nella colonna delle macchine targhe OK (in QA
  Redshift si raggiunge).
- **Mandami:** l'intestazione dei risultati e le righe con Error o Warning.

### Passo 5 ✅ · Copiare i file EJ200 (9-12: copiati 301; campione RDR 324 · RN 20 · RI 6)

Terminale nella v2. Stesso comando del passo 2 con `--copia` in fondo:

```powershell
[Console]::OutputEncoding = [Text.Encoding]::UTF8; $env:PYTHONIOENCODING = "utf-8"
$o = "Manufacturing AI/raw/"; $ej = @("--originali", "${o}RDR - ", "--originali", "${o}RN/", "--originali", "${o}EF/", "--campione", "Manufacturing AI/ingestion-v2-test-qa", "--stampe", "C:\stampe-ej200", "--quanti", "350")
uv run cycle-validation ej200-scegli --bucket (Get-Content data/bucket.txt) --regione eu-south-1 @ej --copia
```

- **Deve uscire:** `Copiati: N` e `Campione QA, PDF EJ200 per tipo: RDR … · RN … · RI …`.
  Copiare 300 file richiede 5-15 minuti senza scrivere niente: non chiudere. Se si interrompe,
  rilancia uguale: i file già copiati li salta.
- **Mandami:** la foto.

### Passo 5b ✅ · Aggiungere RN ed EF (9-12: copiati 50; campione RDR 324 · RN 70 · RI 6)

Il passo 5 ha preso solo RDR. Prima **Aggiornare** (2.1), poi, nel terminale nella v2, i
conteggi (non copia niente):

```powershell
[Console]::OutputEncoding = [Text.Encoding]::UTF8; $env:PYTHONIOENCODING = "utf-8"
$o = "Manufacturing AI/raw/"; $ej = @("--originali", "${o}RDR - ", "--originali", "${o}RN/", "--originali", "${o}EF/", "--campione", "Manufacturing AI/ingestion-v2-test-qa", "--stampe", "C:\stampe-ej200", "--quanti", "400")
uv run cycle-validation ej200-aggiungi --bucket (Get-Content data/bucket.txt) --regione eu-south-1 @ej
```

- **Deve uscire:** `Già nel campione QA: 350 PDF EJ200 (obiettivo 400)` e `Da aggiungere: 50`
  con `per tipo RDR 0 · RN … · RI …`. Il comando prende prima **tutti** gli EF non ancora nel
  campione (in raw sono 6), poi RN fino a 400, il limite autorizzato (D-146). `RI 0` vuol dire
  che i 6 EF sono già tutti nel campione.
- Se è così, lo stesso comando con `--copia` in fondo:

```powershell
uv run cycle-validation ej200-aggiungi --bucket (Get-Content data/bucket.txt) --regione eu-south-1 @ej --copia
```

- **Deve uscire:** `Copiati: N` e `Campione QA, PDF EJ200 per tipo: RDR … · RN … · RI …`.
- **Mandami:** la foto delle due uscite.

### Passo 6 · Il giro EJ200 di giorno, con una macchina più grande (dopo il passo 5b)

Campione pronto: 400 PDF (RDR 324 · RN 70 · RI 6); un solo giro `ej200` li fa tutti e tre.
Costa circa 60-90 $ (tetto del codice 300 $); con 4 worker circa 2-5 ore. Si usa il notebook di
sempre (celle 1-6) con il codice di `develop`; ci sei tu davanti, quindi niente guardiano.
**Lancialo per primo la mattina**: mentre gira fai i passi 3 e 4.

1. ✅ **Prompt N** (10-12 notte): il guardiano (celle 8 e 9) serve per i giri di notte, non ora.
   Copilot di nuovo su **Ask** (anche **Allow all** spento) e **7.1** (salvare): resta nel ramo
   `feature/ingestion-v2` per dopo.
2. **Macchina più grande.** SageMaker Studio → **JupyterLab** → lo spazio → **Stop**; quando dice
   **Stopped**: **Instance** `ml.m5.xlarge` (se non c'è: `ml.m5.2xlarge`; mai `g4dn`, ha una
   scheda grafica inutile), **Storage (GB)** `20`. **Non** cliccare **Update image** né
   **Update patch version**. Poi **Run space** → **Running** → **Open JupyterLab**.
3. **Terminal**, nella cartella del repository (quella che contiene `ingestion_v2`):

```bash
nproc; free -g | head -2; df -h ~ | tail -1; git status --short
```

   *Deve uscire:* `4` (o `8`), memoria `total` circa 15 (o 31), `Avail` almeno 5G e, da
   `git status`, niente (o solo il notebook). Se c'è altro: fermati, foto a Claude. Poi:

```bash
git checkout develop && git pull && git log --oneline -1
```

   *Deve uscire:* l'ultimo commit di `develop` (quello dell'ingestion del 9-12).

   **Se la pull non va** (chiede utente o password, o dà errore), il codice si porta a mano, ma
   con uno zip fatto da git: dentro c'è solo il codice salvato, niente `data/`, output o `.venv`.
   Sul PC, terminale nella cartella `ingestion_v2`:

```powershell
git fetch --quiet origin develop; git -C (git rev-parse --show-toplevel) archive --format=zip -o "$HOME\Desktop\ingestion_v2.zip" origin/develop ingestion_v2; git log --oneline -1 origin/develop
```

   Poi in JupyterLab: barra a sinistra → **Upload** (freccia in su) → lo zip dal Desktop. Nel
   Terminal, nella cartella del repository:

```bash
cp -r ingestion_v2 ~/ingestion_v2_prima && unzip -o -q ~/ingestion_v2.zip && ls ingestion_v2/avvio_sagemaker.ipynb && rm ~/ingestion_v2.zip
```

   *Deve uscire:* il percorso del notebook. La copia di prima resta in `~/ingestion_v2_prima`
   (i file solo di SageMaker, come le impostazioni locali, restano dove sono). Sul PC cancella
   lo zip dal Desktop.
4. Apri `avvio_sagemaker.ipynb`. Cella 1: `PROGRAM = "ej200"`, `WORKERS = 4`. Celle 1, 2, 3, 4
   una alla volta:
   - cella 2: `Codice: develop @ <commit>`, lo stesso del punto 3, **senza** «con modifiche
     locali» (con lo zip invece c'è: va bene);
   - cella 3: stampa le impostazioni, bucket compreso: **niente foto**; controlla solo
     `INGESTION_RUN_WORKERS = 4`;
   - cella 4: `Lucchetto: assente, si può lanciare.`
5. **Cella 5** (il giro). Resta vicino e guarda ogni 30-60 minuti:
   - va avanti (escono righe nuove);
   - la memoria in basso (**Instance MEM**) resta sotto il 90%.

   Tieni aperta la scheda del browser e il PC acceso: se si chiude, il giro va avanti ma la
   cella 5 perde le righe e il `run_id`, e la cella 6 non sa più quale giro guardare.
   **Interrupt** (mai chiudere il kernel o lo spazio) se per 30 minuti non esce niente di nuovo,
   se escono errori uno dopo l'altro o se la memoria passa il 90%: poi foto della sola barra in
   basso a Claude. La cella 5 ha nomi di file EJ200: niente foto.
6. **Alla fine:** cella 6. *Deve uscire:* `Indice: published`, `Versione nuova: sì`, costo e
   conteggi.
7. **Macchina piccola di nuovo:** **Stop** → Instance `ml.t3.medium` → **Run space**. Una riga
   al responsabile: macchina più grande per un giorno, per la grande ingestion EJ200 (D-146).

- **Mandami:** la foto della **sola cella 6**. Prima di salvare il notebook: **Edit → Clear All
  Outputs**.
- **Se il giro si ferma a metà** (Interrupt o errore): rilanciato con le celle 4 e 5, salta i
  file già fatti.
- **Dopo:** `prova-ej200` sulle stampe (7.5): i Warning del Task Code devono calare.

### Passo 7 · Togliere la v1 da `develop` (solo dopo il passo 4 riuscito)

Prima dillo al collega. Terminale nella v2 (passo 1), poi il blocco del paragrafo **6.6**.

- **Mandami:** la foto della parte finale.

### Passo 8 · Dopo, quando Claude lo dice

- Togliere la storia vecchia del ramo feature (6.4), dopo averlo detto al collega.
- Ingestion su ECS: controllo cartelle (7.3), primo giro (7.4).
- Grande ingestion civile (mancano M4, M5, M6; a M3 un capitolo; a M1 3 task), poi sezione 5.

---

## 2. Aggiornare e salvare

**Cartella:** `app_cycle_validation_v2` (0.1), come nelle sezioni 3-6.

### 2.1 Aggiornare il codice sul PC

**Quando:** ogni volta che Claude cambia qualcosa. Scarica il repository personale, toglie i
file che non ci sono più (`tolto: ...`), copia codice, test e documenti, lancia i test. **Non
tocca** `data/`, `runs/`, `eval/casi/aziendali/`, `Dockerfile`, `vendor/` e `uv.lock` (lo rifà
`uv` sul PC con la libreria vera di `vendor/`).

```powershell
$tmp = Join-Path $env:TEMP "cv2-aggiornamento"; Remove-Item -Recurse -Force $tmp -ErrorAction SilentlyContinue
git clone --quiet --depth 1 https://github.com/DavideZanni/cycle-validation-v2.git $tmp
if ($versione) { git -C $tmp fetch --quiet --depth 1 origin $versione; git -C $tmp checkout --quiet FETCH_HEAD; "versione: " + (git -C $tmp rev-parse --short HEAD) }
$qui = (Get-Location).ProviderPath; $mirror = "src", "tests", "prompts", "eval\varianti", "examples"
$ok = (Test-Path "$tmp\src\cycle_validation\pipeline.py") -and ((Split-Path -Leaf $qui) -eq "app_cycle_validation_v2"); if (-not $ok) { "FERMO: download non riuscito o terminale non nella cartella app_cycle_validation_v2. Niente cambiato." }
if ($ok) { $tolti = @(foreach ($d in $mirror) { if (Test-Path $d) { Get-ChildItem $d -Recurse -File | Where-Object { $_.FullName -notmatch '\\__pycache__\\' -and -not (Test-Path -LiteralPath (Join-Path $tmp $_.FullName.Substring($qui.Length + 1))) } } }) + @(Get-ChildItem docs -File -Filter *.md | Where-Object { -not (Test-Path -LiteralPath "$tmp\docs\$($_.Name)") }); $tolti | ForEach-Object { "tolto: " + $_.FullName.Substring($qui.Length + 1); Remove-Item -LiteralPath $_.FullName -Force } }
if ($ok) { foreach ($d in $mirror) { robocopy "$tmp\$d" $d /MIR /XD __pycache__ /NFL /NDL /NJH /NJS /NP | Out-Null }; foreach ($d in "docs", "config") { robocopy "$tmp\$d" $d /E /NFL /NDL /NJH /NJS /NP | Out-Null } }
if ($ok) { Copy-Item "$tmp\app_backend.py", "$tmp\requirements.txt", "$tmp\pyproject.toml", "$tmp\README.md", "$tmp\.gitignore" . -Force; Copy-Item "$tmp\eval\errori-noti.yaml", "$tmp\eval\campagna.yaml" eval -Force }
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

QA è l'ambiente di prova dell'azienda (ramo `develop`). Il push su `develop` fa partire la
pipeline, che costruisce il Docker della v2. **Su `main` passa la produzione:** solo dopo una
prova QA riuscita. I comandi `controlla-qa` e `carico` (fatti il 9-12, `DOCUMENTAZIONE.md`
14.3) si rilanciano solo se cambia il secret.

### 6.1 Portare la v2 su `develop` (merge)

Dopo Salvare (2.2), con il push fatto. Cartella `app_cycle_validation_v2`. Con un problema
scrive `FERMO` e non cambia niente. Porta in `develop` **solo** la v2 e il buildspec, in un solo
commit (merge **squash**); tutto il resto (la cartella della v1, i documenti nella radice) resta
in `develop` com'è. Poi riporta `develop` nel ramo feature.

```powershell
git fetch --quiet origin develop feature/cycle-validation-v2
$branch = git branch --show-current; $avanti = git rev-list --count origin/feature/cycle-validation-v2..HEAD
$sporchi = git status --porcelain --untracked-files=no; $v2 = '^app_cycle_validation_v2/|^buildspec\.yml$'
$cime = @(git diff --name-only origin/develop...origin/feature/cycle-validation-v2 | Where-Object { $_ -notmatch $v2 } | ForEach-Object { ":(top,literal)" + ($_ -split '/')[0] } | Sort-Object -Unique)
if ($branch -ne "feature/cycle-validation-v2") {
  "FERMO: sei sul branch '$branch'. Niente cambiato."
} elseif ($avanti -ne "0") {
  "FERMO: $avanti commit non ancora mandati: prima Salvare, blocco 2. Niente cambiato."
} elseif ($sporchi) {
  "FERMO: file modificati e non salvati: prima Salvare. Niente cambiato:"; $sporchi
} else {
  git checkout --quiet develop; git merge --quiet --ff-only origin/develop
  if ($LASTEXITCODE -ne 0) {
    git checkout --quiet feature/cycle-validation-v2; "FERMO: develop sul PC ha commit che origin non ha. Niente cambiato."
  } else {
    git merge --squash origin/feature/cycle-validation-v2 | Out-Null
    if ($cime) { git restore --source=origin/develop --staged --worktree -- @cime; "Restano come in develop: " + (($cime -replace '^:\(top,literal\)', '') -join ', ') }
    $conflitti = git diff --name-only --diff-filter=U; $altro = git diff --cached --name-only | Where-Object { $_ -notmatch $v2 }
    if ($conflitti -or $altro) {
      git reset --quiet --merge; git checkout --quiet feature/cycle-validation-v2; "FERMO: conflitti nella v2 o file fuori dalla v2, merge annullata. Niente cambiato:"; $conflitti; $altro
    } else {
      git diff --cached --quiet
      if ($LASTEXITCODE -eq 0) {
        git checkout --quiet feature/cycle-validation-v2; "Niente da portare: develop ha già questa v2."
      } else {
        git diff --cached --stat | Select-Object -Last 1
        git commit --quiet -m "v2: aggiornamento da feature/cycle-validation-v2"
        git push origin develop; git log --oneline -1; git status -sb | Select-Object -First 1
        git checkout --quiet feature/cycle-validation-v2; git merge --quiet --no-edit develop; git push --quiet origin feature/cycle-validation-v2
      }
    }
  }
}
```

- **Deve uscire:** `Restano come in develop: …` (la cartella della v1 e i documenti della
  radice), una riga `N files changed`, la riga del push verso `develop`, l'ultimo commit
  (`v2: aggiornamento da feature/cycle-validation-v2`) e `## develop...origin/develop`
  **senza** `[ahead ...]`. Alla fine il terminale è di nuovo su `feature/cycle-validation-v2`.
- **Con `FERMO` o push rifiutato:** non insistere, niente `--force`: foto a Claude.
- **Mandami:** la foto della parte finale.

### 6.2 La pipeline e il nuovo deploy

Il push su `develop` fa partire la pipeline di QA (come per la v1). Si controlla in tre punti.

1. **Pipeline** (console AWS, account **CI/CD**, `eu-south-1`): la pipeline della cycle
   validation, tutti i passi verdi (di solito 10-20 minuti). Nel log del build, dopo `pip
   check`: `No broken requirements found.`
2. **ECR** (account **QA**): nel repository della cycle validation, **Images**, refresh. In cima
   un'immagine **nuova**, creata oggi, con i tag `latest` e il commit di `develop` (i 7
   caratteri dell'ultima riga di 6.1). Finché in cima c'è ancora quella vecchia, la pipeline
   non ha finito o è ferma: guarda il punto 1.
3. **ECS** (account **QA**): il buildspec non aggiorna il servizio (visto l'8-12). Cluster →
   servizio della cycle validation QA → **Update** → **Force new deployment**; aspetta che il
   task nuovo sia *Running* e quello vecchio sparisca. Nel log del task: `Knowledge loaded in N s`.

- **Se un passo è rosso:** apri il log del passo e mandami la foto delle **ultime righe**
  (niente secret: se ne vedi uno, coprilo). Non rifare la merge.
- **Mandami:** la foto della pipeline verde, dell'immagine nuova in ECR e del servizio con il
  task nuovo.

### 6.3 Le prove dal frontend QA

Le prove della sezione 4 sul frontend di QA. In QA le targhe si
controllano davvero, dalla stessa tabella della v1.

- **Deve uscire:** risultati come in locale (A6 con condition 1: 1 Error sulla 060), targhe
  attive OK.
- **Mandami:** la foto dell'intestazione dei risultati e delle righe con Error o Warning.

### 6.4 Togliere la storia vecchia

Una volta sola, dopo la prima merge squash riuscita (i commit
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

### 6.5 Se la v2 in QA non parte

Se non parte o dà errori su tutti i cicli: si torna alla v1 annullando su `develop` il commit
della v2 (`git revert`, un commit nuovo: rimette il buildspec della v1; la v1 è ancora in
`develop` finché non fai 6.6). **Mandami** la foto dell'errore: Claude dà il blocco. Le chiavi
della v2 nel secret possono restare.

### 6.6 Togliere la v1 da `develop`

**Solo dopo** le prove QA riuscite (6.3) e dopo averlo detto al collega: dopo, tornare alla v1
vuol dire annullare due commit. Toglie da `develop` la cartella della v1 e due documenti della
radice (`EJ200_INTEGRATION_PLAN.md`, `REFACTORING_GUIDELINES.md`); il `README.md` della radice
resta. Si ferma se qualcosa fuori dalla v1 nomina ancora la sua cartella. Il push rifà partire
la pipeline (stessa v2: niente Force new deployment).

```powershell
git fetch --quiet origin develop feature/cycle-validation-v2
$branch = git branch --show-current; $sporchi = git status --porcelain --untracked-files=no
$usi = @(git grep -l -F "app_cycle_validation/" origin/develop -- ":/" ":(top,exclude)app_cycle_validation" ":(top,exclude)app_cycle_validation_v2" ":(top,exclude,literal)EJ200_INTEGRATION_PLAN.md" ":(top,exclude,literal)REFACTORING_GUIDELINES.md")
if ($branch -ne "feature/cycle-validation-v2") {
  "FERMO: sei sul branch '$branch'. Niente cambiato."
} elseif ($sporchi) {
  "FERMO: file modificati e non salvati. Niente cambiato:"; $sporchi
} elseif ($usi) {
  "FERMO: questi file nominano ancora la cartella della v1. Niente cambiato:"; $usi
} else {
  git checkout --quiet develop; git merge --quiet --ff-only origin/develop
  if ($LASTEXITCODE -ne 0) {
    git checkout --quiet feature/cycle-validation-v2; "FERMO: develop sul PC ha commit che origin non ha. Niente cambiato."
  } else {
    git rm -r -q --ignore-unmatch -- ":(top)app_cycle_validation" ":(top,literal)EJ200_INTEGRATION_PLAN.md" ":(top,literal)REFACTORING_GUIDELINES.md"
    git diff --cached --stat | Select-Object -Last 1
    git commit --quiet -m "Tolta la v1: in QA gira la v2"
    git push origin develop; git log --oneline -1; git status -sb | Select-Object -First 1
    git checkout --quiet feature/cycle-validation-v2; git merge --quiet --no-edit develop; git push --quiet origin feature/cycle-validation-v2
    "Ora sei su: " + (git branch --show-current)
  }
}
```

- **Deve uscire:** `N files changed, … deletions(-)`, la riga del push verso `develop`, il commit
  `Tolta la v1: in QA gira la v2`, `## develop...origin/develop` senza `[ahead ...]` e
  `Ora sei su: feature/cycle-validation-v2`.
- **Con `FERMO`:** niente cambiato, foto a Claude.
- **Mandami:** la foto della parte finale.

Civile ed EJ200 sono sempre accesi. Dopo una grande ingestion: nuovi puntatori nel secret e
**Force new deployment** (6.2), senza Salvare.

---

## 7. Ingestion (`ingestion_v2`)

**Cartella:** `ingestion_v2` (0.1). **Ramo:** `feature/ingestion-v2` (ci lavori solo tu).
**Copilot:** su **Ask**; solo per una correzione **Agent**, in una finestra con **solo**
`ingestion_v2`, niente «Allow all»; poi 7.1 e di nuovo **Ask**. L'ingestion è un **task** che
parte e finisce (mai **Stop** a mano: il lucchetto resta 24 ore). In QA legge il **campione di
test** (`…/ingestion-v2-test-qa/`: civil `DR`, `SP`, `SPM`, `TM`, `RM`; ej200 `RDR/raw/RDR - `,
`RN/raw/RN/`, `RI/raw/EF/`) e scrive nell'**output di test** (`…/ingestion-v2-test-qa-output/`).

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

### 7.3 Controllo cartelle e task definition

Sola lettura, dopo `aws sso login` con il profilo **QA**. Chiede il nome del bucket senza
mostrarlo.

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
  task definition dell'ingestion: va chiesta all'altro team (7.4).
- **Mandami:** la foto di tutto (bucket e account non si vedono; i nomi li vedo io e non li
  ripeto).

### 7.4 Dopo `develop`: immagine e primo giro

Console AWS con SSO, regione **`eu-south-1`**. Tu **non crei niente**: se manca un pezzo, foto a
Claude (va chiesto all'altro team). Nelle foto copri account e nomi di bucket.

1. **Pipeline:** il push su `develop` (7.2) la fa partire. Sta nell'account **CI/CD** (non in
   QA): entra con quel profilo. In **CodePipeline** aspetta che sia **tutta verde**. Rossa: foto delle
   ultime righe del log del build. Non parte o non c'è: foto a Claude.
2. **ECR** (account QA): repository con `cycle-validation-ingestion` nel nome. In cima
   un'**immagine di adesso** con il tag `latest`.
3. **ECS:** cluster dedicato all'ingestion (`cycle-validation-ingestion` nel nome).
   - **Se c'è un servizio dell'ingestion:** **non** fare Force new deployment. Foto a Claude.
   - Prima controlla che le variabili delle cartelle siano quelle scelte (7.3). Se la task definition non c'è: foto a Claude.
   - **Altrimenti:** *Task definitions* → quella dell'ingestion **civile** → **Deploy** → **Run
     task** sul cluster dell'ingestion (Fargate, subnet e security group dei job QA, niente IP pubblico). La
     task definition usa `:latest`, quindi prende l'immagine nuova.
   - Aspetta *Stopped* con **exit code 0** (1 = qualche file fallito; 2 = configurazione). Mai
     **Stop** a mano.
4. **Log (CloudWatch):** l'ultima riga ha `run_id`, i conteggi e la conoscenza `published` o
   `unchanged`; niente `AccessDenied`, `cost_cap` o errori KMS.

- **Mandami:** una foto per passo.

### 7.5 Grande ingestion EJ200 (300-400 file)

I file li sceglie il programma, non Copilot: Copilot non legge EJ200 (né i nomi dei file). Il
programma guarda solo percorso, grandezza e data degli originali, mai il contenuto; a schermo
solo conteggi. Ordine: **1.** i documenti citati dalle stampe EJ200 (issue citata e ultima);
**2.** gli altri documenti nelle stesse cartelle; **3.** l'ultima issue degli altri, i più
recenti prima, divisi tra RDR, RN ed EF. Fuori: non PDF, file sotto 2 KB, doppioni, issue
vecchie. Gli originali in `raw/` non si toccano: si copia nel campione di test.

**A. ✅ Prompt L (9-12): cosa ha detto Copilot.** Nel codice non c'è un tetto di file. Il «20
per tipo» è una regola del progetto (D-144 in `stato.yaml`): per RN e RI vale ancora, quindi
serve la nuova autorizzazione scritta (B). Giro del 19-11: 46 file, 8,35 $ (circa 0,19 $ a file).
Per 350 file: circa 60-70 $, fino a 150-170 $ se molti RN sono scansionati; tetto 300 $ a giro;
diverse ore. Un giro interrotto riparte saltando i file già fatti. Il lucchetto scade dopo 24 ore.

**B. Prompt M a Copilot** (in **Agent**, finestra con solo `ingestion_v2`, niente «Allow all»;
poi 7.1 e di nuovo **Ask**):

```text
In stato.yaml aggiungi una decisione nuova dopo D-144, nello stesso formato: il 9-12-2026
l'azienda ha chiesto all'utente di caricare nel campione di test QA (ingestion-v2-test-qa/)
fino a 400 PDF EJ200 tra RDR, RN e RI, scelti dal comando ej200-scegli della cycle validation,
per la grande ingestion EJ200; supera il limite di 20 file per tipo di D-144 per RN e RI. Gli
originali in raw/ restano solo in lettura. Cambia solo stato.yaml e dimmi il numero della
decisione.
```

- ✅ Fatto e salvato (7.1) il 9-12 sera: decisione **D-146** (fino a 400 PDF EJ200).
- **Deve uscire:** il numero della decisione nuova; poi 7.1. **Mandami:** la fine di 7.1.

**C. Scegliere i file** (cartella `app_cycle_validation_v2`, gratis, dopo `aws sso login` QA).
Prima solo i conteggi; niente viene copiato.

```powershell
[Console]::OutputEncoding = [Text.Encoding]::UTF8; $env:PYTHONIOENCODING = "utf-8"
if ((Split-Path -Leaf (Get-Location)) -ne "app_cycle_validation_v2") { "FERMO: prima entra nella v2 (0.1)." } else {
$o = "Manufacturing AI/raw/"; $ej = @("--originali", "${o}RDR - ", "--originali", "${o}RN/", "--originali", "${o}EF/", "--campione", "Manufacturing AI/ingestion-v2-test-qa", "--stampe", "C:\stampe-ej200", "--quanti", "350")
uv run cycle-validation ej200-scegli --bucket (Get-Content data/bucket.txt) --regione eu-south-1 @ej }
```

- **Deve uscire:** `Originali EJ200 in raw: RDR … · RN … · EF …`, `Tolti: …`, `Documenti
  candidati`, `Fonti delle stampe: N · trovate su S3 M`, `Già nel campione QA`, `Da aggiungere:
  N · citati … · cartelle dei citati … · ultima issue … · per tipo RDR … · RN … · RI … · N MB`
  e `Niente copiato`.
- **Mandami:** la foto. Claude dice se copiare così o cambiare `--quanti`.

**D. Copiare** (dopo B e dopo l'ok di Claude): lo stesso blocco C con ` --copia` prima
dell'ultima `}`.

- **Deve uscire:** `Copiati: N` e `Campione QA, PDF EJ200 per tipo: RDR … · RN … · RI …`.
- **Mandami:** la foto.

**E. Il giro da SageMaker.** Nello spazio SageMaker apri `avvio_sagemaker.ipynb` nella cartella
`ingestion_v2`. Cella 1: `PROGRAM = "ej200"` (su un'istanza piccola `WORKERS = 2`). Poi le celle
in ordine, dalla 1 alla 6:

- cella 4 deve dire `Lucchetto: assente, si può lanciare.`;
- cella 5 è il giro (ore): per fermarlo solo **Interrupt** (libera il lucchetto), mai chiudere
  il kernel;
- cella 6: `Indice: published`, `Versione nuova: sì`, costo e conteggi.

- **Mandami:** la foto della **sola cella 6**. Le celle 5 e 7 hanno nomi e link dei file EJ200:
  niente foto. Prima di salvare il notebook: **Edit → Clear All Outputs**.
- **Dopo:** `prova-ej200` sulle stampe; i Warning del Task Code devono calare.

**F. Prompt N a Copilot: il guardiano della notte** (in **Agent**, finestra con solo
`ingestion_v2`, niente «Allow all»; poi 7.1 e di nuovo **Ask**):

```text
Devo lanciare stanotte da SageMaker la grande ingestion EJ200 (circa 400 PDF nel campione di
test QA, D-146) senza nessuno davanti. Aggiungi un guardiano che la controlla e la ferma per
sempre se qualcosa va storto. Regole: non leggere data/, i PDF, gli output o i nomi dei file
EJ200; non lanciare l'ingestion vera e non chiamare AWS; non cambiare il comportamento di
giorno (celle 1-7 di avvio_sagemaker.ipynb uguali). Prima leggi il codice e trova: dove si
calcola il costo e il tetto di 300 $, come funzionano lucchetto, ripresa e Interrupt, quando
si pubblica l'indice, dove si chiamano Bedrock e gli altri servizi AWS.

1. Avanzamento: il giro scrive ogni volta che finisce un documento un file
   notte/progresso.json (scrittura atomica: file temporaneo e rename) con solo conteggi:
   documenti fatti, falliti e saltati per tipo (RDR, RN, RI), costo finora, quelli in corso con
   un id interno (hash, mai il nome), da quando e a quale tentativo, e l'ora dell'ultimo
   documento finito.
2. Fermata pulita: SIGTERM e SIGINT fanno la stessa cosa di Interrupt (lucchetto liberato,
   niente pubblicazione, ripresa possibile). Test.
3. Tempi limite sulle chiamate: per Bedrock e per gli altri client boto3 connect_timeout 10 s,
   read_timeout 300 s, retries adaptive con al massimo 5 tentativi. Un documento che fallisce
   dopo i tentativi è contato come fallito e il giro va avanti.
4. Tetto di costo per la notte: un parametro (di base 120 $). Prima di cominciare un documento,
   se costo finora + costo stimato del documento supera il tetto, il giro non lo comincia e si
   ferma pulito. Il tetto di 300 $ resta.
5. Il guardiano, ingestion_v2/notte.py, lancia il giro come processo figlio (stessi parametri
   della cella 5: PROGRAM, WORKERS, cartelle QA di test) e ogni 60 secondi controlla
   progresso.json. Ferma il giro se:
   - tempo totale oltre MAX_ORE (di base 10);
   - nessun documento finito da MAX_MINUTI_FERMO (di base 30);
   - un documento in corso da più di MAX_MINUTI_DOCUMENTO (di base 40);
   - giro in tondo: lo stesso documento oltre 3 tentativi, o documenti finiti più di quelli
     nel campione;
   - costo oltre il tetto della notte;
   - errori: 10 falliti di fila, o più del 30% falliti dopo almeno 30 documenti;
   - progresso.json che manca o non cambia per 15 minuti;
   - disco libero sotto 2 GB o memoria oltre il 90%.
   Per fermare: SIGINT al figlio, attesa fino a 10 minuti, poi SIGTERM, poi SIGKILL (in quel
   caso scrive che il lucchetto può restare). Dopo una fermata scrive notte/FERMATO con il
   motivo; finché quel file c'è, il guardiano non parte. Non rilancia mai il giro da solo.
6. Prima di partire controlla e, se una cosa non va, non parte: lucchetto assente, FERMATO
   assente, cartelle di test QA (mai PROD), PDF nel campione per tipo e in tutto non oltre 400,
   disco libero almeno 5 GB, nessun altro giro in corso. Con PROVA=True fa solo questi
   controlli e scrive «Pronto per la notte: sì» o «no» con il motivo, senza spendere niente.
7. Pubblicazione: solo se il giro è finito da solo e i falliti sono al massimo il 10%; il
   controllo «oltre il 10% di documenti in meno» resta. Altrimenti niente pubblicazione e lo
   scrive.
8. A schermo e in notte/stato.json solo conteggi, mai nomi o link: inizio, durata, documenti
   per tipo (fatti, falliti, saltati), costo, esito (in corso, finito, fermato con il motivo),
   lucchetto, «Indice: published» o no, «Versione nuova: sì» o no. L'output del figlio va in
   notte/giro.log; aggiungi notte/ al .gitignore.
9. In avvio_sagemaker.ipynb aggiungi in fondo due celle: «Notte» (PROVA = True o False; lancia
   il guardiano e aspetta, una riga di conteggi ogni 10 minuti, così il kernel resta occupato)
   e «Stato» (legge notte/stato.json).
10. Test con un giro finto (nessuna chiamata AWS) per ogni motivo di fermata, per la fermata
    pulita, per FERMATO, per la prova e per la pubblicazione saltata. Lancia tutti i test, il
    lint e i tipi come da regole del progetto.

Alla fine scrivi: i file cambiati, dove hai messo il tetto e i tempi limite, cosa succede a
lucchetto e pubblicazione in ogni fermata, quanti test e l'esito, e l'ultima riga
«Test verdi: sì» oppure «Test verdi: no» con il motivo. Non fare commit.
```

- **Deve uscire:** l'elenco dei file, le risposte e `Test verdi: sì`.
- **Mandami:** la foto della risposta finale; poi 7.1.
- ✅ Fatto il 10-12 notte. Il tetto della notte sta in `night.py` e nella cella 8
  (`TETTO_NOTTE_USD`, mai oltre 300); prima di ogni documento somma costo finora, stime dei
  documenti in corso e stima del nuovo (0,05 $ più 0,04 $ a pagina). Bedrock: 5 tentativi del
  client dell'app, ognuno nel registro di spesa (D-40, D-41). Fermata del guardiano: lucchetto
  liberato, niente pubblicazione, `FERMATO`; ripresa dai documenti non finiti.

**G. ✅ Prompt P (10-12 notte): i limiti del giro EJ200.** Il giro fa tutti i 400 PDF: nessun
limite di documenti, pagine o tempo. Limiti: costo 300 $ a giro (stima prenotata prima di ogni
chiamata; oltre, le chiamate sono rifiutate, i documenti restano `blocked` e si rifanno al giro
dopo), `INGESTION_RUN_WORKERS = 4` già nella task definition; nel codice 3 tentativi a
chiamata, 900 s di attesa massima, 20 pagine Decision di un RDR a chiamata, lucchetto 24 ore,
calo massimo 10%. Stima: circa 75 $ (150-170 $ con molti RN scansionati). Il testo del prompt:

```text
In docs/allegati_deploy_qa/ej200/4_task-definition.json e nel codice che la legge: quali
variabili limitano il costo di un giro, il numero di documenti, le pagine, i worker o il
tempo, con che valore, e cosa succede quando il limite si raggiunge? Il campione di test QA
ora ha 400 PDF EJ200 (D-146): con questi valori il giro li fa tutti? Scrivi solo nomi delle
variabili, valori e conclusione; niente bucket, account o percorsi. Non cambiare niente.
```

- **Deve uscire:** l'elenco delle variabili con i valori e «li fa tutti: sì» oppure «no» con il
  motivo.
- **Mandami:** la foto. Se un limite è troppo basso, Claude dice come alzarlo (cella 1 o 3).
