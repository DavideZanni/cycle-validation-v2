# Migliorie

**Stato:** ✅ nella v2 · ❌ scartata · 🔶 in prova · ⬜ da fare.
**Importanza:** 5 serve per la produzione · 4 molto utile · 3 utile · 2 poco · 1 forse.
Come si prova una miglioria: `DOCUMENTAZIONE.md` 15.3. La storia delle prove è in git.
**Latenza (regola dell'utente, 30-11):** una miglioria non deve aggiungere troppo tempo: si
confronta sempre il tempo per ciclo con la base; più del 10% in più si tiene solo se trova
errori in più (oggi 10-13 s a ciclo, soglia 2 minuti).

## Da fare, in ordine

Ordine deciso con l'utente il 30-11 sera: prima quello che si fa da soli e costa poco, poi EJ200,
poi l'ingestion; in fondo quello che aspetta altre persone o la QA.

**Quando:** *subito* = sul PC, prima della QA, senza altre persone · *prima della QA, per ultima*
= l'ultimo passo prima della pull request verso `develop` · *in QA* = servono i dati veri della
QA (targhe, richieste vere) o una persona che guarda i risultati · *dopo la produzione* = non
serve per partire.

| Sigla | Miglioria | Cosa fa | Stato | Imp. | Quando |
|---|---|---|:-:|:-:|---|
| MG99 | Messaggio del fuori tema prudente | quando MG45 trasforma un «fuori tema» in WARNING, la cella dice «Il manuale non tratta questa operazione, ma la descrizione ha un divieto o un limite: da guardare.» con `[da guardare]`, invece di «il manuale non basta» con `[non controllabile]`. Solo il testo, 0 $. Fatta il 30-11 notte: da vedere dal frontend | 🔶 | 3 | subito |
| MG60 | Macchine attive su S3 | file notturno con le macchine attive, leggibile anche dal PC: la colonna TM si controlla anche in locale. L'utente guarda S3 dal 1-12; il codice si fa dopo aver visto com'è fatto il file | ⬜ | 4 | subito |
| MG93 | Civili «solo italiano» | una misura, non un modo di lavorare: variante `solo_italiano` (`agent.italian_only`) che toglie l'inglese dai cicli civili. Campagna del 1-12 (6 prove, 1,35 $): stabili 22 su 45 (piccolo) e 15 su 31 (grande) contro 43 e 31; 0 falsi errori; stesso tempo. Errore per errore, sul piccolo: 5 errori sono messi solo nell'inglese (tre 010 con il limite cambiato in inglese, e9b74c84 025 e 040): in italiano il ciclo è giusto e l'OK è giusto. Restano **5 falsi OK veri** a prova: le 060 di 737dec71, 477abec8, ffadfe16 («superiore a 4X» contro il manuale «not to exceed 4X»; 414d85ca 060 esce WARNING) e le 010 di 5ff17062 e f355dc3c (tre numeri cambiati nell'italiano, il manuale dà 4, 2, 2). Stima su EJ200: circa 6 errori su 10 di quelli visibili in italiano, il resto è il confronto con il manuale che non basta. Le 060 si provano con MG103; le 010 sono MG57 | 🔶 | 4 | subito |
| MG42 | EJ200 sul PC | `prova-ej200`: 3 stampe su 3 validate, 0 errati, copie cieche 6 su 7. Si chiude con le copie cieche EJ200 (MG92: 0 sfuggite su almeno 30) e le fonti che mancano su S3 | 🔶 | 5 | subito |
| MG52 | Fonte della nota | una fonte per ogni coppia manuale-task della nota in testata, come la v1 (oggi una sola, con il primo task). Sulle 14 stampe nessuna nota ha più di un task e la parte delle ispezioni la copre già I8 (`inspection_source`): non si può misurare sui cicli di prova. Si rivede con i cicli veri della QA | ⬜ | 3 | in QA |
| MG50 | DR senza serial | procedura DR dal numero «D.R. CASE #» della stampa (fatto); le recommendation restano da decidere con le persone | 🔶 | 3 | in QA |
| MG70 | Casi aziendali rivisti | cicli veri con esito atteso riga per riga | ⬜ | 2 | in QA |
| MG63 | Prova ombra in QA | la v2 riceve una copia delle richieste della v1 e si confrontano | ⬜ | 3 | in QA |
| MG65 | Ciclo dai dati strutturati | il ciclo da una tabella invece che dal PDF | ⬜ | 2 | dopo la produzione |

## Più avanti

| Sigla | Miglioria | Cosa fa | Stato | Imp. | Quando |
|---|---|---|:-:|:-:|---|
| MG73 | Grande ingestion, con le correzioni dell'indice | tutti i documenti civili, anche quelli che ha la v1 (classe dell'acido, schede con materiale, M4, M5). Per ultima. Insieme le correzioni del codice dell'ingestion (ex MG74): nomi con cui i cicli citano i manuali (`aliases.json`), titoli dei task «72-00-01 REPAIR 001» (la v2 li trova già nel testo), voci RDR «OTHER», targa `90` con la funzione rovinata (MEMORIA, sezione 10) | ⬜ | 5 | prima della QA, per ultima |
| MG57 | Numeri contro il manuale | numeri e classi della descrizione confrontati dal codice (0 $) con il task del manuale: prenderebbe sempre gli errori sui numeri e aiuterebbe i falsi OK. Dopo MG73: con la conoscenza incompleta rischia falsi errori. Il codice si potrebbe scrivere subito come variante spenta, ma è un lavoro di giorni e oggi non si misura bene. MG93 (1-12) dice che serve per EJ200: con una lingua sola i numeri cambiati delle 010 di 5ff17062 e f355dc3c escono OK | ⬜ | 3 | in QA |
| MG62 | `kb-check` nell'ingestion | una conoscenza rotta non si pubblica mai. Per ora l'utente la controlla a mano. Il cambio va fatto in knowledge-index, non qui | ⬜ | 4 | dopo la produzione |
| MG89 | Codici SP.ORIG. EJ200 | 0 su 11 nelle RDR: capire in quale documento stanno, o non controllarli. Quando si potrà chiedere | ⬜ | 3 | dopo la produzione |
| MG94 | Giro di miglioramento automatico | idea da Harness² (Google Research): il modello propone 3-4 varianti di regole (ex MG71), ognuna si prova a 0 $ con `eval rigioca` sui civili, si tiene la migliore, con le copie cieche come guardia. Mai su EJ200. Harness² così com'è non si usa (solo Google Cloud, rete libera). L'anno prossimo | ⬜ | 3 | dopo la produzione |
| MG72 | Pulizia | golden in parallelo: il comando `golden` prova i casi uno alla volta. Si può fare subito (0 $, niente rischio), ma non cambia né gli esiti né il tempo di una validazione: solo se avanza tempo | ⬜ | 1 | subito, se avanza tempo |

## Fatte

| Sigla | Miglioria | Cosa fa | Risultato |
|---|---|---|---|
| MG88 | EJ200 dal frontend in locale | come `prova-ej200`: i testi EJ200 stanno su disco solo mentre una validazione EJ200 è in corso (si cancellano dopo l'ultima, all'avvio se rimasti e all'uscita) e le sessioni EJ200 non scrivono transcript. Vale anche sul servizio. Acceso sul PC dal 1-12 (detto dall'utente: i file da mostrare in locale li ha dati chi li possiede) | fatta il 1-12: da provare dal frontend |
| MG102 | Dettagli e valori | come MG101, e in più un valore, un limite o un divieto che il manuale non scrive: OK con «Da guardare a mano: raggio massimo 0,5 mm» (idea dell'utente). Un valore diverso nel manuale resta ERRATO | nella base dal 1-12 (campagna del 30-11, 3 prove contro `base_oggi`): piccolo 43 su 45 stabili come la base, grande 31 su 31; 0 falsi errori, falsi OK 0; WARNING per ciclo 2,2 contro 3,7 (piccolo) e 3,4 contro 4,3 (grande); costo +5-6%, tempo uguale (10 e 14 s) |
| MG104 | Pulizia del codice | tolte le parti che non servono più: la sessione SDK (MG54 la sostituiva), gli esperimenti a casi rivisti (`golden`, `eval esegui`, `prepara`, `classifica`, `mutazioni`, `pipeline`, `scala`), la conoscenza remota, MG48 e MG59, la seconda ricerca sui «non verificabili», le definizioni generali, la nota del task mancante, le varianti finite (restano `baseline` e `solo_italiano`). Le impostazioni sempre accese sono codice fisso; le chiavi vecchie in `data/settings.yaml` si ignorano. `cli.py` diviso in `cli/`, un file per gruppo di comandi; ogni cartella e ogni funzione pubblica dicono a cosa servono | 1-12: richieste al modello identiche sui test con le impostazioni di oggi, tutti i test verdi |
| MG103 | Limite contro la riga citata, acceso | la regola finale `limite_contro_citazione` (MG87) nella base: un CORRETTO diventa ERRATO se la riga del manuale citata dal modello dà lo stesso valore con il limite al contrario; «sino (a)» letto come massimo. 0 $, nessun tempo in più | rigiocata il 1-12: base 43 e 31 stabili, 0 falsi errori, nessuna differenza; solo italiano falsi OK a prova 11,0 → 9,7 sul piccolo, 0 falsi errori (prima della correzione di «sino»: 3, su «SINO 4X»); banco 290 su 292, 0 falsi allarmi |
| MG91 | Codice quasi uguale | fonte EJ200 che non c'è ma differisce di un carattere da un codice del catalogo: resta WARNING `FONTE_ASSENTE`, ma la spiegazione dice «Forse intendevi …? Differisce di un carattere: da controllare.» con `[da guardare]`; `prova-ej200` scrive solo «codice simile». 0 $, nessun tempo in più | provata il 1-12 con `prova-ej200`: sulla stampa da 26 operazioni 2 delle 3 fonti mancanti escono «codice simile» (EF e RN), come atteso. Lo stesso giorno: l'intestazione le contava ancora tra i «non controllabili»; ora i conteggi usano `shown_kind`, come il frontend |
| MG61 | Ingestion guidata | il comando `manuali` mette i manuali in classifica: prima quelli degli errori noti, poi quelli che mancano, per numero di operazioni che li chiedono, poi di cicli (COPILOT 5 B, 0 $) | lanciato il 1-12 su 31 cicli: 6 manuali citati, 3 mancano del tutto (nessun PDF sul PC), 2 ci sono ma con task mancanti. M1 serve per 21 errori e ha 3 task nel testo ma non come titolo (indice, MG73); M3 ha 1 task che non è nel testo (manca il capitolo) |
| MG101 | Dettagli d'officina | se il manuale sostiene la lavorazione principale e mancano solo dettagli d'officina (provini, P/N, moduli), OK con la citazione e «Da guardare a mano: …» invece di WARNING «il manuale non basta» | nella base con MG102; da sola (`dettagli_officina`) non si teneva: 42 stabili contro 43 sul piccolo |
| MG69 | Python 3.14 nel progetto | niente `.python-version` nel repository personale; Aggiornare scrive sul PC `.python-version` con `3.14` | provato il 1-12: senza `$env:UV_PYTHON` esce Python 3.14.10; la riga è tolta dai blocchi |
| MG45 | Fuori tema prudente | mai N/A con un limite o una negazione nella descrizione: WARNING e seconda ricerca (nata da una copia cieca con il «non» tolto in tutte e due le lingue, finita N/A). Con MG100 non conta il «non» delle precauzioni | nella base; segnata fatta il 30-11 sera |
| MG01 | Ricerca nel manuale sbloccata | il controllo delle sessioni non blocca lo strumento di risposta | |
| MG02 | Targa sconosciuta | targa che non c'è da nessuna parte: WARNING, non ERRATO | |
| MG03 | Tempi massimi | 90 s per sessione, 300 s per leggere il PDF | |
| MG04 | Prova con il modello vero | `eval chiamata-diretta`: una domanda finta a Bedrock, meno di un centesimo | |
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
| MG39 | Codici e 2900 documenti | cache per documento, `eval scala` | avvio 4,2 s |
| MG40 | Scheda coerente | altro motore, altro materiale, scheda o task inesistenti: ERRATO | +4 errori stabili sul piccolo, +5 sul grande |
| MG41 | «Almeno N» | «almeno 4» contro «più di 4» non è un errore | toglie gli ultimi 2 falsi errori |
| MG43 | Domanda P13 | un errore vero (targa) e due falsi errori del codice | tolti da MG78 |
| MG44 | EJ200 rotta non ferma il civile | si spegne solo EJ200 | |
| MG47 | Azione diversa tra le lingue | rimuovere, raccordare, sostituire…; un'azione in una condizione non conta | |
| MG49 | Errori più stabili | | non serve: tutti gli errori noti 3 prove su 3 |
| MG53 | Tempo massimo della validazione | 480 s per le sessioni di un ciclo | |
| MG54 | Chiamata diretta a Bedrock | niente Claude Code per ogni sessione | costo −37%, tempo −55%, stessi errori |
| MG55 | Più operazioni insieme | le lingue di 8 operazioni in una sessione | costo −43/−48%, tempo −49/−55% |
| MG56 | Cache di Bedrock | istruzioni, strumenti e storia in cache | |
| MG58 | Risultato già calcolato | stesso PDF e stessa conoscenza: risposta subito e 0 $ | |
| MG75 | Limiti al contrario tra le lingue | dal codice | prima il modello 3-4 volte su 6 |
| MG76 | Lo stesso DR | un altro «D.R. CASE #» è ERRATO `DR_DIVERSO` | |
| MG77 | Riga accanto a «continua» | il parser non butta più la descrizione | |
| MG78 | Rimandi | «operazione 70» contro «figura 903» non è un numero cambiato | −2 falsi errori |
| MG79 | Prova senza modello | `eval senza-modello`, 0 $ | il codice da solo: 41 su 45 e 31 su 31 |
| MG80 | Test sulle 14 stampe vere | le regole del codice a ogni `pytest` | |
| MG81 | Massimo contro minimo | anche senza numero, dal codice | |
| MG82 | Motivo degli ERRATO in più | accanto a ogni ERRATO da verificare | |
| MG83 | Meno avvisi | regola finale `fonte_assente_una_volta` | grande 8,9 → 5,3 WARNING per ciclo, stessi errori |
| MG84 | Banco di prova | `eval banco` sulle 14 stampe | 308 su 310, 0 falsi allarmi |
| MG85 | Metriche di controllo | falsi OK, mancati come WARNING o N/A, esiti decisi | |
| MG86 | Date e limiti ripetuti | trovati dal banco | |
| MG87 | Falsi OK sulle copie cieche | regole finali `limite_contro_citazione` (spenta: non scatta) e MG87b `parola_limite_contro_citazione` (nella base) | falsi OK 0,7 → 0,3 a prova, 0 nella prova di controllo |
| MG96 | Spiegazione pulita | la spiegazione del modello senza pezzi della chiamata allo strumento né percorsi interi (con la cartella dell'utente); le citazioni scritte lì si recuperano | trovata nella prova dal frontend su c5ff3cd6 005 |
| MG97 | Messaggi corti nel frontend | titolo per motivo, una frase di perché (prima frase utile del modello, sempre intera: niente «…», perché la finestra che si apre passando sopra mostra lo stesso testo), la riga del manuale negli ERRATO, separati da uno spazio (il frontend non mostra l'a capo); testo intero solo nel report | prova dal frontend su c5ff3cd6 |
| MG95 | «Scheda mancante» meno rumorosa | non scatta nella riga NOTE, nelle frasi di precauzione o divieto, e per rivestimento o lubrificante nelle operazioni di controllo | 14 stampe giuste: 7 avvisi → 0; tolta la scheda alle 20 operazioni di processo speciale (tra cui c5ff3cd6 030), 20 avvisi su 20 |
| MG100 | Fuori tema prudente più stretto | il «non» delle precauzioni («non danneggiare») e delle zone da proteggere («aree che non devono essere verniciate») non fa più scattare MG45 | 14 stampe: 41 → 37 operazioni con la regola, cambiano solo c5ff3cd6 e 8bdb25d5 025 e 065 (nessun errore noto); 025 e 065 diventano N/A «niente da confrontare» |
| MG92 | Copie cieche EJ200 | `prova-ej200 --copie-cieche`: numero del manuale, «non» tolto, limite invertito | 7 copie: 6 trovate, 1 da guardare, 0 sfuggite (poche: servono più stampe) |

## Scartate

| Sigla | Miglioria | Perché |
|---|---|---|
| MG90 | Errori noti EJ200 | l'elenco degli errori delle stampe finte non si può chiedere (30-11): EJ200 si misura con le copie cieche (MG42, MG92) e con MG93 |
| MG46 | Materiale tra le lingue | lo vede già il modello quando confronta le due lingue; l'unico caso visto lo trova anche la scheda |
| MG51 | Frontend con i due WARNING | il frontend non si può far cambiare (30-11) |
| MG64 | Validazione in coda | serve una schermata nuova nel frontend, che non si può far cambiare |
| MG66 | Prove dentro AWS | non serve: le prove si fanno dal PC |
| MG67 | Feedback come caso di prova | non serve all'utente |
| MG71 | Varianti proposte dal modello | unita a MG94 |
| MG74 | Indice (knowledge-index) | unita a MG73: sono correzioni del codice dell'ingestion |
| MG98 | Descrizione su due righe (miglioria A) | il frontend mostra l'a capo come uno spazio (sparisce anche ` / ` tra le lingue) e nel CSV lo mette su più righe. Si rifà solo se il collega fa mostrare l'a capo nelle celle |
| MG21 | Altre impostazioni (più ragionamento, meno conferme, testo più lungo, più concorrenza) | stessi errori, costo più alto |
| MG22 | Sonnet | stessi errori di Haiku, 12 volte il costo |
| MG25 | Seconda ricerca | stessi errori, 2 volte il costo |
| MG28 | Definizioni generali dell'SPM | perde errori |
| MG29 | Lingue tra loro, larga | molti errori in più ma 11-13 falsi errori |
| MG48 | Task di un altro stadio | nessun caso nei cicli provati, nessuna differenza: resta spenta |
| MG59 | Testo del manuale una volta sola | nessun risparmio rispetto a MG54 |
| MG68 | OpenSearch come riserva | l'utente non lo vuole introdurre |
