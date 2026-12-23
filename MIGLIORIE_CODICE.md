# Migliorie del codice (proposte, non fatte)

Interventi grandi, rischiosi o che cambiano il comportamento, trovati nella pulizia del codice.
Nessuno è già nel programma. **Misurato** = provato qui, con AWS e modello finti. **Stima** = non
misurato: va controllato in QA. Le migliorie chieste dal cliente restano in
`docs/FUNZIONALITA_FUTURE.md`.

## Le 5 più convenienti

| # | Miglioria | Perché | Impegno |
|---|---|---|---|
| 1 | Trascrizione delle scansioni compatibile con Haiku 5.5 | oggi manda `temperature`, che i modelli nuovi non accettano: le pagine scansionate possono fallire tutte | 2 ore + 1 prova |
| 2 | Tempi massimi e un solo client per ogni servizio AWS | una rete bloccata può tenere fermo un pezzo di validazione per minuti | mezza giornata |
| 3 | Controlli automatici a ogni push (CI) | oggi i controlli girano solo se qualcuno li lancia | 2 ore |
| 4 | Tetto alla memoria dei file caricati | le richieste in attesa tengono già tutti i file in RAM | 1 giorno |
| 5 | Metriche e allarmi | un guasto in produzione oggi lo segnala l'utente | 1 giorno |

## 1. Affidabilità

### 1.1 Trascrizione compatibile con Haiku 5.5
- **Problema:** `ingest/transcribe.py`, `BedrockPageTranscriber.transcribe` manda `temperature: 0`.
  La guida di passaggio a Haiku 5.5 dice di togliere `temperature`, `top_p` e `top_k` [1]. Se
  `agent.transcribe_model` è Haiku 5.5, ogni scansione può uscire «non si è potuto trascrivere».
- **Soluzione:** togliere `temperature`; se resta un modello vecchio, mandarla solo a quello.
- **Beneficio:** le scansioni si leggono (oggi non lo sappiamo: con Bedrock vero non è provato qui).
- **Rischi:** con un modello vecchio la trascrizione può cambiare un po' da una volta all'altra.
- **Impegno:** 2 ore. **Priorità:** alta, prima di usare le scansioni in produzione.
- **Successo:** un PDF scansionato in QA dà «pagine trascritte N» e nessun `ValidationException`.

### 1.2 Tempi massimi e client AWS unici
- **Problema:** hanno i tempi di fabbrica di boto3 (60 secondi per tentativo [2], **misurato** sulla
  versione installata, più i nuovi tentativi): la trascrizione (`make_transcriber`, un client per
  profilo), `redshift-data`, Secrets Manager e CloudWatch (`app_backend.py`). In
  `services/redshift.py`, `fetch_with_data_api` conta solo le attese (60 s), non il tempo delle
  chiamate, e allo scadere lascia la query accesa.
- **Soluzione:** una funzione sola che crea i client con `Config` (connessione 5 s, lettura 30 s,
  120 s per il modello); tempo contato con l'orologio; `cancel_statement` [3] allo scadere.
- **Beneficio:** un guasto di rete diventa un WARNING in secondi, non in minuti (**stima**).
- **Rischi:** un tempo troppo corto fa fallire chiamate lente ma buone; `cancel_statement` vuole un
  permesso in più. **Impegno:** mezza giornata. **Priorità:** alta.
- **Successo:** con un servizio finto che non risponde, la validazione finisce entro il limite scelto.

### 1.3 Nuovi tentativi dentro il tempo del ciclo
- **Problema:** `agent/runner.py`, `_run_one`: l'attesa prima di riprovare non guarda `deadline`,
  quindi si può aspettare per niente; tutte le sessioni respinte insieme riprovano insieme.
- **Soluzione:** non aspettare oltre `deadline`; aggiungere un po' di caso all'attesa.
- **Beneficio:** meno `ERRORE_TECNICO` quando Bedrock limita le richieste (**stima**).
- **Rischi:** bassi. **Impegno:** 2 ore. **Priorità:** media.
- **Successo:** nel log meno righe «si riprova» per ciclo, a parità di carico.

### 1.4 Ricerca del modello nei manuali senza blocchi
- **Problema:** `agent/direct_session.py`, `run_grep` esegue l'espressione scritta dal modello. Una
  annidata raddoppia il tempo a ogni carattere (**misurato**: 0,38 s su 22 caratteri, 1,41 s su 24)
  e `re` non si può fermare: resterebbe fermo tutto il servizio.
- **Soluzione:** rifiutare le ripetizioni annidate, oppure la libreria `regex` con tempo massimo.
- **Rischi:** rifiutare un'espressione buona (il modello ne scrive un'altra). **Impegno:** 3 ore.
  **Priorità:** media (mai visto succedere). **Successo:** un test con l'espressione cattiva finisce
  in meno di 1 secondo.

### 1.5 Pulizia dei testi EJ200 fuori dal ciclo principale
- **Problema:** `api/runner.py`, `_validate`: dopo l'ultima validazione `clean()` cancella le cartelle
  nel thread che serve tutte le richieste, tenendo il lock. Se la richiesta si annulla durante
  `uploaded_knowledge` (`kb/uploaded.py`) la cartella temporanea resta.
- **Soluzione:** pulire in un thread con un lock asincrono; creare la cartella dentro un contesto che
  la cancella sempre.
- **Beneficio:** nessuna pausa per gli altri utenti; nessun testo EJ200 dimenticato sul disco.
- **Rischi:** medi: è codice con più validazioni insieme. **Impegno:** 1 giorno.
  **Priorità:** media. **Successo:** un test annulla la richiesta a metà e la cartella non c'è più.

### 1.6 Memorie senza limite
- **Problema:** crescono finché il servizio è acceso `OriginalPdfs._rows` (`ingest/originals.py`),
  `Ej200KnowledgeBase._elsewhere` (`kb/ej200.py`), `IndexedKnowledgeBase._from_text` (`kb/memory.py`).
- **Soluzione:** un numero massimo di voci, togliendo le più vecchie. Prima misurare: può bastare il
  riavvio a ogni pubblicazione.
- **Rischi:** bassi. **Impegno:** 3 ore. **Priorità:** bassa.
- **Successo:** memoria stabile dopo 200 validazioni con `cycle-validation carico`.

### 1.7 Errori da dire meglio
- `kb/ej200.py`, `_read_text`: un testo non UTF-8 esce come errore interno, non come documento
  illeggibile. `kb/published.py`, `current` e `preload`: disco pieno non spiegato.
- `kb/ej200.py`, `_issue_key`: le issue con sole lettere valgono tutte uguali, quindi «la più nuova» è
  a caso. **Serve una risposta:** le issue a lettere esistono davvero nei manuali?
- `evaluation/ej200_local.py`, `remove_leftovers`: due `prova-ej200` insieme sullo stesso PC, la
  seconda cancella i testi della prima.
- `evaluation/trials.py`: il report scrive «il limite è 2 minuti», il codice usa 10 (`MAX_CYCLE_MS`).
- **Rischi:** bassi. **Impegno:** 1 giorno in tutto. **Priorità:** media. **Successo:** un test per caso.

### 1.8 Copie di sicurezza
- **Problema:** su S3 stanno chat, feedback, conoscenza pubblicata e `current.json`. Dal codice non si
  vede se il bucket tiene le versioni vecchie.
- **Soluzione:** controllare che il versioning sia acceso e provare una volta il ripristino di
  `current.json` alla versione prima. **Beneficio:** si torna indietro in minuti.
- **Rischi:** nessuno sul codice; un po' di spazio in più. **Impegno:** 2 ore con chi gestisce AWS.
  **Priorità:** media, prima della produzione. **Successo:** ripristino provato e scritto.

## 2. Parallelizzazione e memoria

### 2.1 Tetto alla memoria dei caricamenti
- **Problema:** `app_backend.py` legge tutti i file (`read_uploads`, fino a 300 MB per ognuno dei 3
  campi) **prima** di aspettare il turno (`validation_slots`), e la fila non ha un massimo.
  **Misurato:** 4 richieste in attesa con 60 MB ciascuna tengono 252 MB.
- **Soluzione:** aspettare il turno prima di leggere i file (FastAPI li tiene già su disco) e
  rispondere 503 oltre N richieste in fila.
- **Beneficio:** memoria legata alle validazioni in corso, non a quelle in fila.
- **Rischi:** la rotta risponde in un modo nuovo (503): va detto al frontend. **Impegno:** 1 giorno.
  **Priorità:** alta. **Successo:** nella stessa misura le richieste in fila non fanno
  crescere la memoria.

### 2.2 Cartellini e data module scansionati, più file insieme
- **Problema:** `pipeline.py`, `_read_sheets` e `_read_modules` leggono un file alla volta. Con il
  testo sono millisecondi; con le scansioni ogni file aspetta il modello.
- **Operazioni e dipendenze:** la lettura dei file è indipendente; il collegamento alle operazioni
  viene dopo, nell'ordine dei file. I data module aspettano i cartellini (servono i codici citati).
- **Soluzione:** leggere i file insieme, al massimo `transcribe_concurrency` (4) pagine in tutto, poi
  collegarli nell'ordine di oggi.
- **Beneficio:** con 4 cartellini scansionati circa un quarto del tempo (**stima**).
- **Rischi:** più richieste insieme a Bedrock; ordine delle note da tenere. **Impegno:** 1 giorno.
  **Priorità:** media, solo se i cartellini arrivano scansionati. **Successo:** tempo del passo
  «lettura» prima e dopo, note identiche.

Il resto va già bene: 12 sessioni insieme per ciclo, documenti letti in parallelo, pagine a 4 a 4.

## 3. Modello e costi

Costo di oggi: 0,007-0,013 $ e circa 14 secondi per ciclo (dato delle prove in QA). Mille cicli costano
7-13 $: **non conviene lavorare per spendere meno**, conviene solo per qualità e tempo.

| Tema | Giudizio |
|---|---|
| Scelta del modello | Haiku per i controlli va bene. Sonnet solo se `campagna` trova più errori: costa circa 20 volte (listino Anthropic: 2 $ e 10 $ contro 0,10 $ e 0,50 $ per milione di token [4]; Bedrock ha un listino suo) |
| Cache dei prompt | c'è già su strumenti, istruzioni e storia (`direct_session.py`). Il minimo è 512 token per Haiku 5.5 e 4.096 per Haiku 4.5 [5]: con il 4.5 le istruzioni da sole forse non si salvano. Controllare «cache» nel report |
| Raggruppare le chiamate (batch) | no: costa la metà ma risponde anche dopo ore, e l'utente aspetta. Buono solo per prove notturne su molti cicli |
| Lunghezza dei prompt | no: sono già corti (circa 2.000 caratteri) |

### 3.1 Limite di spesa
- **Problema:** passi e nuovi tentativi hanno un massimo, la spesa no. Una richiesta ripetuta da un
  programma impazzito non si ferma. **Soluzione:** avviso di AWS Budgets su Bedrock e un massimo di
  sessioni per ciclo nelle impostazioni. **Rischi:** un ciclo enorme si ferma prima della fine.
  **Impegno:** 3 ore. **Priorità:** media. **Successo:** avviso di prova ricevuto.

### 3.2 Qualità a ogni cambio di modello o prompt
- **Problema:** `campagna` e il gruppo nascosto ci sono, ma si lanciano a mano. **Soluzione:** regola
  fissa: nessun cambio di modello o prompt senza un `campagna` salvato. **Rischi:** nessuno.
  **Impegno:** 1 ora più il costo della prova. **Priorità:** alta quando si cambia modello.
  **Successo:** ogni cambio ha i numeri prima e dopo (errori trovati, falsi errori).

## 4. Controlli automatici, dipendenze, monitoraggio

### 4.1 CI
- **Problema:** nessun controllo automatico nel repository. `uv.lock` aveva un'impronta sbagliata e
  l'installazione pulita falliva: nessuno se n'era accorto.
- **Soluzione:** GitHub Actions a ogni push: `uv build sdk_finto --wheel -o vendor`, `uv sync`, ruff,
  mypy, test, e la costruzione dell'immagine Docker. Nessun deploy.
- **Beneficio:** errori visti in 2-3 minuti (**stima**; qui i test durano 23 s, **misurato**).
- **Rischi:** consuma i minuti del piano GitHub. **Impegno:** 2 ore. **Priorità:** alta.
  **Successo:** una prova con un test rotto diventa rossa.

### 4.2 Librerie e avvisi di sicurezza
- **Misurato (23-12, dati di PyPI):** su 54 librerie una sola ha un avviso, `pillow` 13.0.0
  (GHSA-rr9w-vmjp-9cg9, senza versione corretta): riguarda `ImageMath`, che il programma non usa.
- **Soluzione:** controllo mensile e aggiornamento a gruppi (FastAPI, uvicorn, boto3, anthropic,
  python-multipart hanno versioni più nuove). **Rischi:** le stesse versioni servono sul PC aziendale.
  **Impegno:** 2 ore al mese. **Priorità:** media. **Successo:** nessun avviso che ci riguarda.

### 4.3 Metriche e allarmi
- **Problema:** CloudWatch è spento (`ENABLE_CLOUDWATCH_METRICS`) e manda solo costo e richieste.
- **Soluzione:** accenderlo; aggiungere durata, `ERRORE_TECNICO`, attesa in fila; allarmi su Redshift
  irraggiungibile e su più del 10% di errori tecnici. **Rischi:** permesso `PutMetricData`; mai
  codici nelle metriche. **Impegno:** 1 giorno. **Priorità:** alta, prima della produzione.
  **Successo:** un guasto finto fa arrivare l'avviso in 5 minuti.

### 4.4 Test in parallelo
- `pytest-xdist` 3.9.0 porterebbe i test da 23 a circa 8 secondi (**stima** su 4 processori). È una
  libreria in più anche sul PC aziendale. **Rischi:** bassi. **Impegno:** 1 ora. **Priorità:** bassa.
  **Successo:** stessi test, metà del tempo.

## 5. Architettura e tecnologie

- **`kb/structured.py`** e i rami con `layout` in `kb/ej200.py` li usano solo i test: nel servizio le
  targhe arrivano da fuori. Da togliere se si conferma che non servono. **Rischi:** bassi.
  **Impegno:** 3 ore. **Priorità:** bassa. **Successo:** test e servizio uguali con meno codice.
- **File molto lunghi:** `evaluation/trials.py`, `checks/operation.py`, `checks/technical_sheet.py`.
  Dividerli solo quando ci si lavora: da soli non danno niente. **Priorità:** bassa.
- **Un processo solo per contenitore:** va bene, perché le memorie sono per processo. Per più carico
  meglio più contenitori che più worker.
- **Da non cambiare:** FastAPI, Pydantic, pypdfium2, boto3, gunicorn. Python 3.14 è ancora mantenuto
  (3.14.11 a dicembre 2026 [6]) ed è quello dell'immagine: tutta la suite passa lì (**misurato**). La
  versione senza GIL è supportata ma facoltativa [6]: qui si aspetta la rete, non il processore.
  Database, code di messaggi o ricerca per somiglianza non servono: il codice sa già dove cercare.

## Ordine di implementazione

1. 1.1 trascrizione (una prova in QA dice subito se serve).
2. 4.1 CI, così il resto è protetto.
3. 1.2 tempi massimi, 1.3 nuovi tentativi, 1.4 ricerca.
4. 2.1 memoria dei caricamenti (avvisare il frontend).
5. 4.3 metriche, 3.1 limite di spesa, 1.8 copie: prima della produzione.
6. 1.7 errori, 1.5 pulizia, 2.2 scansioni insieme.
7. 1.6 memorie, 4.2 librerie, 4.4 test in parallelo, 5 codice non usato.

## Fonti (viste il 23-12-2026)

Le pagine di AWS e Anthropic sono state lette dai risultati della ricerca, non aperte per intero:
prima di fare 1.1 e di scegliere un modello conviene rileggerle.

1. <https://platform.claude.com/docs/en/models/haiku-5-5/migration-guide>
2. <https://docs.aws.amazon.com/botocore/latest/reference/config.html>
3. <https://docs.aws.amazon.com/redshift-data/latest/APIReference/API_CancelStatement.html>
4. <https://platform.claude.com/docs/en/about-claude/pricing>
5. <https://docs.aws.amazon.com/bedrock/latest/userguide/prompt-caching.html>
6. <https://blog.python.org/2026/12/python-3153-31411/>, <https://docs.python.org/3/whatsnew/3.14.html>
