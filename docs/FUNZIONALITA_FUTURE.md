# Funzionalità future

Cosa chiede il cliente, in che ordine si fa e a che punto siamo. Viene dagli appunti dell'utente,
dal suo Excel delle priorità e dalle cose rimaste indietro (riscritto il 22-12-2026). Esempi
inventati: i codici veri e i percorsi delle cartelle restano negli appunti sul PC.

**Com'è fatto il file:** prima le tabelle, una per argomento; poi il dettaglio di ogni voce ancora
aperta; poi le domande; in fondo ogni riga degli appunti con la voce in cui è finita.

**Come si leggono le tabelle**

- **N.:** l'ordine di esecuzione, riparte da 1 in ogni argomento. Segue le priorità del cliente, ma
  prima viene ciò che serve alle altre voci. «–» = già fatto.
- **Difficoltà** (stima): **bassa** = poche regole · **media** = un controllo o una lettura nuova ·
  **alta** = dati nuovi, immagini o molti casi diversi · **?** = prima va capito il problema.
- **Prio.:** quella dell'Excel (1 = prima). «—» = nell'Excel non c'è.
- **Stato:** ✅ fatto · 🟡 in parte o da provare · ❌ da fare · ⏸ fermo: aspetta una risposta (Q1,
  Q2… nelle domande) o un'altra voce.

| Argomento | Scadenza | In breve |
|---|---|---|
| 1. PVRM340 e agente | 22-12-2026 | quasi chiuso |
| 2. Controlli nuovi | 23-01-2027 | quasi tutto da scrivere |
| 3. DT, cartellini operativi | lavaggio 22-12-2026, il resto 23-01-2027 | lavaggio scritto, manca la prova vera |
| 4. Dati e ingestion | senza data | **adesso**: sistemare l'ingestion; poi i documenti caricati a mano (4.9) |
| 5. Produzione | la decide l'utente | rimandata |
| 6. Generazione dei cicli | 26-02-2027 | non iniziata |

**Ordine tra gli argomenti** (deciso dall'utente): prima l'agente, poi i controlli nuovi. Il DT resta
nel ramo `dt` e va in QA solo dopo la produzione. La generazione è l'ultima. Le scadenze sono
indicative: prima si fa, meglio è.

---

## Le tabelle

### 1. PVRM340 e agente (ramo `main`)

| N. | Funzionalità | Che cosa fa | Difficoltà | Prio. | Stato |
|:-:|---|---|:-:|:-:|---|
| 1.1 | Conto del manuale | Riconosce che 0,31 mm è 1,25 volte un difetto di 0,25 mm | bassa | — | 🟡 corretto, da portare in QA |
| 1.2 | Error con i due lati | «Nel ciclo: … Nel manuale: …» | bassa | — | 🟡 da provare |
| 1.3 | Chat vecchie | Le chat precedenti devono restare salvate | ? | — | ✅ in QA dal 22-12 |
| 1.4 | Pagina e riga nei Warning | Dice dove guardare anche quando c'è un avviso | bassa | 4 | 🟡 |
| 1.5 | Leggibilità | Colore solo su Info, OK, Error; testo nero o bianco | bassa | 4 | 🟡 colori: frontend |
| 1.6 | Warning nella colonna Scheda | Avviso se la scheda di processo EJ200 non si trova (ciclo D1) | bassa | — | ⏸ dopo 4.2 |
| 1.7 | «Il manuale non basta», ma c'è nella scheda | Se il punto è nella scheda di processo non è un avviso | media | — | ⏸ dopo 4.2 |
| – | Lettura del PVRM340 | Come il PVRM320, anche con testate mai viste | media | 1.0 | ✅ provato con testate inventate |
| – | OK puliti | Solo dove si è trovato: niente consigli, testi doppi o «non nominato nel documento» (caso della 005) | media | — | ✅ |
| – | Meno «Da guardare a mano» | Negli OK resta solo se c'è un numero o un limite | bassa | — | ✅ |
| – | Contenuto della descrizione | Warning se un numero, un limite, un materiale o un codice non si trova (EJ200) | alta | — | ✅ manca il DT: 3.3 |
| – | Rimozione delle protezioni | È buona pratica: non è un Warning | bassa | — | ✅ |
| – | «Completed with Warnings» | La testata cambia se ci sono Warning | bassa | — | ✅ |

### 2. Controlli nuovi (ramo `main`)

Riguardano il ciclo, quindi si possono fare anche senza DT (nell'Excel sono sotto «inserimento DT»).

| N. | Funzionalità | Che cosa fa | Difficoltà | Prio. | Stato |
|:-:|---|---|:-:|:-:|---|
| 2.1 | P/N nella RN | La RN citata deve valere per il P/N del ciclo | media | 1.2 | ❌ |
| 2.2 | Task code nella RN | Il task code dell'operazione (`E2-…`) deve comparire nella RN citata | media | 1.2 | 🟡 |
| 2.3 | Da una RN all'altra | Se la RN rimanda a un'altra RN, si cerca anche lì, fino a 3 salti | alta | 1.3 | ❌ |
| 2.4 | «FONTE OEM», «CHANGE», «TASK» | Capisce se il codice è una RN, un `E2-…` o altro, e lo controlla di conseguenza | media | 1.2 | ⏸ Q2 |
| 2.5 | Scheda giusta per il task | Al task code deve corrispondere la scheda di processo giusta | media | 1.2 | ⏸ dopo 4.2 |
| 2.6 | Prodotto chimico | Se c'è, controlla il codice SAP e la scritta «cod. SAP» | media | 1.3 | ⏸ Q3 |
| 2.7 | Verbale CND | La scheda FPI del ciclo è quella del verbale per quel P/N | alta | 1.5 | ⏸ Q4 |
| 2.8 | Timbro | Nelle tabelle pre e post c'è il campo per il timbro e, con un «IF», lo spazio per la condizione scelta | media | 3 | ⏸ Q5 |
| – | Marcatura e RDR | Il numero da marcare è quello della RDR (pagina 1) e la RDR chiede la marcatura | media | — | 🟡 scritto, da portare in QA |
| 2.9 | Attrezzature su SAP | Controlla le attrezzature scritte nel ciclo | ? | — | ⏸ da valutare con il cliente |

### 3. DT, cartellini operativi (solo ramo `dt`)

| N. | Funzionalità | Che cosa fa | Difficoltà | Prio. | Stato |
|:-:|---|---|:-:|:-:|---|
| 3.1 | Prova con un DT vero | Finora solo dati inventati | bassa | 1.0 | ❌ |
| 3.2 | DT anche nelle riparazioni | Dei DT caricati si controlla l'intestazione: ciclo, data, revisione, descrizione | media | 1.1 | ✅ da provare |
| 3.3 | Descrizione cercata anche nel DT | Un punto che il manuale non dice, ma il DT sì, non è un avviso | media | — | ❌ |
| 3.4 | Ciclo fermo se manca il DT | Si ferma e chiede di caricarlo; oggi è un Warning | media | 1.1 | ❌ Q6 |
| 3.5 | Contenuto della RN nel DT | Un'informazione della RN che manca nel DT è un avviso | alta | 1.3 | ❌ |
| 3.6 | Firme | Devono esserci e leggersi; se mancano, Error | media | 1.5 | ❌ Q7 |
| 3.7 | Foto | Controllo veloce: danno poche informazioni | media | — | ❌ |
| 3.8 | Disegni | Legge il più possibile (quote, note, materiali) e lo confronta con ciclo e RN | alta | — | ❌ |
| 3.9 | Figure uguali | La figura del manuale e quella del DT devono combaciare | alta | — | ❌ |
| 3.10 | Scheda e contenuto | La scheda o il verbale valgono per quello che si vede: se parla di silicone, il silicone deve esserci | alta | 1.3 | ⏸ dopo 2.7 e 3.8 |
| 3.11 | Codice SAP sul DT | Il controllo 2.6 anche sul cartellino | media | 1.3 | ⏸ Q3 |
| – | Lavaggio riconosciuto | «CLEANING» nella descrizione del ciclo: si controlla il cartellino e anche tutto il resto del ciclo | media | 1.0 | ✅ |
| – | Controllo del lavaggio | Per ogni riga: RN, P/N e data module, anche seguendo le altre RN; due RN e due P/N vanno a coppie | alta | 1.0 | ✅ |
| – | DT contro ciclo, nel lavaggio | Le RN della voce «Task» sono nel DT; la scheda è la stessa. Se no: Error | media | 1.0 | ✅ |
| – | Caricamento a mano e colonna DT | L'utente carica il DT con il ciclo; l'esito ha una colonna sua | media | 1.1 | ✅ |
| – | Date | La data scritta nel ciclo è uguale a quella del DT; diversa: Error | media | 1.1 | ✅ |
| – | Frontespizio | Ciclo, numero e descrizione dell'operazione | media | 1.1 | ✅ |
| – | «ATTENZIONE» | Se è scritto nel DT, l'OK lo dice (non è un Warning) | bassa | 1.3 | ✅ |

### 4. Dati e ingestion

| N. | Funzionalità | Che cosa fa | Difficoltà | Prio. | Stato |
|:-:|---|---|:-:|:-:|---|
| 4.1 | Documenti mancanti | Le 3 RI non trovate: senza, C1, C2 e il supporto cuscinetto non si controllano davvero | bassa | — | ⏸ Q8 |
| 4.2 | Schede di processo dal NAS | Copia su S3, ingestion, controllo delle versioni, tabella che lega task e schede | alta | 2 | ⏸ Q9 |
| 4.3 | Data module e manuale OEM già trovati | Ingestionarli: servono alla marcatura e alle fonti | bassa | — | ❌ rimandato dall'utente |
| 4.4 | Data module caricati a mano | Con data module + codice del task si legge il testo di quel task | media | 2 | 🟡 nel lavaggio (ramo `dt`) si controllano metodo, motore e versione; il testo del task no (Q10) |
| 4.5 | RDR-QA | Trovarle dal codice scritto nel ciclo, che sta solo dentro il file | media | 2 | ❌ |
| 4.6 | Documenti su S3 | Controllare il contenuto di RDR, RN e RI dal 2023 | media | — | ❌ Q11 |
| 4.7 | Errore sul logo | Un errore visto nell'ingestion | ? | — | ⏸ Q12 |
| 4.8 | Figure dei manuali | Leggere quote e rugosità scritte nei disegni, non solo nel testo | alta | — | 🔶 durante la validazione: ✅ in QA il 22-12; nell'ingestion: da fare |
| 4.9 | RN, RI e RDR caricate a mano | L'utente le carica con il ciclo e la validazione usa solo quelle, senza la cartella dei documenti ingestionati | media | — | ❌ dopo la sistemazione dell'ingestion (cliente, 23-12); Q15-Q17 |
| – | Targhe aggiornate | Le macchine attive si leggono da Redshift | media | — | ✅ |

### 5. Produzione

| N. | Funzionalità | Che cosa fa | Difficoltà | Stato |
|:-:|---|---|:-:|---|
| 5.1 | Prove in QA rimaste | Supporto cuscinetto, un ciclo con errori, il ciclo civile più lungo, un DR nel modulo sbagliato | bassa | 🟡 |
| 5.2 | Misura EJ200 | Errori messi apposta su copie dei cicli, per sapere quanti ne trova | media | ❌ |
| 5.3 | Grande ingestion civile | Manuali che mancano e schede con classe e materiale | alta | ❌ |
| 5.4 | Messa in produzione | Bucket e secret di produzione, che sono diversi da quelli di QA | media | ❌ quando lo dice l'utente |

Le altre migliorie tecniche sono in `MEMORIA.md`, sezione 8.

### 6. Generazione di un ciclo da una RDR

Priorità 5 per tutte.

| N. | Funzionalità | Che cosa fa | Difficoltà | Stato |
|:-:|---|---|:-:|---|
| 6.1 | Lettura della RDR | Ne ricava raccordatura, attacco acido, FPI e marcatura | alta | ❌ |
| 6.2 | Operazioni fisse | Descrizione, prelievo, presa in carico, collaudo, preservazione, collaudo finale | bassa | ❌ |
| 6.3 | Uscita in Excel | Un file che la persona può modificare | bassa | ❌ |
| 6.4 | Colonna «DT: sì» | Dice quando serve un DT, che poi fa la persona | bassa | ❌ |
| 6.5 | Controllo della bozza | Passa dai controlli della v2 prima di uscire | media | ❌ |
| 6.6 | Scheda e impianto di FPI e attacco acido | Dalle tabelle di correlazione, con il codice `E2-…` | media | ⏸ dopo 4.2 (Q13) |
| 6.7 | Targhe proposte | Un elenco da MOS per aiutare a scegliere | media | ❌ |
| 6.8 | Attrezzi e consumabili | Li propone per il ciclo | media | ❌ |
| 6.9 | Ciclo simile e ID | Cerca su MOS un ciclo da cui partire e propone l'ID del pezzo | ? | ❌ |
| 6.10 | Montaggio e smontaggio | La sequenza viene dai data module | alta | ❌ |

---

## Il dettaglio delle voci aperte

**Parole:** *RI*, *RN*, *RDR* = documenti EJ200 citati dal ciclo · *data module* (DMC) = pezzo di
manuale EJ200, codice `E2-…` · *SP* = scheda di processo · *verbale CND* = verbale dei controlli non
distruttivi, lega P/N e scheda FPI · *DT* = dettaglio tecnico, cioè il cartellino operativo.

### 1. PVRM340 e agente

Serve a dare risposte corte, con pochi avvisi e tutti utili. Prima di cambiare una risposta si chiede
all'utente.

- **1.1 Conto del manuale.** Visto in A3, 020 e 040. Ora «1,25 volte» si prende dal manuale, comunque
  il modello scriva la nota. Un valore sbagliato (0,35 mm) resta un Warning.
- **1.2 Error con i due lati.** È in QA, ma nessun ciclo provato ha avuto un Error: si vede con «A3
  errori».
- **1.3 Chat vecchie.** In QA il 22-12 nella barra ci sono le chat civili (dal 9 al 16-12) e una sola
  EJ200, quella aperta: le altre validazioni EJ200 del giorno mancano. Al cliente non ne resta nessuna.
  Su S3 però ci sono: va capito perché l'elenco non arriva alla barra.
- **1.4 Pagina e riga.** La pagina c'è negli OK (con paragrafo e passo negli EJ200) e in una parte dei
  Warning. Manca negli altri Warning; la riga nella cella non c'è mai, è solo nel report.
- **1.5 Leggibilità.** I testi sono stati accorciati. I colori li cambia il collega che cura il
  frontend.
- **1.6 e 1.7 Schede EJ200.** Oggi la colonna Scheda è N/A perché le schede EJ200 non sono nei nostri
  dati. Con le schede si può dire se una scheda non esiste, e cercare lì quello che il manuale non dice.

### 2. Controlli nuovi

Servono a verificare che i documenti citati siano **giusti per quel pezzo**, non solo che esistano.
Li fa il codice, senza modello. Il lavaggio (ramo `dt`) cerca già il P/N nella RN e segue i rimandi:
si riusa quella parte. Il rischio sono gli avvisi falsi: si provano prima sui cicli già visti in QA.

- **2.1 P/N nella RN.** Il P/N si legge dalla stampa e si cerca nella parte della RN che dice per quali
  pezzi vale. Se non c'è: Warning «RN non indicata per questo P/N».
- **2.2 Task code nella RN.** Esempio degli appunti: operazione 030. Oggi il codice si cerca in tutti i
  documenti citati dal ciclo e, se non c'è, nel resto del catalogo. Manca: cercarlo proprio nella RN che
  l'operazione cita.
- **2.3 Da una RN all'altra.** Sono le «operazioni ramificate» degli appunti: una RN rimanda a un'altra
  RN, che ha il P/N o il task. Si seguono al massimo 3 salti e si scrive il percorso: «trovato in RN-100
  → RN-200». Nell'Excel c'è una RN vera da usare come esempio.
- **2.4 «FONTE OEM», «CHANGE», «TASK».** Quando la descrizione ha queste scritte: se il codice è una RN,
  si fanno 2.1 e 2.2; se è un `E2-…`, si fa lo stesso controllo sul data module; se è altro e non
  abbiamo il file, Warning.
- **2.5 Scheda giusta.** La tabella delle schede (4.2) dice quale scheda va con quale task.
- **2.6 Prodotto chimico.** Vale anche per i consumabili. Codice SAP diverso o assente: Warning.
- **2.7 Verbale CND.** Il verbale diventa una tabella P/N → scheda FPI e si confronta con il ciclo.
- **2.8 Timbro.** Si controlla solo che il campo ci sia, non che il timbro sia stato messo.

### 3. DT, cartellini operativi

Il DT dice in officina quello che il manuale non dice. Lo **carica l'utente** con il ciclo: non va su S3
e non si ingestiona. Com'è fatto e come si legge: `DOCUMENTAZIONE.md` 6.7, sul ramo `dt`.

- **3.1 Prova vera.** Un ciclo di lavaggio con il suo cartellino e le RN già su S3. La data «D.T.» stampata
  sopra l'operazione è quella dell'ultima modifica del DT (visto il 23-12).
- **3.2 DT nelle riparazioni.** Fatto sul ramo `dt`: data, frontespizio e «ATTENZIONE» anche per i cicli di
  riparazione, che citano spesso «VEDI DT». Il contenuto del DT è la 3.3.
- **3.3 Descrizione e DT.** Dagli appunti: tutto il contenuto della descrizione va trovato, «oppure da
  specificare nel dettaglio tecnico». Toglierebbe Warning come quello della figura del DT nel ciclo D1.
- **3.4 Ciclo fermo.** Il DT che manca ferma il controllo e il messaggio dice quali DT caricare. Se un
  singolo controllo non si può fare: Warning «mancano informazioni». Tocca anche il frontend.
- **3.5 RN e DT.** Se la RN scrive un'informazione e il cartellino no, è un avviso. Se però
  l'informazione è nella descrizione del ciclo e i suoi parametri sono controllati, va bene così.
- **3.6 Firme.** Compilatore, controllore e approvatore stanno nel cartiglio del DT.
- **3.7, 3.8 e 3.9 Immagini.** Sulle foto un controllo veloce, sui disegni il più possibile. Va provato
  su 5-10 disegni se basta Haiku o serve Opus (qualità e costo).
- **3.10 Scheda e contenuto.** Esempio degli appunti: il verbale CND parla di silicone, ma
  nell'immagine il silicone non c'è → avviso.

**Già deciso:** la data del ciclo si confronta con la **revisione** del DT (nei DT in italiano: l'ultima
modifica), o con l'**emissione** se non è mai stato rivisto. P/N assente nella RN: Error; data module assente: Warning. Firma mancante: Error.
Non servono: RN doppia, numero di revisione, riga senza foto.

### 4. Dati e ingestion

- **4.1 Documenti mancanti.** L'elenco con i codici è in `DOCUMENTI_MANCANTI.txt`.
- **4.2 Schede dal NAS.** È la voce che sblocca di più: 1.6, 1.7, 2.5 e 6.6. La cartella è scritta
  nell'Excel. Passi: copia su S3, ingestion, si usa sempre l'ultima versione; insieme va presa la
  tabella di correlazione delle SP.
- **4.3 Data module della marcatura.** Senza, i Warning sui codici della marcatura restano (A3 070, C3
  080, supporto cuscinetto 075). Dagli appunti: i data module stanno in un archivio con un suo numero
  di issue; il percorso è negli appunti, nella parte sul lavaggio.
- **4.4 Data module caricati.** Il pulsante c'è già e nel lavaggio si controllano (MG239). Manca: trovare il task nel file e usarne il testo.
  Va capito se conviene ingestionarli tutti.
- **4.5 RDR-QA.** Il ciclo ne scrive il codice nella nota della 010. Dentro il file è nel campo «Orig.
  Ref. No.»: l'ingestion deve leggerlo e metterlo nell'indice.
- **4.6 Documenti su S3.** Un conteggio per tipo e anno e la lista di quelli incompleti. Non si cancella
  niente senza il sì del cliente.
- **4.8 Figure dei manuali.** Due tempi. Prima (in QA dal 22-12): durante la validazione si legge solo
  la pagina con la figura, quando un valore non è nel testo. Poi: l'ingestion trascrive le quote una
  volta per tutte. Dove il disegno non si legge bene resta il Warning. Esempio: C3, 020 e 035.

- **4.9 Documenti caricati a mano.** Deciso con il cliente il 23-12: i file da ingestionare sono molti e non sono
  allineati con i loro. Fattibile: i controlli chiedono i documenti a una «conoscenza», e quella EJ200 funziona già
  anche con documenti tenuti in memoria (così girano i test). Da scrivere:
  1. il campo per i file in `/upload`, come `dt_files`, e il pulsante nel frontend (collega);
  2. la lettura di ogni PDF: tipo, codice e issue dalla prima pagina, mai dal nome del file; testo e tabelle; se è una
     scansione, trascrizione con il modello (tempo e costo da misurare su una RN vera);
  3. l'elenco di quello che manca: il ciclo dice quali documenti cita, la risposta quali caricare. Vale anche per le RN a
     cui rimanda una RN;
  4. l'impronta dei documenti nella risposta tenuta in memoria: stesso ciclo con documenti diversi = validazione nuova.

  I disegni si leggono dal PDF caricato. Le targhe restano su Redshift. I file restano in memoria e poi si cancellano.
  Solo EJ200: i manuali civili sono troppo grandi. Non si cerca più in un documento che il ciclo non cita e che nessuno ha
  caricato.

### 5. Produzione

- **5.3 Grande ingestion civile.** Si fa per ultima, appena prima di andare in produzione.
- **5.4 Messa in produzione.** Il DT va in QA solo dopo questo passo. Più avanti la v2 anche dentro il
  Copilot.

### 6. Generazione di un ciclo da una RDR

**Oggi, a mano:** si legge la RDR; si scrive la sequenza partendo da schede e DR; si cerca su MOS un ciclo
simile; si crea l'ID (sigla EJ, codice del pezzo e in fondo la riparazione, per esempio `-a1`); si
aggiungono attrezzi e consumabili; si fa il DT con le immagini del manuale; si mettono le schede o si
chiedono ai processi speciali; si verifica e si firma; si aggiungono i tempi, si fa la revisione e si
rilascia.

**Lo schema** (la numerazione è libera):

| Op. | Cosa | Da dove |
|---|---|---|
| 005 | descrizione e codice della RDR | fissa |
| 010 | prelievo | fissa |
| 020 | presa in carico | fissa |
| 050 | raccordatura | RDR |
| 060 | attacco acido | RDR e tabella dell'attacco acido |
| 070 | FPI | RDR e tabella FPI |
| 075 | marcatura | RDR, se «Parts to be marked with RDR No = Yes» |
| 080 | collaudo; con la verifica diventa eventuale | fissa |
| 090 | preservazione | fissa |
| 100 | collaudo finale, con la checklist dell'ordine delle operazioni fatte | fissa |

- **6.3 Excel.** Per ogni riga anche da dove viene. Firma, tempi e rilascio restano alla persona.
- **6.4 «DT: sì».** Quando il testo dell'operazione è troppo lungo, o nella SP o nella RDR c'è
  un'immagine. All'inizio i DT li dà la persona.
- **6.6 FPI e attacco acido.** Con il codice `E2-…` si trova la riga della tabella e si scrivono scheda,
  impianto e dati importanti. Se il codice non c'è, sceglie lo specialista. Si guarda anche se
  l'operazione rimanda ad altre.
- **6.7 Targhe.** Dalla RDR non si possono sapere: si scarica un elenco da MOS e si propongono. Per la FPI
  la macchina si ricava dalla tabella di correlazione.
- **6.10 Montaggio e smontaggio.** Si parte dal primo cartellino operativo della cartella: i data module
  danno la sequenza, e dalla sequenza si compone il ciclo.

---

## Domande aperte

| # | Domanda | Chi risponde | Serve a |
|:-:|---|---|---|
| Q1 | Chat vecchie: il cliente usa solo EJ200 o anche i cicli civili? In QA o in produzione? | utente | 1.3 |
| Q2 | Un esempio di operazione con «FONTE OEM», «CHANGE», «TASK» | collega | 2.4 |
| Q3 | Codici SAP dei prodotti chimici: da dove si prende l'elenco giusto, da MOS? | cliente | 2.6, 3.11 |
| Q4 | Verbale CND: è una tabella SQL (appunti) o un file da scaricare da MOS (Excel)? Un estratto | cliente | 2.7, 3.10 |
| Q5 | Timbro: le tabelle pre e post sono nella stampa o nel DT? Cosa vuol dire «se controllo p/n a il contenuto del se»? | cliente | 2.8 |
| Q6 | DT che manca: si ferma **tutto** il ciclo o solo l'operazione che lo cita? Negli appunti c'è sia «bloccare» sia «warning su mancato caricamento» | utente, poi cliente | 3.4 |
| Q7 | Firme: basta vedere che c'è, o bisogna leggere il nome? | cliente | 3.6 |
| Q8 | Ci mandate le 3 RI? La RN alla issue 15 va bene al posto della 09? Il manuale OEM alla 57 al posto della 56? | cliente | 4.1 |
| Q9 | Schede dal NAS «non mascherat…» (la cella dell'Excel è tagliata): cosa vuol dire, e chi può copiarle su S3? | utente, poi cliente | 4.2 |
| Q10 | Data module: ingestionarli tutti o solo quelli caricati a mano? «Aggiungere colonna» vuol dire una colonna nella risposta? | utente, poi cliente | 4.4 |
| Q11 | I documenti su S3 di prima del 2023 si possono cancellare? | cliente | 4.6 |
| Q12 | «Errore su logo»: che errore si vede, e su quale tipo di documento? | utente | 4.7 |
| Q13 | Generazione: «potrà inserire solo cleaning, fpi e …»: quali altre schede? | cliente | 6.6 |
| Q14 | Marcatura: altezza massima 6,5 mm in C3 080, 4,00 mm in A3 070 e nel supporto 075, con gli stessi data module. È giusto? | cliente | cicli in QA |
| Q15 | RN, RI e RDR che caricherete: sono PDF con il testo o scansioni? Quante pagine ha la più lunga? | cliente | 4.9 |
| Q16 | Se un documento citato non viene caricato: la validazione parte con un Warning o si ferma? (proposta: parte) | utente, poi cliente | 4.9 |
| Q17 | Nel lavaggio un ciclo cita anche decine di RN: si caricano tutte a mano? | cliente | 4.9 |

---

## Dagli appunti alle voci

Ogni riga degli appunti, come è stata interpretata e dov'è finita. Serve a non perdere niente.

| Appunto | Voce |
|---|---|
| **Errori EJ200:** formato PVRM340; completed with warning; consigli nell'OK della 005; troppi «da guardare»; ridondanze negli OK; rimozione protezioni | 1, fatti |
| Warning sulla colonna «spec» se non trova la scheda | 1.6 |
| Errore su logo | 4.7 |
| Tutto il contenuto della descrizione, oppure nel dettaglio tecnico | 1 (fatto) e 3.3 |
| Il manuale non basta, ma è nella scheda | 1.7 |
| Operazioni ramificate dentro altre = RN che rimandano ad altre RN | 2.3 |
| Targhe aggiornate; targhe da Redshift, «vedere se spostare» = restano su Redshift | 4, fatto |
| Tabella di correlazione SP | 4.2 |
| Verbale CND | 2.7 |
| Attrezzature su SAP | 2.9 |
| Chat precedenti; storico chat in QA | 1.3 |
| Codici della marcatura: togliere «per esempio», confrontare con pagina 1, vedere se da marcare | 2, scritto |
| 0,31 mm: verificare la congruenza con la RI | 1.1 |
| **DT:** foto, disegni e dati interni | 3.7, 3.8 |
| Immagini diverse che devono combaciare | 3.9 |
| Qualità, Opus o Haiku | 3.8 |
| Lavaggio: scheda e «pair» di RN; distinguere lavaggio e repair; nessun altro controllo | 3, fatti |
| Date, frontespizio, emissione e «rilievo» (= revisione), cartellini caricati a mano, colonna DT | 3, fatti |
| Se manca il DT bloccare; Warning «mancano informazioni» | 3.4 |
| Scheda applicabile e contenuto, silicone | 3.10 |
| Informazione della RN che manca nel cartellino | 3.5 |
| Prodotto chimico e codice SAP, anche sul cartellino | 2.6, 3.11 |
| Task dell'op. 030, P/N, FONTE OEM - CHANGE - TASK | 2.1, 2.2, 2.4 |
| **Schede di processo** dal NAS e versioni | 4.2 |
| Riga e pagina; colori e leggibilità | 1.4, 1.5 |
| Data module + codice del task, caricamento, colonna | 4.4 |
| Timbro, tabelle pre e post, «se» | 2.8 |
| RDR-QA nella nota della 010 | 4.5 |
| RDR, RN e RI dal 2023 | 4.6 |
| **Generazione:** sequenza, ciclo simile, ID, attrezzi, DT, schede, firma, tempi, montaggio, targhe, tabelle FPI e attacco acido, schema, Excel | 6 |
| Percorso dell'archivio per il lavaggio | 4.3 |
| **Excel:** SP giusta per il task; firme; verbale e «ATTENZIONE»; codice dell'operazione | 2.5, 3.6, 3.10, 3 (fatti) |
