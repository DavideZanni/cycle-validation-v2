# Generazione di un ciclo da una RDR

**Stato:** fa il ciclo intero in Excel, passo per passo. Provata con RDR inventate che copiano il modulo vero (7 pagine,
visto in foto il 24-12); **non ancora con il PDF di una RDR vera**.

## 1. Come funziona

`RDR (PDF) → campi e passi della decisione → operazioni → controlli della validazione → Excel`

| Passo | File | Che cosa fa |
|---|---|---|
| Lettura | `rdr.py`, `form.py` | codice, issue, SD, pezzo, S/N, modulo, marcatura, pagine con le foto. Il valore di un campo si cerca accanto o sotto la sua etichetta. Una pagina scansionata non si legge e lo si dice |
| Passi | `steps.py` | i passi 1), 2)… e i REMARK della pagina «Decision of approval nominee» |
| Italiano | `italian.py`, `config/frasi.yaml` | traduce le frasi note. Una frase si traduce tutta o resta in inglese, «da tradurre»; numeri e codici devono restare gli stessi |
| Operazioni | `works.py`, `draft.py`, `config/operazioni.yaml` | un'operazione per ogni lavoro chiesto, con che cosa manca |
| Documenti | `documents.py` | i codici citati; dai PDF dati con `--documento` prende attrezzi, consumabili e procedura |
| Tabella | `tables.py` | scheda e impianto di FPI e attacco acido da un Excel dato con `--tabella` |
| Controlli | `review.py` | passa la bozza alla validazione, con la RDR e i documenti dati, senza modello |
| Excel | `workbook.py` | i fogli del paragrafo 3 |
| Confronto | `compare.py` | a parte, `confronta`: la bozza contro il ciclo scritto da una persona |

Se il file non è una RDR, o il codice in testata non si legge, la bozza non si fa e il messaggio dice perché.

## 2. Le operazioni

| Op. | Che cosa | Da dove |
|---|---|---|
| 005 | descrizione del lavoro: pezzo, RDR, SD | RDR, prima pagina |
| 010, 020 | prelievo, presa in carico | fisse |
| 050 | raccordatura | passo della decisione |
| 060 | attacco acido | passo della decisione, tabella |
| 070 | FPI | passo della decisione, tabella |
| in mezzo | lavaggio, bilanciatura, controllo dimensionale, passi non riconosciuti | passo della decisione, nel suo ordine |
| 075 | marcatura con il numero della RDR | «Parts to be marked with RDR No.: Yes». Con No non c'è, e una nota lo dice |
| 080 | collaudo delle lavorazioni fatte | fissa |
| 090 | preservazione, con il DT | fissa |
| 100 | collaudo finale, con la checklist di tutte le operazioni in ordine | fissa |

- **Contano solo i passi della decisione.** «During execution of blending…» nella descrizione dice come è nato il difetto:
  non è una riparazione da fare.
- **Un passo non si perde mai:** se non si riconosce, diventa un'operazione con il testo inglese e «che operazione è».
- **«If…» all'inizio** (per esempio il REMARK sulla bilanciatura) → «OPERAZIONE EVENTUALE».
- **«No etching», «not required»** → l'operazione c'è, ma dice di controllare se serve.
- **Numeri:** quelli soliti se l'ordine è quello solito; se no tutto il ciclo va di 10 in 10.
- **DT «SÌ»:** le zone sono nelle foto della RDR, il testo è più lungo di `dt_over`, o la preservazione. Il DT lo fa la persona.
- **Senza la pagina della decisione** si cercano le parole in tutta la RDR, e ogni operazione dice di controllare se è chiesta.

**La regola:** quello che la RDR non dice non si inventa: resta «da completare». Targhe, firma, tempi, revisione e rilascio
sono sempre della persona.

## 3. L'Excel

| Foglio | Che cosa c'è |
|---|---|
| Testata | i dati del ciclo e della RDR; in giallo quelli da scrivere (ID di MOS, riparazione) |
| Ciclo | targa, operazione, descrizione, documenti, scheda, DT, attrezzi, consumabili, tempi, che cosa manca |
| Da dove viene | per ogni operazione: pagina e testo della RDR, perché il DT, controllo della validazione |
| Documenti | tutti i codici citati, da chi, e se sono stati dati |
| Dai documenti | attrezzi, consumabili e procedura dei PDF dati (solo se ce ne sono) |
| Foto per il DT | le pagine della RDR con le foto |
| Passi | tutto il lavoro, dalla lettura al rilascio: fatto, da completare, a mano |
| Da guardare | le note: pagine non lette, altre RDR citate, numero diverso nel nome del file |

- Sta in `runs/bozza-<impronta del file>.xlsx`, o dove dice `--uscita`. **Un file che c'è già non si sostituisce mai:** può
  essere stato completato a mano.
- **Quanto somiglia al ciclo vero:** `cycle-generation confronta rdr.pdf ciclo.pdf` dice quante operazioni sono uguali,
  mancanti e di troppo, se l'ordine e i numeri sono gli stessi e quanti documenti citati coincidono. A schermo solo conteggi,
  titoli di `operazioni.yaml` e numeri di operazione; non scrive file. Un'operazione del ciclo vero si riconosce dalla
  prima parola nota del suo testo: se ne resta una «non riconosciuta», si aggiunge la parola in `words`. Provato solo
  con esempi inventati: con quelli veri dopo la G1.
- «non giudicata: serve il modello o una persona» non è un errore: il codice da solo non può decidere.

## 4. Sul PC aziendale

- Sta in `app_cycle_generation`, accanto alla cartella della v2, sul ramo `feature/cycle-generation`: non va in QA. Il
  ramo parte da `feature/dt`, perché serve la validazione aggiornata. Il blocco che la porta cambia i percorsi verso la
  validazione e copia qui `sdk_finto` (la libreria aziendale dei log, finta).
- **Per provarla a mano:** i blocchi 2.6 di `COPILOT.md`. In `esempi/` ci sono una RDR, un data module e una tabella inventati.
- Le bozze vanno in `runs/`, che è sempre fuori da git: il programma ci scrive un suo `.gitignore`.

## 5. Che cosa manca

I numeri 6.x sono quelli dell'Excel delle priorità.

| N. | Funzionalità | Stato | Che cosa manca | Diff. |
|:-:|---|:-:|---|:-:|
| 6.1 | Lettura della RDR | 🟡 | provarla su RDR vere; le misure scritte nelle foto (serve il modello) | alta |
| 6.2 | Operazioni e testi | 🟡 | misurarli con `confronta` su coppie vere (dopo G1); farli vedere a chi scrive i cicli; altre frasi in `frasi.yaml`, o la traduzione con il modello | media |
| 6.3 | Uscita in Excel | 🟡 | vederla con chi la usa | bassa |
| 6.4 | Colonna «DT: sì» | 🟡 | confermare quando un testo è «troppo lungo» (G5) | bassa |
| 6.5 | Controllo della bozza | 🟡 | ci sono i controlli del codice; il giudizio del modello no | media |
| 6.6 | Scheda e impianto di FPI e attacco acido | 🟡 | la tabella vera (4.2 della validazione, Q13): si cerca il codice `E2-…` in ogni cella e si prende la riga | bassa |
| 6.7 | Targhe proposte | ❌ | l'elenco da MOS | media |
| 6.8 | Attrezzi e consumabili | 🟡 | i data module veri: i titoli dei paragrafi sono quelli dello standard, da provare | media |
| 6.9 | Ciclo simile e ID | ❌ | l'accesso a MOS; ID = sigla EJ, codice del pezzo, riparazione in fondo | ? |
| 6.10 | Montaggio e smontaggio | ❌ | la sequenza dai data module, partendo dal primo cartellino della cartella | alta |

## 6. Domande aperte

| # | Domanda | Chi risponde |
|:-:|---|---|
| G1 | L'Excel contiene codici, frasi e foto della RDR: può stare sul PC, o deve restare su AWS EU? **Prima di provare una RDR vera** | utente, poi il responsabile |
| G2 | I testi delle operazioni vanno bene così? | chi scrive i cicli |
| G3 | Q13: «potrà inserire solo cleaning, fpi e …»: quali altre schede? | cliente |
| G4 | 080 «con verifica diventa eventuale»: quando si scrive «OPERAZIONE EVENTUALE»? | chi scrive i cicli |
| G5 | Da quanti caratteri un testo va nel DT? Ora 600, è un'ipotesi | chi scrive i cicli |
| G6 | La bilanciatura chiesta dal REMARK sta prima o dopo la marcatura? Ora prima | chi scrive i cicli |
