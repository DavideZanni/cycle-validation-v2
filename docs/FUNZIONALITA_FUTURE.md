# Funzionalità future

Che cosa chiede il cliente, che cosa è fatto e che cosa manca. Aggiornato al **23-12-2026**. Viene dagli appunti e
dall'Excel delle priorità. Esempi inventati: i codici veri restano negli appunti sul PC.

**Stati:** ✅ fatta · 🔵 in corso · 🟡 in parte · ❌ da fare · ⏸ ferma, aspetta una risposta (Q2, Q3… in fondo) o un'altra
voce. **Diff.:** quanto è difficile. **Prio.:** quella dell'Excel (1 = prima; «—» = non c'è).

## 1. A che punto siamo

| Argomento | Scadenza | ✅ | 🔵 | 🟡 | ❌ | ⏸ | In breve |
|---|---|:-:|:-:|:-:|:-:|:-:|---|
| 1. PVRM340 e agente | 22-12-2026 | 8 | – | 3 | – | 2 | scritto; restano dettagli e le schede |
| 2. Controlli nuovi | 23-01-2027 | 4 | – | 1 | – | 1 | tre scritti, da portare in QA |
| 3. Cartellini operativi (DT) | lavaggio 22-12-2026, il resto 23-01-2027 | 11 | 1 | 2 | 2 | – | lavaggio scritto, da provare con le RN vere |
| 4. Dati e ingestion | nelle ferie | 1 | 1 | 3 | 2 | 3 | **si lavora adesso** |
| 5. Produzione | la decide l'utente | – | – | 3 | 2 | – | dopo |
| 6. Generazione dei cicli | 26-02-2027 | – | – | – | 9 | 1 | non iniziata |
| 7. Cose future possibili | – | – | – | 1 | 1 | 6 | solo se il cliente le chiede |
| **Totale** | | **24** | **2** | **13** | **16** | **13** | 68 voci |

## 2. Da fare, in ordine

| # | Che cosa | Voce | Chi |
|:-:|---|:-:|---|
| | **Adesso** | | |
| 1 | Provare i 5 lavaggi con le RN nella loro cartella (`COPILOT.md`, passi 1-3) | 3.1, 4.10 | utente |
| 2 | Il pulsante «Documenti (RN, RI, RDR)» (`COPILOT.md`, passo 5) | 4.9 | collega del frontend |
| 3 | Portare in QA i controlli nuovi | 5.5 | utente e Claude |
| | **Ingestion, nelle ferie** | | |
| 4 | Capire perché 318 documenti su 693 sono incompleti | 4.11 | utente e Claude |
| 5 | Ingestionare le schede di processo, poi i controlli che le usano | 4.2, poi 1.6, 1.7, 2.5 | utente e Claude |
| 6 | Le figure dei manuali | 4.8 | utente e Claude |
| 7 | Contare i documenti su S3 dal 2023 | 4.6 | utente e Claude |
| | **Quando il cliente dà i file** | | |
| 8 | Le 3 RI e i 10 data module dei lavaggi | 4.1, 4.4 | cliente |
| 9 | I DT di riparazione, con foto e disegni | 3.2, 3.7-3.9 | cliente, poi Claude |
| 10 | Un esempio di «CHANGE» | 2.4 | cliente |
| | **Più avanti** | | |
| 11 | Produzione; il DT va in QA solo dopo | 5 | utente e Claude |
| 12 | Generazione dei cicli | 6 | utente e Claude |

## 3. Le voci aperte

### PVRM340 e agente

| N. | Funzionalità | Stato | Che cosa c'è già | Che cosa manca | Diff. | Prio. |
|:-:|---|:-:|---|---|:-:|:-:|
| 1.2 | Error con i due lati: «Nel ciclo: … Nel manuale: …» | 🟡 | in QA | vederlo su un ciclo EJ200 con un errore vero | bassa | — |
| 1.4 | Pagina e riga nei Warning | 🟡 | pagina, paragrafo e passo | il numero di riga: è solo nel report, nella cella aiuta poco | bassa | 4 |
| 1.5 | Leggibilità | 🟡 | testi accorciati | i colori: li cambia il collega del frontend | bassa | 4 |
| 1.6 | Warning se la scheda EJ200 non si trova | ⏸ | la colonna mostra il codice, esito N/A | le schede (4.2) | bassa | — |
| 1.7 | «Il manuale non basta», ma c'è nella scheda | ⏸ | – | le schede (4.2) | media | — |

### Controlli nuovi

| N. | Funzionalità | Stato | Che cosa c'è già | Che cosa manca | Diff. | Prio. |
|:-:|---|:-:|---|---|:-:|:-:|
| 2.4 | «FONTE OEM», «CHANGE», «TASK» | 🟡 | Fonte OEM e Task si leggono e si controllano | «CHANGE»: con che cosa si confronta? Serve un esempio (Q2) | media | 1.2 |
| 2.5 | La scheda giusta per il task | ⏸ | – | la tabella delle schede (4.2) | media | 1.2 |

### Cartellini operativi (DT)

Le regole: `REGOLE_CARTELLINI_OPERATIVI.md`. Come funziona: `DOCUMENTAZIONE.md` 6.7. Il DT lo carica l'utente con il
ciclo e non si ingestiona.

| N. | Funzionalità | Stato | Che cosa c'è già | Che cosa manca | Diff. | Prio. |
|:-:|---|:-:|---|---|:-:|:-:|
| 3.1 | **Lavaggio con i DT veri** | 🔵 | 5 lavaggi veri letti; trovati errori veri tra stampa e DT; `prova-cartelle` li prova tutti insieme | rifare i 5 con le RN; i punti qui sotto; la prova dal frontend | alta | 1.0 |
| 3.2 | DT nelle riparazioni | 🟡 | ciclo, data, descrizione, firme | i DT veri, poi si decide che cosa controllare in più | media | 1.1 |
| 3.7 | Foto | ❌ | – | con i DT di riparazione; una foto dice poco | media | — |
| 3.8 | Disegni del DT | 🟡 | si guardano se un valore non è in nessun testo | confrontare tutte le quote: servono 5-10 disegni veri | alta | — |
| 3.9 | Figura del manuale uguale a quella del DT | ❌ | – | con i DT di riparazione; rischio di Error falsi | alta | — |

**Lavaggio, che cosa resta da guardare** (M01, M03, M04, M10, M12):

| Punto | Dove | Come si chiude |
|---|---|---|
| P/N che la RN non sembra avere | M01 030 (righe 24-32), M03 020 (31), M04 020 (2, 3, 5) e 030 (2) | foto, dopo la prova |
| Righe lette a metà | M01 030 (20 senza RN, 33 senza P/N), M04 020 (1) e M12 020 (6) senza P/N | foto, dopo la prova |
| Nessun data module sotto «Cleaning Procedure» | le RN di M04 030, 040 e 050 | foto della RN |
| Stampa e DT non sono d'accordo | tabella in `COPILOT.md`, passo 10 | il cliente |

### Dati e ingestion

| N. | Funzionalità | Stato | Che cosa c'è già | Che cosa manca | Diff. | Prio. |
|:-:|---|:-:|---|---|:-:|:-:|
| 4.11 | Documenti ingestionati incompleti | ❌ | si sa quanti: 318 su 693. Si pubblicano lo stesso, con una nota | capire perché e correggere: si comincia da qui | alta | — |
| 4.2 | Schede di processo | ⏸ | – | capire dove sono (il cliente le ha sul NAS); copia su S3 dell'ultima versione, con la tabella che lega task e schede; ingestion (Q9) | alta | 2 |
| 4.8 | Figure dei manuali | 🟡 | lette durante la validazione, solo se serve | leggerle una volta sola nell'ingestion: il prompt per RN e RI, e le figure delle RDR | alta | — |
| 4.6 | Documenti su S3 dal 2023 | ❌ | – | contarli per tipo e anno, lista degli incompleti. Niente si cancella senza il sì del cliente (Q11) | media | — |
| 4.9 | RN, RI e RDR caricate a mano | 🟡 | il servizio, provato con documenti inventati | il pulsante; la prova con documenti veri | alta | — |
| 4.10 | RN dei lavaggi | 🔵 | si leggono dalla cartella `RN`, senza ingestion | mettere nelle cartelle quelle che mancano | bassa | — |
| 4.4 | Data module caricati a mano | 🟡 | motore, versione, metodo e valori | 10 file, dal cliente (Q10) | media | 2 |
| 4.1 | Documenti mancanti dei cicli | ⏸ | 4 trovati su 7 | le 3 RI: senza, C1, C2 e il supporto cuscinetto non si controllano davvero (Q8). Codici in `DOCUMENTI_MANCANTI.txt` | bassa | — |
| 4.7 | Errore sul logo | ⏸ | – | capire che errore è (Q12) | ? | — |

**4.9, come funziona** (`DOCUMENTAZIONE.md` 10.5; solo EJ200):

- Senza file: tutto come prima. Con almeno un file: si usano **solo** i file caricati.
- Se manca un documento la validazione parte lo stesso e una riga in alto dice quale.
- Il documento si riconosce dalla pagina, non dal nome del file.
- Al massimo 80 file, 50 MB l'uno, 300 MB in tutto. 0 $ se i PDF hanno il testo; una scansione costa a ogni validazione.
- Se il cliente carica una issue vecchia il programma non lo può sapere: la cella scrive la issue usata.
- **Prova finale:** gli stessi cicli con i documenti ingestionati e con quelli caricati, celle a confronto.

### Produzione

| N. | Funzionalità | Stato | Che cosa c'è già | Che cosa manca | Diff. |
|:-:|---|:-:|---|---|:-:|
| 5.5 | Prossimo deploy in QA | 🟡 | scritto su `main`: 1.4, 2.1-2.4, 4.9, tempi fuori dalle descrizioni, stampe che si fermavano a pagina 3 | il deploy, quando si torna su `develop` | bassa |
| 5.1 | Prove in QA | 🟡 | sei cicli EJ200 e gli stadi 5, 6 e 7 civili; 0 Error falsi nelle ultime prove | il ciclo civile più lungo, un DR nel modulo sbagliato, la prima validazione di una chat nuova | bassa |
| 5.2 | Misura EJ200 con errori messi apposta | 🟡 | 6 errori trovati su 7 | 30 copie dei cicli con un errore ognuna | media |
| 5.3 | Grande ingestion civile | ❌ | la lista di ciò che manca | manuali e schede con classe e materiale; per ultima | alta |
| 5.4 | Messa in produzione | ❌ | – | bucket e secret di produzione, diversi da QA | media |

Le altre migliorie tecniche: `MEMORIA.md`, sezione 8.

## 4. Generazione di un ciclo da una RDR (più avanti)

| N. | Funzionalità | Stato | Che cosa manca | Diff. |
|:-:|---|:-:|---|:-:|
| 6.1 | Lettura della RDR | ❌ | raccordatura, attacco acido, FPI (la marcatura si legge già) | alta |
| 6.2 | Operazioni fisse | ❌ | scriverle dallo schema qui sotto | bassa |
| 6.3 | Uscita in Excel | ❌ | un file modificabile; per ogni riga anche da dove viene | bassa |
| 6.4 | Colonna «DT: sì» | ❌ | quando il testo è troppo lungo, o nella scheda o nella RDR c'è un'immagine; il DT lo fa la persona | bassa |
| 6.5 | Controllo della bozza | ❌ | farla passare dai controlli della v2 | media |
| 6.6 | Scheda e impianto di FPI e attacco acido | ⏸ | la tabella di correlazione (4.2, Q13): dal codice `E2-…` alla riga giusta; senza codice sceglie lo specialista | media |
| 6.7 | Targhe proposte | ❌ | l'elenco da MOS; per la FPI dalla tabella di correlazione | media |
| 6.8 | Attrezzi e consumabili | ❌ | proporli per il ciclo | media |
| 6.9 | Ciclo simile e ID | ❌ | cercarlo su MOS; ID = sigla EJ, codice del pezzo, riparazione in fondo | ? |
| 6.10 | Montaggio e smontaggio | ❌ | la sequenza dai data module, partendo dal primo cartellino della cartella | alta |

**Lo schema** (numerazione libera). Fisse: 005 descrizione e codice della RDR · 010 prelievo · 020 presa in carico · 080
collaudo · 090 preservazione · 100 collaudo finale con la checklist. Dalla RDR: 050 raccordatura · 060 attacco acido · 070
FPI · 075 marcatura, se «Parts to be marked with RDR No = Yes». Firma, tempi e rilascio restano alla persona.

## 5. Cose future possibili

**Non si fanno adesso** (deciso dall'utente il 23-12): solo se il cliente le chiede.

| N. | Funzionalità | Stato | Che cos'è | Che cosa serve | Diff. | Prio. |
|:-:|---|:-:|---|---|:-:|:-:|
| 2.7 | Verbale CND | ⏸ | il verbale dei controlli non distruttivi dice quale scheda FPI va con quale P/N: si confronta con il ciclo | un estratto (Q4) | alta | 1.5 |
| 3.10 | Scheda e contenuto | ⏸ | se il verbale CND parla di silicone, nell'immagine il silicone c'è | 2.7 e 3.8 | alta | 1.3 |
| 2.6 | Prodotto chimico e codice SAP | ⏸ | codice diverso o assente: Warning; anche per i consumabili | l'elenco dei codici (Q3) | media | 1.3 |
| 3.11 | Codice SAP sul DT | ⏸ | lo stesso controllo, sul cartellino | 2.6 | media | 1.3 |
| 2.8 | Timbro nelle tabelle pre e post | ⏸ | si guarda solo che il campo ci sia; con un «IF» anche lo spazio per la condizione | sapere dove sono le tabelle (Q5) | media | 3 |
| 2.9 | Attrezzature su SAP | ⏸ | confrontarle con SAP | parlarne con il cliente | ? | — |
| 4.5 | RDR-QA | ❌ | trovare la RDR dal codice nella nota della 010; nel file è il campo «Orig. Ref. No.» | un esempio vero e una modifica all'ingestion | media | 2 |
| 4.3 | Data module della marcatura e manuale OEM | 🟡 | i data module dicono altezza e profondità della marcatura: si possono già caricare con il ciclo. Il manuale OEM è quello del costruttore, citato in testata | ingestionarli | bassa | — |

## 6. Già fatte

| Argomento | Che cosa | Dove si vede |
|---|---|---|
| PVRM340 e agente | 1.1 conto del manuale (0,31 = 1,25 × 0,25) · 1.3 chat salvate · lettura del PVRM340 · OK puliti · meno «Da guardare a mano» · contenuto della descrizione cercato nei documenti · rimozione delle protezioni · «Completed with Warnings» | in QA |
| Controlli nuovi | marcatura e RDR | in QA |
| Controlli nuovi | 2.1 P/N nella RN · 2.2 codice nella RN che l'operazione cita · 2.3 da una RN all'altra, fino a 3 salti | su `main`, non in QA |
| DT | lavaggio riconosciuto da «CLEANING» · lettura delle tabelle · ciclo, data, descrizione · RN e scheda contro il ciclo · P/N e data module contro la RN · caricamento e colonna DT · «ATTENZIONE» nell'OK | su `main`, non in QA |
| DT | 3.3 il DT risponde ai dubbi sulla descrizione · 3.4 ciclo fermo se manca il DT, **spento** (Q6) · 3.5 valori della RN nel DT · 3.6 firme (Q7) | su `main`, non in QA |
| Dati | targhe aggiornate da Redshift | in QA |

## 7. Domande aperte

| # | Domanda | Chi risponde | Serve a |
|:-:|---|---|---|
| Q2 | «CHANGE»: un esempio in una riparazione, e con che cosa si confronta? | collega | 2.4 |
| Q6 | DT che manca: Warning o si ferma tutto il ciclo? Per ora Warning; il fermo è pronto, spento | utente, poi cliente | 3.4 |
| Q7 | Firme: basta che ci sia, o si legge il nome? Per ora basta che ci sia | cliente | 3.6 |
| Q8 | Ci mandate le 3 RI? Va bene la RN alla issue 15 al posto della 09, e il manuale OEM alla 57 al posto della 56? | cliente | 4.1 |
| Q9 | Schede: dove sono, chi le può copiare su S3, e «non mascherat…» (la cella dell'Excel è tagliata) che cosa vuol dire? | utente, poi cliente | 4.2 |
| Q10 | Data module: ingestionarli tutti o solo quelli caricati a mano? | utente, poi cliente | 4.4 |
| Q11 | I documenti su S3 di prima del 2023 si possono cancellare? | cliente | 4.6 |
| Q12 | «Errore su logo»: che errore si vede, e dove? | utente | 4.7 |
| Q14 | Marcatura: altezza massima 6,5 mm in C3 080, 4,00 mm in A3 070 e nel supporto 075, con gli stessi data module. È giusto? | cliente | cicli in QA |
| Q15 | RN, RI e RDR che caricherete: hanno il testo o sono scansioni? Quante, e quanto grandi? | cliente | 4.9 |
| Q17 | Nel lavaggio le RN possono essere decine: si caricano tutte a mano? | cliente | 4.9 |
| Q18 | Un documento non caricato ma già ingestionato si può usare, dicendolo? Per ora no | utente, poi cliente | 4.9 |
| | **Solo se si fanno quelle voci** | | |
| Q3 | Codici SAP: da dove si prende l'elenco giusto? | cliente | 2.6 |
| Q4 | Verbale CND: è una tabella SQL o un file da scaricare da MOS? | cliente | 2.7 |
| Q5 | Timbro: le tabelle pre e post sono nella stampa o nel DT? «Se controllo p/n a il contenuto del se»? | cliente | 2.8 |
| Q13 | Generazione: «potrà inserire solo cleaning, fpi e …»: quali altre schede? | cliente | 6.6 |

## 8. Dagli appunti alle voci

Dov'è finito ogni appunto, per non perdere niente.

| Appunto | Voce |
|---|---|
| Formato PVRM340; completed with warning; consigli negli OK; troppi «da guardare»; ridondanze; rimozione protezioni; chat; 0,31 mm; codici della marcatura; targhe da Redshift | fatti |
| Warning sulla colonna «spec»; il manuale non basta, ma è nella scheda | 1.6, 1.7 |
| Riga e pagina; colori e leggibilità | 1.4, 1.5 |
| P/N, task dell'op. 030, operazioni ramificate, FONTE OEM - CHANGE - TASK | 2.1-2.4 |
| Scheda giusta per il task; tabella di correlazione; schede dal NAS e versioni | 2.5, 4.2 |
| Contenuto della descrizione, anche nel dettaglio tecnico | 3.3 |
| Se manca il DT bloccare; informazione della RN che manca nel cartellino; firme | 3.4-3.6 |
| Foto, disegni, dati interni; immagini che devono combaciare; Opus o Haiku | 3.7-3.9 |
| Lavaggio: scheda e RN, distinguere lavaggio e repair; date, frontespizio, cartellini a mano, colonna DT; «ATTENZIONE» | fatti |
| Data module e codice del task, caricamento | 4.4 |
| RDR, RN e RI dal 2023; errore su logo | 4.6, 4.7 |
| Verbale CND, silicone; codice SAP; timbro e «se»; attrezzature; RDR-QA; archivio dei data module | sezione 5 |
| Generazione: sequenza, ciclo simile, ID, attrezzi, DT, schede, firma, tempi, montaggio, targhe, tabelle, Excel | sezione 4 |
