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
| 11-12 | stadio 5 A1 (stampa nuova, senza impronta) | MOS, pale LPT stadio 5 | A1 | 0 | — (stampa vera, da confermare) | 0 | 2 | 2 errori sulle schede: 040 quasi certo falso, 050 da guardare | 010 Warning inutile; 060 manuale con il solo titolo del subtask |
| 11-12 | `3896…` (n. 5 di CONFRONTO, con errori messi) | MOS, pale LPT stadio 6 | A1 | 6 | 7 su 7 (uno senza motivo scritto) | 0 | 2 | 4 errori, 0 falsi, perde 010 e 050 | 005 e 050 corrette (MG178), da rivedere in QA |
| 11-12 | `04ecaabe` (stampa giusta, n. 1 di CONFRONTO) | MOS, pale LPT stadio 7 | A1 | 0 | — (nessun errore) | 0 | 1 | 1 errore falso (040 scheda), Warning falso sulla 010 | 040 Warning che cambia da una prova all'altra (MG130) |
| 11-12 | `f355dc3c` (con errori messi, n. 14 di CONFRONTO) | MOS, pale LPT stadio 7 | A1 | 5 | 6 su 8 come Error, 1 come Warning | 0 | 2 | 1 errore vero (030 task), 1 falso (050 scheda); ne perde 7 su 8 | 050 «cricche» e 030 «rugosità» corrette (MG181), da rivedere in QA |
| 11-12 | stadio 6 B1 (stampa nuova, senza impronta) | MOS, pale LPT stadio 6, riporti del lock del shroud | B1 | 0 | — (stampa giusta, da confermare) | 0 | 8 righe | 0 errori, 5 Warning | 080 scheda falsa e messaggio della fonte corretti (MG182), da rivedere in QA |
| 11-12 | `737dec71` (DR, stampa giusta con l'errore vero noto della 060) | DR, pale LPT stadio 7 | A6 | 1 | 1 su 1 (060) | 0 | 4 | — | serial non scelto: 2 pale con la condition 2 (MG183 giusto) |
| 11-12 | EJ200 A3 (stampa nuova, senza impronta) | EJ200 | A3 | 0 | — (sembra giusta) | 0 | 4 | — | 050 senza risposta del modello: da rifare; 080 Warning «non basta» |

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

### Stadio 5 · MOS A1, raccordatura e rimozione metallo in rilievo · 11-12

**Stampa:** nuova (non è tra le 14), stadio 5; il nome del file non dice «errori»: si tratta
come giusta finché l'utente non dice il contrario. Fonti: SPM (`…350-002`, anche in testata) e
manuale motore (citato nella 060, subtask `…220-001`). v2 ancora senza MG177-MG178.

| Op. | v2 (QA, «Validation Passed») | v1 (produzione, 2 errori) | Giusto? |
|---|---|---|---|
| Fonti | SPM OK «Trovato in …»; manuale motore OK (senza task) | solo l'SPM | ✅ |
| 005 NOTE | OK, task OK | — | ✅ (con MG178 sarà N/A «Nota con le fonti») |
| 010 prelievo e identificazione | Warning «il testo non dice nulla sul prelievo e identificazione» | OK | ➖ avviso inutile: niente da confrontare |
| 020 presa in carico | N/A | OK | ✅ |
| 030 raccordatura | OK, «Da guardare a mano» | Warning (raccordatura a mano 0,05 mm più profonda dopo quella a macchina) | ✅ da guardare a mano |
| 040 attacco acido | OK; task e scheda OK («Trovato in SPM, pag. 1») | Task Code Warning e Scheda **Error** «il task non esiste, è `70-24-01` classe I» | ✅ v2: il task c'è nell'SPM (la v1 conosce solo la sezione) |
| 050 FPI locale | OK; scheda OK | Scheda **Error** «la scheda è di un altro task (`…230-001`)» | ❓ da guardare a mano |
| 060 ispezione 10X | Warning «il testo di riferimento contiene solo il titolo del subtask `…220-001`» | OK | ➖ manca il testo nella conoscenza |
| 070 preservazione | N/A (DT) | OK | ✅ |
| 075 collaudo finale | N/A (il modello) | OK | ✅ |

**Esito:** la v2 passa il ciclo senza errori, con 2 Warning. La v1 dà 2 errori sulle schede:
quello della 040 è quasi certamente falso (il task `…110-033` c'è nell'SPM, la v2 lo trova
a pagina 1); quello della 050 va guardato a mano.

**Da rivedere:**
1. ✅ **010:** «prelievo e identificazione della pala» con i soli rimandi ai dettagli tecnici,
   senza limiti: il modello diceva «non basta». Corretta l'11-12 (MG180): N/A dal codice
   quando non ci sono task, limiti, divieti né elenco dei P/N ammessi. Da rivedere in QA (se
   la 010 di questa stampa ha un limite o un divieto, resta al modello). La 010 di `e9b74c84`
   resta al modello: ha l'elenco dei P/N ammessi, da controllare.
2. **060:** nella conoscenza il subtask `…220-001` del manuale motore dello stadio 5 ha solo
   il titolo e una nota: va nei documenti che mancano.

**Da controllare a mano** (dove guardare):

| Op. | Cosa | Dove |
|---|---|---|
| 010 | i dettagli tecnici delle op. 45-60 del ciclo di riparazione citato | dettagli tecnici del ciclo citato (documento dell'officina, non nella conoscenza) |
| 030 | la raccordatura a mano circa 0,05 mm più profonda dopo quella a macchina | SPM `…350-002` |
| 040 | il task `…110-033` per il gamma TiAl, classe I, e la scheda dell'attacco acido | SPM `…110-033` (pag. 1); elenco delle schede |
| 050 | la scheda del penetrante: è per il task locale `…230-002` classe D o per `…230-001`? (la v1 dice che è sbagliata) | elenco delle schede; SPM `…230-001` e `…230-002` |
| 060 | lente 10X e limiti di accettabilità | manuale motore, stadio 5, subtask `…220-001` (nella conoscenza c'è solo il titolo) |
| 070 | la preservazione | DT della 070 (non è nella conoscenza) |

### f355dc3c · MOS A1, raccordatura (blending), con errori · 11-12

**Stampa:** la n. 14 di `CONFRONTO_V1_14_CICLI.md`: è `04ecaabe` con 8 errori messi (gli
stessi del 7-12, `V1_CONTRO_V2.md`): 010 limiti 8/10/7 in italiano, 4/2/2 in inglese; 030 «30
volte» e «0,5 volte» contro «10 times» e «1.5X», «rugosità … differenti» contro «maintain …
roughness», SP.ORIG. `…60-00-350-005` al posto di `…42-00-350-002`; 040 etchant classe A in
italiano, classe I in inglese; 050 «1) sono ammesse cricche» contro «(1) indications less than
0.015 inch … need not be evaluated», targa diversa nella pagina dopo. v2 senza MG177-MG180.

| Op. | v2 (QA, 5 errori) | v1 (produzione, 2 errori) | Giusto? |
|---|---|---|---|
| Fonti | OK | OK | ✅ |
| 005 NOTE | OK | — | ✅ (con MG178 N/A) |
| 010 limiti | **Error** numeri diversi (8 → 4, 10 → 2, 7 → 2) | Warning «limiti non nei manuali» | ✅ v2; la v1 lo perde |
| 020 presa in carico | N/A | OK | ✅ |
| 030 raccordatura | **Error** numeri diversi (30 → 10, 0,5 → 1,5); Task Code **Error** «il task non esiste nell'SPM; la testata cita `…350-002`» (MG148, il 7-12 era Warning) | Warning (spaziatura «non nei manuali»); Task Code Error con il task giusto | ✅ tutti e due il task; ✅ v2 i numeri; ❌ tutti e due «rugosità differenti» (non nella cella) |
| 040 attacco chimico | **Error** «l'SPM `…110-033` dice classe A = leghe di magnesio» | OK | ✅ v2; la v1 lo perde |
| 050 FPI locale | Warning «verifiche in disaccordo» (il modello); Macchine **Error** due targhe diverse | OK; Scheda **Error** falso (scheda «non specifica») | ➖ v2 «cricche» solo come avviso vago (il 7-12 OK); ✅ targhe; ❌ v1 |
| 060 ispezione 10X | Warning «il manuale non basta» | OK | ➖ avviso che cambia (MG130) |
| 070 preservazione | N/A | OK | ✅ |
| 075 collaudo finale | N/A (il modello) | OK | ✅ |

**Esito:** v2 6 errori su 8 come Error, «cricche» come Warning vago, «rugosità differenti» non
detta; 0 falsi. v1 1 su 8 (il task della 030) e 1 errore falso (scheda della 050). Meglio del
7-12 (5 su 8): ora anche il task della 030 è Error.

**Da rivedere** (corrette l'11-12, MG181; da rivedere in QA):
1. ✅ **050:** il controllo dei punti dell'elenco (MG149) non leggeva «1)SONO» e
   «(1)INDICATIONS» senza spazio, quindi sulle stampe vere non scattava mai. Ora sì: «punto 1:
   valori solo in inglese (0.015)», e la frase del codice viene prima di «verifiche in
   disaccordo». Resta Warning, come deciso per MG149.
2. ✅ **030:** «rugosità differenti» contro «maintain roughness» (MG150) era scritta dopo i
   numeri e la cella la tagliava. Ora la stessa frase: «Numeri diversi (…) e l'italiano dice
   «diverso», l'inglese «uguale»».
3. **060:** «il manuale non basta» che cambia da una prova all'altra (MG130, messo da parte l'11-12).

**Da controllare a mano** (dove guardare): come `04ecaabe` (stessi documenti). In più: classe
dell'etchant per il gamma TiAl (I, non A) nell'SPM `…110-033`; task della raccordatura
`…350-002` (non `…60-00-350-005`) nell'SPM; quale targa è giusta per la 050 (tabella delle
macchine).

### 04ecaabe · MOS A1, raccordatura (blending), stampa giusta · 11-12

**Stampa:** la n. 1 di `CONFRONTO_V1_14_CICLI.md`, senza errori (nome del file senza «errori»;
limiti, numeri, targhe e schede uguali all'originale). Fonti: SPM (`…350-002`, anche in
testata) e manuale motore (ispezione `…200-801`). v2 ancora senza MG177-MG178. È la stessa
stampa provata il 7-12 (allora 040 OK e 060 Warning).

| Op. | v2 (QA, «Validation Passed») | v1 (produzione, 1 errore) | Giusto? |
|---|---|---|---|
| Fonti | OK, tutte e due «Trovato in …, pag. …» | OK (a ottobre Error falso sulla fonte) | ✅ |
| 005 NOTE | OK, task OK | — | ✅ (con MG178 sarà N/A «Nota con le fonti») |
| 010 identificazione e limiti | OK, «Trovato nel manuale motore, pag. 3; da guardare a mano: massimo 4 raccordature…» | Warning «i limiti non sono nei manuali» | ✅ v2; la v1 dà un Warning falso |
| 020 presa in carico | N/A | OK | ✅ |
| 030 raccordatura | OK, task OK | OK | ✅ |
| 040 attacco chimico | **Warning** «non controllabile: il manuale non basta. Il testo SPM `…110-033` tratta l'attacco a tampone»; scheda OK | Scheda **Error** «`…110-033` non esiste, è `70-24-01` classe I» | ➖ v2: avviso che si contraddice (il 7-12 era OK); ❌ v1 falso, come nello stadio 5 |
| 050 FPI locale | OK; scheda OK | OK | ✅ |
| 060 ispezione 10X | OK | OK | ✅ (il 7-12 era Warning) |
| 070 preservazione | N/A (DT) | OK | ✅ |
| 075 collaudo finale | N/A (il modello) | OK | ✅ (con MG177 N/A dal codice) |

**Esito:** la v2 passa il ciclo giusto, nessun falso errore, 1 Warning. La v1 dà 1 errore falso
(040, scheda) e un Warning falso sulla 010.

**Da rivedere:**
1. **040:** lo stesso modello, sulla stessa stampa, dà OK il 7-12 e oggi «il manuale non
   basta», e nella stessa frase dice che il testo tratta l'attacco a tampone. È il caso MG130
   (rifare una volta la verifica prima del Warning): messo da parte (11-12), ci si pensa dopo.

**Da controllare a mano** (dove guardare):

| Op. | Cosa | Dove |
|---|---|---|
| 010 | limiti senza DR: 4 raccordature per pala, 2 sul bordo d'entrata, 2 su quello d'uscita | manuale motore, ispezione `…200-801` figura 801 foglio 3 |
| 030 | 10 volte la profondità, 1,5 volte la semi-lunghezza, divieto del legante vetrificato | SPM `…350-002` |
| 040 | attacco a tampone sul gamma TiAl, classe I, e la scheda | SPM `…110-033` (pag. 1); elenco delle schede |
| 050 | 0,38 mm, niente indicazioni lineari o passanti, ingrandimento fino a 4X; scheda del penetrante locale classe D | manuale motore, ispezione `…200-801`; SPM `…230-002` |
| 070 | la preservazione | DT della 070 (non è nella conoscenza) |

### Stadio 6 B1 · MOS B1, rimozione e rifacimento dei riporti · 11-12

**Stampa:** nuova (data 19-02-2026), nome del file senza «errori»: la prendo come giusta.
Fonti: manuale motore stadio 6, REPAIR 001 (`…300-801`), e SPM. v2 QA ancora senza MG177-MG182.

| Op. | v2 (QA, «Validation Passed») | v1 (produzione, «Validation Passed») | Giusto? |
|---|---|---|---|
| Fonti | **Warning** «task `…300-801` non nella conoscenza», ma nominava un file dello stadio 7 | OK | ✅ il REPAIR 001 manca davvero; ➖ il messaggio confondeva (MG182) |
| 005 NOTE | N/A «già segnalato»; task Warning | OK | ✅ |
| 010 identificazione | N/A (il modello) | OK | ✅ (con MG180 N/A dal codice se senza limiti) |
| 020 | N/A | OK | ✅ |
| 030 water jet | **Warning** «il manuale non basta»; scheda Info (esclusa per regola) | Warning | ✅ manca il REPAIR 001 |
| 032 | **Warning** «il manuale non basta» (niente Z-notch nei testi) | Warning | ✅ manca il REPAIR 001 |
| 040 | OK; scheda OK | OK; scheda Warning «`…110-034` più preciso di 70-24-01 classe I» | ✅ v2; ➖ v1 avviso inutile |
| 050 | OK; scheda OK | OK | ✅ |
| 060 | N/A «già segnalato»; task Warning `…220-267` non nella conoscenza | Warning | ✅ |
| 070 | OK | OK | ✅ |
| 080 sabbiatura | OK, task OK; scheda **Warning** «manca la scheda… THERMAL SPRAY» | OK | ❌ v2 falso: la nota «time between grit blast and thermal spray» parla dell'operazione dopo (MG182) |
| 090 | OK | OK | ✅ |
| 120 metallizzazione | **Warning** rimando «OPERATION OF 110» (il ciclo non ha la 110); task Warning `…340-031` non nella conoscenza; scheda Warning «metallizzazione senza scheda» | Warning sul rimando | ✅ tutti e tre: la stampa dice «secondo la scheda di processo» senza riga SCHEDA |
| 130 | OK | OK | ✅ |
| 140 | N/A «già segnalato»; task Warning `…220-265`, `…200-268` non nella conoscenza | OK | ✅ |
| 150 | N/A (DT) | OK | ✅ |
| 155 collaudo finale | N/A | OK | ✅ |

**Esito:** la v2 passa il ciclo, nessun falso errore; i Warning sono quasi tutti onesti
(manca il REPAIR 001 dello stadio 6). Uno falso: la scheda della 080. La v1 passa anche lei,
con un avviso inutile sulla scheda della 040.

**Da rivedere:**
1. ✅ **080:** la nota sul tempo fino alla metallizzazione non chiede più la scheda (MG182).
2. ✅ **Fonti:** il messaggio dice «non è in nessun file del manuale …» invece del nome di un
   file dello stadio 7 (MG182).
3. **120:** il rimando alla 110 è giusto (anche la v1 lo dice): la stampa va corretta o la 110
   è un'alternativa scritta altrove. Da chiedere a chi ha fatto il ciclo.
4. **030 e 032:** tornano OK solo quando il REPAIR 001 dello stadio 6 sarà nella conoscenza.

**Da controllare a mano** (dove guardare):

| Op. | Cosa | Dove |
|---|---|---|
| 030, 032 | water jet, Z-notch e rimozione del T800 | manuale motore stadio 6, REPAIR 001 (`…300-801`), non nella conoscenza |
| 080, 120 | sabbiatura e spruzzatura al plasma, tempo massimo tra le due | SPM, capitolo 70-49 |
| 120 | la scheda della metallizzazione e la 110 citata | elenco delle schede; chi ha fatto il ciclo |
| 060, 140 | quote e controlli dei task `…220-265`, `…220-267`, `…200-268` | manuale motore stadio 6 |

### Riprova in QA con MG177-MG183 · 11-12 pomeriggio

Le prove del Passo 1 di `COPILOT.md`, dopo Aggiornare, Salvare e la pipeline.

| # | Ciclo | Doveva uscire | È uscito | Giusto? |
|:-:|---|---|---|---|
| 1 | `e9b74c84` A3 errori | 3 Error; 060 N/A collaudo finale; 025 Task Code «il ciclo cita …» | 3 Error (025 numeri, 025 Task Code, 040); 060 N/A «collaudo finale e controllo dei documenti»; nella 025 la cella si ferma a «…350-070.» | ✅, tranne «il ciclo cita»: c'è nel testo ma la cella lo tagliava alla parentesi (corretto con MG184) |
| 2 | `3896…` A1 errori | 6 Error; 005 N/A nota; 050 numeri e limite al contrario | 6 Error (010, 030, 040 ×2, 050 ×2); 005 N/A «Nota con le fonti del ciclo»; 050 «Numeri diversi (4 → 2) e limite al contrario («MINORI DI 0,38» contro «INDICATIONS over 0.38»)»; 075 N/A collaudo finale | ✅ |
| 3 | `f355dc3c` A1 stadio 7 con errori | 030 numeri e «diverso»/«uguale»; 050 punto dell'elenco | 5 Error; 030 «Numeri diversi (30 → 10, 0,5 → 1,5) e l'italiano dice «diverso», l'inglese «uguale»»; 050 Warning «Punto dell'elenco diverso… punto 1: valori solo in inglese (0.015)»; 005 e 075 N/A | ✅ (060 Warning «non basta»: MG130, messo da parte) |
| 4 | stadio 6 B1 | 080 scheda N/A; fonti «in nessun file del manuale» | «Validation Passed»; 080 scheda N/A; fonti «non è in nessun file del manuale … nella conoscenza»; in più 010 N/A «prelievo e identificazione» (MG180) | ✅ |
| 5 | `737dec71` DR, S/N vuoto, condition 2 | serial dal DR se una sola pala ha la condition 2, se no Warning | Warning «il DR citato ha recommendation per 3 serial number diversi, 2 con la condition 2» | ✅ due pale hanno la condition 2: giusto non scegliere |
| 6 | `04ecaabe` A1 stadio 7 giusta | «Validation Passed»; 005 e 075 N/A | «Validation Passed», 0 Error; 005 e 075 N/A; 040 Warning «Class I non compare nei documenti forniti (classi da A a H)»; 060 Warning «non basta» | ✅ (040 e 060: Warning che cambiano, MG130) |
| 7 | stadio 5 A1 | 010 N/A | non ancora fatta | — |

**Il ciclo DR `737dec71`** (prova 5; è la stampa giusta da cui vengono `22f586bb` e `8951…`):
1 Error sulla 060, l'errore vero noto («lente con ingrandimento superiore a 4X» in italiano,
«magnification not to exceed 4X» in inglese: vale l'inglese). Gli altri:
- fonti: DR Warning (serial non scelto, vedi sopra); manuale OK;
- 005 OK (trovato nella procedura del DR); 020 N/A; 040 e 050 OK, scheda della 050 OK;
- 010 Warning «il manuale non tratta questa operazione, ma la descrizione ha un limite: da
  guardare»: il «limite» è «profondità massima dei difetti» da scrivere (in `22f586bb` è
  l'errore noto «minimo» contro «massimo»); targa ZC/454 Warning «attiva ma non nei dati delle
  targhe»;
- 030 Task Code Warning «incompleto: c'è solo la sezione 70-42-00» (è la stampa);
- 060 scheda Warning: il task accanto alla scheda non è nella conoscenza;
- 080 N/A (DT), 090 N/A (collaudo finale).

**Da rivedere:**
1. ✅ **025 dell'A3:** la frase diventa «Task code non nel manuale, probabilmente sbagliato:
   …350-070; il ciclo cita …350-029 (nel manuale ci sono anche …)»: nella cella resta fino a
   «il ciclo cita …» (MG184).
2. **040 e 060 di `04ecaabe`:** Warning che cambiano da una prova all'altra (MG130, messo da
   parte).

### EJ200 A3 · stampa nuova · 11-12

**Stampa:** EJ200 di prova, 13 operazioni, una RDR citata (issue 01). Nome del file senza
«errori» e i limiti della raccordatura uguali tra la 020 e la 040: sembra giusta. Solo esiti,
controlli e numeri di operazione (regola EJ200).

| Op. | v2 (QA, «Completed with Errors» per la 050, 0 Error) | Giusto? |
|---|---|---|
| Fonte | Warning «issue diversa: il ciclo cita la 01, c'è la 02, più recente» | ✅ da guardare: cosa cambia nella 02 |
| 005 | OK | ✅ |
| 010 | N/A «prelievo e identificazione» (MG180) | ✅ |
| 015 | N/A (presa in carico) | ✅ |
| 020, 030, 035, 040, 060 | OK, task OK; schede N/A grigio (EJ200) | ✅ |
| 050 | Warning «errore tecnico: riprovare»; in cima «il modello non ha risposto in tempo» | ➖ non controllata: rifare la validazione |
| 070 | OK; Task Code Warning «codici non trovati nei documenti citati» | ✅ i codici SP.ORIG. non sono nelle RDR (MG89) |
| 080 | Warning «il manuale non basta»: controllo visivo della marcatura della 070 | ➖ come la 035 di `e9b74c84`: un controllo dell'operazione prima, senza limiti suoi (ora N/A, MG186) |
| 090 | N/A (DT) | ✅ |
| 095 | N/A (collaudo finale) | ✅ |

**Da rivedere:**
1. **050:** il modello non ha risposto entro il tempo: rifare la validazione (prima volta che
   capita in QA). Il titolo diventa «Completed with Errors» anche con 0 Error: è voluto, il
   ciclo non è stato controllato tutto.
2. ✅ **080:** «controllo visivo della … eseguita in OP.N» senza limiti suoi: deciso
   dall'utente l'11-12, il «non basta» del modello ora diventa N/A (MG186).

**Da controllare a mano:** fonte (che cosa cambia la issue 02 della RDR); 020 e 040 i limiti
della raccordatura nella RDR; 030, 035, 050, 060 le schede `PG …` nell'elenco delle schede;
050 l'attacco chimico (la v2 non l'ha controllato); 070 la marcatura nel documento dei codici
SP.ORIG.

## 3. Documenti che mancano

Da cercare e, se serve, ingestionare. Si aggiunge una riga quando un ciclo li cita e la v2 non
li trova.

| Documento | Visto in | Effetto sulla v2 | Stato |
|---|---|---|---|
| M4, M5, M6 | piano della grande ingestion (MG73) | «Manuale non ancora caricato» | da ingestionare |
| M3: un capitolo; M1: 3 task | piano della grande ingestion | task non trovati | da ingestionare |
| Manuale motore pale stadio 6: REPAIR 001 (sezione 31) | cicli stadio 6 (7-12), stadio 6 B1 (11-12) | il task sembra inesistente (MG142) | da cercare |
| Manuale motore stadio 5: testo del subtask `…220-001` (ispezione con lente 10X) | stadio 5 A1, 060 | Warning «c'è solo il titolo del subtask» | da cercare e reingestionare |
| Dettagli tecnici delle operazioni (documenti dell'officina allegati al ciclo) | stadio 5 A1, 010 | non controllabili | non sono manuali: restano a mano |
| Manuale motore stadio 6: task `…220-265`, `…220-267`, `…200-268`; SPM `…340-031` | stadio 6 B1, 060, 120 e 140 | Warning «non nella conoscenza» | da cercare |
| Documento della classe dell'acido | 2 errori noti non trovati (`V1_CONTRO_V2.md`) | errore non visto | da cercare |
| DT delle operazioni (docx, non su S3) | `e9b74c84` 050, `3896…` 070, stadio 5 A1 070, `04ecaabe` 070 | N/A «niente da confrontare» | funzionalità futura (`FUNZIONALITA_FUTURE.md` 1) |
| Modulo checklist del collaudo finale | `e9b74c84` 060 | Warning invece di N/A | non serve: è un modulo di qualità |

## 4. Casi particolari

- **Operazione eventuale** (025, 035 in `e9b74c84`): si annulla se non c'è metallo in rilievo
  (lo dice la 010). Il collaudo della 035 si riferisce alla 025: è giusto, la v1 dà Error.
- **Rimando «op.10»** giusto quando l'identificazione è davvero la 010 (qui sì).
