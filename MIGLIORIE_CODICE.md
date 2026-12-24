# Migliorie del codice

Interventi grandi, rischiosi o che cambiano il comportamento, trovati nella pulizia del codice.
Sono da fare, tranne quelle della prima tabella. **Misurato** = provato qui, con AWS e modello finti. **Stima** = non
misurato: va controllato in QA. Le migliorie chieste dal cliente restano in
`docs/FUNZIONALITA_FUTURE.md`.

## Fatte il 24-12-2026

| Miglioria | Misurato |
|---|---|
| Scansioni: niente `temperature` ai modelli nuovi, spazio per il ragionamento | richiesta controllata con Bedrock finto; **manca la prova vera** |
| Tempi massimi AWS (`services/aws.py`), query di Redshift fermata allo scadere | con un servizio che non risponde: 20 s per Redshift e CloudWatch; prima 60 s per tentativo |
| Nuovi tentativi del modello: attese un po' a caso, mai oltre il tempo del ciclo | test |
| I file si leggono quando c'è posto | 4 richieste in fila da 60 MB: da 249 a 9 MB |
| Controlli a ogni push (`.github/workflows/controlli.yml`) | stessi passi nello stesso contenitore: 55 s |

La query si ferma davvero solo se il ruolo ha `redshift-data:CancelStatement`; senza, finisce da sola.

## Le 5 più convenienti

| # | Miglioria | Perché | Impegno |
|---|---|---|---|
| 1 | Metriche e allarmi (4.3) | un guasto in produzione oggi lo segnala l'utente | 1 giorno |
| 2 | Ricerca del modello senza blocchi (1.4) | un'espressione cattiva fermerebbe tutto il servizio | 3 ore |
| 3 | Limite di spesa (3.1) | prima della produzione | vedi 3.1 |
| 4 | Un massimo alle richieste in fila (2.1) | la fila può crescere senza fine | 2 ore, più il frontend |
| 5 | Copie di sicurezza (1.8) | tornare indietro in minuti | 2 ore |

## 1. Affidabilità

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

### 2.1 Un massimo alle richieste in fila
- **Problema:** i file di chi aspetta stanno ormai su disco (vedi sopra), ma la fila non ha un massimo:
  con tante richieste insieme si riempie il disco del contenitore e chi è in fondo supera i 660 s
  del frontend.
- **Soluzione:** oltre N richieste in fila rispondere 503 «riprova tra poco».
- **Rischi:** una risposta nuova: prima va detto al collega del frontend. **Impegno:** 2 ore.
  **Priorità:** media, prima della produzione. **Successo:** con la fila piena la risposta arriva subito.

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

1. Provare in QA una scansione (`docs/COPILOT.md`, passo 12).
2. 1.4 ricerca.
3. 4.3 metriche, 3.1 limite di spesa, 1.8 copie, 2.1 fila: prima della produzione.
4. 1.7 errori, 1.5 pulizia, 2.2 scansioni insieme.
5. 1.6 memorie, 4.2 librerie, 4.4 test in parallelo, 5 codice non usato.

## Fonti (viste il 23-12-2026)

Le pagine di AWS e Anthropic sono state lette dai risultati della ricerca, non aperte per intero:
prima di scegliere un modello conviene rileggerle.

1. <https://platform.claude.com/docs/en/models/haiku-5-5/migration-guide>
2. <https://docs.aws.amazon.com/botocore/latest/reference/config.html>
3. <https://docs.aws.amazon.com/redshift-data/latest/APIReference/API_CancelStatement.html>
4. <https://platform.claude.com/docs/en/about-claude/pricing>
5. <https://docs.aws.amazon.com/bedrock/latest/userguide/prompt-caching.html>
6. <https://blog.python.org/2026/12/python-3153-31411/>, <https://docs.python.org/3/whatsnew/3.14.html>
