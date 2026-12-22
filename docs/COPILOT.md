# Lavorare sul PC aziendale

**Tu** lanci i blocchi e mandi la foto; **Claude** dice il passo dopo; **Copilot** sempre su
**Ask**. Un passo alla volta.

## 1. Da fare, in fila

| | Passo | Quando |
|:-:|---|---|
| 1 | Chat: quante ne ha salvate S3 | **adesso**, 2 minuti |
| 2 | Chat: domanda a Copilot sul frontend | **adesso** |
| 3 | Aggiornare, salvare, deploy in QA (marcatura, 0,31 mm, chat) | dopo il 1 |
| 4 | Prova delle chat in QA | dopo il 3 |
| 5 | Prove QA: A3, C3 e supporto cuscinetto | dopo il 3 |
| 6 | Prove QA: «A3 errori» e «stadio 5 A1» | dopo il 3 |
| 7 | Messaggio al cliente | in chiamata |

✅ 22-12: giro di ingestion della RN, deploy delle 15:48, prove di D1, C3 e A3, «Completed with
Warnings» online. **Non adesso:** produzione, DT, data module, manuale OEM.

**1. Chat: quante ne ha salvate S3.** Entra nella v2 (sezione 2), poi questo blocco. Legge solo: scrive
numeri e date, mai nomi.

```powershell
if ($true) {
  $b = (Get-Content data\bucket.txt -Raw).Trim(); $p = "Manufacturing AI/CycleValidationMemory/"
  foreach ($c in "ChatSessions", "ChatSessionsComplete", "EJ200/ChatSessions", "EJ200/ChatSessionsComplete") {
    $r = aws s3api list-objects-v2 --bucket $b --prefix "$p$c/" --query "Contents[].{k:Key,d:LastModified}" --output json --region eu-south-1
    if ($LASTEXITCODE -ne 0) { "FERMO: S3 non risponde. Fai 'aws sso login' e rilancia."; break }
    $f = @(($r | Out-String | ConvertFrom-Json) | Where-Object { $_.k -like "*.json" })
    $date = @($f | ForEach-Object { ([datetime]$_.d).ToLocalTime() } | Sort-Object)
    $utenti = @($f | ForEach-Object { ($_.k -split "/")[-2] } | Sort-Object -Unique).Count
    $oggi = @($date | Where-Object { $_.Date -eq (Get-Date).Date }).Count
    $ultima = if ($date.Count) { $date[-1].ToString("dd-MM HH:mm") } else { "mai" }
    "{0}: {1} chat, {2} utenti, {3} di oggi, ultima {4}" -f $c, $f.Count, $utenti, $oggi, $ultima
  }
}
```

- **Deve uscire:** quattro righe `…: N chat, N utenti, N di oggi, ultima gg-MM hh:mm`.
- **Mandami:** le quattro righe.

**2. Domanda a Copilot,** su **Ask**, con aperta la cartella del frontend:

```text
Rispondi solo leggendo il codice, senza modificare niente. Pagina Cycle Validation, chat EJ200 (militari):
1) quando parte il salvataggio (POST .../ej200/sessions): alla nascita, dopo l'upload, dopo il risultato? Che cosa può non farlo partire?
2) all'apertura della pagina, quando chiama GET .../ej200/sessions? Sempre, o solo se una condizione è vera (permesso, modalità militare)? Quale?
3) quali chat toglie dall'elenco: useCase, data, altri campi?
4) quando chiama DELETE: può cancellare una chat EJ200, o la copia civile prima che quella EJ200 sia salvata?
5) dove finisce l'errore se salvataggio o elenco falliscono?
Per ogni punto: file, funzione e riga. Niente dati.
```

- **Mandami:** la risposta.

**3. Aggiornare, salvare, deploy.** Entra nella v2 (sezione 2), poi **2.1**, poi **2.2** Blocco 1 e Blocco 2. Poi:
1. **Pipeline** (account **CI/CD**, `eu-south-1`): tutti i passi verdi (10-20 minuti).
2. **ECR** (account **QA**): in cima un'immagine **nuova** con `latest`.
3. **ECS** (account **QA**): servizio della cycle validation → **Update** → **Force new
   deployment**; aspetta il task nuovo *Running* e il vecchio fermo.
- **Deve uscire:** `Configurazione: modello …, EJ200 acceso` nel log, con l'ora di adesso.
- **Mandami:** la riga `Configurazione` con l'ora.

**4. Prova delle chat in QA.** «New conversation», ciclo EJ200, aspetta il risultato, premi **F5**.
Poi ECS → servizio → **Log**, e nel filtro scrivi `Chat`.
- **Deve uscire:** dopo F5 la chat è ancora a sinistra; nel log `Chat saved: cv_ej200, …` e
  `Chats listed: cv_ej200, N`.
- **Mandami:** la barra a sinistra dopo F5 e le righe del log con `Chat`.

**5. Prove QA: A3, C3 e supporto cuscinetto.** Validazioni nuove, non quelle già aperte.
- **Deve uscire:**
  - A3 020 e 040: OK, «Calcolo del manuale: 1,25 × 0,25 mm = 0,31 mm»;
  - A3 070 e C3 080: Op. OK con la pagina 1 della RDR, Task Code Info «Codici della marcatura, non
    scritti nella RDR». Se restano «Già segnalato» e Warning, la scritta della RDR non è stata letta;
  - supporto cuscinetto: la RN dice «Edizione del documento diversa…, è caricata la issue 15»; 067 e
    069 controllate (non «Già segnalato»).
- **Mandami:** le righe 020, 040, 070 di A3, la 080 di C3, le fonti e le righe 067, 069, 075 del supporto.

**6. Prove QA: «A3 errori»** (`e9b74c84`) **e «stadio 5 A1».**
- **Deve uscire:** «A3 errori» 3 Error scritti «Nel ciclo: … Nel manuale: …» se li trova il modello, Task Code della 025 «Task code non nel manuale, probabilmente
  sbagliato», 020 N/A, targhe OK. «stadio 5 A1» 0 Error, 010 N/A.
- **Mandami:** le intestazioni, le righe 020, 025, 035 del primo e 010 del secondo.

**7. Messaggio al cliente:** i documenti di `docs\DOCUMENTI_MANCANTI.txt`, paragrafo «Da chiedere al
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
