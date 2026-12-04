# Memoria del progetto

I fatti da sapere prima di lavorare con l'utente. Claude la legge prima di ogni lavoro e la
aggiorna quando impara qualcosa che serve ancora. È corta di proposito: la storia sta nella
cronologia di git di questo file.

Come funziona il programma: `DOCUMENTAZIONE.md`. Cosa fare sul PC: `COPILOT.md`. Migliorie:
`MIGLIORIE.md`. Confronto con la v1: `V1_CONTRO_V2.md`.

---

## 1. Dove siamo (3-12-2026)

**L'utente presenta la v2 verso metà dicembre.** Il messaggio: nella v1 «OK» vuol dire «non ho
visto contraddizioni»; nella v2 «ho controllato, e la frase citata l'ha ritrovata il programma
nel manuale». Dove il manuale non dice niente, la v2 lo dice invece di scrivere OK.

| | MOS e DR | EJ200 |
|---|---|---|
| Provata su | 14 stampe note, cicli veri del grande, copie cieche | 3 stampe finte (`prova-ej200`); dal frontend in locale (MG88) |
| Errori trovati | 43 su 45 stabili (piccolo), 31 su 31 (grande) | copie cieche 6 su 7, 0 sfuggite |
| Falsi errori | 0 | 0 (su poche operazioni) |
| Costo, tempo a ciclo | 0,007-0,013 $, 14 s (MG105) | 0,012 $, 16-22 s (prima di MG105) |
| Conoscenza | di prova: mancano M4, M5, M6 e la classe dell'acido | campione QA di 47 documenti; alcune fonti non sono su S3 |

**La base di oggi:** MG102, MG99, MG100, MG95, MG103, MG105 (12 sessioni insieme). Codice pulito
(MG104), servizio ordinato come gli altri servizi aziendali (2-12 e 3-12, sezione 9).

**Fatto il 3-12:** macchine attive lette dal PC (MG60): 3269, la «CV v2» parte con
`MACHINES_SOURCE=file`; nessun testo EJ200 rimasto sul PC (MG88); log del servizio con ora,
livello e modulo; tempi di Redshift misurati (sezione 4); tempi come il 2-12 (`eval tempi`,
2 prove): 28 su 28, 0 falsi, 13,6-14,7 s a ciclo, come la media delle 8 prove di MG105: niente
è cambiato. Il 99% del tempo resta l'attesa del modello.

**Deciso dall'utente:**
- non si chiede niente al collega del frontend né a chi ha dato le stampe EJ200 (30-11);
- ogni miglioria si confronta anche sul tempo per ciclo: non più del 10% sopra la base, se non
  trova errori in più (30-11);
- la grande ingestion per ultima, poi QA (30-11);
- EJ200 dal frontend in locale sì, per mostrare gli esempi (1-12).
- nel frontend testi corti: il perché in una frase (120 caratteri), la frase del manuale 80,
  la descrizione dell'operazione circa 150 (3-12, MG112).

**Da fare, in ordine** (COPILOT sezione 1):

1. prove dal frontend in locale: MOS, DR ed EJ200 (COPILOT sezione 4);
2. `qa`, Salvare, QA: pull request verso `develop`, prova dal frontend QA (targhe vere), poi
   EJ200 in QA. **Prima:** capire quale tabella delle macchine usa davvero la v1 (sezione 4);
3. grande ingestion (MG73), poi i cancelli di `V1_CONTRO_V2.md`; produzione quando sono ✅.

**Quando c'è tempo:** guida agli unit test chiesta in azienda (Markdown o Word: da chiedere).
**Ingestion e indice:** copia fedele del codice nel repository privato
`Knowledge-ingestion-index`; i passi per il PC sono nel suo `docs/COPILOT.md`. Ferma dal 2-12.

---

## 2. Come lavoriamo

Le regole sono in `CLAUDE.md`. In più:

- **Repository aziendale:** la v2 in `app_cycle_validation_v2/` sul ramo
  `feature/cycle-validation-v2`; la v1 (`app_cycle_validation/`) non si tocca. Commit e push
  solo dell'utente (Salvare, COPILOT 2.2), mai `--force`.
- **Una correzione arriva sul PC:** Claude su `main` → Aggiornare (COPILOT 2.1) → prova → Salvare.
- **Blocchi di `COPILOT.md`:** un blocco che può fare danni ha un controllo che scrive `FERMO`;
  niente `Read-Host`; i valori veri non si scrivono nei blocchi, i comandi li leggono dai file
  del PC. Claude non ha PowerShell: rilegge i blocchi a occhio; `test_copilot_blocks.py`
  controlla quello che può.
- **`COPILOT.md` corto** (deciso dall'utente il 4-12): solo i passi e i blocchi che servono;
  le parti fatte si tolgono. **Come cercare nei manuali** (quali manuali aprire su S3 o sul PC,
  cosa guardare in ciascuno): Claude lo scrive **in chat**, molto semplice, non in `COPILOT.md`.
- **Valori veri del PC** (nome della tabella, host, porta e database di DBeaver): in
  `data/pc.env`, fuori da git e da Copilot. Mai foto di quel file.

---

## 3. Il PC aziendale e Copilot

- Windows 11, VS Code, **PowerShell 7**, `uv`, Python 3.14 (Aggiornare scrive `.python-version`).
  Il terminale deve finire con `app_cycle_validation_v2>`, se no i blocchi scrivono `FERMO`.
- AWS con SSO, `eu-south-1`; se il token scade: `aws sso login`. Proxy Zscaler: la riga per i
  certificati è in COPILOT 0.4.
- **Incollando un blocco le righe partono una alla volta:** `} else {` sulla stessa riga della
  `}`; meglio blocchi corti.
- L'antivirus a volte dà `PermissionError [WinError 5]`: il codice riprova; un test può fallire
  una volta.
- **Copilot:** sempre in **Ask**; se nelle foto è su **Agent** («Allow all»), ricordarlo. Non
  legge `data/` (esclusione dell'organizzazione). Le domande: «rispondi solo leggendo il codice,
  senza modificare niente», poi la domanda.
- Sul PC: stampe civili in `ProgettoDocumenti`, stampe EJ200 in `C:\stampe-ej200` (fuori da git),
  fotografie della conoscenza in `eval/casi/aziendali/conoscenza/foto-*`, bucket in
  `data/bucket.txt`.

---

## 4. I servizi

- **Bedrock** `eu-south-1`: Haiku con il profilo `eu.` (in `data/settings.yaml`). Il costo nel
  report è una stima dai token. In QA con MG105 fino a 72 richieste insieme (6 validazioni × 12
  sessioni): con `ERRORE_TECNICO` per troppe richieste si abbassa `API_MAX_WORKERS`.
- **S3**, sotto `Manufacturing AI/`: `raw/` gli originali (**mai toccarli**);
  `ingestion-v2-test-qa/` il campione QA; `ingestion-v2-test-qa-output/knowledge/civil/` ed
  `.../ej200/` la conoscenza di prova della v2; `retrieval_output/` la conoscenza della v1.
- **Redshift** (macchine attive): la v1 legge con `redshift_connector` e le credenziali del
  secret `SECRET_NAME`; filtro `work_center_usage_cd = 'TO'`. In servizio la v2 fa lo stesso
  (`MACHINES_SOURCE=diretta`). **Dal PC** l'host del secret non si raggiunge: si usano host,
  porta e database di DBeaver con l'utente del secret, e la tabella della query di DBeaver
  (`macchine --host`, valori in `data/pc.env`); 3269 macchine nel file
  `data/macchine_attive.json` (COPILOT 2.3). Tempi dal PC: collegamento 0,3 s (0,2-0,7), lettura
  0,2 s; il servizio rilegge ogni 15 minuti, quindi su un ciclo non pesa. Dopo un errore si
  riprova dopo 60 s (prima ogni operazione riaspettava fino a 20 s). **Da capire prima della
  QA:** la tabella che funziona è diversa da quella che la v2 trova nel codice della v1, e in QA
  `qa` usa quella della v1. Le credenziali di altri progetti non si usano mai.
- **Ingestion** (knowledge-index, sul PC): si lancia da SageMaker. Il tipo del documento lo
  decide la cartella (RDR, RN, EF; EF nell'ingestion si chiama RI). Se i documenti scendono più
  del 10% la pubblicazione si ferma (`drop_blocked`). Prima di pubblicare, l'utente controlla a
  mano.

---

## 5. Il frontend e la v1

- **Il frontend** è nel repository di un collega. In locale vite (porta 3000) manda `/login` alla
  8000 e `/cycle_validation/` alla 8003: la v2 si prova avviandola sulla 8003 (voce **«CV v2»**,
  DOCUMENTAZIONE 13.7).
- **Il percorso:** civile o EJ200 → «è un DR?» → serial e condition → PDF. **Confirm resta spento
  con serial o condition vuoti** (limite noto: il collega non si chiede). La v2 accetta i campi
  vuoti e, dal 4-12 (MG132), `-` in tutti e due: vale «non indicato».
- **Il pulsante militare** compare a chi è in `cv_ej200` o `all` di `permissions.json` su S3. I
  permessi li controlla la libreria `chatbot_ai_sdk` 0.4.0rc2 `[auth]` (la 0.3.0 non basta).
- **Bollini** (guarda solo l'inizio del testo): vuoto o `N/A` grigio, `error…` rosso, `warning…`
  giallo, `no error…` verde, il resto azzurro «Info». «Completed with Errors» con ERRATO o
  `_pipeline_errors`, altrimenti «Validation Passed».
- **Le chat** (risposta di Copilot del 3-12): l'id lo crea il frontend (`crypto.randomUUID()`);
  la chat entra nella barra subito, il salvataggio parte appena nasce e dopo ogni messaggio senza
  aspettare; l'elenco è `GET /sessions/{username}` e il frontend legge `sessions`, tiene solo
  `useCase` `cv` o `cv_ej200` e toglie quelle di più di 30 giorni. Gli errori delle chat si
  vedono solo nella console del browser.
- **Le chat EJ200** (risposta di Copilot del 3-12, `api.ts` e `ChatContext.tsx`): elenco
  `GET /ej200/sessions` (legge `sessions`, oppure niente), apertura `GET /ej200/sessions/{id}`
  (legge `session`), salvataggio `POST /ej200/sessions` con `useCase` `cv_ej200` e `file_key`,
  cancellazione `DELETE /ej200/sessions/{id}` senza body; l'utente dal cookie, mai dal
  percorso. Una chat civile che diventa EJ200 si salva qui e poi si cancella la copia civile.
  La v2 rispondeva senza `sessions` e `session`: corretto con MG119.
- **Tempi massimi:** frontend 660 s per l'upload, Gunicorn 600 s: la v2 sta sotto i 10 minuti
  (480 s per le sessioni).
- **La v1 non è un riferimento:** dà errori falsi e giudizi diversi per casi uguali; legge solo
  l'inglese; si ferma sui DR senza serial.
- **Pubblicazione:** `buildspec.yml` nella radice del repository aziendale fa `docker build`
  nella cartella del servizio; il ramo decide l'ambiente (develop = QA, main = produzione). La
  configurazione arriva dal secret «di ambiente» (`CV_ENV_SECRET` nella v2). `qa` sposta il
  buildspec sulla v2; `qa --torna-alla-v1` lo rimette.
- **Impostazioni del PC:** `data/settings.yaml` vale in locale e, copiato da `qa`, in QA. Una
  chiave scritta lì vince sul codice.

---

## 6. EJ200

- **Regola aziendale:** documenti e output EJ200 restano su AWS EU; nessuna copia della
  conoscenza EJ200 sul PC. Copilot non legge niente di EJ200.
- **Sul PC** (autorizzazioni in `CLAUDE.md`): `prova-ej200` (cartella temporanea cancellata alla
  fine) e il frontend in locale con MG88. A Claude solo l'intestazione dei risultati.
- **Le stampe EJ200 delle prove sono cicli finti** con errori messi apposta: si usano come le
  civili, ma i codici veri non si scrivono mai (neanche i nomi dei file).
- **Le 3 stampe:** fbd143b3 (13 operazioni; c'è una RDR più recente → VERSIONE_DIVERSA), 6e57f7ae
  (10 operazioni, EF assente), 48474272 (26 operazioni, 3 fonti assenti, 2 a un carattere da un
  codice del catalogo, MG91).
- **Cosa si è capito:** lettura, motore, regole prudenti, costo e tempo sono quelli di MOS e DR.
  Senza inglese resta solo il confronto con il manuale: la capacità di trovare errori si misura
  con le copie cieche (6 su 7) e con MG93. I codici SP.ORIG. non sono nelle RDR (MG89).

---

## 7. Regole sui dati (dettagli di quelle in `CLAUDE.md`)

- **File da non guardare mai:** `runs/mutazioni/errori.yaml`, `data/errori-nascosti.yaml`,
  `data/nascosti/`, i `report.md`, i `prestazioni.md` interi, i `transcripts`,
  `runs/manuali-da-ingestionare.txt`, `data/pc.env`.
- **Nelle foto** possono comparire bucket, matricola, nomi, profilo AWS, nome dei secret, host,
  percorsi con il repository aziendale: non si ripetono mai.
- **Nel diff** niente numeri di 6 o più cifre (le impronte di 8 caratteri vanno bene).
- **`GUIDA_STUDIO.pdf`** si rifà solo alla fine o quando l'utente la chiede (ultima: 30-11).

---

## 8. Problemi già visti

| Cosa si vede | Perché | Cosa fare |
|---|---|---|
| `Token has expired`, `costo 0.00 $`, «il modello non ha risposto» | accesso AWS scaduto | `aws sso login`, rilanciare; «CV v2» va riavviata |
| `ATTENZIONE: prova non valida` | come sopra | la prova non conta: rifarla |
| `FERMO: ... terminale non nella cartella app_cycle_validation_v2` | terminale in un'altra cartella | `cd` nella cartella (COPILOT 0.2), rilanciare |
| `error: Failed to spawn: pytest` | come sopra | come sopra |
| Un file nuovo in `docs/` non arriva su GitHub (4-12, `CONTROLLI.md`) | `.gitignore` tiene in git solo i file di `docs/` nominati | aggiungere `!docs/<file>` in `.gitignore` |
| Nel terminale del frontend `ECONNREFUSED` su `/prc`, `/mrb`, `/me`… | altri progetti spenti in locale | niente |
| Dal frontend locale ogni POST 403 `Origine non ammessa.` | `FRONTEND_URL` diverso da `http://localhost:3000` | `FRONTEND_URL` nella voce «CV v2» |
| Avvio: `ResourceNotFoundException` sul secret | `CV_ENV_SECRET` diverso da quello della v1 | lo stesso nome di `load_secrets` della v1 |
| `ensure-opensearch-tunnels.ps1 … non esiste` | il task «Centralizer prerequisites» | voce «CV v2» senza il task |
| `libreria pronta: False` | presa la 0.3.0 di `chatbot_ai_sdk` | la 0.4.0rc2 `[auth]` |
| `http://127.0.0.1:8003/` risponde 401 | giusto | si prova da `http://localhost:3000` |
| Targhe N/A `CONTROLLO_SPENTO` | «CV v2» senza macchine attive | `MACHINES_SOURCE=file` e `MACHINES_FILE` (COPILOT 2.3) |
| `42P01` da `macchine` | tabella non trovata in quel database | la tabella della query di DBeaver in `data/pc.env` |
| Tanti `FONTE_ASSENTE` | manuali non ingestionati | grande ingestion |
| La stessa descrizione a volte ERRATO, a volte CORRETTO | il modello non risponde sempre uguale | c'è la conferma; prima di «correggere» rifare 3 volte |
| Test `test_macchine_writes_…` fallito sul PC | `REDSHIFT_TABLE` di `data/pc.env` nel terminale | risolto il 3-12: i test non vedono quelle variabili |
| Dal frontend «No conversations yet», le chat «spariscono» a ogni avvio | la v2 rispondeva all'elenco con una lista, il frontend legge `sessions` (come la v1) | risolto il 3-12: le rotte delle chat civili rispondono come la v1 |
| Test con `WinError 1314` | collegamenti simbolici su Windows | nei test solo copie |
| `Impostazioni tolte, ignorate: …` nel log | chiavi vecchie in `data/settings.yaml` | niente |
| Un blocco va avanti senza il file | righe incollate una alla volta | il comando dentro `if (…) { … }` sulla stessa riga |
| Un blocco Python si ferma su un modulo standard | un file omonimo nella cartella TEMP | cartella propria e `python -I` |
| `ej200-manuali` fermo minuti | ricerca su tutto il bucket | `--cerca` obbligatorio |
| Dal frontend EJ200 `upload … 501` | `EJ200_VALIDATION_ENABLED` `false` | in «CV v2» `EJ200_VALIDATION_ENABLED` `true` ed `EJ200_KNOWLEDGE_POINTER`, riavviare |
| Un test legge il Dockerfile aziendale | `qa` riscrive il Dockerfile sul PC | i test saltano il Dockerfile con il segno di `qa` |
| Copilot rifiuta un file o un comando | esclusione su `data/` | lo lancia l'utente |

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
- Niente OpenSearch. La conoscenza del servizio viene dalla grande ingestion di tutti i documenti
  civili (con le schede LEAP di M5). La v2 legge S3 e non scrive niente nella conoscenza.
- Le migliorie si scelgono dagli errori **mai visti** (copie cieche, gruppo nascosto). Solo
  codice: prova senza modello; regola finale: `eval rigioca`; campagna solo se cambiano modello
  o prompt. Esperimenti civili chiusi.
- QA: prima le prove in locale dal frontend, poi la pull request verso `develop` quando lo dice
  l'utente; EJ200 in QA solo dopo che il civile funziona lì.
- **Struttura come gli altri servizi aziendali** (chiesta dall'utente il 2-12 e il 3-12):
  `app_backend.py` (rotte e avvio) e `requirements.txt` accanto al Dockerfile; in `api_utils/`
  solo i file degli altri servizi (`utils.py`, `logger.py`, `cloudwatch_metrics.py`,
  `ec2_to_s3.py`), il resto del servizio in `api/`; ogni rotta dichiara la risposta; dipendenze
  `==`, Docker con `--require-hashes` e `pip check`.
- **Worker di Gunicorn dal pacchetto `uvicorn-worker`** (2-12). Se in QA dà problemi si torna a
  `uvicorn.workers.UvicornWorker` della v1: CMD in `deploy.py` e nel Dockerfile, togliere
  `uvicorn-worker` dalla extra `server`, `uv lock`, rifare `requirements.txt`, i test.
- Harness² così com'è non si usa; l'idea è MG94.

---

## 10. Da correggere nell'indice (knowledge-index)

Con la grande ingestion (MG73).

- **Titoli dei task:** l'indice registra solo il codice completo; titoli come `72-00-01 REPAIR
  001` no (la v2 li trova nel testo). 3 task di M1 sono in questo caso.
- **Targa `90`:** come funzione ha una frase della tabella con le lettere accentate rovinate, in
  tre righe (pagine 14, 17, 18 del TM). Correggere: scartare le righe con una frase, leggere con
  la codifica giusta, unire le funzioni con `; `. Se non c'è tempo: `uncertainty.json` con
  `{"format": 1, "machine_tags": {"90": ["da_record_parziale"]}}`.
- **Voci RDR «OTHER»** e nomi dei manuali (`aliases.json`).

---

## 11. Le stampe PVRM320 viste

- MOS e DR: stesso modulo, testata a ogni pagina, tabella ad asterischi, manuale nel piè di
  pagina; task scritti `TASK 70-xx-xx-xxx-xxx`; i DR non citano task.
- Un'operazione può continuare alla pagina dopo il banner `*** C O N T I N U A ***`.
- Una stampa DR scrive caso DR e serial («D.R. CASE #…», «APPLY ON S/N …»); la condition mai.
- Stampe modificate a mano: le righe toccate stanno in fondo al PDF.
- **Ciclo combinato** (3-12, MG120): più riparazioni in un ciclo. Testata di un altro programma
  (non PVRM320), «C I C L O  C O M B I N A T O», `MODELLO` al posto di `PROGETTO`,
  `RIPARAZIONI : A2A4`; ogni operazione ha il numero nuovo e sotto quello d'origine con la
  riparazione (`010/A4`); le operazioni si chiudono con righe di `=`. Una riga NOTE per
  riparazione, con il suo task.
- La v1 sul ciclo combinato (3-12): usa i numeri d'origine (due «030», ordine mescolato), non
  mostra le due operazioni NOTE (le usa solo per le fonti: 3 fonti, A4 compresa), legge la
  scheda senza due punti, legge a metà il task «… INSPECTION 001» e propone il task sbagliato
  (quello del lubrificante). Error sulla 030 della v2 (aree X e Y «contraddittorie»): da
  giudicare sul manuale. Nella stampa «errori da kaizen» (4-12) i titoli lo chiariscono: «NO
  AREA X, Y» e poi «AREA X, Y» sono due casi diversi, quindi l'Error della v1 è falso. La v2 dal frontend (3-12): «Validation
  Passed»; la scheda della 055 non è nelle schede di processo (anche per la v1); la 035 ha
  «verifiche in disaccordo» (2 su 3).
- Ciclo «errori da kaizen» (4-12): stadio 7 (sezione 32), sola A4, 12 operazioni. La v2 dà
  Error su 070 (due targhe diverse tra una pagina e il seguito), 100 e 110 (scheda di un altro
  materiale e di un altro motore), 140 (italiano 32, inglese 31); Warning sul task della 060
  (solo la sezione SPM, che nella combinata era intero). Errori veri: da sapere.
  Dal frontend con MG121–MG126 (4-12, 11:48): 4 Error come prima; 060 e 070 Warning sul
  rimando «op.10»; 060 «Task code incompleto»; 090 e 130 OK; 140 task senza avviso; 100 e 110
  «il manuale non basta» (il modello non aveva il task SPM della scheda: MG127).
  Riprova delle 11:57: stessi 4 Error, ma 020, 090, 130 e 160 da OK a «il manuale non basta»
  (il modello cambia giudizio da una prova all'altra quando il testo non basta); 090, 100, 110
  e 130 citano solo la REPAIR della fonte: pulizia e task SPM della scheda non arrivati.
  `leggi --testi` (12:06, codice di MG127 sul PC): REPAIR 005 della fonte 21 righe, CLEANING
  001 1 riga (copertina e titolo: MG128); nessun testo SPM per 100 e 110 (task SPM delle
  schede non nella conoscenza: MG73); 060, 070, 110, 160 con le sezioni INSPECTION (113 righe).
  Frontend 12:21: stessi 4 Error; 020, 030, 150 N/A (il manuale non le tratta); 090, 100, 110,
  130 OK con «da guardare a mano»; «il manuale non basta» solo sulla 160 (controllo finale con
  un modulo interno); 060 task incompleto era «[non controllabile]» (ora «da guardare»: MG129).
  `leggi --testi` 12:27 (MG128 sul PC): REPAIR 005 393 righe (prima 21), INSPECTION 136 e 42,
  CLEANING 001 ancora 1 riga; tutte le operazioni «con ricerca» (393–571 righe su 150).
  Frontend 12:28: stessi 4 Error; 060 task «[da guardare]» (MG129 va); 160 OK; 020 «il
  manuale non basta» (alle 12:21 era N/A: il modello cambia giudizio).
  Frontend 14:16: stessi 4 Error e stessi Warning; 160 di nuovo «il manuale non basta» (12:28
  OK); sulla 130 il modello scrive che la CLEANING 001 «è solo un titolo (riga 396)»: forse nel
  manuale c'è davvero solo il titolo (foto del manuale: COPILOT passo C).
- Ciclo «A3 con errori» (4-12, 14:36): stadio 7, rimozione metallo in rilievo, fonti M2 (SPM,
  subtask) e M1 (task gruppo 200). v1: «Validation Passed», riga NOTE non mostrata, fonte SPM
  come in inglese. v2: 2 Error, 005 (subtask italiano …-035 contro inglese …-029, dal codice)
  e 035 (italiano «aree raccordate», inglese «high metal removal»). Errori veri: passo B.
- Ciclo «A1» (4-12): stadio 6, sabbiatura a mano (blending), fonti M2 (SPM, subtask …350-002)
  e M1 (sezione 31, task 200-801). v1 (prod): 1 Error sulla 040 (SP.ORIG …110-033 «non
  esiste»), Warning su 010 e 030. v2 (localhost): Passed; 040 nota «classe I non nominata»,
  050 Warning 2 su 3, 060 non controllabile. Nella stampa: 010 cita il foglio «RIP.B1» (la
  riparazione è A1); 030 italiano «larghezza», inglese «length». Errori veri: dall'utente.
  15:40: nell'SPM il blending (punto e) dice «attacco con il task …110-033, poi FPI spot
  con il task …230-002»: il task della 040 esiste («non esiste» della v1 è falso). Però nel
  ciclo A4 la stessa operazione ha SP.ORIG …24-01-110-034 (classe I) e …110-033 come SP.FIAT:
  16:02, M1 task 300-804: «attacco con il task …110-033 e il task …110-034, classe I»; FPI
  spot …230-002 o FPI …230-001, classe D, limiti figura 905; ispezione finale: «FPI non
  necessario»; L e W almeno 10 volte la profondità A (figura 903). Quindi la 040 dell'A1 va
  bene: l'Error della v1 è falso.
- Ciclo «A3 stadio 6» (4-12, 15:43): rimozione metallo in rilievo, fonti M2 (subtask …350-029)
  e M1 (sezione 31, task 200-801), uguali in tutte e due le lingue. v1: 1 Error sulla 025
  («crocus cloth 500 grit» non nell'SPM). v2: Passed, Warning non controllabili su 040 e 060.
  Nella stampa: 025 italiano «carta abrasiva grana 500», inglese «crocus cloth 500 grit»; 010
  il conteggio dei difetti e il timbro solo in italiano; 050 solo in italiano.
  15:48: l'SPM (…350-029, punto D) permette pietra abrasiva fine, emery cloth o crocus cloth,
  senza grana: l'Error della v1 sulla 025 è falso. L'SPM dice anche di guardare nel manuale
  motore se dopo la rimozione serve l'FPI (il ciclo non ha FPI).
- Ciclo «A4» (4-12, 15:53): raccordatura pale TiAl stadio 6, fonte M1 (task 300-804), 14
  pagine. NOTE è la 010, identificazione la 020, ma 060 e 070 dicono «difetti identificati in
  OP.10»: la v2 lo segnala (MG124), la v1 no. v1: Warning su 060 (limiti), 090 e 130 (macchina),
  100 (scheda). Nella stampa: 060 inglese «figure 903», italiano «D.T.»; 140 «FPI not required»
  solo in inglese; 150 in due lingue (nell'A3 stadio 6 la 050 era solo in italiano).
- EJ200: descrizioni solo in italiano maiuscolo, fonti RDR/RN/EF, schede `PG …`, codici
  `SP.ORIG.`, «OPERAZIONE EVENTUALE» anche tra asterischi singoli.
- Il ciclo cita un task dell'SPM (introduzione o controlli), ma i limiti stanno in un altro
  della stessa famiglia (spessore nella procedura): al modello vanno i task vicini (MG115,
  MG117). `leggi --testi` dice quante righe riceve il modello (3-12). Sul lubrificante
  la famiglia è di 102 righe; con il manuale del motore un'operazione arriva a 148 su 150:
  la famiglia si allarga solo se l'operazione resta nel messaggio (MG118).
- Manuale del motore: il terzo gruppo del task dice lo stadio (31 = stadio 6, 32 = stadio 7
  sulle pale LPT viste il 3-12).
- Le 14 stampe note (9 con errori, 5 giuste): `CONFRONTO_V1_14_CICLI.md`. Gli errori noti, per
  impronta e operazione: `eval/errori-noti.yaml`.
