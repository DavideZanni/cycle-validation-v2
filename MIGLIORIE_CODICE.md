# Migliorie del codice

Interventi grandi, rischiosi o che cambiano il comportamento, trovati nelle pulizie del 24 e del 25-12. Sono solo
proposte: quelle già fatte stanno nel paragrafo «Già fatte». I percorsi partono da `validazione/`, quando non c'è
scritto altro. **Misurato** = provato qui, con AWS e modello finti. **Stima** = non misurato: va controllato in QA.
**Letto nel codice** = visto, non provato. Le migliorie chieste dal cliente restano in
`validazione/docs/FUNZIONALITA_FUTURE.md`.

## Le 5 più convenienti

| # | Miglioria | Perché | Impegno |
|---|---|---|---|
| 1 | Controllare chi vede il repository (4.1) | le regole lo vogliono privato | 5 minuti |
| 2 | Metriche e allarmi (4.3) | un guasto in produzione oggi lo segnala l'utente | 1 giorno |
| 3 | Limite di spesa (3.1) | prima della produzione | 3 ore |
| 4 | Un tempo solo per tutta la richiesta (1.1) | oggi le scansioni possono superare il massimo del servizio | mezza giornata |
| 5 | Un massimo alle richieste in fila (2.1) | la fila può crescere senza fine | 2 ore, più il frontend |

## Già fatte

| Miglioria | Misurato |
|---|---|
| Scansioni: niente `temperature` ai modelli nuovi, spazio per il ragionamento | richiesta controllata con Bedrock finto; **manca la prova vera** |
| Tempi massimi AWS (`services/aws.py`), query di Redshift fermata allo scadere | con un servizio che non risponde: 20 s per Redshift e CloudWatch; prima 60 s per tentativo |
| Nuovi tentativi del modello: attese un po' a caso, mai oltre il tempo del ciclo | test |
| I file si leggono quando c'è posto | 4 richieste in fila da 60 MB: da 249 a 9 MB |
| MOS e DR scambiati: si continua con il tipo giusto | provati i 5 scambi dal servizio, con PDF inventati |
| Un file che non è un ciclo si rifiuta prima del modello | 0 $ invece di una lettura con il modello |
| DT, data module e RN nel riquadro sbagliato vanno al loro posto | 10 DT da 10 pagine: 0,16 s |
| Ricerche del modello che possono non finire: rifiutate | 6 espressioni cattive ferme subito, prima 1,4 s già su 24 caratteri |
| Richiesta annullata: i testi EJ200 si tolgono dal disco | test |
| PDF con una pagina rovinata: prima «Errore interno», e un DT così fermava tutto. Ora si dice la pagina | 1.500 PDF rovinati a caso: 0 errori interni (prima 124 letture su 800) |
| Testo di un manuale con caratteri non validi: si legge lo stesso | test |
| Controlli a ogni push (`.github/workflows/controlli.yml`) | stessi passi nello stesso contenitore: 55 s |
| 25-12: DT e data module scansionati, 4 pagine di un file insieme | 8 pagine con un modello finto da mezzo secondo: da 4,5 a 1,5 s |
| 25-12: i task della stessa famiglia SPM si cercano una volta per documento | su 2.900 righe: 392 ms la prima volta, poi meno di 0,1 (prima ogni volta) |
| 25-12: i valori di un documento restano in memoria anche con DT lunghi | 80 valori contro 800 KB di testo: da 164 a 0,3 ms |
| 25-12: generazione, l'Excel che non si può scrivere lo dice e non resta a metà | test |

La query si ferma davvero solo se il ruolo ha `redshift-data:CancelStatement`; senza, finisce da sola.

**Controllato e già a posto** (24-12): calcolo del programma 0,2 s su 160 operazioni, 125 pagine lette in 0,2 s; memoria
ferma, a parte i risultati tenuti per il riuso (al massimo 200); 8.390 richieste a caso alle altre rotte senza un errore
interno; 20.000 stampe e DT con righe rovinate senza un guasto; nessuna funzione inutilizzata; un solo avviso di sicurezza
su 66 librerie, su una funzione che non usiamo (4.2).

## 1. Affidabilità

### 1.1 Un tempo solo per tutta la richiesta
- **Problema (letto nel codice):** `pipeline.py`, `_with_less_time` toglie dai 480 secondi il tempo dei documenti
  caricati, ma non quello per trascrivere ciclo, DT e data module scansionati (`_read`, `_read_sheets`, `_read_modules`).
  Con tante scansioni si può passare il limite di 600 secondi di Gunicorn e il frontend resta senza risposta.
- **Soluzione:** contare i 480 secondi dall'inizio di `_arun_validation`. **Beneficio:** una risposta anche parziale, mai
  un errore muto. **Rischi:** con scansioni lunghe resta meno tempo ai controlli, quindi più WARNING «tempo finito»: per
  questo non è stata fatta nella pulizia. **Impegno:** mezza giornata. **Priorità:** alta se arrivano scansioni.
  **Successo:** trascrizione finta lenta, risposta sempre entro 500 secondi.

### 1.2 Chiamate al modello che continuano dopo il tempo massimo
- **Problema (letto nel codice):** `agent/direct_session.py`, `_boto_client`: una sessione si ferma a 90 secondi, ma la
  sua chiamata può restare aperta fino a 300 (il tempo della lettura del ciclo) e tiene occupato un thread.
- **Soluzione:** due client, uno da 300 secondi per la lettura del ciclo e uno da 90 per i controlli. AWS consiglia di
  regolare quel tempo a mano [7]. **Rischi:** bassi, un gruppo di connessioni in più. **Impegno:** 2 ore.
  **Priorità:** media. **Successo:** Bedrock finto che non risponde: nessun thread occupato dopo 100 secondi.

### 1.3 Due richieste uguali nello stesso momento
- **Problema (letto nel codice):** `api/runner.py`, `_run`: il risultato si riusa solo a validazione finita. Un doppio clic
  fa due validazioni e si paga due volte. **Soluzione:** la seconda aspetta la prima, con la stessa chiave.
- **Rischi:** medi: se la prima viene annullata, la seconda deve ripartire. **Impegno:** mezza giornata.
  **Priorità:** bassa (circa 0,01 $ a volta). **Successo:** 5 richieste uguali insieme, una sola validazione.

### 1.5 Pulizia dei testi EJ200 fuori dal ciclo principale
- **Problema:** `api/runner.py`, `_validate`: dopo l'ultima validazione `clean()` cancella le cartelle nel
  thread che serve tutte le richieste, tenendo il lock. Sono pochi file di testo: millisecondi.
- **Soluzione:** pulire in un thread con un lock asincrono. **Rischi:** medi: è codice con più
  validazioni insieme. **Impegno:** mezza giornata. **Priorità:** bassa. **Successo:** nessuna pausa misurabile.

### 1.6 Memorie senza limite
- **Problema:** crescono finché il servizio è acceso `OriginalPdfs._rows` (`ingest/originals.py`),
  `Ej200KnowledgeBase._elsewhere` (`kb/ej200.py`), `IndexedKnowledgeBase._from_text` (`kb/memory.py`).
- **Soluzione:** un numero massimo di voci, togliendo le più vecchie. Prima misurare: può bastare il
  riavvio a ogni pubblicazione.
- **Rischi:** bassi. **Impegno:** 3 ore. **Priorità:** bassa.
- **Successo:** memoria stabile dopo 200 validazioni con `cycle-validation carico`.

### 1.7 Errori da dire meglio
- `kb/published.py`, `current` e `preload`: disco pieno non spiegato.
- `kb/ej200.py`, `_issue_key`: le issue con sole lettere valgono tutte uguali, quindi «la più nuova» è
  a caso. **Serve una risposta:** le issue a lettere esistono davvero nei manuali?
- `evaluation/ej200_local.py`, `remove_leftovers`: due `prova-ej200` insieme sullo stesso PC, la
  seconda cancella i testi della prima.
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
- **Problema:** le pagine di un file vanno già al modello a 4 a 4, ma `pipeline.py`, `_read_sheets` e `_read_modules`
  leggono un file alla volta. Con il testo sono millisecondi; con le scansioni ogni file aspetta il modello.
- **Operazioni e dipendenze:** la lettura dei file è indipendente; il collegamento alle operazioni viene dopo,
  nell'ordine dei file. I data module aspettano i cartellini (servono i codici citati).
- **Soluzione:** leggere i file insieme, al massimo `transcribe_concurrency` (4) pagine in tutto, poi collegarli
  nell'ordine di oggi. **Beneficio:** con 4 cartellini di una pagina circa un quarto del tempo (**stima**).
- **Rischi:** più richieste insieme a Bedrock; ordine delle note da tenere. **Impegno:** 1 giorno. **Priorità:** media,
  solo se i cartellini arrivano scansionati. **Successo:** tempo della lettura prima e dopo, note identiche.

### 2.3 Tabelle con migliaia di linee
- **Problema (letto nel codice):** `ingest/table_cells.py`, `_box` guarda tutte le linee della pagina per ogni pezzo di
  testo. Su un DT normale non si nota; un disegno tecnico pieno di linee può costare secondi.
- **Soluzione:** ordinare le linee una volta e cercare solo vicino al punto. **Rischi:** medi: decide in che cella sta un
  testo. **Impegno:** mezza giornata. **Priorità:** bassa: prima serve un file vero lento. **Successo:** stesse celle
  su tutti i DT di prova, tempo sotto il secondo.

Il resto va già bene: 12 sessioni insieme per ciclo, documenti letti in parallelo.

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

## 4. Sicurezza, controlli automatici, dipendenze, monitoraggio

### 4.1 Chi vede il repository
- **Problema:** le regole lo vogliono privato dal 22-12: va controllato che lo sia davvero.
- **Soluzione:** GitHub → Settings → General → Danger Zone → Change visibility → Private. Lo fa solo l'utente.
- **Rischi:** da privato i controlli a ogni push usano i minuti gratuiti di Actions. **Impegno:** 5 minuti.
  **Priorità:** massima. **Successo:** la pagina del repository dà «404» in una finestra anonima.

### 4.2 Librerie e avvisi di sicurezza
- **Misurato (23-12, dati di PyPI):** su 54 librerie una sola ha un avviso, `pillow` 13.0.0
  (GHSA-rr9w-vmjp-9cg9, senza versione corretta): riguarda `ImageMath`, che il programma non usa.
- **Rifatto il 25-12** su tutti e due i progetti: 86 librerie, sempre e solo quell'avviso.
- **Soluzione:** controllo mensile e aggiornamento a gruppi (FastAPI, uvicorn, boto3, anthropic,
  python-multipart e `uv` in `controlli.yml` hanno versioni più nuove; `actions/checkout@v7` è già l'ultima). **Rischi:** le stesse versioni servono sul PC aziendale.
  **Impegno:** 2 ore al mese. **Priorità:** media. **Successo:** nessun avviso che ci riguarda.

### 4.3 Metriche e allarmi
- **Problema:** CloudWatch è spento (`ENABLE_CLOUDWATCH_METRICS`) e manda solo costo e richieste.
- **Soluzione:** accenderlo; aggiungere durata, `ERRORE_TECNICO`, attesa in fila; allarmi su Redshift
  irraggiungibile e su più del 10% di errori tecnici. **Rischi:** permesso `PutMetricData`; mai
  codici nelle metriche. **Impegno:** 1 giorno. **Priorità:** alta, prima della produzione.
  **Successo:** un guasto finto fa arrivare l'avviso in 5 minuti.

### 4.4 Test in parallelo
- `pytest-xdist` porterebbe i test da circa 23 a circa 10 secondi (**misurato** con 4 gruppi lanciati insieme a mano). È una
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

- **`cli/company.py`, `export_machines`:** è la funzione più lunga (host, porta, SSL, utente). Dividerla solo con
  Redshift a portata di mano: qui non si può provare. **Impegno:** 2 ore. **Priorità:** bassa. **Successo:** `macchine`
  dà lo stesso numero di macchine dal PC.
- **Due resti da decidere:** il motivo `PUBBLICAZIONE_PARZIALE` (`domain/check.py`) non lo produce più nessuno, serve solo
  a rileggere i report vecchi; un test di `tests/test_pvrm320_report.py` si salta sempre, perché cerca file che stanno
  solo sul PC (`docs/Esempio*/trascrizione/atteso.json`). **Impegno:** 1 ora. **Priorità:** bassa. **Successo:** nessun
  test saltato, report vecchi ancora leggibili.

## 6. Generazione

- **Misurato:** una bozza intera costa circa 0,35 secondi e 0 $. Non serve renderla più veloce.
- **Qualità della bozza.** **Problema:** i test (`generazione/tests/`) dicono che il codice fa quello che ci si aspetta,
  non quanto la bozza somiglia al ciclo scritto da una persona. **Soluzione:** un comando che confronta la bozza
  con il ciclo vero della stessa RDR e dà solo conteggi: operazioni uguali, mancanti, di troppo. **Beneficio:** si sa
  quale regola di `generazione/config/operazioni.yaml` cambiare. **Rischi:** servono RDR e cicli veri, quindi il
  permesso (domanda G1). **Impegno:** 1 giorno. **Priorità:** alta dopo il permesso. **Successo:** un numero per ogni RDR.

## Ordine di implementazione

1. 4.1 visibilità del repository: subito.
2. Provare in QA una scansione (`validazione/docs/COPILOT.md`, passo 13): dice se 1.1 e 2.2 servono davvero.
3. 4.3 metriche, 3.1 limite di spesa, 1.1 tempo unico, 2.1 fila, 1.8 copie: prima della produzione.
4. 6 qualità della bozza, appena c'è il permesso.
5. 1.2 chiamate al modello, 1.7 errori, 2.2 scansioni insieme.
6. 1.3 richieste uguali, 1.5 pulizia, 1.6 memorie, 2.3 tabelle, 4.2 librerie, 4.4 test in parallelo, 5 resti.

## Fonti (viste il 23-12-2026; la 7 e le versioni delle librerie, da PyPI e GitHub, il 25-12)

Le pagine di AWS e Anthropic sono state lette dai risultati della ricerca, non aperte per intero:
prima di scegliere un modello conviene rileggerle.

1. <https://platform.claude.com/docs/en/models/haiku-5-5/migration-guide>
2. <https://docs.aws.amazon.com/botocore/latest/reference/config.html>
3. <https://docs.aws.amazon.com/redshift-data/latest/APIReference/API_CancelStatement.html>
4. <https://platform.claude.com/docs/en/about-claude/pricing>
5. <https://docs.aws.amazon.com/bedrock/latest/userguide/prompt-caching.html>
6. <https://blog.python.org/2026/12/python-3153-31411/>, <https://docs.python.org/3/whatsnew/3.14.html>
7. <https://repost.aws/knowledge-center/bedrock-large-model-read-timeouts>
