# Funzionalità future

Due funzionalità che il cliente vuole aggiungere. Qui: cosa sono, le strade possibili, quella
consigliata, le fasi di lavoro e le domande da fare prima di cominciare. Esempi inventati
(`DT-0042`, `RDR-300`). La seconda è la più importante e la più grande.
In fondo (sezione 4) le migliorie già fatte da mostrare al cliente.

---

## 1. I documenti DT accanto alle operazioni

### 1.1 Cosa sono

In alcune operazioni dei cicli MOS, DR (forse anche EJ200), in alto a destra c'è una voce
`DT <numero>` (es. `DT-0042`). È un file **docx** che aggiunge informazioni a quello che
l'operazione dice già (es. un limite, una sequenza, una nota di lavorazione). Oggi questi file
**non sono su S3**, quindi la v2 non li vede: un'operazione che si appoggia al DT può uscire
WARNING o ERRATO perché il manuale da solo non basta.

### 1.2 Le strade possibili

| Strada | Come funziona | Per l'utente | Giudizio |
|---|---|---|---|
| **A. Pulsante di caricamento** | a ogni validazione l'utente carica i docx dei DT citati | un passo in più a ogni ciclo, file da cercare, errori di versione | da evitare come strada principale |
| **B. DT nella conoscenza (automatico)** | i docx si copiano su S3 dalla loro fonte, l'ingestion li legge come i manuali, la v2 trova da sola il DT citato | **nessun passo in più** | **consigliata** |
| **C. B + caricamento di riserva** | come B; solo se un DT citato non è nella conoscenza, il frontend dice «DT-0042 non trovato» e permette di caricarlo per quella validazione | un clic solo nei casi rari | **consigliata insieme a B** |
| D. DT letto dalla stampa | funziona solo se la stampa contiene il testo del DT | nessuno | quasi certamente no: la stampa ha solo il numero |

**Consiglio: B, con C come riserva.** La lettura automatica è possibile, a una condizione: i DT
devono stare in un posto da cui si possono copiare in automatico (cartella di rete, SharePoint,
sistema documentale, PLM). È la prima domanda da fare (1.5).

### 1.3 Come funzionerebbe (B + C)

```
fonte dei DT → copia su S3 (raw/DT/) → ingestion (docx → testo) → conoscenza: dt.json + testi
stampa → la v2 legge «DT-0042» nell'operazione → cerca il DT nella conoscenza → lo usa nei controlli
```

1. **Copia automatica.** Un lavoro programmato (insieme all'ingestion) copia i docx nuovi o
   cambiati dalla fonte in `raw/DT/` su S3. Mai a mano.
2. **Ingestion.** Il docx è già testo: si legge con una libreria (niente OCR, quasi 0 $).
   Tabelle in tabelle Markdown; le immagini si segnano («figura non letta»). Esce `dt.json`:
   numero, revisione, data, documento, righe. Un DT fatto solo di immagini va in
   `uncertainty.json`.
3. **Lettura della stampa.** Il parser PVRM320 legge `DT-0042` nell'operazione (campo nuovo
   `dt_refs` di `Operation`). Come ogni valore letto, deve comparire nel PDF (principio 6).
4. **Controlli.**
   - Controllo nuovo `dt`: il DT citato esiste nella conoscenza? (se no: WARNING
     `FONTE_ASSENTE`, come un manuale che manca). Revisione giusta, se la stampa la scrive.
   - Il controllo della descrizione (6.5) riceve anche il testo del DT, accanto al manuale. Il
     modello deve citare le righe del DT come cita quelle del manuale; il codice le ritrova.
   - Regola da decidere con il cliente: se DT e manuale dicono cose diverse, quale vale? Di
     solito il DT integra o precisa: la descrizione d'accordo con il DT è CORRETTO, con una nota.
5. **Riserva (C).** Se il DT non è nella conoscenza, il frontend lo dice e offre il
   caricamento. Il docx caricato vale solo per quella validazione: su disco solo mentre gira,
   poi cancellato (come i testi EJ200, MG88). Il numero del DT mancante si segna, così chi cura
   l'ingestion lo aggiunge.
6. **Report e frontend.** Nella cella della descrizione: «testo confrontato con il manuale e con
   DT-0042». Rotte del frontend uguali; per C serve una rotta nuova (da concordare).

### 1.4 Fasi di lavoro

| Fase | Cosa | Dove | Costo | Grandezza |
|---|---|---|---|---|
| 0 | domande (1.5); 5-10 stampe con DT e i loro docx | cliente | — | — |
| 1 | il parser legge `DT-…`; nel report «DT citato» anche senza il testo | v2 | 0 $ | piccola |
| 2 | copia automatica in `raw/DT/` e ingestion dei docx, `dt.json` | ingestion | quasi 0 $ | media |
| 3 | controllo `dt` e testo del DT nel controllo della descrizione | v2 | come oggi | media |
| 4 | caricamento di riserva (C): rotta e pulsante | v2 + frontend | — | piccola |
| 5 | misura: stesse stampe con e senza DT, quanti WARNING spariscono | v2 | pochi $ | piccola |

La fase 1 si può fare subito: serve solo qualche stampa con il DT.

### 1.5 Domande per il cliente

- Dove stanno oggi i DT? Chi li cura? Si possono copiare in automatico su S3?
- Quanti sono? Quanto spesso cambiano? Hanno revisioni? La stampa scrive la revisione?
- Il formato del numero (`DT-0042`, `DT 42`…)? Si cita per operazione o per tutto il ciclo?
- Cosa c'è dentro: testo, tabelle, immagini, limiti numerici?
- Se DT e manuale non sono d'accordo, quale vale?
- Ci sono DT per EJ200? Se sì, restano su AWS EU come gli altri documenti EJ200.

---

## 2. Creare un ciclo partendo da un RDR

### 2.1 Cosa vuole il cliente

Dai requisiti scritti in un RDR (riparazione, ispezioni, limiti, materiali), un agente prepara
**una bozza di ciclo** (operazioni in ordine, descrizione, targa, task, scheda). La bozza passa
poi dalla validazione della v2 e da una persona che la approva. I requisiti precisi sono ancora
da raccogliere; qui la proposta di partenza, a partire dall'RDR.

### 2.2 Il principio

Lo stesso della v2: **il codice trova il dove, il modello propone, il codice controlla.**

- Ogni requisito letto dall'RDR ha una citazione (righe dell'RDR) che il codice ritrova.
- Numeri, limiti e unità della bozza si copiano dall'RDR e il codice li ricontrolla: un numero
  che nell'RDR non c'è non può entrare.
- Targhe, schede e task li sceglie il **codice** dagli elenchi veri (dati TM, macchine attive,
  schede, indice dei task); il modello dice solo di cosa c'è bisogno (es. «una macchina per
  sabbiatura»).
- La bozza **non va mai da sola** nel sistema dei cicli: la firma una persona.

### 2.3 La pipeline

```
RDR (conoscenza EJ200) → 1 requisiti → 2 scheletro → 3 codici → 4 descrizioni → 5 validazione v2 → 6 revisione
                                                                         ↑______ correzione (max 3 giri) ___|
```

1. **Requisiti.** Il codice divide l'RDR in sezioni (applicabilità, riparazione, ispezioni,
   materiali, limiti). Il modello, una sezione alla volta (finestre di righe, come GRASP), ne
   tira fuori l'elenco dei requisiti: testo, tipo (azione, ispezione, limite, materiale,
   attrezzatura), righe citate. Il codice scarta quelli con una citazione che non ritrova.
2. **Scheletro.** Il modello mette i requisiti in operazioni, nell'ordine di un ciclo vero
   (ricevimento, pulizia, ispezione, riparazione, controlli finali…), guardando 2-3 cicli già
   validati simili (stesso tipo di pezzo o di riparazione). Il codice numera (`010`, `020`…).
3. **Codici.** Per ogni operazione il codice cerca targa (funzione nei dati TM, poi solo
   macchine attive), scheda di processo e task. Se c'è più di una scelta, la bozza le mostra
   tutte e chiede alla persona.
4. **Descrizioni.** Il modello scrive la descrizione nello stile dei cicli (italiano, e inglese
   per i civili), usando solo numeri e parole dei requisiti. Il codice ricontrolla numeri,
   unità e le due lingue (lo stesso controllo di oggi, `checks/languages.py`).
5. **Validazione.** La bozza (già un oggetto `Cycle`, senza PDF) passa da tutti i controlli
   della v2. Gli ERRATO e i WARNING tornano al passo che li ha causati; al massimo 3 giri, poi
   si ferma e li mostra.
6. **Revisione.** La persona vede la bozza, la **tabella requisiti ↔ operazioni** (ogni
   requisito coperto da almeno un'operazione, ogni operazione con il suo requisito o un passo
   standard) e gli avvisi; corregge e approva. Uscita: JSON e un file leggibile (Excel o PDF
   simile alla stampa) da riportare nel sistema dei cicli.

### 2.4 Come si costruisce nel codice

- Un pacchetto nuovo `generate/` nella v2, che riusa `domain/cycle.py` (la bozza è un `Cycle`),
  la porta della conoscenza (`kb/`), i controlli (`checks/`) e la sessione del modello
  (`agent/`).
- L'agente ha solo strumenti stretti: leggere righe dell'RDR, cercare un task, elencare
  macchine per funzione, elencare schede, validare una bozza. Niente accesso libero ai file.
- Rotta nuova `POST /cycle_generation` (da concordare con il frontend) e un comando
  `genera-ciclo` per le prove sul PC.
- EJ200: tutto su AWS EU, testi su disco solo mentre gira (MG88), niente transcript.
- Prove come oggi (sezione 15 di `DOCUMENTAZIONE.md`): coppie RDR → ciclo vero già approvato.
  Misure: requisiti trovati, operazioni giuste, targhe e task uguali al ciclo vero, errori della
  v2 sulla bozza, costo e tempo.

### 2.5 Fasi di lavoro

| Fase | Cosa | Uscita | Grandezza |
|---|---|---|---|
| 0 | requisiti con il cliente (2.6) e **10-20 coppie RDR → ciclo approvato** | elenco dei requisiti, coppie di prova | — |
| 1 | requisiti dall'RDR, con citazioni | elenco misurato sulle coppie | media |
| 2 | scheletro delle operazioni | ordine e numero delle operazioni contro i cicli veri | media |
| 3 | targhe, schede, task dal codice | percentuale uguale ai cicli veri | media |
| 4 | descrizioni e controllo dei numeri | errori della v2 sulla bozza | media |
| 5 | giro di correzione con la v2, tabella requisiti ↔ operazioni | bozze con zero ERRATO | piccola |
| 6 | rotta, frontend, revisione e approvazione | prova con i pianificatori | grande |
| 7 | pilota su pochi pezzi, poi allargare | misure vere | — |

Costo per bozza: da misurare nella fase 1 (un RDR intero letto a sezioni, più la validazione);
il controllo dei codici è a 0 $.

### 2.6 Domande per il cliente

- Chi usa la bozza (pianificatori? ingegneri?) e cosa ne fa dopo?
- Quali RDR per primi: EJ200 soltanto, o anche i civili (DR, manuali)?
- Uscita: in che forma la vogliono (Excel, PDF come la stampa, inserimento nel sistema)?
- Ci sono cicli già fatti a partire da RDR, da usare come esempi e come prova?
- Cosa deve restare sempre alla persona (scelta della macchina, limiti, sequenza)?
- Ci sono passi fissi in ogni ciclo (ricevimento, pulizia, controllo finale)? Dove sono scritti?
- Un RDR copre un solo pezzo o più pezzi? Un ciclo o più cicli?

### 2.7 Rischi e risposte

| Rischio | Risposta |
|---|---|
| il modello inventa un passo o un numero | ogni requisito con citazione ritrovata; numeri solo dall'RDR, ricontrollati dal codice |
| targa sbagliata o non attiva | la sceglie il codice dagli elenchi veri; più scelte → decide la persona |
| requisito dimenticato | tabella requisiti ↔ operazioni: un requisito scoperto è un avviso |
| RDR scansionati o scritti male | li legge l'ingestion (OCR); un RDR incerto lo dice nella bozza |
| responsabilità | la bozza è un aiuto: la firma resta alla persona |
| costo | lettura a sezioni, codice a 0 $ dove si può, tetto di costo per bozza |

---

## 3. Ordine consigliato

1. Adesso: le domande di 1.5 e 2.6 al cliente; le stampe con DT; le coppie RDR → ciclo.
2. DT fase 1 (piccola, 0 $): la v2 vede già quali operazioni citano un DT.
3. Generazione fasi 1-2 sulle coppie: dice presto se la strada funziona.
4. DT fasi 2-3 quando si sa dove stanno i docx.
5. Generazione fasi 3-7.

---

## 4. Migliorie da mostrare al cliente

Cosa cambia per chi usa il frontend, rispetto alla v1 (il discorso di un minuto è nella
sezione 5). Solo cose già fatte; i numeri vengono
da `MEMORIA.md` (sezione 9).

**Risultati più affidabili**
- 0 falsi errori sulle 14 stampe giuste (la v1 ne dava 6).
- Più errori trovati: 16 su 19 (v1: 15), uguali in 3 prove su 3.
- Controlla italiano **e** inglese: numeri, limiti, frasi al contrario, «ammesso / non ammesso»
  (la v1 guardava solo l'inglese).
- Codici dei task controllati dal programma: si vede anche una cifra sbagliata.
- Ogni errore ha la prova: la frase del manuale, con documento e pagina.

**Messaggi più chiari**
- Celle verdi con dove ha controllato: «Trovato in M1, pag. 12».
- Una frase corta per cella.
- Quando non può controllare, lo dice: «non controllabile», «da guardare», «Da guardare a mano».
- Lo stesso avviso ripetuto si scrive una volta; nelle righe dopo «Come l'operazione 010».
- Manuale che manca: «Manuale non ancora caricato», non «task non trovato».
- Operazioni fuori tema (collaudo finale, verifica documenti): N/A grigio, non avviso.
- Problemi tecnici nel riquadro in alto, con il numero dell'operazione.
- Registro delle macchine che non risponde: lo dice, invece di far passare la targa.

**DR**
- Legge tutte le stampe DR, anche senza serial: 14 su 14 (la v1 10 su 14, si fermava).
- Trova da solo il serial: dalla stampa o dal DR citato (se è di un solo pezzo), e dice da dove.
- DR con più pezzi: dice quanti e chiede il serial.
- Riga DR con il numero del DR citato.
- DR «Accept as is» o «Reject»: riga azzurra «riparazione non prevista dal DR», non un errore.
- Operazione confrontata con la procedura scritta nel DR.

**EJ200**
- Codici trovati anche se scritti con trattini diversi (tolti 9 avvisi falsi su 13).
- Codice non trovato: dice in quali documenti ha cercato.
- Colonna scheda: N/A grigio.
- Testi EJ200 cancellati a fine validazione; un problema EJ200 non ferma MOS e DR.

**Velocità e costo**
- Circa 14 secondi e 1 centesimo di dollaro per ciclo.
- Documenti nuovi presi da soli ogni 5 minuti, senza riavviare.

**Da dire con onestà**
- Avvisi per ciclo: 2-3 (v1: 1-2), ma ognuno dice cosa guardare.
- Classe dell'acido: manca un documento, arriva con la grande ingestion.
- EJ200: ancora da provare in QA.

## 5. Presentazione in un minuto: cosa cambia dalla v1 alla v2

**Il discorso** (circa 10 righe da dire)

La v2 controlla i cicli in un altro modo. Nella v1 un modello riceveva pezzi di manuale scelti
per somiglianza e scriveva un giudizio: la risposta dipendeva da quali pezzi arrivavano. Nella
v2 il lavoro è diviso in due. Quello che si decide con una regola lo fa il programma, sempre
uguale: codici dei task, macchine, schede, numeri e limiti tra italiano e inglese. Il resto lo
fa un agente: apre il task citato dal ciclo, se il testo è lungo ci cerca dentro da solo, e
risponde su misura per quell'operazione e per l'errore che trova. Dice cosa non torna, cita la
frase del manuale e dice cosa guardare a mano. Il programma poi ricontrolla che quella frase
sia davvero nel manuale: senza prova non c'è OK. E un errore dell'agente viene chiesto di nuovo
prima di diventare Error. Il risultato: 0 falsi errori sulle 14 stampe giuste (la v1 ne dava
6), più errori trovati, 14 secondi e un centesimo per ciclo. In QA, su una stampa con 7 errori
messi apposta: la v2 li segna tutti e 7, la v1 4.

**Le migliorie, una per riga**
- **Agente sul manuale giusto:** legge il task citato, cerca da solo nel documento, risposta
  adatta all'operazione e all'errore.
- **Prova controllata:** ogni OK ed Error con la frase del manuale, documento e pagina,
  ricontrollata dal programma.
- **Regole fisse dal programma:** task, macchine, schede, numeri: stessa risposta ogni volta,
  anche una cifra sbagliata si vede.
- **Italiano e inglese confrontati:** numeri, limiti, frasi al contrario (la v1 guardava
  l'inglese).
- **Errori confermati:** l'agente rifà la verifica prima di dare Error: 0 falsi errori.
- **Onesta quando non sa:** «non controllabile», «da guardare a mano», «manuale non ancora
  caricato», invece di un OK.
- **DR:** legge tutte le stampe DR (14 su 14, la v1 10), trova da sola il serial.
- **EJ200:** gestito con i suoi documenti; i testi si cancellano a fine validazione.
- **Veloce ed economica:** circa 14 secondi e 1 centesimo di dollaro per ciclo.
