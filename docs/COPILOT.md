# Lavorare sul PC aziendale

Cosa fare sul PC, un passo alla volta. Come funziona il programma: `DOCUMENTAZIONE.md`.
**Tu** lanci i blocchi e mandi la foto; **Claude** scrive il codice e dice il passo dopo;
**Copilot** sempre in **Ask** (su **Agent** solo per correggere l'ingestion, sezione 5).

## PC nuovo: rimettere tutto come prima

Il PC aziendale è nuovo (21-12). Prima della lista dei compiti (sezione 1) si rifà tutto, dal
passo P1 al P8 (con P2.1-P2.3), uno alla volta, copiando i blocchi da qui (in chat Claude dice solo il passo).
Quando sono tutti ✅ il capitolo si toglie. Link, nomi dei repository, dei profili e delle
cartelle restano sul PC: nei messaggi a Claude non si scrivono (nelle foto vanno bene). P2
parte dal terminale aperto sulla cartella del workspace, gli altri dalla cartella della v2 (0.1).

**I repository da clonare** (tutti nell'organizzazione su GitHub, pulsante **Code** → HTTPS):

| Repository | Serve per | Ramo |
|---|---|---|
| cycle validation con i trattini bassi (`app_cycle_validation`, `buildspec.yml`) | la v2 (`app_cycle_validation_v2/`), la pipeline di QA | `develop`; per il DT `feature/dt` (2.3) |
| infrastruttura (`accounts`, `factories`, `scripts`…) | l'infrastruttura AWS (non serve toccarlo) | — |
| login (nome con «login»; cartella `login`) | il login in locale | `main` |
| frontend (nome con «frontend»; cartella `app_frontend_react`, guida «HOW TO RUN…») | il frontend in locale (porta 3000) | `main` |
| cycle validation con i trattini normali (`ingestion_v2`, `indexing`) | l'ingestion | `develop` |

Il repository personale non si clona: lo scarica Aggiornare (2.1) ogni volta.

**P1. I programmi.** ✅ (21-12: git, PowerShell 7.7, uv 0.14, aws 2, node 26, Python 3.14).
Tre blocchi, in ordine, nel terminale di VS Code (va bene anche il «powershell» vecchio che c'è
all'inizio).

**Blocco 1: controllo.** ✅ (21-12: mancano tutti)

```powershell
foreach ($p in "git", "pwsh", "uv", "aws", "node") { if (Get-Command $p -ErrorAction SilentlyContinue) { "${p}: " + (& $p --version 2>&1 | Select-Object -First 1) } else { "${p}: MANCA" } }
"python: " + $(if (Get-Command py -ErrorAction SilentlyContinue) { py -3.14 --version 2>&1 } else { "MANCA" })
```

- **Deve uscire:** una versione per riga; per python `Python 3.14.…` (serve proprio la 3.14:
  `uv` non la scarica da solo).

**Blocco 2: installare** quelli che mancano (quelli già presenti li salta). Qualche minuto; se
Windows chiede il permesso di amministratore: **Sì**.

```powershell
foreach ($id in "Git.Git", "Microsoft.PowerShell", "Python.Python.3.14", "astral-sh.uv", "Amazon.AWSCLI", "OpenJS.NodeJS.LTS") { winget install --id $id -e --source winget --accept-package-agreements --accept-source-agreements }
```

- **Deve uscire:** per ogni programma `Successfully installed` (o «già installato»).
- **Se `winget` non esiste o un programma dà errore** (accesso negato): quel programma dal
  Software Center, se c'è; se no richiesta all'IT. Foto dell'errore a Claude.

**Blocco 3: di nuovo il controllo.** Chiudi **tutto** VS Code e riaprilo (solo così il
terminale vede i programmi nuovi), poi rilancia il **Blocco 1**.

- **Deve uscire:** una versione per riga, nessun `MANCA`.
- **Mandami:** la foto delle righe del controllo.

**P2. Clonare e preparare tutto** (un blocco solo). ✅ (21-12: 5 repository clonati, la v2 su
`develop`, `zscaler.pem` c'è; ingestion e `launch.json` non trovati: P2.1).

1. Nel terminale scrivi `pwsh` e **Invio** (PowerShell 7).
2. Copia il blocco qui sotto, **Ctrl+V**, **Invio**.
3. Ti chiede un link alla volta. Per ogni repository della tabella: pagina su GitHub → pulsante
   verde **Code** → copia il link **HTTPS** → nel terminale **Ctrl+V**, **Invio**. Dopo
   l'ultimo, **Invio** a vuoto.
4. Se si apre il browser per GitHub, accedi. Poi aspetta la fine.

Cosa fa da solo (non serve leggerlo): estensioni e terminale di VS Code, git (nome ed email
dall'account di Windows; li chiede solo se non li trova), `CV_PROGETTI`, `UV_SYSTEM_CERTS`,
`C:\stampe-ej200`, clone nella cartella aperta in VS Code, rami giusti, `zscaler.pem`, poi
entra nella v2. Si può rilanciare: i repository già clonati li salta.

```powershell
if ($true) {
  $w = (Get-Location).ProviderPath
  if ($PSVersionTable.PSVersion.Major -lt 7) { "FERMO: è il powershell vecchio. Scrivi pwsh, Invio, e rilancia il blocco. Niente cambiato." } elseif ($w -eq $HOME -or $w -match '\\Windows\\') { "FERMO: il terminale non è nella cartella del workspace. Niente cambiato." } else {
    $link = @(); while ($u = (Read-Host "Link HTTPS di un repository (Ctrl+V, Invio; Invio a vuoto per finire)").Trim()) { $link += $u }
    $mail = git config --global user.email; if (-not $mail) { $mail = (whoami /upn 2>$null) }; if (-not $mail) { $mail = Read-Host "Email aziendale per i commit" }
    $nome = git config --global user.name; if (-not $nome) { try { Add-Type -AssemblyName System.DirectoryServices.AccountManagement; $nome = [System.DirectoryServices.AccountManagement.UserPrincipal]::Current.DisplayName } catch { } }; if (-not $nome) { $nome = Read-Host "Nome e cognome per i commit" }
    if (Get-Command code -ErrorAction SilentlyContinue) { foreach ($x in "ms-python.python", "ms-python.debugpy", "GitHub.copilot-chat") { code --install-extension $x --force *> $null }; "estensioni di VS Code: installate" } else { "estensioni di VS Code: a mano (Ctrl+Shift+X)" }
    $sf = "$env:APPDATA\Code\User\settings.json"; $set = @{}; $raw = if (Test-Path $sf) { Get-Content $sf -Raw }
    if ($raw -and $raw.Trim()) { try { $set = $raw | ConvertFrom-Json -AsHashtable -ErrorAction Stop } catch { $set = $null } }
    if ($null -eq $set) { "terminale: settings.json non letto, a mano (Ctrl+Shift+P, Terminal: Select Default Profile, PowerShell)" } else { $set["terminal.integrated.defaultProfile.windows"] = "PowerShell"; New-Item -ItemType Directory -Force (Split-Path $sf) | Out-Null; $set | ConvertTo-Json -Depth 20 | Set-Content $sf -Encoding utf8; "terminale predefinito: PowerShell 7" }
    git config --global user.name $nome; git config --global user.email $mail; git config --global http.sslBackend schannel; git config --global core.longpaths true
    foreach ($v in @{ CV_PROGETTI = $w; UV_SYSTEM_CERTS = "true" }.GetEnumerator()) { [Environment]::SetEnvironmentVariable($v.Key, $v.Value, "User"); Set-Item "env:$($v.Key)" $v.Value }
    New-Item -ItemType Directory -Force C:\stampe-ej200 | Out-Null; "git, CV_PROGETTI, UV_SYSTEM_CERTS e C:\stampe-ej200: fatti"
    foreach ($u in $link) { $d = Join-Path $w (($u.TrimEnd('/') -split '/')[-1] -replace '\.git$', ''); if (Test-Path $d) { "già clonato: " + (Split-Path -Leaf $d) } else { git -C $w clone --quiet $u; if ($LASTEXITCODE) { "FERMO: clone non riuscito: " + (Split-Path -Leaf $d) } else { "clonato: " + (Split-Path -Leaf $d) } } }
    $z = Join-Path $w "zscaler.pem"
    foreach ($r in Get-ChildItem $w -Directory | Where-Object { Test-Path (Join-Path $_.FullName ".git") }) {
      $g = $r.FullName; git -C $g fetch --quiet origin
      if (git -C $g branch -r --list "origin/feature/ingestion-v2") { git -C $g checkout --quiet feature/ingestion-v2 }
      elseif (git -C $g ls-tree --name-only origin/develop app_cycle_validation_v2 2>$null) { git -C $g checkout --quiet develop }
      if (-not (Test-Path $z)) { $p = git -C $g log --all --format= --name-only -- ":/*zscaler.pem" | Where-Object { $_ } | Select-Object -First 1; if ($p) { $h = git -C $g rev-list --all -1 -- ":/$p"; git -C $g cat-file -e "${h}:$p" 2>$null; if ($LASTEXITCODE) { $h = "$h~1" }; git -C $g show "${h}:$p" | Set-Content $z -Encoding ascii } }
      $cosa = @(); if (Test-Path (Join-Path $g "app_cycle_validation_v2")) { $cosa += "v2" }; if (Test-Path (Join-Path $g "ingestion_v2")) { $cosa += "ingestion" }
      $pk = @(Get-ChildItem $g -Recurse -Depth 2 -Force -Filter package.json -ErrorAction SilentlyContinue); if ($pk) { $cosa += "package.json: " + $pk.Count }
      $ln = @(Get-ChildItem $g -Recurse -Depth 2 -Force -Filter launch.json -ErrorAction SilentlyContinue | ForEach-Object { [regex]::Matches((Get-Content $_.FullName -Raw), '"name"\s*:\s*"([^"]+)"') | ForEach-Object { $_.Groups[1].Value } })
      if ($ln) { $cosa += "launch.json: " + ($ln -join ", ") }
      $r.Name + " · ramo " + (git -C $g branch --show-current) + " · " + ($cosa -join " · ")
    }
    if (-not (Test-Path $z)) { $t = Get-ChildItem $w -Recurse -Depth 3 -Filter zscaler.pem -ErrorAction SilentlyContinue | Select-Object -First 1; if ($t) { Copy-Item $t.FullName $z } }
    if (Test-Path $z) { "zscaler.pem: c'è, certificati " + @(Select-String -Path $z -Pattern "BEGIN CERTIFICATE").Count } else { "zscaler.pem: NON trovato" }
    $v2 = @(Get-ChildItem $w -Directory -Depth 1 -Filter app_cycle_validation_v2)
    if ($v2.Count -eq 1) { Set-Location $v2[0].FullName; "Sei nella v2, ramo " + (git branch --show-current) } else { "FERMO: cartelle app_cycle_validation_v2 trovate: " + $v2.Count }
  }
}
```

- **Deve uscire:** alla fine `Sei nella v2, ramo develop`. Sopra: `clonato: …` per ogni
  repository e `zscaler.pem: c'è`.
- **Con un `FERMO`:** foto a Claude.
- **Poi:** chiudi VS Code e riaprilo; Copilot su **Ask**.
- **Mandami:** la foto di tutte le righe.

**P2.1 Cosa c'è nei repository** (sola lettura, 0 $). ✅ (21-12) Dopo P2 nessun repository ha il ramo
`feature/ingestion-v2` e nessuno ha un `launch.json`: il blocco cerca `ingestion_v2` in tutti
i rami e scrive come partono login e frontend (gli script di `package.json`). Dopo aver
riaperto VS Code, da qualunque cartella.

```powershell
if ($true) {
  foreach ($r in Get-ChildItem $env:CV_PROGETTI -Directory | Where-Object { Test-Path (Join-Path $_.FullName ".git") }) {
    $g = $r.FullName; "=== " + $r.Name + " (ramo " + (git -C $g branch --show-current) + ")"
    $rami = @(git -C $g branch -r --format "%(refname:short)" | Where-Object { $_ -and $_ -notmatch 'HEAD|^origin$' })
    "rami: " + ($rami -join ", ")
    foreach ($b in $rami) { $p = git -C $g ls-tree -r -d --name-only $b | Where-Object { $_ -match '(^|/)ingestion_v2$' } | Select-Object -First 1; if ($p) { "ingestion_v2 nel ramo " + $b + ": " + $p } }
    "in alto: " + ((Get-ChildItem $g -Force | Where-Object Name -ne ".git" | ForEach-Object Name) -join ", ")
    foreach ($pk in Get-ChildItem $g -Recurse -Depth 2 -Filter package.json -ErrorAction SilentlyContinue | Where-Object FullName -notmatch 'node_modules') { $s = (Get-Content $pk.FullName -Raw | ConvertFrom-Json).scripts; "package.json in ." + $pk.DirectoryName.Substring($g.Length) + ": " + (($s.PSObject.Properties | ForEach-Object { $_.Name + " = " + $_.Value }) -join " | ") }
  }
}
```

- **Deve uscire:** per ogni repository `=== nome`, i rami, le cartelle in alto e, dove ci sono,
  `ingestion_v2 nel ramo …` e gli script di `package.json`.
- **Mandami:** la foto di tutte le righe (anche in due foto, scorrendo). Da lì Claude scrive
  P7 (login e frontend) e il ramo dell'ingestion.

**P2.2 L'ingestion e la guida del frontend.** ✅ (21-12) Da P2.1: l'ingestion sta nel repository della
cycle validation con i trattini normali (accanto a `indexing`), ramo `develop`
(`feature/ingestion-v2` non c'è più: è già unito). Login e frontend sono in due repository a
parte; quello del frontend ha una guida per avviarli sul PC («HOW TO RUN…»). Il blocco mette
l'ingestion su `develop` e apre la guida in VS Code.

```powershell
if ($true) {
  $i = @(Get-ChildItem $env:CV_PROGETTI -Directory | Where-Object { (Test-Path (Join-Path $_.FullName ".git")) -and (git -C $_.FullName ls-tree -d --name-only origin/develop ingestion_v2 2>$null) })
  if ($i.Count -ne 1) { "FERMO: repository con ingestion_v2 su develop trovati: " + $i.Count } else { git -C $i[0].FullName checkout --quiet develop; "ingestion: ramo " + (git -C $i[0].FullName branch --show-current) + ", cartella ingestion_v2: " + (Test-Path (Join-Path $i[0].FullName "ingestion_v2")) }
  $h = Get-ChildItem $env:CV_PROGETTI -Recurse -Depth 1 -Filter "HOW TO RUN*.md" -ErrorAction SilentlyContinue | Select-Object -First 1
  if ($h) { code $h.FullName; "aperta la guida del frontend: Ctrl+Shift+V per leggerla" } else { "guida del frontend NON trovata" }
}
```

- **Deve uscire:** `ingestion: ramo develop, cartella ingestion_v2: True` e `aperta la guida
  del frontend`.
- **Poi:** nella guida premi **Ctrl+Shift+V** (anteprima) e scorri tutta la pagina.
- **Mandami:** la foto delle righe del terminale e le foto di tutta la guida (anche più foto):
  da lì Claude scrive P7 (login e frontend in «CV v2»).

**P2.3 Certificati e script** (dalla guida «HOW TO RUN…», parti 3 e 4; 0 $). Permette gli
script di PowerShell (`RemoteSigned`, serve a `npm` e ai `.venv`), mette il certificato
Zscaler del frontend in `zscaler.pem`, fa in `Documenti\certs` il bundle «CA pubbliche +
Zscaler» e lo salva nelle variabili dell'utente (`SSL_CERT_FILE`, `REQUESTS_CA_BUNDLE`,
`PIP_CERT`, `AWS_CA_BUNDLE`; `NODE_EXTRA_CA_CERTS` e `CERT_FILE` col solo Zscaler), poi prova
`pip`. Da qualunque cartella.

```powershell
if ($true) {
  $w = $env:CV_PROGETTI; $z = Join-Path $w "zscaler.pem"
  Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser -Force
  $zf = Get-ChildItem $w -Recurse -Depth 2 -Filter "Zscaler*.pem" -ErrorAction SilentlyContinue | Where-Object { $_.FullName -ne $z } | Select-Object -First 1; if ($zf) { Copy-Item $zf.FullName $z -Force }
  $certifi = py -3.14 -c "from pip._vendor import certifi; print(certifi.where())" 2>$null
  if (-not (Test-Path $z)) { "FERMO: manca zscaler.pem (P2). Niente cambiato." } elseif (-not $certifi) { "FERMO: certifi di pip non trovato (Python 3.14 di P1?). Niente cambiato." } else {
    $cd = Join-Path $HOME "Documents\certs"; New-Item -ItemType Directory -Force $cd | Out-Null
    $cf = Join-Path $cd "zscaler.pem"; $cb = Join-Path $cd "ca-bundle-zscaler.pem"; Copy-Item $z $cf -Force
    Get-Content $certifi, $cf | Set-Content $cb -Encoding ascii
    $vars = [ordered]@{ CERT_DIR = $cd; CERT_FILE = $cf; NODE_EXTRA_CA_CERTS = $cf; PIP_CERT = $cb; SSL_CERT_FILE = $cb; REQUESTS_CA_BUNDLE = $cb; AWS_CA_BUNDLE = $cb }
    foreach ($k in $vars.Keys) { [Environment]::SetEnvironmentVariable($k, $vars[$k], "User"); Set-Item "env:$k" $vars[$k] }
    py -3.14 -m pip config set global.cert $cb *> $null
    py -3.14 -m pip download certifi --no-deps -d (Join-Path $env:TEMP "piptest") *> $null; $pip = if ($LASTEXITCODE) { "ERRORE" } else { "OK" }
    "certificati: Zscaler" + $(if ($zf) { " del frontend" } else { " di P2" }) + ", bundle con " + @(Select-String -Path $cb -Pattern "BEGIN CERTIFICATE").Count + " certificati, 7 variabili salvate"
    "prova di pip: " + $pip + " · script di PowerShell: " + (Get-ExecutionPolicy -Scope CurrentUser)
  }
}
```

- **Deve uscire:** `certificati: Zscaler del frontend, bundle con … certificati, 7 variabili
  salvate` e `prova di pip: OK · script di PowerShell: RemoteSigned`.
- **Poi:** chiudi VS Code e riaprilo (le variabili nuove valgono nei terminali nuovi).
- **Mandami:** la foto delle due righe.

**P3. AWS.** Il profilo ha lo stesso nome che usa la guida (il blocco lo legge da lì e lo
scrive a schermo), così `launch.json` e gli script dei colleghi vanno senza cambiare niente.
Il blocco lancia `aws configure sso` per quel profilo, lo salva in `AWS_PROFILE` (così basta
`aws sso login`, senza `--profile`) e prova l'accesso. A `aws configure sso` rispondi così:

1. *SSO session name*: `sso`. *SSO start URL*: il link della scheda «AWS access portal»
   fino a `/start` compreso. *SSO region*: `eu-south-1` (se dà errore, chiedila all'IT).
   *Registration scopes*: **Invio**.
2. Si apre il browser: **Allow**. Nel terminale scegli l'account di **QA** e il ruolo **data
   science** (quello della guida). *Default client Region*: `eu-south-1`. *Output format*:
   `json`.

```powershell
if ($true) {
  $h = Get-ChildItem $env:CV_PROGETTI -Recurse -Depth 1 -Filter "HOW TO RUN*.md" -ErrorAction SilentlyContinue | Select-Object -First 1
  $p = if ($h) { [regex]::Match((Get-Content $h.FullName -Raw), '"AWS_PROFILE"\s*:\s*"([^"]+)"').Groups[1].Value }
  if (-not $p) { "FERMO: guida o profilo nella guida non trovati. Niente cambiato." } else {
    "Profilo: " + $p; Remove-Item env:AWS_PROFILE -ErrorAction SilentlyContinue
    if ($p -notin @(aws configure list-profiles)) { aws configure sso --profile $p }
    [Environment]::SetEnvironmentVariable("AWS_PROFILE", $p, "User"); $env:AWS_PROFILE = $p
    aws sts get-caller-identity *> $null; if ($LASTEXITCODE) { aws sso login }
    aws sts get-caller-identity *> $null; if ($LASTEXITCODE) { "FERMO: accesso AWS non riuscito." } else { "Accesso AWS riuscito con il profilo della guida." }
  }
}
```

- **Deve uscire:** `Profilo: …`, le domande di `aws configure sso`, alla fine `Accesso AWS
  riuscito con il profilo della guida.` L'account CI/CD serve solo nella console (4.1).
- **Mandami:** la foto delle ultime righe.

**P4. La v2** (cartella della v2). Prima le librerie (la libreria d'accesso viene da
`vendor/`), poi **2.1 Aggiornare**.

```powershell
uv sync --all-groups --extra aws --extra redshift
```

- **Deve uscire:** `Installed … packages`, senza errori. Con `No interpreter found for Python
  3.14`: P1. Con un errore sui certificati: chiudi e riapri VS Code (P2.3) e rilancia.
- Poi 2.1: **Deve uscire** `... passed`, nessun `failed`.
- **Mandami:** la foto della fine di Aggiornare.

**P5. I file che stavano solo sul vecchio PC** (cartella della v2, tutti fuori da git).
Bucket, modello e regione si leggono dal secret di ambiente (il nome sta nel `Dockerfile`); a
schermo nessun valore.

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

- **Deve uscire:** `Scritti data/bucket.txt e data/settings.yaml ...` e niente altro
  (`data/` è fuori da git).

La fotografia della conoscenza civile (serve a 3.1 e 3.2; 0 $, qualche minuto):

```powershell
uv run cycle-validation eval fotografia --bucket (Get-Content data/bucket.txt) --regione eu-south-1 --prefisso "Manufacturing AI/ingestion-v2-test-qa-output/knowledge/civil/" --out "eval/casi/aziendali/conoscenza/foto-$(Get-Date -Format yyyyMMdd)"
```

- **Deve uscire:** `Fotografia in eval/casi/aziendali/conoscenza/foto-… : N oggetti`.
- **Le stampe:** ricopiale da dove le avevi avute: le civili nella cartella dei progetti (fuori
  dai repository), le EJ200 e i DT in `C:\stampe-ej200`.
- **Le macchine attive** (`data/macchine_attive.json`): per ora no (Redshift in pausa, DBeaver
  da rifare). In locale le targhe escono N/A «controllo spento»; in QA la v2 legge Redshift.
- **Mandami:** la foto delle righe dei due blocchi.

**P6. «CV v2» in Run and Debug** (cartella della v2). Scrive `.vscode\launch.json` nella
cartella dei progetti con tre configurazioni: `login` e `app_frontend` prese dalla guida
«HOW TO RUN…» (con le cartelle di questo PC e il profilo di P3) e «CV v2 (porta 8003)»
(DOCUMENTAZIONE 13.7; nome del secret dal `Dockerfile`), più la voce composta «CV v2» con
tutte e tre. Le altre app della guida e il task «Centralizer prerequisites» (tunnel di
OpenSearch) alla v2 non servono. Se il file c'era, la prima volta ne fa una
copia (`launch.json.prima-di-cv2`). Si può rilanciare.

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

**P7. Login e frontend: installare.** Per il login fa il `.venv` nella sua cartella con la
versione di Python del suo `Dockerfile` (se manca la scarica `uv`) e installa il suo
`requirements.txt`; per il frontend `npm install` (con il certificato di P2.3). Qualche
minuto. Da qualunque cartella.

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
- **Mandami:** la foto delle righe (con un `ERRORE`, anche le righe rosse sopra).

**P8. La prova.** Run and Debug → **«CV v2»** → play (parte anche `aws sso login`, se serve,
con P3). Nel browser `http://localhost:3000`, pulsante **SSO**, carica un ciclo MOS di esempio.
Il login in locale torna su `localhost:3000` (`REDIRECT_URI` e `FRONTEND_URL` della guida); per
vedere la cycle validation serve essere nei permessi di QA (`permissions.json`).

- **Deve uscire:** «Validation Passed» o «Completed with Errors» con le righe; targhe N/A.
- **Mandami:** la foto del risultato. Poi si riparte dalla sezione 1, gruppo A.

---

## 0. Prima di iniziare

### 0.1 Le cartelle

VS Code è aperto sulla cartella dei progetti (la variabile `CV_PROGETTI`, «PC nuovo» P2) e il
terminale parte da lì. Dentro ci sono i repository aziendali. Ne servono due, in due repository diversi:

| Cartella | Ramo | Sezioni |
|---|---|---|
| `app_cycle_validation_v2` (accanto a `app_cycle_validation` e `buildspec.yml`) | `develop`; per il DT `feature/dt` (2.3) | 2-4 |
| `ingestion_v2` (accanto a `indexing`) | `develop` | 5 |

**Prima di ogni blocco entra nella cartella giusta** con uno di questi due blocchi (la trovano
da soli; con `FERMO` niente è cambiato: foto a Claude).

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

- **Deve uscire:** `Sei nella v2, ramo develop` (o `feature/dt` nel gruppo D della sezione 1)
  oppure `Sei in ingestion_v2, ramo develop`.
- **Se nella v2 esce un altro ramo** (per tornare da `feature/dt`: 2.3 Blocco 2):

```powershell
git fetch --quiet origin develop; git checkout --quiet develop; git merge --quiet --ff-only origin/develop; git branch --show-current
```

  Deve uscire `develop`. Con un errore: foto a Claude.

### 0.2 Come si lancia un blocco

VS Code → **Terminal → New Terminal** → entra nella cartella (0.1) → copia il blocco,
**Ctrl+V**, **Invio** → aspetta → guarda **Deve uscire** → manda la foto di **Mandami**.

**Regole:** Copilot su **Ask** (Agent solo nella sezione 5). Mai foto di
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
$env:NODE_EXTRA_CA_CERTS = "$HOME\Documents\certs\zscaler.pem"; $env:AWS_CA_BUNDLE = "$HOME\Documents\certs\ca-bundle-zscaler.pem"
```

---

## 1. Lista dei compiti, in ordine

Un compito alla volta, dall'alto. Dopo ogni **Mandami** manda la foto a Claude e aspetta la
risposta: Claude segna il compito con ✅ e dice se andare avanti. Dove c'è «niente foto» vai
subito al compito dopo. Prima di tutto: Copilot su **Ask**, niente «Allow all».

| Gruppo | Compiti | Dove | Scadenza |
|---|---|---|---|
| PC nuovo | P1-P8 (prima di tutto) | capitolo «PC nuovo» | — |
| A · La v2 nuova in QA | 1-6 | ramo `develop`, frontend QA | — |
| B · Le stampe PVRM340 | 7 (quando arriva una stampa PVRM340) | ramo `develop`, sul PC | 22-12 |
| C · Domande a Copilot sul frontend | 8-9 | cartella del frontend, Copilot su **Ask** | — |
| D · Il lavaggio con il DT | 10-17 | ramo `feature/dt` (non va in QA) | 22-12 |
| E · Altre prove in QA | 18-20 | frontend QA | — |

### A · La v2 nuova in QA (ramo `develop`)

Arriva il codice nuovo: la «presa in carico da perizia» N/A senza modello (MG192); i codici
EJ200 non nel documento citato cercati in tutto il catalogo (MG189); al modello EJ200 solo le
pagine con i codici (MG190); in «Trovato in» EJ200 anche il paragrafo (MG191). In QA il
lavaggio resta **spento** (si prova nel gruppo D).

**1. Aggiornare.** Entra nella v2 (0.1), poi **2.1**.
- **Deve uscire:** `Sei nella v2, ramo develop`; poi forse qualche `tolto: ...` e `... passed`,
  **nessun** `failed`.
- **Mandami:** la foto dell'ultima riga e delle righe `tolto:`.

**2. Salvare.** **2.2**, Blocco 1 e Blocco 2.
- **Deve uscire:** la riga del push e `## develop...origin/develop` senza `[ahead ...]`.
- **Mandami:** la foto della parte finale.

**3. Pipeline e nuovo deploy.** **4.1**, punti 1-3 (pipeline verde, immagine nuova in ECR,
**Force new deployment**).
- **Deve uscire:** nel log del task nuovo `Knowledge loaded in N s` e la riga `Configurazione:
  modello …, sessioni insieme …, EJ200 acceso`.
- **Mandami:** la foto della pipeline verde, dell'immagine nuova e della riga `Configurazione`.

**4. Prova QA: «A3 errori»** (`e9b74c84`), dal frontend QA.
- **Deve uscire:** sempre 3 Error; nel Task Code della 025 «Task code non nel manuale,
  probabilmente sbagliato: …350-070; il ciclo cita …350-029.»; la 035 OK o N/A «Controllo
  visivo del lavoro dell'operazione 25»; la 020 N/A «presa in carico del pezzo da perizia»;
  fonti «SPM · » e la sigla del manuale motore; **targhe OK**. Nel log: `Macchine attive: N
  lette in X s`, poi righe rientrate come `   controllo machine_tag finito: …`, `   modello,
  tornata 1: …` e una `   modello: op. 025 risposta …, 4.1 s, token … (finite 3 di 9)` per ogni
  sessione, fino a `4/4 fine`.
- **Se le targhe escono Warning** e nel log c'è `Server refuses SSL`: Redshift in pausa (console
  AWS, account **QA**, **Amazon Redshift** → **Cluster**, stato *Paused*). Chiedi al collega
  quando riparte, **non riprenderlo tu**.
- **Mandami:** l'intestazione del risultato, le righe 020, 025 e 035 e il log da `0/4` a `4/4`.

**5. Prova QA: «stadio 5 A1»** (stampa nuova), dal frontend QA.
- **Deve uscire:** la 010 N/A «prelievo e identificazione del pezzo»; se c'è, la «presa in
  carico da perizia» N/A; sempre 0 Error.
- **Mandami:** l'intestazione del risultato e la riga 010.

**6. Prova QA: «EJ200 A3»** (la stampa nuova dell'11-12), dal frontend QA, parte EJ200.
- **Deve uscire:** la 070 Warning: «[da guardare] Codici in un documento non citato dal ciclo»
  con «Nel catalogo: … pag. N», se i 2 codici sono in un'altra pubblicazione; se non ci sono,
  «[non controllabile] Codici non trovati» come prima. Negli OK «Trovato in …, pag. N» con il
  titolo del paragrafo, se la pubblicazione ne ha. Nel log una riga `Codici cercati in tutto il
  catalogo EJ200: 2 codici, N pubblicazioni (0 non lette), trovati T, t s`.
- **Mandami:** l'intestazione, le righe 050, 070 e 080 e la riga `Codici cercati` del log, con i
  secondi.

Le righe del log `Failed to publish CloudWatch metric … AccessDenied` non fermano niente (al
ruolo del task manca `cloudwatch:PutMetricData`: lo dà chi gestisce AWS).

### B · Le stampe PVRM340 (ramo `develop`, sul PC)

**7. (in attesa di una stampa PVRM340) Come la v2 legge una PVRM340.** Dopo il compito 1,
nella cartella della v2. Prima copia il percorso di una stampa PVRM340 (in Esplora file: tasto
destro sul PDF, «Copia come percorso»); il blocco lo chiede: incollalo (**Ctrl+V**) e **Invio**.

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

- **Deve uscire:** con `--breve` una riga con il numero di operazioni e il parser (non il
  modello); con `--struttura 1` come il parser vede ogni riga della prima pagina, senza il testo.
- **Mandami:** la foto delle due uscite (con `--struttura` solo la parte in alto, fino alla riga
  di `=`). Se puoi, anche 2-3 stampe diverse con `--breve`.

### C · Domande a Copilot sul frontend (Copilot su **Ask**, cartella del frontend aperta)

**8. Il trattino sotto la scheda.** Incolla:

```text
Nel frontend Cycle Validation, tabella Operations, colonna Scheda: cosa viene scritto sotto il
codice della scheda (campo scheda.tabNumber)? Da quali campi dell'oggetto scheda (task, class,
sp_orig, altri) e cosa mostra quando il campo è null, quando manca del tutto e quando è una
stringa vuota? Rispondi con il nome del file, le righe e il codice che lo disegna. Non
modificare niente.
```

- **Deve uscire:** il file e le poche righe che disegnano la cella, con i campi usati.
- **Mandami:** la foto della risposta.

**9. I file DT e DM e la colonna DT.** Incolla:

```text
Nel frontend Cycle Validation, con le modifiche per i file DT e DM: 1) a quali rotte del
backend vengono mandati dt_files e dm_files (EJ200 /upload, /validation, civili)? 2) nella
colonna «Dettaglio tecnico (DT)» che tipo si aspetta technicalDetail (testo o oggetto) e come
sceglie il colore (prefissi «No errors found», «Error found», «Warning», «N/A» come le altre
colonne?) 3) la colonna c'è anche nei cicli civili? Rispondi con file, righe e codice. Non
modificare niente.
```

- **Deve uscire:** per ogni domanda il file, le righe e il codice.
- **Mandami:** la foto della risposta.

### D · Il lavaggio con il DT (ramo `feature/dt`)

Per un ciclo con «CLEANING» nella descrizione la v2 legge il cartellino (DT) e cerca P/N e data
module negli RN su S3. Il frontend manda i DT (`dt_files`) e i DM (`dm_files`) e mostra la
colonna «Dettaglio tecnico (DT)» (`technicalDetail`); i DM per ora la v2 li conta soltanto. Il
DT e il ciclo restano fuori dalle cartelle git. Su questo ramo il push non va in QA.

**10. Andare su `feature/dt`.** **2.3 Blocco 1** (la prima volta crea il ramo).
- **Deve uscire:** `Sei nella v2, ramo feature/dt`.
- **Mandami:** niente foto (con `FERMO`: la foto).

**11. Aggiornare sul ramo.** **2.1**: sul ramo scarica da solo la versione `dt`.
- **Deve uscire:** `versione: …` (7 caratteri), poi `... passed`, **nessun** `failed`.
- **Mandami:** la foto della riga `versione` e dell'ultima riga.

**12. Come la v2 legge il DT** (0 $, senza codici). Il blocco chiede il percorso del DT
(«Copia come percorso», poi **Ctrl+V** e **Invio**):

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

- **Deve uscire:** `pagine 6, operazione 020, righe N`; la riga `cartiglio: ciclo sì,
  descrizione sì, revisione sì, emissione sì, revisione dopo l'emissione sì, «ATTENZIONE» no`
  (i `no` dimmeli: lì il cartiglio non si legge ancora); poi una riga per pezzo della tabella, come
  `riga 1 (pag. 1): RN 1, P/N 1, data module sì, metodo A`; con `--struttura 1` ogni riga della
  pagina 1 come `[RN] [PN] [DM]` (o `-`). Se esce `non letto` o `righe 0`, fermati qui.
- **Mandami:** la foto delle due uscite e quanti pezzi vedi tu nel DT, pagina per pagina.

**13. Il DT contro gli RN su S3** (0 $, senza codici), nello stesso terminale. Il blocco
chiede il percorso della stampa del ciclo di lavaggio:

```powershell
if ($true) {
  [Console]::OutputEncoding = [Text.Encoding]::UTF8; $env:PYTHONIOENCODING = "utf-8"
  $ciclo = (Read-Host "Percorso della stampa del lavaggio (Ctrl+V, Invio)").Trim().Trim('"')
  if (-not (Test-Path -LiteralPath $ciclo)) { "FERMO: file non trovato, ricopia il percorso." } elseif (-not $dt) { "FERMO: manca il DT: prima il compito 12." } else {
    uv run cycle-validation prova-ej200 $ciclo --dt $dt --diagnosi --bucket (Get-Content data/bucket.txt) --conoscenza-ej200 "Manufacturing AI/ingestion-v2-test-qa-output/knowledge/ej200/current.json" --regione eu-south-1
  }
}
```

- **Deve uscire:** `ciclo di lavaggio (parola nella descrizione del ciclo): sì` (con `no` sei
  su `develop`: torna al compito 10); poi per ogni riga del DT `RN 1: righe …, sezioni Cleaning
  1 …; P/N 1 pag. 1; data module sotto Cleaning pag. 2`. `non nella conoscenza` = l'RN non è
  stato ingestionato; `sezioni Cleaning 0` = il titolo nell'RN è scritto in un modo che la v2
  non riconosce ancora.
- **Mandami:** la foto di tutta l'uscita dopo la riga `Catalogo`.

**14. La validazione** (0 $: il lavaggio non usa il modello), nello stesso terminale (usa il
DT e la stampa dei compiti 12 e 13):

```powershell
uv run cycle-validation prova-ej200 $ciclo --dt $dt --bucket (Get-Content data/bucket.txt) --conoscenza-ej200 "Manufacturing AI/ingestion-v2-test-qa-output/knowledge/ej200/current.json" --regione eu-south-1
```

- **Deve uscire:** righe `technical_sheet` (CORRETTO, ERRATO `PN_ASSENTE_NELL_RN` o WARNING
  `DATA_MODULE_ASSENTE_NELL_RN` / `FONTE_ASSENTE`); `CARTELLINO_MANCANTE` sulle operazioni
  senza DT; gli altri controlli `ESCLUSO_DA_REGOLA`.
- **Mandami:** la foto dei conteggi.

**15. Dal frontend in locale.** VS Code → **Run and Debug** → **«CV v2»**; il frontend in
locale con le modifiche del collega, `http://localhost:3000`, parte EJ200: carica la stampa del
lavaggio, con «Dettaglio tecnico (DT)» il DT e, se puoi, con «Data Module (DM)» un DM.
- **Deve uscire:** nella colonna «Dettaglio tecnico (DT)» l'esito del cartellino
  (`No errors found. Lavaggio: …`, un Error o un Warning) sulle operazioni con il DT e
  `Warning: [non controllabile] Manca il cartellino …` sulle altre; con il DM la nota «Data
  module caricati (1) non ancora usati.». Nel terminale di «CV v2»: `0/4 caricamento ricevuto
  (ej200, … KB, cartellini 1, data module 1)` e `ciclo di lavaggio: cartellini 1, collegati
  alle operazioni …`.
- **Mandami:** la foto della tabella e delle righe `Ciclo …` del terminale.

**16. Salvare sul ramo.** Ferma «CV v2», poi **2.2 Blocco 1** (commit) e **2.3 Blocco 3**
(push su `feature/dt`).
- **Deve uscire:** la riga del push e `## feature/dt...origin/feature/dt` senza `[ahead ...]`.
- **Mandami:** la foto della parte finale.

**17. Tornare su `develop`.** **2.3 Blocco 2**, poi **Aggiornare** (2.1): rimette la v2 di
`main`, con il lavaggio spento.
- **Deve uscire:** `Sei nella v2, ramo develop`, poi `... passed`, **nessun** `failed`.
- **Mandami:** niente foto (con `FERMO` o `failed`: la foto).

### E · Altre prove in QA (frontend QA, un ciclo alla volta)

Per ogni ciclo, come nella sezione 3: l'intestazione e tutte le righe, poi i Warning e gli Error
controllati a mano (3.1, 3.2).

**18. Il ciclo MOS più lungo.**
- **Deve uscire:** il risultato in meno di **10 minuti**.
- **Mandami:** l'intestazione, i minuti e per ogni Warning o Error «giusto», «sbagliato» o «da
  capire» con il numero dell'operazione.

**19. Un DR scegliendo MOS.**
- **Deve uscire:** «Modulo sbagliato».
- **Mandami:** la foto del messaggio.

**20. La prima validazione di una chat nuova.**
- **Deve uscire:** il risultato, senza blocchi. Se si blocca: F12 → **Network** → la riga
  rossa o in attesa.
- **Mandami:** l'intestazione (o la foto della riga di Network).

### Dopo, quando Claude lo dice

Ingestion su ECS (5.3, 5.4); grande ingestion civile (mancano M4, M5, M6; a M3 un capitolo; a
M1 3 task). I blocchi per dopo l'ingestion (fotografia della conoscenza, lista dei manuali,
prove sui cicli) sono nella cronologia di git: Claude li rimette qui quando servono.

---

## 2. Aggiornare e salvare

**Cartella:** `app_cycle_validation_v2` (0.1), come nelle sezioni 3 e 4.

### 2.1 Aggiornare il codice sul PC

**Quando:** ogni volta che Claude cambia qualcosa. Su `develop` scarica `main` del repository
personale, su `feature/dt` il ramo `dt` (scrive `versione: …`). Toglie i
file che non ci sono più (`tolto: ...`; mai i documenti di `docs/` già in git, come
`NUOVE_FUNZIONALITA.md`), copia codice, test e documenti, lancia i test. **Non
tocca** `data/`, `runs/`, `eval/casi/aziendali/`, `Dockerfile`, `vendor/` e `uv.lock` (lo rifà
`uv` sul PC con la libreria vera di `vendor/`).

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

Di solito scarica l'ultima versione. Solo se un passo lo dice, prima si scrive `$versione` (un
commit preciso; il blocco poi la dimentica). La versione `dt` va solo su `feature/dt`.

- **Deve uscire:** forse qualche `tolto: ...`, poi `... passed` (qualche `skipped` va bene),
  **nessun** `failed`. Con `FERMO` o `Failed to spawn: pytest`: terminale nella cartella
  sbagliata, entra e rilancia.
- **Mandami:** la foto dell'ultima riga e delle righe `tolto:` (con `failed`: l'elenco `FAILED`).

### 2.2 Salvare nel repository aziendale

**Quando:** dopo un Aggiornare andato bene. Salva la v2 sul ramo `develop` (i dati aziendali
restano fuori; `main` non cambia). Su `feature/dt` il Blocco 1 è lo stesso, il push è il Blocco
3 di 2.3. **Il push su `develop` fa partire la pipeline di QA:** dopo,
4.1. Due blocchi: commit e push.
Di `docs/` vanno nel repository aziendale `DOCUMENTAZIONE.md`, `NUOVE_FUNZIONALITA.md` e la
cartella degli appunti (`docs/Appunti…`, Excel compresi): lo dice il
`.gitignore` della v2. Gli altri documenti (COPILOT, MEMORIA, le funzionalità future, foto ed
esempi) restano sul PC, ma fuori da git.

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

- **Deve uscire:** righe `M`/`A`/`D` solo sotto le cartelle del `git add`, **niente** sotto
  `data/` o `runs/`; sotto `docs/` solo `DOCUMENTAZIONE.md`, `NUOVE_FUNZIONALITA.md` e la
  cartella degli appunti. Poi il riepilogo del commit.
  `nothing to commit` va bene: lancia lo stesso il blocco 2.

**Blocco 2: push** (controlla da solo ramo e file; se qualcosa non torna scrive `FERMO` e non
manda niente; i file tolti non contano, conta quello che entra). Se intanto qualcuno ha
mandato altro su `develop` (il collega), lo unisce prima del push.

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

- **Deve uscire:** la riga del push, l'ultimo commit e `## develop...origin/develop` **senza**
  `[ahead ...]`. `Everything up-to-date` va bene (niente di nuovo: la pipeline non parte).
- **Se esce `FERMO` o il push è rifiutato:** non insistere, niente `--force`: foto a Claude.
- **Mandami:** la foto della parte finale; poi 4.1.

### 2.3 Il ramo del cartellino (`feature/dt`)

Le cose nuove del DT si provano sul ramo `feature/dt` (da `develop`): lì il lavaggio è acceso.
Aggiornare (2.1) su questo ramo scarica da solo il ramo `dt` del repository personale. Il push
su `feature/dt` **non** fa partire la pipeline di QA. Prima di cambiare ramo si salva (commit):
con modifiche non salvate i blocchi scrivono `FERMO` e le elencano.

**Blocco 1: andare su `feature/dt`** (la prima volta lo crea da `develop` e lo manda su GitHub):

```powershell
$sporchi = git status --short --untracked-files=no
if ($sporchi) { "FERMO: file cambiati e non salvati (prima 2.2 Blocco 1). Niente cambiato:"; $sporchi } else {
  git fetch --quiet origin
  if (git rev-parse --quiet --verify refs/remotes/origin/feature/dt) { git checkout --quiet feature/dt; git merge --quiet --ff-only origin/feature/dt }
  else { git checkout --quiet develop; git merge --quiet --ff-only origin/develop; git checkout --quiet -b feature/dt; git push --quiet -u origin feature/dt }
  "Sei nella v2, ramo " + (git branch --show-current)
}
```

- **Deve uscire:** `Sei nella v2, ramo feature/dt`.

**Blocco 2: tornare su `develop`:**

```powershell
$sporchi = git status --short --untracked-files=no
if ($sporchi) { "FERMO: file cambiati e non salvati (prima 2.2 Blocco 1). Niente cambiato:"; $sporchi } else { git fetch --quiet origin develop; git checkout --quiet develop; git merge --quiet --ff-only origin/develop; "Sei nella v2, ramo " + (git branch --show-current) }
```

- **Deve uscire:** `Sei nella v2, ramo develop`. Poi, prima di usare `develop`, **Aggiornare**
  (2.1): rimette la v2 di `main`, con il lavaggio spento.

**Blocco 3: push su `feature/dt`** (dopo il Blocco 1 di 2.2; controlla ramo e file come 2.2):

```powershell
git fetch --quiet origin develop
$branch = git branch --show-current
$fuori = git diff --name-only --diff-filter=d origin/develop...HEAD | Where-Object { $_ -and $_ -notmatch '^app_cycle_validation_v2/(src|tests|examples|eval/varianti|config|prompts|vendor)/|^app_cycle_validation_v2/(app_backend\.py|requirements\.txt|pyproject\.toml|uv\.lock|README\.md|\.gitignore|\.python-version|Dockerfile|docs/(DOCUMENTAZIONE|NUOVE_FUNZIONALITA)\.md|docs/Appunti[^/]*/[^/]+|eval/errori-noti\.yaml|eval/campagna\.yaml)$|^buildspec\.yml$' }
if ($branch -ne "feature/dt") { "FERMO: sei sul branch '$branch', non su feature/dt. Niente push." }
elseif ($fuori) { "FERMO: nei tuoi commit ci sono file fuori dalle cartelle previste. Niente push:"; $fuori }
else { git push -u origin feature/dt; git log --oneline -1; git status -sb | Select-Object -First 1 }
```

- **Deve uscire:** la riga del push, l'ultimo commit e `## feature/dt...origin/feature/dt`
  **senza** `[ahead ...]`.
- **Se esce `FERMO` o il push è rifiutato:** niente `--force`: foto a Claude.
- **Mandami:** la foto della parte finale.

---

## 3. Prove dal frontend e controllo a mano

**In locale:** VS Code → **Run and Debug** → **«CV v2»**; nel browser `http://localhost:3000`.
**In QA:** il frontend di QA. Costa qualche centesimo per ciclo. Le prove da fare sono nella
sezione 1; qui cosa guardare. Vanno bene: un OK con «Da guardare a mano: …» e i Warning
`[da guardare]` o `[non controllabile]`.

- **DR:** «è un DR?» **sì**; serial e condition dalla stampa (dopo «APPLY ON S/N») oppure
  **`-`**, o presi da `dr_recommendations.json`. OK = `Repair`; Error «nessuna corrispondenza»
  = serial o condition senza recommendation; Info azzurro = `Reject` o `Accept as is` (3.2).
- **EJ200:** la parte EJ200 del frontend («Carica il ciclo EJ200»): al massimo 20 MB e 60
  pagine, con la scritta «EJ200». Fonti «RDR · …»; schede `PG …` N/A grigio.
- **Storico:** riapri, rinomina, cancella una chat. **Download** del CSV.
- **Log** (in locale, terminale di «CV v2»; in QA, i log del servizio): righe `Ciclo <8
  caratteri>: 0/4 …` fino a `4/4 fine: …`, oppure `FALLITA dopo N s: <motivo>` (per il file
  sbagliato `FALLITA … WrongModuleError`).

**Mandami:** l'intestazione dei risultati e le righe `Ciclo …`. Il tuo `[sso: …]` nelle righe va
bene in foto, io non lo ripeto.

### 3.1 Controllare un ciclo a mano

**Quando:** per guardare a mano i Warning e gli Error di un ciclo provato dal frontend.
Costa 0 $ (niente modello).

**Ciclo civile (MOS o DR).** Il programma scrive il foglio di analisi: per ogni operazione
descrizione, targa, task, scheda (con «nella conoscenza: sì/no»), cosa fa la v2 e i link ai
testi dei manuali (Ctrl+clic apre il manuale alla riga). Prima copia il percorso della stampa
(in Esplora file: tasto destro sul PDF, «Copia come percorso»); il blocco lo chiede: incollalo
(**Ctrl+V**) e **Invio**.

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

- **Deve uscire:** il nome della stampa e la riga con il percorso del foglio, che si apre in VS
  Code. Il foglio ha i codici veri: resta in `runs/`, non si manda a nessuno.
- Poi, per ogni riga del frontend con Warning o Error:
  1. nel foglio vai a «Operazione N» e leggi la descrizione intera (nel frontend è corta);
  2. Ctrl+clic sul testo del manuale e confronta numeri, limiti, divieti, materiali e classi;
  3. task «NON trovati»: cercali con Ctrl+Shift+F nella cartella `documents` della conoscenza;
  4. scheda: guarda «nella conoscenza» e il trattamento; il codice accanto (SP.ORIG) deve
     essere quello della scheda;
  5. DT, checklist del collaudo finale, presa in carico: niente da confrontare nei manuali.
- **Mandami:** solo cosa hai trovato, per numero di operazione (giusto, sbagliato, da capire).
  Niente foto del foglio.

**Ciclo EJ200.** Niente foglio: la conoscenza EJ200 non si copia sul PC. Apri la stampa e i
documenti citati (RDR, RN, EF) da dove li consulti di solito, senza salvarli sul PC; poi per
ogni riga del frontend con Warning o Error fai i passi 1, 2, 4 e 5 qui sopra, con il documento
citato al posto del manuale. Le schede `PG …` la v2 non le controlla (N/A grigio): guardale tu
nell'elenco delle schede. I codici SP.ORIG. non sono nelle RDR: si guardano nel loro documento.
**Mandami** come sopra: solo numeri di operazione e giusto, sbagliato o da capire.

### 3.2 Controllare a mano un DR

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

## 4. QA

QA è l'ambiente di prova dell'azienda (ramo `develop`). Il push su `develop` fa partire la
pipeline, che costruisce il Docker della v2: nella v2 lavori direttamente su `develop`, quindi
ogni Salvare (2.2) con un commit nuovo la fa partire. **Su `main` passa la produzione:** solo dopo una
prova QA riuscita. I comandi `controlla-qa` e `carico` (`DOCUMENTAZIONE.md` 14.3) si
rilanciano solo se cambia il secret.

### 4.1 La pipeline e il nuovo deploy

Il push su `develop` fa partire la pipeline di QA (come per la v1). Si controlla in tre punti.

1. **Pipeline** (console AWS, account **CI/CD**, `eu-south-1`): la pipeline della cycle
   validation, tutti i passi verdi (di solito 10-20 minuti). Nel log del build, dopo `pip
   check`: `No broken requirements found.`
2. **ECR** (account **QA**): nel repository della cycle validation, **Images**, refresh. In cima
   un'immagine **nuova**, creata oggi, con i tag `latest` e il commit di `develop` (i 7
   caratteri dell'ultima riga di Salvare, 2.2). Finché in cima c'è ancora quella vecchia, la pipeline
   non ha finito o è ferma: guarda il punto 1.
3. **ECS** (account **QA**): il buildspec non aggiorna il servizio. Cluster →
   servizio della cycle validation QA → **Update** → **Force new deployment**; aspetta che il
   task nuovo sia *Running* e quello vecchio sparisca. Nel log del task: `Knowledge loaded in N s`.

- **Se un passo è rosso:** apri il log del passo e mandami la foto delle **ultime righe**
  (niente secret: se ne vedi uno, coprilo). Non rifare Salvare.
- **Mandami:** la foto della pipeline verde, dell'immagine nuova in ECR e del servizio con il
  task nuovo.

### 4.2 Se la v2 in QA non parte

Se non parte o dà errori su tutti i cicli: si torna alla v1 annullando su `develop`, con `git
revert` (commit nuovi), prima il commit che ha tolto la v1 e poi quello della v2, che
rimette il buildspec della v1. **Mandami** la foto dell'errore: Claude dà il blocco. Le chiavi
della v2 nel secret possono restare.

Civile ed EJ200 sono sempre accesi. Dopo una grande ingestion: nuovi puntatori nel secret e
**Force new deployment** (4.1), senza Salvare.

---

## 5. Ingestion (`ingestion_v2`)

**Cartella:** `ingestion_v2` (0.1). **Ramo:** dal 21-12 sul PC c'è solo `develop`
(`feature/ingestion-v2` è già unito e non c'è più): prima di correggere l'ingestion chiedi a
Claude il ramo da usare; i blocchi di 5.1 e 5.2 sono ancora quelli di `feature/ingestion-v2`.
**Copilot:** su **Ask**; solo per una correzione **Agent**, in una finestra con **solo**
`ingestion_v2`, niente «Allow all»; poi 5.1 e di nuovo **Ask**. L'ingestion è un **task** che
parte e finisce (mai **Stop** a mano: il lucchetto resta 24 ore). In QA legge il **campione di
test** (`…/ingestion-v2-test-qa/`: civil `DR`, `SP`, `SPM`, `TM`, `RM`; ej200 `RDR/raw/RDR - `,
`RN/raw/RN/`, `RI/raw/EF/`) e scrive nell'**output di test** (`…/ingestion-v2-test-qa-output/`).

### 5.1 Salvare le correzioni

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

### 5.2 Portare l'ingestion in `develop`

Controlla tutto (con un problema `FERMO`, niente cambiato), merge **squash** in `develop` (un
solo commit), push, poi riporta `develop` nel ramo. Con conflitti annulla la merge. Se la
pipeline dell'ingestion c'è, il push la fa partire (5.4).

```powershell
git fetch --quiet origin develop feature/ingestion-v2
$avanti = git rev-list --count origin/feature/ingestion-v2..HEAD; $sporchi = git status --porcelain --untracked-files=no
$fuori = git diff --name-only origin/develop...origin/feature/ingestion-v2 | Where-Object { $_ -notmatch '^ingestion_v2/' }
if ((git branch --show-current) -ne "feature/ingestion-v2") {
  "FERMO: non sei su feature/ingestion-v2. Niente cambiato."
} elseif ($avanti -ne "0" -or $sporchi) {
  "FERMO: commit non mandati o file non salvati: prima 5.1. Niente cambiato."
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

### 5.3 Controllo cartelle e task definition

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
  task definition dell'ingestion: va chiesta all'altro team (5.4).
- **Mandami:** la foto di tutto (bucket e account non si vedono; i nomi li vedo io e non li
  ripeto).

### 5.4 Dopo `develop`: immagine e primo giro

Console AWS con SSO, regione **`eu-south-1`**. Tu **non crei niente**: se manca un pezzo, foto a
Claude (va chiesto all'altro team). Nelle foto copri account e nomi di bucket.

1. **Pipeline:** il push su `develop` (5.2) la fa partire. Sta nell'account **CI/CD** (non in
   QA): entra con quel profilo. In **CodePipeline** aspetta che sia **tutta verde**. Rossa: foto delle
   ultime righe del log del build. Non parte o non c'è: foto a Claude.
2. **ECR** (account QA): repository con `cycle-validation-ingestion` nel nome. In cima
   un'**immagine di adesso** con il tag `latest`.
3. **ECS:** cluster dedicato all'ingestion (`cycle-validation-ingestion` nel nome).
   - **Se c'è un servizio dell'ingestion:** **non** fare Force new deployment. Foto a Claude.
   - Prima controlla che le variabili delle cartelle siano quelle scelte (5.3). Se la task definition non c'è: foto a Claude.
   - **Altrimenti:** *Task definitions* → quella dell'ingestion **civile** → **Deploy** → **Run
     task** sul cluster dell'ingestion (Fargate, subnet e security group dei job QA, niente IP pubblico). La
     task definition usa `:latest`, quindi prende l'immagine nuova.
   - Aspetta *Stopped* con **exit code 0** (1 = qualche file fallito; 2 = configurazione). Mai
     **Stop** a mano.
4. **Log (CloudWatch):** l'ultima riga ha `run_id`, i conteggi e la conoscenza `published` o
   `unchanged`; niente `AccessDenied`, `cost_cap` o errori KMS.

- **Mandami:** una foto per passo.
