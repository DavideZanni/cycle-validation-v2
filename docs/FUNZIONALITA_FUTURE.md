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
| 1. PVRM340 e agente | 22-12-2026 | 8 | – | 3 | – | 2 | scritto; restano dettagli e ciò che aspetta le schede |
| 2. Controlli nuovi | 23-01-2027 | 4 | – | 1 | – | 1 | tre scritti, da vedere in QA; restano le schede e «CHANGE» |
| 3. DT, cartellini operativi | lavaggio 22-12-2026, il resto 23-01-2027 | 11 | 1 | 2 | 2 | – | lavaggio scritto, da provare con le RN vere; riparazioni quando arrivano i DT |
| 4. Dati e ingestion | nelle ferie | 1 | 1 | 3 | 2 | 3 | **in corso**; per RN, RI e RDR caricate con il ciclo manca il pulsante |
| 5. Produzione | la decide l'utente | – | – | 3 | 2 | – | rimandata |
| 6. Generazione dei cicli | 26-02-2027 | – | – | – | 9 | 1 | non iniziata |
| 7. Cose future possibili | – | – | – | 1 | 1 | 6 | solo se il cliente le chiede |
| **Totale** | | **24** | **2** | **13** | **16** | **13** | 68 voci |

- **In corso adesso:** l'ingestion, nelle ferie (4.11, 4.2, 4.8), e la prova dei 5 lavaggi con le RN della loro cartella
  (3.1, 4.10).
- **Subito dopo:** il pulsante nel frontend per RN, RI e RDR (4.9), poi il deploy in QA dei controlli nuovi (5.5).
- **Ciò che sblocca di più:** le schede di processo (4.2). Senza restano ferme 1.6, 1.7, 2.5 e 6.6.
- **Aspettano il cliente:** le 3 RI (4.1), i 10 data module dei lavaggi (4.4), i DT di riparazione con i disegni (3.2,
  3.7-3.9) e le domande in fondo.
- **Solo se richieste:** la sezione 7 (verbale CND, codici SAP, timbro, attrezzature, RDR-QA, data module della marcatura e
  manuale OEM).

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
| 1.4 | Pagina e riga nei Warning | 🟡 | la pagina, il paragrafo e il passo, negli OK e nei Warning (MG259) | il numero di riga: c'è solo nel report; nella cella aiuta poco | bassa | 4 |
| 1.5 | Leggibilità | 🟡 | testi accorciati | i colori: li cambia chi cura il frontend | bassa | 4 |
| 1.6 | Warning se la scheda EJ200 non si trova | ⏸ | la colonna mostra il codice della scheda, esito N/A | le schede nei nostri dati: dopo 4.2 | bassa | — |
| 1.7 | «Il manuale non basta», ma c'è nella scheda | ⏸ | – | le schede nei nostri dati: dopo 4.2 | media | — |
| – | Lettura del PVRM340 | ✅ | come il PVRM320; provata con testate inventate | niente | media | 1.0 |
| – | OK puliti, senza consigli né testi doppi | ✅ | in QA | niente | media | — |
| – | Meno «Da guardare a mano» | ✅ | negli OK resta solo se c'è un numero o un limite | niente | bassa | — |
| – | Contenuto della descrizione cercato nel manuale | ✅ | Warning se un numero, un limite, un materiale o un codice non si trova (nemmeno nel DT: 3.3) | niente | alta | — |
| – | Rimozione delle protezioni | ✅ | non è più un Warning | niente | bassa | — |
| – | «Completed with Warnings» in testata | ✅ | in QA | niente | bassa | — |

### 2. Controlli nuovi (ramo `main`)

Riguardano il ciclo, quindi si possono fare anche senza DT (nell'Excel sono sotto «inserimento DT»).

| N. | Funzionalità | Stato | Che cosa c'è già | Che cosa manca | Diff. | Prio. |
|:-:|---|:-:|---|---|:-:|:-:|
| 2.1 | La RN citata vale per il P/N del ciclo | ✅ | un Warning solo, se nessuna RN del ciclo (né quelle a cui rimanda) ha il P/N scritto nella stampa (MG258) | vederlo in QA; se la stampa non scrive il P/N non si controlla | media | 1.2 |
| 2.2 | Il task code dell'operazione è nella RN che cita | ✅ | Warning se l'operazione cita una RN e il codice sta solo in un altro documento (MG258) | vederlo in QA | media | 1.2 |
| 2.3 | Da una RN all'altra, fino a 3 salti | ✅ | codici e P/N; l'OK scrive il percorso «RN-100 → RN-200» (MG258) | vederlo in QA | alta | 1.3 |
| 2.4 | «FONTE OEM», «CHANGE», «TASK» | 🟡 | «Fonte OEM» diventa una fonte; un «Task» RN o `E2-…` si cerca come gli altri codici (MG258) | «CHANGE»: si legge ma non si confronta, serve un esempio (Q2) | media | 1.2 |
| 2.5 | La scheda giusta per il task | ⏸ | – | la tabella delle schede: dopo 4.2 | media | 1.2 |
| – | Marcatura e RDR | ✅ | numero di pagina 1 e risposta YES o NO; in QA il 23-12 su A3 e C3 | niente: i limiti nei 2 data module sono la 4.3 | media | — |

### 3. DT, cartellini operativi (solo ramo `dt`)

Le regole una per una: `REGOLE_CARTELLINI_OPERATIVI.md`.

| N. | Funzionalità | Stato | Che cosa c'è già | Che cosa manca | Diff. | Prio. |
|:-:|---|:-:|---|---|:-:|:-:|
| 3.1 | **Lavaggio con i DT veri** | 🔵 | 5 lavaggi veri letti sul PC; trovati errori veri tra stampa e DT; `prova-cartelle` li prova tutti con le RN della loro cartella, senza ingestion (MG262) | rifare i 5 (COPILOT, passo 2); le righe ancora dubbie (sotto); la prova dal frontend | alta | 1.0 |
| 3.2 | DT nelle riparazioni | 🟡 | scritto: ciclo, data, descrizione, firme, «ATTENZIONE» | i DT veri di riparazione: li dà il cliente. Poi si decide che cosa controllare in più | media | 1.1 |
| 3.3 | Descrizione cercata anche nel DT | ✅ | ciò che dice il DT non è più un avviso: «Scritto nel DT: …» (MG257) | vederlo con un DT vero | media | — |
| 3.4 | Ciclo fermo se manca il DT | ✅ | scritto, ma **spento**: ferma tutto prima del modello e dice quali DT caricare (MG257). Oggi: Warning | decidere se accenderlo (Q6): è una riga del profilo, il frontend non cambia | media | 1.1 |
| 3.5 | Il contenuto della RN è nel DT | ✅ | Warning se un valore con l'unità sotto «Cleaning Procedure» non è né nel DT né nell'operazione (MG257). Solo lavaggio | vederlo con le RN vere; le parole senza un numero non si confrontano | alta | 1.3 |
| 3.6 | Firme | ✅ | Error se una casella delle firme è vuota; basta un nome o una firma (MG257) | la risposta a Q7, se serve leggere il nome | media | 1.5 |
| 3.7 | Foto | ❌ | – | insieme ai DT di riparazione (3.2); una foto dice poco | media | — |
| 3.8 | Disegni del DT | 🟡 | se un valore non è in nessun testo si legge nei disegni del DT, al massimo 3 pagine (MG257) | confrontare tutte le quote: insieme ai DT di riparazione (3.2) | alta | — |
| 3.9 | Figura del manuale uguale a quella del DT | ❌ | se il DT nomina la figura citata dal ciclo, l'avviso sulla figura sparisce | confrontare le due immagini: insieme ai DT di riparazione (3.2) | alta | — |
| – | Lavaggio riconosciuto da «CLEANING» | ✅ | visto sui 5 lavaggi; gli altri controlli del ciclo restano attivi | niente | media | 1.0 |
| – | Lettura delle tabelle del DT | ✅ | dalle linee del PDF, in tutte le pagine dei DT provati | niente | alta | 1.0 |
| – | Intestazione: ciclo, data, descrizione | ✅ | vista sui DT veri; data diversa: Error | niente | media | 1.1 |
| – | DT contro ciclo: RN e scheda | ✅ | Error se una RN o la scheda non torna; Warning se nel DT c'è una RN in più o manca una scheda del testo | rivedere sul PC i due Warning | media | 1.0 |
| – | Righe contro la RN: P/N e data module | ✅ | scritto, con coppie, elenchi, intervalli, rimandi e lavaggi alternativi | niente nel codice: la prova è la 3.1 | alta | 1.0 |
| – | Caricamento a mano e colonna DT | ✅ | backend, e pulsanti e colonna su `develop` del frontend | la prova insieme: è nella 3.1 | media | 1.1 |
| – | «ATTENZIONE» detta nell'OK | ✅ | scritto | niente | bassa | 1.3 |

### 4. Dati e ingestion

| N. | Funzionalità | Stato | Che cosa c'è già | Che cosa manca | Diff. | Prio. |
|:-:|---|:-:|---|---|:-:|:-:|
| 4.1 | Documenti mancanti dei cicli | ⏸ | 4 trovati su 7; la RN issue 15 è ingestionata | le 3 RI: senza, C1, C2 e il supporto cuscinetto non si controllano davvero (Q8) | bassa | — |
| 4.2 | Schede di processo dal NAS | ⏸ | – | tutto: copia su S3, ingestion, versioni, tabella che lega task e schede (Q9) | alta | 2 |
| 4.4 | Data module caricati a mano | 🟡 | motore, versione e metodo; i valori della descrizione cercati nel testo (MG261); lo script che dice quale file va in ogni lavaggio | i 10 file che mancano: il cliente | media | 2 |
| 4.6 | Documenti su S3 dal 2023 | ❌ | – | il conteggio per tipo e anno e la lista degli incompleti (Q11) | media | — |
| 4.7 | Errore sul logo | ⏸ | – | capire che errore è (Q12) | ? | — |
| 4.8 | Figure dei manuali | 🟡 | lette durante la validazione, in QA dal 22-12 (C3 020 e 035) | trascriverle una volta per tutte nell'ingestion | alta | — |
| 4.9 | RN, RI e RDR caricate a mano | 🟡 | il servizio è pronto e provato con documenti inventati, fino a 40 insieme (MG260) | il pulsante nel frontend (collega); la prova con RN, RI e RDR vere (COPILOT, passi 2 e 4) | alta | — |
| 4.10 | RN dei lavaggi | 🔵 | non serve più ingestionarle per le prove: si leggono dalla cartella `RN` (MG262) | mettere nelle cartelle quelle che mancano (COPILOT, passo 3) | bassa | — |
| 4.11 | Documenti ingestionati incompleti | ❌ | si sa quanti sono: 318 su 693 all'ultimo giro | capire perché e correggere: lo cura l'utente | alta | — |
| – | Targhe aggiornate | ✅ | le macchine attive si leggono da Redshift | niente nel codice; due targhe da controllare con chi cura i dati | media | — |

### 5. Produzione

| N. | Funzionalità | Stato | Che cosa c'è già | Che cosa manca | Diff. |
|:-:|---|:-:|---|---|:-:|
| 5.1 | Prove in QA | 🟡 | sei cicli EJ200 e gli stadi 5, 6 e 7 civili, anche con errori; 0 Error falsi nelle ultime prove | il ciclo civile più lungo, un DR nel modulo sbagliato, la prima validazione di una chat nuova | bassa |
| 5.2 | Misura EJ200 con errori messi apposta | 🟡 | prima misura: 6 errori trovati su 7 | 30 copie dei cicli con un errore ognuna | media |
| 5.3 | Grande ingestion civile | ❌ | la lista di ciò che manca | manuali che mancano e schede con classe e materiale | alta |
| 5.4 | Messa in produzione | ❌ | – | bucket e secret di produzione, diversi da quelli di QA; la data la decide l'utente | media |
| 5.5 | Prossimo deploy in QA | 🟡 | scritto su `main`: tempi fuori dalle descrizioni; stampe che si fermavano a pagina 3; 1.4, 2.1-2.3 e 4.9 | il deploy, quando si torna su `develop` | bassa |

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

### 7. Cose future possibili

**Non si fanno adesso** (deciso dall'utente il 23-12): si fanno solo se il cliente le chiede. Tengono il numero di prima.

| N. | Funzionalità | Stato | Che cosa c'è già | Che cosa manca | Diff. | Prio. |
|:-:|---|:-:|---|---|:-:|:-:|
| 2.6 | Prodotto chimico e codice SAP | ⏸ | – | l'elenco dei codici (Q3), poi il controllo | media | 1.3 |
| 2.7 | Verbale CND: la scheda FPI è quella per quel P/N | ⏸ | – | un estratto del verbale (Q4), poi il controllo | alta | 1.5 |
| 2.8 | Timbro nelle tabelle pre e post | ⏸ | – | capire dove sono le tabelle (Q5), poi il controllo | media | 3 |
| 2.9 | Attrezzature su SAP | ⏸ | – | da valutare con il cliente | ? | — |
| 3.10 | Scheda e contenuto: se parla di silicone, il silicone c'è | ⏸ | – | dopo 2.7 e 3.8 | alta | 1.3 |
| 3.11 | Codice SAP sul DT | ⏸ | – | dopo 2.6 (Q3) | media | 1.3 |
| 4.3 | Data module della marcatura e manuale OEM | 🟡 | i 2 data module si possono caricare con il ciclo: i limiti della marcatura si cercano lì (MG261) | ingestionarli, se non li si vuole caricare ogni volta; il manuale OEM: rimandato dall'utente | bassa | — |
| 4.5 | RDR-QA trovate dal codice nel ciclo | ❌ | – | leggere «Orig. Ref. No.» nell'ingestion; serve anche un esempio vero del codice nella nota della 010 | media | 2 |

---

## Il dettaglio delle voci aperte

**Parole:** *RI*, *RN*, *RDR* = documenti EJ200 citati dal ciclo · *data module* (DMC) = pezzo di
manuale EJ200, codice `E2-…` · *SP* = scheda di processo · *verbale CND* = verbale dei controlli non
distruttivi, lega P/N e scheda FPI · *DT* = dettaglio tecnico, cioè il cartellino operativo.

### 1. PVRM340 e agente

Serve a dare risposte corte, con pochi avvisi e tutti utili. Prima di cambiare una risposta si chiede
all'utente.

- **1.6 e 1.7 Schede EJ200.** Oggi la colonna Scheda è N/A perché le schede EJ200 non sono nei nostri
  dati. Con le schede si può dire se una scheda non esiste, e cercare lì quello che il manuale non dice.

### 2. Controlli nuovi

Servono a verificare che i documenti citati siano **giusti per quel pezzo**, non solo che esistano.
Li fa il codice, senza modello. Il rischio sono gli avvisi falsi: si provano prima sui cicli già visti in QA.

- **2.4 «CHANGE».** Va capito con che cosa si confronta: con la revisione del manuale OEM?

### 3. DT, cartellini operativi

Il DT dice in officina quello che il manuale non dice. Lo **carica l'utente** con il ciclo: non va su S3
e non si ingestiona. Com'è fatto e come si legge: `DOCUMENTAZIONE.md` 6.7, sul ramo `dt`.

**3.1 Lavaggio con i DT veri: a che punto è.** M01, M03, M04, M10 e M12 sono i cinque lavaggi provati.

| Va bene | Da mettere a posto | Che cosa serve |
|---|---|---|
| Le 5 stampe si leggono; i DT di M01, M03, M04 e M12 si leggono in tutte le pagine, anche 9 pagine con 36 righe | Molte righe ferme su «RN non nella conoscenza» | le RN nella cartella `RN` del lavaggio (4.10) |
| Numero del ciclo e data confrontati bene: la data sbagliata di M12 050 si vede | P/N che la RN non sembra avere: M01 030 (righe 24-32), M03 020 (31), M04 020 (2, 3, 5) e 030 (2) | le foto, poi si decide |
| Le RN che mancano nel DT si vedono (M03 020, M12 030, 050, 060) | Righe lette a metà: M01 030 (20 senza RN, 33 senza P/N), M04 020 (1) e M12 020 (6) senza P/N | la foto di M01; le altre dopo aver rifatto la prova |
| La scheda diversa si vede (M04 040: PG115 contro PG120) | RN di M04 030, 040 e 050: nessun data module trovato sotto «Cleaning Procedure» | la foto della RN |
| Il data module diverso si vede (M01 030: 04A contro 01A) | Dire se ha ragione la stampa, il DT o la RN | il cliente |
| I data module sono nelle cartelle giuste | Mancano 10 file | il cliente |
| – | Ultime correzioni (P/N in elenco, i due Warning nuovi) provate solo con file inventati; M10 non rifatto con la lettura nuova delle tabelle | rifare i 5 lavaggi |

- **3.4 Ciclo fermo.** Un DT che manca oggi è un Warning sulla sua operazione. Acceso, si ferma tutto il ciclo e in alto
  esce «Validazione fermata: DT da caricare con il ciclo, operazioni 020, 030.».
- **3.7, 3.8 e 3.9 Immagini.** Per andare oltre servono 5-10 disegni veri: si prova se basta Haiku o serve Opus.

**Già deciso:** la data del ciclo si confronta con l'**ultima modifica** del DT, o con l'**emissione** se non è mai stato
rivisto. P/N assente nella RN: Error; data module assente: Warning. Non servono: RN doppia, numero di revisione, riga
senza foto.

### 4. Dati e ingestion

- **4.1 Documenti mancanti.** L'elenco con i codici è in `DOCUMENTI_MANCANTI.txt`.
- **4.2 Schede dal NAS.** La cartella è scritta nell'Excel. Si usa sempre l'ultima versione; insieme va presa la
  tabella di correlazione delle SP.
- **4.4 Data module caricati.** Va capito se conviene ingestionarli tutti (Q10).
- **4.6 Documenti su S3.** Non si cancella niente senza il sì del cliente.
- **4.8 Figure dei manuali.** Oggi si legge solo la pagina con la figura, quando un valore non è nel testo; se il disegno
  non si legge bene resta il Warning. Nell'ingestion sono due lavori: il prompt per RN e RI, e le figure delle RDR, che
  oggi si leggono solo come testo.
- **4.9 RN, RI e RDR caricate a mano.** Il dettaglio è qui sotto.
- **4.11 Documenti incompleti.** Si pubblicano lo stesso e la v2 lo dice con una nota. È il punto da cui cominciare quando
  si sistema l'ingestion.

#### 4.9 in dettaglio: RN, RI e RDR caricate a mano

**Deciso con il cliente (23-12):** i documenti si caricano insieme al ciclo e la validazione parte subito. Com'è fatto:
`DOCUMENTAZIONE.md` 10.5. Vale solo per EJ200; i manuali civili restano ingestionati.

| Che cosa | Come funziona adesso |
|---|---|
| Senza file | tutto come prima, con i documenti ingestionati |
| Con almeno un file | si usano **solo** i file caricati (Q18) |
| Riconoscimento | tipo, codice e issue dalla testata della pagina, mai dal nome del file |
| Un documento manca | la validazione parte lo stesso (Q16) e in alto c'è una riga sola: «Documenti da caricare con il ciclo: …» |
| File rotto o non riconosciuto | una riga in alto; gli altri si usano |
| Limiti | 80 file, 50 MB l'uno, 300 MB in tutto; 150 pagine scansionate; 240 secondi di lettura (Q15, Q19) |
| Costo | 0 $ se i PDF hanno il testo; una scansione costa una chiamata al modello per pagina, ogni volta |
| Riservatezza | niente S3 né ingestion; i testi si cancellano alla fine |

**Che cosa resta:**

1. Il pulsante «Documenti (RN, RI, RDR)»: il collega del frontend. Il messaggio è pronto in `COPILOT.md`, passo 5.
2. La prova con documenti veri. Finora solo documenti inventati: le tabelle vere possono essere fatte in un altro modo.
3. **Prova finale:** gli stessi cicli una volta con i documenti ingestionati e una con quelli caricati, celle a confronto.

**Da sapere:** se il cliente carica una issue vecchia il programma non lo può sapere; la cella scrive sempre la issue
usata. Nel lavaggio le RN da caricare possono essere decine (Q17).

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

### 7. Cose future possibili

- **2.6 Prodotto chimico.** Vale anche per i consumabili. Codice SAP diverso o assente: Warning.
- **2.7 Verbale CND.** Il verbale diventa una tabella P/N → scheda FPI e si confronta con il ciclo.
- **2.8 Timbro.** Si controlla solo che il campo ci sia, non che il timbro sia stato messo; con un «IF», anche lo
  spazio per la condizione scelta.
- **3.10 Scheda e contenuto.** Esempio degli appunti: il verbale CND parla di silicone, ma
  nell'immagine il silicone non c'è → avviso.
- **4.3 Data module della marcatura.** Servono per i numeri della marcatura (altezza, profondità) di A3 070, C3 080 e
  supporto cuscinetto 075. Dagli appunti: i data module stanno in un archivio con un suo numero
  di issue; il percorso è negli appunti, nella parte sul lavaggio.
- **4.5 RDR-QA.** Il ciclo ne scrive il codice nella nota della 010. Dentro il file è nel campo «Orig.
  Ref. No.».

---

## Domande aperte

Q1 (chat vecchie) è chiusa: in QA dal 22-12.

| # | Domanda | Chi risponde | Serve a |
|:-:|---|---|---|
| Q2 | «FONTE OEM», «CHANGE», «TASK»: nei lavaggi il Task è una RN. Un esempio in una riparazione, o con un `E2-…`? | collega | 2.4 |
| Q3 | Codici SAP dei prodotti chimici: da dove si prende l'elenco giusto, da MOS? *(solo se si fa)* | cliente | 2.6, 3.11 |
| Q4 | Verbale CND: è una tabella SQL (appunti) o un file da scaricare da MOS (Excel)? Un estratto *(solo se si fa)* | cliente | 2.7, 3.10 |
| Q5 | Timbro: le tabelle pre e post sono nella stampa o nel DT? Cosa vuol dire «se controllo p/n a il contenuto del se»? *(solo se si fa)* | cliente | 2.8 |
| Q6 | DT che manca: si ferma **tutto** il ciclo o solo l'operazione che lo cita? (per ora: Warning; il fermo è pronto, spento) Negli appunti c'è sia «bloccare» sia «warning su mancato caricamento» | utente, poi cliente | 3.4 |
| Q7 | Firme: basta vedere che c'è, o bisogna leggere il nome? (per ora: basta che ci sia) | cliente | 3.6 |
| Q8 | Ci mandate le 3 RI? La RN alla issue 15 va bene al posto della 09? Il manuale OEM alla 57 al posto della 56? | cliente | 4.1 |
| Q9 | Schede dal NAS «non mascherat…» (la cella dell'Excel è tagliata): cosa vuol dire, e chi può copiarle su S3? | utente, poi cliente | 4.2 |
| Q10 | Data module: ingestionarli tutti o solo quelli caricati a mano? «Aggiungere colonna» vuol dire una colonna nella risposta? | utente, poi cliente | 4.4 |
| Q11 | I documenti su S3 di prima del 2023 si possono cancellare? | cliente | 4.6 |
| Q12 | «Errore su logo»: che errore si vede, e su quale tipo di documento? | utente | 4.7 |
| Q13 | Generazione: «potrà inserire solo cleaning, fpi e …»: quali altre schede? | cliente | 6.6 |
| Q14 | Marcatura: altezza massima 6,5 mm in C3 080, 4,00 mm in A3 070 e nel supporto 075, con gli stessi data module. È giusto? | cliente | cicli in QA |
| Q15 | RN, RI e RDR che caricherete: sono PDF con il testo o scansioni? Quante pagine ha la più lunga? | cliente | 4.9 |
| Q16 | Se un documento citato non viene caricato: la validazione parte con un Warning o si ferma? (per ora: parte, con una riga in alto) | utente, poi cliente | 4.9 |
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
