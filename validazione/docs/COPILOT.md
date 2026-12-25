# Lavorare sul PC aziendale

**Tu** lanci i blocchi e mandi la foto; **Claude** dice il passo dopo; **Copilot** sempre su **Ask**.
Un passo alla volta, nell'ordine.

## 1. Da fare

| | Che cosa | Blocco | Quando |
|:-:|---|:-:|---|
| | **A · Generazione e DT, in fila** | | |
| 1 | Aggiornare il codice e salvarlo | 2.1 e 2.2 | **adesso** |
| 2 | Provare la generazione, sul suo ramo | 2.6 | dopo il 1 |
| 3 | Preparare il frontend | 2.5 Blocco 2 e 2.4 | dopo il 1 |
| 4 | Provare M03 dal frontend | 2.0 | dopo il 3 |
| 5 | Provare gli altri 4 lavaggi | – | dopo il 4, quando M03 va bene |
| 6 | Messaggio al collega per il pulsante nuovo | – | se non l'hai già mandato |
| 7 | Tutti i lavaggi insieme, senza frontend | 2.3 Blocco 1 | se manca il pulsante, o per vedere le RN che mancano |
| 8 | A3 e C3 allo stesso modo | 2.3 Blocco 1 | se hai i file sul PC |
| 9 | Tornare su `develop` | 2.5 Blocco 1 | alla fine delle prove |
| | **B · Quando puoi, non bloccano** | | |
| 10 | Tre foto | – | con il passo 4 o 5, se riesci |
| 11 | Messaggio al cliente | – | quando vuoi |
| 12 | Due targhe | – | quando vuoi |
| 13 | Una stampa fotografata | – | dopo il 4 |
| 14 | Il tipo sbagliato apposta | – | dopo il 4 |
| 15 | Messaggio a chi gestisce AWS | – | prima della produzione |

**Niente va in QA**: `main` e `develop` non cambiano. I DT stanno sul ramo `feature/dt`, la generazione sul ramo
`feature/cycle-generation`, nella cartella `app_cycle_generation` accanto alla v2. I lavaggi si chiamano con il pezzo che cambia nel
nome della cartella: M01, M03, M04, M10, M12. **Le RN non si devono ingestionare:** bastano i file nella cartella.

### A · Generazione e DT

**1. Aggiornare e salvare.** Entra nella v2 (primo blocco della parte 2). Se esce `ramo develop`, prima 2.5 Blocco 2. Poi
2.1, poi 2.2 Blocco 1 e Blocco 2.
- **Deve uscire:** in 2.1 `passed` e nessun `failed`; in 2.2 `## feature/dt...origin/feature/dt`.
- **Mandami:** la foto delle ultime righe dei due.

**2. La generazione** (0 $, senza AWS e senza modello). 2.6 Blocco 1, Blocco 2 e Blocco 3. Nel Blocco 3 premi solo Invio: usa
la RDR inventata.
- **Deve uscire:** nel Blocco 1 `passed`; nel 2 `## feature/cycle-generation...origin/feature/cycle-generation`; nel 3 `Operazioni: 005, 010, 020, 050, 070, 072, 075, 080, 090, 100`, `Scritto …`, e si apre l'Excel.
- **Guarda:** il foglio «Ciclo» (testi e ordine delle operazioni), poi «Passi» e «Da guardare».
- **Mandami:** che cosa cambieresti, operazione per operazione.
- **Una RDR vera:** solo dopo che hai risposto alla domanda G1 (l'Excel con i dati veri può stare sul PC?). Poi si rifà 2.6
  Blocco 3 con il percorso del PDF.

**3. Il frontend.** Prima 2.5 Blocco 2 (si torna su `feature/dt`), poi 2.4.
- **Deve uscire:** `dt_files: sì; doc_files: …`. Con `doc_files: sì` il pulsante dei documenti c'è già.
- **Mandami:** questa riga.

**4. M03 dal frontend** (costa come una validazione normale). Se l'accesso ad AWS è scaduto, prima 2.0.
1. Run and Debug: avvia il frontend e **«CV v2»**. Se erano già accesi, fermali e riavviali: prendono il codice nuovo.
2. `http://localhost:3000`, **SSO**, parte EJ200, chat nuova.
3. Carica la stampa di M03, i 6 DT, i 2 file della sua `DM` e, se c'è il pulsante dei documenti, tutti i PDF della sua `RN`.
- **Deve uscire:** nella colonna DT l'esito di ogni cartellino, `N/A` nella 010 e nella 060. Le altre colonne hanno i
  loro esiti, come in QA.
- **Senza il pulsante dei documenti:** carica le RN insieme ai DT, nello stesso riquadro. Il programma le riconosce e le
  usa come documenti (nel log di «CV v2»: `file caricati: … spostati nel riquadro giusto`).
- **Mandami:** le foto della tabella e del riquadro in alto, se c'è.

**5. Gli altri lavaggi.** Come il 4, uno alla volta: M01, M04, M10, M12, ognuno con i file delle sue cartelle `DT`, `DM`, `RN`.
- **Mandami:** le foto della tabella di ognuno, con il nome (M01…).

**6. Al collega del frontend.** Copia e manda:

> Ciao, nel caricamento dei cicli **EJ200** servirebbe un pulsante in più: **«Documenti (RN, RI, RDR)»**, uguale a quelli di DT
> e Data Module. Nella stessa chiamata di oggi, `POST /cycle_validation/ej200/upload`, manda i file nel campo
> **`doc_files`** (più file, solo PDF, facoltativo). Limiti: 80 file, 50 MB per file, 300 MB in tutto; oltre, il servizio
> risponde 413 con il motivo. Se non si carica niente, non cambia nulla. La risposta ha la stessa forma di oggi.

- Non blocca più le prove: senza pulsante le RN si caricano nel riquadro dei DT. Resta utile per chi userà il programma.
- Il pulsante si può mettere anche prima che il servizio sia in QA: quello di oggi ignora il campo.
- **Mandami:** la sua risposta.

**7. I 5 lavaggi insieme** (0 $, senza AWS, circa un minuto). 2.3 Blocco 1 con la **cartella che contiene tutti i lavaggi**: la
validazione vera, come se caricassi i file dal frontend.
- **Deve uscire:** per ogni lavaggio quanti file ha letto, poi solo le celle con qualcosa da guardare, e in fondo `DT giusti: …`.
- `In alto: Documenti da caricare con il ciclo: …` è l'elenco delle RN che mancano nella cartella `RN`: mettile lì, sempre
  l'ultima issue (il nome del file non conta), e rifai. Se una RN non si trova, vai avanti e dimmelo.
- **Mandami:** le foto di tutto quello che esce.

**8. A3 e C3.** Una cartella per ciclo, con la stampa e una sottocartella (per esempio `RDR`, `RI`) con i suoi documenti,
solo se li hai già sul PC. Poi 2.3 Blocco 1 su quella cartella. Serve a vedere se le RDR e le RI vere si leggono bene.
- **Deve uscire:** nessuna riga `In alto: Documenti caricati con un problema` (se esce, sotto c'è il nome del file).
- **Mandami:** le foto.

**9. Tornare su `develop`.** Ferma «CV v2», poi 2.5 Blocco 1.
- **Deve uscire:** `Sei nella v2, ramo develop`. **Mandami:** questa riga.

### B · Quando puoi

**10. Tre foto.** Con lo schermo dritto e il testo grande.
- **M01, DT 030, righe da 20 a 33** (le pagine da 6 a 10): la 20 è senza RN, la 33 senza P/N.
- **La RN delle righe da 24 a 32** dello stesso DT, a **pagina 5**: i P/N lì sembrano più lunghi di quelli del DT.
- **Una RN della 040 di M04**, la pagina con **«Cleaning Procedure»**: il programma lì non trova nessun data module.

**11. Al cliente.** I documenti (i codici delle prime tre righe sono in `docs\DOCUMENTI_MANCANTI.txt`, da 1 a 5):
- le 3 RI che mancano; la più importante è la n. 1;
- la RN n. 4: serve la issue 09, o va bene la 15?
- il manuale OEM n. 5: serve la change 56, o va bene la 57?
- i 10 data module dei lavaggi: ce li date? I codici li scrive 2.3 Blocco 2, righe `da scaricare` (M03 6, M04 1, M12 3);
- abbiamo 13E, 17E e 19E, ma i DT scrivono 13A, 17A e 19A: la E ha sostituito la A, o sono data module diversi?

Sui lavaggi, chi ha ragione tra la stampa e il DT?

| Lavaggio | Op. | La stampa | Il DT |
|:-:|:-:|---|---|
| M01 | 030 | il testo dice PG116; non ha la RN 3010 | PG115 (come la SCHEDA della stampa); ha la RN 3010 |
| M01 | 030 | – | data module 04A; le sue RN scrivono 01A (in 22 righe): chi è giusto? |
| M03 | 020 | cita la RN 1049 | non ce l'ha |
| M03 | 030 | – | è fermo alla RN 1001 issue 10, c'è la 15: data module 04E o 04A? |
| M03 | 050 | con la tenuta montata: PG100, poi PG115 | PG100 e PG120 |
| M03 | 050 | – | al data module della PG541 manca un pezzo del codice (il «70») |
| M04 | 040 | SCHEDA PG115 | PG120 in tutte e 4 le righe |
| M12 | 030 | cita le RN 7038 e 7041 | non ce le ha |
| M12 | 050 | cita la RN 7045; data 25/05/2026 | non ce l'ha; casella in alto 20/05/2026, tabella in fondo 25/05/2026 |
| M12 | 060 | la RN 7045 è del gruppo 176 | è del gruppo 156, come nel testo della stessa operazione |

**Mandami:** le risposte, e la issue dei documenti che ti danno.

**12. Due targhe.** Chi cura i dati delle macchine controlla quella della 010 e quella della 035 di D1.
**Mandami:** sì o no per ognuna, senza la sigla.

**13. Una stampa fotografata.** Serve a vedere se il modello legge le scansioni. Apri il PDF di un ciclo **civile** piccolo, fai uno
screenshot della prima pagina intera (Win+Shift+S) e salvalo come PNG. Dal frontend: parte civile, non DR, carica il PNG.
- **Deve uscire:** la tabella con le operazioni di quella pagina.
- Se esce `nessun trascrittore è configurato`, il modello delle scansioni è spento: dimmelo, lo accendiamo insieme.
- **Mandami:** la foto della tabella o dell'errore.

**14. Il tipo sbagliato apposta.** Dal frontend, tre volte:

| | Scegli | Carica | Deve uscire |
|:-:|---|---|---|
| a | civile, DR | un MOS | il risultato normale, e in cima alle fonti la riga azzurra **«Tipo di ciclo»** |
| b | civile, non DR | un DR | come sopra, con la riga del DR |
| c | civile, non DR | un EJ200 | errore «Modulo sbagliato … Apri una nuova validazione EJ200 …» |

Dopo la **c** prova a caricare un altro file **nella stessa chat**: si può, o bisogna aprirne una nuova?
**Mandami:** la foto delle fonti di a e b, la foto dell'errore di c, e la risposta.

**15. A chi gestisce AWS.** Copia e manda:

> Ciao, per la validazione dei cicli, prima della produzione, servirebbero quattro cose:
> 1. al ruolo del servizio i permessi `cloudwatch:PutMetricData` e `redshift-data:CancelStatement`;
> 2. due allarmi CloudWatch, namespace `Chatbot/CV`: media di `ValidationWithTechnicalError` sopra 0,1 per 15 minuti; massimo di
>    `MachineRegistryUnavailable` uguale a 1 per 15 minuti;
> 3. un avviso di AWS Budgets sulla spesa mensile di Bedrock;
> 4. il versioning acceso sul bucket della conoscenza e delle chat, e una prova di ripristino di un file in QA.

- **Mandami:** la risposta. Dopo il sì al punto 1 ti dico come accendere le metriche.
- Al collega del frontend, quando vuoi: «con troppe richieste insieme il servizio potrà rispondere **503** con il testo
  "Troppe validazioni in corso: riprova tra poco." Il frontend lo mostra?». **Mandami:** la risposta. Fino ad allora resta spento.

---

## 2. I blocchi (terminale di VS Code)

**Entrare nella v2** (se il terminale è nuovo):

```powershell
$c = @(Get-ChildItem $env:CV_PROGETTI -Directory -Depth 1 -Filter app_cycle_validation_v2)
if ($c.Count -eq 1) { Set-Location $c[0].FullName; "Sei nella v2, ramo " + (git branch --show-current) } else { "FERMO: cartelle app_cycle_validation_v2 trovate: " + $c.Count }
```

- **Deve uscire:** `Sei nella v2, ramo feature/dt`. Con `ramo develop`: 2.5 Blocco 2.

### 2.0 Accesso ad AWS

Quando è scaduto (`conoscenza non letta`, `Token has expired`, `SSO session`). Si apre il browser: conferma e torna qui.

```powershell
aws sso login
```

- **Deve uscire:** `Successfully logged into Start URL: …`. Niente foto: c'è il link dell'azienda.

### 2.1 Aggiornare il codice sul PC

Solo su `feature/dt`: la versione nuova ha i DT accesi e non deve finire in QA.

```powershell
$ramo = git branch --show-current
$tmp = Join-Path $env:TEMP "cv2-aggiornamento"; Remove-Item -Recurse -Force $tmp -ErrorAction SilentlyContinue
git clone --quiet --depth 1 https://DavideZanni@github.com/DavideZanni/cycle-validation-v2.git $tmp
if ($versione) { git -C $tmp fetch --quiet --depth 1 origin $versione; git -C $tmp checkout --quiet FETCH_HEAD; "versione: " + (git -C $tmp rev-parse --short HEAD) }
$qui = (Get-Location).ProviderPath; $mirror = "src", "tests", "prompts", "eval\varianti", "examples"
$da = if (Test-Path "$tmp\validazione") { "$tmp\validazione" } else { $tmp }
$ok = (Test-Path "$da\src\cycle_validation\pipeline.py") -and ((Split-Path -Leaf $qui) -eq "app_cycle_validation_v2") -and ($ramo -eq "feature/dt"); if (-not $ok) { "FERMO: download non riuscito, terminale non nella cartella app_cycle_validation_v2 o ramo diverso da feature/dt (2.5 Blocco 2). Niente cambiato." }
if ($ok) { $tolti = @(foreach ($d in $mirror) { if (Test-Path $d) { Get-ChildItem $d -Recurse -File | Where-Object { $_.FullName -notmatch '\\__pycache__\\' -and -not (Test-Path -LiteralPath (Join-Path $da $_.FullName.Substring($qui.Length + 1))) } } }) + @(Get-ChildItem docs -File -Filter *.md | Where-Object { -not (Test-Path -LiteralPath "$da\docs\$($_.Name)") -and -not (git ls-files -- "docs/$($_.Name)") }); $tolti | ForEach-Object { "tolto: " + $_.FullName.Substring($qui.Length + 1); Remove-Item -LiteralPath $_.FullName -Force } }
if ($ok) { foreach ($d in $mirror) { robocopy "$da\$d" $d /MIR /XD __pycache__ /NFL /NDL /NJH /NJS /NP | Out-Null }; foreach ($d in "docs", "config") { robocopy "$da\$d" $d /E /NFL /NDL /NJH /NJS /NP | Out-Null } }
if ($ok) { Copy-Item "$da\app_backend.py", "$da\requirements.txt", "$da\pyproject.toml", "$da\README.md", "$da\.gitignore" . -Force; Copy-Item "$da\eval\errori-noti.yaml", "$da\eval\campagna.yaml" eval -Force }
if ($ok) { Remove-Item -Recurse -Force eval\casi\sintetici, eval\modelli -ErrorAction SilentlyContinue; Get-ChildItem src, tests -Recurse -Directory -Filter __pycache__ | Remove-Item -Recurse -Force; Remove-Item -Recurse -Force .pytest_cache, .mypy_cache, .ruff_cache -ErrorAction SilentlyContinue }
if ($ok) { Set-Content .python-version "3.14" -Encoding ascii }
Remove-Item -Recurse -Force $tmp -ErrorAction SilentlyContinue; Remove-Variable versione -ErrorAction SilentlyContinue
if ($ok) { $p = @(Get-Content requirements.txt | Where-Object { $_ -match "==" } | ForEach-Object { "-P"; $_ }); uv lock --quiet @p; if ($LASTEXITCODE) { "FERMO: librerie non aggiornate (foto a Claude)." } else { uv run pytest } }
```

- **Deve uscire:** forse qualche `tolto: ...`, poi `... passed`, nessun `failed`. La prima volta scarica le librerie nuove:
  qualche minuto.

### 2.2 Salvare nel repository aziendale

**Blocco 1: commit** (il messaggio nella riga `git commit` lo scrive Claude ogni volta: dice che cosa cambia)

```powershell
if ((git branch --show-current) -ne "feature/dt") { "FERMO: sei su '" + (git branch --show-current) + "', non su feature/dt (2.5 Blocco 2). Niente salvato." } else {
git rm -r -q --ignore-unmatch eval/casi/sintetici eval/modelli
git rm -r -q --cached --ignore-unmatch docs
git add app_backend.py requirements.txt src tests docs/DOCUMENTAZIONE.md examples eval/errori-noti.yaml eval/campagna.yaml eval/varianti config prompts pyproject.toml uv.lock README.md .gitignore .python-version Dockerfile ../buildspec.yml
git add docs
if (Test-Path vendor) { git add vendor }
git rm -r -q --ignore-unmatch ../app_cycle_generation
git status --short
git commit -m "EJ200: documenti caricati con il ciclo, P/N e codici cercati nelle RN, firme e valori dei DT, MOS e DR scambiati, file nel riquadro giusto; un tempo massimo solo per richiesta, richieste uguali fatte una volta, librerie nuove"
}
```

- **Deve uscire:** righe `M`/`A`/`D` solo nelle cartelle del `git add`, niente `data/` o `runs/`.
  `nothing to commit` va bene: vai avanti.

**Blocco 2: push** su `feature/dt` (non va in QA)

```powershell
git fetch --quiet origin develop
$branch = git branch --show-current
$fuori = git diff --name-only --diff-filter=d origin/develop...HEAD | Where-Object { $_ -and $_ -notmatch '^app_cycle_validation_v2/(src|tests|examples|eval/varianti|config|prompts|vendor)/|^app_cycle_validation_v2/(app_backend\.py|requirements\.txt|pyproject\.toml|uv\.lock|README\.md|\.gitignore|\.python-version|Dockerfile|docs/(DOCUMENTAZIONE|NUOVE_FUNZIONALITA|REGOLE_CARTELLINI_OPERATIVI)\.md|docs/Appunti[^/]*/[^/]+|eval/errori-noti\.yaml|eval/campagna\.yaml)$|^buildspec\.yml$' }
if ($branch -ne "feature/dt") {
  "FERMO: sei sul branch '$branch', non su feature/dt. Niente push."
} elseif ($fuori) {
  "FERMO: nei tuoi commit ci sono file fuori dalle cartelle previste. Niente push:"; $fuori
} else {
  git push -u origin feature/dt; git log --oneline -1; git status -sb | Select-Object -First 1
}
```

- **Deve uscire:** `## feature/dt...origin/feature/dt` senza `[ahead ...]`. `Everything up-to-date` va bene.

### 2.3 I cicli con i documenti nella loro cartella

Il percorso si copia da Esplora file con **Ctrl+Shift+C** sulla cartella.

**Blocco 1: la prova** (la cartella di un ciclo, o quella che li contiene tutti)

```powershell
if ($true) {
  [Console]::OutputEncoding = [Text.Encoding]::UTF8; $env:PYTHONIOENCODING = "utf-8"
  $cicli = (Read-Host "Cartella dei cicli (Ctrl+V, Invio)").Trim().Trim('"')
  if (-not $cicli -or -not (Test-Path -LiteralPath $cicli -PathType Container)) { "FERMO: cartella non trovata, ricopia il percorso." } else {
    uv run cycle-validation prova-cartelle $cicli
  }
}
```

- `NON PROVATO: … serve 1 stampa`: accanto alle cartelle c'è più di un PDF. Lascia solo la stampa.

**Blocco 2: quale data module per ogni DT, e le cartelle `DM`** (la cartella di tutti i lavaggi). Si rilancia quando
arrivano data module nuovi: ogni file va in `data module` e nella `DM` di quel lavaggio. Attento alla **lettera**: 13A non è 13E.

```powershell
if ($true) {
  [Console]::OutputEncoding = [Text.Encoding]::UTF8; $env:PYTHONIOENCODING = "utf-8"
  $lavaggi = (Read-Host "Cartella di tutti i lavaggi (Ctrl+V, Invio)").Trim().Trim('"')
  if (-not $lavaggi -or -not (Test-Path -LiteralPath $lavaggi -PathType Container)) { "FERMO: cartella non trovata, ricopia il percorso." } else {
    uv run cycle-validation dm-dei-dt $lavaggi
  }
}
```

- **Deve uscire:** `giusta` per ogni lavaggio; `da scaricare` per i file che mancano.

### 2.4 Il frontend in locale su `develop`

```powershell
if ($true) {
  $fe = @(Get-ChildItem $env:CV_PROGETTI -Directory -Depth 1 -Filter app_frontend_react)
  if ($fe.Count -ne 1) { "FERMO: cartelle app_frontend_react trovate: " + $fe.Count } else {
    Push-Location $fe[0].FullName
    $sporchi = git status --short --untracked-files=no
    if ($sporchi) { "FERMO: nel frontend ci sono file cambiati. Niente cambiato:"; $sporchi } else {
      git fetch --quiet origin develop; $prima = git rev-parse HEAD
      git checkout --quiet develop; git merge --quiet --ff-only origin/develop
      if (git diff --name-only $prima HEAD -- package.json package-lock.json) { npm install }
      $campi = foreach ($campo in "dt_files", "dm_files", "doc_files") { $campo + ": " + $(if (git grep -l $campo) { "sì" } else { "no" }) }
      "Frontend, ramo " + (git branch --show-current) + "; " + ($campi -join "; ")
    }
    Pop-Location
  }
}
```

- **Deve uscire:** `Frontend, ramo develop; dt_files: sì; dm_files: sì; doc_files: sì` (o `no`: il pulsante non c'è ancora).

### 2.5 Cambiare ramo

**Blocco 1: tornare su `develop`** (i file non salvati li mette da parte con `git stash`, non si perdono)

```powershell
if ($true) {
  $da = git branch --show-current
  if (git status --short --untracked-files=no) { git stash push --quiet -m "prima di develop, da $da"; "messi da parte i file cambiati su $da (git stash list)" }
  git fetch --quiet origin develop; git checkout --quiet develop
  if ($LASTEXITCODE -ne 0) { "FERMO: non riesco a passare su develop (foto a Claude). Sei ancora su " + (git branch --show-current) } else {
    git merge --quiet --ff-only origin/develop; "Sei nella v2, ramo " + (git branch --show-current)
  }
}
```

**Blocco 2: andare su `feature/dt`** (prima salva: 2.2 Blocco 1)

```powershell
$sporchi = git status --short --untracked-files=no
if ($sporchi) { "FERMO: file cambiati e non salvati (prima 2.2 Blocco 1). Niente cambiato:"; $sporchi } else {
  git fetch --quiet origin
  if (git rev-parse --quiet --verify refs/remotes/origin/feature/dt) { git checkout --quiet feature/dt; git merge --quiet --ff-only origin/feature/dt }
  elseif (git rev-parse --quiet --verify refs/heads/feature/dt) { git checkout --quiet feature/dt }
  else { git checkout --quiet develop; git merge --quiet --ff-only origin/develop; git checkout --quiet -b feature/dt; git push --quiet -u origin feature/dt }
  "Sei nella v2, ramo " + (git branch --show-current)
}
```

- **Deve uscire:** `Sei nella v2, ramo …` con il ramo giusto.

### 2.6 La generazione, sul ramo `feature/cycle-generation`

Sempre dalla cartella della v2, dopo 2.1 e 2.2. Per tornare ai DT: 2.5 Blocco 2.

**Blocco 1: andare sul ramo e aggiornare** (la prima volta crea il ramo, partendo da `feature/dt`, e scarica le librerie)

```powershell
if ($true) {
  $ramo = "feature/cycle-generation"; $tmp = Join-Path $env:TEMP "cv2-generazione"; $g = "$tmp\generazione"
  $gen = Join-Path (Split-Path -Parent (Get-Location).ProviderPath) "app_cycle_generation"
  $sporchi = git status --short --untracked-files=no
  if (-not (Test-Path "src\cycle_validation\pipeline.py")) { "FERMO: non sei nella cartella della v2. Niente cambiato." }
  elseif ($sporchi) { "FERMO: file cambiati e non salvati (prima 2.2 Blocco 1). Niente cambiato:"; $sporchi }
  elseif (-not (git rev-parse --quiet --verify refs/heads/feature/dt)) { "FERMO: manca il ramo feature/dt (2.5 Blocco 2). Niente cambiato." }
  elseif (-not (git grep -l "def page_pieces" feature/dt -- src)) { "FERMO: su feature/dt c'è ancora la v2 vecchia: prima 2.1 e 2.2. Niente cambiato." } else {
    Remove-Item -Recurse -Force $tmp -ErrorAction SilentlyContinue
    git clone --quiet --depth 1 https://DavideZanni@github.com/DavideZanni/cycle-validation-v2.git $tmp
    git fetch --quiet origin
    if ((git rev-parse --quiet --verify "refs/heads/$ramo") -or (git rev-parse --quiet --verify "refs/remotes/origin/$ramo")) { git checkout --quiet $ramo } else { git checkout --quiet -b $ramo feature/dt }
    git merge --quiet --no-edit feature/dt; $unito = $LASTEXITCODE -eq 0
    if (-not (Test-Path "$g\pyproject.toml") -or -not $unito -or (git branch --show-current) -ne $ramo) { "FERMO: download o cambio di ramo non riuscito (foto a Claude). Sei su " + (git branch --show-current) } else {
      foreach ($d in "src", "tests") { robocopy "$g\$d" "$gen\$d" /MIR /XD __pycache__ /NFL /NDL /NJH /NJS /NP | Out-Null }
      robocopy $g $gen /E /XF CLAUDE.md /NFL /NDL /NJH /NJS /NP | Out-Null; robocopy "$tmp\validazione\sdk_finto" "$gen\sdk_finto" /E /NFL /NDL /NJH /NJS /NP | Out-Null
      foreach ($f in "pyproject.toml", "uv.lock", "README.md") { (Get-Content -Raw "$gen\$f").Replace("../validazione/sdk_finto", "sdk_finto").Replace("../validazione", "../app_cycle_validation_v2") | Set-Content -NoNewline "$gen\$f" }
      "Sei sul ramo " + (git branch --show-current); Push-Location $gen; uv run pytest; Pop-Location
    }
    Remove-Item -Recurse -Force $tmp -ErrorAction SilentlyContinue
  }
}
```

- **Deve uscire:** `Sei sul ramo feature/cycle-generation`, poi `... passed`, nessun `failed`.

**Blocco 2: salvare** (rifà i test, poi commit e push, solo sul ramo della generazione)

```powershell
if ($true) {
  $ramo = "feature/cycle-generation"
  if ((git branch --show-current) -ne $ramo) { "FERMO: sei su '" + (git branch --show-current) + "', non su $ramo (2.6 Blocco 1). Niente salvato." } else {
    Push-Location ../app_cycle_generation; uv run pytest; $buoni = $LASTEXITCODE -eq 0; Pop-Location
    if ($buoni) { git add ../app_cycle_generation; git commit --quiet -m "Generazione: ciclo in Excel da una RDR" }
    $fuori = git diff --name-only feature/dt...HEAD | Where-Object { $_ -and $_ -notmatch '^app_cycle_generation/((src|tests|config|docs|esempi|sdk_finto)/.+|pyproject\.toml|uv\.lock|README\.md|\.gitignore|\.gitattributes)$' }
    if (-not $buoni) { "FERMO: ci sono test che non passano (foto a Claude). Niente salvato." }
    elseif ($fuori) { "FERMO: ci sono file fuori dalla generazione. Niente push:"; $fuori } else { git push --quiet -u origin $ramo; git log --oneline -1; git status -sb | Select-Object -First 1 }
  }
}
```

- **Deve uscire:** `## feature/cycle-generation...origin/feature/cycle-generation` senza `[ahead ...]`. `nothing to commit` va bene.

**Blocco 3: la prova, da una RDR all'Excel.** Solo Invio: la RDR inventata di `esempi`. Per un'altra RDR, il percorso del PDF
(Ctrl+Shift+C sul file). Accanto al PDF possono esserci due cartelle, facoltative: `documenti` (i PDF di data module, RN e RI
citati) e `tabelle` (gli Excel di correlazione di FPI e attacco acido).

```powershell
if ($true) {
  [Console]::OutputEncoding = [Text.Encoding]::UTF8; $env:PYTHONIOENCODING = "utf-8"
  $gen = Join-Path (Split-Path -Parent (Get-Location).ProviderPath) "app_cycle_generation"
  $rdr = (Read-Host "PDF della RDR (Ctrl+V, Invio; solo Invio = esempio)").Trim().Trim('"')
  if (-not $rdr) { $rdr = Join-Path $gen "esempi" "rdr.pdf" }
  if (-not (Test-Path -LiteralPath (Join-Path $gen "pyproject.toml"))) { "FERMO: la generazione non c'è. Prima 2.6 Blocco 1." }
  elseif (-not (Test-Path -LiteralPath $rdr -PathType Leaf)) { "FERMO: file non trovato, ricopia il percorso." } else {
    $qui = Split-Path -Parent $rdr; $altri = @()
    foreach ($f in Get-ChildItem -LiteralPath (Join-Path $qui "documenti") -File -Filter *.pdf -ErrorAction SilentlyContinue) { $altri += "--documento", $f.FullName }
    foreach ($f in Get-ChildItem -LiteralPath (Join-Path $qui "tabelle") -File -Filter *.xlsx -ErrorAction SilentlyContinue) { $altri += "--tabella", $f.FullName }
    $excel = Join-Path $gen "runs" ("bozza-" + (Get-Date -Format "yyyyMMdd-HHmmss") + ".xlsx")
    Push-Location $gen; uv run cycle-generation bozza $rdr @altri --uscita $excel; Pop-Location
    if (Test-Path -LiteralPath $excel) { Invoke-Item -LiteralPath $excel }
  }
}
```

- **Deve uscire:** `Operazioni: …`, `Da completare: …`, `Scritto …`, e si apre l'Excel. Gli Excel stanno in
  `app_cycle_generation\runs`, fuori da git: ogni prova ne fa uno nuovo, quelli vecchi non si toccano.

---

## 3. Se qualcosa non va

| Cosa vedi | Cosa fare |
|---|---|
| `conoscenza non letta`, `Token has expired`, `SSO session` | 2.0, poi rilancia; se resta, foto a Claude |
| errore sui certificati | chiudi e riapri VS Code; se resta, foto a Claude |
| `FERMO: ...`, `failed`, push rifiutato, `Repository not found` | foto a Claude; mai `--force` |
| la v2 in QA non parte | foto a Claude: dà il blocco per tornare indietro (`git revert` su `develop`) |
| targhe Warning, `Server refuses SSL` nel log | Redshift in pausa: chiedi al collega |
| `Failed to publish CloudWatch metric` nel log | niente, non ferma nulla |

**Mai foto di:** `runs\mutazioni\errori.yaml`, `data\errori-nascosti.yaml`, `data\nascosti\`,
`data\pc.env`, `report.md`, `prestazioni.md` interi, `transcripts`,
`runs\manuali-da-ingestionare.txt`, pagine AWS con bucket o account. Nei messaggi a Claude niente
codici veri.
