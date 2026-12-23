# Funzionalità future

Cosa chiede il cliente, in che ordine si fa e a che punto siamo. Viene dagli appunti dell'utente,
dal suo Excel delle priorità e dalle cose rimaste indietro. Stati aggiornati il **23-12-2026**. Esempi
inventati: i codici veri e i percorsi delle cartelle restano negli appunti sul PC.

**Com'è fatto il file:** prima il riassunto, poi una tabella per argomento con che cosa c'è già e che cosa manca; poi
il dettaglio delle voci aperte; poi le domande; in fondo ogni riga degli appunti con la voce in cui è finita.

**Come si leggono le tabelle**

- **Stato:** ✅ fatta · 🔵 in corso, ci si lavora adesso · 🟡 in parte: un pezzo c'è già · ❌ da fare · ⏸ ferma: aspetta
  una risposta (Q2, Q3… nelle domande) o un'altra voce.
- **N.:** l'ordine di esecuzione, riparte da 1 in ogni argomento. «–» = già fatta quando il file è stato scritto.
- **Diff.** (stima): **bassa** = poche regole · **media** = un controllo o una lettura nuova · **alta** = dati nuovi,
  immagini o molti casi diversi · **?** = prima va capito il problema.
- **Prio.:** quella dell'Excel (1 = prima). «—» = nell'Excel non c'è.

## A che punto siamo

| Argomento | Scadenza | ✅ | 🔵 | 🟡 | ❌ | ⏸ | In breve |
|---|---|:-:|:-:|:-:|:-:|:-:|---|
| 1. PVRM340 e agente | 22-12-2026 | 8 | – | 3 | – | 2 | in QA; restano dettagli e ciò che aspetta le schede |
| 2. Controlli nuovi | 23-01-2027 | 1 | – | 4 | – | 5 | da scrivere; quattro hanno già un pezzo pronto |
| 3. DT, cartellini operativi | lavaggio 22-12-2026, il resto 23-01-2027 | 7 | 1 | 1 | 7 | 2 | **in corso**: lavaggio scritto e provato sui DT veri, mancano le RN |
| 4. Dati e ingestion | senza data | 1 | 2 | 1 | 5 | 3 | si lavora su RN e data module dei lavaggi |
| 5. Produzione | la decide l'utente | – | – | 3 | 2 | – | rimandata |
| 6. Generazione dei cicli | 26-02-2027 | – | – | – | 9 | 1 | non iniziata |
| **Totale** | | **17** | **3** | **12** | **23** | **13** | 68 voci |

- **In corso adesso:** i cartellini operativi del lavaggio (3.1), con le RN da ingestionare (4.10) e i data module (4.4).
- **Subito dopo:** il contenuto del DT (3.3-3.7) e i controlli nuovi (2.1-2.4): la ricerca nella RN è già scritta per il
  lavaggio e si riusa.
- **Ciò che sblocca di più:** le schede di processo dal NAS (4.2). Senza restano ferme 1.6, 1.7, 2.5 e 6.6.
- **Aspettano il cliente:** le 3 RI (4.1), i 10 data module dei lavaggi (4.4) e le domande in fondo.

**Ordine tra gli argomenti** (deciso dall'utente): prima l'agente, poi i controlli nuovi. Il DT resta
nel ramo `dt` e va in QA solo dopo la produzione. La generazione è l'ultima. Le scadenze sono
indicative: prima si fa, meglio è.

---

## Le tabelle

### 1. PVRM340 e agente (ramo `main`)

| N. | Funzionalità | Stato | Che cosa c'è già | Che cosa manca | Diff. | Prio. |
|:-:|---|:-:|---|---|:-:|:-:|
| 1.1 | Conto del manuale (0,31 mm = 1,25 volte 0,25 mm) | ✅ | in QA, visto su A3 020 e 040 | niente | bassa | — |
| 1.2 | Error con i due lati: «Nel ciclo: … Nel manuale: …» | 🟡 | scritto, in QA | vederlo su un ciclo EJ200 con un errore vero | bassa | — |
| 1.3 | Chat vecchie sempre salvate | ✅ | in QA dal 22-12 | niente | — | — |
| 1.4 | Pagina e riga nei Warning | 🟡 | la pagina negli OK e in una parte dei Warning | la pagina negli altri Warning; la riga non c'è mai nella cella, solo nel report | bassa | 4 |
| 1.5 | Leggibilità | 🟡 | testi accorciati | i colori: li cambia chi cura il frontend | bassa | 4 |
| 1.6 | Warning se la scheda EJ200 non si trova | ⏸ | la colonna mostra il codice della scheda, esito N/A | le schede nei nostri dati: dopo 4.2 | bassa | — |
| 1.7 | «Il manuale non basta», ma c'è nella scheda | ⏸ | – | le schede nei nostri dati: dopo 4.2 | media | — |
| – | Lettura del PVRM340 | ✅ | come il PVRM320; provata con testate inventate | niente | media | 1.0 |
| – | OK puliti, senza consigli né testi doppi | ✅ | in QA | niente | media | — |
| – | Meno «Da guardare a mano» | ✅ | negli OK resta solo se c'è un numero o un limite | niente | bassa | — |
| – | Contenuto della descrizione cercato nel manuale | ✅ | Warning se un numero, un limite, un materiale o un codice non si trova | cercarlo anche nel DT: è la 3.3 | alta | — |
| – | Rimozione delle protezioni | ✅ | non è più un Warning | niente | bassa | — |
| – | «Completed with Warnings» in testata | ✅ | in QA | niente | bassa | — |

### 2. Controlli nuovi (ramo `main`)

Riguardano il ciclo, quindi si possono fare anche senza DT (nell'Excel sono sotto «inserimento DT»). I pezzi «scritti
per il lavaggio» sono sul ramo `dt`.

| N. | Funzionalità | Stato | Che cosa c'è già | Che cosa manca | Diff. | Prio. |
|:-:|---|:-:|---|---|:-:|:-:|
| 2.1 | La RN citata vale per il P/N del ciclo | 🟡 | la ricerca del P/N nella RN, anche in elenchi e intervalli: scritta per il lavaggio | usarla con il P/N della stampa, nelle riparazioni | media | 1.2 |
| 2.2 | Il task code dell'operazione è nella RN che cita | 🟡 | il codice si cerca in tutti i documenti del ciclo e nel catalogo | cercarlo proprio nella RN di quell'operazione | media | 1.2 |
| 2.3 | Da una RN all'altra, fino a 3 salti | 🟡 | i salti: scritti per il lavaggio | usarli nelle riparazioni e scrivere il percorso nella cella | alta | 1.3 |
| 2.4 | «FONTE OEM», «CHANGE», «TASK» | 🟡 | visti nei lavaggi: il Task è una RN, si legge e si confronta con il DT | le riparazioni, e il caso `E2-…`: serve un esempio (Q2) | media | 1.2 |
| 2.5 | La scheda giusta per il task | ⏸ | – | la tabella delle schede: dopo 4.2 | media | 1.2 |
| 2.6 | Prodotto chimico e codice SAP | ⏸ | – | l'elenco dei codici (Q3), poi il controllo | media | 1.3 |
| 2.7 | Verbale CND: la scheda FPI è quella per quel P/N | ⏸ | – | un estratto del verbale (Q4), poi il controllo | alta | 1.5 |
| 2.8 | Timbro nelle tabelle pre e post | ⏸ | – | capire dove sono le tabelle (Q5), poi il controllo | media | 3 |
| 2.9 | Attrezzature su SAP | ⏸ | – | da valutare con il cliente | ? | — |
| – | Marcatura e RDR | ✅ | numero di pagina 1 e risposta YES o NO; in QA il 23-12 su A3 e C3 | i numeri scritti nei 2 data module: è la 4.3 | media | — |

### 3. DT, cartellini operativi (solo ramo `dt`)

Le regole una per una: `REGOLE_CARTELLINI_OPERATIVI.md`.

| N. | Funzionalità | Stato | Che cosa c'è già | Che cosa manca | Diff. | Prio. |
|:-:|---|:-:|---|---|:-:|:-:|
| 3.1 | **Lavaggio con i DT veri** | 🔵 | 5 lavaggi veri letti sul PC; trovati errori veri tra stampa e DT | le RN (4.10); rifare i 5; le righe ancora dubbie (sotto); la prova dal frontend | alta | 1.0 |
| 3.2 | DT anche nelle riparazioni | 🟡 | scritto: ciclo, data, descrizione, «ATTENZIONE» | la prova con il DT vero di una riparazione | media | 1.1 |
| 3.3 | Descrizione cercata anche nel DT | ❌ | il testo del DT si legge già | il controllo: ciò che dice il DT non è un avviso | media | — |
| 3.4 | Ciclo fermo se manca il DT | ❌ | nel lavaggio c'è il Warning | decidere se si ferma tutto (Q6); tocca anche il frontend | media | 1.1 |
| 3.5 | Il contenuto della RN è nel DT | ❌ | – | tutto il controllo | alta | 1.3 |
| 3.6 | Firme | ❌ | – | leggere il cartiglio; basta che ci sia o serve il nome? (Q7) | media | 1.5 |
| 3.7 | Foto | ❌ | – | un controllo veloce: danno poche informazioni | media | — |
| 3.8 | Disegni del DT | ❌ | la lettura delle quote dai disegni dei manuali (4.8), da riusare | leggere quelli del DT e confrontarli con ciclo e RN | alta | — |
| 3.9 | Figura del manuale uguale a quella del DT | ❌ | – | tutto il controllo | alta | — |
| 3.10 | Scheda e contenuto: se parla di silicone, il silicone c'è | ⏸ | – | dopo 2.7 e 3.8 | alta | 1.3 |
| 3.11 | Codice SAP sul DT | ⏸ | – | dopo 2.6 (Q3) | media | 1.3 |
| – | Lavaggio riconosciuto da «CLEANING» | ✅ | visto sui 5 lavaggi; gli altri controlli del ciclo restano attivi | niente | media | 1.0 |
| – | Lettura delle tabelle del DT | ✅ | dalle linee del PDF, in tutte le pagine dei DT provati | niente | alta | 1.0 |
| – | Intestazione: ciclo, data, descrizione | ✅ | vista sui DT veri; data diversa: Error | niente | media | 1.1 |
| – | DT contro ciclo: RN e scheda | ✅ | Error se una RN o la scheda non torna; Warning se nel DT c'è una RN in più o manca una scheda del testo | rivedere sul PC i due Warning, appena scritti | media | 1.0 |
| – | Righe contro la RN: P/N e data module | ✅ | scritto, con coppie, elenchi, intervalli e rimandi | niente nel codice: per provarlo servono le RN (3.1) | alta | 1.0 |
| – | Caricamento a mano e colonna DT | ✅ | backend, e pulsanti e colonna su `develop` del frontend | la prova insieme: è nella 3.1 | media | 1.1 |
| – | «ATTENZIONE» detta nell'OK | ✅ | scritto | niente | bassa | 1.3 |

### 4. Dati e ingestion

| N. | Funzionalità | Stato | Che cosa c'è già | Che cosa manca | Diff. | Prio. |
|:-:|---|:-:|---|---|:-:|:-:|
| 4.1 | Documenti mancanti dei cicli | ⏸ | 4 trovati su 7; la RN issue 15 è ingestionata | le 3 RI: senza, C1, C2 e il supporto cuscinetto non si controllano davvero (Q8) | bassa | — |
| 4.2 | Schede di processo dal NAS | ⏸ | – | tutto: copia su S3, ingestion, versioni, tabella che lega task e schede (Q9) | alta | 2 |
| 4.3 | Data module della marcatura e manuale OEM | ❌ | i file sono trovati | ingestionarli e farli leggere alla v2; rimandato dall'utente | bassa | — |
| 4.4 | Data module caricati a mano | 🔵 | motore, versione e metodo; lo script che dice quale file va in ogni lavaggio | i 10 file che mancano; il testo del task (Q10) | media | 2 |
| 4.5 | RDR-QA trovate dal codice nel ciclo | ❌ | – | leggere «Orig. Ref. No.» nell'ingestion e metterlo nell'indice | media | 2 |
| 4.6 | Documenti su S3 dal 2023 | ❌ | – | il conteggio per tipo e anno e la lista degli incompleti (Q11) | media | — |
| 4.7 | Errore sul logo | ⏸ | – | capire che errore è (Q12) | ? | — |
| 4.8 | Figure dei manuali | 🟡 | lette durante la validazione, in QA dal 22-12 (C3 020 e 035) | trascriverle una volta per tutte nell'ingestion | alta | — |
| 4.9 | RN, RI e RDR caricate a mano | ❌ | il progetto completo, più sotto | tutto il codice: in futuro, quando lo dice l'utente (Q15-Q19) | alta | — |
| 4.10 | RN dei lavaggi | 🔵 | lo script che fa l'elenco (`rn-dei-dt`) | lanciarlo, cercare le RN e ingestionarle | bassa | — |
| 4.11 | Documenti ingestionati incompleti | ❌ | si sa quanti sono: 318 su 693 all'ultimo giro | capire perché e correggere: lo cura l'utente | alta | — |
| – | Targhe aggiornate | ✅ | le macchine attive si leggono da Redshift | niente nel codice; due targhe da controllare con chi cura i dati | media | — |

### 5. Produzione

| N. | Funzionalità | Stato | Che cosa c'è già | Che cosa manca | Diff. |
|:-:|---|:-:|---|---|:-:|
| 5.1 | Prove in QA | 🟡 | sei cicli EJ200 e gli stadi 5, 6 e 7 civili, anche con errori; 0 Error falsi nelle ultime prove | il ciclo civile più lungo, un DR nel modulo sbagliato, la prima validazione di una chat nuova | bassa |
| 5.2 | Misura EJ200 con errori messi apposta | 🟡 | prima misura: 6 errori trovati su 7 | 30 copie dei cicli con un errore ognuna | media |
| 5.3 | Grande ingestion civile | ❌ | la lista di ciò che manca | manuali che mancano e schede con classe e materiale | alta |
| 5.4 | Messa in produzione | ❌ | – | bucket e secret di produzione, diversi da quelli di QA; la data la decide l'utente | media |
| 5.5 | Prossimo deploy in QA | 🟡 | scritto su `main`: tempi fuori dalle descrizioni; stampe che si fermavano a pagina 3 | il deploy, quando si torna su `develop` | bassa |

Le altre migliorie tecniche sono in `MEMORIA.md`, sezione 8.

### 6. Generazione di un ciclo da una RDR

Priorità 5 per tutte. Non è iniziata.

| N. | Funzionalità | Stato | Che cosa c'è già | Che cosa manca | Diff. |
|:-:|---|:-:|---|---|:-:|
| 6.1 | Lettura della RDR | ❌ | si legge se chiede la marcatura | raccordatura, attacco acido, FPI | alta |
| 6.2 | Operazioni fisse | ❌ | lo schema, più sotto | descrizione, prelievo, presa in carico, collaudo, preservazione, collaudo finale | bassa |
| 6.3 | Uscita in Excel | ❌ | – | un file che la persona può modificare | bassa |
| 6.4 | Colonna «DT: sì» | ❌ | – | dire quando serve un DT, che poi fa la persona | bassa |
| 6.5 | Controllo della bozza | ❌ | i controlli della v2 | farci passare la bozza prima di uscire | media |
| 6.6 | Scheda e impianto di FPI e attacco acido | ⏸ | – | le tabelle di correlazione: dopo 4.2 (Q13) | media |
| 6.7 | Targhe proposte | ❌ | l'elenco delle macchine attive (Redshift) | l'elenco da MOS e la proposta | media |
| 6.8 | Attrezzi e consumabili | ❌ | – | proporli per il ciclo | media |
| 6.9 | Ciclo simile e ID | ❌ | – | cercarlo su MOS e proporre l'ID del pezzo | ? |
| 6.10 | Montaggio e smontaggio | ❌ | – | la sequenza dai data module | alta |

---

## Il dettaglio delle voci aperte

**Parole:** *RI*, *RN*, *RDR* = documenti EJ200 citati dal ciclo · *data module* (DMC) = pezzo di
manuale EJ200, codice `E2-…` · *SP* = scheda di processo · *verbale CND* = verbale dei controlli non
distruttivi, lega P/N e scheda FPI · *DT* = dettaglio tecnico, cioè il cartellino operativo.

### 1. PVRM340 e agente

Serve a dare risposte corte, con pochi avvisi e tutti utili. Prima di cambiare una risposta si chiede
all'utente.

- **1.4 Pagina e riga.** Negli EJ200 la pagina ha anche paragrafo e passo.
- **1.6 e 1.7 Schede EJ200.** Oggi la colonna Scheda è N/A perché le schede EJ200 non sono nei nostri
  dati. Con le schede si può dire se una scheda non esiste, e cercare lì quello che il manuale non dice.

### 2. Controlli nuovi

Servono a verificare che i documenti citati siano **giusti per quel pezzo**, non solo che esistano.
Li fa il codice, senza modello. Il rischio sono gli avvisi falsi: si provano prima sui cicli già visti in QA.

- **2.1 P/N nella RN.** Il P/N si legge dalla stampa e si cerca nella parte della RN che dice per quali
  pezzi vale. Se non c'è: Warning «RN non indicata per questo P/N».
- **2.2 Task code nella RN.** Esempio degli appunti: operazione 030.
- **2.3 Da una RN all'altra.** Sono le «operazioni ramificate» degli appunti: una RN rimanda a un'altra
  RN, che ha il P/N o il task. Si scrive il percorso: «trovato in RN-100 → RN-200». Nell'Excel c'è una RN
  vera da usare come esempio.
- **2.4 «FONTE OEM», «CHANGE», «TASK».** Se il codice è una RN, si fanno 2.1 e 2.2; se è un `E2-…`, si fa lo
  stesso controllo sul data module; se è altro e non abbiamo il file, Warning.
- **2.6 Prodotto chimico.** Vale anche per i consumabili. Codice SAP diverso o assente: Warning.
- **2.7 Verbale CND.** Il verbale diventa una tabella P/N → scheda FPI e si confronta con il ciclo.
- **2.8 Timbro.** Si controlla solo che il campo ci sia, non che il timbro sia stato messo; con un «IF», anche lo
  spazio per la condizione scelta.

### 3. DT, cartellini operativi

Il DT dice in officina quello che il manuale non dice. Lo **carica l'utente** con il ciclo: non va su S3
e non si ingestiona. Com'è fatto e come si legge: `DOCUMENTAZIONE.md` 6.7, sul ramo `dt`.

**3.1 Lavaggio con i DT veri: a che punto è.** M01, M03, M04, M10 e M12 sono i cinque lavaggi provati.

| Va bene | Da mettere a posto | Che cosa serve |
|---|---|---|
| Le 5 stampe si leggono; i DT di M01, M03, M04 e M12 si leggono in tutte le pagine, anche 9 pagine con 36 righe | Molte righe ferme su «RN non nella conoscenza» | ingestionare le RN (4.10) |
| Numero del ciclo e data confrontati bene: la data sbagliata di M12 050 si vede | P/N che la RN non sembra avere: M01 030 (righe 24-32), M03 020 (31), M04 020 (2, 3, 5) e 030 (2) | le foto, poi si decide |
| Le RN che mancano nel DT si vedono (M03 020, M12 030, 050, 060) | Righe lette a metà: M01 030 (20 senza RN, 33 senza P/N), M04 020 (1) e M12 020 (6) senza P/N | la foto di M01; le altre dopo aver rifatto la prova |
| La scheda diversa si vede (M04 040: PG115 contro PG120) | RN di M04 030, 040 e 050: nessun data module trovato sotto «Cleaning Procedure» | la foto della RN |
| Il data module diverso si vede (M01 030: 04A contro 01A) | Dire se ha ragione la stampa, il DT o la RN | il cliente |
| I data module sono nelle cartelle giuste | Mancano 10 file | il cliente |
| – | Ultime correzioni (P/N in elenco, i due Warning nuovi) provate solo con file inventati; M10 non rifatto con la lettura nuova delle tabelle | rifare i 5 lavaggi |

- **3.3 Descrizione e DT.** Dagli appunti: tutto il contenuto della descrizione va trovato, «oppure da
  specificare nel dettaglio tecnico». Toglierebbe Warning come quello della figura del DT nel ciclo D1.
- **3.4 Ciclo fermo.** Il DT che manca ferma il controllo e il messaggio dice quali DT caricare. Se un
  singolo controllo non si può fare: Warning «mancano informazioni».
- **3.5 RN e DT.** Se la RN scrive un'informazione e il cartellino no, è un avviso. Se però
  l'informazione è nella descrizione del ciclo e i suoi parametri sono controllati, va bene così.
- **3.6 Firme.** Compilatore, controllore e approvatore stanno nel cartiglio del DT. Firma mancante: Error.
- **3.7, 3.8 e 3.9 Immagini.** Sulle foto un controllo veloce, sui disegni il più possibile (quote, note, materiali). Va
  provato su 5-10 disegni se basta Haiku o serve Opus (qualità e costo).
- **3.10 Scheda e contenuto.** Esempio degli appunti: il verbale CND parla di silicone, ma
  nell'immagine il silicone non c'è → avviso.

**Già deciso:** la data del ciclo si confronta con l'**ultima modifica** del DT, o con l'**emissione** se non è mai stato
rivisto. P/N assente nella RN: Error; data module assente: Warning. Non servono: RN doppia, numero di revisione, riga
senza foto.

### 4. Dati e ingestion

- **4.1 Documenti mancanti.** L'elenco con i codici è in `DOCUMENTI_MANCANTI.txt`.
- **4.2 Schede dal NAS.** La cartella è scritta nell'Excel. Si usa sempre l'ultima versione; insieme va presa la
  tabella di correlazione delle SP.
- **4.3 Data module della marcatura.** Servono per i numeri della marcatura (altezza, profondità) di A3 070, C3 080 e
  supporto cuscinetto 075. Dagli appunti: i data module stanno in un archivio con un suo numero
  di issue; il percorso è negli appunti, nella parte sul lavaggio.
- **4.4 Data module caricati.** Manca: trovare il task nel file e usarne il testo. Va capito se conviene ingestionarli tutti.
- **4.5 RDR-QA.** Il ciclo ne scrive il codice nella nota della 010. Dentro il file è nel campo «Orig.
  Ref. No.».
- **4.6 Documenti su S3.** Non si cancella niente senza il sì del cliente.
- **4.8 Figure dei manuali.** Oggi si legge solo la pagina con la figura, quando un valore non è nel testo; se il disegno
  non si legge bene resta il Warning. Nell'ingestion sono due lavori: il prompt per RN e RI, e le figure delle RDR, che
  oggi si leggono solo come testo.
- **4.9 RN, RI e RDR caricate a mano.** Il progetto completo è qui sotto.
- **4.11 Documenti incompleti.** Si pubblicano lo stesso e la v2 lo dice con una nota. È il punto da cui cominciare quando
  si sistema l'ingestion.

#### 4.9 in dettaglio: RN, RI e RDR caricate a mano

**Deciso con il cliente (23-12).** I documenti da ingestionare sono molti e non sono allineati con quelli del cliente. In
futuro l'utente carica RN, RI e RDR insieme al ciclo e la validazione parte subito: l'agente legge **solo quei file** e non
cerca più nella cartella dei documenti ingestionati. Vale solo per EJ200: i manuali civili restano ingestionati.
Quello che segue è la **proposta** di come farlo; i testi delle celle si approvano prima di scriverli.

**1. Come funziona per l'utente**

1. Carica la stampa del ciclo e, in un campo nuovo, tutti i PDF di RN, RI e RDR insieme, in qualunque ordine e con
   qualunque nome. DT e data module restano nei loro due campi.
2. Preme Valida. Il programma legge i documenti, capisce che cosa sono e li abbina a quelli citati dal ciclo.
3. Riceve la tabella di sempre. In più vede quali documenti sono stati letti, quali mancano e quali non servivano.
4. Se ne manca uno, lo aggiunge e rilancia.

Se non carica nessun documento, tutto funziona **come oggi**, con quelli ingestionati. Così il backend si può pubblicare
prima del frontend e niente si rompe.

**2. Il contratto con il frontend**

| | |
|---|---|
| Rotta | `POST /upload`, la stessa di oggi |
| Campo nuovo | `doc_files`: facoltativo, più file, solo PDF. Come `dt_files` e `dm_files` |
| Limiti | 50 MB per file, come oggi (`API_MAX_UPLOAD_MB`). Da aggiungere: un massimo di file e di MB in tutto |
| Risposta | stessa forma di oggi; le note sui documenti vanno tra i messaggi che il frontend mostra già |
| Chi lo fa | backend: Claude. Pulsante «Documenti (RN, RI, RDR)»: il collega del frontend |

**3. Lettura di ogni PDF**

- **Testo.** Se la pagina ha il testo si legge con PDFium (0 $). Se è una scansione la trascrive il modello, come fa già con le
  stampe scansionate. Il prompt di oggi parla di «ciclo di lavorazione»: ne serve uno per i manuali, con tabelle, note e
  quote dei disegni.
- **Pagine miste.** Un PDF può avere pagine con il testo e pagine scansionate: si decide pagina per pagina. Oggi si
  decide per tutto il file.
- **Tabelle.** Il testo semplice può mescolare le colonne. Si usano le linee disegnate nella tabella, come per i DT
  (`ingest/table_cells.py`, ramo `dt`). Se non ci sono, si legge la pagina riga per riga, come si vede.
- **RDR.** Le caselle YES e NO («Parts to be marked with RDR No») si leggono dalla posizione sulla pagina: lo fa già la
  MG220, che ha bisogno proprio del PDF originale.
- **Forma finale.** La stessa dell'ingestion: un testo con `<!-- page N -->` a ogni pagina. Così le celle continuano a dire
  pagina e paragrafo.

**4. Riconoscere il documento**

Per ognuno servono **tipo** (RN, EF = RI, RDR), **codice**, **issue** e titolo. Si leggono nella prima pagina o nella testata,
**mai dal nome del file**, che può essere sbagliato.

| Caso | Che cosa fa |
|---|---|
| Riconosciuto e citato dal ciclo | si usa |
| Codice scritto con altri spazi o trattini | si abbina lo stesso (MG160) |
| Riconosciuto, ma il ciclo non lo cita | non è un errore: può servire da un'altra RN; se nessuno lo usa, una nota |
| Issue diversa da quella citata | come oggi: lo dice la riga della fonte |
| Stesso documento due volte | si usa una volta sola |
| Stesso codice e issue, contenuto diverso | «Dato incerto», come oggi |
| Codice non leggibile | nota «Documento 3 di 5 non riconosciuto»; gli altri si usano |
| File rotto, protetto o non PDF | nota con il motivo; la validazione continua |

**5. Quello che manca**

Il programma conosce i documenti che servono: le fonti della testata, le RN della voce «Task», le RN scritte nei DT e
quelle a cui rimanda un'altra RN (fino a 3 salti, come 2.3). Prima dei controlli confronta questo elenco con i file
caricati. Proposta: la validazione **parte lo stesso** e l'elenco compare **una volta sola**, in alto, non ripetuto in ogni
cella, per non aumentare i Warning. Esempio con codici inventati: «Documenti da caricare: RN-100 issue 04, EF-20 issue 02».

**6. Come si inserisce nel codice**

I controlli chiedono i documenti a una «conoscenza» (`KnowledgeBase`) e non sanno da dove arriva. Si costruisce una
conoscenza **solo per quella validazione**, fatta con i file caricati:

| Pezzo | Dove | Lavoro |
|---|---|---|
| Campo `doc_files` | `app_backend.py`, `/upload` | come `dt_files` |
| `RunRequest.documents` | `pipeline.py` | i file, come `technical_sheets` |
| Lettura e riconoscimento | nuovo `ingest/uploaded.py` | la parte più grande |
| Conoscenza dei file caricati | nuovo `kb/uploaded.py` | catalogo e testi in `InMemoryObjectStore`, poi `Ej200KnowledgeBase`, che esiste già |
| Disegni e caselle | come `OriginalPdfs` (`ingest/originals.py`) | prende la pagina dal PDF caricato e non da S3 |
| Scambio della conoscenza | `pipeline.py`, all'inizio | `replace(deps, kb=…)`, come si fa già per fissare la versione |
| Risultato già calcolato | `api/runner.py`, `_key` | l'impronta dei documenti nella chiave, e la versione della conoscenza uguale a quella del report |

I controlli su fonti, codici, descrizione, marcatura e lavaggio **non si riscrivono**.

**7. Che cosa cambia nelle risposte**

| Oggi | Con i file caricati |
|---|---|
| «Manuale non ancora caricato» | dice di caricarlo insieme al ciclo |
| «Trovato in un altro documento» | cerca solo tra i file caricati |
| «Esiste una issue più recente» | non si può più dire, se non è tra i file |
| Targhe | uguali: conoscenza civile e Redshift |
| Schede `PG …` | uguali: N/A, finché non c'è la 4.2 |
| DT e data module | uguali |

**8. Tempi e costi**

- Un PDF con il testo costa 0 $ e pochi secondi. Una scansione costa una chiamata al modello **per pagina**, a ogni validazione.
  Unico riferimento: l'ingestion di una RN di 29 pagine è costata 0,71 $.
- Il limite è Gunicorn, 600 s in tutto. I 480 s della v2 partono solo dai controlli delle operazioni: la lettura dei documenti
  viene prima e **si somma**. Quindi: più documenti insieme, un tempo massimo per la lettura, e chi non fa in tempo
  diventa una nota.
- Un documento già letto, riconosciuto dall'impronta, non si rilegge se si rilancia. Il testo resta in memoria per poco e si
  perde al riavvio.
- Se i tempi sono comunque troppo lunghi: prima si caricano e si leggono i documenti, poi si valida. Vuol dire una rotta
  nuova, quindi lavoro in più per il frontend.

**9. Riservatezza**

I PDF restano in memoria: niente S3 e niente ingestion. I testi che servono all'agente vanno in una cartella temporanea di
quella validazione, cancellata alla fine anche in caso di errore (oggi si fa già per EJ200, MG88). Due validazioni insieme non
vedono mai i documenti l'una dell'altra. Nei log solo tipo, pagine, tempi e impronta di 8 caratteri, mai codici né testi.

**10. In che ordine si scrive**

| Passo | Che cosa | Finito quando |
|:-:|---|---|
| 1 | Risposte a Q15-Q19 | si sa se arrivano scansioni e quanti file |
| 2 | **Prova di lettura** su una RN, una RI e una RDR vere, da riga di comando | si conoscono tempo, costo e qualità delle tabelle. Se non va, ci si ferma qui |
| 3 | Lettura e riconoscimento | tipo, codice e issue giusti sui tre documenti veri |
| 4 | Conoscenza dei file caricati e disegni | A3 e C3 danno gli stessi esiti di QA |
| 5 | Elenco dei documenti che mancano | togliendo un file, il programma dice proprio quello |
| 6 | `/upload`, chiave del risultato, log | provato dal PC senza frontend |
| 7 | Pulsante nel frontend | prova completa in locale, poi in QA |

**11. Prove da scrivere**

Con documenti inventati: file in ordine sparso e con nomi sbagliati; scansione; pagine miste; doppione; due issue;
documento che manca; RN che rimanda a un'altra RN; file rotto in mezzo a file buoni; due validazioni insieme; stesso ciclo con
documenti diversi, che deve dare una validazione nuova; nessun file, che deve dare lo stesso risultato di oggi; cartella
temporanea vuota alla fine. **Prova finale:** gli stessi cicli una volta con i documenti ingestionati e una con quelli
caricati, celle a confronto. Ogni differenza va spiegata.

**12. Rischi**

| Rischio | Rimedio |
|---|---|
| Tabella letta male → Error falso | un valore preso da una tabella dubbia dà al massimo un Warning |
| L'utente carica il documento sbagliato | si riconosce dalla pagina e si dice quale serve |
| Troppe RN da caricare nel lavaggio | Q17; altra strada: i documenti ingestionati come riserva (Q18) |
| Il cliente carica una issue vecchia | non lo possiamo sapere: la cella scrive sempre la issue usata |

L'ingestion resta utile: per i manuali civili e, se serve, come riserva.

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

Q1 (chat vecchie) è chiusa: in QA dal 22-12.

| # | Domanda | Chi risponde | Serve a |
|:-:|---|---|---|
| Q2 | «FONTE OEM», «CHANGE», «TASK»: nei lavaggi il Task è una RN. Un esempio in una riparazione, o con un `E2-…`? | collega | 2.4 |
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
| Q18 | Se un documento non viene caricato ma è tra quelli ingestionati, lo si può usare dicendolo nella cella? (per ora: no, solo i file caricati) | utente, poi cliente | 4.9 |
| Q19 | Quanti documenti carica al massimo l'utente per un ciclo, e quanto pesano? | cliente | 4.9 |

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
| Codici della marcatura: togliere «per esempio», confrontare con pagina 1, vedere se da marcare | 2, fatto |
| 0,31 mm: verificare la congruenza con la RI | 1.1 |
| **DT:** foto, disegni e dati interni | 3.7, 3.8 |
| Immagini diverse che devono combaciare | 3.9 |
| Qualità, Opus o Haiku | 3.8 |
| Lavaggio: scheda e «pair» di RN; distinguere lavaggio e repair; nessun altro controllo (poi deciso il contrario) | 3, fatti |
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
