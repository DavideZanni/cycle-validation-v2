# Generazione di un ciclo da una RDR

**Stato:** prima versione, provata solo con RDR inventate.

## 1. Come funziona

`RDR (PDF) → lettura → operazioni → controlli della validazione → Excel`

| Passo | File | Che cosa fa |
|---|---|---|
| Lettura | `rdr.py` | codice, issue, pagine e risposta a «Parts to be marked with RDR No», con le funzioni della validazione. Una pagina scansionata non si legge e lo si dice |
| Operazioni | `rules.py`, `draft.py` | prende le operazioni da `config/operazioni.yaml` e le mette in ordine di numero |
| Controlli | `review.py` | passa la bozza alla validazione, con la RDR come unico documento e senza modello |
| Excel | `workbook.py` | foglio «Ciclo» da completare e foglio «Da guardare» |

Se il file non è una RDR, o il codice in testata non si legge, la bozza non si fa e il messaggio dice perché.

## 2. Le operazioni

| Op. | Che cosa | Quando c'è |
|---|---|---|
| 005, 010, 020, 080, 090, 100 | riparazione secondo RDR, prelievo, presa in carico, collaudo, preservazione, collaudo finale | sempre |
| 050, 060, 070 | raccordatura, attacco acido, FPI | se la RDR ne scrive le parole. **Le parole sono un'ipotesi:** si rivedono con una RDR vera |
| 075 | marcatura con il numero della RDR | se la RDR risponde Yes. Con No non c'è, e una nota lo dice. Se la risposta non si legge c'è, da completare |

**La regola:** quello che la RDR non dice non si inventa. Ogni riga dice da dove viene e che cosa manca. Se una
raccordatura, un attacco acido o una FPI non vengono proposti, una nota invita a controllare. Firma, tempi e rilascio
restano sempre alla persona.

Una parola trovata non basta a dire che l'operazione serve: la frase può dire il contrario («no blending»). Per questo
queste righe portano la frase della RDR e sono sempre da completare.

## 3. L'Excel

- Sta in `runs/bozza-<impronta del file>.xlsx`, o dove dice `--uscita`. **Un file che c'è già non si sostituisce mai:** può
  essere stato completato a mano.
- In giallo quello che manca. Targa, Scheda, DT e Tempi sono vuote: le riempie la persona.
- «non giudicata: serve il modello o una persona» non è un errore: il codice da solo non può decidere.

## 4. Che cosa manca

I numeri 6.x sono quelli dell'Excel delle priorità.

| N. | Funzionalità | Stato | Che cosa manca | Diff. |
|:-:|---|:-:|---|:-:|
| 6.1 | Lettura della RDR | 🟡 | zona, limiti e passi di raccordatura, attacco acido e FPI: serve una RDR vera | alta |
| 6.2 | Operazioni fisse | 🟡 | i testi giusti, da chi scrive i cicli | bassa |
| 6.3 | Uscita in Excel | 🟡 | vederlo con chi lo usa | bassa |
| 6.4 | Colonna «DT: sì» | ❌ | quando il testo è troppo lungo, o nella scheda o nella RDR c'è un'immagine; il DT lo fa la persona | bassa |
| 6.5 | Controllo della bozza | 🟡 | ci sono i controlli del codice; il giudizio del modello no | media |
| 6.6 | Scheda e impianto di FPI e attacco acido | ⏸ | la tabella di correlazione (4.2 della validazione, Q13): dal codice `E2-…` alla riga giusta; senza codice sceglie lo specialista | media |
| 6.7 | Targhe proposte | ❌ | l'elenco da MOS; per la FPI dalla tabella di correlazione | media |
| 6.8 | Attrezzi e consumabili | ❌ | proporli per il ciclo | media |
| 6.9 | Ciclo simile e ID | ❌ | cercarlo su MOS; ID = sigla EJ, codice del pezzo, riparazione in fondo | ? |
| 6.10 | Montaggio e smontaggio | ❌ | la sequenza dai data module, partendo dal primo cartellino della cartella | alta |

## 5. Domande aperte

| # | Domanda | Chi risponde |
|:-:|---|---|
| G1 | L'Excel contiene codici e frasi della RDR: può stare sul PC, o deve restare su AWS EU? **Prima di provare una RDR vera** | utente, poi il responsabile |
| G2 | I testi delle operazioni fisse vanno bene così? | chi scrive i cicli |
| G3 | Q13: «potrà inserire solo cleaning, fpi e …»: quali altre schede? | cliente |
