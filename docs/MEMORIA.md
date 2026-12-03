# Memoria del progetto

I fatti da sapere prima di lavorare con l'utente: dove siamo, PC aziendale, servizi, regole,
problemi già visti, decisioni prese. Claude la legge prima di ogni lavoro e la aggiorna quando
impara qualcosa di nuovo. È corta di proposito: il diario completo (prove, foto, ragionamenti
giorno per giorno) sta nella cronologia di git di questo file.

Come funziona il programma: `DOCUMENTAZIONE.md`. Cosa fare sul PC: `COPILOT.md`. Migliorie:
`MIGLIORIE.md`. Confronto con la v1: `V1_CONTRO_V2.md`.

---

## 1. Dove siamo (1-12-2026)

**L'utente presenta la v2 verso metà dicembre.** Messaggio per la presentazione: nella v1 «OK»
vuol dire «non ho visto contraddizioni»; nella v2 vuol dire «ho controllato e la frase citata
l'ha ritrovata il programma nel manuale». Dove il manuale non dice niente, la v2 lo dice invece
di scrivere OK.

| | MOS | DR | EJ200 |
|---|---|---|---|
| Provata su | 14 stampe note + i cicli veri del grande + copie cieche | negli stessi insiemi | 3 stampe finte con `prova-ej200`; dal frontend in locale (MG88): 5 validazioni riuscite il 1-12 |
| Errori trovati | 43 su 45 stabili (piccolo), 31 su 31 (grande) | inclusi | copie cieche 6 su 7, 0 sfuggite; nessun elenco degli errori (MG90 scartata) |
| Falsi errori | 0 | 0 | 0 (su poche operazioni) |
| Costo, tempo a ciclo | 0,007-0,013 $, 14 s (MG105, 2-12) | uguale | 0,012 $, 16-22 s (prima di MG105) |
| Conoscenza | di prova: mancano M4, M5, M6 e la classe dell'acido (grande ingestion) | come MOS | campione QA di 47 documenti; alcune fonti non sono su S3 |
| Giudizio | funziona ed è misurata | funziona ed è misurata (meno confronti con la v1) | funziona, misurata solo con le copie cieche e «solo italiano» (MG93) |

**La base di oggi:** MG102 (verde con «Da guardare a mano: …» quando mancano solo dettagli
d'officina o un numero che il manuale non scrive), MG99, MG100, MG95, MG103 (limite contro la
riga citata, «sino (a)» è un massimo), MG105 (12 sessioni del modello insieme: −18% di tempo; il ciclo dura quanto la sessione più lenta, `eval tempi`). Il codice è stato pulito il 1-12 (MG104): via SDK,
esperimenti finiti e impostazioni delle prove (ora codice fisso; le chiavi vecchie si ignorano
con un avviso nel log); comandi in `src/cycle_validation/cli/`; un blocco Aggiornare vecchio dà
`FERMO`.

**Misure del 1-12:** MG93 «solo italiano» (come EJ200): 22 su 45 e 15 su 31 stabili, 0 falsi
errori; restano falsi OK sulle 060 («superiore a 4X» contro «not to exceed 4X») e sulle 010 con
tre numeri cambiati nell'italiano (MG57). Classifica dei manuali (MG61, 31 cicli): M1 serve per
21 errori (3 task nel testo ma non come titolo: correzione dell'indice, MG73); M3 senza il
capitolo di 1 task; M4, M5, M6 mancano e i PDF non sono sul PC. Elenco con i codici veri solo
sul PC (`runs/manuali-da-ingestionare.txt`).

**Deciso dall'utente:**
- non si chiede niente al collega del frontend né a chi ha dato le stampe EJ200: si lavora solo
  sui nostri file (30-11);
- ogni miglioria si confronta anche sul tempo per ciclo: non più del 10% sopra la base, se non
  trova errori in più (30-11);
- la grande ingestion per ultima; poi QA (30-11);
- EJ200 dal frontend in locale sì, per mostrare gli esempi che gli hanno dato (1-12, MG88).

**Da fare, in ordine** (COPILOT «Adesso»; dettagli in MIGLIORIE.md):

1. ✅ Aggiornare dopo la pulizia (MG104) e MG88, Salvare (push riuscito, 1-12 16:06), righe EJ200
   in `launch.json`; ✅ EJ200 dal frontend risponde (1-12 sera: 5 EJ200 e 2 civili, tutte `200 OK`);
2. ✅ macchine attive dal PC (MG60, 3-12; «CV v2» parte con `MACHINES_SOURCE=file`); ✅ nessun testo EJ200
   rimasto sul PC (3-12); tempi come il 2-12 (COPILOT 1, passo 1); prove dal frontend in locale, MOS, DR ed EJ200 (COPILOT sezione 4; EJ200 già acceso in
   `launch.json`; si vedono anche MG99 e MG102);
3. sistemare i cancelli e andare in QA: pull request verso `develop`, prova dal frontend QA
   (targhe vere), poi EJ200 in QA. La grande ingestion (MG73) per ultima: i cancelli di
   `V1_CONTRO_V2.md` con la grande ingestion vanno rivisti se si va in QA prima;
4. produzione quando i cancelli di `V1_CONTRO_V2.md` sono ✅.

**Quando c'è tempo:** guida agli unit test chiesta in azienda (per data scientist: Python,
backend del chatbot, forse frontend; Markdown o Word?).
**Ingestion e indice (dal 1-12):** Claude ricopia il codice di knowledge-index dalle catture,
fedele riga per riga, nel repository privato `Knowledge-ingestion-index` (il permesso del
responsabile lo chiede l'utente). I passi per il PC sono in `docs/COPILOT.md` di quel
repository, non qui. I valori veri diventano `VALORE_SUL_PC`; il
confronto sul PC mostra solo numeri di riga. La parte dell'indice parte dal repository personale
`knowledge-index`, che l'utente cancella quando la copia è completa. Poi pulizia e migliorie
come per la v2.
Fatte dall'utente il 1-12: la guida allo studio di ingestion e indice (resta sul PC, con i valori
veri) e la pulizia del codice di ingestion e indice con Copilot (prompt tolto da COPILOT).

---

## 2. Come lavoriamo

Le regole sono in `CLAUDE.md`. In più:

- **Repository aziendale:** la v2 in `app_cycle_validation_v2/` sul ramo
  `feature/cycle-validation-v2`; la v1 (`app_cycle_validation/`) non si tocca. Commit e push
  solo dell'utente (Salvare, COPILOT 2.2), mai `--force`.
- **Una correzione arriva sul PC:** Claude su `main` → Aggiornare (COPILOT 2.1) → prova → Salvare.
- **Blocchi di `COPILOT.md`:** un blocco che può fare danni ha un controllo che scrive `FERMO`;
  niente `Read-Host` (incollato, prende una riga vuota); i codici veri non si scrivono nei
  blocchi, i comandi li leggono dai file sul PC. Claude non ha PowerShell: rilegge i blocchi a
  occhio; `test_copilot_blocks.py` controlla quello che può.

---

## 3. Il PC aziendale e Copilot

- Windows 11, VS Code, **PowerShell 7**, `uv`, Python 3.14 (Aggiornare scrive `.python-version`
  con `3.14`; niente `$env:UV_PYTHON`, MG69). Il terminale deve finire con
  `app_cycle_validation_v2>`.
- AWS con SSO, `eu-south-1`; se il token scade: `aws sso login`. Proxy Zscaler: la riga per i
  certificati è in COPILOT 0.4.
- **Incollando un blocco le righe partono una alla volta:** in un `if` su più righe,
  `} elseif` e `} else {` sulla stessa riga della `}`; meglio blocchi corti.
- L'antivirus a volte dà `PermissionError [WinError 5]`: il codice riprova; un test può fallire
  una volta.
- Claude non ha PowerShell: rilegge i blocchi a occhio.
- **Copilot:** sempre in **Ask**. Nelle foto è spesso su **Agent con «Allow all»**: ricordarlo
  all'utente ogni volta. Non legge `data/` (esclusione dell'organizzazione: non si aggira).
  Allega da solo il file aperto: un file con password va tolto dalla chat. Le domande vanno
  scritte chiare («rispondi solo leggendo il codice, senza modificare niente», poi la domanda).
  Eccezioni, solo nel progetto dell'ingestion e con «Allow all» spento: una riga in
  `stato.yaml` (D-140) e la pulizia del codice di ingestion e indice (1-12, su un ramo suo,
  senza push). Poi di nuovo Ask.
- Sul PC: stampe civili in `ProgettoDocumenti` (corpus), stampe EJ200 in `C:\stampe-ej200` (fuori
  da git), fotografie in `eval/casi/aziendali/conoscenza/foto-*`, bucket in `data/bucket.txt`.

---

## 4. I servizi

- **Bedrock** `eu-south-1`: Haiku con il profilo `eu.` (in `data/settings.yaml`); ci sono anche
  Sonnet e Opus. Il costo nel report è una stima dai token.
- **S3**, sotto `Manufacturing AI/`: `raw/` gli originali (**mai toccarli**);
  `ingestion-v2-test-qa/` il campione QA da cui parte l'ingestion di prova;
  `ingestion-v2-test-qa-output/knowledge/civil/` ed `.../ej200/` la conoscenza di prova della v2;
  `retrieval_output/` la conoscenza della v1; `cv3/knowledge/` vuota (percorso predefinito nel
  codice).
- **Redshift** (macchine attive): la v1 legge in `verify_active_TM` con `redshift_connector`
  (porta 5439), colonne `work_center_cd` e `work_center_usage_cd = 'TO'`; host, utente e password
  dal secret `SECRET_NAME`, il database scritto nel codice della v1. **Dal PC la v2 non lo
  raggiunge** (Data API: `AccessDeniedException`; diretta col secret: `OperationalError`): in
  locale `MACHINES_SOURCE=nessuna`, in servizio `diretta` come la v1. Però **DBeaver sul PC sì**
  (2-12: accesso «native», utente e password; l'host di DBeaver risponde dal PC sulla 5439; la
  query delle macchine attive dà più di 400 targhe in 0,1 s). Idea (MG60): sul PC la v2 usa
  l'host di DBeaver (`REDSHIFT_HOST`, `macchine --host`) con le credenziali del secret della v1.
  2-12 sera: `InterfaceError, Server refuses SSL` (per questo `macchine --senza-ssl` e
  `REDSHIFT_SSL=no`, solo con l'host dato: mai verso quello del secret). **3-12 mattina, con
  SSL: l'utente del secret entra** dall'host di DBeaver; la query dà `42P01` (tabella non
  trovata) nel database della v1. DBeaver: driver «AWS / Redshift», utente **personale**
  (prefisso `IAM:`), diverso da quello del secret, e un suo database: si prova quello
  (`macchine --database`, letto dalla configurazione di DBeaver, mai stampato). Ultima strada:
  `macchine --utente-mio` (utente e password chiesti nascosti, solo in memoria) e la CV v2 in
  locale con `MACHINES_SOURCE=file`: niente password in `launch.json`.
  3-12, 10:00: il database di DBeaver è **uguale** a quello della v1, e la query dà ancora
  `42P01`: il problema è il nome della tabella (quello trovato nel codice della v1 lì non c'è).
  Si prova il nome della query di DBeaver (`macchine --tabella`, chiesto nascosto, mai
  stampato). **3-12, 10:15: riuscito**: utente del secret, host e database di DBeaver, tabella
  della query di DBeaver (diversa da quella trovata nel codice della v1): 3269 macchine in
  `data/macchine_attive.json`. La tabella sta in `data/pc.env` (`REDSHIFT_TABLE`, mai in git);
  la «CV v2» usa `MACHINES_SOURCE=file` (3-12 10:44: parte, log con data e ora). Rileggere: COPILOT 2.3.
  3-12: `macchine --volte 5` dal PC: collegamento 0,2-0,7 s (media 0,3), lettura 0,2 s; nel
  servizio si legge una volta ogni 15 minuti, quindi sul tempo di un ciclo non pesa. Trovato e corretto: con Redshift che non risponde
  ogni operazione del ciclo riprovava il collegamento (fino a 20 s ciascuna, sotto lo stesso lock);
  ora dopo un errore si riprova dopo 60 s. Nel log i tempi di ogni lettura e di ogni validazione. Da capire per la QA: quale tabella usa davvero la v1.
  Un altro progetto aziendale legge Redshift come la v2 in servizio (`redshift_connector`,
  credenziali dal suo secret, host con un nome aziendale come quello di DBeaver). Le credenziali
  di altri progetti non si usano mai.
- **Ingestion** (progetto knowledge-index, sul PC; non in questo repository): si lancia da
  SageMaker (non ancora su ECS). Il tipo del documento lo decide la cartella (RDR, RN, EF; EF
  nell'ingestion si chiama RI); il codice lo legge dal contenuto. Nessun tetto nel codice: il
  «20 per tipo» del campione QA è una decisione in `stato.yaml` (D-129/D-131, superata per gli
  RDR da D-140). Se i documenti scendono più del 10% la pubblicazione si ferma (`drop_blocked`).
  Prima di pubblicare la conoscenza la controlla l'utente a mano.

---

## 5. Il frontend e la v1

- **Il frontend** è nel repository di un collega: `CycleValidationPage.tsx` (domande),
  `CycleValidationResultDisplay.tsx` (risultati). In locale vite sulla porta 3000 manda `/login`
  alla 8000 e `/cycle_validation/` alla 8003: per provare la v2 basta avviarla sulla 8003 al
  posto della v1 (voce **«CV v2»**, DOCUMENTAZIONE 13.7).
- **Il percorso:** civile o EJ200 → «è un DR?» → serial e condition → PDF. **Confirm resta spento
  con serial o condition vuoti**: per toglierlo servirebbe il collega, che non si chiede (30-11):
  un DR senza serial non si manda dal frontend (limite noto). La v2 accetta già i campi vuoti.
- **Il pulsante militare** compare a chi è in `cv_ej200` o `all` di `permissions.json` su S3 (da
  `/login/permissions`). Il frontend manda solo l'header `sso` e il cookie con il token; i
  permessi li controlla il middleware della libreria `chatbot_ai_sdk` 0.4.0rc2 `[auth]` (la 0.3.0
  non ha `ServiceAccessMiddleware`).
- **Bollini** (guarda solo l'inizio del testo): vuoto o `N/A` grigio, `error…` rosso,
  `warning…` giallo, `no error…` verde, il resto (anche `N/A - motivo`) azzurro «Info».
  Intestazione «Completed with Errors» con ERRATO o `_pipeline_errors`, altrimenti «Validation
  Passed» anche con Warning. Il CSV lo fa il browser.
- **Tempi massimi:** frontend 660 s per l'upload, gunicorn della v1 600 s: la v2 deve stare
  sotto i 10 minuti (480 s per le sessioni).
- **La v1 non è un riferimento:** dà errori falsi e giudizi diversi per casi uguali; legge solo
  l'inglese; si ferma sui DR senza serial; se non trova il DR Case salta il controllo DR.
- **Pubblicazione della v1:** `buildspec.yml` nella radice del repository aziendale fa `cd
  app_cycle_validation` e `docker build`; quale ramo fa partire la build lo decide CodeBuild
  (develop = QA, main = produzione). La configurazione arriva dal secret «di ambiente»
  (`load_secrets`), con lo stesso nome nei due ambienti. Il comando `qa` sposta il buildspec
  sulla v2 (anche la copia del certificato, che sta prima del `cd`).
- **Da verificare in QA:** che il ruolo del servizio usi Bedrock con il modello delle
  impostazioni e legga la conoscenza v2 su S3; le targhe vere da Redshift; con MG105 fino a 72
  richieste insieme a Bedrock (6 validazioni × 12 sessioni): se escono `ERRORE_TECNICO` per
  troppe richieste, si abbassa `API_MAX_WORKERS`.
- **Impostazioni del PC:** `data/settings.yaml` vale in locale e, copiato da `qa`, in QA. Una
  chiave scritta lì vince sul codice (per questo `concurrency` lì non c'è, 2-12).

---

## 6. EJ200

- **Regola aziendale:** documenti e output EJ200 restano su AWS EU; nessuna copia della
  conoscenza EJ200 sul PC. Copilot non legge niente di EJ200.
- **Sul PC** (autorizzazioni in `CLAUDE.md`): `prova-ej200` (cartella temporanea cancellata alla
  fine; a schermo e nel riepilogo solo esiti, conteggi e numeri di operazione) e, dal 1-12, il
  frontend in locale con MG88 (`launch.json` di «CV v2»: `EJ200_VALIDATION_ENABLED` `true` e
  `EJ200_KNOWLEDGE_POINTER`). A Claude solo l'intestazione dei risultati, mai le operazioni.
- **Le stampe EJ200 delle prove sono cicli finti** con errori messi apposta: si usano come le
  civili (impronte, metriche), ma i codici veri non si scrivono mai (neanche i nomi dei file).
- **Le 3 stampe:** fbd143b3 (13 operazioni, 1 RDR: la issue citata c'è, ce n'è una più
  recente → VERSIONE_DIVERSA), 6e57f7ae (10 operazioni, RDR trovata, EF assente), 48474272 (26
  operazioni, 3 fonti assenti: EF e RN «simili» con un carattere diverso, «EJ-Z999» forse una
  lettura sbagliata). Solo italiano.
- **Cosa si è capito:** passa da MOS e DR la lettura della stampa, il motore, le regole prudenti
  (0 falsi errori), costo e tempo. Non passa da sola la capacità di trovare errori: senza
  inglese restano solo il confronto con il manuale e il modello riceve la pubblicazione intera.
  Le copie cieche (6 su 7) dicono che va bene, ma su poche copie; forse perché le descrizioni
  EJ200 copiano il manuale quasi parola per parola.
- **SP.ORIG. EJ200:** 0 su 11 nel testo delle RDR: stanno in un altro documento (MG89).
  Le descrizioni non controllabili sono soprattutto operazioni di processo (lavaggio,
  penetranti, marcatura) che l'RDR rimanda alle schede: giusto.

---

## 7. Regole sui dati (dettagli di quelle in `CLAUDE.md`)

- **File da non guardare mai:** `runs/mutazioni/errori.yaml`, `data/errori-nascosti.yaml`, le
  stampe in `data/nascosti/`, i `report.md`, i `prestazioni.md` interi, i `transcripts`,
  `runs/manuali-da-ingestionare.txt` (di quello si fotografa solo lo schermo).
- **Nelle foto** possono comparire bucket, matricola, nomi, profilo AWS, nome del secret,
  indirizzi del repository aziendale: non si ripetono mai.
- **Nel diff** niente numeri di 6 o più cifre, anche date scritte attaccate.
- **`GUIDA_STUDIO.pdf`** (e l'artifact) si rifà solo alla fine o quando l'utente la chiede.
  Ultima guida: 30-11 con MG97; mancano MG95, MG99-MG104, MG88 e i messaggi con lo spazio al
  posto dell'a capo.

---

## 8. Problemi già visti

| Cosa si vede | Perché | Cosa fare |
|---|---|---|
| `Token has expired`, `costo 0.00 $`, «il modello non ha risposto» | accesso AWS scaduto | `aws sso login`, poi rilanciare; CV v2 va riavviata |
| `ATTENZIONE: prova non valida` | come sopra | la prova non conta: rifarla |
| Nel terminale del frontend `[vite] http proxy error … ECONNREFUSED` su `/prc`, `/mrb`, `/me`… | il frontend chiede le chat anche ad altri progetti, spenti in locale | niente |
| Dal frontend locale ogni POST 403 `Origine non ammessa.` | `FRONTEND_URL` diverso da `http://localhost:3000` | `FRONTEND_URL` nella voce CV v2 |
| Avvio in locale: `ResourceNotFoundException` sul secret | `CV_ENV_SECRET` diverso da quello della v1 | lo stesso nome di `load_secrets` della v1 |
| `ensure-opensearch-tunnels.ps1 … non esiste` | il task «Centralizer prerequisites» | voce «CV v2» senza il task |
| Avviando «CV» partono v1 e v2 sulla 8003 | v2 dentro la voce della v1 | voce composta a parte «CV v2» |
| `libreria pronta: False` | presa la 0.3.0 di `chatbot_ai_sdk` | la 0.4.0rc2 `[auth]` come nei requirements della v1 |
| `http://127.0.0.1:8003/` risponde 401 `Login richiesto.` | giusto | si prova da `http://localhost:3000` |
| Targhe N/A `CONTROLLO_SPENTO`, stato `parziale` | dal PC Redshift non si raggiunge | niente: in QA si leggono |
| Tanti `FONTE_ASSENTE` | manuali non ingestionati | niente; grande ingestion |
| La stessa descrizione a volte ERRATO, a volte CORRETTO | il modello non risponde sempre uguale | c'è la conferma; prima di «correggere» rifare 3 volte |
| `failed` per un file mancante dopo Aggiornare | il blocco non copiava una cartella | `test_copilot_blocks.py` lo controlla; correggere il blocco |
| Test con `WinError 1314` | collegamenti simbolici su Windows | nei test solo copie, mai `symlink_to` |
| `git status` con `?? ../src/` | Aggiornare lanciato dalla cartella sbagliata | il blocco ora scrive `FERMO` |
| Log della v2 all'avvio: `Impostazioni tolte, ignorate: …` | chiavi vecchie in `data/settings.yaml` | niente (si possono togliere a mano dal file) |
| Salvare: `FERMO: nell'ultimo commit ci sono file fuori…` con `.python-version` | il controllo del push non ammetteva il file che il blocco 1 mette in git | corretto il 1-12 (test in `test_copilot_blocks.py`): rilanciare solo il blocco 2 |
| `error: Failed to spawn: pytest` (`program not found`) | `uv run` lanciato fuori da `app_cycle_validation_v2` | `cd` nella cartella (COPILOT 0.2) e rilanciare il blocco |
| Un blocco va avanti senza il file | righe incollate una alla volta | il comando dentro `if (…) { … }` sulla stessa riga |
| Un blocco Python si ferma su un modulo standard | un file omonimo nella cartella TEMP | cartella propria e `python -I` |
| `Read-Host` in un blocco incollato prende una riga vuota | il terminale legge la riga dopo | niente `Read-Host` |
| `ej200-manuali` fermo minuti | ricerca su tutto il bucket | `--cerca` obbligatorio |
| Tante chat con i nomi delle operazioni nel pannello di Claude in VS Code | la vecchia sessione SDK salvava le chat | non succede più: la v2 chiama Bedrock direttamente (MG104) |
| Dal frontend EJ200 `upload … 501 Not Implemented` | `EJ200_VALIDATION_ENABLED` `false` in `launch.json` | in `launch.json`, voce «CV v2», dentro `"env"`: `"EJ200_VALIDATION_ENABLED": "true"` e `"EJ200_KNOWLEDGE_POINTER": "Manufacturing AI/ingestion-v2-test-qa-output/knowledge/ej200/current.json"`; poi riavviare (MG88) |
| Copilot rifiuta un file o un comando | esclusione su `data/` | lo lancia l'utente |
| Il bucket in una foto | `data/bucket.txt` aperto | non ripeterlo; chiudere il file |

---

## 9. Decisioni prese

**Regole del programma decise con l'utente** (come funzionano: `DOCUMENTAZIONE.md` 6-7):

- DR: `Accept as is` e `Reject` = ERRATO e ciclo fermo (come la v1); serial e condition
  facoltativi, il serial dalla stampa.
- Processo speciale senza scheda: avviso «Scheda mancante», mai ERRATO.
- «Almeno 4» contro «più di 4»: non è un errore.
- Per i criteri d'ispezione vale il manuale del motore, non le definizioni generali dell'SPM.
- Un guasto o un dato che manca dà WARNING, mai ERRATO.

**Scelte sul progetto:**

- Si lavora su `main`; un codice vero in un vecchio messaggio di commit resta (niente
  riscrittura della storia).
- Niente OpenSearch. Niente altri manuali per le prove: la conoscenza del servizio viene dalla
  grande ingestion di tutti i documenti civili (con le schede LEAP di M5). La v2 legge S3 e non
  scrive niente nella conoscenza.
- Le migliorie si scelgono dagli errori **mai visti** (copie cieche, gruppo nascosto), non dagli
  errori noti. Solo codice: prova senza modello; regola finale: `eval rigioca`; campagna solo
  se cambiano modello o prompt.
- Configurazione della produzione: chiamata diretta a Bedrock con cache, lingue insieme, MG102,
  regole finali `fonte_assente_una_volta`, `parola_limite_contro_citazione`,
  `limite_contro_citazione`. Esperimenti civili chiusi.
- QA: prima le prove in locale dal frontend, poi la pull request verso `develop` quando lo dice
  l'utente; EJ200 in QA solo dopo che il civile funziona lì.
- Il secret «di ambiente» della v1 si passa con `CV_ENV_SECRET` (in locale da `launch.json`, in
  servizio dal Dockerfile scritto da `qa`).
- Struttura come gli altri servizi aziendali (2-12, chiesto dall'utente): `app_backend.py` con le
  rotte e `requirements.txt` accanto al Dockerfile, in `api_utils/` solo i file degli altri servizi (`utils.py`, `logger.py`,
  `cloudwatch_metrics.py`, `ec2_to_s3.py`; 3-12, chiesto dall'utente), il resto del servizio in `api/`; ogni
  rotta dichiara la risposta; dipendenze `==`, Docker con `--require-hashes` e `pip check`.
  `launch.json` di «CV v2»: `app_backend:app`.
- Worker di Gunicorn dal pacchetto `uvicorn-worker` (2-12, chiesto dall'utente: `uvicorn.workers`
  dentro uvicorn è segnato come superato). Se in QA dà problemi si torna a quello della v1:
  `uvicorn.workers.UvicornWorker` in `deploy.py` (CMD) e nel Dockerfile, togliere
  `uvicorn-worker` dalla extra `server`, `uv lock`, rifare `requirements.txt`, i test.
- Harness² così com'è non si usa; l'idea è MG94.

---

## 10. Da correggere nell'indice (knowledge-index)

Si fa insieme alla grande ingestion (MG73, che ora comprende la vecchia MG74).

- **Titoli dei task:** l'indice registra come task solo il codice completo; i titoli
  `72-00-01 REPAIR 001` e `CIR 72-00-01, REPAIR 001` no. La v2 li trova nel testo, ma l'indice
  potrebbe registrarli con la regola di `kb/task_text.py`. Classifica del 1-12: 3 task di M1
  (il manuale di 21 errori noti) sono in questo caso.
- **Targa `90`:** come funzione ha una frase della tabella con le lettere accentate rovinate e
  compare in tre righe (pagine 14, 17, 18 del TM). Correggere: scartare le righe con una frase,
  leggere con la codifica giusta (niente `Ã`, `â€`, `�`), unire le funzioni con `; `. Se non c'è
  tempo: `uncertainty.json` con `{"format": 1, "machine_tags": {"90": ["da_record_parziale"]}}`.
- **Voci RDR «OTHER»** e nomi dei manuali (`aliases.json`): con la grande ingestion (MG73).

---

## 11. Le stampe PVRM320 viste

- MOS e DR: stesso modulo, testata a ogni pagina, tabella ad asterischi, manuale nel piè di
  pagina; task scritti `TASK 70-xx-xx-xxx-xxx`; i DR non citano task (vengono dalla
  recommendation).
- Un'operazione può continuare alla pagina dopo il banner `*** C O N T I N U A ***`.
- Una stampa DR scrive caso DR e serial («D.R. CASE #…», «APPLY ON S/N …»); le altre no; la
  condition mai.
- Stampe modificate a mano: le righe toccate stanno in fondo al PDF.
- EJ200: descrizioni solo in italiano maiuscolo, fonti RDR/RN/EF, schede `PG …`, codici
  `SP.ORIG.`, titoli «OPERAZIONE EVENTUALE» anche tra asterischi singoli.
- Le 14 stampe note (9 con errori, 5 giuste) e il loro testo: `CONFRONTO_V1_14_CICLI.md`. Gli
  errori noti, per impronta e operazione: `eval/errori-noti.yaml`.
