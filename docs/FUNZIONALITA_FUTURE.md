# Funzionalità future

Le migliorie chieste dal cliente (appunti dell'utente del 15-12 e lista delle priorità), con:
cosa chiede, come si farebbe nella v2, cosa serve, cosa resta da chiarire. Esempi inventati
(`RN-100`, `E2-A-xx-…`, `DT-0042`): i codici veri stanno solo negli appunti sul PC.

**Parole nuove**

| Parola | Cosa vuol dire |
|---|---|
| **DT, dettaglio tecnico** | il documento di officina di un'operazione, con testo, foto e disegni; negli EJ200 si chiama anche **cartellino operativo** |
| **RN** | documento EJ200 che il ciclo cita (già nella conoscenza EJ200) |
| **Data module (DMC)** | un pezzo di manuale EJ200 con il suo codice (`E2-A-xx-…`); dentro ci sono i task |
| **SP** | scheda di processo (anche l'impianto: «SP 99») |
| **Verbale CND** | il verbale dei controlli non distruttivi (FPI): lega P/N e scheda FPI |
| **Codice SAP** | il codice del prodotto chimico o del consumabile |
| **Timbro** | il campo delle tabelle «pre» e «post» dove si mette il timbro |
| **Ciclo di lavaggio / di riparazione** | lavaggio (cleaning) contro repair: si controllano in modo diverso |

---

## 1. Il piano, dalla lista delle priorità

Priorità: 1 = la più importante. Scadenze della lista.

| # | Cosa | Priorità | Scadenza | Sezione |
|:-:|---|:-:|---|:-:|
| 1 | Correzione del PDF PVRM340 (formato nuovo della stampa) | 1.0 | 22-12 | 2.1 |
| 2 | DT del lavaggio: ciclo di lavaggio controllato con cartellino e RN | 1.0 | 22-12 | 2.2 |
| 3 | DT caricato dall'utente (se manca, ciclo fermo) + colonna DT | 1.1 | 23-01 | 2.3 |
| 4 | Date di emissione e revisione del DT | 1.1 | 23-01 | 2.4 |
| 5 | Frontespizio: numero e descrizione dell'operazione | 1.1 | 23-01 | 2.5 |
| 6 | P/N indicato nell'RN | 1.2 | 23-01 | 2.6 |
| 7 | Task code della descrizione presente nell'RN, con la SP giusta | 1.2 | 23-01 | 2.7 |
| 8 | Come il 7, seguendo i rimandi da un RN a un altro | 1.3 | 23-01 | 2.7 |
| 9 | Avvisi nuovi nel DT: verbale e «ATTENZIONE» | 1.3 | 23-01 | 2.8 |
| 10 | Prodotto chimico e codice SAP | 1.3 | 23-01 | 2.9 |
| 11 | Firme presenti e leggibili | 1.5 | 23-01 | 2.10 |
| 12 | Verbale CND: P/N e scheda FPI | 1.5 | 23-01 | 2.11 |
| 13 | Schede di processo aggiornate: dal NAS a S3, ingestion, versioni | 2 | — | 3.1 |
| 14 | Lettura dei data module (DMC) caricati dall'utente | 2 | — | 3.2 |
| 15 | Lettura delle RDR-QA | 2 | — | 3.3 |
| 16 | Controllo del timbro | 3 | — | 4 |
| 17 | Pagina (e riga) dove si è trovato, anche nei Warning | 4 | — | 5 |
| 18 | Leggibilità: colori e testi più corti | 4 | — | 5 |
| 19 | Controllo dei documenti su S3 | — | — | 3.5 |
| 20 | Generazione del ciclo da un RDR | 5 | 26-02 | 6 |

Le note «Errori EJ200» (avvisi da togliere, scheda mancante, ingestion del logo) non sono nella
lista: stanno nella sezione 5, da mettere in ordine con l'utente.

---

## 2. Il dettaglio tecnico (DT) negli EJ200 (priorità 1)

Oggi la v2 controlla l'operazione contro i documenti citati (RDR, RN, EF). Il cliente vuole che
controlli anche il **DT** dell'operazione, cioè il cartellino operativo con le istruzioni di
officina, e che usi il DT per decidere quello che il manuale non dice.

**Come entra il DT.** I cartellini non sono su S3: li **carica l'utente** a ogni validazione,
insieme al ciclo (i cartellini e, dove servono, i data module). Regole EJ200 di sempre: il file
caricato resta su disco solo mentre la validazione gira, poi si cancella; niente copie sul PC.
Più avanti, se i cartellini stanno in una cartella da cui si può copiare in automatico, si
possono mettere nella conoscenza come i documenti (strada già descritta: copia su S3, ingestion,
ricerca del DT citato).

**Cosa serve dal frontend.** Un campo per caricare i DT (più file), una colonna nuova «DT /
dettaglio tecnico» e, per il ciclo fermo, il messaggio che chiede il DT. Il frontend lo cambia
chi lo cura, da solo (D1): la v2 manda i campi nuovi accanto a quelli di oggi, senza toglierne
né rinominarne, così il frontend vecchio continua a funzionare.

### 2.0 Com'è fatto un DT (visto dall'utente il 15-12)

Esempio: il cartellino dell'operazione 020 di un ciclo di lavaggio EJ200, PDF di 6 pagine. Il
formato è lo stesso per tutte le operazioni. Lo carica l'utente.

- **Cartiglio in alto, uguale su ogni pagina** («TECHNICAL DATA SHEET»):
  - *Revision*: numero e data della revisione («3 del gg/mm/aaaa»);
  - *Router* e *Router Description*: codice e descrizione del ciclo;
  - *Operation Description*: la descrizione dell'operazione;
  - *Sheet*: «1 di 6», «2 di 6», …;
  - *Engine*: il motore; *OEM Technical Documentation*: i documenti (qui «R.N. VARIE»);
  - *Operation Category (V/N)*, *Rep ID*, *Operation*: il numero dell'operazione;
  - *Compiler*, *Checker*, *Approver*: chi l'ha scritto, controllato, approvato;
  - *Date*: la data di emissione.
- **Tabella, una riga per pezzo:**
  - *Particolare (RN)*: nome del pezzo e RN;
  - *P/N (U.I.N.) (S.I.N.)*: uno o più P/N e altri due numeri tra parentesi;
  - *Q.tà*;
  - *Scheda applicabile*: la scheda, il data module (codice `E2-…`) e il metodo
    («METODO A», «METODO B»);
  - *Immagine*: la foto del pezzo (una riga può non averla).
- **In fondo a ogni pagina:**
  - la tabella *Revision* (data, chi approva, cosa è cambiato);
  - il codice del modulo con la sua data.

Cosa ne segue:
- **Quale operazione:** il DT giusto si trova da *Router* + *Operation* del cartiglio. Il nome
  del file non serve.
- **Frontespizio (2.5):** si controlla dal cartiglio.
- **Date (2.4):** *Date* è l'emissione, *Revision* la revisione.
- **Righe (2.2, 2.6):** sono le coppie RN ↔ P/N ↔ data module da controllare.

**Controlli possibili dal solo codice, senza modello** (visti sull'esempio, da confermare):
- lo stesso RN su due pezzi diversi: succede tra le pagine 5 e 6;
- il numero della revisione nel cartiglio non torna con le righe della tabella *Revision*
  (revisione 3, ma solo 2 righe);
- cartiglio diverso tra le pagine (ciclo, operazione, revisione);
- *Sheet* che salta una pagina;
- una riga senza immagine;
- una riga senza metodo o senza data module.

### 2.1 Correzione del PDF PVRM340 (1.0, 22-12)

- **Cosa:** esiste un formato di stampa nuovo, PVRM340. È come la PVRM320: cambia solo la parte
  in alto (detto dall'utente il 15-12).
- **Fatto:** il parser riconosce anche la scritta «PVRM340» (prima la stampa finiva letta dal
  modello). Colonne e operazioni si leggono come la PVRM320.
- **Da provare sul PC:** se la parte in alto ha etichette diverse (CICLO, DESCR.CICLO,
  PROGETTO, RIPARAZIONE, NOTE), codice del ciclo, motore o riparazione possono uscire vuoti:
  COPILOT passo 1b.

### 2.2 Il ciclo di lavaggio (1.0, 22-12)

- **Cosa:** la pipeline deve distinguere un ciclo (o un'operazione) di **lavaggio** da uno di
  **riparazione**. Solo per il lavaggio:
  1. si prende il cartellino operativo del lavaggio (caricato dall'utente);
  2. si controlla l'RN citato e il **data module** dentro l'RN;
  3. se tornano, l'operazione è OK, con scritto «controllato solo cartellino, RN e data module»;
  4. su quelle operazioni non si controlla altro.
- **Come si riconosce (proposta, D3):** nel DT di esempio la descrizione del ciclo dice
  «CLEANING» e quella dell'operazione «LAVAGGIO». Quindi è lavaggio un'operazione con
  «LAVAGGIO» o «CLEANING» nella descrizione, oppure tutte le operazioni di un ciclo con
  «CLEANING» nella descrizione del ciclo. Da confermare con l'utente.
- **Il controllo, riga per riga del DT (2.0), spiegato dall'utente il 15-12:**
  1. dalla riga si prendono l'RN (colonna *Particolare*), il P/N e il data module (colonna
     *Scheda applicabile*, solo il codice `E2-…`: scheda e metodo non si controllano sull'RN);
  2. l'RN si apre dalla conoscenza su S3 (già ingestionato). Il DT lo cita senza revisione:
     si prende la revisione più recente;
  3. nell'RN deve esserci il **P/N** (di solito a pagina 1, riga «PART NUMBER», anche con due
     P/N) e il **data module** (di solito a pagina 2, «Cleaning Procedure: clean in
     accordance with SP …»);
  4. tutto dal codice, senza modello: si cercano i due codici nel testo dell'RN e si dice la
     pagina dove sono;
  5. esiti: tutte le righe tornano → OK «controllato solo cartellino, RN e data module», con le
     pagine; P/N o data module assente → avviso con la riga del DT; RN non su S3 → Warning
     «RN non nella conoscenza»;
  6. gli altri controlli dell'operazione sono N/A «lavaggio: controllato solo il cartellino».
- **Esempio (riga 1, corpo scatola ingranaggi):** nell'RN il P/N della riga è a pagina 1
  (accanto a un secondo P/N), il data module a pagina 2 sotto «Cleaning Procedure» → OK.
- **Righe con due RN e due P/N** (ultima pagina dell'esempio): la tabella *Revision* le lega a
  coppie (primo RN ↔ primo P/N, secondo RN ↔ secondo P/N). Forse sono i «pair di RN» (D5).
- **Serve:** un ciclo di lavaggio con il suo cartellino e l'RN; dove sta il data module del
  lavaggio (nella base dati dei manuali EJ200: percorso negli appunti).

### 2.3 DT caricato dall'utente, ciclo fermo se manca, colonna nuova (1.1)

- **Cosa:** se un'operazione cita un DT che l'utente non ha caricato, il controllo si **ferma** e
  chiede di caricarlo. Se un controllo non si può fare per un'informazione che manca: Warning
  «mancano informazioni». Nella risposta una colonna nuova con il DT dell'operazione.
- **Come:** il parser legge il riferimento al DT dell'operazione; la v2 cerca tra i file caricati
  quello giusto (dal numero o dal frontespizio, 2.5). DT citato e non caricato: ciclo fermo
  (come il DR che ferma il ciclo), con l'elenco dei DT da caricare. Il testo del DT va anche al
  controllo della descrizione, accanto all'RN.
- **Foto e disegni nel DT:** sulle foto un controllo veloce (cosa si vede, se torna con
  l'operazione); sui **disegni** leggere il più possibile (quote, note, materiali) e controllarli
  con il ciclo e l'RN. Immagini diverse dello stesso punto (per esempio la figura dell'SPM e
  quella del DT) devono combaciare. Per i disegni forse serve un modello più forte di Haiku:
  si misura su 5-10 disegni (costo e qualità).

### 2.4 Date del DT (1.1)

- **Cosa:** controllare prima la **data di emissione**, poi, se c'è ed è più recente, la **data
  di rilievo** (revisione). Un DT o una scheda vecchia: verificare che le date siano aggiornate.
- **Come:** il codice legge le date dal frontespizio e le confronta con la data dell'RN e del data
  module citati (e con la revisione della scheda): DT più vecchio del documento che lo regge →
  Warning «DT forse non aggiornato».
- Nel DT (2.0) *Date* è l'emissione e *Revision* («N del gg/mm/aaaa») è la revisione, che
  deve anche tornare con l'ultima riga della tabella *Revision* in fondo.
- **Da chiarire:** contro quale data si confronta (D4).

### 2.5 Frontespizio del DT (1.1)

- **Cosa:** sul frontespizio del DT numero dell'operazione e descrizione del ciclo devono essere
  quelli del ciclo.
- **Come:** dal codice, senza modello: numero uguale, descrizione con le stesse parole chiave.
  Diverso → Error «DT di un'altra operazione».

### 2.6 P/N nell'RN (1.2)

- **Cosa:** verificare che l'RN citato valga per il P/N del pezzo del ciclo.
- **Come:** il P/N si legge dalla stampa; il codice lo cerca nella parte di applicabilità
  dell'RN. Non c'è → Warning «RN non indicato per questo P/N». Negli appunti c'è anche
  «controllare tutti i pair di RN» nel lavaggio: da capire (D5).

### 2.7 Task code della descrizione dentro l'RN, con la SP giusta (1.2 e 1.3)

- **Cosa:** quando la descrizione dell'operazione ha le diciture «FONTE OEM», «CHANGE», «TASK»
  (esempio da chiedere al collega), il codice citato va riconosciuto:
  - **RN:** l'RN deve valere per il P/N e dentro deve esserci il rimando al task code
    (`E2-…`);
  - **E2** (data module): stesso controllo sul data module;
  - **altro:** se non abbiamo il file per verificare, Warning.
  Inoltre la SP associata al task deve essere quella giusta, dal file delle schede.
- **Rimandi a catena (1.3):** un RN può rimandare a un altro RN, che ha il task: il codice segue
  i rimandi (al massimo 2-3 salti) e dice il percorso «trovato in RN-100 → RN-200».
- **Come:** tutto dal codice (si cerca il codice nel testo, come oggi per i task EJ200);
  il file della SP collega task e scheda.

### 2.8 Avvisi nuovi nel DT: verbale e «ATTENZIONE» (1.3)

- **Cosa:**
  - la scheda deve essere applicabile al **contenuto** del DT (esempio: il verbale CND parla di
    silicone ma nell'immagine il silicone non c'è → avviso);
  - se l'RN scrive un'informazione e il cartellino non la riporta → avviso; se l'informazione è
    nella descrizione e c'è un controllo dei parametri, va bene;
  - le scritte «ATTENZIONE» del DT diventano avvisi da guardare.
- **Come:** confronto RN ↔ DT con il modello, come oggi manuale ↔ descrizione, con la citazione
  ritrovata dal codice; le scritte «ATTENZIONE» le trova il codice.

### 2.9 Prodotto chimico e codice SAP (1.3)

- **Cosa:** se l'operazione indica un prodotto chimico o un consumabile, verificare il codice SAP
  anche sul cartellino; verificare se c'è la dicitura «cod. SAP».
- **Come:** il codice cerca il prodotto e il codice SAP nella descrizione e nel DT; diversi o
  assenti → Warning. **Da chiarire:** da dove viene l'elenco dei codici SAP (MOS?) (D6).

### 2.10 Firme (1.5)

- **Cosa:** le firme sul DT devono esserci; lettura della firma obbligatoria.
- **Come:** il modello guarda l'immagine del campo firma: c'è / non c'è (non chi ha firmato).
  Manca → Error o Warning (D7).

### 2.11 Verbale CND: P/N e scheda FPI (1.5, 23-01)

- **Cosa:** il verbale CND collega il P/N alla scheda FPI: la scheda FPI del ciclo deve essere
  quella del verbale per quel P/N.
- **Come:** il verbale si scarica da MOS (o da una base dati: negli appunti «verbale CND → SQL»)
  e diventa una tabella P/N → scheda FPI nella conoscenza; il controllo della scheda la usa.
- **Serve:** un estratto del verbale e chi può darci l'accesso.

---

## 3. Dati e conoscenza (priorità 2)

### 3.1 Schede di processo aggiornate (2)

- **Cosa:** la tabella aggiornata delle schede sta sul NAS: va copiata su S3, passata
  dall'ingestion, con il controllo delle versioni. Anche la tabella di correlazione delle SP.
- **Come:** copia in `raw/` (a mano la prima volta, poi automatica), ingestion delle schede come
  oggi, `process_sheets.json` con edizione e data; la v2 usa sempre l'ultima versione e lo
  dice.
- **Da chiarire:** la cella della lista è tagliata («non mascherat…»): cosa dice (D8).

### 3.2 Data module caricati dall'utente (2)

- **Cosa:** l'utente carica il codice del data module e il codice del task (DMC + task code); la
  v2 tira fuori il testo di quel task dal data module. Da capire se conviene ingestionare tutti i
  data module.
- **Come:** come il DT (2.3), caricato con il ciclo; il task si trova nel testo come i task dei
  manuali (`kb/task_text.py`). Se diventano tanti: nella conoscenza EJ200.

### 3.3 RDR-QA (2)

- **Cosa:** leggere le RDR-QA. Il codice scritto nel ciclo (nella nota della 010, «QA») si trova
  solo dentro il file, nel campo «Orig. Ref. No.»: va messo nell'indice.
- **Come:** l'ingestion legge il campo e lo mette tra i nomi del documento; la v2 trova la RDR-QA
  da quel codice.

### 3.4 Targhe aggiornate

- **Cosa:** prendere le targhe aggiornate (Redshift?) e capire se spostarle.
- **Come:** in QA la v2 legge già le macchine attive da Redshift, come la v1; da chiarire se il
  cliente parla dei dati TM (D9).

### 3.5 Documenti su S3

- **Cosa:** fondamentali le RDR, RN e RI dal 2023: controllarne il contenuto; chiedere se
  cancellare il resto.
- **Come:** un conteggio per tipo e anno (come `ej200-scegli`, solo numeri) e la lista dei
  documenti incompleti dell'ingestion.

---

## 4. Controllo del timbro (priorità 3)

- **Cosa:** nelle tabelle «pre» e «post» controllare il campo dove va il timbro. Nei casi «IF»
  (condizioni) verificare se c'è uno spazio dove scrivere la condizione scelta.
- **Come:** dal codice sul testo della stampa (o del DT): campo presente / spazio per la
  condizione presente.
- **Da chiarire:** dove stanno le tabelle pre e post (stampa o DT) e la nota «se controllo p/n a
  il contenuto del se» (D10).

---

## 5. Leggibilità e avvisi da togliere (priorità 4, e note «Errori EJ200»)

**Dalla lista (4):**
- **Pagina e riga dove si è trovato**, anche nei Warning (oggi solo negli OK: «Trovato in …,
  pag. N»).
- **Colori solo su Info, OK ed Error**; il testo dentro in nero o bianco, più leggibile. È il
  frontend: serve il collega (D1).

**Dalle note «Errori EJ200»:**
- **OK più corti:** togliere ridondanze e consigli (esempio della 005: «collaudo su macchina di
  contatto: non nominati nel documento fonte»); lasciare solo il riferimento alla pagina. Troppi
  OK con «Da guardare a mano».
- **Il manuale non basta:** se i punti che mancano nel documento sono nella scheda di processo,
  non è un avviso.
- **Rimozione delle protezioni** non scritta nel documento: buona pratica, non un Warning.
- **Tutto il contenuto della descrizione** deve trovarsi nei documenti: se no Warning, oppure
  deve essere scritto nel DT.
- **Operazioni ramificate** dentro altre: da capire (D11).
- **Colonna scheda EJ200:** Warning quando la scheda di processo non c'è (oggi N/A grigio).
- **«Completed with Warnings»** nella testata quando ci sono Warning: è il frontend (D1).
- **Ingestion:** errore sul logo nei documenti, da riguardare.
- **SAP e attrezzature:** controllo delle attrezzature? Da valutare.

---

## 6. Generare un ciclo da un RDR (priorità 5, 26-02)

### 6.1 Come lo fa oggi una persona

1. Legge l'RDR.
2. Scrive il ciclo partendo dalle SP e dal DR; cerca su MOS un ciclo simile.
3. Su MOS crea l'ID del ciclo, riferito al pezzo: sigla EJ e poi la riparazione (`ej-xxxxxx-a1`).
4. Personalizza il ciclo: attrezzi e consumabili.
5. Prepara il DT (immagini dal manuale o da altre parti).
6. Inserisce le schede di processo o le chiede ai processi speciali (solo cleaning, FPI e
   pochi altri).
7. Verifica: si firma il ciclo, si aggiungono i tempi, si fa la revisione, si rilascia.

Per montaggio e smontaggio (cartelle «montaggio», da `A0-005`) si parte dal primo cartellino
operativo: i **data module** dicono la sequenza delle operazioni, e dalla sequenza si compone il
ciclo. La numerazione delle operazioni è libera.

### 6.2 Lo scheletro di un ciclo di riparazione

| Op. | Cosa | Da dove |
|---|---|---|
| 005 | descrizione e RDR | RDR |
| 010 | prelievo | fisso |
| 020 | presa in carico | fisso |
| 050 | raccordatura | RDR |
| 060 | attacco acido | RDR + tabella dell'attacco |
| 070 | FPI | RDR + tabella FPI |
| 075 | marcatura | RDR, se «Parts to be marked with RDR No = Yes» |
| 080 | collaudo (con verifica diventa eventuale) | fisso |
| 090 | preservazione | fisso |
| 100 | collaudo finale (checklist con l'ordine delle operazioni fatte) | fisso |

Le operazioni 050-075 vengono dall'RDR; le altre sono fisse.

### 6.3 Targhe, schede e DT

- **Targhe:** non si possono sapere dall'RDR. Si scarica un elenco da MOS e si propongono le
  macchine possibili, per aiutare a scegliere.
- **FPI:** la tabella di correlazione (FPI → SP, per codice del task) dà la riga: si scrivono le
  informazioni importanti di quella riga, l'impianto («SP 99») e gli altri dati.
- **Attacco acido (swab etch):** stessa cosa con la sua tabella; se il task non c'è, la scelta
  resta allo specialista (esempio: «Carry out local etching on the repaired areas. Refer to
  E2-…»). Guardare se l'operazione rimanda ad altre.
- **DT:** si mette quando il testo dell'operazione è troppo lungo, o quando nella SP o nell'RDR
  c'è un'immagine: nella bozza una colonna «DT: sì», poi il DT lo crea la persona.

### 6.4 Uscita

Un **Excel** che la persona può modificare: operazioni, descrizioni, codici, colonna DT, macchine
proposte, e per ogni riga da dove viene (riga dell'RDR o passo fisso). La bozza passa dai
controlli della v2 prima di uscire; la firma resta alla persona.

### 6.5 Come si costruisce

Il principio della v2: **il codice trova il dove, il modello propone, il codice controlla.**

1. **Requisiti dall'RDR:** il modello legge l'RDR a sezioni e ne tira fuori riparazioni,
   ispezioni, limiti, marcatura, con le righe citate; il codice ritrova ogni citazione.
2. **Scheletro:** il codice mette le operazioni fisse (6.2) e quelle dell'RDR in ordine.
3. **Codici:** FPI e attacco acido dalle tabelle di correlazione; macchine proposte dall'elenco
   MOS; dove non si sa, «da scegliere».
4. **Descrizioni:** dal modello, solo con numeri e parole dell'RDR; il codice li ricontrolla.
5. **Validazione:** la bozza passa dai controlli della v2 (al massimo 3 giri di correzione).
6. **Excel** per la persona.

Prove: 10-20 coppie RDR → ciclo già approvato; misure: operazioni giuste, codici uguali, numeri
giusti, costo e tempo.

---

## 7. Da chiarire con l'utente

| # | Domanda |
|:-:|---|
| D1 | ✅ Il frontend lo cambia da solo chi lo cura. La v2 aggiunge campi, non ne toglie. |
| D2 | ✅ DT e cartellino operativo sono la stessa cosa. È un PDF di più pagine (2.0); resta da vedere se ha il testo o è un'immagine (COPILOT passo 1d). |
| D3 | Lavaggio: è giusta la proposta del 2.2 («LAVAGGIO»/«CLEANING» nella descrizione dell'operazione o del ciclo)? È lavaggio tutto il ciclo o solo alcune operazioni? |
| D4 | Date del DT: contro cosa si confrontano (data dell'RN, del data module, della scheda)? |
| D5 | «Controllare tutti i pair di RN» nel lavaggio: sono le righe del DT (RN ↔ P/N ↔ data module), da controllare tutte? |
| D6 | Codici SAP: da dove si prende l'elenco giusto? |
| D7 | Firma mancante: Error o Warning? |
| D8 | Riga 15 della lista: «aggiornamento SP da NAS - non mascherat…»: cosa dice tutta? |
| D9 | «Targhe macchina Redshift?»: le macchine attive o l'elenco delle targhe con la funzione? |
| D10 | Timbro: dove sono le tabelle pre e post? Cosa vuol dire «se controllo p/n a il contenuto del se»? |
| D11 | «Operazioni ramificate dentro altre»: un esempio? |
| D12 | Scadenze: 22-12 vale per le due voci 1.0, 23-01 per tutto il gruppo 1, 26-02 per la generazione? |
| D13 | La presentazione (sezione 8) serve ancora o si toglie? |
| D15 | Lavaggio: il data module basta trovarlo in qualunque punto dell'RN o deve stare sotto «Cleaning Procedure»? (Nell'RN c'è anche un altro data module, per l'esame visivo.) Se manca P/N o data module: Error o Warning? |
| D14 | I controlli dal solo codice del 2.0 (stesso RN su due pezzi, numero di revisione, riga senza immagine) vanno bene? Come Error o Warning? |

---

## 8. Presentazione di 5 minuti, senza slide

Per un cliente che non è tecnico: niente parole come parser, modello, Redshift, task. I numeri
vengono da `MEMORIA.md` (sezioni 1 e 9).

### 8.1 Scaletta

| # | Cosa dire | Tempo |
|:-:|---|:-:|
| 1 | Il problema: controllare un ciclo a mano è lungo e un errore può sfuggire | 30 s |
| 2 | La versione di prima: aiutava, ma a volte dava errori falsi | 30 s |
| 3 | L'idea nuova: le regole le controlla il programma, il manuale lo legge l'assistente, e ogni risposta ha la prova | 1 min |
| 4 | I risultati, in quattro numeri | 1 min |
| 5 | Cosa vede chi la usa | 1 min |
| 6 | Cosa manca e cosa viene dopo | 45 s |
| 7 | Chiusura in una frase | 15 s |

### 8.2 Il discorso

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

### 8.3 Tutte le migliorie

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
