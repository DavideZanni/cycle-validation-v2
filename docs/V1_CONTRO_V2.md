# v1 contro v2

v1 da `CONFRONTO_V1_14_CICLI.md`; v2 dalla versione finale (campagne, prova senza modello,
`eval rigioca`) e, per EJ200, da `prova-ej200` sul PC. Claude lo aggiorna dopo ogni prova.

✅ v2 meglio · ❌ v2 peggio · ➖ pari · 🔶 misurato su troppo poco · ⬜ non misurato

## 1. Pronti per il passo dopo?

Si passa quando tutte le righe sono ✅ (soglie proposte da Claude).

**A · QA**

| | Cosa | Soglia | Oggi |
|:-:|---|---|---|
| ✅ | Falsi errori sulle stampe giuste | 0 | 0 |
| ✅ | Errori trovati sulle 19 operazioni della v1 | ≥ 15 | 16, dal solo codice |
| ✅ | Errori stabili (3 prove), piccolo / grande | ≥ 70% / ≥ 60% | 96% (43/45) / 100% (31/31) |
| ✅ | ERRATO da verificare; falsi OK | 0; 0 | 0; 0 |
| ✅ | Stampe lette; lettura contro la v1 | 14/14; uguale | 14/14; le sole differenze sono errori noti |
| ✅ | Banco di prova (errori messi sulle 14 stampe) | ≥ 90%, 0 falsi | 290 su 292, 0 falsi |
| ✅ | Costo; tempo per ciclo | ≤ 0,05 $; ≤ 2 min | 0,007-0,011 $; 14 s |
| ✅ | Test; avvio con 2900 documenti | 0 `failed`; ≤ 2 min | 0; 4,2 s |
| ⬜ | `kb-check` e prova di controllo dopo la grande ingestion | nessun errore, 0 falsi | — |

**B · EJ200 in QA**

| | Cosa | Soglia | Oggi |
|:-:|---|---|---|
| ❌ | Cancello A | tutto ✅ | no |
| 🔶 | `prova-ej200`: stampe e copie cieche (MG92) | tutte; 0 sfuggite su 30 | 3 su 3 (0 errati); 7 copie: 6 ERRATO, 1 da guardare, 0 sfuggite |
| ✅ | Testi EJ200 cancellati (sul PC e dal frontend, MG88) | sempre | sì |
| ✅ | EJ200 rotta non ferma MOS e DR (MG44) | sì | sì |
| ⬜ | ERRATO EJ200 visti da un esperto | 0 falsi | — |

**C · Produzione**

| | Cosa | Soglia | Oggi |
|:-:|---|---|---|
| ❌ | Cancelli A (e B, se va EJ200) | tutto ✅ | no |
| ⬜ | QA: MOS e DR veri, con e senza serial | nessun errore tecnico | — |
| ⬜ | QA: targhe vere | 0 targhe giuste ERRATO | dal PC 3269 macchine, dalla stessa tabella della v1 (MG108) |
| ⬜ | Esperto su 5-10 risultati QA | 0 falsi, ≥ 80% trovati | — |
| ⬜ | Avvisi per ciclo | ≤ 5 | 2,2 piccolo, 3,4 grande |
| ⬜ | Accessi EJ200; ritorno alla v1 | solo `cv_ej200` e `all`; provato | ok nei test; — |

## 2. Aspetto per aspetto

| Aspetto | | v1 | v2 |
|---|:-:|---|---|
| Falsi errori, stampe giuste | ✅ | 6 | 0 |
| Errori trovati (19 op.) | ✅ | 15 | 16 (18 con la grande ingestion) |
| Prova di ogni errore | ✅ | testo libero | frase del manuale ritrovata |
| Cosa non ha controllato | ✅ | non lo dice | `[non controllabile]` e `[da guardare]` |
| Avvisi per ciclo | ❌ | 1-2 | 2,2-3,4 |
| Stabilità | ✅ | non misurata | errori noti 3 prove su 3 |
| Codici di task | ✅ | col modello | dal codice |
| Numeri, limiti, negazioni in una lingua | ✅ | solo inglese | due lingue, dal codice |
| Schede, macchine, task contro testata | ➖ | sì | sì; anche nei DR |
| Redshift che non risponde | ✅ | targa non controllata, senza dirlo | Warning «registro non raggiungibile» |
| Classe dell'acido | ❌ | sì | manca il documento (MG73) |
| Stampe lette | ✅ | 10/14 (si ferma sui DR senza serial) | 14/14 |
| Lettura e ricerca | ✅ | modello, somiglianza | parser, codice esatto |
| Costo e tempo | ✅ | non misurati | 0,007-0,011 $, 14 s |
| Conoscenza nuova o rotta | ✅ | — | ricarica ogni 5 min; rotta: si dice quale file |
| EJ200 | ❌ | in produzione | solo sul PC; mancano 3 fonti su S3 e la QA |

## 3. Errore per errore (14 cicli noti)

✔ trovato · — mancato.

| Stampa · op. | Errore | v1 | v2 | Manca |
|---|---|:-:|:-:|---|
| c5ff3cd6 030 | scheda tolta | ✔ | avviso | regola |
| c5ff3cd6 040 | un numero | ✔ | ✔ | |
| f355dc3c 010 | tre numeri, in italiano | — | ✔ | |
| f355dc3c 030 | numeri e parole | ✔ | ✔ | |
| f355dc3c 040 | la classe | — | — | documento |
| f355dc3c 050 | frase al contrario, in italiano | — | ✔ | |
| 38960731 010 | limiti in inglese | ✔ | ✔ | |
| 38960731 030 | task, una cifra | ✔ | ✔ | |
| 38960731 040 | macchina, scheda, task | ✔ | ✔ | |
| 38960731 050 | numero, parola, scheda | ✔ | ✔ | |
| 5ff17062 010 | tre numeri, in italiano | — | ✔ | |
| 5ff17062 030 | numeri e parole | ✔ | ✔ | |
| 5ff17062 040 | la classe | ✔ | — | documento |
| 5ff17062 050 | limiti e negazioni | ✔ | ✔ | |
| 8d3c673c 100, 110 | scheda e task | ✔ | ✔ | |
| 8d3c673c 140 | numero in una lingua | ✔ | ✔ | |
| e9b74c84 025 | numero e task | ✔ | ✔ | |
| e9b74c84 040 | una parola in inglese | ✔ | ✔ | |
| **Totale** | | **15** | **16** | 2 documento |

Falsi errori della v1 sulle stampe giuste: 04ecaabe (fonte, 040), 4e64d49a (fonte), 8bdb25d5 030,
2d724fba 030 e 040. La v2 non ne dà. Fuori dal confronto (la v1 non dà risultati: DR e cicli
veri) la v2 trova tutti gli errori veri, 3 prove su 3.

## 4. Cicli nuovi dal frontend (3-12 e 4-12)

Stesso PDF nella v1 (in azienda) e nella v2 (in locale). Solo le differenze.

| Ciclo · op. | v1 | v2 | Chi ha ragione |
|---|---|---|---|
| combinata · 030 | Error aree «contraddittorie» | OK | ✅ v2: due casi con il loro titolo |
| combinata · 065 | task letto a metà | task intero, OK | ✅ v2 |
| kaizen · fonte, 090, 130 | Warning «incompleto», targa | OK | ✅ v2 |
| kaizen · 060 | Error: «op.10» non è l'identificazione | Warning «da guardare» (MG124) | da sapere dall'utente |
| kaizen · 100, 110 | Error scheda + codici d'origine | Error scheda | ➖ |
| A3 · 005, 035 | OK | Error (subtask e testo diversi tra le lingue) | ✅ v2, se gli errori sono veri |
| A1 · 040 | Error: SP.ORIG non va bene | OK | ✅ v2: M1 cita i due task con la classe I |
| A1 · 050 | OK | Warning, verifiche in disaccordo | da controllare |
| A3 st.6 · 025 | Error: grana 500 non nell'SPM | OK, «da guardare» | ✅ v2: l'SPM permette la tela senza grana |
| A4 · 060, 070 | OK | Warning: «OP.10» è la NOTE | ✅ v2, se l'errore è vero |
| A4 · 090, 100, 130 | Warning macchina e scheda | OK | ✅ v2 |
| A4 · 140 | OK | non controllabile | ➖: l'inglese ha «FPI non richiesto», l'italiano no; nessuna lo vede |
| DR 737dec71, la stampa giusta (`-`) · esito | — | 1 Error: 060, l'errore vero noto («superiore» contro «not to exceed» 4X; il DR dice «not to exceed»: è sbagliato l'italiano); 030 Warning «task incompleto»; dal 7-12 la 030 si confronta con la procedura della D.R. (MG141), prima «fonte assente» | ✅ v2 |
| DR 737dec71 con serial, condition 1 (`Repair`) · esito (7-12) | — | DR e manuale OK; 1 Error: 060 (l'errore vero); 030 confrontata con la procedura della D.R.: OK con «da guardare» (MG141); 020, 080, 090 N/A | ✅ v2 |
| DR 737dec71 in QA (11-12), S/N vuoto, condition 2 · esito | — | 1 Error: 060, l'errore vero; DR Warning «3 serial, 2 con la condition 2» (MG183: non sceglie, giusto); 010 Warning «da guardare»; 030 Warning «task incompleto» | ✅ v2 |
| DR 22f586bb (`-`) · esito | si ferma (dati DR) | 5 Error: 010, 030, 050, 060 (e la scheda) | ✅ v2: gli errori noti, come nella prova senza modello |
| DR 22f586bb · non detti | — | 030 «remove till 0.2 inch» solo in inglese; 050 classe A (il materiale TIAL contro INCO718 dal 4-12 sì, MG136) | ➖ le operazioni sono già Error per altro |
| DR con serial (condition 2 = `Accept as is`) | Error DR, ciclo fermo, riquadro «Pipeline issues» | ciclo fermo; dal 4-12 riga DR in azzurro «Riparazione non prevista dal DR», con le condition giuste (MG134, MG137), senza «1 error», e il riquadro con testo neutro (MG135) | ✅ v2: stessa decisione, detta come scelta del DR e non come errore |
| DR con serial, condition 1 (`Repair`) · esito | 4 errors | 6 errors (5 prima di MG136; visto dal frontend il 4-12) | ✅ v2 |
| DR con serial, condition 3 (`Repair`) · esito | — | 6 errors, gli stessi della condition 1; solo 090 N/A invece di Warning «il manuale non basta» (il modello non risponde sempre uguale); dopo MG138 la condition 1 dà 090 N/A 2 volte su 2 | ✅ v2: stessa `Repair`, stesso esito |
| … · 010 «massima» contro «min» | Warning (DR «vuoto»), errore non visto | Error | ✅ v2: la v1 legge solo l'inglese |
| … · 030 | Error DR diverso; Error macchina falso (la stessa macchina della stampa giusta) | Error DR diverso | ✅ v2 |
| … · 050 | Error scheda; dice anche la scheda e la classe giuste | Error scheda; dal 4-12 anche il materiale (MG136) | ➖ la v1 suggerisce meglio la correzione |
| … · 060 | Error limite, Warning scheda | Error limite, Error scheda (altro motore) | ✅ v2 |

**A1 stadio 7 «con errori» (7-12).** È 04ecaabe con 8 errori messi dall'utente. Si trovano
confrontando la stampa con il testo originale in `CONFRONTO_V1_14_CICLI.md`.

| Errore messo | v1 | v2 |
|---|---|---|
| 010: limiti 8/10/7 in italiano, 4/2/2 in inglese | Warning «limiti non nei manuali» ❌ | Error ✅ |
| 030: «30 volte» contro «10 times» | ❌ (legge solo l'inglese) | Error ✅ |
| 030: «0,5 volte» contro «1.5X» | ❌ | Error ✅ (stessa riga) |
| 030: «rugosità … differenti» contro «maintain … roughness» | ❌ | ❌ (la 030 è Error per i numeri, la frase non è detta; MG150) |
| 030: SP.ORIG. …60-00-350-005 al posto di …42-00-350-002 | Error, con il codice giusto ✅ | Warning «non controllabile» (MG148) |
| 040: etchant classe A in italiano, classe I in inglese | OK ❌ | Error, con la riga dell'SPM (classe A = leghe di magnesio) ✅ |
| 050: «sono ammesse cricche» contro «indications less than 0.015 inch … need not be evaluated» | OK ❌ | OK ❌ (MG149) |
| 050: targa diversa nella pagina dopo | OK ❌ | Error ✅ |
| Falsi Error | 050 scheda: «il codice d'origine non esiste» (è lo stesso dell'originale) | nessuno |

Conto (7-12): v1 1 su 8 e 1 falso; v2 5 su 8 detti come Error, 1 come Warning, 0 falsi.
In QA (11-12, è `f355dc3c`): v1 uguale (1 su 8, 1 falso); v2 6 su 8 come Error (anche il task
della 030, MG148), «cricche» della 050 come Warning vago, «rugosità» non detta, 0 falsi. Dopo
MG181 «cricche» ha il suo avviso e «rugosità» sta nella frase dei numeri (`VALIDAZIONI_QA.md`).
Stessa stampa giusta in QA (11-12): v2 «Validation Passed» (040 Warning che cambia, MG130); v1
1 errore falso (040 scheda) e un Warning falso sulla 010.
Stadio 6 B1, stampa nuova giusta (QA, 11-12): tutte e due «Validation Passed»; v2 un Warning
falso (080 scheda, corretto da MG182), v1 un avviso inutile (040 scheda).

Stessa stampa senza errori (7-12): v2 «Validation Passed», solo 060 Warning «il manuale non
basta»; v1 1 Error falso sulla 040 (scheda: «…110-033 non esiste», ma l'SPM della raccordatura
lo cita quattro volte). ✅ v2.

**A3 stadio 7, stampa giusta (7-12)** (è 4e64d49a): v1 e v2 «Validation Passed», tutte OK o N/A.
La v2 aggiunge «da guardare» onesti (grana 500 e numero del subtask non scritti nell'SPM, divieto
della matrice vetrificata solo per il titanio). La v1 a ottobre aveva un Error falso sulla fonte e
due «task incompleto»: oggi niente. ➖ pari.

**A1 stadio 5 GENX-2B (7-12).** Ciclo nuovo: non è tra i 14, quindi non c'è un originale da
confrontare. Giudizio con l'SPM (foto del 7-12) e con quello che fanno i 14 cicli.

| Operazione | v1 | v2 | Chi ha ragione |
|---|---|---|---|
| 010: «dettagli tecnici OP. 45-50 del ciclo» tecnico (un altro ciclo) | OK | Warning «il ciclo non ha l'operazione 045» | ❌ v2: il rimando è a un altro ciclo (MG151) |
| 020: presa in carico con una targa di controllo | Error targa: «serve la targa della presa in carico» ❌ | OK ✅ | ✅ v2: nella conoscenza quella targa ha anche «presa in carico» tra le funzioni |
| 030: 0,05 mm dopo la raccordatura a macchina | Warning «non nei documenti» ❌ (l'SPM lo dice, per il titanio) | OK con nota «riguarda parti in titanio» ✅ | ✅ v2 |
| 040: attacco …110-033 | Warning task «incompleto» e Error scheda «non esiste» ❌ (l'SPM lo cita quattro volte) | OK ✅ | ✅ v2 |
| 050: scheda dell'FPI di tutto il pezzo con il task dell'FPI locale …230-002 | Error scheda: «per questa scheda il task è …230-001; per …230-002 la scheda è quella locale» | OK | ✅ v1: nella conoscenza la scheda usata è «post emulsified lev.3», quella dopo è «lev.3 local remover»; nei 14 cicli …230-002 va sempre con la scheda «local remover» (MG152) |
| 060 | OK | Warning «il manuale non basta» | come stadio 7 |

Conto: v1 3 Error, 2 falsi (020, 040) e 1 vero (050); v2 nessun Error (l'errore della 050 non lo
vede, MG152) e 1 Warning falso (010). La 060 «il manuale non basta» viene dal subtask citato
che ha solo le cricche (MG154).

Da sapere dall'utente: se «op.10» (kaizen, A4) e le frasi solo in italiano (A3 st.6 050, A4 020
e 160) sono errori veri.
