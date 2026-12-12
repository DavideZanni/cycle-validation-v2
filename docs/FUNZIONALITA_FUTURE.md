# Funzionalità future

Due funzionalità che il cliente vuole aggiungere. Qui: cosa sono, le strade possibili, quella
consigliata, le fasi di lavoro e le domande da fare prima di cominciare. Esempi inventati
(`DT-0042`, `RDR-300`). La seconda è la più importante e la più grande.
In fondo (sezione 4) la presentazione di 5 minuti e le migliorie già fatte.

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

## 4. Presentazione di 5 minuti, senza slide

Per un cliente che non è tecnico: niente parole come parser, modello, Redshift, task. I numeri
vengono da `MEMORIA.md` (sezioni 1 e 9).

### 4.1 Scaletta

| # | Cosa dire | Tempo |
|:-:|---|:-:|
| 1 | Il problema: controllare un ciclo a mano è lungo e un errore può sfuggire | 30 s |
| 2 | La versione di prima: aiutava, ma a volte dava errori falsi | 30 s |
| 3 | L'idea nuova: le regole le controlla il programma, il manuale lo legge l'assistente, e ogni risposta ha la prova | 1 min |
| 4 | I risultati, in quattro numeri | 1 min |
| 5 | Cosa vede chi la usa | 1 min |
| 6 | Cosa manca e cosa viene dopo | 45 s |
| 7 | Chiusura in una frase | 15 s |

### 4.2 Il discorso

**1. Il problema**
- Un ciclo di riparazione è una lista di operazioni.
- Ogni operazione deve essere d'accordo con il manuale: macchina giusta, paragrafo giusto,
  scheda giusta, numeri giusti.
- Controllarlo a mano richiede tempo, e un numero sbagliato può sfuggire.

**2. La versione di prima**
- Esisteva già un primo programma che aiutava a controllare.
- Però dava dei pezzi di manuale scelti un po' a caso e poi scriveva un giudizio.
- Risultato: a volte segnalava errori che non c'erano, e se un controllo non riusciva non lo
  diceva.

**3. L'idea nuova**
- Ho diviso il lavoro in due.
- Quello che si decide con una regola lo fa il programma, sempre allo stesso modo: il codice del
  manuale esiste? La macchina è in uso? La scheda è quella giusta? Italiano e inglese dicono gli
  stessi numeri?
- Quello che serve leggere lo fa l'assistente: apre proprio il paragrafo del manuale citato dal
  ciclo e lo confronta con l'operazione.
- Poi il programma ricontrolla: la frase citata dall'assistente c'è davvero nel manuale? Senza
  prova non c'è OK.
- E prima di segnalare un errore, l'assistente lo ricontrolla da capo.

**4. I risultati**
- Sulle 14 stampe giuste: **0 errori falsi**. La versione di prima ne dava 6.
- Sulle stampe con errori messi apposta: ne trova di più, **16 su 19** (prima 15), sempre gli
  stessi in tre prove su tre.
- In prova, su una stampa con 7 errori: **7 su 7**. La versione di prima 4.
- Circa **15 secondi e 1 centesimo** per ciclo.

**5. Cosa vede chi la usa**
- La stessa pagina di prima: carica il PDF e riceve la tabella colorata.
- Verde vuol dire controllato, e scrive dove: «Trovato nel manuale, pagina 12».
- Rosso è un errore, con la frase del manuale che lo prova.
- Giallo vuol dire: guarda tu. Il programma non finge di sapere quando un documento manca.
- I messaggi sono corti e in italiano.
- Funziona per i tre tipi di ciclo: civili, deroghe (DR) ed EJ200.

**6. Cosa manca e cosa viene dopo**
- Mancano ancora alcuni manuali: arrivano con il caricamento completo dei documenti.
- Sabato l'elenco delle macchine in uso non rispondeva. La versione di prima lasciava passare le
  macchine senza dirlo; la nuova lo scrive su ogni riga.
- Dopo: mettere accanto alle operazioni i documenti di officina, e preparare una bozza di ciclo
  partendo da un documento di riparazione.

**7. Chiusura**
- «Prima il programma diceva "non vedo problemi". Ora dice "ho controllato, e questa è la prova".»

### 4.3 Tutte le migliorie

**Più affidabile**
- 0 errori falsi sulle 14 stampe giuste (prima 6).
- Più errori trovati: 16 su 19 (prima 15), uguali in tre prove su tre.
- Ogni OK e ogni errore ha la prova: la frase del manuale, con documento e pagina,
  ricontrollata dal programma.
- Un errore si ricontrolla prima di essere segnalato.
- Le regole fisse (codici del manuale, macchine, schede) le controlla il programma: stessa
  risposta ogni volta, si vede anche una cifra sbagliata.
- Italiano **e** inglese confrontati: numeri, limiti al contrario, «ammesso» contro «non
  ammesso» (prima solo l'inglese).
- L'assistente legge il paragrafo giusto del manuale, non pezzi scelti per somiglianza.

**Più chiaro**
- Celle verdi con il punto controllato: «Trovato in …, pagina N».
- Una frase corta per cella, in italiano.
- Quando non può controllare lo dice: «da guardare», «non controllabile», «Da guardare a mano: …».
- Manuale non ancora caricato: lo dice, invece di «codice non trovato».
- Lo stesso avviso si scrive una volta; nelle righe dopo «Come l'operazione 010».
- Operazioni senza niente da confrontare (collaudo finale, prelievo del pezzo): grigio, non un
  avviso.
- Problemi tecnici nel riquadro in alto, con il numero dell'operazione.
- Elenco delle macchine che non risponde: lo dice, invece di far passare la macchina.

**Deroghe (DR)**
- Legge tutte le stampe DR: 14 su 14 (prima 10, si fermava senza il numero di serie).
- Trova da sola il numero di serie del pezzo (dalla stampa o dal DR) e dice da dove l'ha preso.
- DR con più pezzi: dice quanti sono e chiede quale.
- DR che non prevede la riparazione: riga azzurra «riparazione non prevista», non un errore.
- L'operazione si confronta anche con la procedura scritta nel DR.

**EJ200**
- Gestito con i suoi documenti; codici trovati anche se scritti con trattini diversi.
- Codice non trovato: dice in quali documenti ha cercato.
- I testi EJ200 si cancellano a fine controllo; un problema EJ200 non ferma i civili.

**Veloce ed economica**
- Circa 15 secondi e 1 centesimo per ciclo.
- Documenti nuovi presi da soli ogni 5 minuti, senza fermare niente.

**Da dire con onestà**
- 2-3 avvisi gialli per ciclo (prima 1-2), ma ognuno dice cosa guardare.
- Alcuni manuali mancano ancora: arrivano con il caricamento completo.
