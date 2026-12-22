# Lavorare sul PC aziendale

**Tu** lanci i blocchi e mandi la foto; **Claude** dice il passo dopo; **Copilot** sempre su
**Ask**. Un passo alla volta.

## 1. Da fare, in fila

| | Passo | Quando |
|:-:|---|---|
| 1 | Aggiornare e salvare la v2 | **adesso** |
| 2 | Pipeline e deploy in QA | dopo il 1 |
| 3 | 5 domande a Copilot sull'ingestion | mentre gira la pipeline |
| 4 | Tre messaggi: responsabile, cliente, collega | mentre gira la pipeline |
| 5 | Prova QA: D1, C3 e A3 | dopo il 2 |
| 6 | Prova QA: «A3 errori» | dopo il 2 |
| 7 | Prova QA: «stadio 5 A1» | dopo il 2 |
| 8 | Il giro di ingestion della RN | dopo il 3, il 4 e **l'ok di Claude** |
| 9 | Prova QA: supporto cuscinetto | 10 minuti dopo l'8 |
| 10 | La scritta «Completed with Warnings» | quando il collega dice che è online |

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

**3. Domande a Copilot** (su **Ask**, cartella `ingestion_v2`, ramo `develop`):

```text
Modalità Ask: non modificare file, non lanciare comandi, non leggere data/ né documenti EJ200.
Guarda solo il codice di ingestion_v2 e rispondi corto, con file e riga.
1. Aggiungo 1 PDF (una RN) al campione EJ200 e rilancio il programma "ej200": i file già fatti si saltano?
   Anche quelli "da rivedere", "blocked" e incompleti?
2. Come vedo, senza spendere, quanti file lavorerà il giro prima di lanciarlo?
3. L'indice pubblicato tiene tutti i documenti di prima?
4. Come abbasso il tetto di spesa solo per questo giro?
5. C'è nel codice un limite al numero di PDF del campione (400, D-146)? Con più file si ferma?
```

- **Deve uscire:** 5 risposte. Conta soprattutto la 1: se i «da rivedere» si rifanno, un giro per un
  file solo può costare circa 100 $.
- **Mandami:** la foto delle risposte.

**4. Tre messaggi.**
- **Responsabile:** l'ok scritto per aggiungere file. L'autorizzazione (D-146) arriva a 400 PDF, il
  campione ne ha già 700. **Mandami:** «ok ricevuto».
- **Cliente:** i documenti di `docs\DOCUMENTI_MANCANTI.txt`, paragrafo «Da chiedere al cliente» (copia
  anche le righe da 1 a 5, con i codici). **Mandami:** che cosa hai avuto e con che issue.
- **Collega del frontend:**

```text
Per i Warning puoi usare il campo cycle_warnings_count, che la v2 manda accanto a
cycle_errors_count. Se cycle_errors_count è 0, _pipeline_errors è vuoto e cycle_warnings_count è
maggiore di 0: "Completed with Warnings". Se il campo manca, resta tutto come oggi.
Il deploy del frontend lo fai tu, giusto? Io faccio quello della cycle validation. Mi scrivi quando è
online?
```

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

**8. Il giro di ingestion** (solo dopo l'ok di Claude). Apri `avvio_sagemaker.ipynb` in
`ingestion_v2`.
1. Cella 1: `PROGRAM = "ej200"`, `WORKERS = 2`. Poi le celle 2, 3 e 4, una alla volta.
   *Deve uscire* nella 4: `Lucchetto: assente, si può lanciare.`
2. Cella 5: il giro. Tieni aperta la scheda. Per fermarlo solo **Interrupt**, mai chiudere il
   kernel. Se lavora molti più file di uno: **Interrupt** e dimmelo.
3. Cella 6. *Deve uscire:* `Indice: published`, `Versione nuova: sì`, costo e conteggi.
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
