# Lavorare sul PC aziendale

**Tu** lanci i blocchi e mandi la foto; **Claude** dice il passo dopo; **Copilot** sempre su
**Ask**. Un passo alla volta.

## 1. Da fare, in fila

| | Passo | Quando |
|:-:|---|---|
| 1 | Aggiornare e salvare la v2 | ✅ 22-12 |
| 2 | Pipeline e deploy in QA | ✅ 22-12 |
| 3 | Domande a Copilot sull'ingestion | ✅ 22-12: si può lanciare |
| 4 | Messaggi: responsabile ✅, collega ✅, cliente | cliente: se non l'hai già fatto |
| 5 | Prova QA: D1, C3 e A3 | **adesso** |
| 6 | Prova QA: «A3 errori» | **adesso** |
| 7 | Prova QA: «stadio 5 A1» | **adesso** |
| 8 | Il giro di ingestion della RN | **adesso** |
| 9 | Prova QA: supporto cuscinetto | 10 minuti dopo l'8 |
| 10 | La scritta «Completed with Warnings» | **adesso**, se il frontend nuovo è online |

RN già caricata su S3 ✅ (22-12). **Non adesso:** produzione, DT, data module, manuale OEM.

**1. Aggiornare e salvare.** Entra nella v2 (sezione 2), poi **2.1**, poi **2.2** Blocco 1 e Blocco 2.
- **Deve uscire:** `## develop...origin/develop` senza `[ahead ...]`. **Mandami:** la fine.

**2. Pipeline e deploy.**
1. **Pipeline** (account **CI/CD**, `eu-south-1`): tutti i passi verdi (10-20 minuti).
2. **ECR** (account **QA**): in cima un'immagine **nuova** con `latest`.
3. **ECS** (account **QA**): servizio della cycle validation → **Update** → **Force new
   deployment**; aspetta il task nuovo *Running*.
- **Deve uscire:** nel log `Knowledge loaded in N s` e `Configurazione: modello …, EJ200 acceso`.
- **Mandami:** pipeline verde e riga `Configurazione`.

**4. Messaggio al cliente:** i documenti di `docs\DOCUMENTI_MANCANTI.txt`, paragrafo «Da chiedere al
cliente» (copia anche le righe da 1 a 5, con i codici).
- **Mandami:** che cosa hai avuto e con che issue.

**5. Prova QA: D1, C3 e A3.**
- **Deve uscire:** D1 025, C3 037 e A3 050 Op. «No errors found»; A3 020 e 040 «Calcolo del manuale:
  1,25 × 0,25 mm = 0,31 mm», se il documento scrive la profondità di 0,25 mm; D1 020, se è Error o
  «Verifiche in disaccordo», dice cosa c'è nel ciclo e cosa nel manuale.
- **Mandami:** queste righe. Per D1 anche la stampa alla 020, 022 e 040 e la pagina 3 della RI
  (tabelle 1 e 2, figura 4).

**6. Prova QA: «A3 errori»** (`e9b74c84`).
- **Deve uscire:** 3 Error; Task Code della 025 «Task code non nel manuale, probabilmente
  sbagliato»; 035 OK o N/A «Controllo visivo»; 020 N/A «presa in carico del pezzo»; targhe OK.
- **Mandami:** intestazione, righe 020, 025, 035 e il log da `0/4` a `4/4`.

**7. Prova QA: «stadio 5 A1».**
- **Deve uscire:** 0 Error; 010 N/A «prelievo e identificazione del pezzo».
- **Mandami:** intestazione e riga 010.

**8. Il giro di ingestion della RN.** I file già fatti si saltano, anche quelli «da rivedere»: deve
lavorarne pochissimi, in pochi minuti e per pochi dollari. Apri `avvio_sagemaker.ipynb` in
`ingestion_v2` su SageMaker. **Non fare la pull** e non usare la cella 8 (Notte): si ferma sopra i 400 PDF.
1. Cella 1: `PROGRAM = "ej200"`, `WORKERS = 2`. Poi le celle 2, 3 e 4, una alla volta.
   *Deve uscire* nella 2: `Codice: develop @ a5e00b7` (con un altro codice **fermati** e dimmelo: può
   rifare tutti i file). Nella 4: `Lucchetto: assente, si può lanciare.`
2. Cella 5: il giro. Tieni aperta la scheda. Dopo 5 minuti, se gira ancora, apri un Terminal di
   SageMaker (File → New → Terminal) e lancia questo (0 $, solo conteggi):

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

   Se i numeri continuano a crescere, o dopo 15 minuti gira ancora: **Interrupt** sulla cella 5 (mai
   chiudere il kernel) e dimmelo.
3. Cella 6. *Deve uscire:* `Indice: published`, `Versione nuova: sì`, costo e conteggi (circa 700
   saltati).
4. **Edit → Clear All Outputs**, salva, poi **Stop** dello spazio.
- **Mandami:** la foto della **sola cella 6** (le celle 3, 5 e 7 hanno bucket o nomi di file).

**9. Prova QA: supporto cuscinetto** (senza deploy).
- **Deve uscire:** fonte RN Warning «Edizione del documento diversa da quella citata» (09 contro 15,
  giusto); 067 e 069 controllate sulla RN. Un Error lì può essere solo la differenza tra le issue.
- **Mandami:** intestazione e righe.

**10. «Completed with Warnings».** Ricarica la pagina con **Ctrl+F5** e rifai C2.
- **Deve uscire:** «Completed with Warnings». **Mandami:** la foto della testata.

---

## 2. I blocchi (terminale di VS Code)

**Entrare nella v2:**

```powershell
$c = @(Get-ChildItem $env:CV_PROGETTI -Directory -Depth 1 -Filter app_cycle_validation_v2)
if ($c.Count -eq 1) { Set-Location $c[0].FullName; "Sei nella v2, ramo " + (git branch --show-current) } else { "FERMO: cartelle app_cycle_validation_v2 trovate: " + $c.Count }
```

- **Deve uscire:** `Sei nella v2, ramo develop`. Con un altro ramo: fermati e dimmelo.

### 2.1 Aggiornare il codice sul PC

```powershell
$ramo = git branch --show-current; if ($ramo -eq "feature/dt" -and -not $versione) { $versione = "dt" }
$tmp = Join-Path $env:TEMP "cv2-aggiornamento"; Remove-Item -Recurse -Force $tmp -ErrorAction SilentlyContinue
git clone --quiet --depth 1 https://DavideZanni@github.com/DavideZanni/cycle-validation-v2.git $tmp
if ($versione) { git -C $tmp fetch --quiet --depth 1 origin $versione; git -C $tmp checkout --quiet FETCH_HEAD; "versione: " + (git -C $tmp rev-parse --short HEAD) }
$qui = (Get-Location).ProviderPath; $mirror = "src", "tests", "prompts", "eval\varianti", "examples"
$ok = (Test-Path "$tmp\src\cycle_validation\pipeline.py") -and ((Split-Path -Leaf $qui) -eq "app_cycle_validation_v2") -and -not ($versione -eq "dt" -and $ramo -ne "feature/dt"); if (-not $ok) { "FERMO: download non riuscito, terminale non nella cartella app_cycle_validation_v2 o versione dt fuori da feature/dt. Niente cambiato." }
if ($ok) { $tolti = @(foreach ($d in $mirror) { if (Test-Path $d) { Get-ChildItem $d -Recurse -File | Where-Object { $_.FullName -notmatch '\\__pycache__\\' -and -not (Test-Path -LiteralPath (Join-Path $tmp $_.FullName.Substring($qui.Length + 1))) } } }) + @(Get-ChildItem docs -File -Filter *.md | Where-Object { -not (Test-Path -LiteralPath "$tmp\docs\$($_.Name)") -and -not (git ls-files -- "docs/$($_.Name)") }); $tolti | ForEach-Object { "tolto: " + $_.FullName.Substring($qui.Length + 1); Remove-Item -LiteralPath $_.FullName -Force } }
if ($ok) { foreach ($d in $mirror) { robocopy "$tmp\$d" $d /MIR /XD __pycache__ /NFL /NDL /NJH /NJS /NP | Out-Null }; foreach ($d in "docs", "config") { robocopy "$tmp\$d" $d /E /NFL /NDL /NJH /NJS /NP | Out-Null } }
if ($ok) { Copy-Item "$tmp\app_backend.py", "$tmp\requirements.txt", "$tmp\pyproject.toml", "$tmp\README.md", "$tmp\.gitignore" . -Force; Copy-Item "$tmp\eval\errori-noti.yaml", "$tmp\eval\campagna.yaml" eval -Force }
if ($ok) { Remove-Item -Recurse -Force eval\casi\sintetici, eval\modelli -ErrorAction SilentlyContinue; Get-ChildItem src, tests -Recurse -Directory -Filter __pycache__ | Remove-Item -Recurse -Force; Remove-Item -Recurse -Force .pytest_cache, .mypy_cache, .ruff_cache -ErrorAction SilentlyContinue }
if ($ok) { Set-Content .python-version "3.14" -Encoding ascii }
Remove-Item -Recurse -Force $tmp -ErrorAction SilentlyContinue; Remove-Variable versione -ErrorAction SilentlyContinue
if ($ok) { uv run pytest }
```

- **Deve uscire:** forse qualche `tolto: ...`, poi `... passed`, nessun `failed`.
- **Mandami:** l'ultima riga e le righe `tolto:` (con `failed`: l'elenco `FAILED`).

### 2.2 Salvare nel repository aziendale

**Il push su `develop` fa partire la pipeline di QA.**

**Blocco 1: commit**

```powershell
git rm -r -q --ignore-unmatch eval/casi/sintetici eval/modelli
git rm -r -q --cached --ignore-unmatch docs
git add app_backend.py requirements.txt src tests docs/DOCUMENTAZIONE.md examples eval/errori-noti.yaml eval/campagna.yaml eval/varianti config prompts pyproject.toml uv.lock README.md .gitignore .python-version Dockerfile ../buildspec.yml
git add docs
if (Test-Path vendor) { git add vendor }
git status --short
git commit -m "v2: aggiornamento dal repository personale"
```

- **Deve uscire:** righe `M`/`A`/`D` solo nelle cartelle del `git add`, niente `data/` o `runs/`.
  `nothing to commit` va bene: vai al Blocco 2.

**Blocco 2: push**

```powershell
git fetch --quiet origin develop
$branch = git branch --show-current
$fuori = git diff --name-only --diff-filter=d origin/develop...HEAD | Where-Object { $_ -and $_ -notmatch '^app_cycle_validation_v2/(src|tests|examples|eval/varianti|config|prompts|vendor)/|^app_cycle_validation_v2/(app_backend\.py|requirements\.txt|pyproject\.toml|uv\.lock|README\.md|\.gitignore|\.python-version|Dockerfile|docs/(DOCUMENTAZIONE|NUOVE_FUNZIONALITA)\.md|docs/Appunti[^/]*/[^/]+|eval/errori-noti\.yaml|eval/campagna\.yaml)$|^buildspec\.yml$' }
if ($branch -ne "develop") {
  "FERMO: sei sul branch '$branch', non su develop. Niente push."
} elseif ($fuori) {
  "FERMO: nei tuoi commit ci sono file fuori dalle cartelle previste. Niente push:"; $fuori
} else {
  git merge --quiet --no-edit origin/develop
  if ($LASTEXITCODE -ne 0) {
    git merge --abort; "FERMO: su develop ci sono modifiche che si scontrano con le tue. Niente push."
  } else {
    git push origin develop; git log --oneline -1; git status -sb | Select-Object -First 1
  }
}
```

- **Deve uscire:** `## develop...origin/develop` senza `[ahead ...]`. `Everything up-to-date` va
  bene.

---

## 3. Se qualcosa non va

| Cosa vedi | Cosa fare |
|---|---|
| `Token has expired`, `SSO session` | `aws sso login`, poi rilancia |
| errore sui certificati | chiudi e riapri VS Code; se resta, foto a Claude |
| `FERMO: ...`, `failed`, push rifiutato, `Repository not found` | foto a Claude; mai `--force` |
| pipeline con un passo rosso | foto delle ultime righe del log (copri i secret); non rifare Salvare |
| la v2 in QA non parte | foto a Claude: dà il blocco per tornare indietro (`git revert` su `develop`) |
| targhe Warning, `Server refuses SSL` nel log | Redshift in pausa: chiedi al collega |
| `Failed to publish CloudWatch metric` nel log | niente, non ferma nulla |

**Mai foto di:** `runs\mutazioni\errori.yaml`, `data\errori-nascosti.yaml`, `data\nascosti\`,
`data\pc.env`, `report.md`, `prestazioni.md` interi, `transcripts`,
`runs\manuali-da-ingestionare.txt`, pagine AWS con bucket o account. Nei messaggi a Claude niente
codici veri.
