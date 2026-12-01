# Memoria del progetto

I fatti da sapere prima di lavorare con l'utente: dove siamo, PC aziendale, servizi, regole,
problemi già visti, decisioni prese. Claude la legge prima di ogni lavoro e la aggiorna quando
impara qualcosa di nuovo. È corta di proposito: il diario completo (prove, foto, ragionamenti
giorno per giorno fino al 30-11-2026) sta nella cronologia di git di questo file.

Come funziona il programma: `DOCUMENTAZIONE.md`. Cosa fare sul PC: `COPILOT.md`. Migliorie:
`MIGLIORIE.md`. Confronto con la v1: `V1_CONTRO_V2.md`.

---

## 1. Dove siamo (30-11-2026)

**L'utente presenta la v2 verso metà dicembre.** Messaggio per la presentazione: nella v1 «OK»
vuol dire «non ho visto contraddizioni»; nella v2 vuol dire «ho controllato e la frase citata
l'ha ritrovata il programma nel manuale». Dove il manuale non dice niente, la v2 lo dice invece
di scrivere OK.

| | MOS | DR | EJ200 |
|---|---|---|---|
| Provata su | 14 stampe note + i cicli veri del grande + copie cieche | negli stessi insiemi | 3 stampe finte, solo `prova-ej200` |
| Errori trovati | 42-43 su 45 (piccolo), 31 su 31 (grande) | inclusi | copie cieche 6 su 7, 0 sfuggite; manca l'elenco degli errori |
| Falsi errori | 0 | 0 | 0 (su poche operazioni) |
| Costo, tempo a ciclo | 0,006-0,010 $, 10-13 s | uguale | 0,012 $, 16-22 s |
| Conoscenza | di prova: mancano M4, M5, la classe dell'acido (grande ingestion) | come MOS | campione QA di 47 documenti; alcune fonti non sono su S3 |
| Giudizio | funziona ed è misurata | funziona ed è misurata (meno confronti con la v1) | funziona, non ancora misurata |

**Fatto:** esperimenti sui civili finiti, versione finale salvata sul ramo aziendale (28-11);
EJ200 sul PC con conoscenza QA e copie cieche (29-11); prime prove dal frontend in locale (MOS
A3 e A1, 27-11). **30-11, frontend, prova 1, c5ff3cd6:** «Completed with Errors», 1 errore,
28 s: 040 ERRATO (38 → 58 tra le lingue) e 030 «Scheda mancante» come previsto; le altre
operazioni N/A «Niente da confrontare» o WARNING non controllabili. Visti due difetti: la
spiegazione della 005 conteneva pezzi della risposta del modello e il percorso del file con la
cartella dell'utente (corretto, MG96: rifatta alle 15:28, spiegazione pulita, stesso risultato); 3 «Scheda mancante» in più (005 riga NOTE, 040, 065 per
«coatings» in una nota: MG95). Poi, su richiesta dell'utente, messaggi corti nel frontend (MG97: titolo, perché, prova; italiano; a capo da verificare nella cella e nel CSV).
Dopo la prova l'utente ha scelto D e A: fatte (30-11 sera). MG95: «Scheda mancante» non scatta
più nella riga NOTE, nelle precauzioni («non danneggiare i coatings», «not required») e per
rivestimento o lubrificante nelle ispezioni; sulle 14 stampe giuste 7 avvisi → 0, la 030 resta
(20 processi speciali su 20 senza scheda danno l'avviso). Gli avvisi per ciclo di
`V1_CONTRO_V2.md` scendono di circa 0,5 sul piccolo: si misura alla prossima campagna. B e C
non fatte (scelta dell'utente). **30-11 15:57, frontend, stessa stampa:** 1 errore (040), una
sola «Manca la scheda» (030): MG95 verificata. Il frontend mostra l'a capo come uno spazio
(messaggi e descrizione: sparito anche ` / ` tra le lingue) e il CSV mette le celle su più
righe: `LINE_BREAK` è diventato uno spazio, la descrizione torna con ` / `, MG98 scartata. Rifatta alle
16:23: va bene (descrizione con ` / `, messaggi su una riga; passando sopra una cella il frontend
mostra il testo intero). Restano 3 WARNING «Il manuale non basta»: 025 e 065 sono «fuori tema»
del modello trasformati in WARNING da MG45 per un «non» che non è un limite tecnico («non
devono essere verniciate», «non danneggiare»); 030 è `non_verificabile`: il task tratta la
stessa lavorazione ma non nomina i dettagli d'officina (provini, facce del dovetail).
L'utente ha scelto (30-11 sera): MG100 fatta (le precauzioni non fanno scattare MG45: 025 e 065
→ N/A); MG101 pronta come variante `dettagli_officina` (OK con la citazione e «Da guardare a
mano: …»; idea dell'utente, con il limite deciso insieme: OK solo con la frase del manuale
ritrovata dal programma). **In attesa:** stessa prova dal frontend (MG100) e campagna
`base_oggi` contro `dettagli_officina` e `dettagli_e_valori` (COPILOT «Domani», punto 1). MG101
entra nella base solo con 0 falsi errori, falsi OK non più alti e meno WARNING. MG102
(`dettagli_e_valori`, idea dell'utente: verde con la nota anche quando il manuale non scrive un
numero, come il raggio) si misura nella stessa campagna; Claude aveva consigliato il giallo con
la stessa nota per i numeri (nessuno legge le note sui verdi, il ciclo risulta «Passed»), si
decide con i falsi OK. Un errore vero verde con la nota conta come falso OK.
**16:50, stessa stampa:** 1 errore (040), una «Manca la scheda» (030); 025 e 065 ancora
WARNING «Il manuale non basta» (da capire se mancava l'aggiornamento o se il modello ha detto
«non basta» invece di «non tratta»: MG100 copre solo il secondo); 030 OK e 005 WARNING (il
modello cambia tra una prova e l'altra). La finestra nera del frontend (passando sopra) mostra
lo stesso testo della cella: l'utente vuole il testo completo e non passa dal collega. Scelta B
(30-11): il perché sempre con frasi intere, mai «…» (`fit` in `report/messages.py`).
**17:08, dopo l'aggiornamento:** 1 errore (040), una «Manca la scheda» (030), 025 Info N/A
(MG100 verificata), niente «…»; 065 ancora WARNING (il modello ha detto «non basta»); 005 e 030
OK. Gli N/A (Task Code e Scheda vuoti, TM spento in locale, 4 operazioni di logistica
«Niente da confrontare») vanno bene: l'utente li lascia così.
**Deciso dall'utente (30-11 sera):** non si chiede niente al collega del frontend né a chi ha dato
le stampe EJ200; si lavora solo sui nostri file. Niente messaggi al collega, niente elenco degli
errori EJ200 (MG90 scartata): EJ200 si misura con le copie cieche (MG42) e con MG93. Migliorie
riordinate (MIGLIORIE.md, con la sezione nuova «Più avanti»); la grande ingestion per ultima.

**30-11 notte, fatte per la campagna del 1-12** (scelta dell'utente: tutto insieme, poi QA):
MG99 (titolo del fuori tema prudente, `[da guardare]`), MG93 (variante `solo_italiano`), MG61
(classifica nel comando `manuali`), MG69 (Aggiornare scrive `.python-version` 3.14). MG52 non
fatta: sulle 14 stampe nessuna nota ha più di un task, non si misura (si rivede in QA).

**Campagna MG101/MG102 finita (1-12, 00:20, 18 prove, 4,23 $):** MG102 (`dettagli_e_valori`,
con MG101) nella base. Piccolo: 43 su 45 stabili come `base_oggi`, 0 falsi errori, falsi OK 0,
WARNING per ciclo 2,2 contro 3,7, 0,0072 $ contro 0,0068 $, 10 s contro 11 s. Grande: 31 su
31, 0 falsi, falsi OK 0, WARNING 3,4 contro 4,3, 0,0109 $ contro 0,0104 $, 14 s contro 15 s.
`dettagli_officina` da sola no (42 contro 43). Una volta su 3 un errore mancato è uscito N/A
invece di WARNING sul piccolo (base 0): da tenere d'occhio. Riferimento della campagna ora
`dettagli_e_valori` (MG93 gira sulla base nuova).

**MG93 fatta (1-12 mattina, 6 prove, 1,35 $):** con l'inglese tolto 22 su 45 e 15 su 31 stabili,
0 falsi errori, stesso tempo. 5 errori del piccolo sono solo nell'inglese (l'OK è giusto); 5
falsi OK veri a prova: le 060 «superiore a 4X» contro «not to exceed 4X» (737dec71, 477abec8,
ffadfe16) e le 010 con tre numeri cambiati nell'italiano (5ff17062, f355dc3c). Su EJ200 la v2
trova circa 6 errori su 10 di quelli visibili in italiano. MG103 nella base (1-12): sulla base
niente cambia; su solo italiano falsi OK a prova 11,0 → 9,7, 0 falsi errori (dopo aver letto
«sino» come massimo). Il modello spesso non cita la riga del 4X: lì non scatta.

**`prova-ej200` (1-12, 0,028 $):** 3 su 3 validate, 15 corretti, 0 errati; sulla stampa da 26
operazioni 2 fonti con «codice simile» (MG91). L'intestazione le contava tra i «non
controllabili»: corretto (`shown_kind`, conteggi come il frontend).

**Classifica dei manuali (MG61, 1-12, 31 cicli):** 6 manuali citati. M1 (20 cicli, 204
operazioni, 21 errori noti) c'è ma 3 task sono nel testo e non come titolo: è la correzione dei
titoli dell'indice (sezione 10, MG73). M2 completo (2 errori). M3 c'è ma 1 task non è nel testo
(manca il capitolo; 1 errore). M4, M5, M6 mancano del tutto e i PDF non sono sul PC (4 cicli,
46 operazioni, 0 errori noti): per la grande ingestion vanno presi. Elenco con i codici veri solo
sul PC (`runs/manuali-da-ingestionare.txt`).

**Latenza (regola dell'utente, 30-11 notte):** ogni miglioria si confronta anche sul tempo per
ciclo; non più del 10% sopra la base, se non trova errori in più (trade-off proporzionato).

**Pulizia del codice (MG104, 1-12 pomeriggio):** via SDK, esperimenti a casi rivisti, conoscenza
remota, impostazioni delle prove finite (ora codice fisso o tolte; le chiavi vecchie si ignorano,
`RETIRED_AGENT_KEYS`), varianti finite. Comandi in `src/cycle_validation/cli/` (un file per
gruppo). Casi sintetici in `tests/fixtures/casi`. Aggiornare controlla `pipeline.py` (non più
`cli.py`): un blocco Aggiornare vecchio dà `FERMO`.

**Da fare, in ordine** (COPILOT «Adesso»; dettagli in MIGLIORIE.md):

1. ✅ Aggiornare (MG102 nella base); ✅ Python senza `$env:UV_PYTHON` (MG69: 3.14 e Python 3.14.10);
2. ✅ campagna di MG93; ✅ classifica dei manuali (MG61); ✅ MG103 nella base;
   ✅ le 3 stampe EJ200 con `prova-ej200` (MG91 vista: «codice simile» su 2 fonti della stampa da 26);
3. Aggiornare dopo la pulizia (MG104) e MG88; prove dal frontend in locale, MOS, DR ed EJ200
   (COPILOT sezione 4, con le due righe di `launch.json` per EJ200; si vede anche MG99);
4. sistemare i cancelli e andare in QA: pull request verso `develop`,
   prova dal frontend QA (targhe vere), poi EJ200 in QA. La grande ingestion (MG73) per ultima:
   i cancelli di `V1_CONTRO_V2.md` con la grande ingestion vanno rivisti se si va in QA prima;
5. produzione quando i cancelli di `V1_CONTRO_V2.md` sono ✅.

**Quando c'è tempo:** guida agli unit test chiesta in azienda (per data scientist: Python,
backend del chatbot, forse frontend; Markdown o Word?); prompt della seconda guida allo studio,
ingestion e indice (COPILOT 6.1): la scrive Copilot,
con i valori veri, e resta solo sul PC dell'utente (fuori dalle cartelle git); a Claude arriva solo
l'appendice senza valori veri, per la sezione 10 di DOCUMENTAZIONE.md.

---

## 2. Come lavoriamo

| Chi | Fa | Non fa |
|---|---|---|
| **Claude** | codice, test, documenti nel repository personale, su `main`; blocchi di `COPILOT.md`; legge le foto | non entra nel PC, in AWS, nel frontend, nel repository aziendale |
| **L'utente** | lancia i blocchi sul PC, manda le foto, fa commit e push nel repository aziendale | non cambia il codice |
| **Copilot** | in **Ask**: legge il codice e lancia prove | non cambia il codice, non legge `data/` |

- **Come vuole le risposte l'utente:** italiano molto semplice; le cose da fare in ordine, ognuna
  con il paragrafo di `COPILOT.md`, *Deve uscire* e *Mandami*; documenti corti e diretti.
- **Repository aziendale:** la v2 in `app_cycle_validation_v2/` sul ramo
  `feature/cycle-validation-v2`; la v1 (`app_cycle_validation/`) non si tocca. Push solo
  dell'utente, mai `--force`.
- **Una correzione arriva sul PC:** Claude su `main` → Aggiornare (COPILOT 2.1) → prova → Salvare
  (2.2).
- **`COPILOT.md`:** blocchi PowerShell pronti (senza `$env:UV_PYTHON` dal 1-12), poi *Deve
  uscire* e *Mandami*; un blocco che può fare danni ha un controllo che scrive `FERMO`; le parti
  fatte si tolgono; niente `Read-Host` (incollato, prende una riga vuota); i codici veri non si
  scrivono nei blocchi, i comandi li leggono dai file sul PC.

---

## 3. Il PC aziendale e Copilot

- Windows 11, VS Code, **PowerShell 7**, `uv`, Python 3.14. Il `.python-version` del PC diceva
  3.13, da qui `$env:UV_PYTHON`; dal 30-11 sera (MG69) Aggiornare lo scrive con `3.14`: provato
  il 1-12 senza la variabile (Python 3.14.10), la riga è tolta dai blocchi. Il terminale deve finire con `app_cycle_validation_v2>`.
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
  Unica eccezione: una riga in `stato.yaml` del progetto dell'ingestion (D-140) scritta da
  Copilot su Agent, poi di nuovo Ask.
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
  dal secret `SECRET_NAME`, il database scritto nel codice della v1. **Dal PC non si raggiunge**
  (Data API: `AccessDeniedException`; diretta: `OperationalError`): in locale
  `MACHINES_SOURCE=nessuna`, in servizio `diretta` come la v1.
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
  impostazioni e legga la conoscenza v2 su S3; le targhe vere da Redshift.

---

## 6. EJ200

- **Regola aziendale:** documenti e output EJ200 restano su AWS EU. Nessuna copia della
  conoscenza EJ200 sul PC.
- **Sul PC solo `prova-ej200`** (autorizzazione scritta di chi decide sulla sicurezza, dal
  27-11): testi in una cartella temporanea cancellata alla fine, a schermo e nel riepilogo solo
  esiti, conteggi e numeri di operazione. Copilot non legge niente di EJ200.
- **EJ200 dal frontend in locale sì dal 1-12** (detto dall'utente: deve mostrare degli esempi e
  i file da mostrare in locale glieli hanno dati loro). Con MG88: testi su disco solo durante la
  validazione, poi cancellati; niente transcript. In `launch.json` di «CV v2»
  `EJ200_VALIDATION_ENABLED` `true` e `EJ200_KNOWLEDGE_POINTER` (lo stesso di `qa`).
- **Le stampe EJ200 delle prove sono cicli finti**, fatti apposta con errori (detto dall'utente
  il 28-11): si usano come le stampe civili (errori noti per impronta, metriche), ma i codici
  veri non si scrivono mai (neanche i nomi dei file).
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

## 7. Regole sui dati (dell'utente, valgono sempre)

- **Mai scrivere** (repository, documenti, chat): nome del bucket, account, profilo AWS, host,
  nome utente Windows o matricola (sono nei percorsi delle foto), nomi di colleghi, nome
  dell'azienda o del repository aziendale, codici veri di manuali, numeri DR, serial o part
  number, codici di ciclo, contenuti EJ200. I manuali si chiamano M1…M6; le impronte di 8
  caratteri vanno bene.
- **Mai chiedere né guardare:** `runs/mutazioni/errori.yaml`, `data/errori-nascosti.yaml`, le
  stampe nascoste, i `report.md`, i `prestazioni.md` interi, i `transcripts`,
  `runs/manuali-da-ingestionare.txt` (di quello si fotografa solo lo schermo).
- **Nelle foto** possono comparire bucket, matricola, nomi: non si ripetono.
- **Prima di ogni commit:** `uv run pytest -q`, `ruff check`, `ruff format --check`, `mypy src`;
  nel diff niente numeri di 6 o più cifre (anche date scritte attaccate) né le sigle dei codici
  veri (le lettere G-E-K e T-E-C-P-R attaccate).
- **`docs/CONFRONTO_V1_14_CICLI.md`** ha i codici veri: il responsabile dell'utente ha permesso di
  tenerlo nel repository pubblico (27-11). È un dato: non si modifica. In tutto quello che scrive
  Claude restano impronte e numeri di operazione.
- **`DOCUMENTAZIONE.md`** si aggiorna nello stesso commit quando cambia il comportamento.
  **`GUIDA_STUDIO.pdf`** (e l'artifact) si rifà solo alla fine o quando l'utente la chiede
  (30-11 sera): è l'unico file che l'utente usa per studiare e deve ripetere tutta la
  documentazione. Ultima guida: 30-11 con MG97; mancano MG95 e i messaggi con lo spazio al posto dell'a capo.
- **Documenti corti e diretti** (deciso il 30-11): niente storia nei file; la storia è in git.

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
| Un blocco va avanti senza il file | righe incollate una alla volta | il comando dentro `if (…) { … }` sulla stessa riga |
| Un blocco Python si ferma su un modulo standard | un file omonimo nella cartella TEMP | cartella propria e `python -I` |
| `Read-Host` in un blocco incollato prende una riga vuota | il terminale legge la riga dopo | niente `Read-Host` |
| `ej200-manuali` fermo minuti | ricerca su tutto il bucket | `--cerca` obbligatorio |
| Tante chat con i nomi delle operazioni nel pannello di Claude in VS Code | l'Agent SDK salvava le sessioni | la v2 passa `--no-session-persistence` |
| Copilot rifiuta un file o un comando | esclusione su `data/` | lo lancia l'utente |
| Il bucket in una foto | `data/bucket.txt` aperto | non ripeterlo; chiudere il file |

---

## 9. Decisioni prese

**Regole del programma:**

- Task citato che il manuale non ha: WARNING `FONTE_ASSENTE` subito, senza modello.
- Task del capitolo 70 cercati prima nell'SPM.
- Targa che non c'è da nessuna parte: WARNING; ERRATO solo se è nei dati TM ma non attiva. La
  targa è la riga sopra nella colonna TARGA.
- `PG 300` è un codice di scheda a sé; spazi, trattini e maiuscole non contano.
- DR: `Accept as is` e `Reject` = ERRATO e ciclo fermo (regola della v1, confermata dall'utente);
  serial e condition facoltativi, il serial dalla stampa.
- **Scheda mancante** in un processo speciale: avviso «Scheda mancante», mai ERRATO (utente).
- **«Almeno 4» contro «più di 4»: non è un errore** (utente).
- Per i criteri d'ispezione vale il manuale del motore, non le definizioni generali dell'SPM
  (P7).
- La deroga D.R. vale più del manuale per quel pezzo.
- EJ200: fonti RDR, EF, RN; issue vecchia citata = WARNING, confronto con la issue citata;
  paragrafo citato mostrato, non verificato.
- Un guasto o un dato che manca dà WARNING, mai ERRATO; dove i dati non bastano, regola prudente.

**Scelte sul progetto:**

- Si lavora su `main`; un codice vero in un vecchio messaggio di commit resta (nessuna
  riscrittura della storia).
- Niente OpenSearch (utente).
- Niente altri manuali per le prove: il capitolo 70-23 dell'SPM, due REPAIR e M4 non si
  chiedono; la conoscenza del servizio viene dalla grande ingestion di tutti i documenti civili
  (con le schede LEAP di M5), scelta dall'utente. La v2 legge S3 e non scrive niente.
- Le migliorie si scelgono dagli errori **mai visti** (copie cieche, gruppo nascosto), non dagli
  errori noti, per non imparare la lista a memoria.
- Una miglioria che cambia solo il codice si prova senza modello, una regola finale con
  `eval rigioca`; la campagna solo se cambia il modello o il prompt.
- Configurazione della produzione (28-11): chiamata diretta, cache, lingue insieme, regole
  finali `fonte_assente_una_volta` e `parola_limite_contro_citazione`. Esperimenti civili chiusi.
- QA: prima le prove in locale dal frontend, poi la pull request verso `develop` quando lo dice
  l'utente; EJ200 acceso solo dopo che il civile funziona in QA.
- Il secret «di ambiente» della v1 si passa con `CV_ENV_SECRET` (in locale da `launch.json`, in
  servizio dal Dockerfile scritto da `qa`).
- Harness² (Google Research) non si usa così com'è; l'idea è MG94, per dopo.
- Documenti corti (30-11): la storia sta in git; `GUIDA_STUDIO.pdf` ripete la documentazione e si rifà solo alla fine o a richiesta.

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
