# Controllare un ciclo a mano

Sul PC questo file è `docs/CONTROLLI.md`, nella cartella `app_cycle_validation_v2`. In VS Code:
**Ctrl+P**, scrivi `CONTROLLI`, Invio. Arriva con **Aggiornare** (`COPILOT.md`, 2.1).

## 0. Le fasi, per ogni ciclo

1. **Valida** il ciclo dal frontend e fai le foto dei risultati.
2. **Prepara il foglio:** `COPILOT.md`, passo **A1**. Cambi solo `$nome`, cioè una parola del
   nome del PDF.
3. **Controlla tu** il ciclo: sezioni 1 e 2. I manuali si trovano come dice la sezione 3.
4. **Confronta con la v2**, colonna per colonna: sezione 4.
5. **Mandami** il risultato: sezione 5.

## 1. Una volta per ciclo

1. **Testata (pagina 1):** motore, stadio, riparazione (per esempio A4), nota con la sezione.
2. **Stadio e sezione vanno insieme.** Pale LPT: stadio 6 = sezione che finisce con **31**,
   stadio 7 = con **32**.
3. **Piè di pagina (dopo l'ultima operazione):** `RIP` uguale alla riparazione della testata.
4. **Riga NOTE** (targa `NOTE`, spesso la 010): non è un lavoro. Leggi solo quali manuali e
   task cita (sono le fonti), poi **saltala**.
5. **Ciclo simile** (se c'è, per esempio la combinata): guarda le differenze, ma un altro stadio
   può avere targhe e schede diverse.

## 2. Per ogni operazione, in quest'ordine

I punti vanno dal più veloce al più lento. Quando trovi un errore, scrivilo nel foglio e
continua con gli altri punti.

| # | Cosa | Dove | È un errore se… |
|---|---|---|---|
| 1 | **Targa** | foglio, oppure `machine_tags.json` | «nella conoscenza: no»; oppure la funzione non c'entra con il lavoro (un banco di lavaggio per una raccordatura) |
| 2 | **Targa sulle pagine dopo** | PDF | l'operazione continua alla pagina dopo con un'altra targa |
| 3 | **Italiano = inglese** | PDF | numeri, misure, codici, sezioni diversi; «non» da una parte e no dall'altra; «massimo» contro «minimo» |
| 4 | **Pollici e mm** | PDF | non corrispondono (1 inch = 25,4 mm) |
| 5 | **Rimandi** («op.10», «operazione 70») | PDF | l'operazione citata non c'è, è la riga NOTE o non fa quella cosa |
| 6 | **Task** | foglio, oppure `tasks.json` | c'è solo la sezione (manca il numero); è di un altro stadio; non esiste nel manuale |
| 7 | **Scheda** (se c'è) | foglio, oppure `process_sheets.json` | non esiste; motori senza quello del ciclo (GENX, LEAP); trattamento per un altro materiale (per esempio non gamma TiAl) |
| 8 | **SP.ORIG accanto alla scheda** | foglio, oppure `tasks.json` | incompleto o non esiste |
| 9 | **Scheda che manca** | PDF | attacco chimico, liquidi penetranti (FPI) o rivestimento **senza** scheda |
| 10 | **Contro il manuale** (solo se ci sono numeri, limiti, aree, divieti) | il manuale (sezione 3) | il manuale dice un'altra misura, un altro limite o vieta quello che la stampa chiede |

Nel foglio, alla riga «Errore trovato», scrivi `no`, oppure `sì` e il numero del punto (per
esempio `sì 3` = italiano e inglese diversi).

## 3. Trovare manuali, targhe e schede

**Con il foglio (più veloce):** fai **Ctrl+clic** sul testo tra `[ ]`. Il manuale si apre alla
riga giusta. Se il link non si apre, segui i passi qui sotto.

**A mano:**

1. **La cartella della conoscenza.** Nella barra a sinistra di VS Code apri
   `eval/casi/aziendali/conoscenza/`, poi la cartella `foto-…` più recente, poi
   `Manufacturing AI/ingestion-v2-test-qa-output/knowledge/civil/`. Apri `current.json`: la
   riga `path` dice la versione da usare (`v/<versione>/`). Entra in quella cartella. Dentro
   ci sono:
   - `documents/`: i manuali, uno per file `.md`;
   - `manifest.json`: quale file è quale manuale;
   - `tasks.json`: dove sta ogni task (manuale, riga di inizio e di fine);
   - `machine_tags.json`: le targhe, con la loro funzione;
   - `process_sheets.json`: le schede, con trattamento e motori.
2. **Quale manuale.** Il codice del manuale è nel PDF: nel piè di pagina (`OEM`), nella nota
   della testata e nella riga NOTE («<manuale> TASK <codice>»). Un task che comincia con `70-`
   è dell'**SPM** (pratiche standard).
3. **Il file del manuale.** In `manifest.json` premi **Ctrl+F** e scrivi il codice del
   manuale, senza spazi. Accanto c'è `"file": "documents/….md"`: è il manuale. Aprilo con
   **Ctrl+P** e il nome del file.
4. **Il task nel manuale.** Ci sono due modi:
   - in `tasks.json` premi **Ctrl+F** e scrivi il task. `line_start` è la riga dove comincia:
     nel manuale premi **Ctrl+G** e scrivi quella riga;
   - oppure nel manuale premi **Ctrl+F** e scrivi il task.

   Per un task scritto con la sezione («72-…, REPAIR 001») cerca il tipo e il numero
   (`REPAIR 001`, `INSPECTION 001`, `CLEANING 001`) e guarda che la sezione sia quella giusta.
5. **La targa.** In `machine_tags.json` premi **Ctrl+F** e scrivi la targa: accanto c'è la
   funzione. Se non c'è, la targa non è nella conoscenza.
6. **La scheda.** In `process_sheets.json` premi **Ctrl+F** e scrivi il codice (prova anche
   senza spazi e trattini): accanto ci sono il trattamento (`treatment`) e i motori
   (`engine_families`).
7. **Cercare un codice dappertutto.** Premi **Ctrl+Shift+F**, scrivi il codice e, sotto, in
   «files to include», scrivi `knowledge`.

`<!-- page 12 -->` nel manuale vuol dire «qui comincia la pagina 12 del PDF»: così ritrovi la
pagina anche nel manuale originale.

## 4. Confrontare con la v2

Per ogni operazione guarda le colonne del frontend accanto ai tuoi punti:

| Colonna del frontend | Cosa controlla la v2 | I tuoi punti |
|---|---|---|
| Sources Feedback | il manuale e il task delle fonti ci sono | sezione 1 |
| Op. Feedback | la descrizione contro il manuale, italiano e inglese, i rimandi | 3, 4, 5, 10 |
| TM Feedback | la targa | 1, 2 |
| Task Code Feedback | il task | 6 |
| Scheda Feedback | la scheda, lo SP.ORIG, la scheda che manca | 7, 8, 9 |

Per ogni errore, tuo o della v2, scegli una parola:

- **trovato:** l'errore c'è e la v2 lo segnala, con un Error oppure con un Warning «da
  guardare»;
- **falso:** la v2 segnala un Error, ma l'errore non c'è;
- **mancato:** l'errore c'è e la v2 dice OK o N/A.

Un Warning «[non controllabile]» vuol dire che alla v2 mancava un documento. Se l'errore c'è,
conta come **mancato**.

## 5. Cosa mandare a Claude

Una riga per operazione con un errore: numero, tipo e la parola della sezione 4, **senza
codici**. Per esempio:
`070 targa: trovato` · `100 scheda: falso` · `140 lingue: trovato` · `150 rimando: mancato`.
Alla fine scrivi `il resto ok`.

Non mandare la foto del foglio, né dei file della conoscenza: hanno i codici veri.
