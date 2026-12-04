# v1 contro v2

Numeri: v1 da `CONFRONTO_V1_14_CICLI.md`; v2 dalla versione finale (campagna e prova di
controllo sui civili, prova senza modello, `eval rigioca`) e, per EJ200, da `prova-ej200` sul PC
(3 stampe finte). Per ogni errore mancato si dice se manca il **documento** o il **controllo**.
Claude aggiorna il file dopo ogni prova.

✅ v2 meglio · ❌ v2 peggio · ➖ pari · 🔶 misurato su troppo poco · ⬜ non misurato

## 1. Pronti per il passo dopo?

Si passa quando tutte le righe del cancello sono ✅. Soglie proposte da Claude.

**A · QA**

| | Cosa | Soglia | Oggi |
|:-:|---|---|---|
| ✅ | Falsi errori sulle stampe giuste | 0 | 0 |
| ✅ | Errori trovati sulle 19 operazioni della v1 | ≥ 15 | 16, dal solo codice (prova senza modello) |
| ✅ | Errori stabili, piccolo | ≥ 70% | 96% (43/45, campagna del 30-11): tutti gli errori noti in 3 prove su 3; mancano 2 copie cieche (negazione in tutte e due le lingue, numero del manuale: WARNING) |
| ✅ | Errori stabili, grande | ≥ 60% | 100% (31/31) |
| ✅ | ERRATO da verificare | 0 | 0 nella campagna, piccolo e grande (e senza modello) |
| ✅ | Stampe lette | 14/14 | 14/14 |
| ✅ | Banco di prova: errori messi dal programma sulle 14 stampe, trovati dal codice | ≥ 90% per tipo, 0 falsi allarmi | 290 su 292 (numeri 95%, limiti, massimo/minimo, azioni e DR 100%), 0 falsi allarmi; uguale sul PC con la conoscenza vera |
| ✅ | Lettura della stampa contro la v1 | uguale, tranne gli errori noti | operazioni 105 su 105; targhe 104 su 105 e schede 21 su 22: le 2 differenze sono errori noti |
| ✅ | Falsi OK (errori noti mancati con CORRETTO) | 0 | 0 nelle 12 prove del 30-11 (`base_oggi` e MG102, piccolo e grande); prima 0,3-1,0 a prova sul piccolo. La copia cieca con il limite invertito è trovata 3 prove su 3 |
| ✅ | Costo per ciclo | ≤ 0,05 $ | 0,0072 $ piccolo, 0,0109 $ grande con MG102 (il più caro 0,025 $); prima 0,011 e 0,019 $ |
| ✅ | Tempo per ciclo | ≤ 2 min | 14 s sulle 14 stampe con MG105 (il più lento 34 s; uguale il 3-12); prima 20 e 30 s |
| ✅ | Test | 0 `failed` | 0 |
| ⬜ | `kb-check` dopo la grande ingestion | nessun `Errore:` | — |
| ⬜ | Prova di controllo sul grande | 0 falsi errori, errori stabili non in calo | — |
| ✅ | Avvio con 2900 documenti | ≤ 2 min | 4,2 s (finto) |

**B · EJ200 in QA**

| | Cosa | Soglia | Oggi |
|:-:|---|---|---|
| ❌ | Cancello A | tutto ✅ | no |
| ❌ | `prova-ej200`: stampe validate | tutte | 3 su 3 validate (1-12): 15 corretti, 0 errati, 3 da guardare, 18 non controllabili, 0,028 $; la stampa da 26 operazioni non controllata (mancano le sue 3 fonti, MG91). Senza elenco degli errori la misura sono le copie cieche (sotto) e MG93 (civili senza inglese: 22 su 45 e 15 su 31 stabili, 0 falsi errori) |
| 🔶 | `prova-ej200`: copie cieche EJ200 (MG92) | 0 sfuggite su almeno 30 copie | 7 copie: 6 ERRATO, 1 da guardare, **0 sfuggite**, 0,015 $. Servono più stampe |
| ✅ | `prova-ej200`: cartella temporanea cancellata | sempre | sì |
| ✅ | EJ200 dal frontend in locale (MG88): testi cancellati dopo la validazione | sempre | sì: 5 validazioni dal frontend (1-12), nessun file rimasto (3-12) |
| ⬜ | ERRATO EJ200 visti da un esperto | 0 falsi | — |
| ✅ | EJ200 rotta non ferma MOS e DR (MG44) | sì | sì (test) |

**C · Produzione**

| | Cosa | Soglia | Oggi |
|:-:|---|---|---|
| ❌ | Cancelli A (e B, se va EJ200) | tutto ✅ | no |
| ⬜ | QA: un MOS e un DR veri, con e senza serial | nessun errore tecnico | — |
| ⬜ | QA: targhe vere (Redshift) | 0 targhe giuste ERRATO | dal PC lette 3269 macchine attive (3-12); in QA da capire quale tabella usa la v1 (MG108) |
| ⬜ | Esperto su 5-10 risultati QA | 0 falsi, ≥ 80% trovati | — |
| ⬜ | Avvisi per ciclo in QA | ≤ 5, `[da guardare]` ≤ 2 | 2,2 piccolo, 3,4 grande con MG102 (prima 3,7 e 4,3); sul grande restano 3,0 «evidenza non trovata» e 0,9 «fonte assente» per ciclo, da misurare in QA |
| ⬜ | Accessi EJ200 in QA | solo `cv_ej200` e `all` | ok nei test |
| ⬜ | Ritorno alla v1 (`qa --torna-alla-v1`) | provato | — |

## 2. Aspetto per aspetto

| Aspetto | | v1 | v2 |
|---|:-:|---|---|
| Falsi errori, stampe giuste | ✅ | 6 | 0 |
| Errori trovati (19 op.) | ✅ | 15 | 16 dal solo codice; 18 con la grande ingestion (la classe) |
| Prova di ogni errore | ✅ | testo libero | frase del manuale ritrovata dal programma |
| «OK» vuol dire | ✅ | nessuna contraddizione vista | controllato con il manuale |
| Cosa non ha controllato | ✅ | non lo dice | `[non controllabile]` separato da `[da guardare]` |
| Avvisi per ciclo | ❌ | 1-2 | 2,2 piccolo, 3,4 grande (con MG83 e MG102). Restano «evidenza non trovata» (3,0 per ciclo sul grande) e documenti mancanti |
| Stabilità | ✅ | non misurata | misurata su 3 prove: tutti gli errori noti 3 su 3 |
| **Codici di task sbagliati** | ✅ | col modello, a volte «incompleto» su codici giusti | dal codice, senza modello: codice assente e fratelli presenti |
| Task dell'operazione contro la testata | ➖ | sì | sì (MG36) |
| Task di un altro stadio | ⬜ | sì | no: MG48 provata e tolta (nei nostri cicli nessun caso); si rivede con i cicli veri della QA |
| Numeri o limiti cambiati in una lingua | ✅ | solo inglese | due lingue, dal codice |
| Negazioni e frasi al contrario | ✅ | solo inglese | due lingue; 2 errori veri trovati in stampe «giuste» |
| Parola o materiale cambiati in una lingua | ➖ | la parola sì | azione diversa e «massimo» contro «minimo» dal codice (MG47, MG81); il materiale lo trova la scheda |
| Scheda sbagliata (motore, materiale, codice) | ➖ | sì (indice schede) | sì, dal codice (MG40); anche nelle stampe DR che la v1 non legge |
| Scheda tolta | ➖ | errore | avviso «Scheda mancante» (regola decisa) |
| Macchine non attive | ➖ | registro | stesso registro (Redshift); anche sul PC, dal file scritto con `macchine` |
| Due macchine per un'operazione | ✅ | non sempre | sì (MG37) |
| Classe dell'acido | ❌ | sì | manca il documento |
| Stampe DR senza serial (A6) | ✅ | si ferma | le legge |
| Stampe lette | ✅ | 10/14 | 14/14 |
| Lettura della stampa | ✅ | modello | parser, gratis e sempre uguale |
| Ricerca nel manuale | ✅ | per somiglianza (OpenSearch) | per codice esatto |
| 2900 documenti | ✅ | non misurato | stesso testo al modello; 4,2 s, 164 MB (finto) |
| Costo e tempo | ✅ | non misurati | 0,0072-0,0109 $; 14 s a ciclo sulle 14 stampe note (MG105) |
| Prove automatiche e test | ✅ | no | campagne, copie cieche, prova senza modello, banco di prova (310 errori messi sulle 14 stampe), oltre 1000 test |
| Frontend e accessi | ➖ | — | stesso payload, stesse regole |
| Conoscenza nuova senza riavvio | ✅ | — | sì, ogni 5 minuti |
| Conoscenza rotta all'avvio | ✅ | — | civile: non parte e dice quale file; EJ200: si spegne solo EJ200 (MG44) |
| EJ200 | ❌ | in produzione | sul PC, 3 stampe finte: 0 errati; copie cieche 6 trovate su 7, 0 sfuggite; dal frontend in locale funziona (MG88). Mancano 3 fonti su S3 e la QA |

## 3. Errore per errore

Le 6 stampe con errori che la v1 valida. ✔ trovato · — mancato.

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
| 8d3c673c 100 | scheda e task | ✔ | ✔ | |
| 8d3c673c 110 | scheda e task | ✔ | ✔ | |
| 8d3c673c 140 | numero in una lingua | ✔ | ✔ | |
| e9b74c84 025 | numero e task | ✔ | ✔ | |
| e9b74c84 040 | una parola in inglese | ✔ | ✔ | azione diversa, dal codice (MG47) |
| **Totale** | | **15** | **16** | 2 documento |

**Falsi errori sulle stampe giuste**

| Stampa · op. | v1 | v2 | Perché è falso |
|---|:-:|:-:|---|
| 04ecaabe fonte | ✘ | | il testo dice che è giusta |
| 04ecaabe 040 | ✘ | | scheda giusta |
| 04ecaabe 050 | | tolto (era 2/3) | «almeno 4» = «più di 4» (regola) |
| 4e64d49a fonte | ✘ | | come 04ecaabe |
| 8bdb25d5 030 | ✘ | | stessa istruzione |
| 2d724fba 030 | ✘ | | stessa regola |
| 2d724fba 040 | ✘ | | scheda giusta |
| 2d724fba 050 | | tolto (era 2/3) | come 04ecaabe 050 |

**Fuori dal confronto** (la v1 non dà risultati)

| Stampa | v2 |
|---|---|
| 22f586bb, 895167b9 (DR) | senza modello trovati tutti: 010 («massima» contro «min», MG81), 030 (un altro DR, MG76), 050, 060 |
| 737dec71 060; 414d85ca, 477abec8, ffadfe16 060 | errore vero; senza modello trovati tutti e quattro, sempre (MG75) |
| 298bc28e 035 | senza modello trovato: la riga cambiata ora si legge (MG77), azione diversa (MG47) |
| 64752871 050, 9a66895e 090, d8f8a3bd 100 e 150 (cicli veri) | falsi errori del codice (P15: «sabbiatura» in una condizione, «replace» per «ripristinare»), corretti in MG47 |
| 8d3c673c 070 | errore vero (P13): una targa cambiata, trovato |
| 8d3c673c 060, b1261d11 060 | falsi errori del codice (P13), tolti (MG78) |

Nelle campagne (3 prove) tutte le operazioni di questa tabella sono trovate in 3 prove su 3, e
nessun falso errore.

## 4. Cicli nuovi dal frontend (3-12 e 4-12)

Stesso PDF nella v1 (in azienda) e nella v2 (in locale). Numeri della v2; per la combinata tra
parentesi quelli della v1, che usa i numeri d'origine.

| Ciclo · op. | v1 | v2 | Chi ha ragione |
|---|---|---|---|
| combinata · fonti | 3 fonti | 3 fonti (dal 3-12) | ➖ |
| combinata · 030 (060) | Error: aree X e Y «contraddittorie» | OK | ✅ v2: sono due casi con il loro titolo |
| combinata · 055 (030 A2) | Error scheda «non esiste» | Warning scheda non nei dati | ➖ la scheda non è nelle schede di processo |
| combinata · 065 (140) | task letto a metà, correzione sbagliata | task intero, OK | ✅ |
| kaizen · fonte | Warning «task incompleto» (legge la sola sezione) | OK | ✅ v2: la nota ha anche «REPAIR» |
| kaizen · 060 testo | Error: «op.10» non è l'identificazione (+ aree X e Y, falso) | non confrontato (task non trovato) | ❌ v1 trova il rimando all'operazione sbagliata (MG124) |
| kaizen · 060 task | Warning «incompleto» | Warning (dal 4-12 «incompleto», MG123) | ➖ |
| kaizen · 070 | Error targa | Error: due targhe diverse nella stessa operazione | ➖ |
| kaizen · 090, 130 | Warning targa non nei dati, Warning task «incompleto» | targa OK, task non letto (MG122) | ✅ v2 senza i due falsi avvisi |
| kaizen · 100 | Error scheda, e i due codici d'origine non esistono | Error scheda (materiale) | ➖ scheda; i codici d'origine la v2 non li guarda (MG126) |
| kaizen · 110 | Error scheda (altro motore), codice d'origine non esiste | Error scheda (altro motore) | ➖ come la 100 |
| kaizen · 140 | Error testo e Error task (propone lo stadio sbagliato) | Error italiano/inglese | ➖ trovato da tutte e due; la v1 propone la correzione sbagliata |

| A3 · fonti | 2 fonti, il subtask SPM come in inglese (…-029) | 2 fonti, il subtask SPM come in italiano (…-035) | ➖ tutte e due OK: si vede solo dalla riga NOTE |
| A3 · 005 (riga NOTE) | non mostrata | Error: italiano …-035, inglese …-029 | ✅ v2, se l'errore è vero |
| A3 · 035 | OK | Error: in italiano «aree raccordate», in inglese «rimozione del metallo in rilievo» | ✅ v2, se l'errore è vero |
| A3 · 025, 030 | OK | OK, con «da guardare a mano» (grana 500, matrice vetrificata) | ➖ da controllare sull'SPM |
| A3 · resto | OK | OK; 020 e 050 N/A | ➖ |

| A1 · esito | 1 Error (040) | Passed con note | da capire: dipende dalla 040 |
| A1 · 040 scheda | Error: il task d'origine (SP.ORIG …110-033) non esiste, propone un altro task «Class I» | scheda OK, SP.ORIG trovato (MG126 zitto); nota: «classe I» e «gamma TiAl» non nominati, il testo elenca le classi A-H | da rivedere: il task …110-033 esiste (l'SPM lo cita nel blending, foto 15:40), quindi «non esiste» è falso; ma nel ciclo A4 la stessa operazione (attacco, gamma TiAl, classe I) ha SP.ORIG …24-01-110-034 e …110-033 solo come SP.FIAT. Se la classe I è solo nel …110-034, la v1 ha ragione sulla sostanza e la v2 l'ha mancato |
| A1 · 010 | Warning limiti | OK | da controllare su M1 (figura 801, foglio 3) |
| A1 · 030 | Warning distanze | OK | da controllare su M2 (subtask …350-002) |
| A1 · 050 | OK | Warning «verifiche in disaccordo, 2 su 3» | da controllare (limiti FPI, classe della scheda) |
| A1 · 060 | OK | Warning non controllabile (rimando a op.10) | ➖ |

| A3 st.6 · esito | 1 Error (025) | Passed, 2 Warning non controllabili (040, 060) | ✅ v2 (l'Error della v1 è falso) |
| A3 st.6 · 025 | Error: «crocus cloth 500 grit» non è nell'SPM; propone il divieto della matrice vetrificata (che è della 030) | OK, con «da guardare»: grana 500 non citata, il testo dice solo «fine» | ✅ v2: l'SPM (subtask …350-029, punto D.1.a) permette «fine abrasive stone, emery cloth, or crocus cloth» senza grana: Error v1 falso (foto 4-12, 15:48) |
| A3 st.6 · 040, 060 | OK | Warning non controllabile | ➖ il manuale non dice niente |
| A3 st.6 · 020, 050 | OK | N/A | ➖ |
| A3 st.6 · resto | OK (005 non mostrata) | OK, con «da guardare» | ➖ |

| A4 · esito | Passed, 4 Warning (060 limiti, 090 e 130 macchina, 100 scheda) | Passed, 3 Warning (060 e 070 rimando, 140 non controllabile) | ➖ |
| A4 · 060, 070 | OK sul rimando | Warning «da guardare»: «difetti identificati in OP.10», ma la 010 è la NOTE e l'identificazione è la 020 | ✅ v2, se l'errore è vero (come nel ciclo kaizen) |
| A4 · 060 | Warning: limiti D.T. e figura 903 non nel contesto | OK sui limiti | ➖ i limiti sono nel D.T., non nel ciclo |
| A4 · 090, 130 | Warning: macchina IM… non nei dati | OK | ✅ v2 (la macchina è nei dati della v2) |
| A4 · 100 | Warning scheda: «task …110-034 più specifico» | OK | ✅ v2: scheda e SP.ORIG vanno d'accordo |
| A4 · 140 | OK | Warning non controllabile | ➖; l'inglese ha in più «FPI non richiesto» e nessuna delle due lo vede |
| A4 · 020, 030, 150 | OK | N/A | ➖ |

Errori veri dei cicli «errori da kaizen», «A3 con errori», «A1», «A3 stadio 6» e «A4»: da sapere dall'utente (passo A e B di
`COPILOT.md`).

*Civili: esperimenti finiti, versione finale nella base. Prossimo: prove dal frontend, QA,
grande ingestion e prova di controllo sul grande. EJ200: almeno 30 copie cieche (MG92).*
