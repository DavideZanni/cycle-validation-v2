# Migliorie

Una riga per miglioria. **Stato:** 🔶 fatta, da vedere · ⬜ da fare. **Importanza:** 5 serve per
la produzione … 1 forse. Come si prova: `DOCUMENTAZIONE.md` 15.2; la storia è in git.
**Regola dell'utente:** più del 10% di tempo per ciclo si tiene solo se trova errori in più.

## Da fare, in ordine

| Sigla | Miglioria | Cosa fa | Stato | Imp. | Quando |
|---|---|---|:-:|:-:|---|
| — | Da vedere dal frontend | MG99, MG111-MG114, MG119, MG121-MG129, MG132, MG133 (classe della scheda come la v1), MG134 (DR fermo: con quale condition si ripara), MG135 (DR fermo: riquadro giallo in alto come la v1), MG136 (materiale base diverso tra le lingue, dal codice), MG137 (DR `Accept as is` o `Reject`: riga DR in azzurro, niente «1 error», riquadro con testo neutro), MG138 (collaudo finale e verifica dei documenti «fuori tema», N/A e non «il manuale non basta»; 090 N/A 2 volte su 2 il 4-12), MG139 (guasti tecnici nel riquadro in alto come frasi con il numero dell'operazione, al massimo 3 righe), MG141 (DR: operazione con il task che manca, per esempio solo la sezione, confrontata con la procedura della D.R. invece di «fonte assente»; A6 030): codice fatto e provato con i test; MG124 diventa Error se l'utente conferma che «op.10» è un errore vero | 🔶 | 4 | adesso |
| MG147 | Task «REPAIR 00N» trovato in un elenco di rimandi | un task scritto con la sezione si apre su ogni riga che comincia con il codice, anche in «Referenced Procedures» di un altro file: il 7-12 (B2, pale stadio 6) «REPAIR 002» è risultato trovato (fonte OK, al modello le righe 29-74 dell'ispezione) mentre il file del REPAIR 002 non è nella conoscenza; lo stesso per «INSPECTION 001» dentro il REPAIR 004. Correzione: il manuale scrive «TASK <codice completo> (<sezione>, REPAIR 002)»: si passa dal codice completo; senza, la riga deve essere seguita dai TASK/SUBTASK della stessa sezione, non da altri rimandi. Falso «trovato»: il contrario del messaggio della v2. **Fatta (7-12)**, con i test; da vedere sul ciclo delle pale stadio 6 | 🔶 | 5 | in QA |
| MG142 | Task «inesistente» con il manuale a metà | se il task della fonte (il REPAIR della testata) non è nella conoscenza, i «fratelli» vengono da un altro file dello stesso manuale (l'ispezione) e il codice può stare proprio nel file che manca: WARNING `FONTE_ASSENTE` («manuale nella conoscenza solo in parte»), non ERRATO. Uguale nella scheda coerente, punto 1. Visto il 7-12 (pale stadio 6, 060 e 140: 2 Error probabilmente falsi: nella conoscenza ci sono l'ispezione e il REPAIR 004, il REPAIR 001 no; da confermare con il PDF); poi copie cieche ed `eval rigioca`. **Fatta (7-12)** nel task code e nella scheda, con i test | 🔶 | 5 | in QA |
| MG143 | Task nella descrizione senza «TASK» | «SECONDO MANUALE … <codice> 3.A», «REFER TO … <codice>»: oggi si leggono solo «TASK <codice>» e lo SP.ORIG.; la v1 lo legge (140 del 7-12, dove SP.ORIG. e descrizione citano due task diversi). **Fatta (7-12):** ogni codice completo della descrizione | 🔶 | 3 | in QA |
| MG144 | «Manca la scheda» su un'ispezione con «ATTENZIONE:» davanti | l'ispezione si riconosce solo se la descrizione comincia con il controllo: con «ATTENZIONE:» / «CAUTION:» davanti, «verify that coating is removed» diventa un processo speciale (032 del 7-12). **Fatta (7-12)** | 🔶 | 3 | in QA |
| MG145 | Spruzzatura termica senza scheda | «metallizzazione», «thermal spray», «plasma» non sono tra i processi speciali; e «secondo la scheda di processo» / «as indicated in the process sheet» senza riga SCHEDA non dà avviso (120 del 7-12; nella riparazione B2 dello stesso pezzo sabbiatura e spruzzatura hanno la scheda: da confermare con l'utente). **Fatta (7-12)** (avviso, mai ERRATO); sulle 14 stampe nessun avviso nuovo | 🔶 | 3 | in QA |
| MG146 | Rimando «operation of 110» | con «of» / «di» in mezzo il rimando non si riconosce: la 120 cita la 110, che il ciclo non ha (e la frase c'è solo in inglese). **Fatta (7-12)** | 🔶 | 2 | in QA |
| MG149 | Punto dell'elenco diverso tra le lingue | il confronto dei numeri salta i numeri che stanno in una lingua sola (per non dare falsi errori): il 7-12 (A1 stadio 7 con errori, 050) l'italiano «1) sono ammesse cricche» contro l'inglese «(1) indications less than 0.015 inch (0.38 mm) … need not be evaluated» passa OK in v1 e v2. Idea: confrontare i punti con lo stesso numero («1)» con «(1)»): numeri in una lingua sola, o «ammess-» senza «non» da una parte e un divieto dall'altra → Warning «da guardare»; ERRATO solo se sulle 14 stampe giuste non dà falsi. **Fatta (7-12) come Warning** `LINGUE_DA_GUARDARE`: sulle 14 stampe 0 avvisi | 🔶 | 4 | in QA |
| MG148 | Codice SPM che nell'SPM non c'è | 030 del 7-12: SP.ORIG. …60-00-350-005 (l'originale ha …42-00-350-002, come la testata) dà Warning «non controllabile», perché nessun task della stessa famiglia esiste. Ma l'SPM è nella conoscenza tutto. Idea: capitolo 70 non trovato, nessun task della sua sezione nell'SPM e la testata (o la 005) cita un task SPM con lo stesso codice di funzione (350) → ERRATO «il codice non esiste nell'SPM; per questa lavorazione la testata cita …», come fa la v1. **Fatta (7-12)** nel task code e nella scheda | 🔶 | 4 | in QA |
| MG150 | Frase al contrario tra le lingue | «le aree raccordate devono avere la geometria e la rugosità delle aree circostanti differenti» contro «should maintain … the roughness of the adjacent areas» (030 del 7-12): oggi la trova solo il modello, e qui non l'ha detta. Idea: coppie fisse «uguali/simili/stesse» ↔ «differenti/diverse» contro «maintain/same/equivalent». **Fatta (7-12)** come Warning `LINGUE_DA_GUARDARE`; sulle 14 stampe solo un errore noto | 🔶 | 2 | in QA |
| MG151 | Rimando a un'operazione di un altro ciclo | «identificare i difetti tramite i dettagli tecnici OP. 45-50 del ciclo <codice del ciclo tecnico>» (010, stadio 5, 7-12): Warning falso «il ciclo non ha l'operazione 045». Idea: con «del ciclo <codice>» / «of the router <codice>» dopo il numero, il rimando è a un altro ciclo e non si controlla. **Fatta (7-12)** | 🔶 | 3 | in QA |
| MG152 | Scheda e task di tipo diverso | 050 stadio 5 (7-12): scheda dell'FPI di tutto il pezzo con il task dell'FPI locale …230-002; la v1 dà Error, la v2 OK. Nei 14 cicli …230-002 va sempre con la scheda locale, …230-001 con quella del pezzo intero. In `process_sheets.json` le due schede FPI GENX hanno lo stesso livello e si distinguono solo nel campo `treatment`: una «LOCAL REMOVER», l'altra no (foto del 7-12). Idea: scheda con «LOCAL» e task SP.ORIG. che nel titolo non dice «Spot» (o al contrario) → Warning; ERRATO solo se sulle 14 stampe giuste non dà falsi avvisi. **Fatta (7-12) come Warning** `SCHEDA_TIPO_DA_GUARDARE`; poi le 14 stampe (`eval`) per decidere l'ERRATO | 🔶 | 4 | in QA |
| MG154 | Subtask citato senza i subtask che lo seguono | 060 stadio 5 (7-12): «verificare l'accettabilità secondo subtask …31-220-001»; il modello riceve solo le 8 righe di quel subtask (le cricche), mentre i limiti di intaccature e ammaccature sono nei subtask dopo (…220-002, …220-003) dello stesso paragrafo «A. Do an inspection…»: Warning «il manuale non basta». Idea: con un subtask citato, dare anche i subtask dopo, fino alla lettera o al TASK seguente. **Fatta (7-12)**, tetto 100 righe | 🔶 | 3 | in QA |
| MG155 | Task tagliato da un «TASK» a inizio riga (visto il 7-12) | nel manuale motore delle pale stadio 7 `tasks.json` ha l'ispezione (…200-801) dalla riga 92 alla 161, che finisce a metà frase («… removal of high metal. Refer to»), e un task …350-002 dalla riga 162 alla fine del file (1947): la riga 162 «TASK 70-42-00-350-002 (BLENDING…» è il seguito del rimando, non un titolo. Il modello non vede il resto dell'ispezione (ammaccature, limiti dopo il bollettino) e può ricevere 1800 righe del manuale motore come «testo SPM». Correzione nell'ingestion (COPILOT 7: una riga TASK è un titolo solo se non continua una frase e non ha il titolo tra parentesi); nella v2, dopo la pull: un codice del capitolo 70 dentro un manuale motore non si usa. Quanti sono (COPILOT 5 C, 7-12): 5 task falsi su 28: …350-002 in tre manuali motore (stadio 7 1B, stadio 6 1B dalla riga 75, 2B dalla 164) e …100-001 in due file di riparazione. Nel foglio dello stadio 5 il …350-002 si prende dall'SPM, quindi il danno vero è il taglio dei task motore (le ispezioni perdono i limiti dopo le intaccature: blocca anche MG154). Correzione: COPILOT 7.2. **Nella v2 fatta (7-12):** il task falso si toglie, quello tagliato si riallunga, un codice del capitolo 70 si prende solo dall'SPM | 🔶 | 5 | ingestion (7.2); v2 da vedere in QA |
| MG73 | Grande ingestion e indice | tutti i documenti civili (classe dell'acido, schede con materiale, M4, M5, M6; i task SPM delle schede, MG127) e le correzioni di MEMORIA sezione 10 | ⬜ | 5 | per ultima, prima della QA vera |
| MG140 | Code review 4-12: punti aperti | (1) il tempo massimo della validazione parte dai controlli, non dalla lettura della stampa (con la lettura dal modello si può passare 600 s); (2) EJ200: un thread non fermabile può scrivere un testo dopo la pulizia di fine validazione; (3) lettura del ciclo dal modello con lo stesso tetto di 8000 token dei controlli. Il resto della review è corretto | ⬜ | 3 | prima della produzione |
| MG130 | «Il manuale non basta» che cambia | la stessa operazione passa tra OK, N/A e «il manuale non basta» da una prova all'altra. Idea: rifare una volta la sessione prima del Warning. Da decidere con l'utente | ⬜ | 2 | dopo |
| MG93 | Civili «solo italiano» | misura per EJ200: 22 su 45 e 15 su 31 stabili, 0 falsi; restano falsi OK (MG57) | 🔶 | 4 | subito |
| MG42 | EJ200 sul PC | 3 stampe su 3, copie cieche 6 su 7; si chiude con 30 copie cieche (MG92) e le fonti mancanti su S3 | 🔶 | 5 | subito |
| MG52 | Fonte della nota | una fonte per ogni coppia manuale-task della nota in testata; si rivede con i cicli della QA | ⬜ | 3 | in QA |
| MG50 | DR senza serial | le recommendation da decidere con le persone | 🔶 | 3 | in QA |
| MG70 | Casi aziendali rivisti | cicli veri con esito atteso riga per riga | ⬜ | 2 | in QA |
| MG63 | Prova ombra in QA | la v2 riceve una copia delle richieste della v1 | ⬜ | 3 | in QA |
| MG57 | Numeri contro il manuale | numeri e classi della descrizione confrontati dal codice; dopo MG73 | ⬜ | 3 | in QA |
| MG65 | Ciclo dai dati strutturati | il ciclo da una tabella invece che dal PDF | ⬜ | 2 | dopo la produzione |
| MG106 | Tornate senza attesa | seconda ricerca e conferme partono subito: circa −1 s a ciclo | ⬜ | 2 | dopo la produzione |
| MG107 | Sessioni con ricerca più corte | misurare la sessione più lenta e darle il testo giusto subito | ⬜ | 2 | dopo la produzione |
| MG62 | `kb-check` nell'ingestion | una conoscenza rotta non si pubblica mai | ⬜ | 4 | dopo la produzione |
| MG89 | Codici SP.ORIG. EJ200 | 0 su 11 nelle RDR: trovarli o non controllarli | ⬜ | 3 | dopo la produzione |
| MG94 | Miglioramento automatico | varianti di regole proposte dal modello, provate a 0 $ con `eval rigioca` | ⬜ | 3 | dopo la produzione |

## Fatte

| Sigla | Cosa |
|---|---|
| MG01-MG20 | ricerca sbloccata, targa sconosciuta WARNING, tempi massimi, prova col modello vero, DR dal parser, ragionamento ridotto (−30%), pagine in parallelo, task mancante senza modello, conoscenza controllata all'avvio, voci incerte, scheda per motore, task dei DR, LEAP intero, conferma degli ERRATO, regole DR della v1, payload della v1, stampe modificate a mano, comandi di prova, accesso come la v1 |
| MG23-MG27 | lingue separate, elementi uno per uno, misura delle prove, numeri tra le lingue |
| MG30-MG41 | procedura DR, scheda mancante (avviso), sezione d'ispezione, lingue tra loro stretta, fuori tema N/A, due tipi di WARNING, task contro testata, due macchine, limiti su più pagine, 2900 documenti (avvio 4,2 s), scheda coerente, «almeno N» |
| MG43-MG47 | domanda P13, EJ200 rotta non ferma il civile, fuori tema prudente, azione diversa tra le lingue |
| MG53-MG58 | 480 s per ciclo, chiamata diretta a Bedrock (−37% costo, −55% tempo), più operazioni insieme (−45%, −50%), cache, risultato già calcolato |
| MG60, MG61, MG69 | macchine dal PC (3269), comando `manuali`, Python 3.14 |
| MG75-MG88 | limiti al contrario, stesso DR, riga accanto a «continua», rimandi, prova senza modello, test sulle 14 stampe, massimo contro minimo, motivo degli ERRATO, meno avvisi, banco di prova (290 su 292), metriche, date ripetute, falsi OK, EJ200 dal frontend in locale |
| MG91, MG92, MG95-MG97 | codice quasi uguale, copie cieche EJ200, «Scheda mancante» meno rumorosa, spiegazione pulita, messaggi corti |
| MG100-MG105 | fuori tema più stretto, dettagli d'officina e valori («Da guardare a mano»), limite contro la riga citata, pulizia del codice, 12 sessioni insieme (14 s a ciclo) |
| MG108-MG110 | tabella delle macchine presa dalla query della v1 (sul PC «uguale», 3269 macchine), Redshift che non risponde (riprova dopo 60 s), servizio come gli altri servizi aziendali |
| MG115-MG118, MG120 | famiglia SPM e task vicini al modello, avvisi separati di targa e scheda, ciclo combinato |

## Scartate

| Sigla | Perché |
|---|---|
| MG21, MG22, MG25, MG59 | altre impostazioni, Sonnet, seconda ricerca, testo una volta: stessi errori, costo più alto |
| MG28, MG29 | definizioni generali SPM, lingue tra loro larga: perdono errori o danno falsi |
| MG48 | task di un altro stadio: nessun caso (MG46, materiale tra le lingue, ripresa come MG136) |
| MG51, MG64, MG98 | il frontend non si può far cambiare |
| MG66, MG67, MG68, MG72 | prove in AWS, feedback come caso, OpenSearch, golden: non servono |
| MG71, MG74 | unite a MG94 e MG73 |
| MG90 | errori noti EJ200: non si possono chiedere |
| MG153 | targa adatta all'operazione: la targa della 020 dello stadio 5 ha «presa in carico» tra le funzioni (7-12); l'Error della v1 era falso e un controllo così non avrebbe trovato niente |
| MG131 | classe del ciclo contro il task della scheda: la classe sta nel manuale del motore, darebbe falsi avvisi |
