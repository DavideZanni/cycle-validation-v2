# Lavorare sul PC aziendale

**Tu** lanci i blocchi e mandi la foto; **Claude** dice il passo dopo; **Copilot** sempre su
**Ask**. Un passo alla volta.

## 1. Da fare, in fila

| | Passo | Quando |
|:-:|---|---|
| 1 | Controllare la RN appena ingestionata | **adesso** |
| 2 | Vedere perché MG209 non è in QA | **adesso** |
| 3 | Messaggio al cliente | **adesso**, se non l'hai già fatto |
| 4 | Aggiornare, salvare, deploy in QA | quando Claude dice che le modifiche sono pronte |
| 5 | Prove QA: D1, C3, A3 e supporto cuscinetto | dopo il 4 |
| 6 | Prove QA: «A3 errori» e «stadio 5 A1» | dopo il 4 |

✅ 22-12: giro di ingestion della RN; «Completed with Warnings» online. **Non adesso:** produzione,
DT, data module, manuale OEM.

**1. Controllare la RN.** Una cella nuova nel notebook `avvio_sagemaker.ipynb`: cerca i file nuovi o
cambiati nell'ultimo giro e ne mette il testo nella cartella `da_controllare` (0 $, legge soltanto).
1. Clicca sulla **cella 6** (quella del codice) e premi **Esc**, poi **B**: sotto compare una cella vuota.
2. Copia tutto il blocco, dalla riga `%%bash` compresa, incollalo nella cella e premi **Shift+Invio**.
   Non serve rilanciare le altre celle.

```bash
%%bash
cd "$(dirname "$(ls -d ~/*/ingestion_v2 | head -1)")/ingestion_v2" && .venv/bin/python - <<'EOF'
import json, re, boto3, pathlib
td = json.load(open("docs/allegati_deploy_qa/ej200/4_task-definition.json"))["containerDefinitions"][0]
env = {e["name"]: e["value"] for e in td["environment"]}
b, p = env["INGESTION_STORE_BUCKET"], env["INGESTION_STORE_PREFIX"]
s3 = boto3.client("s3", region_name=env["INGESTION_MODEL_REGION"])
leggi = lambda k: s3.get_object(Bucket=b, Key=k)["Body"].read().decode("utf-8")
base = p + "knowledge/ej200/"
ora = json.loads(leggi(base + "current.json"))["path"]
def voci(v):
    c = json.loads(leggi(base + v + "catalog.json"))
    return c.get("publications", c.get("documents", [])) if isinstance(c, dict) else c
versioni = sorted(x["Prefix"][len(base):] for pg in s3.get_paginator("list_objects_v2").paginate(Bucket=b, Prefix=base + "v/", Delimiter="/") for x in pg.get("CommonPrefixes", []))
prima = [v for v in versioni if v < ora][-1]
vecchi = {(e["document_id"], e["content_hash"]) for e in voci(prima)}
nuovi = [e for e in voci(ora) if (e["document_id"], e["content_hash"]) not in vecchi]
try:
    dubbi = {u["document_id"]: u["reasons"] for u in json.loads(leggi(base + ora + "uncertainty.json")).get("catalog", [])}
except Exception:
    dubbi = {}
fuori = pathlib.Path.home() / "da_controllare"; fuori.mkdir(exist_ok=True)
for f in fuori.glob("[0-9]*_*.md"):
    f.unlink()
print("Versione", ora, "- prima", prima, "- documenti nuovi o cambiati:", len(nuovi))
for n, e in enumerate(nuovi, 1):
    chiave = f'{ora}text/{e["document_id"]}/{e["content_hash"]}.md'
    testo = leggi(base + chiave)
    nome = re.sub(r"\W+", "_", f'{n}_{e["kind"]}_issue_{e.get("issue")}') + ".md"
    (fuori / nome).write_text(testo, encoding="utf-8")
    pagine = re.split(r"<!--\s*page\s+(\d+)\s*-->", testo)
    vuote = [pagine[i] for i in range(1, len(pagine) - 1, 2) if len(pagine[i + 1].strip()) < 80]
    print(f'\n{nome}  codice {e["code"]}')
    print("  pagine", len(pagine) // 2, "- quasi vuote:", ", ".join(vuote) or "nessuna", "- righe di tabella", len(re.findall(r"^\s*\|", testo, re.M)))
    print("  incompleto:", "si" if e.get("partial") else "no", "- motivi:", ", ".join(dubbi.get(e["document_id"], [])) or "nessuno")
    print("  su S3: knowledge/ej200/" + chiave)
EOF
```

- **Deve uscire:** `documenti nuovi o cambiati:` pochi, e uno è `…_RN_issue_15.md`, con pagine, righe di
  tabella e percorso su S3.
- **Aprilo:** nella barra dei file a sinistra torna alla cartella iniziale (icona della cartella) →
  `da_controllare` → tasto destro sul file della RN → **Open With → Markdown Preview**. Non scaricarlo sul PC.
- **Confrontalo con il PDF:** stesso numero di pagine; issue 15; le tabelle con tutte le righe e i
  numeri giusti (virgole, unità, ±); i passi della riparazione citati dalle operazioni 067 e 069; i
  codici `E2-A-…`; le pagine «quasi vuote» sono figure o testo perso?
- **Mandami:** la foto di quello che esce dalla cella e cosa non torna.
- **Alla fine:** cancella la cartella `da_controllare` (tasto destro → Delete), poi **Edit → Clear All
  Outputs**, salva, **Stop** dello spazio. La cella può restare: non contiene codici.

**2. MG209 è arrivato?** Entra nella v2 (sezione 2), poi:

```powershell
git fetch --quiet origin develop
"sul PC: " + [bool](Select-String -Path src\cycle_validation\checks\missing_details.py -Pattern "MG209" -Quiet)
git grep -q "MG209" origin/develop -- src/cycle_validation/checks/missing_details.py; "su develop: " + ($LASTEXITCODE -eq 0)
```

- **Deve uscire:** due righe con `True` o `False`. Due `True`: manca solo il deploy su ECS.
- **Mandami:** le due righe.

**3. Messaggio al cliente:** i documenti di `docs\DOCUMENTI_MANCANTI.txt`, paragrafo «Da chiedere al
cliente» (copia anche le righe da 1 a 5, con i codici).
- **Mandami:** che cosa hai avuto e con che issue.

**4. Aggiornare, salvare, deploy.** Entra nella v2 (sezione 2), poi **2.1**, poi **2.2** Blocco 1 e Blocco 2. Poi:
1. **Pipeline** (account **CI/CD**, `eu-south-1`): tutti i passi verdi (10-20 minuti).
2. **ECR** (account **QA**): in cima un'immagine **nuova** con `latest`.
3. **ECS** (account **QA**): servizio della cycle validation → **Update** → **Force new
   deployment**; aspetta il task nuovo *Running* e il vecchio fermo.
- **Deve uscire:** `Configurazione: modello …, EJ200 acceso` nel log, con l'ora di adesso.
- **Mandami:** la riga `Configurazione` con l'ora.

**5. Prove QA: D1, C3, A3 e supporto cuscinetto.**
- **Deve uscire:** C3 050 e A3 050 Op. «No errors found»; A3 020 e 040 «Calcolo del manuale: 1,25 ×
  0,25 mm = 0,31 mm», se il documento scrive la profondità di 0,25 mm. Supporto cuscinetto: fonte RN Warning
  «Edizione del documento diversa da quella citata» (09 contro 15, giusto); 067 e 069 controllate
  sulla RN.
- **Mandami:** intestazione e righe di ogni ciclo.

**6. Prove QA: «A3 errori»** (`e9b74c84`) **e «stadio 5 A1».**
- **Deve uscire:** «A3 errori» 3 Error, Task Code della 025 «Task code non nel manuale, probabilmente
  sbagliato», 020 N/A, targhe OK. «stadio 5 A1» 0 Error, 010 N/A.
- **Mandami:** le intestazioni, le righe 020, 025, 035 del primo e 010 del secondo.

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
