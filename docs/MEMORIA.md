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
| Costo, tempo a ciclo | 0,007-0,011 $, 10-14 s | uguale | 0,012 $, 16-22 s |
| Conoscenza | di prova: mancano M4, M5, M6 e la classe dell'acido (grande ingestion) | come MOS | campione QA di 47 documenti; alcune fonti non sono su S3 |
| Giudizio | funziona ed è misurata | funziona ed è misurata (meno confronti con la v1) | funziona, misurata solo con le copie cieche e «solo italiano» (MG93) |

**La base di oggi:** MG102 (verde con «Da guardare a mano: …» quando mancano solo dettagli
d'officina o un numero che il manuale non scrive), MG99, MG100, MG95, MG103 (limite contro la
riga citata, «sino (a)» è un massimo). Il codice è stato pulito il 1-12 (MG104): via SDK,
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
2. controllare che non restino testi EJ200 sul PC (COPILOT 1); prove dal frontend in locale, MOS, DR ed EJ200 (COPILOT sezione 4, con le due righe di
   `launch.json` per EJ200; si vedono anche MG99 e MG102);
3. sistemare i cancelli e andare in QA: pull request verso `develop`, prova dal frontend QA
   (targhe vere), poi EJ200 in QA. La grande ingestion (MG73) per ultima: i cancelli di
   `V1_CONTRO_V2.md` con la grande ingestion vanno rivisti se si va in QA prima;
4. produzione quando i cancelli di `V1_CONTRO_V2.md` sono ✅.

**Quando c'è tempo:** guida agli unit test chiesta in azienda (per data scientist: Python,
backend del chatbot, forse frontend; Markdown o Word?); prompt della seconda guida allo studio,
ingestion e indice (COPILOT 6.1): la scrive Copilot, con i valori veri, e resta solo sul PC
dell'utente (fuori dalle cartelle git); a Claude arriva solo l'appendice senza valori veri, per
la sezione 10 di DOCUMENTAZIONE.md.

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
  documentazione. Ultima guida: 30-11 con MG97; mancano MG95, i messaggi con lo spazio al posto
  dell'a capo, MG99-MG104 e MG88.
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
| Log della v2 all'avvio: `Impostazioni tolte, ignorate: …` | chiavi vecchie in `data/settings.yaml` | niente (si possono togliere a mano dal file) |
| Salvare: `FERMO: nell'ultimo commit ci sono file fuori…` con `.python-version` | il controllo del push non ammetteva il file che il blocco 1 mette in git | corretto il 1-12 (test in `test_copilot_blocks.py`): rilanciare solo il blocco 2 |
| `error: Failed to spawn: pytest` (`program not found`) | `uv run` lanciato fuori da `app_cycle_validation_v2` | `cd` nella cartella (COPILOT 0.2) e rilanciare il blocco |
| Un blocco va avanti senza il file | righe incollate una alla volta | il comando dentro `if (…) { … }` sulla stessa riga |
| Un blocco Python si ferma su un modulo standard | un file omonimo nella cartella TEMP | cartella propria e `python -I` |
| `Read-Host` in un blocco incollato prende una riga vuota | il terminale legge la riga dopo | niente `Read-Host` |
| `ej200-manuali` fermo minuti | ricerca su tutto il bucket | `--cerca` obbligatorio |
| Tante chat con i nomi delle operazioni nel pannello di Claude in VS Code | la vecchia sessione SDK salvava le chat | non succede più: la v2 chiama Bedrock direttamente (MG104) |
| Dal frontend EJ200 `upload … 501 Not Implemented` | `EJ200_VALIDATION_ENABLED` `false` in `launch.json` | le due righe di COPILOT sezione 4 (MG88) |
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
- Configurazione della produzione (1-12): chiamata diretta a Bedrock con cache, lingue insieme,
  MG102, regole finali `fonte_assente_una_volta`, `parola_limite_contro_citazione` e
  `limite_contro_citazione` (MG103). Esperimenti civili chiusi.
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
