# Funzionalità future

Cosa chiede il cliente e a che punto siamo (dagli appunti dell'utente, riscritto il 22-12).
Esempi inventati; i codici veri e i percorsi delle cartelle stanno negli appunti sul PC.

**L'ordine, deciso dall'utente il 22-12:**

1. **Agente** (ramo `main`): si porta avanti adesso. Prima PVRM340 e comportamento dell'agente.
2. **DT, cartellini operativi** (ramo `dt`): restano solo nel branch, li presenta l'utente più
   avanti. In QA solo quando lo dice lui.
3. **Generazione dei cicli**: più avanti.

**Parole:** *RN*, *RDR* = documenti EJ200 citati dal ciclo · *data module (DMC)* = pezzo di
manuale EJ200, codice `E2-…` · *SP* = scheda di processo · *verbale CND* = lega P/N e scheda FPI ·
*DT* = dettaglio tecnico, cioè il cartellino operativo.

---

## 1. Agente (`main`)

### 1.1 Le due fondamentali (scadenza 22-12)

**PVRM340** (priorità 1.0): ✅ scritto (MG196, MG203, MG205) e provato con sei testate inventate
(stessa risposta della PVRM320) e con testate sconosciute (letto e controllato lo stesso). Stampe vere non ci saranno; da portare in QA.

**Comportamento dell'agente** (note «Errori EJ200»):

| Cosa | Stato |
|---|---|
| OK senza consigli né commenti (es. 005 «non nominati nel documento fonte»), solo la pagina | ✅ MG195: la nota resta solo con un numero o un limite. Da rivedere in QA |
| Meno «Da guardare a mano» negli OK | ✅ MG195, come sopra |
| Niente doppioni nelle risposte | ✅ MG195 |
| Rimozione delle protezioni non scritta: buona pratica, non un Warning | ✅ MG204: N/A se l'operazione è solo quella; se è insieme ad altro, l'agente non la conta. Da vedere in QA |
| «Il manuale non basta», ma il punto è nella scheda di processo: non è un avviso | da fare; negli EJ200 servono le schede (1.3) |
| Tutto il contenuto della descrizione va trovato, se no Warning (o scritto nel DT) | da fare: vedi domanda 1 |
| Colonna scheda EJ200: Warning se la scheda non si trova (oggi N/A) | da fare: vedi domanda 2 |
| Testata «Completed with Warnings» se ci sono solo Warning | da fare nel frontend |

### 1.2 Controlli nuovi (scadenza 23-01)

| Priorità | Cosa | Stato |
|:-:|---|---|
| 1.2 | **P/N nell'RN:** l'RN citato nella descrizione vale per il P/N del ciclo | da fare; il codice c'è già per il lavaggio |
| 1.2 | **Task code nell'RN, con la SP giusta** (es. op. 030). Con le diciture «FONTE OEM», «CHANGE», «TASK» si riconosce il codice: RN o `E2-…` → si controlla che il rimando al task ci sia; altro → Warning se manca il file | in parte: il codice si cerca già nei documenti citati; mancano la SP e l'esempio (domanda 3) |
| 1.3 | **Come sopra, da un RN all'altro** (operazioni «ramificate»), fino a 3 salti | da fare; il codice c'è già per il lavaggio |
| 1.3 | **Prodotto chimico:** se c'è, controllare il codice SAP e la dicitura «cod. SAP» | fermo: domanda 4 |
| 1.5 | **Verbale CND:** la scheda FPI del ciclo è quella del verbale per quel P/N | fermo: domanda 4 |

### 1.3 Dati e altri controlli (senza scadenza)

| Priorità | Cosa | Stato |
|:-:|---|---|
| 2 | **Schede di processo dal NAS:** copia su S3, ingestion, controllo delle versioni; anche la tabella di correlazione delle SP | da fare: domanda 5 |
| 2 | **Data module caricati dall'utente** (DMC + codice del task): si legge il testo di quel task | si caricano già, per ora solo contati. Da capire se ingestionarli tutti |
| 2 | **RDR-QA** (nota della 010): il codice del ciclo è solo dentro il file, campo «Orig. Ref. No.», da mettere nell'indice | da fare nell'ingestion |
| 3 | **Timbro:** campo del timbro nelle tabelle pre e post; con un «IF», lo spazio per scrivere la condizione scelta | fermo: domanda 6 |
| 4 | **Pagina di riferimento nei Warning** | in parte: c'è negli OK e nei codici trovati in un altro documento |
| 4 | **Leggibilità:** colore solo su Info, OK, Error; testo nero o bianco | testi ✅; colori nel frontend, in parte |
| — | **Documenti su S3:** contano RDR, RN e RI dal 2023; controllarne il contenuto | da fare; chiedere al cliente se cancellare il resto |
| — | **Ingestion:** errore sul logo | da rivedere: domanda 7 |
| — | **Targhe aggiornate** da Redshift | ✅ |
| — | **Attrezzature su SAP** | da valutare |

---

## 2. DT, cartellini operativi (solo ramo `dt`)

Il DT lo carica l'utente con il ciclo; non va su S3. Com'è letto e controllato:
`DOCUMENTAZIONE.md` 6.7 (sul ramo `dt`). Provato solo con dati inventati: manca la prova con un
DT vero (COPILOT 6-14).

| Priorità | Cosa | Stato |
|:-:|---|---|
| 1.0 | **Lavaggio** (ciclo «CLEANING»): per ogni riga del DT, RN, P/N e data module; niente altro | scritto |
| 1.1 | **Colonna DT** nella risposta | scritto (v2 e frontend) |
| 1.1 | **DT mancante: ciclo fermo**, si chiede di caricarlo | da fare: oggi è un Warning |
| 1.1 | **Date:** quella scritta nel ciclo uguale alla revisione del DT, o all'emissione se non c'è; diversa → Error | scritto |
| 1.1 | **Frontespizio:** numero e descrizione dell'operazione | scritto |
| 1.3 | **«ATTENZIONE»** nel DT → Warning | scritto |
| 1.3 | **Scheda e contenuto:** un'informazione dell'RN che manca nel DT → avviso; il verbale parla di silicone e nell'immagine non c'è → avviso | da fare |
| 1.3 | **Codice SAP** anche sul DT | fermo: domanda 4 |
| 1.5 | **Firme** presenti e leggibili; se mancano → Error | da fare |
| — | **Foto:** controllo veloce. **Disegni:** leggere tutto il possibile; la figura del manuale e quella del DT devono combaciare | da fare; provare se Haiku basta |

---

## 3. Generazione di un ciclo da un RDR (priorità 5, 26-02, rimandata)

**Oggi, a mano:** si legge l'RDR, si cerca su MOS un ciclo simile, si crea l'ID del pezzo, si
aggiungono attrezzi e consumabili, si fa il DT, si mettono le SP, si firma, si aggiungono i tempi,
si rilascia.

**Lo scheletro** (la numerazione è libera):

| Op. | Cosa | Da dove |
|---|---|---|
| 005, 010, 020 | descrizione e RDR, prelievo, presa in carico | fisse |
| 050, 060, 070 | raccordatura, attacco acido, FPI | RDR |
| 075 | marcatura | RDR, se «Parts to be marked with RDR No = Yes» |
| 080, 090, 100 | collaudo (eventuale), preservazione, collaudo finale con checklist | fisse |

- **FPI e attacco acido:** la SP e l'impianto dalle tabelle di correlazione, con il codice
  `E2-…`; se il codice non c'è, sceglie lo specialista. Guardare se rimanda ad altre operazioni.
- **Targhe:** dall'RDR non si sanno; si propongono da un elenco preso da MOS.
- **DT:** lo crea la persona; il programma scrive «DT: sì» quando il testo è troppo lungo o c'è
  un'immagine.
- **Montaggio e smontaggio:** si parte dal primo cartellino; i data module danno la sequenza.
- **Uscita:** un Excel modificabile, già passato dai controlli della v2. La firma resta alla
  persona.

---

## 4. Domande aperte

| # | Domanda | Chi risponde |
|:-:|---|---|
| 1 | Un punto della descrizione che non si trova nei documenti: Warning **sempre**, o solo se è un numero, un limite, un materiale o un codice? Sempre vuol dire molti più Warning. Proposta: solo questi | utente |
| 2 | Le schede EJ200 oggi non sono nei dati: con la regola nuova **ogni** scheda EJ200 darebbe Warning. Proposta: prima le schede dal NAS, poi il Warning | utente |
| 3 | Un esempio di operazione con «FONTE OEM», «CHANGE», «TASK» | collega |
| 4 | Da dove si prendono i codici SAP dei prodotti chimici e il verbale CND: MOS o una tabella SQL? Un estratto di ciascuno | cliente |
| 5 | Schede dal NAS «non mascherate»: cosa vuol dire, e chi può copiarle su S3? | cliente |
| 6 | Timbro: le tabelle pre e post sono nella stampa o nel DT? «Se controllo p/n a il contenuto del se»: vuol dire che la condizione dipende dal P/N? | cliente |
| 7 | Ingestion, «errore su logo»: che errore si vede, e su quale tipo di documento? | utente |
