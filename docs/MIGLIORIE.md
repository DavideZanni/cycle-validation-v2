# Migliorie

**Stato:** ✅ nella v2 · ❌ scartata · 🔶 in prova · ⬜ da fare.
**Importanza:** 5 serve per la produzione · 4 molto utile · 3 utile · 2 poco · 1 forse.
Come si prova una miglioria: `DOCUMENTAZIONE.md` 15.3. La storia delle prove è in git.

## Da fare, in ordine

| Sigla | Miglioria | Cosa fa | Stato | Imp. |
|---|---|---|:-:|:-:|
| MG101 | Dettagli d'officina | se il manuale sostiene la lavorazione principale e mancano solo dettagli d'officina (provini, P/N, moduli), OK con la citazione e «Da guardare a mano: …» invece di WARNING «il manuale non basta». Variante `dettagli_officina` contro `base_oggi` (COPILOT, oggi). Si tiene con 0 falsi errori, falsi OK non più alti e meno WARNING | 🔶 | 4 |
| MG102 | Dettagli e valori | come MG101, e in più un valore, un limite o un divieto che il manuale non scrive: OK con «Da guardare a mano: raggio massimo 0,5 mm» (idea dell'utente). Un valore diverso nel manuale resta ERRATO. Variante `dettagli_e_valori`, nella stessa campagna. Rischio alto di falsi OK: si tiene solo con falsi OK non più alti della base e nessun errore vero perso | 🔶 | 3 |
| MG90 | Errori noti EJ200 | `eval/errori-ej200.yaml` dall'elenco degli errori messi nelle stampe finte: `prova-ej200 --attesi` misura trovati, mancati e falsi OK. Aspetta l'elenco | ⬜ | 5 |
| MG42 | EJ200 sul PC | `prova-ej200`: 3 stampe su 3 validate, 0 errati, copie cieche 6 su 7. Si chiude con MG90 e le fonti che mancano su S3 | 🔶 | 5 |
| MG73 | Grande ingestion | tutti i documenti civili, anche quelli che ha la v1 (classe dell'acido, schede con materiale, M4, M5) | ⬜ | 5 |
| MG93 | Civili «solo italiano» | variante che toglie l'inglese: quanti errori trova la v2 con una lingua sola, come in EJ200 | ⬜ | 4 |
| MG88 | EJ200 dal frontend in locale | cartella per richiesta cancellata alla fine e niente transcripts, come `prova-ej200`; serve prima di accendere EJ200 in locale | ⬜ | 4 |
| MG62 | `kb-check` nell'ingestion | una conoscenza rotta non si pubblica mai (oggi la controlla l'utente a mano) | ⬜ | 4 |
| MG46 | Materiale tra le lingue | materiale diverso tra italiano e inglese, dal codice (l'unico caso visto lo trova la scheda) | ⬜ | 4 |
| MG45 | Fuori tema prudente | mai N/A con un limite o una negazione nella descrizione: WARNING e seconda ricerca. Nella base, mai misurata da sola | 🔶 | 4 |
| MG57 | Numeri contro il manuale | numeri e classi della descrizione confrontati dal codice con il manuale (rischio di falsi errori senza la conoscenza completa) | ⬜ | 3 |
| MG99 | Messaggio del fuori tema prudente | quando MG45 trasforma un «fuori tema» in WARNING, il titolo lo dice («il manuale non tratta questa operazione, ma la descrizione ha un divieto») invece di «il manuale non basta» | ⬜ | 3 |
| MG74 | Indice (knowledge-index) | nomi dei manuali (`aliases.json`), titoli dei task, voci RDR «OTHER», targa `90` | ⬜ | 3 |
| MG89 | Codici SP.ORIG. EJ200 | 0 su 11 nelle RDR: capire in quale documento stanno, o non controllarli | ⬜ | 3 |
| MG91 | Codice quasi uguale | fonte EJ200 che differisce di un carattere da una voce del catalogo: dirlo nell'esito («forse intendevi…»), sempre WARNING | ⬜ | 3 |
| MG94 | Giro di miglioramento automatico | idea da Harness² (Google Research): il modello propone 3-4 varianti di regole, ognuna si prova a 0 $ con `eval rigioca` sui civili, si tiene la migliore, con le copie cieche come guardia. Mai su EJ200. Harness² così com'è non si usa (solo Google Cloud, rete libera) | ⬜ | 3 |
| MG50 | DR senza serial | procedura DR dal numero «D.R. CASE #» della stampa (fatto); le recommendation restano da decidere con le persone | 🔶 | 3 |
| MG51 | Frontend con i due WARNING | colori diversi per `[da guardare]` e `[non controllabile]` (collega) | ⬜ | 3 |
| MG52 | Fonte della nota | la fonte giusta per il task della nota nelle MOS | ⬜ | 3 |
| MG60 | Macchine attive su S3 | file notturno con le macchine attive, leggibile anche dal PC | ⬜ | 3 |
| MG63 | Prova ombra in QA | la v2 riceve una copia delle richieste della v1 e si confrontano | ⬜ | 3 |
| MG61 | Ingestion guidata | classifica dei manuali più chiesti che mancano | ⬜ | 2 |
| MG64 | Validazione in coda | risposta subito con un numero, stato «operazione 12 di 40» | ⬜ | 2 |
| MG65 | Ciclo dai dati strutturati | il ciclo da una tabella invece che dal PDF | ⬜ | 2 |
| MG66 | Prove dentro AWS | gli stessi comandi `eval` in AWS | ⬜ | 2 |
| MG67 | Feedback come caso di prova | una risposta segnata sbagliata diventa un caso | ⬜ | 2 |
| MG70 | Casi aziendali rivisti | cicli veri con esito atteso riga per riga | ⬜ | 2 |
| MG69 | Python 3.14 nel progetto | niente più `$env:UV_PYTHON` nei blocchi | ⬜ | 1 |
| MG71 | Varianti proposte dal modello | il modello propone, la classifica decide (vedi MG94) | ⬜ | 1 |
| MG72 | Pulizia | golden in parallelo; togliere le rotte storiche quando il frontend è pronto | ⬜ | 1 |

## Fatte

| Sigla | Miglioria | Cosa fa | Risultato |
|---|---|---|---|
| MG01 | Ricerca nel manuale sbloccata | il controllo delle sessioni non blocca lo strumento di risposta | |
| MG02 | Targa sconosciuta | targa che non c'è da nessuna parte: WARNING, non ERRATO | |
| MG03 | Tempi massimi | 90 s per sessione, 300 s per leggere il PDF | |
| MG04 | Prova con il modello vero | `pytest -m live` | |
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
| MG98 | Descrizione su due righe (miglioria A) | il frontend mostra l'a capo come uno spazio (sparisce anche ` / ` tra le lingue) e nel CSV lo mette su più righe. Si rifà solo se il collega fa mostrare l'a capo nelle celle |
| MG21 | Altre impostazioni (più ragionamento, meno conferme, testo più lungo, più concorrenza) | stessi errori, costo più alto |
| MG22 | Sonnet | stessi errori di Haiku, 12 volte il costo |
| MG25 | Seconda ricerca | stessi errori, 2 volte il costo |
| MG28 | Definizioni generali dell'SPM | perde errori |
| MG29 | Lingue tra loro, larga | molti errori in più ma 11-13 falsi errori |
| MG48 | Task di un altro stadio | nessun caso nei cicli provati, nessuna differenza: resta spenta |
| MG59 | Testo del manuale una volta sola | nessun risparmio rispetto a MG54 |
| MG68 | OpenSearch come riserva | l'utente non lo vuole introdurre |
