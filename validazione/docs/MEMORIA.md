# Memoria del progetto

I fatti da sapere, le migliorie, la v1 contro la v2 e le validazioni in QA. Come funziona il
programma: `DOCUMENTAZIONE.md`; cosa fare sul PC: `COPILOT.md`; la storia: git (la versione lunga di questo file, con
ogni MG e ogni prova del 22 e 23-12: `51b0d5b`). Regola: solo impronte, numeri di operazione, M1…M6, «SPM», «manuale
motore» e task accorciati (`…350-029`).

## 1. Dove siamo (25-12-2026)

**Dove sta il codice**

| Ramo personale | Ramo aziendale | Che cosa contiene | Stato |
|---|---|---|---|
| `main` | `feature/dt` (non va in QA) | tutto: agente, PVRM340, documenti caricati, cartellini (`washing_words: [CLEANING]`), codice ripulito | **da portare sul PC** e provare dal frontend |
| `main` | `feature/cycle-generation` (non va in QA) | come `feature/dt`, più la generazione | **da portare sul PC** |
| – | `develop` → QA | fino a MG232 (deploy del 23-12, 11:12) | da portare in QA, senza DT: MG238, MG241, MG255, MG258-MG260 |

Dal 24-12 il DT sta su `main` (deciso dall'utente); il ramo `dt` non si usa più. Per portare in QA il resto senza il
lavaggio: `washing_words: []`. Le proposte per il codice: `MIGLIORIE_CODICE.md`, nella radice del repository.

**Due progetti, dal 24-12** (deciso dall'utente): nel repository personale la validazione sta in `validazione/` e la
generazione in `generazione/`, separate; i percorsi di questo file partono da `validazione/`. Sul PC la cartella della v2
non cambia. Dal 25-12 (deciso dall'utente) la
generazione sul PC ha un ramo tutto suo, `feature/cycle-generation`, che parte da `feature/dt`: cartella `app_cycle_generation`
accanto alla v2, blocchi 2.6. Su `feature/dt` e `develop` non c'è.

**Fatto il 24-12 nel codice** (anche questo da portare in QA): scansioni adatte a Haiku 5.5 (**mai provate con Bedrock
vero**: `COPILOT.md`, passo 13), tempi massimi AWS, file letti solo quando c'è posto, controlli automatici su GitHub.

**Fatto il 25-12** («Falle tutte», le voci di `MIGLIORIE_CODICE.md`): un tempo solo per tutta la richiesta, richieste uguali
fatte una volta, file letti insieme, memorie con un massimo, librerie nuove, `confronta` nella generazione. **C'è ma è spento**, lo
accende l'utente: 503 a fila piena (`API_MAX_QUEUE`, prima si avvisa il collega del frontend), massimo di sessioni per ciclo
(`agent.max_sessions`), metriche (`ENABLE_CLOUDWATCH_METRICS`, serve un permesso AWS). Issue dei manuali con le lettere: si dà per
buono che B è più nuova di A e che un numero vince su una lettera; **da confermare** se esistono.

**File sbagliato, dal 24-12:** MOS e DR scambiati non fermano più niente, si continua con il tipo giusto e lo dice la
riga azzurra «Tipo di ciclo». I file nel riquadro sbagliato (DT, DM, RN)
vanno da soli al loro posto, quindi le RN si possono caricare con i DT finché manca il pulsante. Civile ed EJ200 scambiati si fermano ancora: dati e permessi sono separati. Non si sa ancora se dopo un
errore il frontend lascia ricaricare nella stessa chat (`COPILOT.md`, passo 14).

**Il piano** (deciso dall'utente il 23-12, sera): prova dei 5 lavaggi, poi nelle ferie **l'ingestion** (documenti incompleti,
schede di processo, figure). DT di riparazione, foto e disegni: quando il cliente li dà. Verbale CND, codici SAP, timbro,
attrezzature, RDR-QA, data module della marcatura e manuale OEM: solo se richiesti. Generazione: iniziata il 24-12, a parte. Tutto in
`FUNZIONALITA_FUTURE.md`: si aggiorna quando una voce cambia.

**Che cosa fanno le ultime MG** (provate solo con documenti inventati, tranne dove detto)

| MG | Che cosa |
|---|---|
| 233-237 | DT nelle riparazioni (solo intestazione); DT italiano, «Modifiche»; P/N divisi per cella; gli altri controlli attivi nel lavaggio |
| 238, 241 | tempi della stampa «CON TEMPI» fuori dai testi; stampa che continua a pagina 3 (241 vista sul PC) |
| 239, 242, 250, 253 | file del data module: motore, versione, metodo; `dm-dei-dt` dice quale file va in ogni lavaggio (visto sul PC) |
| 240, 245, 254 | `rn-dei-dt`: elenco delle RN dei lavaggi, serve AWS |
| 243, 246-249, 251, 252 | righe lette dalle linee della tabella (visto sul PC); prima revisione senza numero; RN diversa di una cifra; RN o scheda in più: Warning; P/N in elenco, intervallo o spezzato |
| 255 | PDFium toglieva l'a capo dopo un trattino: codici spezzati e operazioni perse |
| 256, 257 | cartiglio e firme dalle celle; il DT risponde ai dubbi sulla descrizione; valori della RN nel DT; `stop_without_sheets`, **spento** |
| 258, 259 | P/N e codici nella RN giusta, fino a 3 salti; Fonte OEM e Task; pagina nei Warning |
| 260 | RN, RI e RDR caricate con il ciclo (`doc_files`): con almeno un file si usano solo quelli |
| 261 | valori e limiti della marcatura cercati nel data module caricato |
| 262 | `prova-cartelle`: i lavaggi dalle loro cartelle, senza modello e senza AWS |
| 263 | «LAVAGGIO ALTERNATIVO» dello stesso pezzo: si confronta solo il P/N |

Ricontrollo del 23-12: 18 errori messi uno alla volta su DT inventati ma fatti come quelli veri, tutti segnalati; 400 prove con
documenti rovinati a caso, nessuna eccezione; 40 documenti caricati insieme (2.300 pagine) in 6 secondi.

**I cinque lavaggi veri** (M01, M03, M04, M10, M12: il pezzo che cambia nel numero della stampa, non i manuali M1…M6)

- Impronte: M01 `144b495d`, M03 `0005c0c3`, M04 `bc1be652`, M10 `cd212472`, M12 `d4ea4f76`. Ogni lavaggio ha sul PC la stampa e
  le cartelle `DT`, `DM`, `RN`. Un DT per operazione; prelievo e controllo finale non ce l'hanno.
- **La data «D.T.» della stampa è quella dell'ultima modifica del DT**, nella tabella in fondo, non dell'emissione.
- Letti sul PC con la lettura dalle celle M01, M03, M04 e M12; M10 solo con quella vecchia. Errori veri tra stampa e DT:
  tabella in `COPILOT.md`, passo 11. Punti dubbi: `FUNZIONALITA_FUTURE.md`, sezione 3.
- **Data module:** l'utente ha solo 01A, 04A, 13E, 17E e 19E; le cartelle `DM` sono giuste (controllate il 23-12). Ne mancano
  10 (M03 6, M04 1, M12 3), si chiedono al cliente. I file veri non scrivono METODO, RN né P/N; scrivono «DMC:» e «Effectivity».
- **RN 1001 vera** (issue 15, 30 pagine): P/N a pagina 1 («PART NO.»), data module a pagina 2 sotto «2 Cleaning Procedure».
  Il DT cita la issue 10 e scrive 04E, la RN 04A: al cliente.
- Il secondo data module di una cella non si cerca nella RN: è della scheda dopo o di quella in alternativa.

**Domande e cose aperte sui cicli in QA**

- C2 005: «METODO 1» contro «METODO 2» in testata: Warning giusto? Lo dice chi scrive i cicli. Stadio 5 060: cita il manuale
  di un altro motore.
- C3: il passo 5 della RDR (bilanciatura) non è tra le operazioni. A3: la RDR è citata alla issue 01, c'è la 02.
- Due targhe (010 e 035 di D1) attive ma fuori dai dati: le controlla chi cura i dati.
- Restano Warning, non si cambia: stadio 7 010 (limiti 4/2/2) e 040 quando il modello non è d'accordo con se stesso (MG226 non
  fatta: un errore vero potrebbe sparire); C2 010.
- Prove in QA ancora da fare: il ciclo MOS più lungo (meno di 10 minuti), un DR caricato come MOS e un MOS come DR (dal 24-12 continua da solo), la prima
  validazione di una chat nuova.

**Blocchi tolti da `COPILOT.md`** (si rimettono quando servono; la versione in git):

| Che cosa | Versione |
|---|---|
| push su `develop` e deploy in QA; struttura di un DT | `c1e416b` |
| produzione (P1-P5), ricerca e caricamento dei documenti (I1-I3), PC nuovo | `55aad41` |
| ingestionare le RN da SageMaker; `rn-dei-dt`; diagnosi di un lavaggio con AWS | `4007fcc` |
| controllo a mano di un ciclo e di un DR, analisi delle risposte, ingestion su ECS | `bb6f191` |

**Deciso dall'utente**

- **Pochi Warning.** Prima di aggiungere un avviso o cambiare una risposta si chiede. Testi corti nel
  frontend: 120 caratteri, frase del manuale 80, descrizione circa 150.
- In produzione il bucket della conoscenza è un altro: bucket, prefissi e secret vanno puntati lì. Il programma ha un bucket solo
  (`BUCKETNAME`), per conoscenza e chat.
- Il DT va in QA solo dopo la produzione (unito in `main` il 24-12, detto dall'utente).
- Una miglioria che costa più del 10% di tempo per ciclo si tiene solo se trova errori in più. Prove QA una alla volta.
- La v2 aggiunge campi, non ne toglie né rinomina. L'utente non può modificare né pubblicare il frontend: lo fa il collega.
- Se il repository personale torna pubblico, prima si toglie `DOCUMENTI_MANCANTI.txt` anche dalla cronologia.
- Nel repository aziendale stanno anche `NUOVE_FUNZIONALITA.md` e la cartella degli appunti: sono dell'utente, non si toccano.

| | MOS e DR | EJ200 |
|---|---|---|
| Errori trovati | 43 su 45 stabili (piccolo), 31 su 31 (grande) | copie cieche 6 su 7, 0 sfuggite |
| Falsi errori | 0 | 0 (su poche operazioni) |
| Costo, tempo a ciclo | 0,007-0,013 $, 14 s | 0,012 $, 16-22 s |
| Conoscenza | di prova: mancano M4, M5, M6 | 693 documenti, 318 incompleti |

## 2. PC, Copilot e cartelle

I passi P1-P5 nominati qui sono in `COPILOT.md` nella versione `55aad41`.

- Windows 11, VS Code, **PowerShell 7**, `uv`, Python 3.14; AWS con SSO e `--profile`,
  `eu-south-1`; proxy Zscaler.
- Ogni comando per il PC si scrive in `COPILOT.md`, con *Deve uscire* e *Mandami*: l'utente copia
  da lì (deciso il 21-12); in chat solo il passo da fare.
- Incollando un blocco le righe partono una alla volta: `} else {` sulla stessa riga della `}`;
  un blocco con `Read-Host` (il percorso di un file) sta dentro `if ($true) { … }`, mai un
  percorso d'esempio da cambiare; un blocco che può fare danni scrive `FERMO`; i valori veri si
  leggono dai file del PC. `tests/test_copilot_blocks.py` controlla i blocchi.
- **Copilot** su **Ask** (se nelle foto è su Agent, ricordarlo); non legge `data/` né EJ200.
  Eccezione: **Agent** nella cartella `ingestion_v2`, aperta da sola, per code review e
  correzioni, senza «Allow all».
- VS Code sulla cartella dei progetti, salvata nella variabile dell'utente `CV_PROGETTI` (il
  nome non si scrive: contiene quello dell'azienda). Dentro i repository aziendali, tutti su
  GitHub nella stessa organizzazione: la v2 in `app_cycle_validation_v2/` (ramo `develop`),
  l'ingestion in `ingestion_v2` (un altro repository, accanto a `indexing`, ramo `develop`:
  `feature/ingestion-v2` è già unito e non c'è più); login (`login`) e frontend
  (`app_frontend_react`, Vite, con la guida «HOW TO RUN…» per avviarli sul PC) in due repository
  a parte; il repository dell'infrastruttura (Terraform) non si tocca. Stampe
  civili nella cartella dei progetti, EJ200 in `C:\stampe-ej200`, `zscaler.pem` nella cartella
  dei progetti, fotografie della conoscenza civile in `C:\cv2-conoscenza\foto-*` (variabile `CV_CONOSCENZA`:
  nella cartella della v2 i percorsi superavano i 260 caratteri di Windows, 21-12).
- Variabili dell'utente sul PC: `CV_PROGETTI`, `AWS_PROFILE` (profilo SSO di QA, con lo stesso
  nome della guida «HOW TO RUN…»: i blocchi lo leggono da lì, non si scrive; P3 lo scrive senza
  `aws configure sso`, che il 21-12 falliva: session name, link senza `/start` esatto, regione
  `eu-south` senza `-1`; poi con `eu-south-1` `StartDeviceAuthorization InvalidRequest`: la regione
  SSO è `us-east-1`, P3 la cerca da sola; l'account di QA è quello con «noprod» nel nome), certificati in
  `Documenti\certs` (P2.3: `SSL_CERT_FILE`, `REQUESTS_CA_BUNDLE`, `PIP_CERT`, `AWS_CA_BUNDLE` col
  bundle certifi + Zscaler; `NODE_EXTRA_CA_CERTS`, `CERT_FILE` col solo Zscaler: mai il solo
  Zscaler per pip o Python),   `UV_SYSTEM_CERTS=true` (proxy; nei `uv` vecchi era `UV_NATIVE_TLS`). Git con `http.sslBackend schannel`. Python 3.14 va installato
  (`python-preference = "only-system"`: `uv` non lo scarica).
- Solo sul PC, fuori da git: `data/settings.yaml` e `data/bucket.txt` (dal secret di ambiente,
  COPILOT P5), `data/pc.env`, `data/macchine_attive.json` (comando `macchine`, con DBeaver),
  `.vscode/launch.json` nella cartella dei progetti (COPILOT P5: `login` e `app_frontend` presi
  dalla guida, più «CV v2 (porta 8003)»). Dalla guida: il ramo `develop` va in QA, `main` in
  produzione; il login in locale torna su `localhost:3000` e serve essere nel `permissions.json`
  di QA; i tunnel di OpenSearch e il modello di embedding alla v2 non servono.
- **Cercare nella conoscenza:** Ctrl+Shift+F nella cartella `documents/`; `tasks.json` dice file
  e righe di ogni task; schede in `process_sheets.json` (cercare solo il numero).
- Nel repository aziendale di `docs/` vanno solo i file ammessi dal `.gitignore` (Salvare toglie gli altri).
  `app_backend.py` lo cura Claude e Aggiornare lo copia; `uv.lock` no (sul PC c'è la libreria
  vera, qui `sdk_finto/` e `vendor/`).

## 3. Servizi, frontend e v1

- **Bedrock** `eu-south-1`, Haiku con il profilo `eu.`; con `ERRORE_TECNICO` per troppe
  richieste si abbassa `API_MAX_WORKERS`.
- **S3**, sotto `Manufacturing AI/`: `raw/` gli originali (**mai toccarli**);
  `ingestion-v2-test-qa-output/knowledge/civil/` ed `.../ej200/` la conoscenza della v2 (letta
  dal `current.json` ogni 5 minuti); `retrieval_output/` quella della v1.
- **Redshift** (macchine attive): come la v1, una targa alla volta dalla tabella della sua query
  (MG108, 3269 macchine). Dal PC l'host del secret non si raggiunge: in locale `diretta` con
  l'host di DBeaver o `file`.
- **Redshift in QA:** la v2 si collega come la v1 (host e porta del secret, SSL). «Server refuses
  SSL» vuol dire anche «il server chiude subito»: il cluster è in pausa (stato *Paused*, a volte
  per giorni; non lo riprende l'utente). Non serve `REDSHIFT_SSL=no`.
- **CloudWatch in QA:** `AccessDenied`, al ruolo del task manca `cloudwatch:PutMetricData`; non
  ferma niente. Mai fotografare i valori dei secret (solo la scheda *Panoramica*).
- **Secret:** nel Dockerfile solo `CV_ENV_SECRET`; il resto nel secret di ambiente (`qa` lo
  scrive in `data/cv-env-secret.json`). EJ200 sempre acceso.
- **Frontend** (di un collega): in locale porta 3000, la v2 sulla 8003 («CV v2»). Civile o EJ200
  → «è un DR?» → serial e condition (vuoti: `-`) → PDF. Bollini: `N/A` grigio, `error…` rosso,
  `warning…` giallo, `no error…` verde, il resto Info azzurro. «Completed with Errors» con un
  Error o con il riquadro «Pipeline issues» (anche un modello che non risponde in tempo).
  Colonna Type: «DR Case» o «Manual», fissa. Le rotte sono quelle vecchie, in `app_backend.py`
  (decisione dell'utente del 9-12); `POST /validation` del collega resta in più.
- **Tempi massimi:** frontend 660 s, Gunicorn 600 s, la v2 480 s.
- **Campi del frontend:** `dt_files`, `dm_files` e la colonna DT da `technicalDetail` ci sono, sul ramo `develop` del frontend;
  manca il pulsante per `doc_files`. Colonna Scheda: `task` vuoto = niente, `null` = «–».
- **Chat EJ200:** il frontend le chiede a `GET /ej200/sessions/<utente>` (MG218) e toglie quelle oltre i 30 giorni; su S3
  resta la copia completa. Nel log `Chat saved`, `Chats listed`, `Chat request refused`.
- **La v1 non è un riferimento:** errori falsi, giudizi diversi per casi uguali, solo inglese.

## 4. Ingestion

- Il tipo del documento lo decide la cartella (RDR, RN, EF = RI). Manuale OEM e data module non hanno ancora una cartella: i tipi
  sarebbero `OEM` e `DM`, nomi che la v2 conosce già. Le SD citate dai cicli sono numeri di invio delle RDR.
- Con oltre il 10% di documenti in meno la pubblicazione si ferma: un giro è sempre completo, civile o EJ200.
- Su AWS è un **task**, non un servizio: **Run task**, mai Stop a mano (lucchetto 24 ore). L'infrastruttura la fa un altro team.
- **Ultimo giro EJ200** (22-12, SageMaker, celle 1-6): 702 file, 698 saltati, 4 lavorati, 0,71 $; indice con 693 documenti, 338
  «da rivedere», **318 incompleti**, 4 conflitti. Il giro grande del 10-12 (700 file) è costato 104,8 $.
- **Da capire, si comincia da qui:** perché sono «da rivedere» o incompleti (forse RN scansionate). La RN alla issue 15 lo è per
  `fidelity_check_failed`: un valore non si ritrova nel testo, quale non si sa.
- I documenti incompleti si pubblicano lo stesso (`partial: true`); la v2 dà CORRETTO con una nota (MG156).
- **Cosa rifà un giro:** salta i file con la stessa nota, convertitore, modello e PDF, anche i «da rivedere»; rifà `blocked` e
  JSON non completi. Con un convertitore nuovo rifà tutto: niente pull su SageMaker prima di un giro piccolo. Il guardiano
  `notte.py` si ferma sopra i 400 PDF; la cella 5 no.
- **Figure:** RN e RI mandano al modello l'immagine di ogni pagina, ma il prompt non chiede quote, tolleranze e rugosità. Le RDR
  si leggono solo come testo (`rdr_text_only=True`). Quindi due lavori: un prompt nuovo per RN e RI (rifà tutti) e le figure
  delle RDR. Intanto la v2 legge il disegno dal PDF durante la validazione (MG217).
- **PDF originale di un documento:** il percorso è in `<nome>.source.json` (`source_key`), non nel catalogo; il numero di pagina
  è quello del PDF. Se le cartelle sono altre: `EJ200_ORIGINALS` nel secret.
- **Documenti che mancano** (codici in `DOCUMENTI_MANCANTI.txt`): le 3 RI, da chiedere al cliente; RN alla issue 09 (c'è la 15) e
  manuale OEM alla 56 (c'è la 57).

## 5. EJ200

- Documenti e output restano su AWS EU; nessuna copia della conoscenza sul PC. Sul PC solo `prova-ej200`, `prova-cartelle` e il
  frontend in locale (MG88). A Claude solo foto; nel repository solo esiti, conteggi e numeri di operazione.
- Le stampe di prova sono cicli finti con errori messi apposta: si usano come le civili, codici veri mai scritti.
- Descrizioni solo in italiano; fonti RDR, RN, EF; codici scritti attaccati nella stampa e con i trattini nei documenti.
- **Colonna scheda:** mostra il codice della stampa, esito N/A, perché le schede EJ200 non sono nei nostri dati
  (`verify_process_sheet: false`).
- **Marcatura:** la risposta a «Parts to be marked with RDR No» si legge dal PDF originale; nel testo dell'ingestion può stare
  lontana dalla domanda. Altezza e profondità stanno in due data module, non nella RDR.
- **Disegni:** le quote sono disegno, non testo. Un valore uguale letto in figura: OK; diverso o illeggibile: Warning.

## 6. Regole del programma decise

- DR: `Accept as is` e `Reject` fermano il ciclo (riga DR Info azzurro, MG137). Serial e
  condition facoltativi. Nel campo S/N va il serial del pezzo, non il numero del DR. Senza «S/N»
  nella stampa il serial viene dal DR citato se ha un solo serial (MG161); con più serial e la
  condition data, vale il solo serial che ha quella condition (MG183); se no Warning «N serial
  number diversi, scrivi quello del pezzo» (MG162).
- La condition è il caso (difetto) numerato del DR, non Repair/Accept/Reject: sceglie quale
  recommendation vale. Due condition con la stessa `Repair` danno lo stesso esito.
- Nei cicli DR la riga del manuale («RM ·») non ha task: la stampa scrive solo «RIP: … OEM:
  <manuale>»; le istruzioni sono nel DR (task SPM citati nel suo testo).
- Processo speciale senza scheda: avviso «Scheda mancante», mai ERRATO. Un guasto o un dato che
  manca: WARNING, mai ERRATO. «Almeno 4» contro «più di 4» non è un errore.
- Per i criteri d'ispezione vale il manuale del motore, non le definizioni generali dell'SPM.
- Il modello non risponde sempre uguale («il manuale non basta» che va e viene): rifare 3 volte
  prima di correggere. Dal 22-12 la v2 lo rifà da sola una volta (MG130).
- N/A dal codice, senza modello: NOTE con le sole fonti (MG178), collaudo finale con checklist
  (MG177), prelievo e identificazione senza limiti (MG180), presa in carico, da perizia
  o da sola (MG192, MG201), sola rimozione delle protezioni (MG204); il «non basta» del modello su un controllo visivo del lavoro di un'altra operazione
  (MG186).
- **EJ200, avvisi sulla descrizione:** Warning solo se un numero, un limite, un materiale o un codice della descrizione non è nei
  documenti. Non lo sono: «il minimo necessario», «limite residui» senza numero, la lente, «materiale della soluzione».
- **Issue diversa:** la dice solo la riga della fonte; le operazioni si giudicano sulla issue caricata (MG212, MG223, MG231).
- **«Figura 5 del DT»** nella stampa: le figure dei manuali non contano (MG230).
- **Error** «Nel ciclo: … Nel manuale: …» (MG211).

## 7. Problemi già visti

| Cosa si vede | Cosa fare |
|---|---|
| `Token has expired`, `costo 0.00 $`, «il modello non ha risposto», `prova non valida` | `aws sso login`, riavviare «CV v2», rifare |
| `FERMO: ... non nella cartella`, `Failed to spawn: pytest` | `cd` nella cartella, rilanciare |
| Dal frontend POST 403 `Origine non ammessa.` | `FRONTEND_URL` = `http://localhost:3000` in «CV v2» |
| Avvio: `ResourceNotFoundException` sul secret | `CV_ENV_SECRET` come `load_secrets` della v1 |
| `libreria pronta: False` | `chatbot_ai_sdk` 0.4.0rc2 `[auth]` |
| pytest sul PC: `VerifiedUser.__init__() missing ... 'client_id'` | nei test `VerifiedUser(sso=..., client_id=...)`, come la libreria vera |
| In QA targhe Warning e nel log `Server refuses SSL` | cluster Redshift in pausa: console → Redshift → Cluster, stato; si aspetta che torni *Available* |
| `127.0.0.1:8003` risponde 401 | giusto: si prova da `localhost:3000` |
| Targhe N/A `CONTROLLO_SPENTO` o Warning «non raggiungibile (Redshift)» in locale | `MACHINES_SOURCE=file` con `MACHINES_FILE`, o `diretta` con l'host di DBeaver |
| Avvio: `MACHINES_SOURCE=file ma c'è anche REDSHIFT_DATABASE` | in «CV v2» `"REDSHIFT_DATABASE": ""` |
| Frontend `Not Found`, 404 su `flow/start` | rotte vecchie mancanti: Aggiornare copia `app_backend.py` |
| «Completed with Errors» con 0 Error | una parte non controllata (modello senza risposta): rifare |
| Tanti `FONTE_ASSENTE` o «Manuale non ancora caricato» | manuali non ingestionati: grande ingestion |
| Test con `WinError 1314`; `PermissionError [WinError 5]` | nei test solo copie; l'antivirus: il codice riprova |
| Copilot rifiuta un file o un comando | esclusione su `data/`: lo lancia l'utente |

## 8. Migliorie tecniche

Quello che chiede il cliente è in `FUNZIONALITA_FUTURE.md`. Qui il resto, in ordine (5 = serve per la produzione … 1 = forse):

| Sigla | Cosa | Imp. | Quando |
|---|---|:-:|---|
| MG73 | grande ingestion civile (classe dell'acido, schede con materiale, M4-M6, task SPM delle schede) e le correzioni della sezione 11 | 5 | per ultima, prima della produzione |
| MG42 | EJ200: 30 copie cieche (MG92) | 5 | prima della produzione |
| MG62 | `kb-check` nell'ingestion: una conoscenza rotta non si pubblica | 4 | con l'ingestion |
| MG140 | tempo massimo dalla lettura della stampa; thread EJ200 non fermabile; tetto di token della lettura | 3 | in QA |
| MG52 | una fonte per ogni coppia manuale-task della nota in testata | 3 | in QA |
| MG50 | DR senza serial: le recommendation da decidere con le persone | 3 | in QA |
| MG63 | prova ombra: la v2 riceve una copia delle richieste della v1 | 3 | in QA |
| MG57 | numeri e classi della descrizione confrontati dal codice, anche nei civili | 3 | dopo MG73 |
| MG89 | codici SP.ORIG. EJ200 (0 su 11 nelle RDR): trovarli o non controllarli | 3 | dopo la produzione |
| MG94 | regole proposte dal modello, provate a 0 $ con `eval rigioca` | 3 | dopo la produzione |
| MG70 | cicli veri con esito atteso riga per riga | 2 | in QA |
| MG65, MG106, MG107 | ciclo da tabella; tornate senza attesa; sessioni con ricerca più corte | 2 | dopo la produzione |

**Scartate:** MG21, MG22, MG25, MG59 (stessi errori, costo più alto); MG28, MG29 (perdono errori o
danno falsi); MG48, MG153 (nessun caso, l'Error della v1 era falso); MG51, MG64, MG98 (il
frontend non cambia); MG66-MG68, MG72 (non servono); MG90 (errori noti EJ200 non si chiedono);
MG131 (la classe sta nel manuale motore: falsi avvisi).

## 9. v1 contro v2

**Cancelli.** QA: tutto ✅ tranne `kb-check` dopo la grande ingestion. EJ200 in QA: copie cieche
6 su 7 (servono 30), un esperto sugli ERRATO. Produzione: QA con MOS, DR e targhe vere, un
esperto su 5-10 risultati (0 falsi, almeno 80% trovati), avvisi per ciclo ≤ 5 (oggi 2,2-3,4).

| Aspetto | v1 | v2 |
|---|---|---|
| Falsi errori sulle stampe giuste | 6 | 0 |
| Errori trovati sui 14 cicli (19 operazioni) | 15 | 16 (manca la classe dell'acido: documento) |
| Prova di ogni errore | testo libero | frase del manuale ritrovata dal codice |
| Cosa non ha controllato | non lo dice | `[non controllabile]` e `[da guardare]` |
| Lingue | solo inglese | italiano e inglese, dal codice |
| Stampe lette | 10/14 (si ferma sui DR senza serial) | 14/14 |
| Redshift che non risponde | targa saltata in silenzio | Warning |
| Costo e tempo | non misurati | 0,007-0,013 $, 14 s |
| Avvisi per ciclo | 1-2 | 2,2-3,4 |

**Dal frontend (3-12 → 11-12):** la v1 dà Error falsi dove la v2 ha ragione (grana 500, attacco
…110-033 «non esiste», targa della presa in carico, «op.10» nel collaudo eventuale, aree
«contraddittorie» della combinata); la v2 trova numeri, limiti al contrario e frasi diverse
tra le lingue che la v1 non vede. Dove la v1 è meglio: suggerisce il task o la scheda giusti
(stadio 5 050: scheda dell'FPI del pezzo intero con il task locale, MG152). Nessuna delle due
vede una frase che manca in una lingua.

## 10. Validazioni in QA

Per ogni ciclo l'utente manda le foto della stampa e delle righe del risultato, e dice se la stampa è giusta o con errori messi.
Claude aggiorna la riga di quel ciclo: qui resta solo **l'ultima prova** di ognuno.

**Civili**

| Ciclo | Rip. | Ultima | Error v2 | Veri trovati | Falsi | Da sapere |
|---|---|---|:-:|:-:|:-:|---|
| `e9b74c84` MOS st.6, con errori | A3 | 22-12, 18:36 | 3 | 3 su 3 | 0 | 025 numero e task, 040 azione; la v1 ne aveva 4, 1 falso |
| `3896…` MOS st.6, con errori | A1 | 11-12 | 6 | 7 su 7 | 0 | la v1 perde 010 e 050 |
| `f355dc3c` MOS st.7, con errori | A1 | 11-12 | 5 | 6 su 8, più 1 Warning | 0 | «rugosità» solo nella frase dei numeri |
| stadio 7, con errori | A1 | 22-12, 18:27 | 5 | 010, 030, 040, 050 | 0 | 050 Op. Warning: valore solo in inglese |
| stadio 7, giusta | A1 | 22-12, 18:52 | 0 | — | 0 | 010 a volte «non basta» |
| stadio 6, giusta | A1 | 22-12, 18:26 | 0 | — | 0 | «Validation Passed» |
| stadio 6, giusta | B1 | 11-12 | 0 | — | 0 | — |
| stadio 5 | A1 | 22-12, 18:49 | 0 | — | 0 | 060 cita il manuale di un altro motore: Warning giusto |
| `04ecaabe` MOS st.7, giusta | A1 | 11-12 | 0 | — | 0 | la v1 1 falso (040) |
| `737dec71` DR, condition 2 | A6 | 11-12 | 1 | 1 su 1 (060) | 0 | serial non scelto: 2 pale con la stessa condition |
| DR st.7, S/N dato, condition 2 | A9 | 11-12 | 1 | 060 (lente) | 0 | 010 «non basta» |

**EJ200** (deploy del 23-12): 0 Error in tutti e sei, nessun falso

| Ciclo | Ultima | Warning che restano, tutti giusti |
|---|---|---|
| A3 | 23-12, 11:16 | issue 01 della RDR citata, c'è la 02 |
| C3 | 23-12, 10:43 | manca una RI; 020 e 035 OK dal disegno |
| D1 | 23-12, 10:47 | manuale OEM; RI con un numero incerto; targhe 010 e 035 |
| C1 | 23-12, 10:47 | manuale OEM e RI; targhe 010 e 060 |
| C2 | 23-12, 10:48 | come C1; 005 METODO 1 contro 2 |
| supporto cuscinetto | 23-12, 11:16 | manuale OEM e RI; RN 09 citata, c'è la 15; targa 010 |

**Da controllare a mano** (dove guardare):
- EJ200 A3: cosa cambia nella issue 02 della RDR; limiti della raccordatura (020, 040); schede
  `PG …`; attacco chimico della 050; marcatura della 070 nel documento dei codici.
- Stadio 5 A1: 030 l'SPM `…350-002` (0,05 mm dopo la macchina); 040 `…110-033` gamma TiAl classe
  I; 050 la scheda del penetrante (`…230-001` o `…230-002`); 060 il subtask `…220-001`.
- `04ecaabe`: 010 figura 801 (4/2/2); 050 ispezione `…200-801` e `…230-002`.

**Documenti che mancano:**

| Documento | Visto in | Stato |
|---|---|---|
| M4, M5, M6; un capitolo di M3; 3 task di M1 | piano MG73 | da ingestionare |
| Manuale motore st.6: REPAIR 001 (sezione 31); task `…220-265`, `…220-267`, `…200-268`; SPM `…340-031` | stadio 6 | da cercare |
| Manuale motore st.5: testo del subtask `…220-001` (c'è solo il titolo) | stadio 5 060 | da reingestionare |
| Documento della classe dell'acido | 2 errori noti non trovati | da cercare |
| DT delle operazioni (non su S3) | 050/070 di molti cicli | li carica l'utente con la validazione (lavaggio) |
| Dettagli tecnici dell'officina; checklist del collaudo finale | stadio 5 010; `e9b74c84` 060 | restano a mano |

## 11. Da correggere nell'indice (con MG73)

- Task falsi: un «TASK …» a inizio riga dentro un rimando apre un task (5 su 28; corretti
  nell'ingestion, da ricontrollare alla prossima); un task SPM (capitolo 70) citato in un manuale
  motore diventa un task di quel file (la v2 cerca prima nell'SPM).
- Titoli come `72-00-01 REPAIR 001` non registrati (la v2 li trova nel testo); righe
  `… Repair 002` degli elenchi «Referenced Procedures» prese per il task (MG147).
- Targa `90` con lettere rovinate; voci RDR «OTHER» e nomi dei manuali (`aliases.json`).
- Schede FPI GENX livello 3: si distinguono solo dal campo `treatment` («LOCAL REMOVER» o no).

## 12. Le stampe viste

- MOS e DR: testata a ogni pagina, tabella ad asterischi, manuale nel piè di pagina («RIP: …
  OEM: …»), banner `*** C O N T I N U A ***`; una stampa DR scrive «D.R. CASE #…» e «APPLY ON
  S/N …», mai la condition; righe modificate a mano in fondo al PDF.
- Ciclo combinato (MG120): `RIPARAZIONI : A2A4`, numero nuovo con sotto quello d'origine.
- Pale LPT: il terzo gruppo del task dice lo stadio (31 = stadio 6, 32 = stadio 7).
- «Operazione eventuale» (025, 035): si annulla se non c'è metallo in rilievo; il collaudo della
  035 riguarda la 025. «Op.10» è sbagliato quando la 010 è la NOTE (cicli kaizen e A4).
- M1, raccordatura: attacco `…110-033` e `…110-034` classe I; FPI spot `…230-002` classe D;
  L e W almeno 10 volte la profondità. SPM, metallo in rilievo `…350-029`: «120 grit or finer»,
  la grana 500 va bene. Gamma TiAl: l'SPM dell'attacco lo tratta a parte.
- Errori noti per impronta: `eval/errori-noti.yaml`.
