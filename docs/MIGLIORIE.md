# Migliorie

Una riga per miglioria. **Stato:** 🔶 in prova · ⬜ da fare. **Importanza:** 5 serve per la
produzione · 4 molto utile · 3 utile · 2 poco · 1 forse. Come si prova: `DOCUMENTAZIONE.md` 15.2;
la storia delle prove è in git.

**Latenza (regola dell'utente):** si confronta sempre il tempo per ciclo con la base; più del
10% in più si tiene solo se trova errori in più (oggi 14 s a ciclo sulle 14 stampe note, MG105).

## Da fare, in ordine

*subito* = sul PC, senza altre persone · *in QA* = servono i dati veri della QA o una persona
che guarda i risultati · *dopo la produzione* = non serve per partire.

| Sigla | Miglioria | Cosa fa | Stato | Imp. | Quando |
|---|---|---|:-:|:-:|---|
| MG99 | Messaggio del fuori tema prudente | quando MG45 rende WARNING un «fuori tema», la cella dice «Il manuale non tratta questa operazione, ma la descrizione ha un divieto o un limite: da guardare.» `[da guardare]`. Fatta: da vedere dal frontend | 🔶 | 3 | subito |
| MG113 | Fonti dalla riga NOTE | come la v1, una fonte per ogni «<manuale> TASK/SUBTASK <codice>» della riga NOTE (10 stampe su 14: manuale del motore e SPM; prima solo il manuale del piè di pagina, in 5 stampe con il task dell'SPM). Il task della testata di MG36 resta quello della nota in testata (con i task della riga NOTE: 4 falsi errori sulle 14). In più il tipo di operazione dalla nota in testata. Fatta (3-12): sulle 14 stampe le fonti sono quelle della v1, MG36 e l'integrità come prima. Cambiano i documenti dati al modello: manca la prova del piccolo | 🔶 | 4 | subito |
| MG114 | SP.ORIG. come la v1 | lo SP.ORIG. di un'operazione senza scheda è un task citato (colonna Task code) e si controlla, come la v1: 15 operazioni sulle 14 stampe, prima mai controllate (la v1 su queste dà diversi Error e Warning sul task code). Si legge anche sulla riga «ATTREZZATURA PREVISTA» (2 delle 15 prima si perdevano) e intero con manuale e sezione. Riga SCHEDA vuota: Warning che lo dice (deciso dall'utente il 3-12). Fatta (3-12): si prova con MG113 | 🔶 | 4 | subito |
| MG119 | Chat EJ200 come le legge il frontend | il frontend legge l'elenco in `sessions` e la chat in `session` (risposta di Copilot del 3-12); la v2 le dava senza quei nomi, quindi le chat EJ200 non si vedevano né si riaprivano. In più `file_key` (il PDF della chat) si perdeva. Fatta (3-12): si prova dal frontend | 🔶 | 3 | subito |
| MG121 | Task con la virgola nel controllo di lettura | la stampa scrive «TASK 72-00-00, INSPECTION 001» e il task letto è senza virgola: il controllo di lettura non lo ritrovava e la 140 del ciclo «errori da kaizen» aveva «Valore non ritrovato nel PDF» (4-12). Nei codici le virgole non contano più. Fatta (4-12): si riprova dal frontend | 🔶 | 3 | subito |
| MG122 | Riferimento «ESM <sezione>, CLEANING 001» | «SE NECESSARIO PULIRE LA PALA. RIFERIMENTO ESM 72-00-00, CLEANING 001» non ha la parola TASK: il modello non riceveva la pulizia del manuale (090 e 130 del ciclo «errori da kaizen»: «il manuale non basta»). Fatta (4-12): la parte del manuale nominata con sezione, tipo e numero si cerca nei manuali delle fonti e va al modello (se non c'è, nessun avviso); «TASK <sezione>, CLEANING 001» si legge intero. Da provare dal frontend | 🔶 | 3 | subito |
| MG123 | Task con la sola sezione: «incompleto» | il codice d'origine scritto con la sola sezione (060 del ciclo «errori da kaizen») dava «Non è nella conoscenza»; ora la cella dice «Task code incompleto: c'è solo la sezione …», come la v1. Fatta (4-12): si vede dal frontend | 🔶 | 2 | subito |
| MG124 | Rimando a un'altra operazione | la descrizione dice «i difetti identificati in op.10», ma la 010 è la riga NOTE e l'identificazione è la 020 (060 e 070 del ciclo «errori da kaizen»; la v1 lo segnala). Fatta (4-12), senza modello: ogni «op.NN» / «operazione NN» deve essere un'operazione del ciclo e non una riga NOTE, se no Warning «da guardare» nella colonna Operazione. Sulle 14 stampe note «op.10» va sempre a una 010 vera: nessun avviso nuovo. Diventa Error se l'utente conferma che è un errore vero | 🔶 | 3 | subito |
| MG125 | Modello anche con il task non trovato | se un task citato manca (060 del ciclo «errori da kaizen», task con la sola sezione) l'operazione non andava al modello; la v1 la confronta con la fonte. Fatta (4-12): se una fonte collegata ha il suo task nel manuale, il modello confronta con quel testo e sa che il task manca; l'avviso sul task resta. Si spegne con `compare_without_task: false`. Da provare: piccolo e frontend | 🔶 | 3 | subito |
| MG126 | Codice d'origine accanto alla scheda | lo SP.ORIG. accanto alla scheda era ERRATO solo se il manuale aveva task della stessa famiglia; la v1 dice nella colonna Scheda che i codici d'origine della 100 e della 110 (ciclo «errori da kaizen») non esistono. Fatta (4-12): se il codice completo non è nella conoscenza, avviso nella colonna Scheda (un OK diventa Warning, a un Error si aggiunge «Inoltre: …»). Da provare: piccolo e frontend; con la conoscenza incompleta (MG73) può dare avvisi in più | 🔶 | 2 | in QA |
| MG127 | Il task della scheda al modello | 100 e 110 del ciclo «errori da kaizen» dal frontend: «il manuale non basta», perché il modello riceveva solo la riparazione e non il task SPM scritto accanto alla scheda (attacco chimico, liquidi penetranti). Fatta (4-12): con la scheda, il task SP.ORIG. va al modello se si trova. Sul PC (`leggi --testi`, 4-12): i task SPM della 100 e della 110 non sono nella conoscenza, quindi niente cambia finché non arriva la grande ingestion (MG73) | 🔶 | 3 | subito |
| MG128 | Task con la sezione: il pezzo più lungo | `leggi --testi` sul ciclo «errori da kaizen» (4-12): la REPAIR 005 della fonte arriva al modello con 21 righe (la «pagina introduttiva») e la CLEANING 001 con 1 riga (solo il titolo), perché si prende il primo file del manuale che ha il titolo. Fatta (4-12): per i task con la sezione si prende il pezzo più lungo tra tutti i file del manuale; alle 12:13 ancora 21 righe e 1 riga, perché il pezzo si chiudeva al primo task con il codice completo: ora i task della stessa sezione e del gruppo del tipo (1xx pulizia, 2xx ispezione, 3xx riparazione) fanno parte del pezzo. Provata (12:27): REPAIR 005 393 righe; la CLEANING 001 resta di 1 riga (serve vedere il manuale: COPILOT passo C) | 🔶 | 4 | subito |
| MG129 | Task con la sola sezione: «da guardare» | frontend del ciclo «errori da kaizen» (4-12, 12:21): nella 060 «Task code incompleto» era un Warning «[non controllabile]», ma è un errore della stampa che la v2 vede da sola (`CONTROLLI.md`, punto 6). Fatta (4-12): si mostra «[da guardare]» e conta tra i dubbi da guardare. Si vede dal frontend | 🔶 | 1 | subito |
| MG130 | «Il manuale non basta» che cambia da una prova all'altra | ciclo «errori da kaizen» (4-12): la 020 e la 160 (collaudo finale con un modulo interno) passano tra OK, N/A e «il manuale non basta» nelle prove delle 12:21, 12:28 e 14:16. Idea: rifare una volta la sessione prima di dare il Warning, come la conferma degli ERRATO (costa una sessione in più per queste operazioni). Da decidere con l'utente | ⬜ | 2 | dopo |
| MG131 | Classe scritta nel ciclo che non c'è nel task della scheda | ciclo A1 (4-12): la 040 dice «etchant class I», lo SP.ORIG è il …110-033, il cui testo elenca solo le classi A-H (lo dice la nota del modello, ma l'esito è OK); nel ciclo A4 la stessa operazione ha SP.ORIG …110-034. Idea: se la descrizione nomina una classe (reagente, penetrante) e il testo del task SP.ORIG non la contiene, Warning «da guardare» nella colonna Scheda. Dopo la foto di M1 (16:02) la classe I sta nel task del manuale motore, non nello SP.ORIG: la regola darebbe un falso avviso. Probabile da scartare | ⬜ | 2 | dopo |
| MG132 | DR dal frontend senza serial e condition | il frontend tiene spento Confirm con i campi vuoti. Fatta (4-12): `-` (anche `0`, `x`, `na`, `n/a`, `nd`) al posto del serial o della condition vale «non indicato»; il serial si prende dalla stampa («APPLY ON S/N …») | ✅ | 2 | subito |
| MG108 | Tabella delle macchine in QA | dal PC funziona la tabella della query di DBeaver, diversa da quella che la v2 trova nel codice della v1 (e che `qa` mette in QA): capire quale usa davvero la v1 | ⬜ | 5 | prima della QA |
| MG93 | Civili «solo italiano» | una misura per EJ200 (variante `solo_italiano`): 22 su 45 e 15 su 31 stabili, 0 falsi errori. Restano falsi OK sulle 060 («superiore a 4X» contro «not to exceed 4X») e sulle 010 con tre numeri cambiati nell'italiano (MG57) | 🔶 | 4 | subito |
| MG42 | EJ200 sul PC | `prova-ej200`: 3 stampe su 3, 0 errati, copie cieche 6 su 7. Si chiude con almeno 30 copie cieche (MG92) e le fonti che mancano su S3 | 🔶 | 5 | subito |
| MG52 | Fonte della nota | una fonte per ogni coppia manuale-task della nota in testata, come la v1. Sulle 14 stampe nessuna nota ha più di un task: si rivede con i cicli della QA. Le coppie della riga NOTE: MG113 | ⬜ | 3 | in QA |
| MG50 | DR senza serial | procedura DR dal «D.R. CASE #» (fatto); le recommendation restano da decidere con le persone | 🔶 | 3 | in QA |
| MG70 | Casi aziendali rivisti | cicli veri con esito atteso riga per riga | ⬜ | 2 | in QA |
| MG63 | Prova ombra in QA | la v2 riceve una copia delle richieste della v1 e si confrontano | ⬜ | 3 | in QA |
| MG65 | Ciclo dai dati strutturati | il ciclo da una tabella invece che dal PDF | ⬜ | 2 | dopo la produzione |
| MG106 | Tornate senza attesa | la seconda ricerca (MG45) e le conferme degli ERRATO partono appena finisce la sessione della propria operazione, senza aspettare tutta la prima tornata. Misura (2-12, 2 prove `base_12`): ci sono solo in 1-2 cicli su 14 (4,8-12,3 s); toglierebbe circa 1 s a ciclo in media, fino a 12 s su un ciclo lento | ⬜ | 2 | dopo la produzione |
| MG107 | Sessioni con ricerca più corte | la prima tornata dura quanto la sua sessione più lenta: 6-18 s (mediana 8,5 s), è quasi tutto il ciclo. Le più lente sono quelle che cercano nel manuale con tanti passi. Prima si misura quale sessione è la più lenta e con quanti passi, poi si prova a darle il testo giusto nel primo messaggio | ⬜ | 2 | dopo la produzione |

## Più avanti

| Sigla | Miglioria | Cosa fa | Stato | Imp. | Quando |
|---|---|---|:-:|:-:|---|
| MG73 | Grande ingestion e correzioni dell'indice | tutti i documenti civili (anche classe dell'acido, schede con materiale, M4, M5, M6); insieme le correzioni dell'indice di MEMORIA sezione 10 | ⬜ | 5 | prima della QA, per ultima |
| MG57 | Numeri contro il manuale | numeri e classi della descrizione confrontati dal codice con il task. Dopo MG73 (con la conoscenza incompleta rischia falsi errori); serve per EJ200 (MG93) | ⬜ | 3 | in QA |
| MG62 | `kb-check` nell'ingestion | una conoscenza rotta non si pubblica mai; si fa in knowledge-index | ⬜ | 4 | dopo la produzione |
| MG89 | Codici SP.ORIG. EJ200 | 0 su 11 nelle RDR: capire in quale documento stanno, o non controllarli | ⬜ | 3 | dopo la produzione |
| MG94 | Giro di miglioramento automatico | idea da Harness²: il modello propone varianti di regole, ognuna provata a 0 $ con `eval rigioca`, con le copie cieche come guardia. Mai su EJ200 | ⬜ | 3 | dopo la produzione |

## Fatte

| Sigla | Miglioria | Cosa fa | Risultato |
|---|---|---|---|
| MG01 | Ricerca nel manuale sbloccata | il controllo delle sessioni non blocca lo strumento di risposta | |
| MG02 | Targa sconosciuta | targa che non c'è da nessuna parte: WARNING, non ERRATO | |
| MG03 | Tempi massimi | 90 s per sessione, 300 s per leggere il PDF | |
| MG04 | Prova con il modello vero | `eval chiamata-diretta`: una domanda finta a Bedrock | |
| MG05 | DR letto dal parser | anche il DR senza modello | |
| MG06 | Ragionamento ridotto | `low` nei controlli, `high` nella lettura | −30% di costo, stessi errori |
| MG07 | Pagine in parallelo | trascrizione di 4 pagine alla volta | |
| MG08 | Task mancante senza modello | task citato che il manuale non ha: WARNING subito, 0 $ | |
| MG09 | Conoscenza all'avvio | un file non valido ferma il servizio prima di validare | |
| MG10 | Pulizia del servizio | codice inutile tolto, mypy strict | |
| MG11 | Voci incerte | `DATO_INCERTO` su targa, scheda o fonte | |
| MG12 | Scheda per motore | trattamento controllato solo per la famiglia del motore | |
| MG13 | Task dei DR | cercati nei manuali citati dall'operazione | |
| MG14 | Documento LEAP intero | come contesto quando la fonte non ha task | da vedere su un LEAP vero |
| MG15 | Conferma degli errori | un ERRATO del modello si rifà con 2 sessioni | toglie gli ERRATO instabili |
| MG16 | Regole DR della v1 | `Accept as is` e `Reject` ERRATO; serial e condition facoltativi | |
| MG17 | Risposta per il frontend | stesso payload della v1 | |
| MG18 | Stampe modificate a mano | righe rimesse in ordine, «OPERAZIONE EVENTUALE», serial in più forme | |
| MG19 | Comandi di prova | `confronta`, `leggi --struttura`, `macchine` | |
| MG20 | Accesso come la v1 | login e permessi dalla libreria della v1 | |
| MG23 | Lingue separate | italiano e inglese confrontati col manuale uno alla volta | |
| MG24 | Elementi uno per uno | la descrizione scomposta in valori, limiti, divieti, materiali | |
| MG26 | Misura delle prove | campagne, copie cieche, prove non valide, ricalcolo | |
| MG27 | Numeri tra le lingue | conversioni e codici | |
| MG30 | Procedura della DR | nei DR la deroga va al modello con i task | |
| MG31 | Scheda mancante | processo speciale senza scheda: avviso, mai ERRATO | regola decisa con l'utente |
| MG32 | Sezione d'ispezione | nelle ispezioni anche il capitolo d'ispezione del motore | |
| MG33 | Lingue tra loro, stretta | il modello cerca solo negazioni e limiti al contrario | |
| MG34 | Fuori tema | N/A spiegato invece di WARNING | |
| MG35 | Due tipi di WARNING | `[da guardare]` e `[non controllabile]` | |
| MG36 | Task contro testata | ERRATO dal codice | |
| MG37 | Due macchine | ERRATO dal codice | |
| MG38 | Limiti su più pagine | limiti della 010 cambiati in una lingua, anche su pagine diverse | |
| MG39 | 2900 documenti | cache per documento | avvio 4,2 s |
| MG40 | Scheda coerente | altro motore, altro materiale, scheda o task inesistenti: ERRATO | +4 errori stabili sul piccolo, +5 sul grande |
| MG41 | «Almeno N» | «almeno 4» contro «più di 4» non è un errore | −2 falsi errori |
| MG43 | Domanda P13 | un errore vero (targa) e due falsi errori del codice | tolti da MG78 |
| MG44 | EJ200 rotta non ferma il civile | si spegne solo EJ200 | |
| MG45 | Fuori tema prudente | mai N/A con un limite o una negazione nella descrizione: WARNING | |
| MG47 | Azione diversa tra le lingue | rimuovere, raccordare, sostituire…; un'azione in una condizione non conta | |
| MG49 | Errori più stabili | | non serve: tutti gli errori noti 3 prove su 3 |
| MG53 | Tempo massimo della validazione | 480 s per le sessioni di un ciclo | |
| MG54 | Chiamata diretta a Bedrock | niente Claude Code per ogni sessione | costo −37%, tempo −55%, stessi errori |
| MG55 | Più operazioni insieme | le lingue di 8 operazioni in una sessione | costo −45%, tempo −50% |
| MG56 | Cache di Bedrock | istruzioni, strumenti e storia in cache | |
| MG58 | Risultato già calcolato | stesso PDF e stessa conoscenza: risposta subito e 0 $ | |
| MG60 | Macchine attive dal PC | host, porta e database di DBeaver con l'utente del secret della v1 (`macchine --host`, valori in `data/pc.env`); «CV v2» con `MACHINES_SOURCE=file`. In servizio `diretta` come la v1 | 3269 macchine; collegamento 0,3 s, lettura 0,2 s (3-12) |
| MG61 | Ingestion guidata | il comando `manuali` mette in classifica i manuali che servono | 31 cicli: 6 manuali, 3 mancano, 2 con task mancanti |
| MG69 | Python 3.14 | Aggiornare scrive `.python-version` con `3.14` | niente più `$env:UV_PYTHON` |
| MG75 | Limiti al contrario tra le lingue | dal codice | prima il modello 3-4 volte su 6 |
| MG76 | Lo stesso DR | un altro «D.R. CASE #» è ERRATO `DR_DIVERSO` | |
| MG77 | Riga accanto a «continua» | il parser non butta più la descrizione | |
| MG78 | Rimandi | «operazione 70» contro «figura 903» non è un numero cambiato | −2 falsi errori |
| MG79 | Prova senza modello | `eval senza-modello`, 0 $ | il codice da solo: 41 su 45 e 31 su 31 |
| MG80 | Test sulle 14 stampe vere | le regole del codice a ogni `pytest` | |
| MG81 | Massimo contro minimo | anche senza numero, dal codice | |
| MG82 | Motivo degli ERRATO in più | accanto a ogni ERRATO da verificare | |
| MG83 | Meno avvisi | regola finale `fonte_assente_una_volta` | grande 8,9 → 5,3 WARNING per ciclo |
| MG84 | Banco di prova | `eval banco` sulle 14 stampe | 290 su 292, 0 falsi allarmi |
| MG85 | Metriche di controllo | falsi OK, mancati come WARNING o N/A, esiti decisi | |
| MG86 | Date e limiti ripetuti | trovati dal banco | |
| MG87 | Falsi OK sulle copie cieche | regola finale `parola_limite_contro_citazione` | falsi OK 0,7 → 0,3 a prova |
| MG88 | EJ200 dal frontend in locale | testi EJ200 su disco solo durante la validazione, niente transcript | 5 validazioni riuscite (1-12); nessun file rimasto (3-12) |
| MG91 | Codice quasi uguale | fonte EJ200 a un carattere da un codice del catalogo: «Forse intendevi …?» `[da guardare]` | 2 fonti su 3 della stampa da 26 |
| MG92 | Copie cieche EJ200 | `prova-ej200 --copie-cieche` | 7 copie: 6 trovate, 1 da guardare, 0 sfuggite |
| MG95 | «Scheda mancante» meno rumorosa | non scatta nella riga NOTE, nelle precauzioni, per rivestimento o lubrificante nei controlli | 14 stampe giuste: 7 avvisi → 0 |
| MG96 | Spiegazione pulita | senza pezzi della chiamata allo strumento né percorsi interi | |
| MG97 | Messaggi corti nel frontend | titolo per motivo, una frase intera di perché, la riga del manuale negli ERRATO; testo intero solo nel report | |
| MG100 | Fuori tema prudente più stretto | il «non» delle precauzioni non fa scattare MG45 | 2 operazioni diventano N/A, nessun errore noto toccato |
| MG101 | Dettagli d'officina | mancano solo dettagli d'officina: OK con la citazione e «Da guardare a mano: …» | dentro MG102 |
| MG102 | Dettagli e valori | come MG101, anche per un valore che il manuale non scrive; un valore diverso resta ERRATO | stessi errori, 0 falsi, WARNING per ciclo 3,7 → 2,2 (piccolo) |
| MG103 | Limite contro la riga citata | regola finale `limite_contro_citazione`; «sino (a)» è un massimo | 0 falsi errori; solo italiano: falsi OK 11,0 → 9,7 |
| MG104 | Pulizia del codice | tolti SDK, esperimenti finiti, conoscenza remota, impostazioni delle prove (ora codice fisso); comandi in `cli/` | stesse richieste al modello, tutti i test verdi |
| MG105 | Velocità: più sessioni insieme | 12 sessioni del modello insieme per ciclo invece di 6 (il 99% del tempo è nelle sessioni) | 8 prove (2-12): sempre 28 errori su 28, 0 falsi, 0 errori tecnici, stesso costo; 16,7 → 13,7 s a ciclo (−18%); rifatta il 3-12: 28 su 28, 13,6-14,7 s. Dove va il tempo: `eval tempi` |
| MG109 | Redshift che non risponde | dopo un errore di lettura delle macchine si riprova dopo 60 s: prima ogni operazione del ciclo riaspettava il collegamento (fino a 20 s) | test; nel log i tempi di ogni lettura e di ogni validazione (3-12) |
| MG110 | Servizio come gli altri servizi | `app_backend.py` e `requirements.txt` accanto al Dockerfile, `api_utils/` con i file degli altri servizi (anche `logger.py` ed `ec2_to_s3.py`), risposte dichiarate, dipendenze `==` con hash, worker `uvicorn-worker` | stesse risposte (98 su 98) e stessa velocità (2-12) |
| MG111 | Chat come la v1 | elenco, apertura, salvataggio e cancellazione delle chat civili rispondono come la v1 (`{"sessions": [...]}`…): prima il frontend vedeva sempre «No conversations yet» | test; da provare dal frontend (3-12) |
| MG112 | Testi corti nel frontend | il perché in una frase sola fino a 120 caratteri, la frase del manuale fino a 80, la descrizione dell'operazione fino a circa 150 (scelta dell'utente: i testi riempivano lo schermo) | test; da vedere dal frontend (3-12) |
| MG115 | SPM: tutta la famiglia del task | il ciclo cita una parte dell'SPM (introduzione o controlli), ma i limiti stanno in un'altra (lo spessore nella procedura): al modello va tutta la famiglia del task nello stesso documento | dal frontend (3-12): sul lubrificante originale 025 e 040 OK, i micron non sono più «da guardare» |
| MG116 | Scheda e targa: avvisi separati | targa e scheda di un'operazione hanno ognuna il suo avviso (MG83 le univa) | dal frontend: la 030 del lubrificante ha l'avviso nella colonna Scheda |
| MG117 | SPM: i task vicini che ci stanno | famiglia SPM più lunga del limite: si aggiungono uno alla volta i task vicini (prima la procedura) finché il testo resta entro 120 righe; `leggi --testi` dice quante righe riceve il modello | «mg117» sul piccolo: 28 su 28, mai visti 2 su 4, 0 falsi, 0,24 $; frontend come MG115 |
| MG118 | SPM: la famiglia solo se ci sta | la famiglia si allarga solo finché l'operazione resta nel messaggio con gli altri testi; se i task citati da soli non ci stanno, si allarga tutta | la 065 del lubrificante sta nel messaggio (147 su 150); «mg118» come «mg117», 0,22 $ |
| MG120 | Ciclo combinato | il parser legge la stampa del ciclo combinato (altro programma in testata): numero nuovo, riparazione dal numero d'origine (`010/A4`), separatori `=`, `MODELLO`, scheda senza due punti, fonti dalla riga NOTE «TASK … DEL MANUALE …», task «… INSPECTION 001» per intero, numero d'origine non scambiato per un'operazione | dal frontend (3-12): prima «Validation Failed», ora «Validation Passed» con 15 operazioni, fonti A2 e A4, schede e task letti; la v1 ne mostra 13 e legge a metà il task della 065 |

## Scartate

| Sigla | Miglioria | Perché |
|---|---|---|
| MG21 | Altre impostazioni (più ragionamento, meno conferme, testo più lungo, più concorrenza) | stessi errori, costo più alto |
| MG22 | Sonnet | stessi errori di Haiku, 12 volte il costo |
| MG25 | Seconda ricerca | stessi errori, 2 volte il costo |
| MG28 | Definizioni generali dell'SPM | perde errori |
| MG29 | Lingue tra loro, larga | molti errori in più ma 11-13 falsi errori |
| MG46 | Materiale tra le lingue | lo vede già il modello quando confronta le lingue |
| MG48 | Task di un altro stadio | nessun caso nei cicli provati: tolta (MG104) |
| MG51 | Frontend con i due WARNING | il frontend non si può far cambiare |
| MG59 | Testo del manuale una volta sola | nessun risparmio rispetto a MG54 |
| MG64 | Validazione in coda | serve una schermata nuova nel frontend |
| MG66 | Prove dentro AWS | le prove si fanno dal PC |
| MG67 | Feedback come caso di prova | non serve all'utente |
| MG68 | OpenSearch come riserva | l'utente non lo vuole |
| MG71 | Varianti proposte dal modello | unita a MG94 |
| MG72 | Golden in parallelo | il comando `golden` non c'è più (MG104) |
| MG74 | Indice (knowledge-index) | unita a MG73 |
| MG90 | Errori noti EJ200 | l'elenco non si può chiedere: EJ200 si misura con le copie cieche e MG93 |
| MG98 | Descrizione su due righe | il frontend mostra l'a capo come uno spazio |
