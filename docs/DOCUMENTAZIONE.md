# Documentazione del progetto

Com'è fatto e come funziona Cycle Validation v2, oggi. La storia (cosa si è provato, quando,
perché) sta nella cronologia di git e, in breve, in `MEMORIA.md`.

Gli altri documenti in `docs/`:

| File | A cosa serve |
|---|---|
| `COPILOT.md` | il lavoro sul PC aziendale: cosa fare adesso, i blocchi PowerShell |
| `MEMORIA.md` | in un solo file: i fatti da sapere, le migliorie da fare, la v1 contro la v2 e le validazioni in QA |
| `DOMANDE_PER_IL_CLIENTE.md` | le domande per il cliente nate dalle validazioni, con esempi e risposte |
| `FUNZIONALITA_FUTURE.md` | le funzionalità future: i documenti DT delle operazioni e i cicli creati da un RDR |
| `CONFRONTO_V1_14_CICLI.md` | la v1 sui 14 cicli con errori noti e il testo delle stampe, **con i codici veri** (permesso dal responsabile); è un dato, non si modifica |
| `GUIDA_STUDIO.pdf` | la guida allo studio: ripete questo file in forma da studiare |

Il repository è pubblico: qui ci sono **solo valori inventati** (sezione 17).

## Indice

1. [Cos'è, in breve](#1-cosè-in-breve)
2. [Parole da conoscere](#2-parole-da-conoscere)
3. [Chi fa cosa](#3-chi-fa-cosa)
4. [I principi](#4-i-principi)
5. [La pipeline](#5-la-pipeline)
6. [I controlli](#6-i-controlli)
7. [Esiti e motivi](#7-esiti-e-motivi)
8. [Stato, conteggi, report](#8-stato-conteggi-report)
9. [Il modello](#9-il-modello)
10. [La conoscenza](#10-la-conoscenza)
11. [Le macchine attive](#11-le-macchine-attive)
12. [Impostazioni e profili](#12-impostazioni-e-profili)
13. [Il servizio (API)](#13-il-servizio-api)
14. [I comandi (CLI)](#14-i-comandi-cli)
15. [Misurare la qualità](#15-misurare-la-qualità)
16. [Pubblicare in QA e in produzione](#16-pubblicare-in-qa-e-in-produzione)
17. [Regole sui dati](#17-regole-sui-dati)
18. [Cartelle e file](#18-cartelle-e-file)
19. [Test](#19-test)
20. [Limiti noti](#20-limiti-noti)
21. [Se qualcosa non va](#21-se-qualcosa-non-va)
22. [Come si aggiorna questo file](#22-come-si-aggiorna-questo-file)

---

## 1. Cos'è, in breve

I cicli di riparazione dei motori sono stampe PDF (modulo PVRM320). Ogni ciclo ha una lista di
**operazioni**: cosa fare, su quale macchina, con quale task del manuale e quale scheda di
processo. La v2 legge il PDF e controlla ogni riga contro i dati dell'azienda (manuali, targhe,
schede, recommendation DR, macchine attive). Ogni controllo dà un esito: **CORRETTO**,
**WARNING**, **ERRATO** o **N/A**. La risposta va al frontend nello stesso formato della v1, che
è in produzione e non si tocca.

| Tipo | Cosa è | Particolarità |
|---|---|---|
| **MOS** | ciclo civile (GENX, LEAP) | riferimenti = task dei manuali |
| **DR** | ciclo civile da una Departure Recommendation | in più il controllo della recommendation, che può fermare tutto |
| **EJ200** | ciclo militare | riferimenti = pubblicazioni intere (RDR, EF, RN); dati solo su AWS EU |

Differenze dalla v1:

- l'esito lo decide il **codice**; il modello giudica solo la descrizione e ogni sua citazione
  si ricerca nel manuale;
- un guasto dà WARNING, mai ERRATO;
- la stampa si legge con un parser (0 $), il modello solo se il parser non la riconosce;
- niente ricerca per somiglianza (OpenSearch): il codice sa in quale file e a quali righe sta
  ogni task;
- le due lingue della descrizione si confrontano tra loro e con il manuale.

---

## 2. Parole da conoscere

| Parola | Cosa vuol dire |
|---|---|
| **Ciclo / stampa PVRM320** | il PDF del ciclo: testata ripetuta a ogni pagina, tabella con colonne separate da asterischi |
| **Operazione** | una riga del ciclo: numero (`010`…), descrizione, targa, task, scheda |
| **Descrizione** | il testo dell'operazione, in italiano e poi in inglese, divise da asterischi (nel testo letto: ` / `); EJ200 solo italiano |
| **Fonte** | un riferimento del ciclo: un manuale (con task) o una pubblicazione |
| **Manuale** | documento del costruttore; nei documenti si chiamano M1…M6 |
| **SPM** | Standard Practices Manual, pratiche standard (capitolo 70) |
| **Task** | paragrafo numerato del manuale: `72-00-01-110-001` o `72-00-01 REPAIR 001`; `SUBTASK …` è un passo dentro un task |
| **Famiglia di un task** | il codice senza l'ultimo gruppo (`70-42-00-350`) |
| **Targa** | il codice della macchina (colonna TARGA) |
| **Dati TM** | elenco delle targhe con la funzione della macchina |
| **Macchine attive** | le macchine in uso (Redshift) |
| **Scheda di processo** | il codice dopo `SCHEDA :` (es. `PG 300`) |
| **SP.ORIG.** | il task scritto nella sua colonna, accanto all'operazione o alla scheda |
| **Recommendation DR** | per serial number e condition: `Repair`, `Accept as is` o `Reject` |
| **Conoscenza** | i dati di riferimento pubblicati su S3 da **knowledge-index** (il progetto dell'ingestion) |
| **Versione / `current.json`** | la conoscenza è in cartelle `v/<data e ora>/`; `current.json` dice quale vale |
| **Fotografia** | copia locale di una versione, per le prove |
| **Profilo** | le regole di un tipo di ciclo (`config/profiles/`) |
| **Esito / motivo** | CORRETTO, WARNING, ERRATO, N/A; il motivo dice perché, e ogni motivo ha un solo esito |
| **Sessione** | una conversazione con il modello |
| **GRASP** | regola che fa leggere al modello solo finestre di righe, mai un file intero |
| **Impronta** | i primi 8 caratteri dell'SHA-256 del PDF: il nome del ciclo nei documenti |
| **Variante** | un file `eval/varianti/<nome>.yaml` che cambia le impostazioni, con la sua proposta |
| **Prova / campagna** | una corsa su un insieme di cicli con il punteggio / tante prove in fila |
| **Copia cieca** | copia di un ciclo con un errore messo dal programma, che nessuno vede |

---

## 3. Chi fa cosa

| Chi | Fa | Non fa |
|---|---|---|
| **Claude** | codice, test e documenti nel repository personale, su `main`; i blocchi di `COPILOT.md`; legge le foto | non entra nel PC, in AWS, nel frontend o nel repository aziendale |
| **L'utente** | lancia i blocchi sul PC, manda le foto, fa commit e push nel repository aziendale | non cambia il codice |
| **Copilot** (PC, modalità **Ask**) | legge il codice, lancia prove | non cambia il codice, non legge `data/` (regola dell'organizzazione) |

- **Repository personale** (pubblico): il codice, solo `main`.
- **Repository aziendale**: la v2 in `app_cycle_validation_v2/` sul ramo `develop` (QA),
  accanto alla v1 (`app_cycle_validation/`); `main` = produzione. Si lavora direttamente su
  `develop`: il push di Salvare fa partire la pipeline di QA. Di `docs/` ci va solo
  `DOCUMENTAZIONE.md`; gli altri documenti stanno solo nel repository personale (sul PC su
  disco, fuori da git).
- **Una correzione arriva sul PC così:** Claude su `main` → *Aggiornare* (COPILOT 2.1) → prova →
  *Salvare* (COPILOT 2.2).
- **PC:** Windows 11, VS Code, PowerShell 7, `uv`, Python 3.14 (`.python-version` scritto da
  Aggiornare), AWS con SSO.

---

## 4. I principi

1. **Il codice trova il dove, il modello confronta, il codice decide.**
2. **Ogni esito discende dal suo motivo** (`domain/check.py`, `REASON_VERDICT`): un esito
   incoerente non si può costruire.
3. **Un CORRETTO o ERRATO del modello ha sempre una citazione ritrovata nel file**; senza, è
   WARNING.
4. **Un guasto dà WARNING `ERRORE_TECNICO`, mai ERRATO.**
5. **Assente non vuol dire sbagliato:** un documento che manca dà WARNING `FONTE_ASSENTE`.
6. **Ogni valore letto dal PDF deve comparire nel PDF**, altrimenti WARNING
   `ESTRAZIONE_NON_CONFERMATA`.
7. **Ogni servizio esterno sta dietro una porta** con un finto per i test: la suite gira senza
   rete né credenziali.
8. **Zero token dove si può:** parser e controlli del codice; il modello solo per la descrizione.
9. **Stessa risposta della v1 al frontend:** stesse rotte, campi e prefissi (`No errors found.`,
   `Warning: …`, `Error found: …`, `N/A`).

---

## 5. La pipeline

Una sola pipeline per i tre tipi (`pipeline.py`, `arun_validation`); cambia il profilo.

```
PDF → 1 lettura → 2 tipo di modulo → 3 estrazione → 4 integrità → 5 controlli → 6 consolidamento → 7 report
```

### 5.1 Prima di partire

- Profilo spento: errore `ProfileUnavailableError`.
- DR: serial number e condition facoltativi. Un segnaposto (`-`, `0`, `x`, `na`, `n/a`, `nd`)
  vale «non indicato» (MG132): serve perché il frontend non fa partire il DR con i campi vuoti.
- La versione della conoscenza si fissa qui e vale per tutta la validazione.

### 5.2 Lettura (`ingest/`)

- **PDF con testo:** PDFium, pagina per pagina, 0 $.
- **Foto e scansioni:** le pagine diventano PNG e il modello le trascrive, solo con
  `agent.transcribe_model` (al massimo 60 pagine, 4 insieme).
- **Limiti del file** (`file_limits` del profilo): non vuoto (400), PDF (415), almeno 100
  caratteri di testo; EJ200 al massimo 20 MB e 60 pagine e deve contenere `EJ200`.

### 5.3 Tipo di modulo (`module_kind.py`)

Dalla testata, senza modello: `PROGETTO` dice militare (`EJ200`) o civile (`GENX`, `LEAP`); i
marcatori DR (`module_check.dr_markers`: `\bDR\b`, `DEPARTURE RECOMMENDATION`, `Saa/nnnnn` in
NOTE) distinguono DR da MOS. Tipo diverso da quello scelto: **«Modulo sbagliato»** (422), prima
di spendere. Testata non riconosciuta: non si blocca.

### 5.4 Estrazione (`extract/`)

A cascata: prima il **parser PVRM320** (`extract/pvrm320_report.py`, 0 $), poi il **modello**
(`extract/llm.py`) solo se il parser non riconosce il layout, non trova operazioni o va in
errore per un guasto suo (nel log solo il tipo) (schema chiuso, `prompts/extract_cycle.md` o
`extract_cycle_ej200.md`, ragionamento `high`, 300 s).

Il parser legge testata (`CICLO`, `DESCR.CICLO`, `PROGETTO`, `RIPARAZIONE`, `NOTE`), tabella
(TARGA, NUM. OPER, DESCRIZIONE), righe `SCHEDA :` e `SP.ORIG.`, piè di pagina (`RIP: … OEM: …`).
In più:

- legge anche il **ciclo combinato** (più riparazioni in un ciclo, «C I C L O  C O M B I N A T O»
  nella testata, MG120): motore dopo `MODELLO`, operazioni chiuse da righe di `=`, numero nuovo
  dell'operazione e, sotto, numero e riparazione d'origine (`010/A4`), da cui prende la
  riparazione dell'operazione; le continuazioni ripetono il solo numero d'origine; la riga
  `SCHEDA` senza i due punti (il codice deve avere una cifra); nella riga NOTE anche «TASK
  <codice> DEL MANUALE <manuale>» (o «… MANUAL …»), che dà la fonte di quella riparazione; il
  controllo di lettura non scambia `010/A4` per la riga dell'operazione 010;
- legge per intero i task con la sezione e il tipo citati nel testo (`REPAIR`, `INSPECTION`,
  `CHECK`, `CLEANING`), anche con la virgola («TASK 72-00-00, INSPECTION 001» →
  `72-00-00 INSPECTION 001`);
- rimette in ordine le righe delle stampe modificate a mano (in fondo al PDF, a volte senza
  TARGA e NUM. OPER) e le attacca all'operazione giusta;
- unisce un'operazione su più pagine (banner `CONTINUAZIONE` / `C O N T I N U A`), tenendo la
  descrizione scritta accanto a «CONTINUA ALLA PAGINA SEGUENTE»;
- «OPERAZIONE EVENTUALE» (anche `* … *`, stampe EJ200): il titolo passa all'operazione dopo;
- le fonti, come la v1 (MG113): nei cicli civili una per ogni coppia `<manuale> TASK <codice>`
  o `<manuale> SUBTASK <codice>` della riga NOTE (di solito il manuale del motore e l'SPM),
  più il manuale del piè di pagina se non c'è già; senza coppie, una fonte per riparazione con
  il manuale del piè di pagina e il task della nota in testata (`TASK …`, `CIR <sezione>`,
  `BLENDING <task>`);
- il **task della testata** (`header_tasks`) è solo quello della nota in testata, per la regola
  «task contro testata» (6.2);
- il codice **SP.ORIG.** (anche sulla riga «* ATTREZZATURA PREVISTA *»; «<manuale> <sezione>»
  si legge intero): nei cicli civili, in un'operazione senza scheda è un task citato
  (`task_codes`, colonna Task code, come la v1); con la scheda è il task della scheda; negli
  EJ200 è sempre un task citato, con lo SP.FIAT;
- i **task della descrizione** (`task_codes`): `TASK <codice>`, `SUBTASK <codice>`, `TASK
  <sezione> REPAIR 00N`; nei cicli civili anche un codice completo a cinque gruppi scritto senza
  «TASK» («SECONDO MANUALE … <codice> 3.A», «REFER TO … <codice>»: MG143, come la v1);
- una riga `SCHEDA :` con il codice vuoto segna l'operazione (`sheet_row_empty`);
- il **tipo di operazione** (`operation_type`, la riga in alto nel frontend) è la nota in testata
  senza task e senza la richiesta dei DR (`S00/00000`): «BLENDING», «APPL. LUBRIFIC. SECCO»;
- toglie asterischi di cornice e righe di soli segni;
- un blocco senza numero che non continua nulla è un errore (mai righe perse in silenzio).

Dopo: ciclo senza operazioni = errore. DR senza serial number: si prende dalla stampa
(«APPLY ON S/N …», almeno 6 caratteri con una cifra; con più serial vale quello che ha
recommendation). Se la stampa non ha «S/N», dal numero del DR (MG161): il primo «D.R. CASE #…»
citato dalle operazioni (di solito nella 005); le recommendation con quel numero nel campo
`reference` (almeno 6 cifre; uno contiene l'altro, per la revisione) devono essere di un solo
serial number, che vale come scritto. Con più serial e la condition indicata si tengono i
serial che hanno quella condition, qualunque sia la recommendation (anche `Reject`): se ne
resta uno, vale quello (MG183). Il pezzo si sceglie dal difetto, mai da «quello da riparare»:
così il controllo dice ancora quando il DR chiede di scartarlo. Con più serial o nessuno il
serial resta mancante, e il Warning lo dice (MG162): «il DR citato ha recommendation per N
serial number diversi (M con la condition …), scrivi quello del pezzo» oppure «il DR citato
non ha recommendation nei dati DR».

Il **ciclo estratto** (`domain/cycle.py`): codice, descrizione, motore, tipo di operazione,
codice di riparazione, fonti (`manual`, `task`, `repair_code`, `issue`, `section`), operazioni
(`operation_number`, `operation_description`, `repair_code`, `machine_tag`,
`other_machine_tags`, `task_codes`, `process_sheet`, `original_task` = SP.ORIG.,
`sheet_row_empty`), dati DR. `-`,
`N/A`, `nessuno` valgono «assente».

### 5.5 Integrità (`extract/integrity.py`)

Ogni valore deve comparire nel PDF sulla riga della sua operazione: targa, task, scheda (nei
codici spazi e virgole non contano: «72-00-00, INSPECTION 001» conferma `72-00-00 INSPECTION
001`); per la descrizione basta un numero mancante o più del 20% delle parole. Oltre il 25% di codici fuori
riga il PDF non è impaginato per righe e non si giudica. Descrizione non confermata: niente
modello. Gli altri CORRETTO/ERRATO su valori non confermati diventano WARNING
`ESTRAZIONE_NON_CONFERMATA`.

### 5.6 Controlli

1. Prima i **bloccanti** (solo DR: `dr_recommendation`). Se uno fallisce (esito diverso da
   CORRETTO o N/A, tranne `DR_NON_VERIFICATA`) gli altri sono WARNING `BLOCCATO_A_MONTE` e il
   ciclo è `bloccato`.
2. Poi tutti **insieme**: i controlli del codice in thread e le sessioni del modello. Se qualcosa
   fallisce, le sessioni in corso si fermano.

### 5.7 Consolidamento (`verdict/consolidate.py`, `verdict/final_rules.py`)

Applica l'integrità, conta, dà lo stato (sezione 8). Poi le **regole finali**, accese per nome
con `agent.final_rules`: lavorano sugli esiti già fatti (non sulle righe d'integrità), quindi si
provano sulle prove già fatte con `eval rigioca`, a 0 $.

| Regola | Nella base | Cosa fa |
|---|:-:|---|
| `fonte_assente_una_volta` (MG83) | sì | lo stesso `FONTE_ASSENTE` si dice una volta, con l'elenco delle operazioni; le altre righe diventano N/A `GIA_SEGNALATO`. Targa e scheda hanno ognuna la sua fonte: si uniscono solo con sé stesse, non con gli altri controlli della stessa operazione (MG116) |
| `parola_limite_contro_citazione` (MG87b) | sì | un CORRETTO del modello diventa ERRATO `LIMITE_CONTRO_CITAZIONE` se la descrizione dice «massimo» (o «minimo») in tutte e due le lingue e la riga citata ha solo la parola opposta entro 25 caratteri da un numero in comune («5 MIN» sono minuti) |
| `limite_contro_citazione` (MG87, MG103) | sì | come sopra, ma con il verso letto sullo stesso numero («al massimo 4» contro «almeno 4»); conta solo un numero con un verso solo nella descrizione («SINO 4X» e «ALMENO 4 VOLTE» insieme: niente). «Sino (a)» è un massimo, come «fino a» |

### 5.8 Report (`report/`)

Nella cartella del run (con la CLI `runs/ultimo`): `report.json` (tutto), `report.md` (da
leggere; contiene testo dei manuali: **non si manda a Claude**), `payload.json` (per il
frontend, sezione 13.4).

---

## 6. I controlli

| Controllo | Su cosa | Chi decide | MOS | DR | EJ200 |
|---|---|---|:-:|:-:|:-:|
| `dr_recommendation` | ciclo | codice | — | **bloccante** | — |
| `source` | fonte | codice | sì | sì | sì |
| `task_code` | operazione | codice | sì | sì | nel testo |
| `machine_tag` | operazione | codice | sì | sì | sì |
| `process_sheet` | operazione | codice | sì | sì | N/A |
| `operation_description` | operazione | codice + modello | sì | sì | sì |

Ogni controllo che legge una sorgente esterna passa da `guarded` (`checks/base.py`): se non
risponde, WARNING `ERRORE_TECNICO`.

### 6.1 `source`: le fonti esistono

Il documento si cerca con `resolve/civil.py` (`resolve_document`):

| Situazione | Esito |
|---|---|
| nessun documento (una procedura `D.R. CASE #…` si cerca anche col solo numero) o nessuno pubblicato | WARNING `FONTE_ASSENTE` |
| il nome vale per più pubblicazioni diverse | WARNING `RIFERIMENTO_AMBIGUO` |
| segnato come incompleto nell'indice | CORRETTO con la nota «segnato come incompleto»: l'etichetta esce anche su documenti buoni; dove manca davvero un task lo dicono gli altri controlli (`PUBBLICAZIONE_PARZIALE` non si dà più) |
| issue citata diversa dalla disponibile (EJ200: ne esiste una più recente) | WARNING `VERSIONE_DIVERSA` |
| voce incerta nell'indice | WARNING `DATO_INCERTO` |
| MOS e DR, task citato che il manuale non ha (con la sola sezione basta la sezione) | WARNING `FONTE_ASSENTE` «Il task … non è in nessun file del manuale … nella conoscenza.»: nomina il manuale, non il suo file più recente, che può essere di un'altra sezione (MG182) |
| tutto c'è | CORRETTO |

Si sceglie la pubblicazione più recente; EJ200 confronta con la issue citata.

### 6.2 `task_code`: i task esistono

In ordine:

1. **Task contro testata** (MOS e DR): il task SP.ORIG. accanto all'operazione è della stessa
   famiglia del task della testata ma diverso: ERRATO `TASK_DIVERSO_DALLA_TESTATA`. Famiglie
   diverse (altro processo) o testata senza task: non si confronta. Il task della testata è
   quello della nota in testata, non quelli della riga NOTE: con quelli, sulle 14 stampe, 4
   falsi errori.
2. Nessun task: N/A `CAMPO_ASSENTE`.
3. **MOS e DR:** ogni task si cerca nei manuali delle fonti con lo stesso repair code (se
   nessuna, in tutte); il capitolo 70 prima nell'SPM. Tutti trovati: CORRETTO. Un codice
   completo che non c'è da nessuna parte mentre ci sono i fratelli della stessa famiglia:
   ERRATO `TASK_INESISTENTE` (il messaggio elenca i fratelli; se il ciclo stesso, in testata o
   nelle fonti come la nota 005, cita uno dei fratelli, lo scrive per primo: «Task code non nel manuale, probabilmente
   sbagliato: …; il ciclo cita … (nel manuale ci sono anche …)», MG177; prima della parentesi,
   perché nella cella resti, MG184), ma solo se il task della fonte
   (il REPAIR della testata) è nella conoscenza: se manca, il manuale c'è solo in parte e il
   codice può stare proprio nel file che manca, quindi WARNING `FONTE_ASSENTE` «nella conoscenza
   solo in parte» (MG142). Un codice del capitolo 70 senza fratelli è ERRATO `TASK_INESISTENTE`
   se l'SPM non ha nemmeno un task della sua sezione e la testata cita un task SPM (trovato)
   con la stessa funzione (il quarto gruppo, `350`): il messaggio dice quale (MG148).
   Altrimenti WARNING
   `FONTE_ASSENTE`; se il codice è la sola sezione (`70-00-00`), la cella dice «Task code
   incompleto: c'è solo la sezione …, manca il numero del task» (MG123) e il Warning si
   mostra `[da guardare]`: è un errore della stampa, non un documento che manca (MG129).
   Se nessuno dei manuali citati dall'operazione è nella conoscenza, la cella dice «Manuale non
   ancora caricato nella conoscenza (…): task non controllati.» (MG165), non «task non trovati».
4. **EJ200:** ogni codice deve comparire intero nel testo delle pubblicazioni citate; se no
   WARNING `EVIDENZA_NON_TROVATA`: nella cella «Codici non trovati nei documenti citati:
   controllare a mano. Codici … (cercati in …).» con i documenti letti (MG164). Tra i caratteri del codice spazi, a capo e trattini non
   contano (il ciclo scrive attaccato un codice che il documento scrive con i trattini, o al
   contrario); il codice trovato scritto in modo diverso ha la nota «Scritti con i trattini in
   modo diverso dal documento: … (nel documento …)» (MG160). Nella colonna Task Code del
  frontend i codici trovati si scrivono come li scrive il documento, con i suoi trattini, così
  si copiano e si ritrovano nel documento; quelli non trovati restano come la stampa (MG187).

**Come si trova un task nel testo** (`kb/task_text.py`, se l'indice non lo ha): una riga apre il
task se comincia con il codice (tolti spazi, `#`, grassetto, `TASK` o `CIR`; ammessa una virgola
dopo la sezione); negli SPM basta la sezione; il task finisce al titolo di un altro task; se si
apre in più punti si tiene il blocco più lungo; `SUBTASK <codice>` fino al prossimo subtask, più
i subtask dopo dello stesso paragrafo, fino alla lettera del paragrafo dopo («B. …»), al titolo
di un task o a 100 righe (MG154: i limiti di intaccature e ammaccature stanno nei subtask dopo
quello delle cricche).
Un task scritto con la sezione (`72-00-01 REPAIR 005`, `… CLEANING 001`) in un manuale diviso
in più file si cerca in **tutti** i file, nell'indice e nel testo, e si tiene il pezzo più lungo:
il primo file può avere solo la copertina o un elenco (MG128). Il pezzo non si chiude ai task
con il codice completo della stessa sezione e del gruppo del suo tipo: sotto `… CLEANING 001` i
task `…-1xx-…` (pulizia), sotto `INSPECTION` e `CHECK` i `…-2xx-…`, sotto `REPAIR` i `…-3xx-…`:
lì c'è il testo vero. Un codice completo resta quello del primo file che lo ha.
**Elenchi di rimandi (MG147):** una riga `TASK <codice completo> (<sezione>, REPAIR 004)` fa
parte del pezzo solo se tra parentesi c'è proprio il task cercato; se no lo chiude (è un rimando
a un altro task). Un titolo con la sezione seguito subito da un altro titolo è una voce
dell'elenco («Referenced Procedures»), non il task: non vale. Se la sezione non apre niente, si
passa dal codice completo scritto con lei tra parentesi, purché abbia un titolo vero con del
testo. Un task il cui file non è nella conoscenza resta così «non trovato», non «trovato» con
le righe di un altro file.

### 6.3 `machine_tag`: la macchina esiste ed è attiva

Prima di tutto: **la stessa operazione con targhe diverse su pagine diverse** = ERRATO
`MACCHINE_DIVERSE` (anche con il registro spento). Poi, con le targhe confrontate senza spazi e
maiuscole:

| Nei dati TM | Tra le attive | Esito |
|---|---|---|
| sì | sì | CORRETTO (WARNING `DATO_INCERTO` se incerta) |
| sì | no | **ERRATO** `MACCHINA_NON_ATTIVA` |
| no | sì | WARNING `FONTE_ASSENTE` |
| no | no | WARNING `TARGA_SCONOSCIUTA` |

Nessuna targa: N/A. Registro non raggiungibile: WARNING `ERRORE_TECNICO`. Registro spento (sul
PC): N/A `CONTROLLO_SPENTO`. Si controlla la targa (riga sopra nella colonna), non il centro
responsabile.

### 6.4 `process_sheet`: la scheda esiste ed è coerente

- Nessuna scheda: N/A `CAMPO_ASSENTE`; ma con un **processo speciale** nella descrizione
  (lubrificante secco, rivestimento, attacco chimico, liquidi penetranti, FPI; spruzzatura
  termica, metallizzazione; «secondo la scheda di processo», «as indicated in the process
  sheet»: MG145) WARNING
  `SCHEDA_FORSE_MANCANTE` «Scheda mancante», mai ERRATO. Il processo speciale **non conta**:
  - nella riga con targa `NOTE` (è una nota sul ciclo, non un'operazione);
  - in una frase di precauzione o di divieto («non danneggiare i riporti», «pay attention»,
    «penetrant inspection is not required»);
  - nella nota sul tempo fino all'operazione dopo («time between grit blast and thermal spray
    must not exceed two hours», «tempo tra … e la successiva operazione»): nomina il processo
    dell'operazione dopo, non di questa (MG182);
  - per rivestimento e lubrificante secco, se l'operazione comincia con un controllo
    («ispezione visiva dell'area rivestita», «collaudo»), anche con un'avvertenza davanti
    («ATTENZIONE:», «CAUTION:»: MG144). Attacco chimico e liquidi penetranti contano anche in
    un controllo.

  Sulle 14 stampe giuste: nessun avviso; tolta la scheda alle 20 operazioni di processo
  speciale, l'avviso c'è sempre (`tests/test_real_prints.py`).
- Riga `SCHEDA :` scritta ma con il codice vuoto: WARNING `SCHEDA_FORSE_MANCANTE` «la riga
  SCHEDA c'è ma il codice della scheda è vuoto», anche senza processo speciale; mai ERRATO
  (come la P6).
- EJ200: N/A `NON_VERIFICATO_PER_PROFILO`. Prefissi `SWJ`, `SSS`, `SPS`: N/A `ESCLUSO_DA_REGOLA`.
- Codici confrontati senza spazi, trattini e maiuscole (`CPEC 100-BR` = `CPEC100BR`).
- Trovata e valida per il motore: CORRETTO (se la scheda non elenca famiglie: «applicabilità non
  verificata»).

**Scheda coerente**, dal codice, in quest'ordine:

1. task SP.ORIG. inesistente tra fratelli presenti: ERRATO `TASK_INESISTENTE` (con il task
   della fonte assente dalla conoscenza, solo l'avviso «solo in parte», come sopra: MG142;
   capitolo 70 senza la sua sezione nell'SPM, come sopra: MG148);
2. scheda non nell'indice, che ha altre schede con le stesse lettere: ERRATO
   `SCHEDA_INESISTENTE` (prefisso sconosciuto: WARNING `FONTE_ASSENTE`);
3. scheda di un'altra famiglia di motore: ERRATO `SCHEDA_ALTRO_MOTORE`;
4. materiale della descrizione («materiale base:», «base material:») senza niente in comune
   con quello della scheda: ERRATO `SCHEDA_MATERIALE_DIVERSO` (gamma TiAl e titanio vanno
   d'accordo);
5. liquidi penetranti: scheda locale (nel trattamento «LOCAL», per esempio «LOCAL REMOVER») con
   un task SP.ORIG. che nel titolo non dice «Spot»/«Local», o il contrario: WARNING
   `SCHEDA_TIPO_DA_GUARDARE` `[da guardare]` (MG152). Diventa ERRATO solo se sulle 14 stampe
   giuste non dà falsi avvisi.

Le voci incerte (`DATO_INCERTO`) non danno mai questi ERRATO.

**Task SP.ORIG. della scheda che non c'è** (MG126): se il codice completo accanto alla scheda
non è nei manuali collegati né nell'SPM, e non ci sono nemmeno task della stessa famiglia (se
no è il punto 1), un CORRETTO diventa WARNING `FONTE_ASSENTE` «il task scritto accanto alla
scheda non è nella conoscenza» (il resto del controllo scritto dopo); a un ERRATO o a un avviso
la frase si aggiunge in coda («Inoltre: …»).

### 6.5 `operation_description`: la descrizione è d'accordo con il manuale

L'unico controllo con il modello (`checks/operation.py`). In ordine:

1. descrizione vuota: N/A `CAMPO_ASSENTE`;
2. non confermata dal PDF: WARNING `ESTRAZIONE_NON_CONFERMATA`;
3. **le due lingue, dal codice** (`checks/languages.py`):
   ERRATO `INCOERENZA_LINGUE` se nello stesso punto italiano e inglese hanno
   - **numeri diversi** (una sostituzione; non contano un numero in una lingua sola, le
     conversioni mm ↔ in al 2% e °C ↔ °F ±1, una conversione scritta in una lingua sola). Se
     c'è anche una delle differenze sotto, la stessa frase dice tutte e due, in breve: «Numeri
     diversi (italiano → inglese: 4 → 2) e limite al contrario («…» contro «…»)» (MG178); anche
     «diverso» contro «uguale» (MG150) entra in questa frase (MG181);
   - **codici diversi** (cifre con `/` o di 5 cifre e più, confrontati come elenco);
   - **lo stesso numero con il limite al contrario** («superiore a 4X» contro «not to exceed
     4X»; contano le parole prima del numero, «minori», «maggiori» comprese; un valore
     convertito tra parentesi, «OVER 0.015 INCH (0.38 MM)», ha il limite del valore prima
     della parentesi (MG178); il messaggio mette prima le due frasi, fino al
     numero: «Limite al contrario: italiano «…» contro inglese «…».», così la cella non le
     taglia);
   - **«massimo» contro «minimo»**, anche senza numero (una parola sola per lingua; «5 MIN»
     sono minuti);
   - **un materiale base diverso** («MATERIALE BASE: TIAL» contro «PARENT MATERIAL: INCO718»;
     conta la prima parola, «GAMMA» non conta, «INCONEL» = «INCO»);
   - **un'azione diversa** (rimuovere, raccordare, sostituire, lucidare, sabbiare, saldare,
     pulire): solo se ognuna ha un'azione che l'altra non ha; un'azione dopo «durante», «dopo»,
     «prima di» è una condizione; «ripristinare» = «replace».

   Dettagli: i **rimandi** («operazione 70», «figura 903», «pagina», «tabella», «step») si
   confrontano solo con rimandi dello stesso tipo; una **data** è un codice; descrizioni divise
   in più parti da asterischi si riuniscono per lingua (`language_blocks`); lo stesso limite
   ripetuto si conta per verso. Limite noto: un numero in più in una lingua sola disallinea e un
   numero cambiato vicino può sfuggire.

   **Lo stesso DR**: ogni «D.R. CASE #…» citato deve essere quello del
   ciclo (della recommendation o il primo citato): se no ERRATO `DR_DIVERSO` (e niente
   confronto delle lingue, che prenderebbe il suo posto nella cella);
4. si cercano i **testi di riferimento** (sotto); sorgente che non risponde: WARNING
   `ERRORE_TECNICO`;
5. task citati che il manuale non ha: se una fonte collegata all'operazione ha il suo task (o la
   sua sezione) nel manuale, o se il ciclo è un DR con la procedura della D.R. nella conoscenza
   (MG141), la sessione del modello si fa lo stesso, con quel testo e la frase «i task citati
   non sono nel manuale» (MG125, `compare_without_task`, acceso);
   l'avviso sul task resta nella colonna Task code. Se no (o con `compare_without_task: false`):
   WARNING `FONTE_ASSENTE` subito, senza modello;
6. nessun testo: WARNING `FONTE_ASSENTE`;
7. altrimenti una **sessione del modello** (sezione 9).

**Rimandi a un'altra operazione** (MG124, `checks/references.py`, senza modello): ogni «op.10»,
«OP. 10», «operazione 70», «operation 20» della descrizione deve essere un'operazione del ciclo
che non sia una riga NOTE (si confrontano i numeri: «op.10» = 010). Se no, WARNING «da
guardare» `RIMANDO_DA_GUARDARE` al posto di un OK, di un avviso «non controllabile» o di un
altro avviso, che resta scritto dopo («Il resto del controllo: …»; MG181: la cella mostra una
frase sola, e quella del codice è più precisa); a un ERRATO si aggiunge in coda («Inoltre: …»).
Il rimando alla stessa operazione non conta. Vale anche «operation of 110», «operazione di 110»
(MG146). Non conta un rimando a un altro ciclo: «OP. 45-50 DEL CICLO <codice>», «OP. 45 OF THE
ROUTER <codice>» (MG151). Non nei cicli EJ200 (riferimento a documenti interi).

**Punti dell'elenco tra le lingue** (MG149, `point_mismatches` in `checks/languages.py`, senza
modello): i punti numerati «1)», «(1)» (solo in sequenza 1, 2, 3…; anche senza lo spazio dopo,
«1)SONO», «(1)INDICATIONS», come nelle stampe vere, MG181) si confrontano con quelli con
lo stesso numero dell'altra lingua. Valori (tolte le conversioni mm/pollici e °C/°F) in un punto
di una lingua sola, oppure «ammesso/consentito/allowed/permitted» senza negazione da una parte e
una negazione dall'altra: WARNING «da guardare» `LINGUE_DA_GUARDARE`, che si unisce agli altri
esiti come i rimandi. Sulle 14 stampe un solo avviso, sull'errore noto della 050 di f355dc3c
(«1)sono ammesse cricche» contro «(1)indications less than 0.015 inch…»; test). Diventa ERRATO
solo dopo una campagna senza falsi. Con lo stesso avviso (MG150, `opposite_phrase`): una lingua dice
«differenti/diverse da» e l'altra «same/maintain/equivalent/similar/match» (o «uguali/stesse/
simili» contro «different»), senza la parola «diverso» anche lei; sulle 14 stampe scatta solo
su un errore noto.

**Testi di riferimento** (`resolve/civil.py`, `context_locations`), il primo che c'è:

1. i task dell'operazione;
2. i task delle fonti collegate (una fonte con la sola sezione porta tutti i task della sezione;
   una fonte senza task può essere un documento intero, LEAP);
3. per i DR i task delle recommendation applicabili;
4. la procedura DR intera (`DR_PROC`);
5. senza task citati: i task di al massimo 4 operazioni della stessa riparazione.

In più, sempre: per i DR la **procedura D.R.** con una nota («la deroga vale più del
manuale»); nelle **ispezioni** la sezione `INSPECTION` del manuale del motore e i task
d'ispezione (gruppo 2xx) citati nel ciclo, con una nota («per i criteri vale il motore, non le
definizioni generali dell'SPM»).
E le parti del manuale che la descrizione nomina senza la parola TASK, con sezione, tipo e
numero («RIFERIMENTO ESM 72-00-00, CLEANING 001», «REFER TO 72-00-00, CLEANING 001»), cercate
nei manuali delle fonti (MG122, `referenced_locations`); quelle che non si trovano non danno
avvisi.
E, con la scheda, il task scritto accanto (SP.ORIG., di solito un task SPM: attacco chimico,
liquidi penetranti), se si trova (MG127, `sheet_task_locations`).
**EJ200:** i documenti citati interi, in ordine RDR, EF, RN.

**Dal giudizio all'esito** (`decide_operation`):

| Il modello dice | Citazioni ritrovate | Esito |
|---|---|---|
| `coerente` | almeno una | CORRETTO `VERIFICATO` |
| `contraddetto` | almeno una | ERRATO `CONTRADDIZIONE`, da confermare |
| `coerente` o `contraddetto` | nessuna | WARNING `CITAZIONE_NON_VERIFICATA` |
| `non_verificabile` | — | WARNING `EVIDENZA_NON_TROVATA` |
| `fuori_tema` | — | N/A `FUORI_TEMA` (il testo non parla di quel tipo di operazione) |
| passi finiti | — | WARNING `BUDGET_ESAURITO` |
| errore, tempo scaduto, risposta storta | — | WARNING `ERRORE_TECNICO` |

- **Fuori tema prudente** (MG45): con una negazione, un divieto o un
  limite nella descrizione `fuori_tema` non vale: WARNING e una seconda ricerca in tutti i
  documenti del ciclo. Non conta il «non» delle frasi di precauzione («non danneggiare»,
  «attenzione») e delle frasi che dicono cosa proteggere o mascherare («proteggere le aree che
  non devono essere verniciate»): lì `fuori_tema` vale (MG100). Sulle 14 stampe la regola
  scatta su 37 operazioni (prima 41: le 025 e 065 di c5ff3cd6 e della sua stampa giusta).
- **Collaudo finale** (MG138): nella nota del fuori tema il modello legge che il collaudo
  finale con lista di controllo o modulo e la verifica dei documenti non sono l'ispezione dei
  difetti del manuale: `fuori_tema` (N/A), non «il manuale non basta». Con un limite o un
  divieto nella descrizione resta il fuori tema prudente. Dal codice, senza modello (MG177):
  un'operazione senza task citati, senza limiti né divieti, che nomina il collaudo finale
  («collaudo finale», «final inspection», «general visual inspection») e i documenti o la
  checklist è subito N/A `FUORI_TEMA` «collaudo finale e controllo dei documenti». Sulle 14
  stampe è sempre e solo l'ultima operazione (12 stampe su 14), mai una con un errore noto.
- **Riga NOTE con le sole fonti** (MG178): la riga NOTE corta (fino a 200 caratteri) che dice
  «lavorazione secondo / I.A.W.: task …», con tutti i task tra le fonti del ciclo e senza
  limiti né divieti, non va al modello: N/A `FUORI_TEMA` «Nota con le fonti del ciclo: niente
  da confrontare, i task li controlla la colonna Task Code». Sulle 14 stampe: 7 note; le
  NOTE lunghe (lubrificante secco) e quella con un task che non è tra le fonti (un errore
  noto) vanno ancora al modello.
- **Prelievo e identificazione** (MG180): l'operazione che nomina il prelievo e
  l'identificazione del pezzo («prelievo ed identificazione», «identification of the blade» o
  «of the part»), senza task citati, senza limiti, senza divieti e senza l'elenco dei P/N
  ammessi («applicabile solo ai seguenti PN»), non va al modello: N/A `FUORI_TEMA` «prelievo e
  identificazione del pezzo, senza limiti né task citati; non è nei manuali». Il «se non c'è
  metallo in rilievo, annullare le op. …» è una condizione del ciclo e non conta come divieto.
  Sulle 14 stampe: 6 operazioni, mai una con un errore noto; le 010 con i limiti delle
  raccordature o con i P/N vanno ancora al modello.
- **Controllo visivo di un'altra operazione** (MG186): «controllo visivo della … eseguita in
  OP.N» (o «effettuata», «visual inspection of the … performed in op. N»), senza task citati,
  senza altri numeri, senza limiti e senza divieti, va al modello come le altre. Se il modello
  dice «il manuale non basta», l'esito diventa N/A `FUORI_TEMA` «controllo visivo del lavoro
  dell'operazione N, senza limiti suoi; il lavoro si controlla sull'operazione N». Un Error
  del modello o tra le lingue resta com'è. Sulle 14 stampe: le tre 035 «collaudo eventuale»;
  quella con un errore noto la trova prima il confronto tra le lingue.
- **Dettagli d'officina e valori** (MG101, MG102): una nota dice al modello che i dettagli
  dell'officina che il manuale non nomina (provini e P/N, moduli, zone da proteggere, collaudo)
  e i valori, limiti o divieti che il manuale non scrive non bastano per `non_verificabile`. Se
  il manuale sostiene la lavorazione principale risponde `coerente`, con la citazione, e scrive
  nel campo `unchecked` (al massimo 15 parole) cosa il manuale non nomina («raggio massimo
  0,5 mm»). Esito CORRETTO `VERIFICATO` con «Da guardare a mano: …» nel testo; senza citazione
  ritrovata resta WARNING, come sempre. Un valore diverso nel manuale resta `contraddetto`.
- **Solo italiano** (`agent.italian_only`, spenta; variante `solo_italiano`, MG93): una misura,
  non un modo di lavorare. Subito dopo la lettura della stampa le descrizioni tengono solo la
  parte italiana (`italian_only` in `checks/languages.py`; se le lingue non si riconoscono resta
  tutto), come i cicli EJ200: dice quanti errori noti la v2 trova con una lingua sola.
- **Conferma degli ERRATO:** ogni `CONTRADDIZIONE` si rifà con `confirm_contradiction` (2)
  sessioni; resta ERRATO solo se tutte la ritrovano. Una smentisce: WARNING
  `GIUDIZIO_INSTABILE`; una non si è potuta fare: WARNING `ERRORE_TECNICO`.
- **Le lingue viste dal modello**: per
  ogni operazione in due lingue una sessione corta, senza manuale, cerca solo una **negazione**
  in una lingua sola o un **limite** al contrario; il codice deve ritrovare la differenza nelle
  parole copiate, poi la conferma come sopra. Risultato: ERRATO `INCOERENZA_LINGUE` al posto
  dell'esito del manuale, anche dove il manuale manca. Fino a 8 operazioni per sessione
  (`language_batch_size`).
- **Nella domanda al modello** ci sono già: le due lingue da confrontare ognuna con il manuale,
  la descrizione da scomporre in elementi (valori, limiti, divieti, materiali), «almeno N»
  contro «più di N» non è un errore, e i fatti già risolti dal codice (sezioni, funzione della
  macchina, trattamento della scheda).

### 6.6 `dr_recommendation`: la DR permette la riparazione

Solo DR, **bloccante**, regole della v1.

| Situazione | Esito | Gli altri controlli |
|---|---|---|
| nessun serial number (né dato, o dato come `-`, né nella stampa, né dal numero del DR, anche con la condition: MG183) | WARNING `DR_NON_VERIFICATA` | vanno avanti; la procedura DR si cerca col numero «D.R. CASE #» della stampa |
| nessuna recommendation per il serial | ERRATO `DR_NESSUNA_CORRISPONDENZA` | fermi |
| più recommendation e una senza condition | WARNING `RIFERIMENTO_AMBIGUO` | fermi |
| una sola recommendation | vale per qualunque condition | |
| condition data senza recommendation | ERRATO `DR_NESSUNA_CORRISPONDENZA` | fermi |
| `Repair` | CORRETTO | avanti, con task e procedura DR |
| `Reject` o `Accept as is` / `Use as is` | ERRATO `DR_NON_APPLICABILE` | fermi |
| `Repair` e `Accept as is` insieme | CORRETTO | avanti con la sola `Repair` |
| condition non data: tutte `Repair` / diverse / nessuna `Repair` | CORRETTO / WARNING `DR_NON_VERIFICATA` / ERRATO `DR_NON_APPLICABILE` | avanti / avanti con le `Repair` / fermi |

Le parole si riconoscono senza maiuscole, trattini e punto finale; le condition come `1`,
`"1,2"`, `"[1,2]"` o lista.

Quando il ciclo si ferma per `DR_NESSUNA_CORRISPONDENZA` o `DR_NON_APPLICABILE`, il messaggio
dice anche con quali condition lo stesso serial number va riparato («La riparazione è prevista
con la condition 1 o 3.»), oppure che nessuna lo prevede.

Nel frontend `Reject` e `Accept as is` non sono un errore del ciclo ma una scelta del DR: la riga
DR è un Info azzurro «Riparazione non prevista dal DR: …» e non conta in `cycle_errors_count`.
Nel report resta ERRATO, come nella v1. `DR_NESSUNA_CORRISPONDENZA` (serial o condition senza
recommendation) resta un Error: è un dato sbagliato da correggere.

---

## 7. Esiti e motivi

| Esito | Motivo | Quando |
|---|---|---|
| **CORRETTO** | `VERIFICATO` | verificato, con una prova |
| **ERRATO** | `CONTRADDIZIONE` | il manuale dice altro (confermata) |
| | `INCOERENZA_LINGUE` | le due lingue dicono cose diverse (6.5) |
| | `LIMITE_CONTRO_CITAZIONE` | la riga citata ha il limite al contrario (regola finale) |
| | `TASK_INESISTENTE` | codice che non c'è, tra fratelli presenti |
| | `TASK_DIVERSO_DALLA_TESTATA` | task accanto all'operazione diverso da quello della testata |
| | `MACCHINA_NON_ATTIVA` | targa nei dati TM ma non attiva |
| | `MACCHINE_DIVERSE` | due targhe per la stessa operazione |
| | `SCHEDA_INESISTENTE`, `SCHEDA_ALTRO_MOTORE`, `SCHEDA_MATERIALE_DIVERSO` | scheda non coerente (6.4) |
| | `DR_NON_APPLICABILE`, `DR_NESSUNA_CORRISPONDENZA`, `DR_DIVERSO` | DR (6.5, 6.6) |
| **WARNING** | `FONTE_ASSENTE` | documento, task, targa o scheda non nella conoscenza |
| | `EVIDENZA_NON_TROVATA` | il testo non basta per decidere |
| | `TARGA_SCONOSCIUTA` | targa né nei dati TM né tra le attive |
| | `VERSIONE_DIVERSA`, `PUBBLICAZIONE_PARZIALE`, `RIFERIMENTO_AMBIGUO`, `DATO_INCERTO` | problemi della fonte |
| | `CITAZIONE_NON_VERIFICATA` | citazione del modello non ritrovata |
| | `GIUDIZIO_INSTABILE` | una conferma smentisce l'ERRATO |
| | `DR_NON_VERIFICATA` | mancano serial o condition per scegliere |
| | `SCHEDA_FORSE_MANCANTE` | processo speciale senza scheda |
| | `SCHEDA_TIPO_DA_GUARDARE` | scheda dei penetranti locale con task del pezzo intero, o il contrario (MG152) |
| | `LINGUE_DA_GUARDARE` | lo stesso punto dell'elenco diverso tra le due lingue (MG149) |
| | `RIMANDO_DA_GUARDARE` | la descrizione rimanda a una riga NOTE o a un'operazione che il ciclo non ha (MG124) |
| | `ESTRAZIONE_NON_CONFERMATA` | valore non trovato nel PDF |
| | `BUDGET_ESAURITO`, `ERRORE_TECNICO` | passi finiti, guasto |
| | `BLOCCATO_A_MONTE` | il controllo DR ha fermato il ciclo |
| **N/A** | `CAMPO_ASSENTE` | il campo non c'è |
| | `ESCLUSO_DA_REGOLA`, `NON_VERIFICATO_PER_PROFILO`, `CONTROLLO_SPENTO` | regola, profilo, configurazione |
| | `FUORI_TEMA` | niente da confrontare |
| | `GIA_SEGNALATO` | la stessa fonte assente è già in un altro avviso |

**Due tipi di WARNING** (`warning_kind`), cambia solo come si mostra:

- **`[non controllabile]`**: `FONTE_ASSENTE`, `EVIDENZA_NON_TROVATA`, `PUBBLICAZIONE_PARZIALE`,
  `DR_NON_VERIFICATA`, `BUDGET_ESAURITO`, `ERRORE_TECNICO`: di solito manca un documento;
- **`[da guardare]`**: tutti gli altri, un dubbio vero per una persona.

Tre eccezioni (`shown_kind`, in `domain/check.py`): il fuori tema non accettato (MG99), la fonte
EJ200 a un carattere da un codice del catalogo (MG91) e il task code con la sola sezione, se non
manca altro (MG129), hanno un motivo «non controllabile» ma si mostrano `[da guardare]`. `shown_kind` vale per tutto quello che si legge: testo del frontend,
conteggi del ciclo (`warning_da_guardare`, `warning_non_controllabili`), report e `prova-ej200`.

---

## 8. Stato, conteggi, report

- **Stato:** `bloccato` (un bloccante è fallito), `parziale` (un guasto: `ERRORE_TECNICO`,
  `BUDGET_ESAURITO`, errore della pipeline), altrimenti `completo`.
- **Conteggi:** totale, corretti, warning (`da_guardare` e `non_controllabili`), errati, N/A,
  quota di errori (errati / righe non N/A). Le righe d'integrità non contano.
- **Metadati del run:** id, data, nome e SHA-256 del PDF, profilo, selettori DR, versione della
  conoscenza, modello, impronta dei prompt, versione della v2.
- **Tempi** (`ingest`, `extract`, `checks`, `total`; dentro `checks` le tornate di sessioni,
  una dopo l'altra: `sessions_first` manuale e lingue insieme, `sessions_search` seconda ricerca
  dei «fuori tema», `sessions_confirm` conferme degli ERRATO, solo quelle che ci sono state) e
  **consumi** (token, cache, costo in $,
  passi, sessioni in linea, con ricerca, di conferma).

---

## 9. Il modello

**Dove:** Claude Haiku su **Amazon Bedrock** (`eu-south-1`); l'id del profilo di inferenza
`eu.` è in `data/settings.yaml` sul PC. Il resto del codice parla con la porta `AgentSession`
(`agent/session.py`) e si prova senza rete.

**Come si chiama** (`agent/direct_session.py`): l'API Messages di Bedrock con `invoke_model` di
boto3, la stessa rete (proxy, certificati, credenziali) che sul PC funziona per S3. Read e Grep
li esegue la v2 con le regole GRASP; la risposta arriva con lo strumento `StructuredOutput`.
Cache di Bedrock su istruzioni, strumenti e storia della sessione. Costo dai token, con i prezzi
`direct_input_price` e `direct_output_price` (scrittura in cache ×1,25, lettura ×0,1). Un errore
dice tipi, codice AWS e causa probabile, mai il messaggio. Prova dell'accesso: `eval
chiamata-diretta`.

**Ogni sessione è isolata:** niente impostazioni dell'utente né server MCP; solo **Read** e
**Grep** sui file ammessi (nelle sessioni in linea nessun tool); output con schema JSON chiuso;
nessuna chat salvata; credenziali AWS dell'ambiente.

**In linea o con ricerca:** testo di riferimento fino a `inline_max_lines` (150) righe → nel
messaggio con i numeri di riga, al massimo 3 passi; altrimenti il modello usa Grep e Read, al
massimo 10 passi.

**GRASP** (`agent/tool_policy.py`): ogni chiamata ai tool si controlla prima che parta. Read solo su un
file ammesso e con `limit` ≤ 40 (altrimenti rifiutata con le istruzioni: `offset` = riga − 15,
`limit` = 30); Grep solo su file ammessi, contesto ≤ 10 righe (un numero intero),
espressione ≤ 200 caratteri; ogni altro tool rifiutato. Read e Grep girano in un thread: non
fermano le altre sessioni e le richieste.

**Il prompt** (`prompts/operation_check.md`): il modello è un verificatore; risponde
`coerente`, `contraddetto`, `non_verificabile` («nel dubbio») o `fuori_tema`; un'informazione
assente non è una contraddizione; niente conoscenze sue; per `coerente` e `contraddetto` almeno
una citazione con file, riga e testo copiato.

**Le citazioni** (`verdict/citations.py`): il codice riapre il file e cerca il testo (almeno 8
caratteri, spazi e maiuscole non contano) entro `citation_window` (3) righe da quella indicata,
anche su più righe.

**La spiegazione** del modello va al frontend così com'è, quindi si pulisce
(`agent/prompt.clean_rationale`): se contiene pezzi della chiamata allo strumento
(`</rationale>`, `<parameter …>`) si taglia lì, e le citazioni scritte dentro si recuperano (il
codice le verifica come le altre); un percorso intero di un file diventa il solo nome.

**Esecuzione** (`agent/runner.py`): 12 sessioni insieme per ciclo (MG105); un guasto si riprova 2 volte
(attesa crescente da 2 s), un output storto 1 volta; 90 s per sessione (poi errore tecnico, senza
riprovare); 480 s per tutte le sessioni di un ciclo (poi si chiude con quello che c'è).
Ragionamento `low` nei controlli, `high` nella lettura del PDF.

**Transcript:** con `save_transcripts: true` (solo esperimenti) in `runs/.../transcripts/`;
contengono cicli e manuali. Nel servizio spenti.

---

## 10. La conoscenza

### 10.1 Da dove arriva

La prepara e pubblica **knowledge-index** su S3:

```
<prefisso>/knowledge/civil/current.json     {"version": "...", "path": "v/<versione>/"}
<prefisso>/knowledge/civil/v/<versione>/    manifest.json, documents/*.md, tasks.json, machine_tags.json,
                                            process_sheets.json, dr_recommendations.json, uncertainty.json
<prefisso>/knowledge/ej200/v/<versione>/    catalog.json, uncertainty.json, testi
```

| File | Cosa c'è |
|---|---|
| `manifest.json` | un documento per voce: `key`, `file`, `lines`, `version`, `code` (più documenti possono avere lo stesso), `kind` (`SPM`, `DR_PROC`…) |
| `documents/*.md` | il testo a righe; `<!-- page N -->` segna la pagina |
| `tasks.json` | dove sta ogni task: `manual` (= `key` del documento), `line_start`, `line_end` |
| `machine_tags.json` | targhe con la funzione |
| `process_sheets.json` | schede con edizione, trattamento, famiglie di motore |
| `dr_recommendations.json` | serial, condition, procedura, riferimento, task |
| `uncertainty.json` | voci incerte con il motivo, ognuno con una frase in italiano (`checks/uncertainty.py`). **Dubbio vero** (WARNING `DATO_INCERTO`): `fidelity_check_failed`, `edition_mismatch`, `decision_missing`, `decision_blocks_inconsistent`, `no_decision_section`, `anchors_not_found`, `catalog_duplicate_differs`, `copie_diverse_per_contenuto`, `edizione_precedente_per_blocco` e ogni codice sconosciuto. **Incompleto** (`needs_review`, `blocked`, `pages_failed`, `independent_proof_missing`, `da_record_parziale`) e **doppioni con valori diversi** (`tm_duplicate_function_differs`, `sp_duplicate_differs`): solo una nota («Nota dell'indice: …»), ma da quel dato non nasce un ERRATO (scheda di altro motore o materiale diventa WARNING). Le altre particolarità: solo una nota. Se il file è incoerente `kb-check` fallisce, il servizio lo ignora |
| `catalog.json` (EJ200) | una voce per issue; il testo in `<document_id>/<content_hash>.md` |

`needs_review` è un promemoria per l'indice: il programma lo ignora.

### 10.2 Come la legge la v2 (`kb/`)

- **Porta** (`kb/port.py`): le sole domande dei controlli. Ogni adattatore passa
  `tests/test_kb_contract.py`.
- **Cartella locale** (`kb/local.py`): ogni difetto dice file e voce.
- **Pubblicata** (`kb/published.py`): all'avvio scarica la versione di `current.json`; ogni **5
  minuti** rilegge il puntatore e passa a una versione nuova **valida** senza riavvio; tiene le
  ultime 3. Se la versione nuova non si scarica (sorgente, disco pieno, cartella bloccata) resta
  quella già caricata. Conoscenza civile non valida all'avvio: il servizio **non parte** e dice il file.
  Conoscenza EJ200 non valida: si spegne solo EJ200 (503 «profilo spento»), MOS e DR partono,
  alla richiesta dopo si riprova.
- **EJ200** (`kb/ej200.py`): catalogo e testi da S3 con cache a tempo. La issue nel `code`
  (`EJ00020L-01`) si toglie, così le issue della stessa pubblicazione restano una; senza issue
  citata vale la più recente. Se il nome non c'è così com'è, si cerca con solo lettere e cifre
  (`RN 100` = `RN-100`). **La conoscenza EJ200 non si scarica mai sul PC:** il modello legge i
  testi da file, quindi le pubblicazioni usate si scrivono in `KNOWLEDGE_WORKDIR/ej200` solo
  mentre una validazione EJ200 è in corso; dopo l'ultima in corso, all'avvio (resti di un
  arresto forzato) e all'uscita si cancellano (`forget`, MG88). Le sessioni EJ200 non scrivono
  mai transcript, anche se `save_transcripts` è acceso.
- **Fotografia** (`evaluation/snapshot.py`): copia locale datata, letta con lo stesso codice.

### 10.3 Regole di ricerca

| Domanda | Regola |
|---|---|
| quale documento per un nome | il pubblicato più recente; più pubblicazioni diverse = ambiguo |
| dove cercare un task | manuali delle fonti con lo stesso repair code; se nessuna, tutte |
| task del capitolo 70 | prima l'SPM; in un documento con un tipo diverso da SPM (manuale del motore, DR) mai: lì «TASK 70-…» è un rimando (MG155). Se l'indice ha un task del capitolo 70 in un manuale del motore, si toglie e il task prima, che finiva proprio lì (tagliato a metà frase), si allunga fino alla fine di quello falso; nel testo quella riga non apre e non chiude un task |
| testo di un task SPM per il modello | il task citato e i task della sua famiglia (stesse prime quattro parti: introduzione, procedura, controlli, maneggio) nello stesso documento: si aggiungono uno alla volta i vicini, prima quello che viene prima (la procedura), poi quello dopo, finché il testo resta entro 120 righe (`SPM_FAMILY_MAX_LINES`) e l'operazione resta nel messaggio (`inline_max_lines`, 150, con gli altri testi: MG118) (MG115, MG117). `leggi --testi` mostra le righe date e quelle della famiglia intera |
| task che l'indice non ha | nel testo (`kb/task_text.py`) |
| fonte con la sola sezione | tutti i task della sezione, in ogni documento del manuale |
| codice sbagliato o documento mancante | sbagliato se non c'è da nessuna parte e ci sono i fratelli |

Con molti documenti: la ricerca dei task è un dizionario; le ricerche nel testo hanno una cache
per documento (righe 256, codici 512, testo pulito 512). Misura: sezione 20.

### 10.4 Il formato, con esempi inventati

La forma è quella vera, i valori no. `tests/test_e2e_formato_reale.py` fa girare tutto con una
conoscenza in questo formato. Bucket e puntatori: `BUCKETNAME`, `CIVIL_KNOWLEDGE_POINTER`,
`EJ200_KNOWLEDGE_POINTER`. Di `current.json` si usano solo `version` e `path`.

```json
// manifest.json
{"format": 1, "version": "AAAAMMGGThhmmssZ", "documents": [
  {"key": "SPM_M1_pb70-21-00-010_ch1", "file": "documents/SPM_M1_pb70-21-00-010_ch1.md",
   "lines": 214, "version": "ch1", "title": "SPM_M1_pb70-21-00-010_ch1", "code": "M1", "kind": "SPM"}]}

// tasks.json: manual = key del documento; line_end ≤ lines
[{"manual": "SPM_M1_pb70-21-00-010_ch1", "task": "70-21-00-110-030", "line_start": 14, "line_end": 45}]

// machine_tags.json: funzioni separate da "; "
[{"tag": "A 0100", "function": "RIPORTO HVOF; RIPORTO PLASMA", "needs_review": true}]

// process_sheets.json: engine_families vuoto = applicabilità non verificata
[{"code": "CPEC 100-BR", "edition": "51", "treatment": "ATTACCO LOCALE A TAMPONE", "engine_families": []}]

// dr_recommendations.json: manual null = task nei manuali citati dal ciclo
[{"serial_number": "AAAA0BBB", "conditions": [1], "procedure": "Repair", "reference": "R-0001", "manual": null, "tasks": ["72-56-30-220-100"]}]

// catalog.json (EJ200)
[{"code": "EJ00020L-01", "kind": "RDR", "issue": "01", "document_id": "EJ00020L-01-1a2b3c4d",
  "content_hash": "1a2b3c4d5e6f7080", "title": "EJ00020L-01", "published": true, "partial": false, "references": ["EJ00020"]}]
```

---

## 11. Le macchine attive

Da **Redshift**, come la v1 (tabella della v1, prima colonna la targa, filtro
`work_center_usage_cd = 'TO'`). Su Redshift non si crea niente. La v1 fa una query per targa
(con una cache); la v2 legge tutto l'elenco una volta e lo rilegge ogni 15 minuti.

**La tabella nella v1** (`find_in_v1`, MG108): è quella del primo `FROM` dopo il `SELECT`, nella
stringa Python che contiene `work_center_usage_cd`. Le stringhe si leggono con `ast`: una query
spezzata in più pezzi (uno dopo l'altro, con `+` o con `\` a capo) è una sola stringa; nomi tra
virgolette, `JOIN`, sottoquery e maiuscole vanno bene. Le righe `from ... import`, i messaggi e i
commenti non contano (non hanno `SELECT`).

**Redshift che non risponde:** la v1 salta il controllo senza dirlo (la cella della targa
resta com'è); la v2 dà WARNING «Elenco delle macchine attive non raggiungibile (Redshift):
riprovare più tardi.» e la causa va nel log (`Macchine attive non lette dopo N s: …`).

| `MACHINES_SOURCE` | Come | Dove |
|---|---|---|
| `diretta` | `redshift_connector` con il secret della v1, `REDSHIFT_DATABASE`, `MACHINES_QUERY` (o `REDSHIFT_TABLE`: la tabella, con la query della v1), 20 s per collegarsi; con `REDSHIFT_HOST` (e `REDSHIFT_PORT`) l'host al posto di quello del secret, con le stesse credenziali; `REDSHIFT_SSL=no` senza SSL, per un host che risponde «Server refuses SSL» (DBeaver sul PC; in QA l'host del secret) | **servizio**; sul PC con l'host di DBeaver (MG60) |
| `data_api` | Redshift Data API | alternativa |
| `file` | `MACHINES_FILE`: lista di targhe o `{"active": [...]}` | **PC**: il file lo scrive `macchine` con l'host di DBeaver (MG60) |
| `nessuna` | ogni targa N/A `CONTROLLO_SPENTO` | solo se manca il file |

Nel servizio l'elenco si legge alla prima targa da controllare e si rilegge ogni 15 minuti
(`MACHINES_TTL_S`): la validazione che lo legge aspetta, e con lei quelle che chiedono una targa
nello stesso momento. Dopo un errore si riprova solo dopo 60 secondi; intanto ogni targa esce
subito WARNING (senza la pausa ogni operazione riaspetterebbe i 20 s del collegamento). Nel log:
all'avvio `Macchine attive da: …` (Redshift diretto con l'host del secret o dato a parte, con o senza SSL, Data
API, file o nessuna; mai host, utente né nomi dei secret); poi `Macchine attive: N lette in X s` (con `(rilette: erano scadute)` alla rilettura) oppure
`Macchine attive non lette dopo X s: motivo`; per ogni validazione `Validazione <run> (<profilo>)
finita in X s`.

---

## 12. Impostazioni e profili

### 12.1 `config/settings.yaml`

Sul PC le impostazioni vere sono in `data/settings.yaml` (con l'id del modello). Nell'immagine
c'è solo `config/settings.yaml` (con `model: haiku` segnaposto e i transcript spenti): modello e
regioni arrivano dal secret di ambiente (`CV_BEDROCK_MODEL_ID`, `CV_BEDROCK_REGION`,
`CV_TRANSCRIBE_MODEL_ID`, 13.6), che vincono sul file. Si validano al caricamento: un errore dice
file e campo.
Le chiavi delle prove finite (le regole ora sempre accese o scartate, elenco `RETIRED_AGENT_KEYS`
in `config.py`) si ignorano con un avviso nel log: un file vecchio si carica ancora.

| Voce | Base | Cosa fa |
|---|---|---|
| `agent.model` | `haiku` | id del modello o del profilo Bedrock (`haiku` è un segnaposto: l'id vero sta in `data/settings.yaml`; il vecchio nome `direct_model`, se c'è, vale come `model`) |
| `agent.effort` / `extraction_effort` | `low` / `high` | ragionamento nei controlli / nella lettura |
| `agent.aws_region` | vuoto | regione Bedrock (vuoto = dell'ambiente) |
| `agent.transcribe_model`, `transcribe_concurrency` | vuoto, 4 | trascrizione di foto e scansioni |
| `agent.max_turns` / `inline_max_turns` / `extraction_max_turns` | 10 / 3 / 3 | passi massimi |
| `agent.concurrency` | 12 | sessioni insieme per ciclo (MG105: con 6 il ciclo durava circa il 20% in più) |
| `agent.retries`, `retry_backoff_s`, `invalid_output_retries` | 2, 2.0, 1 | nuovi tentativi |
| `agent.session_timeout_s` / `extraction_timeout_s` / `validation_timeout_s` | 90 / 300 / 480 | tempi massimi |
| `agent.read_limit`, `read_window`, `read_before`, `grep_max_context` | 40, 30, 15, 10 | GRASP |
| `agent.inline_max_lines`, `citation_window` | 150, 3 | testo in linea, tolleranza delle citazioni |
| `agent.confirm_contradiction` | 2 | conferme per ogni ERRATO del modello |
| `agent.language_batch_size` | 8 | confronti tra le lingue di più operazioni in una sessione |
| `agent.compare_without_task` | `true` | operazione con il task citato che non c'è: si confronta lo stesso con il testo delle fonti o della procedura della D.R. (MG125, MG141) |
| `agent.italian_only` | `false` | solo la parte italiana delle descrizioni: la misura per EJ200 (MG93) |
| `agent.direct_input_price`, `direct_output_price` | 0,10 e 0,50 | $ per milione di token |
| `agent.final_rules` | `[fonte_assente_una_volta, parola_limite_contro_citazione, limite_contro_citazione]` | regole finali (5.7) |
| `agent.save_transcripts` | `false` | testo delle sessioni su disco |
| `paths.*` | `config/profiles`, `prompts`, `data/knowledge`, `runs` | cartelle; `paths.machines_file` le macchine |
| `module_check.*` | acceso, `[EJ200]` / `[GENX, LEAP]`, tre espressioni DR | «Modulo sbagliato» |

### 12.2 I profili (`config/profiles/`)

| | `mos` | `dr` | `ej200` |
|---|---|---|---|
| controlli | source, task_code, machine_tag, process_sheet, operation_description | gli stessi + `dr_recommendation` bloccante | come MOS |
| serial e condition | no | sì, facoltativi | no |
| riferimenti | task | task | documenti interi, RDR, EF, RN |
| schede | controllate, esclusi `SWJ`, `SSS`, `SPS` | come MOS | N/A |
| limiti del file | PDF, 100 caratteri | come MOS | 20 MB, 60 pagine, `EJ200` |
| lettura | parser, poi modello | come MOS | come MOS, prompt EJ200 |

---

## 13. Il servizio (API)

### 13.1 Avvio

Come la v1: `app_backend.py`, accanto al Dockerfile e a `requirements.txt`, ha le rotte e
l'avvio, con la stessa forma degli altri backend chatbot: accesso, logger e metriche CloudWatch
di `chatbot_ai_sdk` (`get_logger`, `CloudWatchWrapper`), sessioni e feedback con
`api_utils/ec2_to_s3.py`. In `src/cycle_validation/api_utils/` ci sono i file degli altri servizi:
`utils.py` (le funzioni di supporto delle rotte) e `ec2_to_s3.py` (il client S3, con 5 s per
collegarsi, 20 s per leggere e 3 tentativi; sessioni e feedback su S3).
Le altre parti stanno in `src/cycle_validation/api/`: `models.py` richieste e risposte,
`production.py` il montaggio, `settings.py`, `services.py`, `auth.py`, `runner.py`,
`secret_loader.py`, `secret_check.py` (il controllo del secret di QA). Il log di tutto il servizio, backend e moduli della pipeline, è quello
dell'SDK (`get_logger(__name__)`): ogni riga con l'utente (`[sso: ...]`), al livello di
`LOG_LEVEL` (INFO se manca). In locale
`uv run uvicorn app_backend:app --port 8000` (porta 8003 al posto della v1); nell'immagine
`gunicorn app_backend:app`. Gunicorn e uvicorn leggono `app` all'avvio del container: l'app si
costruisce allora (secret, configurazione, servizi) e la conoscenza si scarica prima della
prima richiesta. Importare il file nei test, invece, non costruisce niente. Il servizio si monta
dalle variabili
d'ambiente (13.6): le controlla tutte prima e le elenca insieme se qualcosa manca, senza valori
dei secret. Con `CV_ENV_SECRET` (il secret «di ambiente» della v1) le chiavi del secret
diventano variabili, senza sovrascrivere quelle già impostate. Un valore vuoto (`null`) o un
oggetto non diventa una variabile: la chiave conta come mancante e l'avvio lo dice; numeri e
sì/no diventano testo (`6`, `True`).

All'avvio il log dice `✅ Knowledge loaded in N s` (il tempo di scaricare la conoscenza: in
QA il servizio risponde ai controlli di salute solo dopo). Con tutti i posti occupati
(`API_MAX_WORKERS`) una validazione aspetta il suo turno; da 1 s in su il log lo dice
(`⏳ Validation waited N s for a free slot`). Le risposte da 1000 byte in su escono compresse
(gzip) se il browser lo accetta: i risultati con tutti i controlli viaggiano più veloci.

**Log del caricamento** (`api/runner.py` e `pipeline.py`, parametro `progress`): ogni
validazione scrive una riga per passo, tutte con `Ciclo <impronta>:` (le prime 8 cifre dello
sha256 del file, non il nome, che può avere codici veri), così si segue un caricamento anche con
altri in corso:

| Riga | Cosa dice |
|---|---|
| `0/4 caricamento ricevuto` | profilo, peso, quante altre validazioni sono in corso |
| `1/4 lettura del file` → `1/4 letto` | pagine, caratteri, pagine trascritte dal modello, tipo di modulo giusto, secondi |
| `2/4 estrazione delle operazioni` → `2/4 estratte N operazioni` | per un DR anche serial sì/no e quante condition |
| `integrità` | quanti valori estratti non si ritrovano nel PDF (solo se ce ne sono) |
| `3/4 controlli` → `3/4 controlli finiti` | i controlli; poi gli esiti contati (o `bloccato dal controllo ...`) |
| `guasti tecnici` | quanti, di che stadio, su quali operazioni (solo se ce ne sono) |
| `4/4 fine` | run, stato, esiti, dove sono gli ERRATO (controllo e numero di operazione), sessioni del modello, costo, secondi; oppure `risultato riusato` (MG58) |
| `FALLITA dopo N s` (WARNING) | il motivo: per gli errori previsti il messaggio che vede l'utente (con l'impronta al posto del nome), per gli altri solo il tipo; la riga prima dice a che passo si è fermata |

Solo conteggi, esiti, controlli e numeri di operazione: mai testo del ciclo o dei manuali,
quindi vanno bene anche per EJ200. La CLI non scrive queste righe.

### 13.2 Le rotte

Le rotte sono quelle che il frontend usa, le stesse della v1: due router in `app_backend.py`,
`civil` sotto `/cycle_validation` e `military` sotto `/cycle_validation/ej200`. I dati stanno in
cartelle S3 separate (`CycleValidationMemory/` e `CycleValidationMemory/EJ200/`).

| Civile, sotto `/cycle_validation` | Cosa fa |
|---|---|
| `GET /flow/start` | la prima domanda: `{"message": "Devi validare un ciclo DR …?"}` |
| `POST /conversation` | `answer` sì/no, oppure `dr_serial_number` e `dr_condition` (anche vuoti o `-`): `{"is_dr", "next_message"}` |
| `POST /upload` | `file`, `is_dr` (`true`/`false`, sì/no, 1/0), `dr_serial_number` e `dr_condition` facoltativi (solo DR) |
| `POST /sessions`, `GET /sessions/{username}`, `GET /sessions/{username}/{session_id}`, `DELETE /sessions/{session_id}` | chat salvate su S3 (`ChatSessions/<sso>/`, più la copia in `ChatSessionsComplete/` che non si cancella) |
| `POST /feedback` | pollice su/giù: i campi della v1, `up` diventa `positive`; un oggetto S3 per voto in `Feedback/<sso>/` |
| `GET /health` | `{"status":"ok","code":200}`, senza login |

| EJ200, sotto `/cycle_validation/ej200` | Cosa fa |
|---|---|
| `GET /flow/start` | `{"message": "Ok. Carica il ciclo EJ200."}` |
| `POST /upload` | solo `file` |
| `POST /sessions`, `GET /sessions`, `GET /sessions/{session_id}`, `DELETE /sessions/{session_id}` | chat senza `username`; `track` e `owner` li mette il server |
| `POST /feedback` | `sessionId` e `vote` (`up`/`down`) obbligatori |

In più `POST /validation` sotto tutti e due i prefissi: la rotta unica del collega, per un
frontend futuro (`civil_type` `mos`/`dr` per il civile, solo `file` per il militare; ogni errore
è un codice HTTP, la risposta ha sempre `job_id` e `finished_at`). Il frontend di oggi non la usa.

Ovunque `?session_id=` è facoltativo e `{username}` (o `?username=`) resta per il frontend ma non
sceglie niente: il proprietario è sempre l'SSO del token.

Risposte delle chat: elenco `{"sessions": [...]}` (in ordine di `updatedAt`, o `updated_at` delle
chat vecchie), apertura `{"session": {...}}`. Civile: salvataggio `{"status": "success",
"session_id": ...}`, cancellazione `{"status": "success"}`; EJ200: `{"ok": true, "id": ...}` e
`{"ok": true}`. Feedback: `{"ok": true}`. Il frontend salva la chat appena nasce e dopo ogni
messaggio, senza aspettare la risposta; se il salvataggio o l'elenco falliscono non mostra
errori (solo la console del browser).

### 13.3 La risposta

Ogni rotta dichiara il modello della risposta (`response_model`, in `api/models.py`):
FastAPI controlla quello che esce, un campo non dichiarato è un errore. Successo: `{"state":
"succeeded", "result": {"file_name", "payload", "error": null}, "error": null, "error_info":
null}`; EJ200 e `/validation` aggiungono `job_id` e `finished_at`.

Su `POST /upload` civile, come la v1, un errore della validazione che non è nella tabella sotto
dà 200 con `{"state": "failed", "error": ..., "error_info": {"type", "message"}}`: per un errore
imprevisto solo il tipo, mai il messaggio. EJ200 e `/validation` danno sempre un codice HTTP.

Gli errori sono nella forma della v1, `{"ok": false, "error": {"code": ..., "message": ...}}`
(anche per una richiesta sbagliata, 422 con il primo problema, e per una rotta che non c'è, 404
o 405); 401 e 403 sono quelli della libreria:

| Codice | Quando |
|---|---|
| 400 | file vuoto |
| 401 | token mancante o non valido |
| 403 | utente non abilitato (`cv`/`cv_ej200`; sotto `/ej200` solo `cv_ej200`) o origine non ammessa |
| 404 | chat non trovata |
| 413 | file oltre `API_MAX_UPLOAD_MB` |
| 415 | file non PDF né immagine, o immagine senza trascrittore |
| 422 | richiesta non valida: `is_dr`, `civil_type`, risposta sì/no, selettori DR, «Modulo sbagliato», estrazione senza operazioni, body |
| 500 | errore imprevisto: solo «Errore interno.» |
| 501 | cicli militari spenti (`EJ200_VALIDATION_ENABLED=false`) |
| 503 | conoscenza, S3, permessi o login non raggiungibili |

Il 500 lo produce il middleware `_hide_unexpected_errors` (il più interno, quindi con CORS):
nel log solo il tipo dell'errore, mai il messaggio (può avere testo del ciclo). Al massimo 6 validazioni insieme
(`API_MAX_WORKERS`), file fino a 50 MB (`API_MAX_UPLOAD_MB`, almeno 1). Le rotte di sessioni e
feedback girano in un thread; le metriche CloudWatch partono in un thread senza essere
aspettate; i thread per il modello e i documenti sono `16 × API_MAX_WORKERS + 8`.

**Risultato già calcolato:** stesso file, profilo, serial e condition, conoscenza, modello,
prompt e versione → stessi esiti subito e 0 $ (log `Risultato riusato (MG58)`). In memoria,
200 risultati per 6 ore, persi al riavvio; mai i risultati con un errore tecnico. Solo nel
servizio.

### 13.4 Il payload per il frontend (`report/legacy_payload.py`)

In alto: `cycleCode`, `cycleDescription`, `engineModel`, `operationType`, `repairCode`,
`cycle_errors_count`, `cycle_errors_count_perc`, `cycle_status`, `_pipeline_errors`, `profile`.
Quando il DR ferma il ciclo (`DR_NON_APPLICABILE`, `DR_NESSUNA_CORRISPONDENZA`), `_pipeline_errors`
ha anche un testo «Validazione fermata dal DR: le operazioni non si controllano.» con il motivo: il
frontend lo mostra nel riquadro «Pipeline issues», come nella v1. Il riquadro serve: senza, la
testata direbbe «Validation Passed» anche se le operazioni non sono controllate.
`cycle_errors_count` e `cycle_errors_count_perc` non contano il DR `Reject` o `Accept as is`
(6.6).

`_pipeline_errors` ha solo testi, perché il riquadro di un oggetto mostra solo `message` e al
massimo 3 righe (MG139). Un guasto tecnico di un'operazione diventa «Operazione 030: il modello
non ha risposto in tempo. Rifare la validazione o guardare a mano.» (anche «ha finito i passi»,
«la risposta del modello non si legge»); con più guasti che righe libere una sola riga
«Controllo non finito su N operazioni (op. …)» con la causa (se le cause sono diverse, «guasti
tecnici diversi»). La riga del DR fermo va per prima, così si vede sempre. Nel report e nei log
restano `stage`, `target`, `message`.

- `sources`: `repairCode`, `manual`, `task`, `section`, `sourceFeedback`. In `manual` (colonna
  Reference) la sigla del tipo davanti al codice, «RDR · …», «SPM · …» (MG185: il frontend
  scrive sempre «Manual» nella colonna Type e non si può cambiare): il `kind` dei documenti della
  conoscenza con quel nome, se è uno solo (viene dall'ingestion, cioè dalle cartelle di S3);
  se la conoscenza non ha il documento, la sigla RDR, RN o EF scritta nella stampa davanti al
  codice; se no il codice com'è. La riga del DR resta senza sigla (dice già «DR Case»). Le
  sigle stanno anche nel report (`meta.source_kinds`). L'esito DR va nella
  riga della fonte che cita il DR (con `DRCase`, `serialNumber`), altrimenti in una riga in cima
  con `DRCase` = la recommendation trovata o, senza, il primo numero «D.R. CASE #» citato dalle
  operazioni (prima «DR», MG166); due avvisi sulla stessa riga: prima il più grave, poi l'altro,
  con ` | `. Se il serial non l'ha scritto l'utente, il testo DR finisce con «Serial … preso
  dalla stampa (S/N).» o «Serial … preso dal DR citato (un solo pezzo).» (MG166:
  `RunMeta.selectors["serial_source"]` = `frontend`, `stampa` o `numero del DR`).
- `operations`: `operationNumber`, `repairCode`, `operationDescription`, `targaCResp`,
  `taskCodeCited` (EJ200: i codici trovati come li scrive il documento, MG187; quelli non trovati, scritti attaccati, con i trattini dei codici trovati nello stesso ciclo che hanno la stessa forma, cioè cifre e lettere negli stessi posti; con nessuna forma o più forme diverse restano come nella stampa, MG188), `scheda` (`tabNumber`, `task` = SP.ORIG., `class` = la lettera dopo lo SP.ORIG., come «A», o vuoto) e i feedback
  `operationFeedback`, `targaCRespFeedback`, `taskCodeFeedback`, `schedaFeedback`. Lo stesso
  Warning di almeno 60 caratteri nella stessa colonna (macchine non raggiungibili, manuale non
  caricato) si scrive intero la prima volta; nelle righe dopo «Warning: [tipo] Come l'operazione
  010.» (MG167).
- `operationDescription`: la descrizione con ` / ` tra italiano e inglese, fino a circa 150
  caratteri (`short_description`, `DESCRIPTION_MAX`): si ferma a una fine di frase o al cambio
  di lingua dopo metà, altrimenti a fine parola, e finisce con ` …`. I controlli e il report
  leggono sempre il testo intero.

| Esito | Testo | Bollino |
|---|---|---|
| CORRETTO | `No errors found.`, poi «Trovato in <documento>, pag. N.» se le prove hanno la pagina (al massimo due documenti, poi «e altri»: MG163), poi `Da guardare a mano: …` se c'è (MG101, MG102) | OK verde |
| ERRATO | `Error found: <messaggio>` | Error rosso |
| WARNING | `Warning: [da guardare] <messaggio>` o `Warning: [non controllabile] <messaggio>` | Warning giallo |
| N/A per campo assente, blocco DR o scheda EJ200 (MG164) | `N/A` | grigio |
| altro N/A | `N/A - <messaggio>` | Info azzurro |

**Il messaggio** (`report/messages.py`) è corto, in italiano, e ha al massimo tre parti:

1. un **titolo** che dice cosa è successo, uno per motivo (`HEADLINES`: «Il manuale dice
   altro.», «Manca la scheda di processo.», «Il manuale non basta per decidere: controllare a
   mano.»…);
2. **il perché**, in **una frase sola**, mai tagliata a metà con «…» (`fit`): il frontend
   mette lo stesso testo nella cella e nella finestra che si apre passando sopra, e tutto
   insieme riempiva lo schermo. La frase sta in 120 caratteri (`DETAIL_MAX`); se è più lunga si
   ferma all'ultima virgola e finisce con il punto. Il suggerimento «Forse intendevi …?» di
   MG91 resta sempre. Dal codice
   è il suo testo, senza attacchi ripetuti («Controllo non eseguito:», «Scheda mancante:»). Dal
   modello è la prima frase che dice cosa ha trovato: quelle su come ha lavorato («Ho
   confrontato…») si saltano;
3. per gli ERRATO con la frase del manuale, **la prova**: `Manuale <documento>, riga N: «…»`,
   con la frase fino a 80 caratteri (`QUOTE_MAX`).

**Testo intero** (MG179): con `CV_TESTO_CELLE=intero` (nel secret, o nell'`env` di «CV v2» in
locale) non si accorcia niente: il perché è tutto il testo (dal modello tutte le frasi su cosa
ha trovato, senza quelle su come ha lavorato) e la frase del manuale è intera. Serve quando il
frontend mostra nella cella solo le prime righe e il testo intero nella finestra che si apre
passando sopra (serve una modifica del frontend, oggi non prevista). Senza la variabile tutto
resta come sopra.

Il WARNING del fuori tema prudente (MG45: il modello dice «fuori tema» ma la descrizione ha un
divieto o un limite) ha un titolo suo (MG99): «Il manuale non tratta questa operazione, ma la
descrizione ha un divieto o un limite: da guardare.», con il tipo `[da guardare]` invece di
`[non controllabile]` (solo nel testo per il frontend; motivo ed esito non cambiano).

Una fonte EJ200 che non c'è ma differisce di **un carattere** (cambiato, tolto o aggiunto,
senza contare spazi e trattini) da un codice del catalogo (MG91) resta WARNING `FONTE_ASSENTE`,
ma la spiegazione aggiunge «Forse intendevi <codice>? Differisce di un carattere: da
controllare.» (al massimo 3 codici) e il tipo è `[da guardare]`: è probabilmente un codice
scritto male. Si cerca solo quando la fonte manca (`Ej200Catalog.similar`), quindi niente tempo
in più sugli altri cicli. I civili non cambiano.

Le parti sono separate da uno spazio (`LINE_BREAK`): il frontend mostra l'a capo come uno
spazio e nel CSV lo mette su più righe. Se le celle del frontend mostreranno l'a capo,
`LINE_BREAK` torna `"\n"`. Errori tecnici, controlli spenti e passi finiti hanno solo il titolo. Il testo intero resta in
`report.json` e `report.md`.

Intestazione (frontend): «Validation Failed» se `state: failed` (il backend oggi risponde con un codice di errore); «Completed with Errors» se
`cycle_errors_count` è più di 0 o c'è `_pipeline_errors`; altrimenti «Validation Passed», anche con dei Warning.

### 13.5 Chi è l'utente (`api/auth.py`)

Tutto lo fa la libreria `chatbot_ai_sdk` 0.4.0rc2 `[auth]`, come gli altri backend. In
`create_app` tre middleware, in quest'ordine:

1. `ServiceAccessMiddleware`: permessi da `permissions.json` su S3 (403, riletto ogni 10
   minuti; 503 se non si legge). Entra chi ha `cv` o `cv_ej200`; sotto `/cycle_validation/ej200`
   (`path_service_keys`) solo chi ha `cv_ej200`. `all` entra ovunque. Il controllo è per
   prefisso: ogni rotta sotto `/ej200`, anche aggiunta domani, è protetta senza codice in più;
2. `AuthMiddleware`: token dal cookie (401), `/health` pubblica, `Origin` = `FRONTEND_URL`;
3. `CORSMiddleware`: il frontend.

L'ultimo aggiunto è il più esterno: una richiesta passa da CORS, token, permessi, poi dal
middleware delle metriche e degli errori e arriva alla rotta. Le rotte leggono l'utente con la
dipendenza `current_user` della libreria: l'SSO (9 cifre, controllato dalla libreria) va nel
percorso S3 di sessioni e feedback. `create_app` accetta un validatore del token e una sorgente
dei permessi diversi: i test usano quelli finti di `tests/api_support.py` con i middleware veri.

### 13.6 Le variabili d'ambiente

In servizio arrivano tutte dal secret di ambiente della v1 (`CV_ENV_SECRET`, l'unica riga `ENV`
del Dockerfile scritto da `qa`). Le chiavi da aggiungere al secret le scrive `qa` in
`data/cv-env-secret.json` (16).

| Variabile | Obbligatoria | Cosa fa |
|---|---|---|
| `BUCKETNAME`, `REGION_NAME`, `FRONTEND_URL` | sì | bucket, regione, frontend |
| `CV_ENV_SECRET` | no | il secret «di ambiente» della v1 |
| `LOG_LEVEL` | no | il livello del log: DEBUG, INFO (se manca), WARNING, ERROR |
| `CV_TESTO_CELLE` | no | `intero`: i testi delle celle non si accorciano (MG179, sezione 12); solo con il frontend che taglia la cella da solo |
| `MACHINES_SOURCE` | no (dedotta) | `diretta`, `data_api`, `file`, `nessuna` (sezione 11) |
| `MACHINES_QUERY` | **sì** | prima colonna = targa |
| `REDSHIFT_DATABASE` | con `diretta`, `data_api` | il database |
| `REDSHIFT_SECRET_NAME` / `SECRET_NAME` | no | il secret di Redshift (come la v1) |
| `REDSHIFT_HOST`, `REDSHIFT_PORT` | no | con `diretta`: host e porta al posto di quelli del secret (sul PC quelli di DBeaver, che si raggiungono) |
| `REDSHIFT_TABLE` | no | senza `MACHINES_QUERY`: la tabella delle macchine, con la query della v1 (sul PC in `data/pc.env`) |
| `REDSHIFT_SSL` | no (`si`) | `no`: connessione senza SSL, quando l'host risponde «Server refuses SSL» (DBeaver sul PC; in QA anche l'host del secret); il log dell'avvio lo dice |
| `REDSHIFT_WORKGROUP`, `REDSHIFT_CLUSTER_ID`, `REDSHIFT_DB_USER`, `REDSHIFT_SECRET_ARN` | con `data_api` | dove e come |
| `MACHINES_FILE`, `MACHINES_TTL_S` | con `file` / no | file delle macchine; rilettura (900 s) |
| `CIVIL_KNOWLEDGE_POINTER`, `EJ200_KNOWLEDGE_POINTER` | no | i `current.json` (EJ200 vuoto = `EJ200_CATALOG_KEY`) |
| `EJ200_VALIDATION_ENABLED` | no (acceso) | `false` spegne EJ200; in azienda non si mette: EJ200 sempre acceso |
| `KNOWLEDGE_WORKDIR`, `CYCLE_VALIDATION_CONFIG` | no | dove scaricare la conoscenza; file delle impostazioni (`config/settings.yaml`) |
| `CV_BEDROCK_MODEL_ID`, `CV_BEDROCK_REGION`, `CV_TRANSCRIBE_MODEL_ID` | no | modello, regione di Bedrock e modello che trascrive al posto di quelli del file delle impostazioni; vuota = quello del file |
| `ENABLE_CLOUDWATCH_METRICS` | no | `true` per pubblicare su CloudWatch (`Chatbot/CV`) il costo di ogni validazione e numero e durata delle richieste, come gli altri backend; se manca, spento |
| `API_MAX_WORKERS`, `API_MAX_UPLOAD_MB` | no | 6, 50 |
| `AUTH_*` | sì | le legge la libreria di accesso (13.5), dal secret della v1 |

**Il secret di QA, chiave per chiave** (lo controlla `controlla-qa`, 14.3, mai i valori):

- servono: `BUCKETNAME`, `REGION_NAME`, `FRONTEND_URL` (quella di QA, non `localhost`), i sette
  `AUTH_*` (`AUTH_INTROSPECT_URL`, `AUTH_CLIENT_ID`, `AUTH_CLIENT_SECRET`,
  `AUTH_EXPECTED_CLIENT_ID`, `AUTH_SSO_CLAIM`, `AUTH_PERMISSIONS_BUCKET`, `AUTH_PERMISSIONS_KEY`),
  `CIVIL_KNOWLEDGE_POINTER` e `EJ200_KNOWLEDGE_POINTER` (finiscono con `current.json`),
  `MACHINES_SOURCE=diretta`, `REDSHIFT_DATABASE`, `CV_BEDROCK_MODEL_ID`, `CV_BEDROCK_REGION`;
- una delle due: `SECRET_NAME` o `REDSHIFT_SECRET_NAME`; `MACHINES_QUERY` o `REDSHIFT_TABLE`;
- da non mettere (valgono solo sul PC): `MACHINES_FILE`, `AWS_PROFILE` e le chiavi `AWS_*`,
  `REDSHIFT_HOST`, `REDSHIFT_PORT`, `CYCLE_VALIDATION_CONFIG` verso `data/`;
- facoltative: `REDSHIFT_SSL=no` (se il log dice `Server refuses SSL`), `ENABLE_CLOUDWATCH_METRICS=true` (metriche; serve il permesso `cloudwatch:PutMetricData` del ruolo del task), `CV_TRANSCRIBE_MODEL_ID`,
  `API_MAX_WORKERS`, `LOG_LEVEL`.

Il secret di Redshift (`SECRET_NAME`) deve avere `host`, `username`, `password` (e `port`, se
non è 5439). Dal PC non si vede il ruolo del task ECS: deve poter leggere i due secret, leggere
la conoscenza e permissions.json su S3, leggere e scrivere chat e feedback, chiamare Bedrock
nella regione `CV_BEDROCK_REGION` e raggiungere Redshift. Se manca qualcosa lo dicono i primi
log di QA.

`ENVIRONMENT`, `INPUT_TOKENS_COST` e `OUTPUT_TOKENS_COST` del secret della v1 non si leggono: il
costo del modello viene dai prezzi di `settings.yaml`. Neanche `MODEL_ID` e `BEDROCK_MODEL_ID`:
sono della v1 (il suo modello e quello degli embedding); per questo le chiavi del modello della
v2 cominciano con `CV_`. Il secret ha già `MACHINES_SOURCE=diretta` e `REDSHIFT_DATABASE`: chi
avvia la v2 con un'altra sorgente le deve coprire (13.7). Un valore sbagliato (numero, tabella)
ferma l'avvio con l'elenco di tutti i problemi.

Con `diretta` servono il secret di Redshift, la rete verso il cluster e `redshift_connector`
(extra `redshift`); con `data_api` i permessi `redshift-data:ExecuteStatement`,
`DescribeStatement`, `GetStatementResult`.

### 13.7 In locale, con login e frontend

Da Run and Debug di VS Code, voce composta **«CV v2»** (`login`, `app_frontend` e la v2 sulla
porta **8003** al posto della v1), senza il task «Centralizer prerequisites». La libreria
d'accesso è in `vendor/` della v2 (la copia `qa`): `uv pip install "chatbot_ai_sdk[auth] @
file:///<cartella della v2>/vendor/<file .whl>"` (la 0.4.0rc2; la 0.3.0 non basta). Niente
viene più dalla cartella della v1.

```json
{
  "name": "CV v2 (porta 8003)", "type": "debugpy", "request": "launch", "module": "uvicorn",
  "args": ["app_backend:app", "--port", "8003"],
  "cwd": "${workspaceFolder}/<repository aziendale>/app_cycle_validation_v2",
  "python": "${workspaceFolder}/<repository aziendale>/app_cycle_validation_v2/.venv/Scripts/python.exe",
  "env": {
    "AWS_PROFILE": "<come la v1>", "CV_ENV_SECRET": "<come in load_secrets della v1>",
    "FRONTEND_URL": "http://localhost:3000", "CYCLE_VALIDATION_CONFIG": "data/settings.yaml",
    "MACHINES_SOURCE": "file", "MACHINES_FILE": "data/macchine_attive.json", "REDSHIFT_DATABASE": ""
  }
}
```

Le variabili del `env` vincono sul secret; il resto (puntatori, modello `CV_*`) arriva dal
secret. `"REDSHIFT_DATABASE": ""` copre quella del secret: senza, l'avvio si ferma con
`MACHINES_SOURCE=file ma c'è anche REDSHIFT_DATABASE`. Per leggere Redshift dal PC invece del
file: `"MACHINES_SOURCE": "diretta"`, `REDSHIFT_HOST`, `REDSHIFT_PORT` e `REDSHIFT_DATABASE` di
DBeaver, `"REDSHIFT_SSL": "no"`, niente `MACHINES_FILE`, e `redshift_connector` nell'ambiente
(`uv pip install redshift_connector==2.2.0`); utente e password dal secret di Redshift (`SECRET_NAME`). Alla
prima validazione il log dice `Macchine attive: N lette` oppure `non lette`.

Perché: un altro `CV_ENV_SECRET` → `ResourceNotFoundException`; senza `FRONTEND_URL` locale
ogni POST è 403 `Origine non ammessa.`; l'host del secret di Redshift dal PC non si raggiunge:
le macchine attive si leggono dal file scritto da `macchine` con l'host di DBeaver (senza il
file, targhe N/A); EJ200 acceso solo con MG88 (testi su disco solo durante la validazione,
sezione 10.2), con `false` l'upload EJ200 è 501. `http://127.0.0.1:8003/` risponde 401
`Login richiesto.`: la prova passa da `http://localhost:3000`.

Senza login: `uv run uvicorn app_backend:app --port 8000` (o `docker build -t
cycle-validation .` e `docker run -p 8000:8000 --env-file .env cycle-validation`), poi
`/cycle_validation/health`.

---

## 14. I comandi (CLI)

`uv run cycle-validation <comando>` dalla cartella della v2; `--help` mostra le opzioni. Il codice
è in `src/cycle_validation/cli/`, un file per gruppo: `validate.py` (`run`, `kb-check`),
`prints.py` (`leggi`, `confronta`, `manuali`), `trials.py` (`eval …`), `company.py` (`qa`,
`macchine`), `service.py` (`controlla-qa`, `carico`), `ej200.py` (`prova-ej200`, `ej200-manuali`, `ej200-scegli`, `ej200-aggiungi`), `common.py` (le parti comuni).

### 14.1 Validare e guardare le stampe

| Comando | Cosa fa | $ |
|---|---|:-:|
| `run <pdf>` | valida un ciclo e scrive i tre file in `runs/ultimo` (`--profile`, `--cycle-json`, `--knowledge`, `--machines`, `--config`, `--serial-number`, `--condition`) | sì |
| `leggi <pdf>…` | legge con il parser: riparazione, fonti, task (`--pagina N`, `--struttura N`, `--lingue`, `--fonti`, `--cerca`, `--breve`). Con `--testi <conoscenza>`: per ogni operazione le righe di quali documenti riceve il modello, le righe della famiglia SPM intera e se il testo sta nel messaggio, senza codici. Con `--testi <conoscenza> --analisi <file .md>`: scrive in quel file (in `runs/`, ha i codici veri) il foglio per controllare il ciclo a mano: per ogni operazione descrizione, targa e scheda (con «nella conoscenza: sì/no»), task trovati e non trovati, cosa fa la v2, e i testi dei manuali da aprire con il link alla riga (Ctrl+clic in VS Code); a schermo solo dove sta il file | no |
| `confronta <giusta> <con errori>` | in quali operazioni e campi due stampe sono diverse; codici mascherati | no |
| `kb-check <cartella>` | carica una conoscenza, stampa i conteggi, fallisce se un file non va | no |
| `manuali <percorsi>…` | i manuali che servono ai cicli; con `--conoscenza` quali mancano (del tutto o con task mancanti). In classifica (MG61): prima quelli degli errori noti (`--errori`), poi quelli che mancano, per numero di operazioni che li chiedono, poi di cicli. A schermo M1, M2…, i codici solo nel file `--out` | no |

### 14.2 Prove sui cicli veri (sezione 15.2)

| Comando | Cosa fa | $ |
|---|---|:-:|
| `eval scegli <cartelle>` | sceglie i cicli: i noti, poi i veri civili con almeno l'80% di operazioni confrontabili (`--copertura`, `--quanti`, `--out`); dice MOS o DR | no |
| `eval muta` | copie cieche (`--lista`, `--knowledge`, `--quanti`, `--seme`, `--per-ciclo` 6) | no |
| `eval prova [pdf]…` | valida, confronta con gli errori noti, scrive `prestazioni.md` e `riepilogo.md` (`--nome`, `--variante`, `--lista`, `--attesi`, `--cartella`, `--profile auto`) | sì |
| `eval campagna` | tutte le prove di `eval/campagna.yaml` e il report `runs/campagna.md` (`--piano`, `--solo-report`, `--modelli`, `--insiemi`, `--varianti`, `--massimo-dollari`…) | sì |
| `eval senza-modello` | gli stessi cicli con i soli controlli del codice; con `--variante` la differenza (`da scartare`, `da guardare`, `si può tenere`, `nessuna differenza`) | no |
| `eval rigioca` | una variante che cambia solo `agent.final_rules` sulle prove del riferimento; per ogni falso OK la **forma** della riga citata (lettere → x, cifre → 9); riepilogo in `runs/rigioca-<variante>-<insieme>` | no |
| `eval banco` | sulle 14 stampe vere mette un errore alla volta (numero, limite, massimo/minimo, azione, DR) e conta quanti ne trova il codice e i falsi allarmi; poi la lettura contro la v1 (`--giri` 5) | no |
| `eval riepilogo` | riscrive `riepilogo.md`; con `--attesi` ricalcola le prove con gli errori noti di adesso | no |
| `eval tempi` | dove va il tempo delle prove di `--cartella`, dai loro `report.json`: per prova mediana, 9 cicli su 10, massimo e totale; peso di lettura, estrazione e controlli; sessioni per ciclo e quante lavorano insieme; quota di attesa del modello; le tre tornate di sessioni (prima, seconda ricerca, conferme: in quanti cicli e quanto durano). Poi una riga per ciclo, dal più lento, con le tornate dell'ultima prova. Solo numeri, impronte e numeri di operazione | no |
| `eval chiamata-diretta` | una domanda finta a Bedrock: dice se modello, regione e accesso funzionano | < 1 cent |
| `eval fotografia` | copia la conoscenza da S3 in una cartella datata | no |

### 14.3 Azienda

| Comando | Cosa fa |
|---|---|
| `macchine` | scarica le macchine attive da Redshift in un file (stampa solo il numero); `--host`/`--porta`: un altro host con le credenziali del secret (sul PC quello di DBeaver), mai stampato; `--porta` solo con `--host` o `--diretto`; `--senza-ssl` (solo con `--host`): senza SSL, come DBeaver; `--utente-mio` (solo con `--host`): chiede utente e password nascosti (le proprie credenziali di DBeaver) al posto di quelli del secret, mai scritti né stampati; `--tabella` (o la variabile `REDSHIFT_TABLE`, che sul PC sta in `data/pc.env`): la tabella da leggere al posto di quella trovata nella v1 (le virgolette si tolgono); a schermo solo se è uguale o diversa da quella della v1, mai il nome; `--volte N` (con `--host` o `--diretto`, fino a 20): si collega e legge N volte e stampa i tempi (collegamento e lettura, da-a e media); sempre il tempo del secret e dell'ultima lettura |
| `qa` | prepara la pubblicazione in QA (sezione 16); `--torna-alla-v1` la annulla |
| `controlla-qa` | prima di `develop`, gratis: la v2 senza la v1 (un file che il Dockerfile copia e che sul PC non c'è va bene solo se lo copia il buildspec, come il certificato), il secret vero letto con il nome del Dockerfile (13.6, chiave per chiave, confrontato con `data/cv-env-secret.json`), i nomi dei campi del secret di Redshift, quanti utenti in permissions.json, la conoscenza civile scaricata con il tempo, il catalogo EJ200 (testi no), il modello uguale o diverso da `data/settings.yaml`. Mai valori. Finisce con `PRONTO per develop` oppure `DA SISTEMARE` (codice 1) |
| `carico <pdf o cartelle>…` | il servizio intero sul PC con il secret vero e `config/settings.yaml`, come in QA: macchine dal file (`--macchine`), conoscenza in una cartella temporanea, accesso finto solo per la prova. Manda i cicli insieme (`--insieme N`, 0 = tutti; `--lista` un file con un percorso per riga) alle rotte del frontend: MOS, DR ed EJ200 dalla testata. A schermo per ciclo impronta, tipo, HTTP, esito, Error, Warning, secondi; poi avvio, tempi (limite 600 s), costo totale. Costa come le prove dal frontend |
| `ej200-manuali <pdf o cartelle>…` | i manuali citati dalle stampe EJ200, cercati su S3 per nome (vedi sotto) |
| `ej200-scegli` | i file EJ200 più importanti per la grande ingestion, copiati nel campione di test (vedi sotto) |
| `ej200-aggiungi` | come `ej200-scegli`, ma solo i tipi chiesti (di base RN ed EF) |
| `prova-ej200 <pdf o cartelle>…` | cicli EJ200 sul PC senza tracce (vedi sotto) |

**`prova-ej200`** (`evaluation/ej200_local.py`, la prova EJ200 sul PC da riga di comando; dal
frontend in locale vale MG88, sezione 10.2):

- catalogo e testi da S3 (`--conoscenza-ej200`, `--bucket`, `--regione`); i testi in una
  cartella temporanea `cv-ej200-…` cancellata alla fine (quelle rimaste alla prova dopo); niente
  report, transcript o log;
- `--targhe` (vuoto = ultima fotografia), `--machines`, `--config` (vuoto = `data/settings.yaml`);
- a schermo e in `runs/ej200/<data e ora>/riepilogo.md` (`--cartella`) solo impronta, stato,
  conteggi, motivi, costo e una tabella per stampa (numero di operazione o «fonte N», esito,
  controllo, motivo); mai messaggi dei controlli né codici delle fonti (MG91: accanto al
  motivo solo «codice simile», mai quale);
- percorsi controllati prima di partire; un PDF illeggibile non ferma gli altri (`????????`);
- `--attesi <yaml>`: errori noti nel formato di `eval/errori-noti.yaml`; per ciclo trovati,
  mancati, ERRATO in più, e in fondo il totale;
- `--diagnosi` (0 $): il catalogo in numeri e forme (cifre → 9); per ogni stampa se il parser
  la legge, quante operazioni, fonti, task, targhe, schede; per ogni fonte con quale lettura si
  trova (com'è, codice e issue staccati, senza separatori, senza l'ultimo pezzo, stesse cifre,
  «simili» = un carattere diverso); se il parser si ferma, la struttura della pagina;
- `--copie-cieche N --seme S`: dopo la prova, fino a N copie con **un** errore messo dal
  programma, solo su operazioni con la descrizione CORRETTO: `numero_manuale` (un numero dei
  documenti citati cambiato con uno che non hanno), `negazione` (il primo «non» tolto),
  `limite_invertito` (massimo ↔ minimo, almeno ↔ al massimo). Una copia per operazione e tipo,
  a turno tra i tipi, validata in memoria; esito `trovato` (ERRATO), `da guardare`, `sfuggito`
  (CORRETTO) o `non controllato`; a schermo solo conteggi per tipo (`evaluation/blind_ej200.py`).

**`ej200-manuali`** (0 $): `--bucket`, `--regione`, `--cerca` (percorso S3, obbligatorio e
ripetibile: tutto il bucket è troppo grande), `--conoscenza-ej200` (dice se la fonte è già nel
catalogo), `--copia-in` (radice del campione QA: ogni PDF va in
`<radice>/<RDR|RN|RI>/raw/<percorso dopo raw/>`; EF dentro l'ingestion si chiama RI; mai dentro
un percorso di `--cerca`). Un file corrisponde se il codice della fonte (anche senza la sigla
davanti) sta nel suo percorso senza separatori; si copiano quelli con la stessa issue, se no
tutti; un file già copiato non si ricopia. A schermo solo forme e conteggi, una riga `dove:`
(`raw`, `campione QA`, `output` o la prima cartella in forma) e i PDF per tipo contro il tetto di
20 del campione; mai i nomi dei file.

**`ej200-scegli`** (0 $, `evaluation/ej200_selection.py`): `--bucket`, `--regione`,
`--originali` (percorso S3 degli originali, ripetibile: `raw/RDR - `, `raw/RN/`, `raw/EF/`; si
leggono soltanto), `--campione` (radice del campione di test dell'ingestion; mai dentro
`--originali`), `--stampe` (stampe EJ200: i documenti citati vengono prima), `--quanti` (PDF EJ200
nel campione alla fine, 350; quelli già dentro contano), `--copia` (senza: solo conteggi). Guarda
solo percorso, byte e data degli originali. Toglie i non PDF, i file sotto 2 KB, i doppioni
(stesso nome e byte) e le issue vecchie (codice e issue dall'inizio del nome, `RDR-300-02 …`),
tranne quella citata. Prima i posti si dividono tra RDR, RN ed EF in parti uguali, mai più dei
file che un tipo ha (l'avanzo va agli altri); poi, dentro ogni tipo: i documenti citati (issue
citata e ultima), gli altri nelle stesse cartelle, poi l'ultima issue degli altri, i più recenti
prima. Ogni file va in
`<campione>/<RDR|RN|RI>/raw/<percorso dopo raw/>`; un file già copiato non si ricopia. A
schermo solo conteggi (originali per tipo, tolti, fonti trovate, scelti per motivo e per tipo,
MB), mai i nomi.

**`ej200-aggiungi`**: come `ej200-scegli`, ma aggiunge solo i tipi di `--tipo` (ripetibile: RDR,
RN, EF; di base RN ed EF) fino a `--quanti` PDF EJ200 in tutto (400). I file già nel campione
restano e contano. Serve quando il campione ha già i file di un tipo.

---

## 15. Misurare la qualità

| Modo | Cosa misura | Quando |
|---|---|---|
| casi sintetici (15.1) | che niente si sia rotto, esito per esito | a ogni `pytest` |
| prove sui cicli veri (15.2) | errori trovati, falsi errori, costo, tempo | dopo ogni cambio che conta |

### 15.1 Casi sintetici (`tests/fixtures/casi/`, `tests/golden_support.py`)

Cicli inventati (MOS, DR, EJ200) con l'esito atteso per ogni riga; i test li validano con un
modello finto e controllano che ogni esito sia quello atteso.

### 15.2 Prove sui cicli veri (`evaluation/trials.py`, `blind.py`, `campaign.py`)

Si conoscono solo gli **errori** di alcuni cicli (`eval/errori-noti.yaml`, per impronta).

**Tipi di ciclo:** `errori` (stampa modificata a mano con errori noti), `giusto` (l'originale: non
deve dare ERRATO), `vero` (ogni altro ciclo: un suo ERRATO è «da verificare»). Un'operazione
`in_attesa` non si può ancora giudicare: non conta né come trovata, né come mancata, né come
falso errore.

**Errori visti e mai visti:**

- **visti**: gli errori noti; chi scrive le migliorie li conosce, quindi può «impararli a
  memoria»;
- **mai visti**, che misurano se la v2 generalizza:
  - **copie cieche** (`eval muta`): da ogni ciclo vero copie con **una** operazione cambiata,
    al massimo 6 per ciclo, sempre le stesse per lo stesso seme, tutte diverse. I tipi «modello»
    solo su operazioni che la v2 può confrontare (`blind.comparable`):

    | Tipo | Cosa cambia | Chi lo trova |
    |---|---|---|
    | `numero_una_lingua` | un numero in una lingua sola | codice |
    | `task_inesistente` | l'ultimo gruppo di un task, tra fratelli presenti | codice |
    | `numero_manuale` | un numero delle due lingue e del manuale, con un valore che il manuale non ha | modello |
    | `negazione_una_lingua` / `negazione_due_lingue` | un «non» tolto in una o due lingue | modello |
    | `limite_invertito` | minimo ↔ massimo in tutte e due le lingue | modello |

    I tipi «codice» (al massimo 5 copie ciascuno) dicono solo che niente si è rotto; la
    generalizzazione la misurano i tipi «modello» e il gruppo nascosto;
  - **gruppo nascosto**: stampe con errori messi a mano in `data/nascosti`, errori in
    `data/errori-nascosti.yaml`. Claude non li vede mai.

  Dei mai visti si danno **solo i conteggi per tipo**. Le copie cieche non fanno il controllo di
  integrità (il valore cambiato non è nel PDF).

**Due insiemi:** **piccolo** (`runs/prove-piccolo`: i cicli noti, copie cieche, gruppo nascosto;
ogni miglioria passa da qui) e **grande** (`runs/prove-grande`: i noti più tutti i cicli veri
civili confrontabili, per i falsi errori). Le prove si confrontano solo sugli stessi cicli;
quando cambiano seme o conoscenza le vecchie si archiviano.

**La riga finale di `eval prova`:** `visti A su B · mai visti per il modello C su D · falsi
errori E · controlli del codice F su G · da verificare H · in attesa I · costo … $`. In fondo
`ATTENZIONE: prova non valida` se il modello non ha risposto (almeno 5 controlli e più del 20% in
errore tecnico: di solito l'accesso AWS è scaduto); una prova così non conta.

**`prestazioni.md`** (una prova): trovati e mancati (con quello che ha detto la v2), falsi
errori, da verificare, precisione, WARNING per ciclo senza errori, costo e tempo, token dalla
cache, non eseguiti. **`riepilogo.md`** (tutte le prove): le proposte e la decisione, «ERRATO da
verificare» con il motivo, «Errore per errore», «In attesa», metriche di controllo (**falsi OK**
= errori noti mancati con CORRETTO, mancati come WARNING o N/A, esiti decisi, errori tecnici,
ciclo più lento e più caro), WARNING per motivo e per operazione.

**La variante** dice cosa cambia e la sua proposta:

```yaml
nome: effort_medio
descrizione: ragionamento medium nei controlli invece di low
ipotesi: "con low il modello a volte non vede le frasi al contrario"
atteso: "più errori stabili; costo sotto il doppio della base"
base: baseline
agent:
  effort: medium
```

**Regola di scelta** (`riepilogo.md`):

1. **scartata** con un falso errore, un ciclo non eseguito, un ciclo oltre 10 minuti o costo
   oltre 2 volte la base;
2. **da ripetere** con meno di 2 prove;
3. **non si tiene** con più falsi OK della base;
4. **classifica:** errori stabili (trovati in tutte le prove), trovati minimo e medio, meno da
   verificare, meno warning, costo, tempo;
5. **si tiene** se non perde errori stabili né mai visti stabili e trova **più errori stabili**,
   oppure gli stessi con un **risparmio vero** (costo −10%, tempo −20% o 1 WARNING per ciclo in
   meno); altrimenti «pari alla base».

**La campagna** (`eval campagna`, `eval/campagna.yaml`): per ogni modello base e varianti sul
piccolo, poi sul grande quelle che si tengono; `riferimento` = la variante contro cui decidere
(vuoto = la base). Le prove già fatte non si rifanno; si ferma al tetto di spesa, a una prova
vuota o con Ctrl+C, e scrive sempre `runs/campagna.md`.

**Provare una miglioria senza campagna:**

| La miglioria cambia | Come si prova | Costo |
|---|---|---|
| solo il codice dei controlli | `eval senza-modello --variante` | 0 $ |
| solo gli esiti già fatti (regole finali) | `eval rigioca` | 0 $ |
| il modo di chiamare il modello, stesse risposte | una prova sola | una prova |
| modello, prompt o sessioni | la campagna, 3 prove per insieme | 3 prove |

**Come si scelgono le migliorie:** non dagli errori noti mancati, ma dai tipi «modello» trovati
peggio nella tabella «Errori mai visti, per tipo». Le considerazioni su ogni decisione stanno in
`MEMORIA.md`.

---

## 16. Pubblicare in QA e in produzione

- `buildspec.yml` (radice del repository aziendale) costruisce l'immagine di una cartella; oggi
  quella della v1. `develop` = QA, `main` = produzione.
- **`cycle-validation qa`** (`deploy.py`), sul PC:
  - legge dalla v1 la riga `FROM` e i certificati del Dockerfile, il `.whl` di `chatbot_ai_sdk`
    (copiato in `vendor/`), il secret di ambiente, il database e la tabella delle macchine;
  - scrive il Dockerfile della v2 con una sola riga `ENV`: `CV_ENV_SECRET` (il nome del secret);
  - scrive in `data/cv-env-secret.json` (fuori da git) le chiavi da aggiungere a mano a quel
    secret, tutte stringhe: `MACHINES_SOURCE=diretta`, `REDSHIFT_DATABASE`, `MACHINES_QUERY`, i
    due puntatori (`--conoscenza-civile` e `--conoscenza-ej200`, tutti e due obbligatori) e, da
    `data/settings.yaml`, `CV_BEDROCK_MODEL_ID`, `CV_BEDROCK_REGION` e `CV_TRANSCRIBE_MODEL_ID` (se ci
    sono). A schermo solo i nomi. Niente `EJ200_VALIDATION_ENABLED`: i cicli militari sono
    sempre accesi (se la conoscenza EJ200 non si legge si spegne solo EJ200, 10.2);
  - sposta il buildspec sulla v2; `--torna-alla-v1` lo rimette (solo se la cartella della v1
    c'è);
  - se c'è `data/pc.env`, stampa se la tabella del PC è uguale a quella della v1 (mai i nomi);
  - **senza la cartella della v1** (`--v1`, di base `../app_cycle_validation`; tolta nel
    repository aziendale): base, certificati, `.whl` con le aggiunte e nome del secret dal
    `Dockerfile` della v2 scritto prima da `qa` (`read_written`), stesso risultato; il `.whl`
    deve essere già in `vendor/`; nel file per il secret `REDSHIFT_DATABASE` e
    `MACHINES_QUERY` restano quelli scritti prima (se il file non c'è, quelli del secret:
    `controlla-qa` li verifica). Senza v1 e senza quel Dockerfile si ferma.
- **La v2 non ha bisogno della v1**: Dockerfile, libreria di accesso (`vendor/`), buildspec e
  codice stanno nella cartella della v2. La cartella della v1 si può togliere anche da
  `develop`; `controlla-qa` lo verifica (buildspec senza la cartella della v1, Dockerfile che
  copia solo file della v2, `.whl` in `vendor/`). Senza la v1 si torna indietro solo annullando
  il commit della v2 (COPILOT 4.2).
- Prima di `develop`: `controlla-qa` (deve dire `PRONTO per develop`) e `carico` con alcuni
  cicli MOS, DR ed EJ200 insieme (tutti `succeeded`).
- Civile ed EJ200 **sempre accesi tutti e due**, anche in QA.
- Il push su `develop` (fatto dall'utente dal PC, con i controlli del blocco Salvare di COPILOT 2.2) porta QA sulla v2; su `main` anche la produzione: **prima una
  prova QA riuscita**.
- Il Dockerfile del repository personale è generico (Python 3.14): in azienda vale quello di
  `qa`. Tutti e due copiano `requirements.txt` (non `pyproject.toml`), `app_backend.py`, `src`,
  `config`, `prompts` e avviano `gunicorn app_backend:app` con i worker di uvicorn del
  pacchetto `uvicorn-worker` (`--worker-class uvicorn_worker.UvicornWorker`).

**Dipendenze.** In `pyproject.toml` ogni versione è fissa (`==`), anche quelle di sviluppo;
`uv.lock` fissa anche le dipendenze delle dipendenze. `requirements.txt` (quello che installa il
Docker) si fa da `uv.lock`, una riga `nome==versione` per pacchetto (54), senza hash né
commenti: `uv export --frozen --no-dev --extra aws --extra redshift --extra server
--no-emit-project --no-hashes --no-annotate --no-header --format requirements-txt -o
requirements.txt`, poi si tolgono le condizioni `; sys_platform != 'emscripten'` (sempre vere nel
Docker; il test lo controlla). Restano solo quelle che escludono un pacchetto dal Docker
(`colorama` solo su Windows, `httpx2-jsfetch` solo nel browser). Il Docker installa con `pip install -r requirements.txt`, poi `pip check`.
Quello di `qa` installa requirements e libreria di accesso nello stesso comando (`pip install -r
requirements.txt "./vendor/<.whl>[auth]"`): pip li mette insieme e si ferma subito se la libreria
chiede una versione diversa dalle nostre.
`tests/test_requirements.py` controlla che i tre file dicano le stesse versioni. Per cambiare
una dipendenza: la versione in `pyproject.toml`, `uv lock`, l'export, i test.

I passi sono in `COPILOT.md`, sezione 6.

---

## 17. Regole sui dati

- **EJ200:** documenti e output restano su AWS EU; nessuna copia della conoscenza EJ200 sul PC;
  nei documenti nessun contenuto EJ200. Sul PC `prova-ej200` e il frontend in locale con MG88
  (testi su disco solo durante la validazione, niente transcript). Le stampe EJ200 delle prove
  sono cicli finti, fatti apposta con errori: si usano come le stampe civili, ma i codici veri
  non si scrivono mai.
- **Repository pubblico:** mai bucket, account, host, ARN, secret, matricola o utente Windows,
  nomi di persone o dell'azienda, codici di manuali (M1…M6), numeri DR, serial o part number,
  codici dei cicli, profilo AWS, database, tabella delle macchine. Si possono scrivere capitoli,
  sezioni e task (`72-56-32`) e impronte. Unica eccezione: `docs/CONFRONTO_V1_14_CICLI.md`.
- **Dati veri solo dove git non guarda:** `data/`, `runs/`, `eval/casi/aziendali/`,
  `eval/casi/mutazioni/`, `eval/risultati/`, `.env`, `corpus cicli/`; di `docs/` `.gitignore`
  lascia passare solo `DOCUMENTAZIONE.md` (gli altri documenti del repository personale sono
  già seguiti da git; nel repository aziendale non entrano).
- **Valori veri del PC** (per ora la tabella delle macchine, `REDSHIFT_TABLE`): in
  `data/pc.env`, una riga `NOME=valore` per valore. Sta in `data/`: fuori da git e Copilot non lo
  legge. Host, porta e database non servono lì: il blocco del PC li legge da DBeaver.
- **Mai a Claude:** `report.md`, `prestazioni.md` interi, `transcripts`, gli errori delle copie
  cieche e del gruppo nascosto, `runs/manuali-da-ingestionare.txt`. Nelle foto possono comparire
  bucket e matricola: Claude non li ripete.
- **Log ed errori del programma:** mai secret, mai testo del ciclo o dei manuali.
- **Copilot** in modalità Ask; non legge `data/`.
- **Prima di ogni commit** Claude controlla il diff: niente numeri di 6 cifre o più, né sigle dei
  codici veri.

---

## 18. Cartelle e file

```
app_backend.py                  il servizio: rotte e avvio (sezione 13), accanto al Dockerfile
requirements.txt                le dipendenze del Docker, versioni == (sezione 16)
config/settings.yaml            impostazioni (sezione 12)
config/profiles/                mos.yaml, dr.yaml, ej200.yaml
prompts/                        operation_check.md, extract_cycle.md, extract_cycle_ej200.md
eval/errori-noti.yaml           errori noti dei cicli di prova, per impronta
eval/campagna.yaml              l'elenco della campagna
eval/varianti/                  baseline (la base delle prove) e solo_italiano (la misura per EJ200)
examples/sintetico/             ciclo e conoscenza inventati, per provare tutto offline
tests/                          la suite (offline), con un finto per ogni servizio
tests/fixtures/casi/            cicli inventati con l'esito atteso (MOS, DR, EJ200)
src/cycle_validation/           ogni cartella ha in `__init__.py` l'elenco dei suoi file
├── pipeline.py                 la pipeline (sezione 5)
├── config.py, errors.py        impostazioni e profili; errori leggibili
├── module_kind.py, selection.py  MOS, DR o militare; il ciclo scelto nel frontend
├── deploy.py, text.py          Dockerfile per la QA; normalizzazione dei testi
├── domain/                     ciclo, esiti e motivi, report
├── ingest/                     PDF (PDFium), immagini e scansioni
├── extract/                    parser PVRM320, lettura con il modello, integrità
├── resolve/                    dove stanno documenti e task
├── kb/                         conoscenza: porta, locale, pubblicata, EJ200, testo dei task
├── checks/                     i controlli (sezione 6)
├── agent/                      sessione con Bedrock, runner, regole GRASP, prompt
├── verdict/                    citazioni, regole finali, consolidamento
├── report/                     report.json, report.md, payload, lista dei manuali
├── services/                   macchine attive, Redshift
├── api/                        le parti del servizio (le rotte sono in app_backend.py)
├── api_utils/                  come gli altri servizi: utils, ec2_to_s3 (log e metriche dell'SDK)
├── cli/                        i comandi (sezione 14), un file per gruppo
└── evaluation/                 prove, copie cieche (anche EJ200), campagna, banco, fotografie, prova EJ200
```

Sul PC, fuori da git: `data/` (impostazioni vere, conoscenza, macchine, gruppo nascosto) e
`runs/` (risultati, prove, copie cieche, liste).

---

## 19. Test

```bash
uv sync --all-groups --extra aws
uv run pytest -q              # la suite, offline
uv run ruff check .
uv run ruff format --check .
uv run mypy                   # tipi (strict): src e app_backend.py
```

Tutte e quattro prima di ogni commit. La suite non usa rete né credenziali (`tests/fakes.py`).
Si saltano da soli le stampe di esempio in `docs/Esempio*/`. Test da conoscere:

- `test_kb_contract.py`: ogni adattatore della conoscenza rispetta la porta;
- `test_e2e_formato_reale.py`, `test_e2e_mos.py`, `test_e2e_dr.py`: dal PDF al payload;
- `test_real_prints.py`: le regole del codice sul testo delle 14 stampe vere;
- `test_copilot_blocks.py`: *Aggiornare* e *Salvare* di `COPILOT.md` portano e salvano tutto
  quello che serve;
- `test_robustezza.py`: il servizio avviato come in QA (nell'ambiente solo `CV_ENV_SECRET`, il
  resto dal secret), tutte le rotte del frontend, MOS, DR ed EJ200, dodici caricamenti insieme
  sotto il tetto, Redshift giù (Warning, non errore), conoscenza EJ200 rotta (MOS e DR
  continuano), secret sbagliato (si ferma con il nome della chiave, mai i valori);
- `test_service_cli.py`: `controlla-qa` e `carico` con AWS finto;
- `test_tool_policy.py` (GRASP), `test_golden.py`, `test_e2e_dr.py` (i casi sintetici).

Python: il progetto chiede 3.12 o più. Il repository personale non fissa la versione (niente
`.python-version`): `uv` usa quella che trova. Sul PC Aggiornare (COPILOT 2.1) scrive
`.python-version` con `3.14`.

**Prima prova con Bedrock, sui dati inventati:**

```bash
uv run cycle-validation kb-check examples/sintetico/knowledge
uv run cycle-validation run examples/sintetico/ciclo.pdf --cycle-json examples/sintetico/ciclo.json --knowledge examples/sintetico/knowledge --machines examples/sintetico/macchine_attive.json --config config/settings.yaml
```

Se **tutte** le operazioni escono «errore tecnico», il modello non risponde: accesso AWS,
regione, `agent.model`.

---

## 20. Limiti noti

**Oggi mancano:**

- alcuni manuali e capitoli nella conoscenza civile (M4, M5, la classe dell'acido dell'SPM):
  quelle righe escono `FONTE_ASSENTE`; si chiude con la grande ingestion;
- in QA le macchine attive si leggono dalla tabella della v1 (MG108; sul PC è la stessa
  tabella), ancora da provare dal servizio in QA; sul PC si leggono dal file scritto da `macchine`;
- EJ200 non è provato in QA; sul PC alcune fonti citate non sono su S3 e manca l'elenco degli
  errori messi apposta nelle stampe;
- il modello non risponde sempre uguale: per questo la conferma degli ERRATO e le prove ripetute.

**Con 2900 documenti** (conoscenza finta): avvio 4,2 s (7,7 s senza righe nel
manifest), riavvio 1,0 s, disco 559 MB, memoria 164 MB, task dell'indice 6-9 µs, task nel testo
25 ms, fratelli nel capitolo 70 0,7 s la prima volta. Non misurati: il download da S3 e la
qualità dell'ingestion.

**Regole scelte senza tutti i dati veri, da rivedere con chi conosce i cicli:**

| Regola | Se è sbagliata |
|---|---|
| DR: una sola recommendation vale per qualunque condition | una recommendation su una condition non prevista |
| DR: `Accept as is`, `Use as is`, `Reject` riconosciuti per nome | un'altra parola passa come riparazione |
| DR: `Reject` e `Accept as is` = ERRATO e ciclo fermo | un `Accept as is` con sole ispezioni esce ERRATO |
| DR: serial non indicato = quello dopo `APPLY ON S/N` | un altro numero dopo `S/N` preso per serial |
| DR: senza `S/N`, il serial dell'unico pezzo con recommendation del primo DR citato | se il primo DR citato è sbagliato, il serial di un altro pezzo |
| DR: condition non data e recommendation diverse = WARNING, avanti con le `Repair` | un pezzo da scartare passa con un WARNING |
| DR: nessuna recommendation = ERRATO | dati DR incompleti danno ERRATO |
| scheda con famiglia del motore non riconosciuta = CORRETTO con nota | passa una scheda di un'altra famiglia |
| MOS: fonte = OEM del piè di pagina + task delle NOTE | note scritte in altro modo danno fonti mancanti |
| EJ200: fonti = codici RDR, RN, EF nel testo | una fonte scritta altrimenti non si trova |
| stesso numero di operazione = stessa operazione | due operazioni diverse diventano una |
| solo la prima SCHEDA e il primo SP.ORIG per operazione | le altre non si controllano |
| PDF misto testo e scansione: solo il testo | le pagine scansionate mancano, senza avviso |
| oltre il 20% di parole assenti dal PDF: WARNING | soglia da tarare |
| elenco delle attive vuoto = registro non disponibile (WARNING) | voluto: un guasto non diventa ERRATO |

**Da guardare una volta con i dati veri:** l'id del modello (`agent.model`), i marcatori DR
(`module_check.dr_markers`), la colonna TARGA come
targa da verificare, i nomi con cui i cicli citano i manuali (`aliases.json`, lato indice).

**Frontend:** il pulsante Confirm resta spento con serial o condition vuoti, quindi un DR senza
serial non si manda dal frontend (la v2 lo accetta, dalla rotta o dalla riga di comando). Il
frontend mostra l'a capo come uno spazio e un solo colore per i due WARNING.

**Attenzione alle targhe:** una targa non tra le attive è ERRATO; se l'elenco è incompleto escono
ERRATO falsi. I primi risultati in servizio vanno guardati a mano.

---

## 21. Se qualcosa non va

| Cosa vedi | Causa probabile | Cosa fare |
|---|---|---|
| il servizio non parte e nomina una variabile | variabile mancante o sbagliata | sezione 13.6 |
| il servizio non parte e nomina un file della conoscenza | pubblicazione non valida | `kb-check` sulla versione |
| EJ200 risponde 503, MOS e DR vanno | conoscenza EJ200 non valida | `kb-check` sulla versione EJ200 |
| tutte le operazioni «errore tecnico» | Bedrock non risponde | `aws sso login`, regione, `agent.model` |
| `boto3 non è installato` / `serve redshift_connector` | manca un extra | `uv sync --all-groups --extra aws --extra redshift` |
| «meno di 100 caratteri di testo» | il PDF è una foto | `agent.transcribe_model` |
| «Modulo sbagliato» su un file giusto | marcatori DR | `module_check.dr_markers` |
| molte targhe ERRATO | elenco macchine incompleto | sezione 20 |
| targhe WARNING «Elenco delle macchine attive non raggiungibile» | Redshift non risponde (dal PC: host del secret) | la causa nel log, riga `Macchine attive non lette` (accesso rifiutato, database o tabella non trovati, permesso mancante, con il codice; errore di rete o di certificato; secret di Redshift non letto, con il codice AWS; con `diretta` anche porta usata e SSL sì/no; mai host né utente) — `Server refuses SSL` vuol dire anche «il server chiude subito»: Redshift in pausa o spento; secret, rete, `REDSHIFT_DATABASE`, `MACHINES_QUERY`; intanto `MACHINES_FILE` |
| `ATTENZIONE: prova non valida` | il modello non ha risposto | `aws sso login`, poi di nuovo la prova |

Gli errori visti sul PC, con la soluzione: `MEMORIA.md`, sezione «Problemi già visti».

**Cosa non toccare:** la verifica che i valori letti siano nel PDF, la verifica delle citazioni,
l'esito deciso dal codice, il guasto che dà WARNING.

---

## 22. Come si aggiorna questo file

- Nello stesso commit in cui cambia una regola, un controllo, un comando, un'impostazione o una
  rotta. `GUIDA_STUDIO.pdf` si rifà solo alla fine o quando l'utente la chiede.
- Qui solo **come funziona oggi**: niente date né storia (quelle vanno in git e, in breve, in
  `MEMORIA.md`).
- Solo valori inventati; prima del commit le verifiche della sezione 19 e il controllo del diff.
