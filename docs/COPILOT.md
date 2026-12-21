# Lavorare sul PC aziendale

**Tu** lanci i blocchi e mandi la foto; **Claude** scrive il codice e dice il passo dopo;
**Copilot** sempre su **Ask**. Come funziona il programma: `DOCUMENTAZIONE.md`.

## 0. Prima di iniziare

### 0.1 Le cartelle

VS Code è aperto sulla cartella dei progetti (`CV_PROGETTI`). Dentro:

| Cartella | Repository | Ramo |
|---|---|---|
| `app_cycle_validation_v2` | cycle validation, trattini bassi | `develop` (DT: `feature/dt`, 2.3) |
| `ingestion_v2` | cycle validation, trattini normali | `develop` |
| `login` | login | `main` |
| `app_frontend_react` (guida «HOW TO RUN…») | frontend | `main` |

Il repository dell'infrastruttura non si tocca. Quello personale lo scarica Aggiornare (2.1).

**Entrare nella v2:**

```powershell
$c = @(Get-ChildItem $env:CV_PROGETTI -Directory -Depth 1 -Filter app_cycle_validation_v2)
if ($c.Count -eq 1) { Set-Location $c[0].FullName; "Sei nella v2, ramo " + (git branch --show-current) } else { "FERMO: cartelle app_cycle_validation_v2 trovate: " + $c.Count }
```

**Entrare nell'ingestion:**

```powershell
$c = @(Get-ChildItem $env:CV_PROGETTI -Directory -Depth 1 -Filter ingestion_v2)
if ($c.Count -eq 1) { Set-Location $c[0].FullName; "Sei in ingestion_v2, ramo " + (git branch --show-current) } else { "FERMO: cartelle ingestion_v2 trovate: " + $c.Count }
```

- **Deve uscire:** `Sei nella v2, ramo develop` (o `feature/dt`, gruppo D) oppure `Sei in
  ingestion_v2, ramo develop`. Con `FERMO`: foto a Claude.

### 0.2 Come si lancia un blocco

Terminale di VS Code → entra nella cartella (0.1) → copia il blocco, **Ctrl+V**, **Invio** →
controlla **Deve uscire** → manda **Mandami**.

**Regole:** mai foto di `runs\mutazioni\errori.yaml`, `data\errori-nascosti.yaml`,
`data\nascosti\`, `data\pc.env`, `report.md`, `prestazioni.md` interi, `transcripts`,
`runs\manuali-da-ingestionare.txt`. Nei messaggi niente codici veri. Mai `--force`.

| Cosa vedi | Cosa fare |
|---|---|
| `Token has expired`, `SSO session`, `costo 0.00 $` | `aws sso login`, rilancia (e riavvia «CV v2») |
| errore sui certificati (`SELF_SIGNED_CERT_IN_CHAIN`, `local issuer`) | chiudi e riapri VS Code; se resta, P2.3 |
| `FERMO: ...` | niente è cambiato: leggi il motivo, foto a Claude |
| `failed`, `Errore` in rosso, terminale fermo da minuti | **Ctrl+C** e foto a Claude |

---

## 1. Da fare, in ordine

Un passo alla volta. Dopo ogni **Mandami** aspetta Claude: segna ✅ e dice il passo dopo.

| Gruppo | Passi | Stato |
|---|---|---|
| PC nuovo | P1-P2.3 (programmi, repository, certificati) | ✅ 21-12 |
| PC nuovo | P3-P8 (AWS, v2, file del PC, «CV v2», login e frontend, prova) | **adesso** |
| A · La v2 nuova in QA | 1-6 | dopo |
| B · Stampe PVRM340 | 7, quando arriva una stampa | scade 22-12 |
| C · Domande a Copilot sul frontend | 8-9 | dopo |
| D · Il lavaggio con il DT (`feature/dt`) | 10-17 | scade 22-12 |
| E · Altre prove in QA | 18-20 | dopo |

### PC nuovo

**P3. AWS.** Collega il PC ad AWS. Niente utente né password nel terminale: l'accesso lo fai
nel browser con l'account aziendale. Niente più domande di `aws configure sso`: il blocco
scrive da solo il profilo (nome dalla guida), poi:

1. se te lo chiede, incolla il **link del portale AWS** (la pagina del browser con l'elenco
   degli account; va bene il link intero, il blocco tiene solo la parte fino a `/start`);
2. la **regione SSO** la cerca da solo (è `us-east-1`); la chiede solo se non la trova;
3. nel browser: accesso aziendale, conferma il codice, **Allow**;
4. sceglie da solo l'account di QA (quello con «noprod» nel nome) e il ruolo data science; se ce n'è più di uno scrive un
   elenco numerato: scrivi il numero e **Invio**.

Si può rilanciare quante volte serve.

```powershell
if ($true) {
  Remove-Item env:AWS_PROFILE -ErrorAction SilentlyContinue
  $h = Get-ChildItem $env:CV_PROGETTI -Recurse -Depth 1 -Filter "HOW TO RUN*.md" -ErrorAction SilentlyContinue | Select-Object -First 1
  $p = if ($h) { [regex]::Match((Get-Content $h.FullName -Raw), '"AWS_PROFILE"\s*:\s*"([^"]+)"').Groups[1].Value }
  $tutto = @(foreach ($r in Get-ChildItem $env:CV_PROGETTI -Directory | Where-Object { Test-Path (Join-Path $_.FullName ".git") }) { git -C $r.FullName grep -h -I -i -E "awsapps\.com/start|sso_region" 2>$null }) -join "`n"
  $u = [regex]::Match($tutto, 'https://[a-zA-Z0-9.-]+\.awsapps\.com/start').Value
  if (-not $u) { $u = [regex]::Match((Read-Host "Link del portale AWS (Ctrl+V, Invio)"), 'https://[a-zA-Z0-9.-]+\.awsapps\.com/start').Value }
  $reg = [regex]::Match($tutto, 'sso_region\W+([a-z]{2}-[a-z]+-\d)').Groups[1].Value
  if (-not $reg -and $u) { Write-Host "Cerco la regione SSO (fino a un minuto)..."; foreach ($r in "us-east-1", "eu-south-1", "eu-west-1", "eu-central-1", "eu-west-2", "eu-west-3", "eu-north-1", "eu-south-2", "eu-central-2", "us-east-2", "us-west-2") { $cl = aws sso-oidc register-client --client-name cv2-prova --client-type public --region $r --output json 2>$null | ConvertFrom-Json; if ($cl) { aws sso-oidc start-device-authorization --client-id $cl.clientId --client-secret $cl.clientSecret --start-url $u --region $r *> $null; if (-not $LASTEXITCODE) { $reg = $r; break } } } }
  if (-not $reg) { $reg = (Read-Host "Regione SSO non trovata: scrivila (esempio eu-west-1) e Invio").Trim() }
  $scegli = { param($lista, $campo, $filtro, $cosa) $f = @($lista | Where-Object { $_.$campo -match $filtro }); if ($f.Count -eq 1) { return $f[0] }; $i = 0; foreach ($x in $lista) { $i++; Write-Host ("  " + $i + ") " + $x.$campo) }; $n = (Read-Host ("Numero " + $cosa)).Trim(); if ($n -match '^\d+$' -and [int]$n -ge 1 -and [int]$n -le $lista.Count) { $lista[[int]$n - 1] } }
  if (-not $p) { "FERMO: guida o profilo nella guida non trovati. Niente cambiato." } elseif (-not $u) { "FERMO: il link deve contenere .awsapps.com/start. Rilancia e incolla il link del portale." } elseif ($reg -notmatch '^[a-z]{2}-[a-z]+-\d$') { "FERMO: regione SSO scritta male (esempio: eu-south-1). Rilancia." } else {
    "Profilo: " + $p + " · link: " + $u + " · regione SSO: " + $reg
    foreach ($k in ([ordered]@{ sso_start_url = $u; sso_region = $reg; region = "eu-south-1"; output = "json" }).GetEnumerator()) { aws configure set $k.Key $k.Value --profile $p }
    aws sso login --profile $p
    $c = Get-ChildItem (Join-Path $HOME ".aws/sso/cache") -Filter *.json -ErrorAction SilentlyContinue | Sort-Object LastWriteTime -Descending | ForEach-Object { Get-Content $_.FullName -Raw | ConvertFrom-Json } | Where-Object { $_.accessToken -and $_.startUrl -eq $u } | Select-Object -First 1
    if (-not $c) { "FERMO: accesso non riuscito (regione SSO " + $reg + "). Foto a Claude." } else {
      $acc = @((aws sso list-accounts --access-token $c.accessToken --region $reg --output json | ConvertFrom-Json).accountList)
      $a = if ($acc) { & $scegli $acc "accountName" '(?i)qa|noprod|non-?prod' "dell'account di QA (noprod)" }
      $ro = if ($a) { $rl = @((aws sso list-account-roles --access-token $c.accessToken --account-id $a.accountId --region $reg --output json | ConvertFrom-Json).roleList); if ($rl) { & $scegli $rl "roleName" '(?i)data.?science' "del ruolo data science" } }
      if (-not ($a -and $ro)) { "FERMO: account o ruolo non scelti (account visti: " + $acc.Count + "). Rilancia." } else {
        aws configure set sso_account_id $a.accountId --profile $p; aws configure set sso_role_name $ro.roleName --profile $p
        [Environment]::SetEnvironmentVariable("AWS_PROFILE", $p, "User"); $env:AWS_PROFILE = $p
        "Account: " + $a.accountName + " · ruolo: " + $ro.roleName
        aws sts get-caller-identity *> $null; if ($LASTEXITCODE) { "FERMO: accesso AWS non riuscito." } else { "Accesso AWS riuscito con il profilo della guida." }
      }
    }
  }
}
```

- **Deve uscire:** `Cerco la regione SSO…`, `Profilo: … · link: … · regione SSO: …`, poi
  `Account: … · ruolo: …` e
  `Accesso AWS riuscito con il profilo della guida.`
- **Mandami:** la foto delle ultime righe (con un errore: la foto dell'errore).

**P4. La v2: librerie e Aggiornare.** Questo blocco, poi **2.1 Aggiornare** nello stesso
terminale.

```powershell
$c = @(Get-ChildItem $env:CV_PROGETTI -Directory -Depth 1 -Filter app_cycle_validation_v2)
if ($c.Count -eq 1) { Set-Location $c[0].FullName; uv sync --all-groups --extra aws --extra redshift } else { "FERMO: cartelle app_cycle_validation_v2 trovate: " + $c.Count }
```

- **Deve uscire:** `Installed … packages`; poi da 2.1 `... passed`, nessun `failed`.
- **Mandami:** la foto della fine di Aggiornare.

**P5. I file del PC** (nello stesso terminale, nella v2). Bucket, modello e regione dal secret;
a schermo nessun valore.

```powershell
if ($true) {
  $s = [regex]::Match((Get-Content Dockerfile -Raw), 'CV_ENV_SECRET=("[^"]*"|[^\s"]+)').Groups[1].Value.Trim('"')
  $j = $null; if ($s) { $j = aws secretsmanager get-secret-value --secret-id $s --region eu-south-1 --query SecretString --output text 2>$null | ConvertFrom-Json }
  if (-not ($j.BUCKETNAME -and $j.CV_BEDROCK_MODEL_ID)) { "FERMO: secret non letto o senza bucket e modello (aws sso login?). Niente scritto." } else {
    $r = @($j.CV_BEDROCK_REGION, $j.REGION_NAME, "eu-south-1") | Where-Object { $_ } | Select-Object -First 1
    New-Item -ItemType Directory -Force data | Out-Null; Set-Content data/bucket.txt $j.BUCKETNAME -Encoding ascii
    (Get-Content config/settings.yaml) -replace '^  model: haiku$', "  model: $($j.CV_BEDROCK_MODEL_ID)" -replace '^  aws_region:$', "  aws_region: $r" | Set-Content data/settings.yaml -Encoding utf8
    "Scritti data/bucket.txt e data/settings.yaml (modello e regione del secret)."; git status --short data
  }
}
```

- **Deve uscire:** `Scritti data/bucket.txt e data/settings.yaml …`.

Poi la fotografia della conoscenza civile (0 $, qualche minuto):

```powershell
uv run cycle-validation eval fotografia --bucket (Get-Content data/bucket.txt) --regione eu-south-1 --prefisso "Manufacturing AI/ingestion-v2-test-qa-output/knowledge/civil/" --out "eval/casi/aziendali/conoscenza/foto-$(Get-Date -Format yyyyMMdd)"
```

- **Deve uscire:** `Fotografia in eval/casi/aziendali/conoscenza/foto-… : N oggetti`.
- **Le stampe:** ricopiale: civili nella cartella dei progetti (fuori dai repository), EJ200 e
  DT in `C:\stampe-ej200`. Le macchine attive per ora no (targhe N/A in locale).
- **Mandami:** la foto delle righe dei due blocchi.

**P6. «CV v2» in Run and Debug** (nella v2). Scrive `.vscode\launch.json` nella cartella dei
progetti: `login` e `app_frontend` dalla guida, «CV v2 (porta 8003)», e la voce «CV v2» che
li avvia tutti e tre. Si può rilanciare.

```powershell
if ($true) {
  $w = $env:CV_PROGETTI; $v2 = (Get-Location).ProviderPath; $f = Join-Path $w ".vscode\launch.json"
  $s = [regex]::Match((Get-Content Dockerfile -Raw), 'CV_ENV_SECRET=("[^"]*"|[^\s"]+)').Groups[1].Value.Trim('"')
  $h = Get-ChildItem $w -Recurse -Depth 1 -Filter "HOW TO RUN*.md" -ErrorAction SilentlyContinue | Select-Object -First 1; $g = $null
  if ($h) { foreach ($m in [regex]::Matches((Get-Content $h.FullName -Raw), '(?s)`{3}[a-z]*\r?\n\s*(\{.*?)`{3}')) { if ($m.Groups[1].Value -match '"configurations"') { try { $g = $m.Groups[1].Value | ConvertFrom-Json; break } catch { } } } }
  $lg = @(Get-ChildItem $w -Directory -Depth 1 -Filter login | Where-Object { Test-Path (Join-Path $_.FullName "app_backend.py") }); $fe = @(Get-ChildItem $w -Directory -Depth 1 -Filter app_frontend_react)
  $login = $g.configurations | Where-Object { $_.name -eq "login" } | Select-Object -First 1; $front = $g.configurations | Where-Object { $_.name -eq "app_frontend" } | Select-Object -First 1
  if (-not ($s -and $env:AWS_PROFILE -and $login -and $front -and $lg.Count -eq 1 -and $fe.Count -eq 1 -and $v2.StartsWith("$w\") -and (Split-Path -Leaf $v2) -eq "app_cycle_validation_v2")) { "FERMO: manca qualcosa. Secret: " + [bool]$s + " · profilo: " + [bool]$env:AWS_PROFILE + " · guida: " + [bool]$g + " · login: " + $lg.Count + " · frontend: " + $fe.Count + " · nella v2: " + ((Split-Path -Leaf $v2) -eq "app_cycle_validation_v2") + ". Niente cambiato." } else {
    $rel = { param($p) "`${workspaceFolder}/" + $p.Substring($w.Length + 1).Replace('\', '/') }
    $login.cwd = & $rel $lg[0].FullName; $login.python = (& $rel $lg[0].FullName) + "/.venv/Scripts/python.exe"; if ($login.env) { $login.env.AWS_PROFILE = $env:AWS_PROFILE }; $login.PSObject.Properties.Remove("preLaunchTask"); $front.cwd = & $rel $fe[0].FullName
    New-Item -ItemType Directory -Force (Split-Path $f) | Out-Null
    if (Test-Path $f) { if (-not (Test-Path "$f.prima-di-cv2")) { Copy-Item $f "$f.prima-di-cv2" }; $j = Get-Content $f -Raw | ConvertFrom-Json } else { $j = [pscustomobject]@{ version = "0.2.0"; configurations = @() } }
    if (-not $j.PSObject.Properties["compounds"]) { $j | Add-Member compounds @() }
    $e = [ordered]@{ AWS_PROFILE = $env:AWS_PROFILE; CV_ENV_SECRET = $s; FRONTEND_URL = "http://localhost:3000"; CYCLE_VALIDATION_CONFIG = "data/settings.yaml"; REDSHIFT_DATABASE = "" }
    if (Test-Path data/macchine_attive.json) { $e.MACHINES_SOURCE = "file"; $e.MACHINES_FILE = "data/macchine_attive.json" } else { $e.MACHINES_SOURCE = "nessuna" }
    $c = [pscustomobject][ordered]@{ name = "CV v2 (porta 8003)"; type = "debugpy"; request = "launch"; module = "uvicorn"; args = @("app_backend:app", "--port", "8003"); cwd = & $rel $v2; python = (& $rel $v2) + "/.venv/Scripts/python.exe"; env = $e }
    $j.configurations = @($j.configurations | Where-Object { $_.name -notin "login", "app_frontend", $c.name }) + $login + $front + $c
    $j.compounds = @($j.compounds | Where-Object { $_.name -ne "CV v2" }) + [pscustomobject]@{ name = "CV v2"; configurations = @("login", "app_frontend", $c.name) }
    $j | ConvertTo-Json -Depth 20 | Set-Content $f -Encoding utf8
    "launch.json scritto: " + (@($j.configurations).name -join ", ") + " · voce composta CV v2 · macchine: " + $e.MACHINES_SOURCE
  }
}
```

- **Deve uscire:** `launch.json scritto: login, app_frontend, CV v2 (porta 8003) · voce
  composta CV v2 · macchine: nessuna`.
- **Mandami:** la foto della riga.

**P7. Login e frontend: installare** (qualche minuto, da qualunque cartella).

```powershell
if ($true) {
  $w = $env:CV_PROGETTI
  $lg = @(Get-ChildItem $w -Directory -Depth 1 -Filter login | Where-Object { Test-Path (Join-Path $_.FullName "app_backend.py") }); $fe = @(Get-ChildItem $w -Directory -Depth 1 -Filter app_frontend_react)
  if ($lg.Count -ne 1 -or $fe.Count -ne 1) { "FERMO: cartelle login " + $lg.Count + ", app_frontend_react " + $fe.Count + ". Niente cambiato." } else {
    $d = $lg[0].FullName; $df = Get-ChildItem $d, (Split-Path $d) -File -Filter "Dockerfile*" -ErrorAction SilentlyContinue | Select-Object -First 1
    $ver = if ($df) { [regex]::Match((Get-Content $df.FullName -Raw), 'python:(\d+\.\d+)').Groups[1].Value }; if (-not $ver) { $ver = "3.12" }
    Push-Location $d
    if (-not (Test-Path .venv\Scripts\python.exe)) { uv venv .venv --python $ver --seed --quiet }
    if (Test-Path requirements.txt) { uv pip install --quiet --python .venv\Scripts\python.exe -r requirements.txt; $req = if ($LASTEXITCODE) { "ERRORE" } else { "OK" } } else { $req = "requirements.txt NON trovato" }
    & .venv\Scripts\python.exe -c "import uvicorn" 2>$null; $uv = if ($LASTEXITCODE) { "NO" } else { "sì" }
    "login: Python " + (& .venv\Scripts\python.exe --version) + " (Dockerfile: " + $ver + ") · librerie: " + $req + " · uvicorn: " + $uv
    Pop-Location; Push-Location $fe[0].FullName
    npm.cmd install --no-fund --no-audit --loglevel=error; "frontend: npm install " + $(if ($LASTEXITCODE) { "ERRORE" } else { "OK" })
    Pop-Location
  }
}
```

- **Deve uscire:** `login: Python 3.… · librerie: OK · uvicorn: sì` e `frontend: npm install
  OK`.
- **Mandami:** la foto delle righe (con `ERRORE` anche le righe rosse sopra).

**P8. La prova.** Run and Debug → **«CV v2»** → play. Nel browser `http://localhost:3000`,
pulsante **SSO**, carica un ciclo MOS di esempio. Serve essere nei permessi di QA.

- **Deve uscire:** «Validation Passed» o «Completed with Errors» con le righe; targhe N/A.
- **Mandami:** la foto del risultato.

### A · La v2 nuova in QA (ramo `develop`)

Codice nuovo: «presa in carico da perizia» N/A (MG192); codici EJ200 cercati in tutto il
catalogo (MG189); al modello EJ200 solo le pagine con i codici (MG190); paragrafo in «Trovato
in» (MG191). In QA il lavaggio resta spento.

**1. Aggiornare.** Entra nella v2 (0.1), poi **2.1**.
- **Deve uscire:** `... passed`, nessun `failed`. **Mandami:** l'ultima riga e le righe `tolto:`.

**2. Salvare.** **2.2**, Blocco 1 e Blocco 2.
- **Deve uscire:** `## develop...origin/develop` senza `[ahead ...]`. **Mandami:** la fine.

**3. Pipeline e deploy.** **4.1**, punti 1-3.
- **Deve uscire:** nel log del task nuovo `Knowledge loaded in N s` e `Configurazione: modello
  …, sessioni insieme …, EJ200 acceso`.
- **Mandami:** pipeline verde, immagine nuova, riga `Configurazione`.

**4. Prova QA «A3 errori»** (`e9b74c84`).
- **Deve uscire:** 3 Error; Task Code della 025 «Task code non nel manuale, probabilmente
  sbagliato: …350-070; il ciclo cita …350-029.»; 035 OK o N/A «Controllo visivo del lavoro
  dell'operazione 25»; 020 N/A «presa in carico del pezzo da perizia»; targhe OK. Nel log una
  riga `modello: op. … risposta …` per sessione, fino a `4/4 fine`.
- **Targhe Warning** con `Server refuses SSL` nel log: Redshift in pausa. Chiedi al collega,
  non riprenderlo tu.
- **Mandami:** intestazione, righe 020, 025, 035 e il log da `0/4` a `4/4`.

**5. Prova QA «stadio 5 A1».**
- **Deve uscire:** 010 N/A «prelievo e identificazione del pezzo»; 0 Error.
- **Mandami:** intestazione e riga 010.

**6. Prova QA «EJ200 A3»** (parte EJ200).
- **Deve uscire:** 070 Warning «[da guardare] Codici in un documento non citato dal ciclo» con
  «Nel catalogo: … pag. N» (oppure «[non controllabile] Codici non trovati»); negli OK «Trovato
  in …, pag. N» col paragrafo. Nel log `Codici cercati in tutto il catalogo EJ200: …`.
- **Mandami:** intestazione, righe 050, 070, 080 e la riga `Codici cercati`.

`Failed to publish CloudWatch metric … AccessDenied` nel log non ferma niente.

### B · Stampe PVRM340 (sul PC)

**7. Come la v2 legge una PVRM340** (quando arriva la stampa). Nella v2; il blocco chiede il
percorso (Esplora file: tasto destro sul PDF, «Copia come percorso»).

```powershell
if ($true) {
  [Console]::OutputEncoding = [Text.Encoding]::UTF8; $env:PYTHONIOENCODING = "utf-8"
  $pdf = (Read-Host "Percorso della stampa PVRM340 (Ctrl+V, Invio)").Trim().Trim('"')
  if (-not (Test-Path -LiteralPath $pdf)) { "FERMO: file non trovato, ricopia il percorso." } else {
    uv run cycle-validation leggi $pdf --breve
    uv run cycle-validation leggi $pdf --struttura 1
  }
}
```

- **Deve uscire:** con `--breve` numero di operazioni e parser; con `--struttura 1` le righe
  della pagina 1.
- **Mandami:** le due uscite (`--struttura` fino alla riga di `=`).

### C · Domande a Copilot sul frontend (Copilot su **Ask**, cartella del frontend)

**8. Il trattino sotto la scheda.** Incolla:

```text
Nel frontend Cycle Validation, tabella Operations, colonna Scheda: cosa viene scritto sotto il
codice della scheda (campo scheda.tabNumber)? Da quali campi dell'oggetto scheda (task, class,
sp_orig, altri) e cosa mostra quando il campo è null, quando manca del tutto e quando è una
stringa vuota? Rispondi con il nome del file, le righe e il codice che lo disegna. Non
modificare niente.
```

**9. I file DT e DM.** Incolla:

```text
Nel frontend Cycle Validation, con le modifiche per i file DT e DM: 1) a quali rotte del
backend vengono mandati dt_files e dm_files (EJ200 /upload, /validation, civili)? 2) nella
colonna «Dettaglio tecnico (DT)» che tipo si aspetta technicalDetail (testo o oggetto) e come
sceglie il colore (prefissi «No errors found», «Error found», «Warning», «N/A» come le altre
colonne?) 3) la colonna c'è anche nei cicli civili? Rispondi con file, righe e codice. Non
modificare niente.
```

- **Deve uscire:** file, righe e codice. **Mandami:** la foto di ogni risposta.

### D · Il lavaggio con il DT (ramo `feature/dt`, non va in QA)

**10. Andare su `feature/dt`:** **2.3 Blocco 1**.
- **Deve uscire:** `Sei nella v2, ramo feature/dt`. Niente foto.

**11. Aggiornare:** **2.1** (sul ramo scarica la versione `dt`).
- **Deve uscire:** `versione: …`, `... passed`. **Mandami:** le due righe.

**12. Come la v2 legge il DT** (0 $). Il blocco chiede il percorso del DT.

```powershell
if ($true) {
  [Console]::OutputEncoding = [Text.Encoding]::UTF8; $env:PYTHONIOENCODING = "utf-8"
  $dt = (Read-Host "Percorso del DT (Ctrl+V, Invio)").Trim().Trim('"')
  if (-not (Test-Path -LiteralPath $dt)) { "FERMO: file non trovato, ricopia il percorso." } else {
    uv run cycle-validation leggi-dt $dt
    uv run cycle-validation leggi-dt $dt --struttura 1
  }
}
```

- **Deve uscire:** `pagine 6, operazione 020, righe N`; la riga `cartiglio: …` (dimmi i `no`);
  una riga per pezzo `riga 1 (pag. 1): RN 1, P/N 1, data module sì, metodo A`. Con `non letto`
  o `righe 0` fermati.
- **Mandami:** le due uscite e quanti pezzi vedi tu nel DT, per pagina.

**13. Il DT contro gli RN su S3** (0 $, stesso terminale). Chiede il percorso della stampa del
lavaggio.

```powershell
if ($true) {
  [Console]::OutputEncoding = [Text.Encoding]::UTF8; $env:PYTHONIOENCODING = "utf-8"
  $ciclo = (Read-Host "Percorso della stampa del lavaggio (Ctrl+V, Invio)").Trim().Trim('"')
  if (-not (Test-Path -LiteralPath $ciclo)) { "FERMO: file non trovato, ricopia il percorso." } elseif (-not $dt) { "FERMO: manca il DT: prima il compito 12." } else {
    uv run cycle-validation prova-ej200 $ciclo --dt $dt --diagnosi --bucket (Get-Content data/bucket.txt) --conoscenza-ej200 "Manufacturing AI/ingestion-v2-test-qa-output/knowledge/ej200/current.json" --regione eu-south-1
  }
}
```

- **Deve uscire:** `ciclo di lavaggio …: sì` (con `no`: torna al 10); per ogni riga `RN 1:
  righe …, sezioni Cleaning 1 …; P/N 1 pag. 1; data module …`.
- **Mandami:** l'uscita dopo la riga `Catalogo`.

**14. La validazione** (0 $, stesso terminale).

```powershell
uv run cycle-validation prova-ej200 $ciclo --dt $dt --bucket (Get-Content data/bucket.txt) --conoscenza-ej200 "Manufacturing AI/ingestion-v2-test-qa-output/knowledge/ej200/current.json" --regione eu-south-1
```

- **Deve uscire:** righe `technical_sheet` (CORRETTO, ERRATO o WARNING); `CARTELLINO_MANCANTE`
  dove manca il DT. **Mandami:** i conteggi.

**15. Dal frontend in locale.** «CV v2», `http://localhost:3000`, parte EJ200: stampa del
lavaggio, il DT in «Dettaglio tecnico (DT)», se puoi un DM.
- **Deve uscire:** nella colonna DT l'esito del cartellino; sulle altre righe `Warning: [non
  controllabile] Manca il cartellino …`. Nel terminale `cartellini 1, data module 1`.
- **Mandami:** la tabella e le righe `Ciclo …` del terminale.

**16. Salvare sul ramo.** Ferma «CV v2», **2.2 Blocco 1**, poi **2.3 Blocco 3**.
- **Deve uscire:** `## feature/dt...origin/feature/dt` senza `[ahead ...]`. **Mandami:** la fine.

**17. Tornare su `develop`.** **2.3 Blocco 2**, poi **2.1**.
- **Deve uscire:** `Sei nella v2, ramo develop`, `... passed`. Niente foto.

### E · Altre prove in QA (un ciclo alla volta, controllo a mano: 3.1, 3.2)

**18. Il ciclo MOS più lungo.** Deve finire in meno di **10 minuti**. **Mandami:**
intestazione, minuti, e per ogni Warning o Error «giusto», «sbagliato» o «da capire».

**19. Un DR scegliendo MOS.** Deve uscire «Modulo sbagliato». **Mandami:** la foto.

**20. La prima validazione di una chat nuova.** Senza blocchi; se si blocca, F12 → **Network**
→ la riga rossa. **Mandami:** l'intestazione (o la riga di Network).

**Dopo, quando Claude lo dice:** ingestion su ECS (5.3, 5.4) e grande ingestion civile.

---

## 2. Aggiornare e salvare (cartella della v2)

### 2.1 Aggiornare il codice sul PC

Ogni volta che Claude cambia qualcosa. Scarica il repository personale (`main`; su
`feature/dt` il ramo `dt`), toglie i file che non ci sono più, copia, lancia i test. Non tocca
`data/`, `runs/`, `eval/casi/aziendali/`, `Dockerfile`, `vendor/`, `uv.lock`.

```powershell
$ramo = git branch --show-current; if ($ramo -eq "feature/dt" -and -not $versione) { $versione = "dt" }
$tmp = Join-Path $env:TEMP "cv2-aggiornamento"; Remove-Item -Recurse -Force $tmp -ErrorAction SilentlyContinue
git clone --quiet --depth 1 https://github.com/DavideZanni/cycle-validation-v2.git $tmp
if ($versione) { git -C $tmp fetch --quiet --depth 1 origin $versione; git -C $tmp checkout --quiet FETCH_HEAD; "versione: " + (git -C $tmp rev-parse --short HEAD) }
$qui = (Get-Location).ProviderPath; $mirror = "src", "tests", "prompts", "eval\varianti", "examples"
$ok = (Test-Path "$tmp\src\cycle_validation\pipeline.py") -and ((Split-Path -Leaf $qui) -eq "app_cycle_validation_v2") -and -not ($versione -eq "dt" -and $ramo -ne "feature/dt"); if (-not $ok) { "FERMO: download non riuscito, terminale non nella cartella app_cycle_validation_v2 o versione dt fuori da feature/dt. Niente cambiato." }
if ($ok) { $tolti = @(foreach ($d in $mirror) { if (Test-Path $d) { Get-ChildItem $d -Recurse -File | Where-Object { $_.FullName -notmatch '\\__pycache__\\' -and -not (Test-Path -LiteralPath (Join-Path $tmp $_.FullName.Substring($qui.Length + 1))) } } }) + @(Get-ChildItem docs -File -Filter *.md | Where-Object { -not (Test-Path -LiteralPath "$tmp\docs\$($_.Name)") -and -not (git ls-files -- "docs/$($_.Name)") }); $tolti | ForEach-Object { "tolto: " + $_.FullName.Substring($qui.Length + 1); Remove-Item -LiteralPath $_.FullName -Force } }
if ($ok) { foreach ($d in $mirror) { robocopy "$tmp\$d" $d /MIR /XD __pycache__ /NFL /NDL /NJH /NJS /NP | Out-Null }; foreach ($d in "docs", "config") { robocopy "$tmp\$d" $d /E /NFL /NDL /NJH /NJS /NP | Out-Null } }
if ($ok) { Copy-Item "$tmp\app_backend.py", "$tmp\requirements.txt", "$tmp\pyproject.toml", "$tmp\README.md", "$tmp\.gitignore" . -Force; Copy-Item "$tmp\eval\errori-noti.yaml", "$tmp\eval\campagna.yaml" eval -Force }
if ($ok) { Remove-Item -Recurse -Force eval\casi\sintetici, eval\modelli -ErrorAction SilentlyContinue; Get-ChildItem src, tests -Recurse -Directory -Filter __pycache__ | Remove-Item -Recurse -Force; Remove-Item -Recurse -Force .pytest_cache, .mypy_cache, .ruff_cache -ErrorAction SilentlyContinue }
if ($ok) { Set-Content .python-version "3.14" -Encoding ascii }
Remove-Item -Recurse -Force $tmp -ErrorAction SilentlyContinue; Remove-Variable versione -ErrorAction SilentlyContinue
if ($ok) { uv run pytest -q }
```

- **Deve uscire:** forse qualche `tolto: ...`, poi `... passed`, nessun `failed`. Con `FERMO`:
  sei nella cartella sbagliata (0.1).
- **Mandami:** l'ultima riga e le righe `tolto:` (con `failed`: l'elenco `FAILED`).

### 2.2 Salvare nel repository aziendale

Dopo un Aggiornare andato bene. **Il push su `develop` fa partire la pipeline di QA** (poi 4.1).
Su `feature/dt`: Blocco 1 uguale, push con 2.3 Blocco 3.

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

**Blocco 2: push** (controlla ramo e file; unisce prima le novità del collega).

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
- **Con `FERMO` o push rifiutato:** niente `--force`, foto a Claude.

### 2.3 Il ramo del cartellino (`feature/dt`)

Lì il lavaggio è acceso; il push non va in QA. Prima di cambiare ramo si salva (2.2 Blocco 1).

**Blocco 1: andare su `feature/dt`** (la prima volta lo crea):

```powershell
$sporchi = git status --short --untracked-files=no
if ($sporchi) { "FERMO: file cambiati e non salvati (prima 2.2 Blocco 1). Niente cambiato:"; $sporchi } else {
  git fetch --quiet origin
  if (git rev-parse --quiet --verify refs/remotes/origin/feature/dt) { git checkout --quiet feature/dt; git merge --quiet --ff-only origin/feature/dt }
  else { git checkout --quiet develop; git merge --quiet --ff-only origin/develop; git checkout --quiet -b feature/dt; git push --quiet -u origin feature/dt }
  "Sei nella v2, ramo " + (git branch --show-current)
}
```

**Blocco 2: tornare su `develop`** (poi 2.1):

```powershell
$sporchi = git status --short --untracked-files=no
if ($sporchi) { "FERMO: file cambiati e non salvati (prima 2.2 Blocco 1). Niente cambiato:"; $sporchi } else { git fetch --quiet origin develop; git checkout --quiet develop; git merge --quiet --ff-only origin/develop; "Sei nella v2, ramo " + (git branch --show-current) }
```

**Blocco 3: push su `feature/dt`:**

```powershell
git fetch --quiet origin develop
$branch = git branch --show-current
$fuori = git diff --name-only --diff-filter=d origin/develop...HEAD | Where-Object { $_ -and $_ -notmatch '^app_cycle_validation_v2/(src|tests|examples|eval/varianti|config|prompts|vendor)/|^app_cycle_validation_v2/(app_backend\.py|requirements\.txt|pyproject\.toml|uv\.lock|README\.md|\.gitignore|\.python-version|Dockerfile|docs/(DOCUMENTAZIONE|NUOVE_FUNZIONALITA)\.md|docs/Appunti[^/]*/[^/]+|eval/errori-noti\.yaml|eval/campagna\.yaml)$|^buildspec\.yml$' }
if ($branch -ne "feature/dt") { "FERMO: sei sul branch '$branch', non su feature/dt. Niente push." }
elseif ($fuori) { "FERMO: nei tuoi commit ci sono file fuori dalle cartelle previste. Niente push:"; $fuori }
else { git push -u origin feature/dt; git log --oneline -1; git status -sb | Select-Object -First 1 }
```

- **Deve uscire:** `Sei nella v2, ramo …`; dopo il push `## feature/dt...origin/feature/dt`
  senza `[ahead ...]`.

---

## 3. Prove dal frontend e controllo a mano

**In locale:** Run and Debug → **«CV v2»**, `http://localhost:3000`. **In QA:** il frontend di
QA (qualche centesimo a ciclo). Un OK con «Da guardare a mano» e i Warning `[da guardare]` o
`[non controllabile]` vanno bene.

- **DR:** «è un DR?» **sì**; serial e condition dalla stampa (dopo «APPLY ON S/N») o `-`.
- **EJ200:** parte EJ200 del frontend, al massimo 20 MB e 60 pagine.
- **Log:** righe `Ciclo <8 caratteri>: 0/4 …` fino a `4/4 fine`, o `FALLITA dopo N s: …`.

### 3.1 Controllare un ciclo a mano (0 $)

**Ciclo civile.** Il blocco chiede il percorso della stampa e apre il foglio di analisi
(descrizioni, targhe, task, schede e link ai manuali; resta in `runs/`, non si manda).

```powershell
if ($true) {
  [Console]::OutputEncoding = [Text.Encoding]::UTF8; $env:PYTHONIOENCODING = "utf-8"
  $pdf = (Read-Host "Percorso della stampa (Ctrl+V, Invio)").Trim().Trim('"')
  $foto = (Get-ChildItem eval/casi/aziendali/conoscenza -Directory -Filter "foto-*" | Sort-Object Name | Select-Object -Last 1).FullName
  if (-not (Test-Path -LiteralPath $pdf)) { "FERMO: file non trovato, ricopia il percorso." } elseif (-not $foto) { "FERMO: manca la fotografia della conoscenza civile." } else {
    $kb = "$foto/Manufacturing AI/ingestion-v2-test-qa-output/knowledge/civil/"; $v = $kb + (Get-Content ($kb + "current.json") | ConvertFrom-Json).path
    New-Item -ItemType Directory -Force runs/analisi | Out-Null; $out = "runs/analisi/" + [IO.Path]::GetFileNameWithoutExtension($pdf) + ".md"
    uv run cycle-validation leggi $pdf --testi $v --analisi $out; code $out
  }
}
```

Per ogni Warning o Error: leggi l'operazione nel foglio, Ctrl+clic sul manuale e confronta
numeri, limiti e materiali; task «NON trovati»: Ctrl+Shift+F nella cartella `documents`.

**Ciclo EJ200.** Niente foglio: confronta con i documenti citati da dove li consulti di
solito, senza salvarli sul PC. Le schede `PG …` guardale tu.

- **Mandami:** per numero di operazione «giusto», «sbagliato» o «da capire». Niente foto del
  foglio.

### 3.2 Controllare a mano un DR

Regole in `DOCUMENTAZIONE.md` 6.6. Il blocco chiede un codice alla volta (dalla stampa; Invio
vuoto per finire) e dice in quale documento della conoscenza sta.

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

1. Dalla stampa: serial, condition, numero del DR, quante operazioni.
2. Dal documento del DR: per quel serial e quella condition `Repair`, `Reject` o `Accept as is`?
3. Frontend: «è un DR?» **sì**, serial e condition (o `-`).
4. La riga del DR deve dire quello del punto 2: `Repair` → OK; `Reject`/`Accept as is` → Info
   azzurro; Error «nessuna corrispondenza»; Warning `DR_NON_VERIFICATA` se mancano i dati.
5. Ogni Error e Warning si guarda sul manuale; degli OK 2-3 a caso.

- **Mandami:** intestazione, riga del DR, righe Error e Warning, e cosa hai visto ai punti 2 e
  5 (giusto / errore falso / errore mancato), senza codici.

---

## 4. QA

QA = ramo `develop`; produzione = `main`, solo dopo una prova QA riuscita.

### 4.1 La pipeline e il nuovo deploy

1. **Pipeline** (account **CI/CD**, `eu-south-1`): tutti i passi verdi (10-20 minuti).
2. **ECR** (account **QA**): in cima un'immagine **nuova** con `latest` e il commit di
   `develop`.
3. **ECS** (account **QA**): servizio della cycle validation → **Update** → **Force new
   deployment**; aspetta il task nuovo *Running*. Nel log: `Knowledge loaded in N s`.

- **Passo rosso:** foto delle ultime righe del log (copri i secret). Non rifare Salvare.

### 4.2 Se la v2 in QA non parte

Foto dell'errore a Claude: dà il blocco per tornare alla v1 (`git revert` su `develop`). Dopo
una grande ingestion: nuovi puntatori nel secret e **Force new deployment**, senza Salvare.

---

## 5. Ingestion (`ingestion_v2`, ramo `develop`)

Copilot su **Ask**; solo per una correzione **Agent**, in una finestra con **solo**
`ingestion_v2`, niente «Allow all». I blocchi per salvare le correzioni li scrive Claude quando
servono. L'ingestion è un task: mai **Stop** a mano.

### 5.3 Controllo cartelle e task definition

Sola lettura, dopo `aws sso login`. Chiede il nome del bucket senza mostrarlo.

```powershell
$r = "eu-south-1"; $b = Read-Host "Nome del bucket (non si vede)" -MaskInput; $q = "Manufacturing AI/ingestion-v2-test-qa"
function Conta($k) { $t = aws s3 ls "s3://$b/$k" --recursive --summarize --region $r 2>$null | Select-String "Total Objects"; if ($t) { ($t.ToString() -split ":")[-1].Trim() + " file" } else { "ERRORE (cartella inesistente, accesso negato o login scaduto)" } }
foreach ($p in "DR/landing_area/", "SP/landing_area/", "SPM/landing_area/", "TM/landing_area/", "RM/manuali/", "RDR/raw/RDR - ", "RN/raw/RN/", "RI/raw/EF/") { "campione " + $p + ": " + (Conta "$q/$p") }
"output di test: " + (Conta "$q-output/"); "puntatore civile: " + $(if (aws s3 ls "s3://$b/$q-output/knowledge/civil/current.json" --region $r 2>$null) { "c'è" } else { "manca" })
$tds = @((aws ecs list-task-definitions --region $r --status ACTIVE --query "taskDefinitionArns" --output text) -split "\s+" | Where-Object { $_ -match "ingestion|cycle-validation-task" } | Group-Object { ($_.Split('/')[-1] -split ':')[0] } | ForEach-Object { $_.Group | Sort-Object { [int](($_ -split ':')[-1]) } | Select-Object -Last 1 })
"Task definition (ultima versione): " + $tds.Count
foreach ($t in $tds) { "- " + $t.Split('/')[-1]; aws ecs describe-task-definition --task-definition $t --region $r --query "taskDefinition.containerDefinitions[0].[image, environment[?contains(name,'PREFIX') || contains(name,'POINTER') || name=='EJ200_VALIDATION_ENABLED'].[name,value]]" --output text }
```

- **Deve uscire:** un numero di file per cartella (non `ERRORE`), `puntatore civile: c'è`, le
  task definition con immagine e variabili.
- **Mandami:** la foto di tutto.

### 5.4 Dopo `develop`: immagine e primo giro

Console AWS, `eu-south-1`. Tu **non crei niente**: se manca un pezzo, foto a Claude.

1. **Pipeline** (account **CI/CD**): tutta verde.
2. **ECR** (account QA): repository con `cycle-validation-ingestion`, immagine di adesso.
3. **ECS:** se c'è un servizio dell'ingestion, niente Force new deployment (foto a Claude).
   Altrimenti *Task definitions* → ingestion **civile** → **Deploy** → **Run task** sul cluster
   dell'ingestion (Fargate, rete dei job QA, niente IP pubblico). Aspetta *Stopped* con **exit
   code 0**.
4. **Log (CloudWatch):** ultima riga con `run_id` e `published` o `unchanged`; niente
   `AccessDenied`.

- **Mandami:** una foto per passo.
