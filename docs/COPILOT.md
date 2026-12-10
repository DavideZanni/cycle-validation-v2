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
- **Se esce `Sei nella v2, ramo develop`:**

```powershell
git checkout --quiet feature/cycle-validation-v2; git merge --quiet --no-edit origin/develop; git push --quiet origin feature/cycle-validation-v2; git branch --show-current
```

  Deve uscire `feature/cycle-validation-v2`.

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

**Già fatto:** ✅ v2 in `develop`, pipeline verde, immagine nuova in ECR (9-12) · ✅ campione
EJ200 di test a 400 PDF: RDR 324 · RN 70 · RI 6 (D-146) · ✅ guardiano della notte (Prompt N) ·
✅ il giro fa tutti i 400 PDF, circa 75 $ (Prompt P) · ✅ guardiano salvato su
`feature/ingestion-v2` (7.1, 10-12).

### Passo 1 · Il giro EJ200 di giorno, con una macchina più grande

Campione pronto: 400 PDF (RDR 324 · RN 70 · RI 6); un solo giro `ej200` li fa tutti e tre.
Costa circa 60-90 $ (tetto del codice 300 $); con 4 worker circa 2-5 ore. Si usa il notebook di
sempre (celle 1-6) con il codice di `develop`; ci sei tu davanti, quindi niente guardiano.
**Lancialo per primo la mattina**: mentre gira fai i passi 2 e 3.

1. ✅ **Macchina più grande.** SageMaker Studio → **JupyterLab** → lo spazio → **Stop**; quando dice
   **Stopped**: **Instance** `ml.m5.xlarge` (se non c'è: `ml.m5.2xlarge`; mai `g4dn`, ha una
   scheda grafica inutile), **Storage (GB)** `20`. **Non** cliccare **Update image** né
   **Update patch version**. Poi **Run space** → **Running** → **Open JupyterLab**.
2. ✅ **Codice di `develop` con la pull** (10-12: `a5e00b7`, stash fatto). Terminal di SageMaker (si apre nella cartella home, va
   bene così):

```bash
cd "$(dirname "$(ls -d ~/*/ingestion_v2 | head -1)")" && git branch --show-current && git status --short && df -h ~ | tail -1
```

   *Deve uscire:* `develop`, la riga del disco con `Avail` almeno 5G e, da `git status`, i file
   cambiati a mano su SageMaker. Visti il 10-12: ✅ `M batch.py` e `M 4_task-definition.json`
   (civil), `?? test_qa_sagemaker.ipynb`; disco 20G libero. Il 10-12 c'è anche la copia di
   sicurezza di prima in `~/ingestion_v2_prima`.

   **2a. ✅ Cosa era cambiato in `batch.py`** (10-12: l'input `RM/manuali/` del campione civile,
   D-140, già in `develop` dal 24-11; lo stash non perde niente):

```bash
git diff --stat && git diff ingestion_v2/src/ingestion/batch.py | head -40
```

   **2b. Mettere da parte i due file e fare la pull** (con `git stash` restano salvati e si
   possono riprendere):

```bash
git stash push -m "sagemaker prima del 10-12" -- ingestion_v2/docs/allegati_deploy_qa/civil/4_task-definition.json ingestion_v2/src/ingestion/batch.py && git pull && git log --oneline -1 && ls ingestion_v2/avvio_sagemaker.ipynb && git stash list && grep -c SAMPLE_MANUALS ingestion_v2/src/ingestion/batch.py
```

   *Deve uscire:* l'ultimo commit di `develop` (quello dell'ingestion del 9-12),
   `ingestion_v2/avvio_sagemaker.ipynb`, la riga `stash@{0}: ... sagemaker prima del 10-12` e un
   numero da 1 in su (il D-140 c'è anche nel codice nuovo).
   **Mandami:** la foto di 2a e 2b. Solo il notebook copiato a mano non basta: lancia il
   codice di `ingestion_v2`, che su SageMaker era di 20 giorni prima.

   **Se la pull non va** (chiede utente o password, o dà errore): il codice con lo zip fatto da
   git (dentro solo il codice salvato, niente `data/`, output, `.env` o `.venv`).

   **a. Sul PC**, terminale di VS Code nella cartella `ingestion_v2`:

```powershell
git fetch --quiet origin develop; git -C (git rev-parse --show-toplevel) archive --format=zip -o "$HOME\Desktop\ingestion_v2.zip" origin/develop ingestion_v2; git log --oneline -1 origin/develop
```

   *Deve uscire:* l'ultimo commit di `develop` (quello dell'ingestion del 9-12); sul Desktop
   c'è `ingestion_v2.zip`.

   **b. In JupyterLab:** barra a sinistra → **Upload** (freccia in su) → lo zip dal Desktop
   (in una cartella qualsiasi: il comando dopo lo trova da solo).

   **c. Terminal di SageMaker** (si apre nella cartella home, va bene così):

```bash
cd "$(dirname "$(ls -d ~/*/ingestion_v2 | head -1)")" && Z="$(find ~ -name ingestion_v2.zip | head -1)" && cp -r ingestion_v2 ~/ingestion_v2_prima && unzip -o -q "$Z" && ls ingestion_v2/avvio_sagemaker.ipynb && rm "$Z" && df -h ~ | tail -1
```

   *Deve uscire:* `ingestion_v2/avvio_sagemaker.ipynb` e la riga del disco con `Avail` almeno
   5G. La copia di prima resta in `~/ingestion_v2_prima` (per tornare indietro). Sul PC cancella
   lo zip dal Desktop.

3. ✅ (10-12: `develop @ a5e00b7`, worker 4, tetto 300, versione pubblicata del 29-11, lucchetto
   assente.) Apri `avvio_sagemaker.ipynb`. Cella 1: `PROGRAM = "ej200"`, `WORKERS = 4`. Celle 1, 2, 3, 4
   una alla volta:
   - cella 2: `Codice: develop @ <commit>`, lo stesso del punto 2; «con modifiche locali» va
     bene (il notebook stesso, cambiato nella cella 1, o lo zip);
   - cella 3: stampa le impostazioni, bucket compreso: **niente foto**; controlla solo
     `INGESTION_RUN_WORKERS = 4`;
   - cella 4: `Lucchetto: assente, si può lanciare.`
4. ✅ (10-12: finito in circa 20 minuti, codice 0 «giro completo», 18 $, 1187 chiamate; 400
   input, 0 falliti, 48 saltati, 3 doppi, 312 ok, 88 da rivedere, 68 markdown incompleti.)
   **Cella 5** (il giro). Resta vicino e guarda ogni 30-60 minuti:
   - va avanti (escono righe nuove);
   - la memoria in basso (**Instance MEM**) resta sotto il 90%.

   La cella 5 scrive poco (solo avvisi e il riepilogo alla fine). **Per vedere se va avanti**,
   in un Terminal di SageMaker (File → New → Terminal); stampa solo conteggi, niente nomi di
   file:

```bash
cd "$(dirname "$(ls -d ~/*/ingestion_v2 | head -1)")/ingestion_v2" && ps -eo etime,time,%cpu,%mem,args | grep "[i]ngestion.cli run" | cut -c1-80; .venv/bin/python - <<'EOF'
import json, boto3, collections, datetime
td = json.load(open("docs/allegati_deploy_qa/ej200/4_task-definition.json"))["containerDefinitions"][0]
env = {e["name"]: e["value"] for e in td["environment"]}
b, p = env["INGESTION_STORE_BUCKET"], env["INGESTION_STORE_PREFIX"]
s3 = boto3.client("s3", region_name=env["INGESTION_MODEL_REGION"])
oggi = datetime.datetime.now(datetime.timezone.utc).date()
conta = collections.Counter()
for page in s3.get_paginator("list_objects_v2").paginate(Bucket=b, Prefix=p):
    for o in page.get("Contents", []):
        if o["LastModified"].date() == oggi:
            conta[o["Key"][len(p):].split("/")[0]] += 1
for k, v in sorted(conta.items()):
    print(f"{v:5}  {k}")
print("Scritti oggi:", sum(conta.values()), "alle", datetime.datetime.now().strftime("%H:%M"))
EOF
```

   *Deve uscire:* una riga del processo (`etime` = da quanto gira, `time` = tempo di CPU usato)
   e i file scritti oggi nell'output di test, cartella per cartella. Rilanciato dopo 10-15
   minuti, `time` e «Scritti oggi» devono crescere. Se non c'è la riga del processo, il giro è
   finito o morto: guarda la cella 5.

   Tieni aperta la scheda del browser e il PC acceso: se si chiude, il giro va avanti ma la
   cella 5 perde le righe e il `run_id`, e la cella 6 non sa più quale giro guardare.
   **Interrupt** (mai chiudere il kernel o lo spazio) se per 30 minuti non esce niente di nuovo,
   se escono errori uno dopo l'altro o se la memoria passa il 90%: poi foto della sola barra in
   basso a Claude. La cella 5 ha nomi di file EJ200: niente foto.
5. ✅ (10-12: `published`, versione nuova sì, lucchetto assente, elenco completo; indice: 391
   documenti, 4 conflitti, 0 non letti.) **Alla fine:** cella 6. *Deve uscire:* `Indice: published`, `Versione nuova: sì`, costo e
   conteggi.
6. **Macchina piccola di nuovo:** **Stop** → Instance `ml.t3.medium` → **Run space**. Una riga
   al responsabile: macchina più grande per un giorno, per la grande ingestion EJ200 (D-146).

- **Mandami:** la foto della **sola cella 6**. Prima di salvare il notebook: **Edit → Clear All
  Outputs**.
- **Se il giro si ferma a metà** (Interrupt o errore): rilanciato con le celle 4 e 5, salta i
  file già fatti.
- **Dopo:** `prova-ej200` sulle stampe (passo 5): i Warning del Task Code devono calare.

### Passo 2 · Accendere la v2 in QA (Force new deployment, mentre il giro va)

Console AWS, profilo **QA**, regione `eu-south-1`:

1. **Elastic Container Service** → **Clusters** → il cluster della cycle validation QA.
2. Tab **Services** → il servizio della cycle validation → **Update**.
3. Spunta **Force new deployment** → **Update** in fondo alla pagina.
4. Tab **Tasks**: aspetta che il task nuovo sia **Running** e quello vecchio sparisca (5-10
   minuti).
5. Clicca il task nuovo → **Logs**: cerca `Knowledge loaded in N s`.

- **Mandami:** la foto del servizio con il task nuovo e delle prime righe del log.

### Passo 3 · Prove dal frontend QA (dopo il passo 2)

Sul frontend di QA, «CV v2»: un ciclo **MOS** (il più lungo), un **DR** («è un DR?» **sì**,
serial e condition dalla stampa o `-`), un **EJ200**, e un DR scegliendo MOS (deve dire
«Modulo sbagliato»). Dettagli nella sezione 4.

- **Deve uscire:** risultati in meno di 10 minuti; nella colonna delle macchine targhe OK (in QA
  Redshift si raggiunge).
- **Mandami:** l'intestazione dei risultati e le righe con Error o Warning.

### Passo 4 · Togliere la v1 da `develop` (solo dopo il passo 3 riuscito)

Prima dillo al collega. Terminale nella v2 (0.1), poi il blocco del paragrafo **6.5**.

- **Mandami:** la foto della parte finale.

### Passo 5 · Dopo il giro EJ200: `prova-ej200` sulle stampe

I Warning del Task Code devono calare. Claude dà il blocco quando il giro è finito.

### Passo 6 · Dopo, quando Claude lo dice

- Togliere la storia vecchia del ramo feature (6.3), dopo averlo detto al collega.
- Ingestion su ECS: controllo cartelle (7.3), primo giro (7.4); il guardiano (celle 8 e 9) per
  i giri di notte.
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

### 4.1 Controllare a mano un DR

Regole in `DOCUMENTAZIONE.md` 6.6.

**Trovare il documento giusto (DR, manuale, versione, pagina).** I codici si leggono dalla
stampa e si scrivono solo nel terminale. Dove sono nella stampa: numero del DR dopo
«D.R. CASE #» (operazione NOTE e raccordatura); manuale del motore dopo «OEM:» nell'ultima pagina
con operazioni; task SPM dopo «SP.ORIG.» (nella riga «SCHEDA :» o da solo). Il blocco chiede un
codice alla volta (Invio vuoto per finire) e dice in quale documento della conoscenza sta:
tipo, codice, versione, titolo, pagine, righe e il file `.md` (si apre in VS Code, Ctrl+G e la
riga). Gratis.

```powershell
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$foto = (Get-ChildItem eval/casi/aziendali/conoscenza -Directory -Filter "foto-*" | Sort-Object Name | Select-Object -Last 1).FullName
$kb = "$foto/Manufacturing AI/ingestion-v2-test-qa-output/knowledge/civil/"; $v = $kb + (Get-Content ($kb + "current.json") | ConvertFrom-Json).path
$man = (Get-Content "$v/manifest.json" -Raw -Encoding UTF8 | ConvertFrom-Json).documents
while (($t = Read-Host "Codice (Invio vuoto per finire)")) {
  $hits = Get-ChildItem "$v/documents" -File | Select-String -SimpleMatch $t
  if (-not $hits) { "  non è nella conoscenza"; continue }
  $hits | Group-Object Path | ForEach-Object {
    $leaf = Split-Path $_.Name -Leaf
    $d = $man | Where-Object { (Split-Path $_.file -Leaf) -eq $leaf } | Select-Object -First 1
    $marks = @(Select-String -Path $_.Name -Pattern '<!-- page (\d+) -->')
    $pages = foreach ($h in $_.Group) { $m = $marks | Where-Object LineNumber -le $h.LineNumber | Select-Object -Last 1; if ($m) { $m.Matches[0].Groups[1].Value } }
    "  {0} · {1} · versione {2} · {3}" -f $d.kind, $d.code, $d.version, $d.title
    "    pagine {0} · righe {1} · {2}" -f (($pages | Sort-Object -Unique) -join ", "), (($_.Group.LineNumber | Select-Object -First 8) -join ", "), $_.Name
  }
}
```

- **Deve uscire:** per ogni codice una o più righe `tipo · codice · versione · titolo` e sotto
  pagine, righe e file; oppure `non è nella conoscenza`. Il PDF da aprire è quello con quel
  codice e quella versione (le altre versioni non contano). A Claude solo «trovato in N
  documenti, tipo …» o «non c'è», senza codici.

1. **Dalla stampa, prima di caricare:** il serial dopo «APPLY ON S/N», la condition se c'è, il
   numero «D.R. CASE #», quante operazioni ci sono.
2. **Dal documento del DR** (il PDF del DR, o la sua riga in `dr_recommendations.json`): per
   quel serial e quella condition c'è `Repair`, `Reject` o `Accept as is`? Quali task e quale
   procedura?
3. **Frontend:** carica la stampa, «è un DR?» **sì**, serial e condition dalla stampa (o `-`).
4. **Log:** `2/4 estratte N operazioni`, con serial sì/no e quante condition: N uguale alle
   operazioni della stampa; poi `4/4 fine`.
5. **Riga del DR** (in alto, sulla fonte con `DRCase` e `serialNumber`), deve dire quello del
   punto 2:
   - `Repair` → OK verde, e le operazioni sono controllate;
   - `Reject` / `Accept as is` → Info azzurro «Riparazione non prevista dal DR», operazioni ferme;
   - Error «nessuna corrispondenza» → serial o condition senza recommendation (il messaggio dice
     con quali condition si ripara);
   - Warning `DR_NON_VERIFICATA` → serial o condition mancanti.
6. **Operazioni:** ogni Error e Warning si apre sul manuale (task citato, targa, scheda) e si
   segna se è giusto; degli OK se ne guardano 2-3 a caso. Errore falso = Error su una riga
   giusta; errore mancato = riga sbagliata con OK.
7. **Prove in più (stesso DR):** serial con una cifra cambiata → Error «nessuna corrispondenza»;
   serial `-` → si prende dalla stampa; scegliendo MOS → «Modulo sbagliato».

- **Mandami:** l'intestazione, la riga del DR e le righe Error e Warning, più quello che hai
  visto ai punti 2 e 6 (giusto / errore falso / errore mancato, con il numero dell'operazione).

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

### 6.3 Togliere la storia vecchia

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

### 6.4 Se la v2 in QA non parte

Se non parte o dà errori su tutti i cicli: si torna alla v1 annullando su `develop` il commit
della v2 (`git revert`, un commit nuovo: rimette il buildspec della v1; la v1 è ancora in
`develop` finché non fai 6.5). **Mandami** la foto dell'errore: Claude dà il blocco. Le chiavi
della v2 nel secret possono restare.

### 6.5 Togliere la v1 da `develop`

**Solo dopo** le prove dal frontend QA riuscite (sezione 4) e dopo averlo detto al collega: dopo, tornare alla v1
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
pipeline dell'ingestion c'è, il push la fa partire (7.4).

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

### 7.5 Grande ingestion EJ200

**Fatti (9-12 e 10-12):** il campione di test ha 400 PDF EJ200 (RDR 324 · RN 70 · RI 6),
autorizzati dalla decisione **D-146** in `stato.yaml` (fino a 400; oltre serve un'autorizzazione
nuova). Il giro li fa tutti: nessun limite di documenti, pagine o tempo; tetto 300 $ a giro
(stime prenotate prima di ogni chiamata: oltre, i documenti restano `blocked` e si rifanno al
giro dopo); 4 worker nella task definition; circa 0,19 $ a file (fino a 0,45 $ gli RN
scansionati). Un giro interrotto riparte saltando i file fatti; lucchetto 24 ore. Per i giri di
notte c'è il **guardiano** (celle 8 · Notte e 9 · Stato, Prompt N): tetto della notte 120 $,
ferma il giro come Interrupt, scrive `FERMATO`, non pubblica e non riparte da solo.

**Scegliere e copiare altri file** (cartella `app_cycle_validation_v2`, gratis, dopo `aws sso
login` QA). I file li sceglie il programma, non Copilot (non legge EJ200): solo percorso,
grandezza e data degli originali, a schermo solo conteggi; gli originali in `raw/` non si
toccano. Prima i posti si dividono tra RDR, RN ed EF, poi dentro ogni tipo: citati dalle stampe,
stesse cartelle, ultima issue. Senza `--copia` solo i conteggi.

```powershell
[Console]::OutputEncoding = [Text.Encoding]::UTF8; $env:PYTHONIOENCODING = "utf-8"
if ((Split-Path -Leaf (Get-Location)) -ne "app_cycle_validation_v2") { "FERMO: prima entra nella v2 (0.1)." } else {
$o = "Manufacturing AI/raw/"; $ej = @("--originali", "${o}RDR - ", "--originali", "${o}RN/", "--originali", "${o}EF/", "--campione", "Manufacturing AI/ingestion-v2-test-qa", "--stampe", "C:\stampe-ej200", "--quanti", "400")
uv run cycle-validation ej200-scegli --bucket (Get-Content data/bucket.txt) --regione eu-south-1 @ej }
```

- Solo alcuni tipi: `ej200-aggiungi` al posto di `ej200-scegli` (di base RN ed EF; `--tipo` per
  sceglierli). Per copiare: ` --copia` prima dell'ultima `}`. `--quanti` oltre 400 solo con
  un'autorizzazione nuova.
- **Deve uscire:** `Originali EJ200 in raw: …`, `Già nel campione QA: …`, `Da aggiungere: N · …
  per tipo RDR … · RN … · RI …`; con `--copia` anche `Copiati: N`.
- **Mandami:** la foto.
