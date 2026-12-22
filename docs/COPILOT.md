# Lavorare sul PC aziendale

**Tu** lanci i blocchi e mandi la foto; **Claude** dice il passo dopo; **Copilot** sempre su
**Ask**. Un passo alla volta.

## 1. Da fare, in fila

| | Passo | Quando |
|:-:|---|---|
| 1 | Chat: che cosa risponde l'elenco (F12) | **adesso**, 2 minuti |
| 2 | Figure: dove sono i PDF originali (Copilot e blocco) | **adesso**, 10 minuti |
| 3 | Figure: domanda a Copilot sull'ingestion | **prima di far partire l'ingestion** |
| 4 | Aggiornare, salvare, deploy in QA (figure, marcatura, 0,31 mm, chat) | **adesso**: non aspetta il 2 |
| 5 | Prova delle chat in QA | dopo il 4 |
| 6 | Prove QA: A3, C3 e supporto cuscinetto | dopo il 4 |
| 7 | Prove QA: «A3 errori» e «stadio 5 A1» | dopo il 4 |
| 8 | Messaggio al cliente | in chiamata |

✅ 22-12: chat contate su S3 e domanda a Copilot sul frontend (si salvano; manca l'elenco), giro di ingestion della RN, deploy delle 15:48, prove di D1, C3 e A3, «Completed with
Warnings» online. **Non adesso:** produzione, DT, data module, manuale OEM.

**1. Chat: che cosa risponde l'elenco.** Le chat EJ200 su S3 ci sono: va capito perché la barra non le
mostra. In QA, nella pagina della cycle validation:
1. premi **F12** → scheda **Network** → spunta **Preserve log** → nel filtro scrivi `sessions`;
2. premi **F5** e aspetta 30 secondi;
3. guarda la riga `sessions` che, aperta, ha `/ej200/sessions` nel link, e la scheda **Console**.
- **Deve uscire:** la riga di `/ej200/sessions` con **Status** 200.
- **Mandami:** le colonne Name, Status, Size e Time, e le righe rosse o gialle della Console (copri i
  nomi). Se la riga `/ej200/sessions` non c'è, dimmelo.

**2. Figure: dove sono i PDF originali?** Per leggere un disegno la v2 deve trovare il PDF su S3.

**A. Domanda a Copilot,** su **Ask**, con aperta la cartella `ingestion_v2`:

```text
Devo sapere dove sono su S3 i PDF originali dei documenti EJ200 (RDR, RN, RI) letti dall'ingestion.
Rispondi solo leggendo il codice, la configurazione e i notebook. Non modificare niente, non lanciare niente e non aprire documenti EJ200.
1) Da quali cartelle S3 l'ingestion legge i PDF? Una riga per tipo (RDR, RN, RI): prefisso completo, sottocartelle, e file, funzione e riga dove è scritto. Al posto del nome del bucket scrivi BUCKET.
2) Ci sono altre cartelle con gli stessi PDF (originali raw, campione per la QA, copie locali)? Quale è l'originale e quale la copia?
3) Come nasce il document_id del catalogo dal nome del file PDF? Mostra la funzione. Quali caratteri cambia, taglia i nomi lunghi, che cosa sono gli ultimi 8 caratteri?
4) Il percorso del PDF di partenza si salva da qualche parte (catalogo, manifest, metadati, report)? In quale file e in quale campo?
5) Il numero nel marcatore di pagina del testo è il numero della pagina nel PDF, contando da 1? Quando può essere diverso?
6) Ci sono file di partenza che non sono PDF, o PDF divisi o uniti prima della lettura?
Negli esempi usa nomi inventati. Se una cosa nel codice non c'è, scrivi "non trovato" e non indovinare.
Alla fine fai una tabella: tipo, prefisso S3 dei PDF, originale o copia, file e riga.
```

- **Deve uscire:** la tabella con i prefissi di RDR, RN e RI.
- **Mandami:** la risposta intera (copri il nome del bucket se c'è).

**B. Quanti si trovano.** Entra nella v2 (sezione 2), poi questo blocco: guarda solo i nomi dei file,
non li apre e scrive solo numeri.

```powershell
if ($true) {
  $b = (Get-Content data\bucket.txt -Raw).Trim(); $p = "Manufacturing AI/ingestion-v2-test-qa"
  $t = aws s3api list-objects-v2 --bucket $b --prefix "$p-output/knowledge/ej200/" --query "Contents[].{k:Key,d:LastModified}" --output json --region eu-south-1
  $f = aws s3api list-objects-v2 --bucket $b --prefix "$p/" --query "Contents[].{k:Key,d:LastModified}" --output json --region eu-south-1
  if (-not $t -or -not $f) { "FERMO: S3 non risponde. Fai 'aws sso login' e rilancia." } else {
    $testi = @(($t | Out-String | ConvertFrom-Json) | Where-Object { $_.k -match "/text/[^/]+/" } | Sort-Object { [datetime]$_.d })
    $pdf = @(($f | Out-String | ConvertFrom-Json) | Where-Object { $_.k -like "*.pdf" })
    $cartella = if ($testi.Count) { ($testi[-1].k -split "/text/")[0] } else { "-" }
    $doc = @($testi | Where-Object { $_.k.StartsWith($cartella) } | ForEach-Object { (($_.k -split "/text/")[1] -split "/")[0] } | Sort-Object -Unique)
    $nomi = @{}; $pdf | ForEach-Object { $n = (($_.k -split "/")[-1] -replace "\.pdf$", "" -replace "[^A-Za-z0-9]", "").ToLower(); $nomi[$n] = 1 + $nomi[$n] }
    $si = 0; $doppi = 0
    foreach ($d in $doc) { $n = ($d -replace "-[0-9a-f]{8,}$", "" -replace "[^A-Za-z0-9]", "").ToLower(); if ($nomi[$n]) { $si++; if ($nomi[$n] -gt 1) { $doppi++ } } }
    "documenti: {0}, PDF: {1}, documenti con il loro PDF: {2} (con piu' PDF dello stesso nome: {3})" -f $doc.Count, $pdf.Count, $si, $doppi
  }
}
```

- **Deve uscire:** `documenti: circa 693, PDF: circa 700, documenti con il loro PDF: …`.
- **Mandami:** la riga; e la foto di **pagina 6 della RDR di C3** (i due disegni, leggibile), così
  controllo che la v2 legga i valori giusti.

**3. Figure: domanda a Copilot,** su **Ask**, con aperta la cartella `ingestion_v2`:

```text
Rispondi solo leggendo il codice e la configurazione, senza modificare niente e senza aprire documenti EJ200:
1) come si legge una pagina del PDF: testo del PDF, OCR o immagine della pagina mandata a un modello? Quale modello?
2) che cosa succede ai disegni e alle figure: si perdono, si scrive solo la didascalia, o si trascrivono anche quote, tolleranze e rugosità scritte nel disegno? Che cosa dice il prompt?
3) le immagini delle pagine si salvano su S3? Dove?
4) se cambio il prompt per trascrivere le quote delle figure, un giro nuovo rifà tutti i documenti? Si possono rifare solo le pagine con una figura?
Per ogni punto: file, funzione e riga.
```

- **Mandami:** la risposta.

**4. Aggiornare, salvare, deploy.** Entra nella v2 (sezione 2), poi **2.1**, poi **2.2** Blocco 1 e Blocco 2. Poi:
1. **Pipeline** (account **CI/CD**, `eu-south-1`): tutti i passi verdi (10-20 minuti).
2. **ECR** (account **QA**): in cima un'immagine **nuova** con `latest`.
3. **ECS** (account **QA**): servizio della cycle validation → **Update** → **Force new
   deployment**; aspetta il task nuovo *Running* e il vecchio fermo.
- **Deve uscire:** `Configurazione: modello …, EJ200 acceso` nel log, con l'ora di adesso.
- **Mandami:** la riga `Configurazione` con l'ora.

**5. Prova delle chat in QA.** «New conversation», ciclo EJ200, aspetta il risultato, premi **F5**.
Poi ECS → servizio → **Log**, e nel filtro scrivi `Chat`.
- **Deve uscire:** dopo F5 la chat è ancora a sinistra; nel log `Chat saved: cv_ej200, …` e
  `Chats listed: cv_ej200, N`.
- **Mandami:** la barra a sinistra dopo F5 e le righe del log con `Chat`.

**6. Prove QA: A3, C3 e supporto cuscinetto.** Validazioni nuove, non quelle già aperte.
- **Deve uscire:**
  - C3 020 e 035: OK «Letto nel disegno: figura …, pag. 6: …» con il valore del ciclo. Se è ancora
    Warning, il testo dice perché; nel log di ECS cerca `disegni dei manuali`;
  - A3 020 e 040: OK, «Calcolo del manuale: 1,25 × 0,25 mm = 0,31 mm»;
  - A3 070 e C3 080: Op. OK con la pagina 1 della RDR, Task Code Info «Codici della marcatura, non
    scritti nella RDR». Se restano «Già segnalato» e Warning, la scritta della RDR non è stata letta;
  - supporto cuscinetto: la RN dice «Edizione del documento diversa…, è caricata la issue 15»; 067 e
    069 controllate (non «Già segnalato»).
- **Mandami:** le righe 020, 040, 070 di A3, le 020, 035, 080 di C3, la riga `disegni dei manuali` del log, le fonti e le righe 067, 069, 075 del supporto.

**7. Prove QA: «A3 errori»** (`e9b74c84`) **e «stadio 5 A1».**
- **Deve uscire:** «A3 errori» 3 Error scritti «Nel ciclo: … Nel manuale: …» se li trova il modello, Task Code della 025 «Task code non nel manuale, probabilmente
  sbagliato», 020 N/A, targhe OK. «stadio 5 A1» 0 Error, 010 N/A.
- **Mandami:** le intestazioni, le righe 020, 025, 035 del primo e 010 del secondo.

**8. Messaggio al cliente:** i documenti di `docs\DOCUMENTI_MANCANTI.txt`, paragrafo «Da chiedere al
cliente» (copia anche le righe da 1 a 5, con i codici).
- **Mandami:** che cosa hai avuto e con che issue.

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
