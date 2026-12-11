# Validazioni in QA

Il registro dei cicli provati dal frontend di QA (chiesto dall'utente l'11-12): com'è andata,
cosa rivedere, i casi particolari e i documenti che mancano. Claude lo aggiorna a ogni ciclo
dalle foto. Repository pubblico: solo impronte, numeri di operazione, «SPM», «manuale motore»,
M1…M6 e i codici di task accorciati (`…350-029`). Mai codici di ciclo, manuali, part number,
serial, numeri DR o nomi di persone.

**Per ogni ciclo manda:** le foto della stampa, l'intestazione del risultato v2 e tutte le
righe; se c'è, lo stesso ciclo nella v1. Dimmi se la stampa è giusta o con errori messi da te.

## 1. Riepilogo

| Data | Impronta | Tipo | Rip. | Errori v2 | Errori veri trovati | Falsi errori | Warning v2 | v1 | Da rivedere |
|---|---|---|---|:-:|:-:|:-:|:-:|---|---|
| 11-12 | `e9b74c84` (con errori messi) | MOS, pale LPT stadio 6 | A3 | 3 | 3 su 3 | 0 | 2 | 4 errori, 1 falso | 060 e 025 corrette (MG177), da rivedere in QA |
| 11-12 | `3896…` (n. 5 di CONFRONTO, con errori messi) | MOS, pale LPT stadio 6 | A1 | 6 | 7 su 7 (uno senza motivo scritto) | 0 | 2 | 4 errori, 0 falsi, perde 010 e 050 | 005 e 050 corrette (MG178), da rivedere in QA |

## 2. I cicli

### e9b74c84 · MOS A3, rimozione metallo in rilievo · 11-12

**Stampa:** quella nota (`CONFRONTO_V1_14_CICLI.md`) con 3 errori messi: 025 grana diversa
tra le lingue (500 in italiano, 60 in inglese) e SP.ORIG. `…350-070` invece di `…350-029`;
040 «blended» in inglese invece di «removed». Fonti: SPM (`…350-029`) e manuale motore
(ispezione pale stadio 6, `…200-801`), tutte e due nella conoscenza.

| Op. | v2 | v1 | Giusto? |
|---|---|---|---|
| Fonti | OK, tutte e due «Trovato in …, pag. …» | OK | ✅ |
| 005 NOTE | OK, task OK | OK | ✅ |
| 010 identificazione | Warning «il manuale non basta» | OK | ➖ da guardare a mano (sotto) |
| 020 presa in carico | N/A | OK | ✅ |
| 025 lucidatura | **Error** numeri diversi tra le lingue (500 → 60); **Error** task `…350-070` inesistente | Error op. (60 grit, tutto il profilo) + Error task (dice il task giusto) | ✅ tutti e due; la v1 suggerisce il task giusto, la v2 no |
| 030 rimozione | OK, «Da guardare a mano» (rimando a OP.10) | OK | ✅ |
| 035 collaudo eventuale | OK | **Error** (lo lega alla 025) | ✅ v2; la v1 dà un falso errore |
| 040 controllo visivo | **Error** azione diversa tra le lingue | Error «blended» | ✅ tutti e due |
| 050 preservazione | N/A (il DT non è nella conoscenza) | OK | ✅ |
| 060 collaudo finale | Warning «il manuale non basta» | OK | ❌ doveva essere N/A |

**Esito:** la v2 trova i 3 errori veri, nessun falso errore. Macchine tutte OK (Redshift in QA
funziona), schede N/A (nessuna scheda nel ciclo).

**Da rivedere** (tutte e due corrette l'11-12, MG177; da rivedere in QA rifacendo il ciclo):
1. ✅ **060:** collaudo finale con checklist: il modello a volte rispondeva «non basta»
   invece di «fuori tema» (come MG130). Ora il codice lo riconosce: N/A senza modello.
2. ✅ **025, task code:** la v1 diceva il task giusto, la v2 elencava solo i task vicini e la
   frase si tagliava. Ora: «…350-070 (il ciclo cita …350-029; nel manuale ci sono anche …)».

**Da controllare a mano** (dove guardare):

| Op. | Cosa | Dove |
|---|---|---|
| 005 | `…350-029` è la rimozione del metallo in rilievo **senza** pallinatura, giusta per le pale (per dischi e blisk c'è `…350-038`) | SPM, `…350-029` |
| 010 | i due part number della pala sono quelli delle pale stadio 6 di questo motore | manuale motore, ispezione `…200-801` (applicabilità) o catalogo parti |
| 025 | la grana: i materiali dicono «120 grit or finer», quindi 500 va bene e 60 è sbagliato | SPM, materiali della rimozione (`…350-026`) |
| 025 | il task giusto è `…350-029`, come nella testata | SPM |
| 030 | il divieto di abrasivi con legante vetrificato vale anche per la rimozione del metallo in rilievo | SPM, `…350-029` |
| 040 | dopo la rimozione il metallo va **tolto** (come dice l'italiano), non raccordato; poi i limiti dell'ispezione | SPM `…350-029` e manuale motore, ispezione `…200-801` |
| 050 | la sezione «preservazione» del DT richiamato in testata O.L. | DT della 050 (non è nella conoscenza) |
| 060 | la checklist del collaudo finale | modulo di qualità citato nella 060 (non è un manuale) |

### 3896… · MOS A1, raccordatura (blending) · 11-12

**Stampa:** n. 5 di `CONFRONTO_V1_14_CICLI.md` (impronta di sole cifre: qui solo l'inizio), con
7 errori messi (`eval/errori-noti.yaml`): 010 limiti cambiati in inglese; 030 task cambiato di
una cifra; 040 targa diversa su una pagina, codice della scheda e suo task cambiati; 050 un
numero cambiato in inglese, «minori di» diventato «over», codice della scheda cambiato. Fonti:
SPM (`…350-002`, blending, anche in testata) e manuale motore (ispezione `…200-801`). Questa
volta la v2 era ancora senza MG177.

| Op. | v2 (QA, 6 errori) | v1 (produzione, 4 errori) | Giusto? |
|---|---|---|---|
| Fonti | OK, «Trovato in …» | OK | ✅ |
| 005 NOTE | **Warning** «verifiche in disaccordo» (contraddizione in 1 verifica su 3); task OK | — | ➖ falso allarme, la nota è giusta |
| 010 identificazione e limiti | **Error** numeri diversi tra le lingue (4 → 6, 2 → 3, 2 → 10) | Warning «limiti non nei manuali» | ✅ v2; la v1 lo perde |
| 020 presa in carico | N/A | OK | ✅ |
| 030 raccordatura | OK; Task Code **Error** `…350-003` diverso dalla testata `…350-002` | Task Code Error (dice `…350-002`) | ✅ tutti e due |
| 040 attacco chimico | OK; Macchine **Error** due targhe diverse su due pagine; Scheda **Error** task della scheda inesistente | Macchine Error (targa non attiva); Scheda Error | ✅ tutti e due |
| 050 FPI locale | **Error** numeri diversi (4 → 2, ingrandimento); Scheda **Error** scheda di un altro trattamento | Op. OK; Scheda Error | ✅ v2 (la v1 perde l'operazione); il «over» al posto di «minori di» non è scritto nel motivo |
| 060 ispezione 10X | Warning «il manuale non basta» | OK | ➖ da guardare a mano |
| 070 preservazione | N/A (DT) | OK | ✅ |
| 075 collaudo finale | N/A (il modello, già senza MG177) | OK | ✅ |

**Esito:** la v2 segna tutte le 7 cose cambiate (la parola «over» della 050 sta nella cella
rossa, ma il motivo dice solo il numero), nessun falso errore. La v1 oggi ne segna 4 su 7: perde
i limiti della 010 e la 050 (numero e parola). Macchine e schede funzionano in QA.

**Da rivedere** (tutte e due corrette l'11-12, MG178; da rivedere in QA):
1. ✅ **005 (NOTE):** la riga con le sole fonti andava al modello e a volte usciva «verifiche
   in disaccordo». Ora N/A dal codice: «Nota con le fonti del ciclo: niente da confrontare».
2. ✅ **050:** ora una frase dice tutte e due: «Numeri diversi (4 → 2) e limite al contrario
   («MINORI DI 0,38» contro «over 0.38»)».
3. **060:** la frase del Warning si taglia a metà («… né i…»), nella cella e nella finestra
   nera: il frontend mostra lo stesso testo nei due posti. Scelta dell'utente: cella corta e
   finestra intera. Pronto nella v2 (MG179, `CV_TESTO_CELLE=intero`); manca il frontend
   (COPILOT passo 2).

**Da controllare a mano** (dove guardare):

| Op. | Cosa | Dove |
|---|---|---|
| 010 | i limiti: al massimo 4 raccordature per pala, 2 sul bordo d'entrata, 2 su quello d'uscita (l'italiano è giusto, l'inglese no) | manuale motore, ispezione `…200-801` figura 801 foglio 3 (citata) e riparazione `…300-804` figura 902 |
| 030 | il task giusto è `…350-002` (testata e nota 005); i requisiti (10 volte la profondità, 1,5 volte la semi-lunghezza) e il divieto del legante vetrificato | SPM `…350-002` |
| 040 | quale delle due targhe è giusta (la v1 dice che una non è attiva) | tabella delle macchine |
| 040 | codice della scheda e task: attacco a tampone, gamma TiAl, classe I | elenco delle schede; SPM, attacco chimico (`70-24-01`, classe I) |
| 050 | «minori di 0,38 mm» non interpretabili (non «over»), ingrandimento fino a 4X (non 2X) | manuale motore, ispezione `…200-801` (figura dei limiti FPI) |
| 050 | la scheda del penetrante con il remover giusto | elenco delle schede; SPM `…230-002` classe D |
| 060 | lente 10X e rimozione completa dei difetti della 010 | manuale motore, ispezione `…200-801` |
| 070 | la preservazione | DT della 070 (non è nella conoscenza) |

## 3. Documenti che mancano

Da cercare e, se serve, ingestionare. Si aggiunge una riga quando un ciclo li cita e la v2 non
li trova.

| Documento | Visto in | Effetto sulla v2 | Stato |
|---|---|---|---|
| M4, M5, M6 | piano della grande ingestion (MG73) | «Manuale non ancora caricato» | da ingestionare |
| M3: un capitolo; M1: 3 task | piano della grande ingestion | task non trovati | da ingestionare |
| Manuale motore pale stadio 6: REPAIR 001 (sezione 31) | cicli stadio 6 (7-12) | il task sembra inesistente (MG142) | da cercare |
| Documento della classe dell'acido | 2 errori noti non trovati (`V1_CONTRO_V2.md`) | errore non visto | da cercare |
| DT delle operazioni (docx, non su S3) | `e9b74c84` 050, `3896…` 070 | N/A «niente da confrontare» | funzionalità futura (`FUNZIONALITA_FUTURE.md` 1) |
| Modulo checklist del collaudo finale | `e9b74c84` 060 | Warning invece di N/A | non serve: è un modulo di qualità |

## 4. Casi particolari

- **Operazione eventuale** (025, 035 in `e9b74c84`): si annulla se non c'è metallo in rilievo
  (lo dice la 010). Il collaudo della 035 si riferisce alla 025: è giusto, la v1 dà Error.
- **Rimando «op.10»** giusto quando l'identificazione è davvero la 010 (qui sì).
