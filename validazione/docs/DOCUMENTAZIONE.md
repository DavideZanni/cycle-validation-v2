# Documentazione del progetto

Com'è fatto e come funziona Cycle Validation v2, oggi. La storia è nella cronologia di git.

| Altri file in `docs/` | A cosa serve |
|---|---|
| `COPILOT.md` | il lavoro sul PC aziendale: cosa fare adesso, i blocchi PowerShell |
| `REGOLE_CARTELLINI_OPERATIVI.md` | la lista corta delle regole dei cartellini operativi (DT) |
| `MEMORIA.md` | i fatti da sapere, le migliorie, la v1 contro la v2, le validazioni in QA |
| `FUNZIONALITA_FUTURE.md` | che cosa chiede il cliente, che cosa è fatto e che cosa manca |

La v1 sui 14 cicli noti e il testo delle stampe, **con i codici veri** (permesso dal
responsabile), sono in `tests/fixtures/CONFRONTO_V1_14_CICLI.md`: un dato per i test, non si
modifica.

Nei documenti ci sono **solo valori inventati** (sezione 17).

1. [Cos'è](#1-cosè) · 2. [Parole](#2-parole) · 3. [Chi fa cosa](#3-chi-fa-cosa) ·
4. [Principi](#4-principi) · 5. [La pipeline](#5-la-pipeline) · 6. [I controlli](#6-i-controlli) ·
7. [Esiti e motivi](#7-esiti-e-motivi) · 8. [Stato e conteggi](#8-stato-e-conteggi) ·
9. [Il modello](#9-il-modello) · 10. [La conoscenza](#10-la-conoscenza) ·
11. [Le macchine attive](#11-le-macchine-attive) · 12. [Impostazioni](#12-impostazioni-e-profili) ·
13. [Il servizio](#13-il-servizio-api) · 14. [I comandi](#14-i-comandi-cli) ·
15. [Misurare la qualità](#15-misurare-la-qualità) · 16. [QA e produzione](#16-pubblicare-in-qa-e-in-produzione) ·
17. [Regole sui dati](#17-regole-sui-dati) · 18. [Cartelle](#18-cartelle-e-file) · 19. [Test](#19-test) ·
20. [Limiti noti](#20-limiti-noti) · 21. [Se qualcosa non va](#21-se-qualcosa-non-va) ·
22. [Come si aggiorna](#22-come-si-aggiorna-questo-file)

---

## 1. Cos'è

I cicli di riparazione dei motori sono stampe PDF (modulo PVRM320) con una lista di
**operazioni**: cosa fare, su quale macchina, con quale task del manuale e quale scheda di
processo. La v2 legge il PDF e controlla ogni riga contro i dati dell'azienda (manuali, targhe,
schede, recommendation DR, macchine attive). Ogni controllo dà **CORRETTO**, **WARNING**,
**ERRATO** o **N/A**. La risposta va al frontend nel formato della v1.

| Tipo | Cosa è | Particolarità |
|---|---|---|
| **MOS** | ciclo civile (GENX, LEAP) | riferimenti = task dei manuali |
| **DR** | ciclo civile da una Departure Recommendation | in più il controllo della recommendation, che può fermare tutto |
| **EJ200** | ciclo militare | riferimenti = pubblicazioni intere (RDR, EF, RN); dati solo su AWS EU |

Rispetto alla v1: l'esito lo decide il **codice**, il modello giudica solo la descrizione e ogni
sua citazione si ricerca nel manuale; un guasto dà WARNING, mai ERRATO; la stampa si legge con
un parser (0 $); niente ricerca per somiglianza: il codice sa in quale file e a quali righe sta
ogni task; le due lingue si confrontano tra loro e con il manuale.

---

## 2. Parole

| Parola | Cosa vuol dire |
|---|---|
| **Stampa PVRM320 / PVRM340** | il PDF del ciclo: testata a ogni pagina, tabella con colonne separate da asterischi; la PVRM340 cambia solo la parte in alto |
| **Operazione** | una riga del ciclo: numero (`010`…), descrizione, targa, task, scheda |
| **Descrizione** | italiano e poi inglese, divisi da asterischi (nel testo letto: ` / `); EJ200 solo italiano |
| **Fonte** | un riferimento del ciclo: un manuale (con task) o una pubblicazione |
| **Manuale / SPM** | documento del costruttore (M1…M6 nei documenti) / Standard Practices Manual, capitolo 70 |
| **Task** | paragrafo numerato: `72-00-01-110-001` o `72-00-01 REPAIR 001`; `SUBTASK …` è un passo dentro |
| **Famiglia** | il task senza l'ultimo gruppo (`70-42-00-350`); i task della famiglia sono i «fratelli» |
| **Targa / dati TM** | il codice della macchina / l'elenco delle targhe con la funzione |
| **Scheda / SP.ORIG.** | il codice dopo `SCHEDA :` (`PG 300`) / il task scritto nella sua colonna |
| **Recommendation DR** | per serial number e condition: `Repair`, `Accept as is` o `Reject` |
| **Conoscenza** | i dati di riferimento pubblicati su S3 dall'ingestion, in cartelle `v/<data e ora>/`; `current.json` dice quale vale |
| **Fotografia** | copia locale di una versione della conoscenza, per le prove |
| **Profilo** | le regole di un tipo di ciclo (`config/profiles/`) |
| **Esito / motivo** | il motivo dice perché; ogni motivo ha un solo esito |
| **Sessione / GRASP** | una conversazione con il modello / la regola che gli fa leggere solo finestre di righe |
| **Impronta** | i primi 8 caratteri dello SHA-256 del PDF: il nome del ciclo nei documenti |
| **Variante / prova / campagna** | `eval/varianti/<nome>.yaml` che cambia le impostazioni / una corsa con il punteggio / tante prove |
| **Copia cieca** | copia di un ciclo con un errore messo dal programma, che nessuno vede |

---

## 3. Chi fa cosa

| Chi | Fa | Non fa |
|---|---|---|
| **Claude** | codice, test e documenti nel repository personale (ramo `main`); i blocchi di `COPILOT.md`; legge le foto | non entra nel PC, in AWS, nel frontend o nel repository aziendale |
| **L'utente** | lancia i blocchi sul PC, manda le foto, commit e push nel repository aziendale | non cambia il codice |
| **Copilot** (PC, **Ask**) | legge il codice, lancia prove | non cambia il codice, non legge `data/` |

- **Repository personale:** due progetti separati: questo in `validazione/` (i percorsi di questo file partono da lì) e la
  bozza dei cicli in `generazione/`, che usa questo. Qui niente usa la generazione.
- **Repository aziendale:** la v2 in `app_cycle_validation_v2/` sul ramo `develop` (QA); `main` =
  produzione. Il push di Salvare su `develop` fa partire la pipeline di QA. Di `docs/` ci vanno
  questo file, `NUOVE_FUNZIONALITA.md`, `REGOLE_CARTELLINI_OPERATIVI.md` e la cartella degli appunti (li decide il `.gitignore`).
  La v1 non c'è più. La generazione ha un ramo suo, `feature/cycle-generation`, in
  `app_cycle_generation/`.
- **Una correzione arriva sul PC così:** Claude su `main` → *Aggiornare* (COPILOT 2.1) → prova →
  *Salvare* (COPILOT 2.2).
- **Le prove si fanno su `feature/dt`** del repository aziendale: il push lì non va in QA. `main`
  personale ha il lavaggio acceso (`washing_words: [CLEANING]`, 6.7), quindi Aggiornare parte solo
  su `feature/dt`. Per portare in QA il resto senza il lavaggio basta `washing_words: []`.
- **PC:** Windows 11, VS Code, PowerShell 7, `uv`, Python 3.14, AWS con SSO.

---

## 4. Principi

1. **Il codice trova il dove, il modello confronta, il codice decide.**
2. **Ogni esito discende dal suo motivo** (`domain/check.py`, `REASON_VERDICT`).
3. **Un CORRETTO o ERRATO del modello ha sempre una citazione ritrovata nel file**; senza, WARNING.
4. **Un guasto dà WARNING `ERRORE_TECNICO`, mai ERRATO.**
5. **Assente non vuol dire sbagliato:** un documento che manca dà WARNING `FONTE_ASSENTE`.
6. **Ogni valore letto dal PDF deve comparire nel PDF**, se no WARNING `ESTRAZIONE_NON_CONFERMATA`.
7. **Ogni servizio esterno sta dietro una porta** con un finto per i test: la suite gira senza rete.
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

- Profilo spento: `ProfileUnavailableError`.
- DR: serial number e condition facoltativi; `-`, `0`, `x`, `na`, `n/a`, `nd` valgono «non
  indicato» (il frontend non fa partire il DR con i campi vuoti).
- La versione della conoscenza si fissa qui e vale per tutta la validazione.

### 5.2 Lettura (`ingest/`)

- **PDF con testo:** PDFium, 0 $. **Foto e scansioni:** il modello trascrive le pagine, solo con
  `agent.transcribe_model` (al massimo 60 pagine, 4 insieme). Ai modelli nuovi (Haiku 5.5) non si manda
  `temperature`, che rifiutano, e si lascia spazio per il ragionamento; ai vecchi (fino a Haiku 4.5 e
  Sonnet 4.6) `temperature: 0`. Una pagina tagliata o bloccata dal modello è un errore, mai una pagina più corta.
- **Trattino in fondo alla riga:** PDFium lo cambia in un segno invisibile e unisce le due righe;
  si rimettono il trattino e il ritorno a capo, così un codice a capo e l'operazione sotto non si
  perdono.
- **Limiti del file** (`file_limits` del profilo): non vuoto (400), PDF (415), almeno 100
  caratteri; EJ200 al massimo 20 MB e 60 pagine, con la scritta `EJ200`.

### 5.3 Tipo di modulo (`module_kind.py`)

Dalla testata, senza modello: `PROGETTO` dice militare (`EJ200`) o civile (`GENX`, `LEAP`); i
marcatori DR (`module_check.dr_markers`) distinguono DR da MOS. Testata non riconosciuta: si va avanti.
Se il tipo non è quello scelto:

| Scelto | La stampa è | Che cosa succede |
|---|---|---|
| DR | MOS | si continua come MOS, senza il controllo del DR; serial number e condition non si usano |
| MOS | DR | si continua come DR, con il serial number della stampa se c'è |
| DR | senza marcatori, ma scrive il numero di un DR o «APPLY ON S/N» | resta DR |
| civile / EJ200 | l'altro | **«Modulo sbagliato»** (422) e che cosa fare: dati e permessi sono separati |
| qualsiasi | un cartellino (DT) | 422 «è un cartellino operativo (DT), non la stampa del ciclo», senza usare il modello |
| qualsiasi | un testo senza CICLO, TARGA né PVRM (una RN, un manuale) | 422 «non sembra la stampa di un ciclo», senza usare il modello |

Quando si continua con l'altro tipo, la prima riga delle fonti è «Tipo di ciclo», azzurra (Info): non
conta come errore né come warning. Il cambio lo fa il servizio (`api/runner.py`); i comandi sul PC si fermano
con «Modulo sbagliato». Una stampa del ciclo caricata tra i DT è una nota nel riquadro in alto.

**File nel riquadro sbagliato** (`sorting.py`, EJ200): prima di leggerli, ogni file caricato con il ciclo va al suo
posto, riconosciuto dalla testata. Un DT vale ovunque lo si carichi; un data module vale anche tra i DT; una RN, RI o
RDR messa tra i DT o i data module diventa un documento (10.5), ma **solo se la citano il ciclo o un DT**: con un
documento caricato non si usano più quelli ingestionati. Nel dubbio, o se è una scansione, il file resta dov'è. Lo stesso
file due volte conta una volta. Nel log: «file caricati: N spostati nel riquadro giusto, M caricati due volte».

### 5.4 Estrazione (`extract/`)

Prima il **parser PVRM320** (`extract/pvrm320_report.py`, 0 $; anche la PVRM340, sotto); il **modello** (`extract/llm.py`,
`prompts/extract_cycle.md` o `extract_cycle_ej200.md`, ragionamento `high`, 300 s) solo se il
parser non riconosce il layout, non trova operazioni o si guasta.

Il parser legge testata (`CICLO`, `DESCR.CICLO`, `PROGETTO`, `RIPARAZIONE`, `NOTE`), tabella
(TARGA, NUM. OPER, DESCRIZIONE), righe `SCHEDA :` e `SP.ORIG.`, piè di pagina (`RIP: … OEM: …`).

**PVRM340** (stessa tabella, testata diversa, mai vista: `loose_header`). Si riconosce dal nome
del programma o, se manca, dalla riga dei titoli `TARGA * NUM. * DESCRIZIONE OPERAZIONE`. La
testata si legge prima come la PVRM320; i campi rimasti vuoti si cercano:
- con etichette scritte in altri modi (`COD. CICLO`, `N. CICLO`, `CYCLE`; `DESCRIZIONE CICLO`,
  `CYCLE DESCRIPTION`; `MOTORE`, `MODELLO`, `ENGINE`; `COD. RIPARAZIONE`, `REPAIR`; `NOTE`), in
  qualsiasi punto della riga (all'inizio o dopo uno spazio: l'estrazione dal PDF riduce a uno gli
  spazi tra le colonne), seguite da `:` o dai puntini; il valore finisce alla prossima etichetta
  («TIPO CICLO» è un'altra) o sta da solo nella riga sotto;
- in una riga di sole etichette, con i valori nella riga sotto, nelle stesse colonne;
- senza etichetta, dalla forma: il codice del ciclo e la nota con un documento RDR, RN o EF (solo
  nelle pagine con la tabella: quella delle modifiche cita altri codici); un codice `EJ…-` senza
  motore in testata vuol dire EJ200;
- non si rifiuta mai per la testata: nel tipo EJ200 il file deve contenere «EJ200» **oppure**
  «PVRM340» o un codice di ciclo `EJ…-` (`file_limits.accepted_patterns`); se cambia anche la
  tabella, la legge il modello;
- la riparazione, se manca, dal piè di pagina (`RIP:`); il motore EJ200 se la testata scrive
  EJ200 da qualche parte.

In più:

- la stampa **«CON TEMPI»** (colonna «T E M P I» nella tabella): i tempi e le colonne dopo la
  descrizione si tolgono e la data «D.T.» si legge lo stesso; in testata si tolgono «DATA EMISS» e
  «EDIZIONE» in fondo alla riga;
- il **ciclo combinato** («C I C L O  C O M B I N A T O»): numero nuovo dell'operazione con
  sotto numero e riparazione d'origine (`010/A4`), da cui prende la riparazione; nella riga NOTE
  «TASK <codice> DEL MANUALE <manuale>» dà la fonte di quella riparazione;
- i task con sezione e tipo nel testo (`REPAIR`, `INSPECTION`, `CHECK`, `CLEANING`), anche con
  la virgola («TASK 72-00-00, INSPECTION 001» → `72-00-00 INSPECTION 001`);
- le righe modificate a mano (in fondo al PDF, a volte senza TARGA e NUM. OPER), attaccate
  all'operazione giusta;
- un'operazione su più pagine (`CONTINUAZIONE` / `C O N T I N U A`), anche se la pagina dopo comincia con un
  tratteggio prima del seguito;
- «OPERAZIONE EVENTUALE»: il titolo passa all'operazione dopo;
- le **fonti**, come la v1: nei civili una per ogni coppia `<manuale> TASK <codice>` (o
  `SUBTASK`) della riga NOTE, più il manuale del piè di pagina se manca; senza coppie, una per
  riparazione con il manuale del piè di pagina e il task della nota in testata; negli EJ200 le
  RDR, RN ed EF citate nel testo (senza issue nel testo e con la issue in testata: quella della
  testata). Negli EJ200 ogni altra riga
  `RIP: … OEM: …` del piè di pagina è una fonte in più (`second`): se il documento non c'è è N/A;
- il **task della testata** (`header_tasks`): solo quello della nota in testata (regola 6.2);
- lo **SP.ORIG.** (anche sulla riga «* ATTREZZATURA PREVISTA *»): nei civili senza scheda è un
  task citato (colonna Task code, come la v1), con la scheda è il task della scheda; negli EJ200
  è sempre un task citato;
- i **task della descrizione** (`task_codes`): `TASK <codice>`, `SUBTASK <codice>`, `TASK
  <sezione> REPAIR 00N`; nei civili anche un codice a cinque gruppi senza «TASK» («REFER TO …»);
- una riga `SCHEDA :` con il codice vuoto segna l'operazione (`sheet_row_empty`);
- il **tipo di operazione** (`operation_type`): la nota in testata senza task né richiesta DR;
- un blocco senza numero che non continua nulla è un errore (mai righe perse in silenzio).

Ciclo senza operazioni = errore. **DR senza serial number:**

1. dalla stampa: «APPLY ON S/N …» (almeno 6 caratteri con una cifra; con più serial quello che
   ha recommendation);
2. senza «S/N», dal primo «D.R. CASE #…» citato: se le recommendation con quel numero nel campo
   `reference` sono di un solo serial, vale quello;
3. con più serial e la condition data, vale il solo serial con quella condition (qualunque sia la
   recommendation, anche `Reject`);
4. se no il serial resta mancante e il Warning lo dice: «il DR citato ha recommendation per N
   serial number diversi …, scrivi quello del pezzo».

Il **ciclo estratto** (`domain/cycle.py`): codice, descrizione, motore, tipo di operazione,
riparazione, fonti (`manual`, `task`, `repair_code`, `issue`, `section`), operazioni
(`operation_number`, `operation_description`, `repair_code`, `machine_tag`,
`other_machine_tags`, `task_codes`, `process_sheet`, `original_task`, `sheet_row_empty`), dati DR.
`-`, `N/A`, `nessuno` valgono «assente».

### 5.5 Integrità (`extract/integrity.py`)

Ogni valore deve comparire nel PDF sulla riga della sua operazione (nei codici spazi e virgole non
contano); per la descrizione basta un numero mancante o più del 20% delle parole. Oltre il 25% di
codici fuori riga il PDF non si giudica. Descrizione non confermata: niente modello. Gli altri
CORRETTO/ERRATO su valori non confermati diventano WARNING `ESTRAZIONE_NON_CONFERMATA`.

### 5.6 Controlli

1. Prima i **bloccanti** (solo DR: `dr_recommendation`). Se uno fallisce (tranne
   `DR_NON_VERIFICATA`) gli altri sono WARNING `BLOCCATO_A_MONTE` e il ciclo è `bloccato`.
2. Poi tutti **insieme**: i controlli del codice in thread e le sessioni del modello.
3. **Ciclo di lavaggio EJ200** (6.7): si leggono i cartellini caricati e gira `technical_sheet`
   insieme a tutti gli altri controlli (anche la descrizione, con il modello). Nel log: «ciclo di lavaggio: cartellini N, collegati alle operazioni …, righe M».
4. **Ciclo di riparazione EJ200 con DT caricati** (6.7): tutti i controlli come sempre, più
   `technical_sheet` sulle sole operazioni con un DT. Nel log: «ciclo di riparazione: cartellini N, …».

### 5.7 Consolidamento (`verdict/`)

Applica l'integrità, conta, dà lo stato (sezione 8). Poi le **regole finali** (`agent.final_rules`),
che lavorano sugli esiti già fatti e si provano a 0 $ con `eval rigioca`:

| Regola | Cosa fa |
|---|---|
| `fonte_assente_una_volta` | lo stesso `FONTE_ASSENTE` si dice una volta, con l'elenco delle operazioni; le altre righe N/A `GIA_SEGNALATO` (targa e scheda solo con sé stesse), con il nome della colonna del frontend («colonna Targa») |
| `parola_limite_contro_citazione` | un CORRETTO del modello diventa ERRATO `LIMITE_CONTRO_CITAZIONE` se la descrizione dice «massimo» (o «minimo») in tutte e due le lingue e la riga citata ha solo la parola opposta vicino a un numero in comune |
| `limite_contro_citazione` | come sopra, con il verso letto sullo stesso numero («al massimo 4» contro «almeno 4»); «sino a» è un massimo |
| `marcatura_nei_codici` | EJ200: marcatura («MARCARE …») con i codici non trovati nei documenti citati: la descrizione è N/A `GIA_SEGNALATO` «I limiti della marcatura stanno nei codici della colonna Task Code.»; il Warning resta sui codici, un ERRATO resta ERRATO |
| `solo_la_figura` | EJ200: un ERRATO (o un giudizio instabile) in cui ciclo e documento differiscono solo per il numero della figura diventa WARNING `FIGURA_DIVERSA` (la figura può essere del DT, che non si legge); la stessa coppia di figure nelle altre operazioni è N/A `GIA_SEGNALATO`. Se un'operazione del ciclo dice che quella figura è del DT («figura 5 del DT») l'esito è CORRETTO, anche se il modello nomina più figure del documento |

### 5.8 Report (`report/`)

Nella cartella del run (CLI: `runs/ultimo`): `report.json` (tutto), `report.md` (contiene testo
dei manuali: **non si manda a Claude**), `payload.json` (per il frontend, 13.4).

---

## 6. I controlli

| Controllo | Su cosa | Chi decide | MOS | DR | EJ200 |
|---|---|---|:-:|:-:|:-:|
| `dr_recommendation` | ciclo | codice | — | **bloccante** | — |
| `technical_sheet` | operazione | codice | — | — | lavaggio; riparazioni con un DT caricato |
| `source` | fonte | codice | sì | sì | sì |
| `task_code` | operazione | codice | sì | sì | nel testo |
| `machine_tag` | operazione | codice | sì | sì | sì |
| `process_sheet` | operazione | codice | sì | sì | N/A |
| `operation_description` | operazione | codice + modello | sì | sì | sì |

Ogni controllo che legge una sorgente esterna passa da `guarded` (`checks/base.py`): se non
risponde, WARNING `ERRORE_TECNICO`.

### 6.1 `source`: le fonti esistono

Il documento si cerca con `resolve/civil.py` (`resolve_document`); vale il più recente.

| Situazione | Esito |
|---|---|
| nessun documento (una procedura `D.R. CASE #…` si cerca anche col solo numero) | WARNING `FONTE_ASSENTE` |
| il nome vale per più pubblicazioni diverse | WARNING `RIFERIMENTO_AMBIGUO` |
| segnato come incompleto nell'indice | CORRETTO con la nota «segnato come incompleto» |
| EJ200: esiste una issue più recente di quella citata | WARNING `VERSIONE_DIVERSA` |
| EJ200: la issue attaccata al codice (`RN-1000-09`) non c'è, ma ce n'è un'altra | WARNING `VERSIONE_DIVERSA`; la più recente si usa solo per le operazioni che citano il documento |
| EJ200: seconda riga OEM nel piè di pagina | è una fonte solo se ha almeno una cifra; se manca N/A `SECONDO_MANUALE_ASSENTE` |
| voce incerta nell'indice | WARNING `DATO_INCERTO` |
| EJ200: la stampa scrive il P/N del pezzo e nessuna RN del ciclo lo ha (sotto) | WARNING `RN_PER_ALTRO_PN` |
| MOS e DR: task citato che il manuale non ha | WARNING `FONTE_ASSENTE` «Il task … non è in nessun file del manuale …» |
| tutto c'è | CORRETTO |

**P/N della stampa contro la RN (EJ200, `checks/repair_notes.py`).** I P/N si leggono nel campo «DISEGNO» della testata e
dopo «P/N» nel testo delle operazioni, solo con la forma `AB12345G01` (finale G o P); «marcare P/N …», «provini P/N …» e
«nuovo P/N …» non contano. Se la stampa non ne scrive (di solito) si usano quelli dei DT caricati con una riparazione; se no
non si dice niente. Basta che uno sia in una RN del
ciclo o in una a cui rimanda (fino a 3 salti), anche in un elenco o in un intervallo. Se no, un avviso solo, sulla prima RN
che ha l'elenco «PART NO.»: «RN-… non è indicata per il P/N … della stampa: vale per ….». Se una RN del ciclo manca o
nessuna ha l'elenco, non si dice niente.

### 6.2 `task_code`: i task esistono

1. **Task contro testata** (MOS e DR): lo SP.ORIG. accanto all'operazione è della stessa famiglia
   del task della testata ma diverso: ERRATO `TASK_DIVERSO_DALLA_TESTATA`. Famiglie diverse o
   testata senza task: niente confronto.
2. Nessun task: N/A `CAMPO_ASSENTE`.
3. **MOS e DR:** ogni task si cerca nei manuali delle fonti con la stessa riparazione (se
   nessuna, in tutte); il capitolo 70 prima nell'SPM. Tutti trovati: CORRETTO. Poi:
   - codice che non c'è mentre ci sono i fratelli: ERRATO `TASK_INESISTENTE`; il messaggio
     elenca i fratelli e mette prima quello citato dal ciclo stesso: «Task code non nel manuale,
     probabilmente sbagliato: …; il ciclo cita … (nel manuale ci sono anche …)»;
   - ma se il task della fonte (il REPAIR della testata) non è nella conoscenza, il manuale c'è
     solo in parte: WARNING `FONTE_ASSENTE` «nella conoscenza solo in parte»;
   - capitolo 70 senza fratelli: ERRATO se l'SPM non ha nemmeno un task della sua sezione e la
     testata cita un task SPM trovato con la stessa funzione (quarto gruppo);
   - altrimenti WARNING `FONTE_ASSENTE`; con la sola sezione (`70-00-00`) «Task code incompleto:
     c'è solo la sezione …», mostrato `[da guardare]`;
   - nessun manuale dell'operazione nella conoscenza: «Manuale non ancora caricato nella
     conoscenza (…): task non controllati.»
4. **EJ200:** ogni codice deve comparire intero nel testo delle pubblicazioni citate (spazi, a
   capo e trattini non contano); se no WARNING `EVIDENZA_NON_TROVATA` «Codici non trovati nei
   documenti citati: controllare a mano. Codici … (cercati in …).» Un codice trovato scritto con
   trattini diversi ha la nota «Scritti con i trattini in modo diverso dal documento». Nella
   colonna Task Code i codici si scrivono con i trattini del documento (13.4).
   Un codice che non c'è si cerca nelle **RN a cui rimandano** le RN del ciclo (fino a 3 salti, 10 documenti): se c'è è
   CORRETTO, con il percorso: «Rimandi seguiti: … in RN-A → RN-B → RN-C.».
   Se l'operazione nomina solo RN e un suo codice non è lì (né nei rimandi) ma in un altro documento del ciclo: WARNING
   `CODICE_NON_NELLA_RN` «L'operazione cita RN-…, che non scrive questo codice: … è in …, pag. 2.».
   Sono codici dell'operazione anche i data module della voce «Task» scritta sotto l'operazione; un Task RN è una fonte, e
   così la «Fonte OEM» se non è già nel piè di pagina.
   I codici non trovati si cercano una volta per ciclo nell'ultima issue pubblicata di tutte le
   altre pubblicazioni del catalogo (testi letti da S3 in memoria, 8 alla volta, mai su disco;
   si ricorda dove sta ogni codice per la versione del catalogo, se tutte le pubblicazioni si
   sono lette). Se uno c'è: WARNING `CODICE_IN_ALTRO_DOCUMENTO` `[da guardare]` «Codici non
   scritti in <documenti citati>: controlla che siano giusti.»; se altri codici della stessa
   operazione sono a posto o non sono da nessuna parte, la frase dice quali codici guardare e
   finisce con «Non in altre pubblicazioni: …». Dove stanno non è nella cella: nel report ci sono
   tutti i posti («Nel catalogo: …», al massimo 3 pubblicazioni per codice). Nel
   log solo i conteggi: «Codici cercati in tutto il catalogo EJ200: N codici, M pubblicazioni
   (K non lette), trovati T, t s».

**Come si trova un task nel testo** (`kb/task_text.py`, se l'indice non lo ha): una riga apre il
task se comincia con il codice (tolti spazi, `#`, grassetto, `TASK` o `CIR`); negli SPM basta la
sezione; finisce al titolo di un altro task; se si apre in più punti vale il blocco più lungo.
`SUBTASK <codice>` arriva fino alla lettera del paragrafo dopo, al titolo di un task o a 100
righe (i limiti stanno spesso nei subtask dopo).
Un task con la sezione (`72-00-01 REPAIR 005`) in un manuale diviso in più file si cerca in
**tutti** i file e vale il pezzo più lungo; non si chiude ai task completi della stessa sezione e
del gruppo del suo tipo (`CLEANING` → `…-1xx-…`, `INSPECTION`/`CHECK` → `…-2xx-…`, `REPAIR` →
`…-3xx-…`). Negli **elenchi di rimandi** una riga `TASK <codice> (<sezione>, REPAIR 004)` fa parte
del pezzo solo se tra parentesi c'è il task cercato; un titolo seguito subito da un altro titolo
è una voce d'elenco, non il task.

### 6.3 `machine_tag`: la macchina esiste ed è attiva

La stessa operazione con targhe diverse su pagine diverse = ERRATO `MACCHINE_DIVERSE`. Poi (targhe
senza spazi e maiuscole):

| Nei dati TM | Tra le attive | Esito |
|---|---|---|
| sì | sì | CORRETTO (WARNING `DATO_INCERTO` se incerta) |
| sì | no | **ERRATO** `MACCHINA_NON_ATTIVA` |
| no | sì | WARNING `FONTE_ASSENTE` |
| no | no | WARNING `TARGA_SCONOSCIUTA` |

Nessuna targa: N/A. Registro non raggiungibile: WARNING `ERRORE_TECNICO`. Registro spento (PC):
N/A `CONTROLLO_SPENTO`.

### 6.4 `process_sheet`: la scheda esiste ed è coerente

- **Nessuna scheda:** N/A `CAMPO_ASSENTE`; con un **processo speciale** nella descrizione
  (lubrificante secco, rivestimento, attacco chimico, liquidi penetranti, FPI, spruzzatura
  termica, «secondo la scheda di processo») WARNING `SCHEDA_FORSE_MANCANTE` «Scheda mancante»,
  mai ERRATO. Il processo speciale non conta: nella riga `NOTE`; in una precauzione o un divieto
  («non danneggiare i riporti», «penetrant inspection is not required»); nella nota sul tempo
  fino all'operazione dopo; per rivestimento e lubrificante secco se l'operazione comincia con un
  controllo («ispezione visiva dell'area rivestita») o con il prelievo o l'identificazione del
  pezzo.
- Riga `SCHEDA :` con il codice vuoto: WARNING `SCHEDA_FORSE_MANCANTE`, mai ERRATO.
- EJ200: N/A `NON_VERIFICATO_PER_PROFILO`. Prefissi `SWJ`, `SSS`, `SPS`: N/A `ESCLUSO_DA_REGOLA`.
- Codici senza spazi, trattini e maiuscole (`CPEC 100-BR` = `CPEC100BR`).
- Trovata e valida per il motore: CORRETTO (senza famiglie: «applicabilità non verificata»).

**Scheda coerente**, in quest'ordine:

1. SP.ORIG. inesistente tra fratelli presenti: ERRATO `TASK_INESISTENTE` (con le stesse eccezioni
   di 6.2);
2. scheda non nell'indice, che ha altre schede con le stesse lettere: ERRATO `SCHEDA_INESISTENTE`
   (prefisso sconosciuto: WARNING `FONTE_ASSENTE`);
3. scheda di un'altra famiglia di motore: ERRATO `SCHEDA_ALTRO_MOTORE`;
4. materiale base della descrizione senza niente in comune con la scheda: ERRATO
   `SCHEDA_MATERIALE_DIVERSO` (gamma TiAl e titanio vanno d'accordo);
5. liquidi penetranti: scheda locale («LOCAL» nel trattamento) con uno SP.ORIG. che nel titolo non
   dice «Spot»/«Local», o il contrario: WARNING `SCHEDA_TIPO_DA_GUARDARE`.

Le voci incerte non danno mai questi ERRATO. Se lo SP.ORIG. della scheda non è nella conoscenza
(né i fratelli), un CORRETTO diventa WARNING `FONTE_ASSENTE` «il task scritto accanto alla scheda
non è nella conoscenza»; a un ERRATO o a un avviso si aggiunge in coda («Inoltre: …»).

### 6.5 `operation_description`: la descrizione è d'accordo con il manuale

L'unico controllo con il modello (`checks/operation.py`). In ordine:

1. descrizione vuota: N/A `CAMPO_ASSENTE`;
2. non confermata dal PDF: WARNING `ESTRAZIONE_NON_CONFERMATA`;
3. **le due lingue, dal codice** (`checks/languages.py`): ERRATO `INCOERENZA_LINGUE` se nello
   stesso punto italiano e inglese hanno:
   - **numeri diversi** (non contano un numero in una lingua sola e le conversioni mm ↔ in al 2%,
     °C ↔ °F ±1);
   - **codici diversi** (cifre con `/` o di 5 cifre e più);
   - **lo stesso numero con il limite al contrario** («superiore a 4X» contro «not to exceed
     4X»; un valore convertito tra parentesi ha il limite del valore prima);
   - **«massimo» contro «minimo»**, anche senza numero («5 MIN» sono minuti);
   - **un materiale base diverso** (conta la prima parola; «INCONEL» = «INCO»);
   - **un'azione diversa** (rimuovere, raccordare, sostituire, lucidare, sabbiare, saldare,
     pulire), solo se ognuna ha un'azione che l'altra non ha; dopo «durante», «dopo», «prima
     di» è una condizione.

   Più differenze nella stessa frase: «Numeri diversi (italiano → inglese: 4 → 2) e limite al
   contrario (…)». I rimandi («operazione 70», «figura 903») si confrontano solo tra loro; una
   data è un codice. Limite noto: un numero in più in una lingua sola disallinea il confronto.
   **Lo stesso DR:** ogni «D.R. CASE #…» citato deve essere quello del ciclo, se no ERRATO
   `DR_DIVERSO`;
4. si cercano i **testi di riferimento** (sotto); sorgente che non risponde: `ERRORE_TECNICO`;
5. task citati che il manuale non ha: se una fonte dell'operazione ha il suo task nel manuale, o
   il DR ha la sua procedura nella conoscenza, la sessione si fa lo stesso con quel testo
   (`compare_without_task`, acceso); l'avviso resta nella colonna Task code. Se no WARNING
   `FONTE_ASSENTE`, senza modello;
6. nessun testo: WARNING `FONTE_ASSENTE`;
7. altrimenti una **sessione del modello** (sezione 9).

**Senza modello, dal codice:**

- **Rimandi a un'altra operazione** (`checks/references.py`): ogni «op.10», «operazione 70»,
  «operation of 110» deve essere un'operazione del ciclo che non sia una riga NOTE; se no WARNING
  `RIMANDO_DA_GUARDARE` al posto dell'OK o dell'avviso (che resta dopo: «Il resto del controllo:
  …»); a un ERRATO si aggiunge in coda. Non contano la stessa operazione e i rimandi a un altro
  ciclo. Non negli EJ200.
- **Metodo della testata** (`other_method`): se la testata dice «<documento> METODO 2» e
  l'operazione «METODO 1» dello stesso documento (la issue non conta), WARNING
  `METODO_DIVERSO_DALLA_TESTATA`, come sopra. Si vede anche se il documento manca. Niente se
  l'operazione nomina anche il metodo della testata o è di un'altra riparazione.
- **Manuale del ciclo** (`other_manual`, MOS e DR): se l'operazione cita un manuale che non è tra le
  fonti, con le stesse lettere e lo stesso numero di cifre di una di loro, WARNING
  `MANUALE_DIVERSO_DALLA_FONTE`, come sopra: «L'operazione cita …, il ciclo usa …: controlla quale è
  giusto.» Di solito è copiato dal ciclo di un altro motore. Niente se nomina anche quello del ciclo.
- **Punti dell'elenco tra le lingue** (`point_mismatches`): «1)», «(1)» in sequenza si
  confrontano con lo stesso numero dell'altra lingua; valori in un punto di una lingua sola, o
  «ammesso» da una parte e una negazione dall'altra, danno WARNING `LINGUE_DA_GUARDARE`. Lo
  stesso per «diverse da» contro «same/maintain/equivalent» (`opposite_phrase`).
- **N/A `FUORI_TEMA` senza sessione**, solo senza limiti né divieti:
  - riga NOTE corta (fino a 200 caratteri) con «lavorazione secondo / I.A.W.: task …» e tutti i
    task tra le fonti: «Nota con le fonti del ciclo: niente da confrontare»;
  - collaudo finale con checklist o documenti, senza task citati: «collaudo finale e controllo
    dei documenti»;
  - prelievo e identificazione del pezzo (o sola «identificazione del particolare», all'inizio),
    senza task citati né elenco dei P/N: «prelievo e
    identificazione del pezzo»; «se non c'è metallo in rilievo, annullare le op. …» non è un
    divieto.
  - presa in carico del pezzo da perizia («handling of the part to the repair area») o «presa in
    carico» da sola, senza task citati: «presa in carico del pezzo».
  - preservazione del componente («preservazione», «preservation»), senza task citati:
    «preservazione del componente secondo la scheda tecnica»;
  - sola mascheratura con le protezioni del dettaglio tecnico (`is_masking`): la descrizione nomina
    il DT, ogni frase parla di quello, senza task né scheda; con un'altra lavorazione o un limite
    decide il modello;
  - sola rimozione di protezioni e mascherature, senza altro lavoro nella descrizione né task
    citati (`is_unmasking`): «buona pratica d'officina».

**Testi di riferimento** (`resolve/civil.py`, `context_locations`), il primo che c'è:

1. i task dell'operazione;
2. i task delle fonti collegate (con la sola sezione, tutti i task della sezione);
3. per i DR i task delle recommendation applicabili;
4. la procedura DR intera (`DR_PROC`);
5. senza task citati: i task di al massimo 4 operazioni della stessa riparazione.

In più, sempre: per i DR la **procedura D.R.** («la deroga vale più del manuale»); nelle
**ispezioni** la sezione `INSPECTION` del manuale del motore e i task 2xx citati («per i criteri
vale il motore, non l'SPM»); le parti del manuale nominate senza «TASK» («REFER TO 72-00-00,
CLEANING 001»); con la scheda, il suo SP.ORIG. **EJ200** (`code_parts`): dei documenti citati
(RDR, EF, RN) solo le pagine dove compaiono i codici dell'operazione, con la pagina prima e
quella dopo, unite quando si toccano (senza segni di pagina: 60 righe prima e dopo); nel messaggio
«le pagine con i codici dell'operazione». Se nessun codice è in nessun documento citato, o
l'operazione non ne ha: i documenti citati interi. La seconda ricerca di un fuori tema (MG45)
ha sempre i documenti interi.

**Dal giudizio all'esito** (`decide_operation`):

| Il modello dice | Citazioni ritrovate | Esito |
|---|---|---|
| `coerente` | almeno una | CORRETTO `VERIFICATO` |
| `contraddetto` | almeno una | ERRATO `CONTRADDIZIONE`, da confermare |
| `coerente` o `contraddetto` | nessuna | WARNING `CITAZIONE_NON_VERIFICATA` |
| `non_verificabile` | — | si rifà una volta; se no WARNING `EVIDENZA_NON_TROVATA` |
| `fuori_tema` | — | N/A `FUORI_TEMA` |
| passi finiti | — | WARNING `BUDGET_ESAURITO` |
| errore, tempo scaduto, risposta storta | — | WARNING `ERRORE_TECNICO` |

- **«Il manuale non basta» si rifà una volta** (`agent.repeat_not_enough`): il modello non risponde
  sempre uguale. Vale la seconda risposta solo se è `coerente` o `contraddetto` con la citazione
  ritrovata (un `contraddetto` ha poi le sue conferme); se no resta il Warning. Gira insieme alla
  seconda ricerca, senza una tornata in più.
- **Fuori tema prudente:** con una negazione, un divieto o un limite nella descrizione
  `fuori_tema` non vale: WARNING e una seconda ricerca in tutti i documenti del ciclo. Non
  contano il «non» delle precauzioni («non danneggiare») e le aree da proteggere.
- **Collaudo finale** (nota al modello): collaudo con lista di controllo e verifica dei documenti
  non sono l'ispezione dei difetti: `fuori_tema`.
- **Controllo visivo di un'altra operazione:** «controllo visivo della … eseguita in OP.N», senza
  task, numeri, limiti e divieti: se il modello dice «il manuale non basta», N/A `FUORI_TEMA`
  «controllo visivo del lavoro dell'operazione N». Un Error resta.
- **Dettagli d'officina** (nota al modello): provini, P/N, moduli, zone da proteggere e valori che
  il manuale non scrive non bastano per `non_verificabile`; se il manuale sostiene la lavorazione
  principale il modello dice `coerente` e scrive in `unchecked` (15 parole) cosa non nomina:
  CORRETTO con «Da guardare a mano: …».
- **Punto non trovato** (`checks/missing_details.py`, profilo `missing_details_warning`: solo
  EJ200): se in `unchecked` c'è un numero, un limite, un materiale o un codice, il CORRETTO
  diventa WARNING `DETTAGLIO_NON_TROVATO`. Il numero, o il materiale con il suo nome, deve essere
  scritto nella descrizione: «materiale non nominato», «materiale della soluzione» (parola generica) e «codice DT» da soli non contano. Non contano provini, protezioni, movimentazione,
  schede e moduli, né la prima riga che presenta il ciclo. Valori e codici si cercano prima in
  tutto il testo dei documenti dell'operazione (`1,6 micron` = `1.60 µm` = `1.6 Ra`): se ci sono resta OK. Una profondità può essere un conto
  del manuale: con «1,25 volte la profondità» e un difetto di 0,25 mm, 0,31 mm è giusto e la cella
  scrive «Calcolo del manuale: 1,25 × 0,25 mm = 0,31 mm». Il fattore si prende dal documento (nella
  frase sulla profondità), quindi non conta come il modello scrive la nota. Se
  l'operazione ha una scheda il messaggio lo dice. Un limite al contrario resta ERRATO.
  Non contano una grandezza a cui il ciclo non dà un numero («lunghezza: il minimo necessario») e
  la lente, che è un attrezzo, se la nota non scrive un altro ingrandimento: la nota resta nel report.
  «Ra 1,6» vale come una rugosità con il suo numero, anche se il ciclo non scrive «rugosità».
  Non conta nemmeno un limite senza numero né grandezza («limite residui non quantificato») se la
  descrizione non scrive nessun valore («0,5 mm», «Ra 1,6», «massimo 4») e non dice che i limiti
  sono in una tabella o in una figura.
  Se il modello dice che il valore può stare in una figura del documento, la cella dice quale e,
  se si trova la didascalia, a che pagina: «guardala sul PDF».
- **Disegni dei manuali (EJ200)** (`checks/figures.py`, `ingest/figures.py`, `ingest/originals.py`):
  quando un valore del ciclo non è nel testo, prima del Warning si guarda il disegno.
  1. *Quando:* il punto parla solo di misure con una grandezza (diametro, raggio, spigoli, rugosità,
     lunghezza, larghezza, profondità, spessore, altezza, distanza). Un materiale, un codice o un altro
     numero nel punto un disegno non li conferma.
  2. *Quale pagina:* quella con la didascalia della figura citata dalla nota; se non ne cita, le figure
     più vicine al passo letto. Al massimo 3 pagine per operazione e 60 secondi per ciclo.
  3. *Il PDF:* il catalogo non dice dove sta. Si cerca su S3, nelle cartelle di `EJ200_ORIGINALS`, un
     PDF con lo stesso nome del documento (di più `_revN`, la più alta; o con codice e issue nel nome) e si usa solo se la pagina ha
     lo stesso testo della conoscenza. Una scansione senza testo vale solo con il nome uguale. Il PDF
     resta in memoria, mai su disco.
  4. *La lettura:* il modello riceve la pagina intera e sei riquadri ingranditi e trascrive le quote.
     Non sa quale valore si cerca. Una pagina già letta non si rilegge finché il servizio è acceso.
  5. *Il confronto* lo fa il codice: stessa grandezza, stesso numero, stessa unità, limite non opposto.
     Un intervallo per gli spigoli vale anche se nel disegno è scritto come raggio. Prima la figura
     citata, poi le altre della stessa pagina: la cella scrive quella in cui il valore c'è davvero.
     «0,1/0,6» è un intervallo; un riquadro di tolleranza («posizione ø0,2 B C») non è una quota.

  | Nel disegno | Cella |
  |---|---|
  | lo stesso valore | OK «Letto nel disegno: figura 2, pag. 6: spigoli 0,1-0,6 mm.» |
  | un altro valore | Warning «Nel disegno si legge altro: figura 2, pag. 6: …» |
  | il valore non si legge | Warning «Guardato: figura 2, pag. 6; il valore non si legge: guardalo sul PDF.» |
  | PDF non trovato, S3 o modello non rispondono, tempo finito | Warning come senza disegni |
- **Valori da controllare (EJ200):** con «Il manuale non basta» la cella aggiunge fino a 3 valori della
  descrizione con la loro grandezza («Valori da controllare: rugosità 1,6 Ra.»): quelli che i
  documenti non scrivono o, se ci sono tutti, tutti. Con due limiti: «altezza min 0,75 max 6,5 mm».
- **Un'altra issue (EJ200):** un punto della nota che dice solo che la issue citata non è quella
  caricata («Revisione -09 non presente») non fa Warning: lo dice già la riga della fonte.
  Il modello lo sa prima di giudicare: confronta la descrizione con la issue caricata e cerca il passo
  della stessa lavorazione, anche se il paragrafo ha un altro numero. Se il passo non c'è, il Warning resta.
- **I due lati di un Error:** con `contraddetto` il modello scrive anche `cycle_says` e `manual_says`
  (15 parole l'uno). La cella dice «Nel ciclo: … Nel manuale: … (documento, pag. N, passo N).» (il
  passo solo negli EJ200); spiegazione e frase del manuale restano nel report. Se manca un lato la
  cella è quella di prima («Il manuale dice altro. …»). Vale per tutti i cicli.
- **La marcatura (EJ200)** (`checks/marking.py`, senza modello): un'operazione «MARCARE …» si
  confronta con la RDR citata. Il numero da marcare deve essere quello scritto a pagina 1 della RDR
  e la RDR deve dire «Parts to be marked with RDR No»: Yes (risposta sola o casella
  segnata, sulla stessa riga o in righe con solo la risposta: il «No» di un'altra domanda non conta). Se nel
  testo non c'è, o dice No, si guarda la riga nel PDF originale (`EJ200_ORIGINALS`): il modulo è un
  Excel e il testo dell'ingestion può mettere la risposta lontano dalla domanda.

  | La RDR | Colonna Op. | Colonna Task Code |
  |---|---|---|
  | numero uguale, Yes | CORRETTO con le pagine; altezza e profondità restano in «Da guardare a mano» | CORRETTO «La RDR chiede la marcatura: YES (pag. N).» |
  | numero diverso | ERRATO `MARCATURA_NUMERO_DIVERSO` | come prima |
  | numero uguale, No | WARNING `MARCATURA_NON_RICHIESTA` | WARNING `MARCATURA_NON_RICHIESTA` «La RDR dice di non marcare il pezzo: NO (pag. N).» |
  | numero uguale, risposta che non si legge | come prima (N/A «Già segnalato») | WARNING `MARCATURA_NON_LETTA` «… non si legge: guardala sul PDF.» |
  | RDR o numero che non si leggono | come prima (N/A «Già segnalato») | come prima |

  La colonna Task Code segue la RDR solo se ogni codice che manca sta in un altro documento, in un punto
  che parla di marcatura; se no resta il Warning sui codici. Il report dice sempre quali codici sono.

  Il numero diverso si riconosce dalla forma del codice della RDR (stesse lettere e cifre, con una
  cifra in più o in meno); un numero dopo «P/N» o «S/N» non conta. Un ERRATO del modello resta.
- **La SD (EJ200):** la riga che dice solo «riparazione secondo SD …» non va al modello: il numero si
  cerca nei documenti citati. C'è = CORRETTO; non c'è = WARNING «Il numero della SD (…) non è
  scritto in …: controlla che sia giusto.»
- **Conferma degli ERRATO:** ogni `CONTRADDIZIONE` si rifà con `confirm_contradiction` (2)
  sessioni; resta ERRATO solo se tutte la ritrovano, se no WARNING `GIUDIZIO_INSTABILE` (o
  `ERRORE_TECNICO`).
- **Le lingue viste dal modello:** per le operazioni in due lingue una sessione corta, senza
  manuale (fino a 8 operazioni, `language_batch_size`), cerca una **negazione** in una lingua
  sola o un **limite** al contrario; il codice ritrova la differenza nelle parole copiate e la
  conferma. Esito ERRATO `INCOERENZA_LINGUE`.
- **Solo italiano** (`agent.italian_only`, spenta; variante `solo_italiano`): una misura per
  EJ200, non un modo di lavorare.

### 6.6 `dr_recommendation`: la DR permette la riparazione

Solo DR, **bloccante**, regole della v1.

| Situazione | Esito | Gli altri controlli |
|---|---|---|
| nessun serial number (né dato, né dalla stampa, né dal numero del DR) | WARNING `DR_NON_VERIFICATA` | avanti; la procedura DR si cerca col numero «D.R. CASE #» |
| nessuna recommendation per il serial | ERRATO `DR_NESSUNA_CORRISPONDENZA` | fermi |
| più recommendation e una senza condition | WARNING `RIFERIMENTO_AMBIGUO` | fermi |
| una sola recommendation | vale per qualunque condition | |
| condition data senza recommendation | ERRATO `DR_NESSUNA_CORRISPONDENZA` | fermi |
| `Repair` (anche insieme ad `Accept as is`) | CORRETTO | avanti, con task e procedura DR |
| `Reject` o `Accept as is` / `Use as is` | ERRATO `DR_NON_APPLICABILE` | fermi |
| condition non data: tutte `Repair` / diverse / nessuna `Repair` | CORRETTO / WARNING `DR_NON_VERIFICATA` / ERRATO `DR_NON_APPLICABILE` | avanti / avanti con le `Repair` / fermi |

Parole senza maiuscole, trattini e punto finale; condition come `1`, `"1,2"`, `"[1,2]"` o lista.
Quando il ciclo si ferma, il messaggio dice con quali condition lo stesso serial va riparato. Nel
frontend `Reject` e `Accept as is` sono un Info azzurro «Riparazione non prevista dal DR: …» e non
contano in `cycle_errors_count` (nel report restano ERRATO); `DR_NESSUNA_CORRISPONDENZA` resta un
Error.

### 6.7 `technical_sheet`: il cartellino operativo (DT), EJ200

**Quando:** la descrizione del ciclo contiene una parola di `washing_words` del profilo
(oggi `CLEANING`; con la lista vuota il lavaggio è spento). Il DT si
controlla per intero, come segue, e gli altri controlli del ciclo (fonti, task code, targhe,
descrizione) girano come sempre.

**Negli altri cicli** (riparazioni) il DT caricato si confronta solo
nell'**intestazione**, con le regole del cartiglio scritte sotto: ciclo, data, revisione,
descrizione e firme. Le righe (RN, P/N, data module) e il resto del DT non si guardano. L'OK dice cosa ha
confrontato: «Intestazione del DT uguale al ciclo: ciclo, data, descrizione. Il contenuto del DT non si
controlla.» (il suo testo però risponde agli avvisi sulla descrizione: «Il DT e la descrizione», sotto); se dell'intestazione non si legge niente: WARNING `CARTELLINO_NON_LETTO`. Un'operazione
senza DT caricato non ha esito, anche se lo cita: nella colonna DT «N/A». L'esito sta solo nella colonna
DT; gli altri controlli non cambiano, e senza DT caricati la risposta è la stessa di prima.

**Il cartellino operativo (DT)** è un PDF caricato dall'utente con il ciclo, uno per operazione
(`extract/technical_sheet.py`, `parse_technical_sheet`):

- l'operazione è il numero di tre cifre vicino alla parola `Operation` del cartiglio (non quello
  dopo un codice come «PG 100»); si collega all'operazione del ciclo con lo stesso numero;
- **le righe si leggono dalle celle** (`ingest/table_cells.py`, limite `read_cells`): il programma cerca le linee disegnate
  nel PDF e mette ogni carattere nella sua cella. Una riga per cella dei P/N, con la cella dell'RN e quella della scheda
  alla stessa altezza; una cella dell'RN unita vale per tutte le sue righe, una vuota continua dalla riga (o dalla pagina)
  sopra. Un codice che va a capo dopo un trattino si rimette insieme. La prima scheda e il primo data module della cella
  sono quelli della riga; le altre schede sono «seguita da» / «e a seguire» o alternative. Una riga può non avere data
  module (scheda scritta a parole) o avere solo il pezzo (DT di preservazione). Se la pagina non ha linee (una scansione) o
  le celle non hanno tutti i P/N e i data module del testo, si legge il testo, come segue. Una nota sotto la tabella, o
  in una cella larga come la tabella, non è una riga: i suoi codici non contano. Un P/N di un'altra forma (norme, numeri
  di catalogo) si legge solo nella cella dei P/N, fuori dalle parentesi;
- dal testo, una riga della tabella è riconosciuta dal suo **data module** (`E2-…`). RN (`RN-…`) e P/N si
  dividono tra le righe nell'ordine in cui sono scritti: ogni riga ne ha almeno uno, il più vicino
  possibile al suo data module (al massimo 12 righe di testo). I P/N si dividono prima per **cella**: in una
  cella vengono i P/N e poi gli U.I.N. tra parentesi, quindi un P/N dopo un U.I.N. è del pezzo sotto; la
  distanza serve solo se le celle non sono tante quante le righe. `METODO X` va al data module più vicino;
- un data module che va a capo resta l'inizio del codice (finisce con `-`) e si cerca come inizio;
- la **scheda** della riga è il «PG nnn» scritto sopra il data module;
- un pezzo può avere **due schede**: «PG100 seguita da PG115», oppure «è consentito utilizzare
  PG200» (anche «in alternativa», «oppure»). È una riga sola e conta la prima;
- P/N: `AB12345G01`, e per viti, dadi e cuscinetti `AB1234-567` o due lettere e sei cifre. Di un
  intervallo «Da … A …» si controllano il primo e l'ultimo;
- la tabella `Revision` (o «Modifiche») in fondo alla pagina non è fatta di pezzi: i suoi RN non
  contano;
- dal **cartiglio** (le righe prima della tabella dei pezzi; etichette su una riga e valori
  sulla riga sotto; vale il valore più frequente tra le pagine): il ciclo (*Router*, il primo
  codice con una cifra), la descrizione dell'operazione (*Operation Description*), la revisione
  («3 del gg/mm/aaaa», accanto a «Revision» o su un'altra riga del cartiglio; «Revision: 3 -
  gg/mm/aaaa»; la prima ha un trattino al posto del numero: «- del gg/mm/aaaa»), l'emissione (*Date*: l'ultima data di una delle due righe sotto l'etichetta) e le pagine con «ATTENZIONE» o «ATTENTION» in maiuscolo;
- il cartiglio può essere **in italiano**: «Numero Ciclo», «Descrizione operazione», «Operazione»,
  «Data emissione». Lì la data del DT è la **più recente della tabella «Modifiche»**
  (`gg-mm-aa` o `gg/mm/aaaa`), se no l'emissione; se le modifiche ci sono ma senza una data che
  si legge, la data non si confronta (WARNING `DT_REVISIONE_DA_GUARDARE`).

Se le caselle del cartiglio hanno i bordi, i valori si leggono da lì e il testo resta la riserva: etichetta e valore nella
stessa cella (inglese) o uno sotto l'altra (italiano, anche con l'etichetta su due righe). Dalle caselle si leggono anche
le **firme**: «Autore» e «Controllato», oppure *Compiler*, *Checker* e *Approver*. È firmata una casella con un nome o con
una figura (immagine, tratto a mano, timbro, campo firma).

**Il cartiglio** contro il ciclo, prima delle righe:

- *Router* diverso dal codice del ciclo della stampa: ERRATO `DT_ALTRO_CICLO`;
- la data del DT (la revisione o l'ultima modifica se c'è, se no l'emissione) deve essere **uguale** a quella
  scritta nel ciclo: la riga «D.T. gg-mm-aa» sopra l'operazione nella stampa
  (`technical_sheet_date`), se no una data subito dopo «DT» nella descrizione. Diversa: ERRATO
  `DT_DATA_DIVERSA`; se il ciclo non la scrive, non si confronta. Se la data della stampa è nella tabella *Revision* in
  fondo al DT, il messaggio lo dice: la casella in alto non è aggiornata;
- revisione (non la 0 né «-») non successiva all'emissione: WARNING `DT_REVISIONE_DA_GUARDARE`. Lo stesso se la data della
  revisione (o delle modifiche) non si legge, tranne quando la stampa ha la data dell'emissione: allora la data va
  bene e il CORRETTO dice «la data della revisione non si legge, quella della stampa è l'emissione»;
- descrizione del DT senza parole in comune (di almeno 4 lettere) con quella dell'operazione:
  WARNING `DT_DESCRIZIONE_DA_GUARDARE`;
- una casella delle firme vuota: ERRATO `DT_SENZA_FIRMA`, con il nome della casella. Se le caselle non si leggono (una
  scansione) non si dice niente; se ci sono tutte il CORRETTO dice «firme presenti»;
- scritte «ATTENZIONE»: non sono un problema, il CORRETTO le dice con le pagine.

**Il DT contro l'operazione del ciclo** (solo nel lavaggio; non serve la conoscenza):

- gli **RN** della voce «Task» sotto l'operazione devono essere nella tabella del DT (la issue non
  conta): se no ERRATO `RN_DEL_CICLO_ASSENTE_NEL_DT`. Se il DT ha un RN uguale tranne una cifra, il messaggio lo dice
  («cambia una sola cifra»). Un RN del DT che l'operazione non cita, né in «Task» né nel testo: WARNING
  `RN_DEL_DT_ASSENTE_NEL_CICLO` (contano gli RN dei pezzi, non quello nominato in una nota). Se l'operazione non cita RN in «Task», non si confronta;
- la **scheda** di ogni riga deve essere quella della riga «SCHEDA» dell'operazione (lo spazio non
  conta) o una nominata nel suo testo: se no ERRATO `SCHEDA_DIVERSA_DAL_DT`. Senza la riga
  «SCHEDA» valgono quelle del testo; se non ce ne sono, non si confronta. La seconda scheda di un
  pezzo non si confronta: il CORRETTO la dice («Riga 3 (pag. 2): PG100 seguita da PG115.»). Al contrario, una
  scheda nominata nel testo dell'operazione che non è in nessuna riga del DT (nemmeno come seconda o in alternativa)
  è un WARNING `SCHEDA_DEL_CICLO_ASSENTE_NEL_DT`.

L'esito dice anche cosa è uguale: «DT uguale al ciclo: ciclo, data, descrizione, RN, scheda.».

**Il controllo** (`checks/technical_sheet.py`), per ogni riga:

1. l'RN deve essere nella conoscenza EJ200 (vale l'issue più recente); se no WARNING
   `FONTE_ASSENTE` o `RIFERIMENTO_AMBIGUO`;
2. il **P/N** deve essere nell'RN: se no ERRATO `PN_ASSENTE_NELL_RN`. Va bene anche in un elenco («G01/G02»,
   «G01, G02», «G01/02»), in un intervallo («P01 TO P05» ha anche il P03), con una nota tra parentesi in mezzo o spezzato
   da uno spazio o da un a capo della tabella (`<BR>`);
3. il **data module** deve essere sotto **«Cleaning Procedure»** dell'RN: se no WARNING
   `DATA_MODULE_ASSENTE_NELL_RN`. Il messaggio dice i due codici («il DT scrive …, l'RN …
   scrive …»), se è altrove nell'RN o se nell'RN non si trova il titolo. Se la cella ne ha più di uno conta il primo: gli
   altri sono della scheda dopo o di quella in alternativa. La sezione va dal titolo («Cleaning», «1 Cleaning
   Procedure», anche con il testo sulla stessa riga o in una cella di tabella) al titolo dopo:
   un'altra «… Procedure» (fino a tre parole con la maiuscola) o un numero più alto; al massimo
   80 righe;
4. se l'RN non li ha, si seguono gli **RN a cui rimanda** (fino a 3 salti, 10 documenti) e il
   messaggio dice il percorso («trovato in RN-A → RN-B»);
5. due RN e due P/N nella stessa riga vanno **a coppie** (il primo con il primo); un RN solo vale
   per tutti i P/N. Se una riga ha più RN e una non è nella conoscenza, un P/N o un data module che non si trova nelle
   altre può essere lì: resta solo il WARNING della RN che manca (a coppie no: si sa quale RN deve avere il P/N).

6. **i valori dell'RN nel DT**: un valore con l'unità (tempi, temperature, misure) scritto sotto «Cleaning Procedure»
   dell'RN, nella sezione del data module della riga, deve essere nel DT o nel testo dell'operazione: se no WARNING
   `VALORE_RN_ASSENTE_NEL_DT`, con al più 3 valori. Se non si vede dove finisce la sezione non si dice niente. Le parole
   senza un valore (panno, spazzola) non si confrontano.

Una riga senza data module (scheda a parole) si confronta solo per RN e P/N. Lo stesso una riga che ripete il P/N di
quella sopra con un «LAVAGGIO ALTERNATIVO»: la sua scheda e il suo data module non sono quelli dell'operazione, e l'OK lo
dice («Riga 2 (pag. 1): lavaggio alternativo con PG232, non si confronta.»). Una riga **senza RN né scheda**
(preservazione: «imbustare il particolare») non si confronta con gli RN: restano ciclo, data e descrizione, e il CORRETTO
dice «Righe 1-2: senza RN né scheda, i P/N non si confrontano.».

**Il file del data module** (`dm_files`; il metodo e il motore solo nel lavaggio, i valori in tutti i cicli, vedi sotto; `extract/data_module.py`), se l'utente lo carica: il suo
codice è quello accanto a «DMC:» (se non si legge, quello scritto su più pagine) e si collega alle righe del DT che lo
citano (un codice spezzato vale come inizio), anche come secondo data module della cella. Per quelle righe deve avere il `METODO` scritto nel DT (se il file non
scrive nessun metodo non si confronta, e nemmeno per il secondo data module della cella) e lo stesso motore e versione («Effectivity: motore, versione» contro «Motore / Versione» del cartiglio): se no WARNING
`DATA_MODULE_DA_GUARDARE`. Se torna, il CORRETTO dice «File del data module controllato: …». Non caricato: nessun
avviso. Un file che né il ciclo né un DT citano, che non si legge o senza codice è una riga di `_pipeline_errors` («Data module
2 di 3: non lo citano né il ciclo né un DT caricato.»). Nel lavaggio passi, tempi e temperature non si confrontano: la
stampa dice solo «come indicato nel D.T.». Resta in memoria, non si ingestiona.

**Il DT e la descrizione** (tutti i cicli con un DT caricato; `checks/missing_details.py`): prima di dare un WARNING sulla
descrizione si guarda il DT dell'operazione.

- Un valore, un codice o un materiale che i documenti non dicono (`DETTAGLIO_NON_TROVATO`) ma il testo del DT sì: CORRETTO
  «Scritto nel DT: …».
- «Il manuale non basta» con tutti i valori della descrizione scritti nel DT: CORRETTO, con gli stessi valori.
- **Il data module** (`dm_files`, o un data module caricato in `doc_files`) che l'operazione o il suo DT citano vale come il
  DT: «Scritto nel data module: …». Vale anche per i limiti della marcatura, che la RDR non scrive («profondità max 0,15
  mm»): con il file caricato non sono più «Da guardare a mano». Se il file non ha il valore, l'avviso resta.
- Un valore che non è in nessun testo si cerca nei disegni: prima quelli del manuale (6.5), poi le pagine del DT con una
  figura, al massimo 3 per DT (una chiamata al modello per pagina, la stessa pagina una volta sola). Trovato: «Letto nel
  disegno: figura 5 del DT, pag. 2: …». Un valore diverso letto lì non si segnala: può essere un altro punto del pezzo.
- La figura citata dal ciclo è nominata nel DT: niente WARNING `FIGURA_DIVERSA`.

**Ciclo fermo senza DT** (`stop_without_sheets` nel profilo, spento): in un lavaggio, se manca il DT di un'operazione che lo
cita, gli altri controlli non partono (0 $) e il riquadro in alto dice «Validazione fermata: DT da caricare con il ciclo,
operazioni 020, 030.».

Un esito per operazione: CORRETTO «Lavaggio: controllati cartellino, RN e data module. N
righe: …», con le prove (RN, pagina, riga); altrimenti il motivo più grave (ciclo, data, RN, scheda, P/N, firma, data
module, poi i dubbi del cartiglio e la fonte) e tutti i problemi; lo stesso problema su più righe si
dice una volta («Righe 1-28: …»). Operazione che nella stampa non cita un DT (né «D.T.» sopra il
numero né nel testo), quando altre lo citano: N/A. Operazione senza cartellino: WARNING
`CARTELLINO_MANCANTE` «Manca il cartellino operativo (DT) di questa operazione: caricalo insieme
al ciclo.». Cartellino senza righe lette: WARNING `CARTELLINO_NON_LETTO`. Un cartellino che non si
legge (anche un .docx: non ferma la validazione) o la cui operazione non è nel ciclo diventa una
riga di `_pipeline_errors` («Cartellino 2 di 3 non letto: non è un PDF né un'immagine (JPEG,
PNG).», «Cartellino 2 di 3: l'operazione 090 non è nel ciclo.»), mai con il nome del file. Il
DT non va nella conoscenza e non passa dall'ingestion: resta in memoria durante la
validazione. Gli RN sono nella conoscenza EJ200 o si
caricano con il ciclo (10.5). Il confronto non usa il modello (0 $); lo usano
solo le scansioni e i disegni del DT.

---

## 7. Esiti e motivi

| Esito | Motivo | Quando |
|---|---|---|
| **CORRETTO** | `VERIFICATO` | verificato, con una prova |
| **ERRATO** | `CONTRADDIZIONE` | il manuale dice altro (confermata) |
| | `INCOERENZA_LINGUE` | le due lingue dicono cose diverse |
| | `LIMITE_CONTRO_CITAZIONE` | la riga citata ha il limite al contrario |
| | `TASK_INESISTENTE`, `TASK_DIVERSO_DALLA_TESTATA` | task che non c'è / diverso dalla testata |
| | `MACCHINA_NON_ATTIVA`, `MACCHINE_DIVERSE` | targa non attiva / due targhe |
| | `SCHEDA_INESISTENTE`, `SCHEDA_ALTRO_MOTORE`, `SCHEDA_MATERIALE_DIVERSO` | scheda non coerente |
| | `DR_NON_APPLICABILE`, `DR_NESSUNA_CORRISPONDENZA`, `DR_DIVERSO` | DR |
| | `PN_ASSENTE_NELL_RN` | lavaggio: il P/N del cartellino non è nell'RN |
| | `DT_ALTRO_CICLO`, `DT_DATA_DIVERSA` | il DT è di un altro ciclo / la data scritta nell'operazione non è quella del DT |
| | `RN_DEL_CICLO_ASSENTE_NEL_DT`, `SCHEDA_DIVERSA_DAL_DT` | lavaggio: un RN della voce «Task» non è nel DT / la scheda del DT non è quella dell'operazione |
| | `DT_SENZA_FIRMA` | il DT ha una casella delle firme vuota |
| | `MARCATURA_NUMERO_DIVERSO` | EJ200: il numero da marcare non è quello della RDR |
| **WARNING** | `FONTE_ASSENTE` | documento, task, targa o scheda non nella conoscenza |
| | `EVIDENZA_NON_TROVATA` | il testo non basta per decidere |
| | `TARGA_SCONOSCIUTA` | targa né nei dati TM né tra le attive |
| | `VERSIONE_DIVERSA`, `PUBBLICAZIONE_PARZIALE`, `RIFERIMENTO_AMBIGUO`, `DATO_INCERTO` | problemi della fonte |
| | `CITAZIONE_NON_VERIFICATA`, `GIUDIZIO_INSTABILE` | citazione non ritrovata / conferma smentita |
| | `DR_NON_VERIFICATA` | mancano serial o condition |
| | `SCHEDA_FORSE_MANCANTE`, `SCHEDA_TIPO_DA_GUARDARE` | scheda mancante / locale contro intera |
| | `LINGUE_DA_GUARDARE`, `RIMANDO_DA_GUARDARE` | punto dell'elenco diverso / rimando sbagliato |
| | `METODO_DIVERSO_DALLA_TESTATA` | «METODO n» dell'operazione diverso da quello in testata |
| | `MANUALE_DIVERSO_DALLA_FONTE` | MOS e DR: l'operazione cita un manuale diverso da quello del ciclo |
| | `DETTAGLIO_NON_TROVATO` | EJ200: numero, limite, materiale o codice della descrizione non nei documenti |
| | `FIGURA_DIVERSA` | EJ200: ciclo e documento citano figure con numeri diversi, e nient'altro |
| | `CODICE_IN_ALTRO_DOCUMENTO` | EJ200: codice non nel documento citato, ma in un'altra pubblicazione |
| | `CODICE_NON_NELLA_RN`, `RN_PER_ALTRO_PN` | EJ200: codice non nella RN che l'operazione nomina / nessuna RN del ciclo ha il P/N della stampa |
| | `MARCATURA_NON_RICHIESTA` | EJ200: il ciclo marca il pezzo, la RDR dice di no |
| | `MARCATURA_NON_LETTA` | EJ200: non si legge se la RDR chiede la marcatura |
| | `ESTRAZIONE_NON_CONFERMATA` | valore non trovato nel PDF |
| | `DATA_MODULE_ASSENTE_NELL_RN` | lavaggio: data module non sotto «Cleaning Procedure» |
| | `DATA_MODULE_DA_GUARDARE` | lavaggio: il file del data module caricato non ha il METODO del DT (ne scrive altri), o è di un altro motore o versione |
| | `RN_DEL_DT_ASSENTE_NEL_CICLO`, `SCHEDA_DEL_CICLO_ASSENTE_NEL_DT` | lavaggio: un RN del DT che l'operazione non cita / una scheda nominata nel testo dell'operazione che nel DT non c'è |
| | `VALORE_RN_ASSENTE_NEL_DT` | lavaggio: un valore del «Cleaning Procedure» dell'RN non è né nel DT né nell'operazione |
| | `CARTELLINO_MANCANTE`, `CARTELLINO_NON_LETTO` | lavaggio: cartellino non caricato / senza righe lette; riparazione: intestazione non letta |
| | `DT_REVISIONE_DA_GUARDARE`, `DT_DESCRIZIONE_DA_GUARDARE` | cartiglio del DT: revisione non dopo l'emissione o non letta / descrizione diversa |
| | `BUDGET_ESAURITO`, `ERRORE_TECNICO`, `BLOCCATO_A_MONTE` | passi finiti, guasto, ciclo fermato dal DR |
| **N/A** | `CAMPO_ASSENTE`, `FUORI_TEMA`, `GIA_SEGNALATO` | campo che manca / niente da confrontare / già detto |
| | `ESCLUSO_DA_REGOLA`, `NON_VERIFICATO_PER_PROFILO`, `CONTROLLO_SPENTO` | regola, profilo, configurazione |
| | `SECONDO_MANUALE_ASSENTE` | EJ200: seconda riga `OEM:` del piè di pagina, documento non caricato |
| | `CODICI_DELLA_MARCATURA` | EJ200: solo nei report del 22 e 23-12 (oggi è `VERIFICATO`) |

**Due tipi di WARNING** (`warning_kind`): **`[non controllabile]`** (`FONTE_ASSENTE`,
`EVIDENZA_NON_TROVATA`, `PUBBLICAZIONE_PARZIALE`, `DR_NON_VERIFICATA`, `BUDGET_ESAURITO`,
`ERRORE_TECNICO`, `CARTELLINO_MANCANTE`, `CARTELLINO_NON_LETTO`: di solito manca un documento) e **`[da guardare]`** (tutti gli altri). Si
mostrano `[da guardare]` anche (`shown_kind`): il fuori tema prudente, la fonte EJ200 a un
carattere da un codice del catalogo e il task code con la sola sezione.
Un Warning sulla descrizione dice anche **dove guardare**: «Da guardare in …, pag. 4.» (il primo punto del manuale letto; nei
cicli EJ200 anche paragrafo e passo), se il testo non dice già una pagina e il punto si conosce. La frase del manuale di un
ERRATO ha la pagina invece della riga.

---

## 8. Stato e conteggi

- **Stato:** `bloccato` (un bloccante è fallito), `parziale` (`ERRORE_TECNICO`,
  `BUDGET_ESAURITO`, errore della pipeline), altrimenti `completo`.
- **Conteggi:** totale, corretti, warning (`da_guardare`, `non_controllabili`), errati, N/A, quota
  di errori (errati / righe non N/A).
- **Metadati:** id, data, nome e SHA-256 del PDF, profilo, selettori DR, versione della
  conoscenza, modello, impronta dei prompt, versione della v2.
- **Tempi** (`ingest`, `extract`, `checks`, `total`; le tornate di sessioni `sessions_first`,
  `sessions_search`, `sessions_confirm`) e **consumi** (token, cache, costo, passi, sessioni).

---

## 9. Il modello

**Dove:** Claude Haiku su **Amazon Bedrock** (`eu-south-1`, profilo `eu.`; l'id è in
`data/settings.yaml` sul PC e nel secret in QA). Il codice parla con la porta `AgentSession`
(`agent/session.py`).

**Come si chiama** (`agent/direct_session.py`): API Messages di Bedrock con `invoke_model` di
boto3. Read e Grep li esegue la v2 con le regole GRASP; la risposta arriva con lo strumento
`StructuredOutput`. Cache su istruzioni, strumenti e storia. Costo dai token
(`direct_input_price`, `direct_output_price`). Un errore dice tipo, codice AWS e causa, mai il
messaggio. Prova dell'accesso: `eval chiamata-diretta`.

**Ogni sessione è isolata:** solo **Read** e **Grep** sui file ammessi (nelle sessioni in linea
nessun tool), schema JSON chiuso, nessuna chat salvata.

**In linea o con ricerca:** testo fino a `inline_max_lines` (150) righe → nel messaggio, al
massimo 3 passi; altrimenti il modello usa Grep e Read, al massimo 10 passi.

**GRASP** (`agent/tool_policy.py`): Read solo su un file ammesso e con `limit` ≤ 40; Grep solo su
file ammessi, contesto ≤ 10 righe, espressione ≤ 200 caratteri; ogni altro tool rifiutato. Una
ricerca con una ripetizione dentro un'altra (`(a+)+`) si rifiuta: potrebbe non finire mai.

**Il prompt** (`prompts/operation_check.md`): il modello è un verificatore; risponde `coerente`,
`contraddetto`, `non_verificabile` («nel dubbio») o `fuori_tema`; un'informazione assente non è
una contraddizione; per `coerente` e `contraddetto` almeno una citazione (file, riga, testo
copiato). Nella domanda ci sono già i fatti risolti dal codice (sezioni, funzione della macchina,
trattamento della scheda) e «almeno N» contro «più di N» non è un errore.

**Le citazioni** (`verdict/citations.py`): il codice riapre il file e cerca il testo (almeno 8
caratteri) entro `citation_window` (3) righe. **La spiegazione** si pulisce
(`agent/prompt.clean_rationale`): pezzi della chiamata allo strumento tagliati, percorsi ridotti
al nome del file.

**Esecuzione** (`agent/runner.py`): 12 sessioni insieme per ciclo; un guasto si riprova 2 volte
(attesa che raddoppia, più un po' di caso; mai se finirebbe oltre il tempo del ciclo), un output storto 1; 90 s per sessione, anche per la chiamata
a Bedrock; 480 s per tutta la richiesta, contati da quando comincia la lettura dei file (poi si chiude con quello che c'è).
Con le scansioni la lettura si ferma prima: ai controlli restano circa 120 s (metà del tempo, se il massimo
è sotto i 240), e una nota dice quali file non ha letto. `agent.max_sessions` mette un massimo alle sessioni di un ciclo: le
operazioni oltre il massimo escono WARNING `ERRORE_TECNICO`. Ragionamento `low` nei controlli, `high` nella lettura.

**Transcript:** solo con `save_transcripts: true` (esperimenti), mai per EJ200; nel servizio spenti.

---

## 10. La conoscenza

### 10.1 Da dove arriva

La pubblica l'ingestion su S3:

```
<prefisso>/knowledge/civil/current.json     {"version": "...", "path": "v/<versione>/"}
<prefisso>/knowledge/civil/v/<versione>/    manifest.json, documents/*.md, tasks.json, machine_tags.json,
                                            process_sheets.json, dr_recommendations.json, uncertainty.json
<prefisso>/knowledge/ej200/v/<versione>/    catalog.json, uncertainty.json, testi
```

| File | Cosa c'è |
|---|---|
| `manifest.json` | un documento per voce: `key`, `file`, `lines`, `version`, `code`, `kind` (`SPM`, `DR_PROC`…) |
| `documents/*.md` | il testo a righe; `<!-- page N -->` segna la pagina |
| `tasks.json` | dove sta ogni task: `manual` (= `key`), `line_start`, `line_end` |
| `machine_tags.json` | targhe con la funzione |
| `process_sheets.json` | schede con edizione, trattamento, famiglie di motore |
| `dr_recommendations.json` | serial, condition, procedura, riferimento, task |
| `uncertainty.json` | voci incerte con il motivo (`checks/uncertainty.py`): i dubbi veri danno WARNING `DATO_INCERTO`; incompleti e doppioni diversi solo una nota, e da loro non nasce un ERRATO |
| `catalog.json` (EJ200) | una voce per issue; il testo in `<document_id>/<content_hash>.md` |

### 10.2 Come la legge la v2 (`kb/`)

- **Porta** (`kb/port.py`) con tre adattatori, provati da `tests/test_kb_contract.py`: cartella
  locale (`kb/local.py`), pubblicata (`kb/published.py`), EJ200 (`kb/ej200.py`).
- **Pubblicata:** all'avvio scarica la versione di `current.json`; ogni **5 minuti** rilegge il
  puntatore e passa a una versione nuova **valida** senza riavvio (tiene le ultime 3). Civile non
  valida all'avvio: il servizio **non parte** e dice il file. EJ200 non valida: si spegne solo
  EJ200 (503), MOS e DR partono.
- **EJ200:** catalogo e testi da S3 con cache. La issue nel `code` si toglie; senza issue citata
  vale la più recente; un nome si cerca anche con solo lettere e cifre (`RN 100` = `RN-100`).
  **La conoscenza EJ200 non resta mai sul PC:** i testi si scrivono in `KNOWLEDGE_WORKDIR/ej200`
  solo durante una validazione EJ200 e si cancellano dopo, all'avvio e all'uscita.
- **Fotografia** (`evaluation/snapshot.py`): copia locale datata, letta con lo stesso codice.

### 10.3 Regole di ricerca

| Domanda | Regola |
|---|---|
| quale documento per un nome | il pubblicato più recente; più pubblicazioni diverse = ambiguo |
| dove cercare un task | manuali delle fonti con la stessa riparazione; se nessuna, tutte |
| task del capitolo 70 | prima l'SPM; mai in un manuale del motore o in un DR (lì è un rimando); un task 70 che l'indice mette in un manuale del motore si toglie |
| testo di un task SPM per il modello | il task e i fratelli vicini nello stesso documento, finché il testo resta entro 120 righe e l'operazione nel messaggio |
| task che l'indice non ha | nel testo (`kb/task_text.py`) |
| codice sbagliato o documento mancante | sbagliato solo se non c'è da nessuna parte e ci sono i fratelli |

### 10.4 Il formato, con esempi inventati

La forma è quella vera, i valori no (`tests/test_e2e_formato_reale.py`). Di `current.json` si
usano solo `version` e `path`.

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

### 10.5 I documenti caricati con il ciclo (`ingest/uploaded.py`, `kb/uploaded.py`)

Solo EJ200. Chi carica RN, RI, RDR (o data module) nel campo `doc_files` fa una validazione che usa
**solo quei file**: niente documenti ingestionati, nemmeno come riserva. Senza file tutto è come
prima. Targhe e macchine non cambiano.

- **Lettura**, pagina per pagina: il testo con PDFium (0 $); le pagine scansionate con
  `agent.transcribe_model` e un prompt per i manuali (al massimo 150 in tutto). Una pagina è una scansione
  se non ha testo, o se un'immagine la copre e il testo è poco. Le righe delle tabelle si scrivono anche
  come `| cella | cella |`, dalle linee del PDF. In tutto al massimo 240 secondi, tolti dal tempo
  massimo della validazione: le pagine che non fanno in tempo restano fuori e si dice quali.
- **Riconoscimento:** tipo, codice e issue dalla testata, mai dal nome del file. Il codice del
  documento è quello in testata, ripetuto sulle pagine; quelli nel testo sono citazioni. Due codici alla
  pari: non riconosciuto.
- **Regole:** come 10.3. Stesso file due volte: una volta sola. Stesso codice e issue con testo diverso:
  `DATO_INCERTO`. Un'altra issue: lo dice la riga della fonte.
- **Note** nel riquadro in alto, al massimo due: «Documenti da caricare con il ciclo: …» (fonti, RN scritte
  nelle operazioni o nei DT, data module della marcatura; con i file caricati ma non citati) e
  «Documenti caricati con un problema: 2 di 5 non letto (…)». Una RN citata solo da un'altra RN non si
  chiede, e nemmeno il manuale OEM: lo dice già la riga della sua fonte.
- **Dove stanno:** PDF in memoria; i testi in una cartella di quella validazione dentro
  `KNOWLEDGE_WORKDIR/ej200/caricati`, tolta alla fine anche dopo un errore. Il testo dei documenti letti
  resta in memoria un'ora (40 documenti), così rilanciare non li rilegge. Disegni e caselle
  si guardano nel PDF caricato. Nei log tipo, pagine, tempi e impronta.
- La versione della conoscenza nel report è `caricati-<impronta>`: altri file, altra validazione.

## 11. Le macchine attive

Da **Redshift**, come la v1: la tabella della v1 (prima colonna la targa, filtro
`work_center_usage_cd = 'TO'`). La tabella si trova nel codice della v1 (`find_in_v1`: il primo
`FROM` della query che contiene `work_center_usage_cd`). La v2 legge tutto l'elenco alla prima
targa da controllare e lo rilegge ogni 15 minuti (`MACHINES_TTL_S`).

| `MACHINES_SOURCE` | Come | Dove |
|---|---|---|
| `diretta` | `redshift_connector` con il secret della v1 (host, porta, utente, password), `REDSHIFT_DATABASE`, `MACHINES_QUERY` (o `REDSHIFT_TABLE`); 20 s per collegarsi; con `REDSHIFT_HOST`/`REDSHIFT_PORT` un altro host con le stesse credenziali; `REDSHIFT_SSL=no` senza SSL | **servizio**; sul PC con l'host di DBeaver |
| `data_api` | Redshift Data API; 60 s in tutto, poi la query si ferma (se il ruolo ha `redshift-data:CancelStatement`) | alternativa |
| `file` | `MACHINES_FILE`: lista di targhe o `{"active": [...]}` | **PC**: il file lo scrive `macchine` |
| `nessuna` | ogni targa N/A `CONTROLLO_SPENTO` | solo se manca il file |

**Redshift che non risponde:** la v1 salta il controllo senza dirlo; la v2 dà WARNING «Elenco
delle macchine attive non raggiungibile (Redshift): riprovare più tardi.» Si riprova dopo 60
secondi; intanto ogni targa esce subito WARNING.

**Nel log** (mai host, utente né nomi dei secret): all'avvio `Macchine attive da: …` (Redshift
diretto con l'host del secret o dato a parte, con o senza SSL; Data API; file; nessuna); poi
`Macchine attive: N lette in X s` oppure `Macchine attive non lette dopo X s: motivo` (con
`diretta` anche porta e SSL; «Server refuses SSL» vuol dire anche «il server chiude subito»:
Redshift in pausa o spento).

---

## 12. Impostazioni e profili

### 12.1 `config/settings.yaml`

Sul PC le impostazioni vere sono in `data/settings.yaml`. Nell'immagine c'è `config/settings.yaml`
(`model: haiku` segnaposto); modello e regioni arrivano dal secret (`CV_BEDROCK_MODEL_ID`,
`CV_BEDROCK_REGION`, `CV_TRANSCRIBE_MODEL_ID`), che vincono sul file. Un errore dice file e campo;
le chiavi delle prove finite (`RETIRED_AGENT_KEYS`) si ignorano con un avviso.

| Voce | Base | Cosa fa |
|---|---|---|
| `agent.model` | `haiku` | id del modello o del profilo Bedrock |
| `agent.effort` / `extraction_effort` | `low` / `high` | ragionamento nei controlli / nella lettura |
| `agent.aws_region` | vuoto | regione Bedrock (vuoto = dell'ambiente) |
| `agent.transcribe_model`, `transcribe_concurrency` | vuoto, 4 | trascrizione di foto e scansioni; il numero è quante pagine vanno al modello insieme, su tutti i file (ciclo, DT, data module); per RN, RI e RDR caricate è il doppio, al massimo 16, su tutti i file |
| `agent.max_turns` / `inline_max_turns` / `extraction_max_turns` | 10 / 3 / 3 | passi massimi |
| `agent.concurrency` | 12 | sessioni insieme per ciclo |
| `agent.max_sessions` | vuoto | sessioni dei controlli in tutto per ciclo (limite di spesa); vuoto = nessun massimo |
| `agent.retries`, `retry_backoff_s`, `invalid_output_retries` | 2, 2.0, 1 | nuovi tentativi |
| `agent.session_timeout_s` / `extraction_timeout_s` / `validation_timeout_s` | 90 / 300 / 480 | tempi massimi: una sessione, la lettura del ciclo, tutta la richiesta |
| `agent.read_limit`, `read_window`, `read_before`, `grep_max_context` | 40, 30, 15, 10 | GRASP |
| `agent.inline_max_lines`, `citation_window` | 150, 3 | testo in linea, tolleranza delle citazioni |
| `agent.confirm_contradiction` | 2 | conferme per ogni ERRATO del modello |
| `agent.repeat_not_enough` | `true` | rifà una volta «il manuale non basta» |
| `agent.language_batch_size` | 8 | operazioni per sessione nel confronto delle lingue |
| `agent.compare_without_task` | `true` | confronto anche con il task citato che non c'è (6.5) |
| `agent.italian_only` | `false` | solo la parte italiana: la misura per EJ200 |
| `agent.direct_input_price`, `direct_output_price` | 0,10 e 0,50 | $ per milione di token |
| `agent.final_rules` | le cinque di 5.7 | regole finali |
| `agent.save_transcripts` | `false` | testo delle sessioni su disco |
| `paths.*` | `config/profiles`, `prompts`, `data/knowledge`, `runs` | cartelle; `paths.machines_file` le macchine |
| `module_check.*` | acceso, `[EJ200]` / `[GENX, LEAP]`, tre espressioni DR | «Modulo sbagliato» |

### 12.2 I profili (`config/profiles/`)

| | `mos` | `dr` | `ej200` |
|---|---|---|---|
| controlli | source, task_code, machine_tag, process_sheet, operation_description | gli stessi + `dr_recommendation` bloccante | come MOS + `technical_sheet` |
| punto non trovato (`missing_details_warning`) | — | — | sì: WARNING |
| lavaggio (`washing_words`) | — | — | `CLEANING` nella descrizione del ciclo: anche il cartellino per intero (6.7) |
| ciclo fermo senza DT (`stop_without_sheets`) | — | — | spento; acceso: un lavaggio senza un DT che serve si ferma (6.7) |
| serial e condition | no | sì, facoltativi | no |
| riferimenti | task | task | RDR, EF, RN: le pagine con i codici (o i documenti interi) |
| schede | controllate, esclusi `SWJ`, `SSS`, `SPS` | come MOS | N/A |
| limiti del file | PDF, 100 caratteri | come MOS | 20 MB, 60 pagine, `EJ200` |

---

## 13. Il servizio (API)

### 13.1 Avvio

Come la v1: `app_backend.py`, accanto al Dockerfile, ha rotte e avvio, con accesso, logger e
metriche di `chatbot_ai_sdk` e sessioni e feedback con `api_utils/ec2_to_s3.py` (S3: 5 s per
collegarsi, 20 s per leggere, 3 tentativi). Le altre parti sono in `src/cycle_validation/api/`
(`models.py`, `production.py`, `settings.py`, `services.py`, `auth.py`, `runner.py`,
`secret_loader.py`, `secret_check.py`). Il log è quello dell'SDK, con l'utente (`[sso: ...]`), al
livello `LOG_LEVEL` (INFO).

In locale `uv run uvicorn app_backend:app --port 8003`; nell'immagine `gunicorn app_backend:app`.
L'app si costruisce all'avvio del container (secret, configurazione, servizi) e la conoscenza si
scarica prima della prima richiesta (`✅ Knowledge loaded in N s`). Le variabili (13.6) si
controllano tutte prima: se qualcosa manca si elencano insieme, senza valori. Con `CV_ENV_SECRET`
le chiavi del secret diventano variabili, senza sovrascrivere quelle già impostate; un valore
`null` conta come mancante.

Con tutti i posti occupati (`API_MAX_WORKERS`) una validazione aspetta (`⏳ Validation waited N s
for a free slot`). Con `API_MAX_QUEUE` oltre quel numero in attesa si risponde subito 503 «riprova tra poco»; di base è
spento. Le risposte da 1000 byte in su escono compresse (gzip).

**Log di ogni validazione** (`api/runner.py`), tutte le righe con `Ciclo <impronta>:`:

| Riga | Cosa dice |
|---|---|
| `0/4 caricamento ricevuto` | profilo, peso, quanti cartellini e data module (se ci sono), quante altre validazioni in corso |
| `1/4 lettura del file` → `1/4 letto` | pagine, caratteri, pagine trascritte, tipo di modulo, secondi |
| `2/4 estrazione delle operazioni` → `2/4 estratte N operazioni` | per un DR anche serial sì/no e quante condition |
| `integrità`, `guasti tecnici` | solo se ce ne sono |
| `3/4 controlli` → `3/4 controlli finiti` | gli esiti contati (o `bloccato dal controllo ...`) |
| `   controllo X finito` | per ogni controllo del codice: righe, esiti, secondi, dove sono gli ERRATO |
| `   modello, tornata 1/2/3` | quante operazioni vanno al modello (con il manuale nel messaggio o con la ricerca, lingue, decise dal codice), quante si cercano in tutto il manuale e quante si rifanno, quante conferme |
| `   modello: N sessioni, al massimo K insieme` | all'inizio di ogni gruppo di sessioni |
| `   modello: op. X …` | per ogni sessione: giudizio (o stato e tipo di errore), secondi, tentativi, token, `finite d di N`; e i nuovi tentativi (`si riprova tra W s`, `risposta fuori schema`) |
| `   disegni dei manuali, pagine: …` | EJ200: quante pagine lette, e quante no perché PDF non trovato, S3 o modello non rispondono, tempo finito; poi `quote: …`, quante per grandezza |
| `4/4 fine` | stato, esiti, dove sono gli ERRATO e i WARNING, sessioni, costo, secondi; oppure `risultato riusato` |
| `FALLITA dopo N s` (WARNING) | il motivo (per gli errori imprevisti solo il tipo) |

Le righe rientrate servono a seguire una validazione lunga mentre gira: arrivano da
`cycle_validation/progress.py` (`reporting` all'inizio di `arun_validation`, `report` nei
controlli e nelle sessioni). All'avvio il log dice anche la configurazione (`Configurazione:
modello …, sessioni insieme …, tempi, nuovi tentativi, EJ200 acceso/spento`; l'ARN del profilo
non si scrive) e, la prima volta e a ogni versione nuova, `Catalogo EJ200 letto: versione V, N
voci`.

**Le chat** (il frontend non dice se un salvataggio non riesce): `Chat saved: cv_ej200, session=…,
messages=N, K KB`, `Chats listed: cv, N`, `Chat request refused: cv_ej200, POST, <campi o codice>`,
`Chat non lette, saltate: N su M`. Mai il nome della chat né l'utente.

Solo conteggi, esiti, controlli e numeri di operazione: vanno bene anche per EJ200. Mai il
testo degli errori del modello, delle citazioni o dei manuali.

### 13.2 Le rotte

Quelle che il frontend usa, come la v1: `civil` sotto `/cycle_validation` e `military` sotto
`/cycle_validation/ej200` (dati in `CycleValidationMemory/` e `CycleValidationMemory/EJ200/`).

| Civile, sotto `/cycle_validation` | Cosa fa |
|---|---|
| `GET /flow/start` | la prima domanda: «Devi validare un ciclo DR …?» |
| `POST /conversation` | `answer` sì/no, oppure `dr_serial_number` e `dr_condition`: `{"is_dr", "next_message"}` |
| `POST /upload` | `file`, `is_dr`, `dr_serial_number` e `dr_condition` facoltativi |
| `POST /sessions`, `GET /sessions/{username}`, `GET /sessions/{username}/{session_id}`, `DELETE /sessions/{session_id}` | chat su S3 (`ChatSessions/<sso>/`, copia in `ChatSessionsComplete/`) |
| `POST /feedback` | pollice su/giù, un oggetto S3 per voto in `Feedback/<sso>/` |
| `GET /health` | `{"status":"ok","code":200}`, senza login |

| EJ200, sotto `/cycle_validation/ej200` | Cosa fa |
|---|---|
| `GET /flow/start` | «Ok. Carica il ciclo EJ200.» |
| `POST /upload` | `file`; facoltativi `dt_files` (i cartellini operativi del ciclo, 6.7) e `dm_files` (i data module: contro i DT nel lavaggio, e per i valori della descrizione in tutti i cicli, 6.7). Facoltativo `doc_files` (RN, RI, RDR, 10.5). Ogni campo al massimo 80 file e 300 MB in tutto, 50 MB per file (413) |
| `POST /sessions`, `GET /sessions`, `GET /sessions/{session_id}`, `DELETE /sessions/{session_id}` | chat senza `username`. Il frontend chiede l'elenco con `GET /sessions/{username}`: se al posto dell'id c'è l'utente (il suo SSO, o solo cifre) risponde l'elenco. Vale anche `GET /sessions/{username}/{session_id}` |
| `POST /feedback` | `sessionId` e `vote` (`up`/`down`) |

In più `POST /validation` sotto tutti e due i prefissi (rotta unica del collega, non usata dal
frontend di oggi). Il proprietario delle chat è sempre l'SSO del token, anche se c'è `{username}`.
Per salvare una chat basta l'`id`: gli altri campi possono mancare (nome «Chat», date di adesso) e
quelli in più si tengono. Nell'elenco una chat che non si legge si salta, le altre restano.

### 13.3 La risposta

Ogni rotta dichiara il modello della risposta (`api/models.py`). Successo: `{"state":
"succeeded", "result": {"file_name", "payload", "error": null}, "error": null, "error_info":
null}`; EJ200 e `/validation` aggiungono `job_id` e `finished_at`. Su `POST /upload` civile, come
la v1, un errore imprevisto della validazione dà 200 con `"state": "failed"` e solo il tipo.

Errori nella forma della v1, `{"ok": false, "error": {"code": ..., "message": ...}}`:

| Codice | Quando |
|---|---|
| 400 | file vuoto |
| 401 | token mancante o non valido |
| 403 | utente non abilitato (`cv`/`cv_ej200`; sotto `/ej200` solo `cv_ej200`) o origine non ammessa |
| 404 | chat non trovata |
| 413 | file oltre `API_MAX_UPLOAD_MB` |
| 415 | non PDF né immagine, o immagine senza trascrittore |
| 422 | richiesta non valida, PDF rovinato (anche una sola pagina: il messaggio dice quale) o con password, «Modulo sbagliato» (solo civile / EJ200), un DT al posto del ciclo, nessuna operazione |
| 500 | errore imprevisto: solo «Errore interno.» (nel log solo il tipo) |
| 501 | cicli militari spenti |
| 503 | conoscenza, S3, permessi o login non raggiungibili; disco del servizio pieno; con `API_MAX_QUEUE`, troppe validazioni in attesa |

Al massimo 6 validazioni insieme (`API_MAX_WORKERS`), file fino a 50 MB. Le altre aspettano il turno con i
file su disco: si leggono in memoria solo quando c'è posto. Un file sbagliato (tipo, vuoto, troppo
grande) si rifiuta subito, senza fila. **Tempi massimi AWS** (`services/aws.py`): 5 s per collegarsi; una
risposta entro 20 s (S3, secret; 3 nuovi tentativi), 10 s (Redshift Data API, CloudWatch; 1), 90 s (una
pagina trascritta; 1). **Risultato già
calcolato:** stesso file, profilo, serial, condition, conoscenza, modello, prompt e versione →
stessi cartellini, stessi esiti subito e 0 $ (in memoria, 200 risultati per 6 ore; mai quelli con un guasto). Due richieste uguali insieme (un
doppio clic): la seconda aspetta la prima e non si paga due volte.

### 13.4 Il payload per il frontend (`report/legacy_payload.py`)

In alto: `cycleCode`, `cycleDescription`, `engineModel`, `operationType`, `repairCode`,
`cycle_errors_count`, `cycle_errors_count_perc`, `cycle_warnings_count` (le celle con un
Warning), `cycle_status`, `_pipeline_errors`, `profile`.
`_pipeline_errors` (riquadro «Pipeline issues», al massimo 3 righe di testo): prima «Validazione
fermata dal DR: le operazioni non si controllano.» se il DR ferma il ciclo; poi i guasti
(«Operazione 030: il modello non ha risposto in tempo. Rifare la validazione o guardare a mano.»,
o una riga «Controllo non finito su N operazioni»).

- `sources`: `repairCode`, `manual`, `task`, `section`, `sourceFeedback`. In `manual` la sigla del
  tipo davanti al codice («RDR · …», «SPM · …»; per esteso «Repair Instruction (RI) · …»,
  «Repair Note (RN) · …», «Manuale OEM · …», «Data Module · …»): dal `kind` della conoscenza, se
  no dalla sigla RDR, RN o EF della stampa, se no (solo EJ200) dalla forma del codice: `EF` + cifra
  = RI, `RN` = RN, `EJ-` + lettera e tre cifre = OEM, `E2` = data module. L'esito DR va nella riga della fonte che cita il DR (`DRCase`,
  `serialNumber`), se no in una riga in cima con il numero del DR; se il serial non l'ha scritto
  l'utente, il testo dice «Serial … preso dalla stampa (S/N).» o «… preso dal DR citato (un solo
  pezzo).»
- `operations`: `operationNumber`, `repairCode`, `operationDescription`, `targaCResp`,
  `taskCodeCited`, `scheda` (`tabNumber`, `task` = SP.ORIG. o `""` se non c'è, mai null: con null il frontend
  scrive «–»; `class`) e i feedback
  (`operationFeedback`, `targaCRespFeedback`, `taskCodeFeedback`, `schedaFeedback`). EJ200: in
  `taskCodeCited` i codici con i trattini del documento; quelli non trovati prendono i trattini
  dei trovati con la stessa forma; senza trovati, un data module `E2…` prende i suoi trattini
  soliti; se no restano come la stampa. Lo stesso Warning lungo nella
  stessa colonna si scrive intero la prima volta, poi «Come l'operazione 010.»; «Macchina attiva,
  ma non è nei dati delle targhe» si scrive sempre intero.
- Ciclo EJ200 con un esito `technical_sheet` (lavaggio, 6.7): in ogni operazione il campo in più
  `technicalDetail` (la colonna «Dettaglio tecnico (DT)» del frontend) con l'esito del
  cartellino; gli altri campi hanno i loro esiti. Lo stesso in una riparazione con DT caricati
  («N/A» dove il DT non c'è). Senza cartellini nelle riparazioni, e negli altri
  cicli, `technicalDetail` non c'è (il frontend scrive «—»).
- `operationDescription`: fino a circa 150 caratteri, fermata a fine frase o a fine parola, con
  ` …`, senza il punto iniziale delle righe vuote EJ200. I controlli leggono sempre il testo
  intero.

| Esito | Testo | Bollino |
|---|---|---|
| CORRETTO | `No errors found.`, poi «Trovato in <documento>, pag. N.» (al massimo due documenti; nei cicli EJ200 anche il titolo del paragrafo, «pag. 4, «2.1 Raccordatura»»: l'ultimo titolo markdown o paragrafo numerato prima della riga, al massimo 50 caratteri; e «passo 4» se il documento numera i passi, `step_at`), poi `Da guardare a mano: …` solo se la nota parla di un numero con la sua unità o di un limite che il manuale non scrive (`manual_note`: delle parti separate da «;» solo quelle; le altre note restano nel report); mai nella prima riga EJ200 senza targa, codici né scheda («riparazione secondo RI …») | OK verde |
| ERRATO | `Error found: <messaggio>` | Error rosso |
| WARNING | `Warning: [da guardare] …` o `Warning: [non controllabile] …` | Warning giallo |
| N/A per campo assente, blocco DR o scheda EJ200 | `N/A` | grigio |
| altro N/A | `N/A - <messaggio>` | Info azzurro |

**Il messaggio** (`report/messages.py`), in italiano, al massimo tre parti separate da uno spazio:

1. un **titolo** per motivo (`HEADLINES`: «Il manuale dice altro.», «Manca la scheda di
   processo.»…);
2. **il perché**, una frase sola entro 120 caratteri (`DETAIL_MAX`; 200 per la differenza
   di un ERRATO, `DIFFERENCE_MAX`, mai una frase che dice solo cosa corrisponde), fermata all'ultima virgola;
   dal modello la prima frase su cosa ha trovato, in un ERRATO quella con la differenza («ma»,
   «invece», «mentre»…), senza parentesi se è lunga; per un `DATO_INCERTO` anche il motivo («Il
   documento X è disponibile, ma: …»); per i codici EJ200 trovati altrove il testo intero, con
   tutti i codici; per una fonte EJ200 a un carattere da un codice
   del catalogo anche «Forse intendevi …?» (non se la stampa scrive lo stesso codice, anche
   senza la issue, in testata e in un'operazione o in due operazioni: allora manca il documento); per le «Verifiche in disaccordo» quante volte
   e la differenza trovata;
3. per gli ERRATO, **la prova**: `Manuale <documento>, riga N: «…»` (frase fino a 80 caratteri).

Una frase sola anche per: fonte che manca («Documento non caricato: controllo non fatto.», più il
«Forse intendevi …»), targa attiva senza dati («Macchina attiva, ma non è nei dati delle targhe:
controlla che sia giusta per questa operazione.»), fonte con un valore letto male («Un numero di
questo documento può essere letto male: controllalo sul PDF.»).

Senza titolo, solo la frase, quando il titolo la ripeterebbe: italiano contro inglese
(«Italiano e inglese con numeri diversi (…)»), le N/A senza sessione qui sopra («Prelievo e
identificazione del pezzo, …»), la scheda che non è nei dati («Scheda … non presente nei dati
delle schede di processo: controllo non possibile.»). Nel «Il manuale non basta» la frase del
modello non si mostra se ripete solo la descrizione («La descrizione …», «… è stata
confrontata») o dice solo cos'è il documento («Il documento X è un …»). Se i codici
dell'operazione EJ200 sono in un documento non citato, in coda c'è «I suoi codici (colonna Task
Code) non sono nei documenti citati: i limiti possono stare lì.».

Con `CV_TESTO_CELLE=intero` non si accorcia niente (serve un frontend che tagli la cella da
solo). Il testo intero resta sempre in `report.json`.

Intestazione nel frontend: «Validation Failed» con `state: failed`; «Completed with Errors» con
`cycle_errors_count` > 0 o `_pipeline_errors`; altrimenti «Validation Passed».

### 13.5 Chi è l'utente (`api/auth.py`)

Lo fa la libreria `chatbot_ai_sdk` 0.4.0rc2 `[auth]`, con tre middleware:

1. `ServiceAccessMiddleware`: permessi da `permissions.json` su S3 (riletto ogni 10 minuti; 503
   se non si legge). Entra chi ha `cv` o `cv_ej200`; sotto `/cycle_validation/ej200` solo
   `cv_ej200`; `all` ovunque;
2. `AuthMiddleware`: token dal cookie (401), `/health` pubblica, `Origin` = `FRONTEND_URL`;
3. `CORSMiddleware`: il frontend.

Le rotte leggono l'utente con `current_user`: l'SSO va nel percorso S3 di sessioni e feedback. I
test usano validatore e permessi finti (`tests/api_support.py`) con i middleware veri.

### 13.6 Le variabili d'ambiente

In servizio arrivano dal secret di ambiente della v1 (`CV_ENV_SECRET`, l'unica riga `ENV` del
Dockerfile scritto da `qa`).

| Variabile | Obbligatoria | Cosa fa |
|---|---|---|
| `BUCKETNAME`, `REGION_NAME`, `FRONTEND_URL` | sì | bucket, regione, frontend |
| `AUTH_*` | sì | per la libreria di accesso (13.5) |
| `MACHINES_QUERY` | **sì** (o `REDSHIFT_TABLE`) | prima colonna = targa |
| `MACHINES_SOURCE` | no (dedotta) | `diretta`, `data_api`, `file`, `nessuna` (sezione 11) |
| `REDSHIFT_DATABASE` | con `diretta`, `data_api` | il database |
| `REDSHIFT_SECRET_NAME` / `SECRET_NAME` | no | il secret di Redshift della v1 |
| `REDSHIFT_HOST`, `REDSHIFT_PORT` | no | con `diretta`: un altro host (sul PC quello di DBeaver) |
| `REDSHIFT_TABLE` | no | la tabella, con la query della v1 (sul PC in `data/pc.env`) |
| `REDSHIFT_SSL` | no (`si`) | `no`: senza SSL (DBeaver sul PC); in QA non serve |
| `REDSHIFT_WORKGROUP`, `REDSHIFT_CLUSTER_ID`, `REDSHIFT_DB_USER`, `REDSHIFT_SECRET_ARN` | con `data_api` | dove e come |
| `MACHINES_FILE`, `MACHINES_TTL_S` | con `file` / no | file delle macchine; rilettura (900 s) |
| `CIVIL_KNOWLEDGE_POINTER`, `EJ200_KNOWLEDGE_POINTER` | no | i `current.json` |
| `EJ200_ORIGINALS` | no | cartelle S3 dei PDF originali EJ200, separate da `;`, per leggere i disegni; assente = quelle del codice (`ingest/originals.py`); vuota = disegni spenti |
| `EJ200_VALIDATION_ENABLED` | no (acceso) | `false` spegne EJ200; in azienda non si mette |
| `KNOWLEDGE_WORKDIR`, `CYCLE_VALIDATION_CONFIG` | no | dove scaricare la conoscenza; file delle impostazioni |
| `CV_CONOSCENZA` | no | cartella delle fotografie della conoscenza (`eval fotografia`) usata dai comandi sul PC; vuota = `eval/casi/aziendali/conoscenza`. Sul PC una cartella corta (`C:\cv2-conoscenza`): i percorsi lunghi superano i 260 caratteri di Windows |
| `CV_BEDROCK_MODEL_ID`, `CV_BEDROCK_REGION`, `CV_TRANSCRIBE_MODEL_ID` | no | modello, regione e trascrittore al posto di quelli del file |
| `CV_TESTO_CELLE` | no | `intero`: testi delle celle non accorciati |
| `ENABLE_CLOUDWATCH_METRICS` | no (spento) | `true`: le metriche qui sotto; serve `cloudwatch:PutMetricData` |
| `API_MAX_WORKERS`, `API_MAX_UPLOAD_MB`, `LOG_LEVEL` | no | 6, 50, INFO |
| `API_MAX_QUEUE` | no (spento) | quante validazioni possono aspettare; oltre, 503. **Prima si avvisa chi cura il frontend** |

**Le metriche** (CloudWatch, `Chatbot/CV`, solo numeri):

| Metrica | Che cosa dice | Allarme consigliato |
|---|---|---|
| `ValidationWithTechnicalError` | 1 se la validazione ha avuto un guasto, 0 se no: la media è la parte con guasti | media sopra 0,1 per 15 minuti |
| `MachineRegistryUnavailable` | 1 se Redshift non rispondeva | massimo a 1 per 15 minuti |
| `QueueWait` | secondi di attesa prima di cominciare | massimo sopra 300 |
| `RequestDuration`, `ConversationRequestCount`, `llmInvokationCost` | durata, richieste, costo in $ | somma del costo oltre la cifra decisa |

**Il secret di QA** (lo controlla `controlla-qa`, 14.3, mai i valori):

- servono: `BUCKETNAME`, `REGION_NAME`, `FRONTEND_URL` (di QA), i sette `AUTH_*`
  (`AUTH_INTROSPECT_URL`, `AUTH_CLIENT_ID`, `AUTH_CLIENT_SECRET`, `AUTH_EXPECTED_CLIENT_ID`,
  `AUTH_SSO_CLAIM`, `AUTH_PERMISSIONS_BUCKET`, `AUTH_PERMISSIONS_KEY`), i due puntatori
  (finiscono con `current.json`), `MACHINES_SOURCE=diretta`, `REDSHIFT_DATABASE`,
  `CV_BEDROCK_MODEL_ID`, `CV_BEDROCK_REGION`;
- una delle due: `SECRET_NAME` o `REDSHIFT_SECRET_NAME`; `MACHINES_QUERY` o `REDSHIFT_TABLE`;
- da non mettere (solo PC): `MACHINES_FILE`, `AWS_*`, `REDSHIFT_HOST`, `REDSHIFT_PORT`,
  `CYCLE_VALIDATION_CONFIG` verso `data/`;
- facoltative: `ENABLE_CLOUDWATCH_METRICS`, `CV_TRANSCRIBE_MODEL_ID`, `API_MAX_WORKERS`,
  `API_MAX_QUEUE`, `LOG_LEVEL`.

Il secret di Redshift ha `host`, `username`, `password` (e `port`, se non è 5439). Il ruolo del
task ECS deve leggere i due secret, la conoscenza e `permissions.json`, scrivere chat e feedback,
chiamare Bedrock e raggiungere Redshift. Del secret della v1 non si leggono `ENVIRONMENT`,
`INPUT_TOKENS_COST`, `OUTPUT_TOKENS_COST`, `MODEL_ID`, `BEDROCK_MODEL_ID` (per questo le chiavi
della v2 cominciano con `CV_`).

### 13.7 In locale, con login e frontend

Da Run and Debug di VS Code, voce composta **«CV v2»** (`login`, `app_frontend` e la v2 sulla
porta **8003**). La libreria d'accesso è in `vendor/`: `uv pip install "chatbot_ai_sdk[auth] @
file:///<cartella della v2>/vendor/<file .whl>"` (la 0.4.0rc2).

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

Le variabili dell'`env` vincono sul secret. `"REDSHIFT_DATABASE": ""` copre quella del secret
(senza: `MACHINES_SOURCE=file ma c'è anche REDSHIFT_DATABASE`). Per leggere Redshift dal PC:
`"MACHINES_SOURCE": "diretta"`, host, porta e database di DBeaver, `"REDSHIFT_SSL": "no"`, niente
`MACHINES_FILE`, e `uv pip install redshift_connector==2.2.0`. `http://127.0.0.1:8003/` risponde
401: si prova da `http://localhost:3000`.

Senza login: `uv run uvicorn app_backend:app --port 8000`, poi `/cycle_validation/health`.

---

## 14. I comandi (CLI)

`uv run cycle-validation <comando>` dalla cartella della v2; `--help` mostra le opzioni. Codice in
`src/cycle_validation/cli/`, un file per gruppo.

### 14.1 Validare e guardare le stampe

| Comando | Cosa fa | $ |
|---|---|:-:|
| `run <pdf>` | valida un ciclo e scrive i tre file in `runs/ultimo` (`--profile`, `--knowledge`, `--machines`, `--config`, `--serial-number`, `--condition`) | sì |
| `leggi <pdf>…` | legge con il parser (`--pagina`, `--struttura`, `--lingue`, `--fonti`, `--cerca`, `--breve`); con `--testi <conoscenza>` i testi che riceve il modello; con `--analisi <file .md>` il foglio per il controllo a mano (in `runs/`, con i codici veri) | no |
| `leggi-dt <pdf o cartella>…` | legge i cartellini operativi (DT) come il lavaggio, di una cartella tutti i PDF: operazione, pagine lette dalle celle della tabella, cartiglio (ciclo, descrizione, revisione, emissione: sì/no; revisione dopo l'emissione; pagine con «ATTENZIONE») e, per riga, quanti RN e P/N, data module (sì, spezzato, no) e metodo (le righe uguali insieme, i P/N di ogni pagina divisi da «\|»); `--struttura N` i codici di ogni riga della pagina N come `[RN] [PN] [DM]`; mai codici né nomi di file | no |
| `rn-dei-dt <pdf o cartella>…` | gli RN scritti nei DT (e con `--ciclo <pdf>` quelli della voce «Task» della stampa), **con i codici veri**: quali cercare e ingestionare, quali sono già nella conoscenza e con quale issue, e in quali operazioni stanno. Con `--lavaggi <cartella>` (al posto di DT e `--ciclo`) tutti i lavaggi in un colpo: una sottocartella per ciclo, con la stampa e una cartella `DT` dentro; ogni RN è scritto una volta sola, con i cicli che lo citano. Vuole `--bucket` e `--conoscenza-ej200`; non scrive file | no |
| `dm-dei-dt <cartella dei lavaggi>` | per ogni lavaggio e ogni DT il file del data module giusto, **con i codici veri**: quali caricare con il ciclo, quali mancano, dove serve ogni file. Vale il codice scritto **dentro** il file (accanto a «DMC:»), non il nome; di due issue vale la più recente. Guarda tutti i data module della cella, anche il secondo («e a seguire»), e quelli scritti nella stampa. Dice se cambia solo la lettera (04A e 04E), se al codice del DT manca un pezzo, se motore o versione sono diversi. Se la RN scrive lo stesso data module lo dice la validazione, non questo comando. I file sono in `data module` accanto ai lavaggi, o in `--dm <cartella>`. Se un lavaggio ha la sua cartella `DM`, in fondo dice se dentro ci sono i file giusti: `MANCA` (con il file da copiare), `DI TROPPO`, `da scaricare`. Niente AWS; non scrive file | no |
| `prova-cartelle <cartella>` | ogni ciclo EJ200 con i documenti della sua cartella, come caricati dal frontend: accanto alla stampa le sottocartelle `DT`, `DM` (o `data module`) e tutte le altre (`RN`, `RI`, `RDR`…) come documenti. Scrive, **con i codici veri**, le celle da guardare di fonti, task code e DT, e quali DT sono giusti. Vuole un ciclo solo o la cartella che li contiene tutti. Le descrizioni no (serve il modello) e le pagine scansionate nemmeno. Niente AWS; non scrive file | no |
| `leggi-documenti <pdf o cartelle>…` | come si leggono RN, RI e RDR da caricare con il ciclo (10.5): tipo, issue, pagine, pagine da trascrivere, righe di tabella, tempo e se il codice è quello del nome del file; mai codici né nomi di file | no |
| `risposte <file>…` | i testi delle risposte per colonna (Descrizione, Targa, Task, Scheda, DT, Fonti) con i codici e le citazioni tolti (`#`, `«…»`): quante volte si ripete ogni testo e dove, le frasi dette due volte nella stessa cella, lo stesso testo in più colonne della stessa riga. Legge `payload.json`, le cartelle di `run` o i CSV scaricati dal frontend | no |
| `confronta <giusta> <con errori>` | dove due stampe sono diverse; codici mascherati | no |
| `kb-check <cartella>` | carica una conoscenza, stampa i conteggi, fallisce se un file non va | no |
| `manuali <percorsi>…` | i manuali che servono ai cicli e, con `--conoscenza`, quali mancano; a schermo M1, M2…, i codici solo in `--out` | no |

### 14.2 Prove sui cicli veri (sezione 15)

| Comando | Cosa fa | $ |
|---|---|:-:|
| `eval scegli` | sceglie i cicli: i noti, poi i civili con almeno l'80% di operazioni confrontabili | no |
| `eval muta` | copie cieche (`--per-ciclo` 6) | no |
| `eval prova [pdf]…` | valida, confronta con gli errori noti, scrive `prestazioni.md` e `riepilogo.md` | sì |
| `eval campagna` | le prove di `eval/campagna.yaml` e `runs/campagna.md` (`--massimo-dollari`…) | sì |
| `eval senza-modello` | i soli controlli del codice; con `--variante` la differenza | no |
| `eval rigioca` | una variante che cambia solo `agent.final_rules`, sulle prove già fatte | no |
| `eval banco` | sulle 14 stampe mette un errore alla volta e conta trovati e falsi allarmi del codice | no |
| `eval riepilogo` | riscrive `riepilogo.md` | no |
| `eval tempi` | dove va il tempo delle prove (solo numeri e impronte) | no |
| `eval chiamata-diretta` | una domanda finta a Bedrock: modello, regione e accesso funzionano? | < 1 cent |
| `eval fotografia` | copia la conoscenza da S3 in una cartella datata | no |

### 14.3 Azienda

| Comando | Cosa fa |
|---|---|
| `macchine` | scarica le macchine attive da Redshift in un file (stampa solo il numero); `--host`/`--porta` un altro host con le credenziali del secret, `--senza-ssl`, `--utente-mio` (utente e password chiesti nascosti), `--tabella` (o `REDSHIFT_TABLE`), `--volte N` (tempi); mai host né tabella a schermo |
| `qa` | prepara la pubblicazione in QA (sezione 16); `--torna-alla-v1` la annulla |
| `controlla-qa` | prima di `develop`, gratis: la v2 senza la v1, il secret vero chiave per chiave (13.6), i campi del secret di Redshift, gli utenti in `permissions.json`, la conoscenza civile, il catalogo EJ200, il modello, e se S3 tiene le versioni vecchie dei file. Mai valori. Finisce con `PRONTO per develop` o `DA SISTEMARE` |
| `carico <pdf o cartelle>…` | il servizio intero sul PC con il secret vero, come in QA (macchine da file, accesso finto); manda i cicli insieme (`--insieme N`) alle rotte del frontend; per ciclo impronta, tipo, HTTP, esito, secondi; poi costo totale |
| `prova-ej200 <pdf o cartelle>…` | cicli EJ200 sul PC senza tracce (sotto) |
| `ej200-manuali` | i documenti citati dalle stampe EJ200, cercati su S3 (`--cerca`, `--copia-in` il campione QA); a schermo solo forme e conteggi |
| `ej200-scegli` | i PDF EJ200 per il campione dell'ingestion (`--originali`, `--campione`, `--stampe`, `--quanti` 350, `--copia`): divisi in parti uguali tra RDR, RN ed EF, prima i documenti citati e l'ultima issue; solo conteggi |
| `ej200-aggiungi` | come `ej200-scegli`, solo i tipi di `--tipo` (di base RN ed EF), fino a `--quanti` (400) |

**`prova-ej200`** (`evaluation/ej200_local.py`):

- catalogo e testi da S3; i testi in una cartella temporanea cancellata alla fine; niente report,
  transcript o log;
- a schermo e in `runs/ej200/<data e ora>/riepilogo.md` solo impronta, stato, conteggi, motivi,
  costo e per ogni operazione esito, controllo e motivo; mai messaggi né codici;
- `--dt <cartellino o cartella>` (ripetibile): i cartellini dati ai cicli (6.7); con
  `--diagnosi` per ogni stampa «ciclo di lavaggio: sì/no», per ogni DT se il codice del ciclo è uguale
  e quale data del DT scrive la stampa (revisione, emissione, un'altra, nessuna), e una riga per ogni RN del DT
  con tutti i suoi pezzi: se è nella conoscenza, pagine, sezioni Cleaning, rimandi, quanti P/N e data
  module si trovano e quali no (senza codici). Di quelli che non si trovano dice che cosa di simile c'è nella RN: per un
  P/N «scritto con altri segni», «con un altro finale «G99/99»», «un carattere diverso» o «niente di simile»; per un
  data module solo i pezzi che cambiano («04E nel DT, 04A nella RN»); e quante RN nominate dalla RN non sono nella conoscenza;
- `--dm <data module o cartella>` (ripetibile): i file dei data module (6.7); con `--diagnosi` una riga per file: codice,
  motore, versioni, metodi, quanti RN e P/N ci sono scritti e in quali operazioni un DT lo cita (senza codici);
- `--doc <pdf o cartella>` (ripetibile): RN, RI e RDR caricate a mano (10.5): la validazione usa solo
  quelle;
- `--attesi <yaml>`: errori noti trovati e mancati; `--diagnosi` (0 $): come il parser legge
  ogni stampa e come si trova ogni fonte;
- `--copie-cieche N --seme S`: copie con **un** errore (`numero_manuale`, `negazione`,
  `limite_invertito`) su operazioni CORRETTO; a schermo solo conteggi per tipo.

---

## 15. Misurare la qualità

- **Casi sintetici** (`tests/fixtures/casi/`): cicli inventati con l'esito atteso per ogni riga;
  a ogni `pytest`.
- **Prove sui cicli veri** (`evaluation/`): errori trovati, falsi errori, costo, tempo; dopo ogni
  cambio che conta.

Si conoscono solo gli **errori** di alcuni cicli (`eval/errori-noti.yaml`, per impronta). Tipi di
ciclo: `errori` (stampa con errori noti), `giusto` (non deve dare ERRATO), `vero` (un suo ERRATO
è «da verificare»); un'operazione `in_attesa` non conta.

**Errori mai visti**, per misurare se la v2 generalizza: **copie cieche** (`eval muta`, una
operazione cambiata, al massimo 6 per ciclo: `numero_una_lingua`, `task_inesistente` trovati dal
codice; `numero_manuale`, `negazione_una_lingua`, `negazione_due_lingue`, `limite_invertito`
trovati dal modello) e **gruppo nascosto** (`data/nascosti`, errori in
`data/errori-nascosti.yaml`: Claude non li vede mai). Dei mai visti solo conteggi per tipo.

**Due insiemi:** **piccolo** (`runs/prove-piccolo`: noti, copie cieche, nascosti) e **grande**
(`runs/prove-grande`: in più tutti i civili confrontabili, per i falsi errori).

**Riga finale di `eval prova`:** `visti A su B · mai visti per il modello C su D · falsi errori E
· controlli del codice F su G · da verificare H · in attesa I · costo … $`; `ATTENZIONE: prova
non valida` se il modello non ha risposto (accesso AWS scaduto).

**Regola di scelta di una variante** (`riepilogo.md`): **scartata** con un falso errore, un ciclo
non eseguito, oltre 10 minuti o costo oltre 2 volte la base; **da ripetere** con meno di 2 prove;
**non si tiene** con più falsi OK della base; **si tiene** se trova più errori stabili senza
perderne, oppure gli stessi con un risparmio vero (costo −10%, tempo −20% o 1 WARNING per ciclo in
meno).

| La miglioria cambia | Come si prova | Costo |
|---|---|---|
| solo il codice dei controlli | `eval senza-modello --variante` | 0 $ |
| solo le regole finali | `eval rigioca` | 0 $ |
| modello, prompt o sessioni | la campagna, 3 prove per insieme | 3 prove |

---

## 16. Pubblicare in QA e in produzione

- `buildspec.yml` (radice del repository aziendale) costruisce l'immagine della v2. `develop` =
  QA, `main` = produzione (solo dopo una prova QA riuscita).
- **`cycle-validation qa`** (`deploy.py`), sul PC: scrive il Dockerfile della v2 (base e
  certificati della v1, una sola riga `ENV`: `CV_ENV_SECRET`), copia il `.whl` di
  `chatbot_ai_sdk` in `vendor/`, scrive in `data/cv-env-secret.json` (fuori da git) le chiavi da
  aggiungere al secret (`MACHINES_SOURCE=diretta`, `REDSHIFT_DATABASE`, `MACHINES_QUERY`, i due
  puntatori, `CV_BEDROCK_*`), sposta il buildspec sulla v2. Senza la cartella della v1 legge
  tutto dal Dockerfile scritto prima.
- **La v2 non ha bisogno della v1:** Dockerfile, libreria (`vendor/`), buildspec e codice stanno
  nella sua cartella. La v1 è stata tolta da `develop`: si torna indietro solo annullando
  quel commit e quello della v2 (COPILOT 3).
- Prima di `develop`: `controlla-qa` (`PRONTO per develop`) e `carico` con alcuni cicli MOS, DR ed
  EJ200 insieme.
- Civile ed EJ200 **sempre accesi**.
- Il Dockerfile copia `requirements.txt`, `app_backend.py`, `src`, `config`, `prompts` e avvia
  `gunicorn app_backend:app --worker-class uvicorn_worker.UvicornWorker`.

**Dipendenze.** In `pyproject.toml` ogni versione è fissa (`==`); `uv.lock` fissa anche le
dipendenze delle dipendenze. `requirements.txt` si fa da `uv.lock`: `uv export --frozen --no-dev
--extra aws --extra redshift --extra server --no-emit-project --no-hashes --no-annotate
--no-header --format requirements-txt -o requirements.txt`, poi si tolgono le condizioni `;
sys_platform != 'emscripten'`. Si aggiorna a gruppi, con versioni uscite da almeno due settimane; sul PC il blocco 2.1 allinea
`uv.lock` a `requirements.txt`. Il Docker installa requirements e libreria insieme, poi `pip
check`. `tests/test_requirements.py` controlla che i tre file dicano le stesse versioni.

I passi sul PC sono in `COPILOT.md` (2.1 e 2.2); il push su `develop` e il deploy si rimettono lì
quando servono.

---

## 17. Regole sui dati

- **EJ200:** documenti e output restano su AWS EU; nessuna copia della conoscenza EJ200 sul PC.
  Sul PC solo `prova-ej200` e il frontend in locale (testi su disco solo durante la validazione).
  Le stampe EJ200 delle prove sono cicli finti con errori messi apposta: si usano come le civili,
  ma i codici veri non si scrivono mai.
- **Mai nel repository:** bucket, account, host, ARN, secret, matricola o utente Windows,
  nomi di persone o dell'azienda, codici di manuali (M1…M6), numeri DR, serial o part number,
  codici dei cicli, profilo AWS, database, tabella delle macchine. Vanno bene capitoli, sezioni,
  task (`72-56-32`) e impronte. Eccezioni: `tests/fixtures/CONFRONTO_V1_14_CICLI.md`
  e `docs/DOCUMENTI_MANCANTI.txt`.
- **Dati veri solo dove git non guarda:** `data/`, `runs/`, `eval/casi/aziendali/`,
  `eval/casi/mutazioni/`, `eval/risultati/`, `.env`; valori veri del PC in `data/pc.env`.
- **Mai a Claude:** `report.md`, `prestazioni.md` interi, `transcripts`, gli errori delle copie
  cieche e del gruppo nascosto, `runs/manuali-da-ingestionare.txt`, i valori dei secret.
- **Log ed errori:** mai secret, mai testo del ciclo o dei manuali.
- **Prima di ogni commit:** nel diff niente numeri di 6 cifre o più, né sigle dei codici veri.

---

## 18. Cartelle e file

```
app_backend.py                  il servizio: rotte e avvio (sezione 13)
requirements.txt                le dipendenze del Docker (sezione 16)
config/settings.yaml            impostazioni (sezione 12); config/profiles/ mos, dr, ej200
prompts/                        operation_check.md, extract_cycle.md, extract_cycle_ej200.md
eval/                           errori-noti.yaml, campagna.yaml, varianti/
examples/sintetico/             ciclo e conoscenza inventati, per provare tutto offline
tests/                          la suite (offline); fixtures/casi/ i cicli con l'esito atteso
src/cycle_validation/
├── pipeline.py                 la pipeline (sezione 5)
├── config.py, errors.py        impostazioni e profili; errori leggibili
├── recent.py                   memorie con un massimo di voci: escono le più vecchie
├── sorting.py                  i file caricati, ognuno al suo posto
├── module_kind.py, selection.py  MOS, DR o militare; il ciclo scelto nel frontend
├── deploy.py, text.py          Dockerfile per la QA; normalizzazione dei testi
├── domain/                     ciclo, esiti e motivi, report
├── ingest/, extract/           PDF e immagini; parser, lettura con il modello, integrità
├── resolve/, kb/               dove stanno documenti e task; la conoscenza
├── checks/                     i controlli (sezione 6)
├── agent/, verdict/            sessioni con Bedrock e GRASP; citazioni, regole finali
├── report/                     report.json, report.md, payload
├── services/                   macchine attive, Redshift, client AWS con i tempi massimi
├── api/, api_utils/            le parti del servizio
├── cli/                        i comandi (sezione 14)
└── evaluation/                 prove, copie cieche, campagna, banco, fotografie, prova EJ200
```

---

## 19. Test

```bash
uv build sdk_finto --wheel -o vendor   # solo fuori dal PC aziendale: lì in vendor/ c'è la vera
uv sync --all-groups --extra aws
uv run pytest -q              # la suite, offline
uv run ruff check .
uv run ruff format --check .
uv run mypy                   # src e app_backend.py
```

Tutte e quattro prima di ogni commit. GitHub le rilancia a ogni push, da un'installazione nuova, e
costruisce l'immagine Docker (`.github/workflows/controlli.yml`, nella radice del repository personale; niente deploy): se qualcosa è
rosso si vede nella scheda *Actions*. Lì i test vanno in parallelo (`uv run --with pytest-xdist==3.8.0 pytest -n auto`). La suite non usa rete né credenziali (`tests/fakes.py`).
Test da conoscere: `test_kb_contract.py` (la porta della conoscenza), `test_e2e_*.py` (dal PDF al
payload), `test_real_prints.py` (le regole sul testo delle 14 stampe vere), `test_copilot_blocks.py`
(Aggiornare e Salvare portano tutto), `test_robustezza.py` (il servizio come in QA: rotte, carico,
Redshift giù, EJ200 rotto, secret sbagliato), `test_service_cli.py`, `test_tool_policy.py`,
`test_golden.py`.

**Prima prova con Bedrock, sui dati inventati:**

```bash
uv run cycle-validation kb-check examples/sintetico/knowledge
uv run cycle-validation run examples/sintetico/ciclo.pdf --cycle-json examples/sintetico/ciclo.json --knowledge examples/sintetico/knowledge --machines examples/sintetico/macchine_attive.json --config config/settings.yaml
```

---

## 20. Limiti noti

- Mancano manuali nella conoscenza civile (M4, M5, M6, la classe dell'acido): quelle righe escono
  `FONTE_ASSENTE` fino alla grande ingestion.
- Il modello non risponde sempre uguale: per questo la conferma degli ERRATO e le prove ripetute.
- Il confronto delle lingue non vede una frase che c'è in una lingua sola.
- Una targa non tra le attive è ERRATO: se l'elenco è incompleto escono ERRATO falsi.
- Il frontend non manda un DR con serial o condition vuoti (si scrive `-`), mostra l'a capo come
  uno spazio e un solo colore per i due WARNING.

**Regole scelte senza tutti i dati veri**, da confermare con il cliente:

| Regola | Se è sbagliata |
|---|---|
| DR: una sola recommendation vale per qualunque condition | una recommendation su una condition non prevista |
| DR: `Reject` e `Accept as is` fermano il ciclo | un `Accept as is` con sole ispezioni si ferma |
| DR: senza `S/N`, il serial dell'unico pezzo del primo DR citato | se il DR citato è sbagliato, il serial di un altro pezzo |
| DR: condition non data e recommendation diverse = WARNING | un pezzo da scartare passa con un WARNING |
| scheda senza famiglia del motore = CORRETTO con nota | passa una scheda di un'altra famiglia |
| stesso numero di operazione = stessa operazione | due operazioni diverse diventano una |
| solo la prima SCHEDA e il primo SP.ORIG per operazione | le altre non si controllano |
| PDF misto testo e scansione: solo il testo | le pagine scansionate mancano, senza avviso |

---

## 21. Se qualcosa non va

| Cosa vedi | Causa probabile | Cosa fare |
|---|---|---|
| il servizio non parte e nomina una variabile | variabile mancante o sbagliata | 13.6 |
| il servizio non parte e nomina un file della conoscenza | pubblicazione non valida | `kb-check` sulla versione |
| EJ200 risponde 503, MOS e DR vanno | conoscenza EJ200 non valida | `kb-check` sulla versione EJ200 |
| tutte le operazioni «errore tecnico» | Bedrock non risponde | `aws sso login`, regione, `agent.model` |
| `boto3 non è installato` / `serve redshift_connector` | manca un extra | `uv sync --all-groups --extra aws --extra redshift` |
| «meno di 100 caratteri di testo» | il PDF è una foto | `agent.transcribe_model` |
| «Modulo sbagliato» su un file giusto | marcatori DR | `module_check.dr_markers` |
| targhe WARNING «non raggiungibile (Redshift)» | Redshift non risponde | la riga `Macchine attive non lette` del log; `Server refuses SSL` con l'host del secret: cluster Redshift in pausa o spento |
| `conoscenza non letta (…)`, `prova non partita (…)` | tra parentesi c'è il motivo vero e che cosa fare | di solito `aws sso login`, poi di nuovo |
| `ATTENZIONE: prova non valida` | il modello non ha risposto | `aws sso login`, poi di nuovo |

Gli errori visti sul PC: `MEMORIA.md`, «Problemi già visti».

**Cosa non toccare:** la verifica che i valori letti siano nel PDF, la verifica delle citazioni,
l'esito deciso dal codice, il guasto che dà WARNING.

---

## 22. Come si aggiorna questo file

- Nello stesso commit in cui cambia una regola, un controllo, un comando, un'impostazione o una
  rotta.
- Solo **come funziona oggi**, niente date né storia; solo valori inventati.
