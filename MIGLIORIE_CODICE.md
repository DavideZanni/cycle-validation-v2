# Migliorie del codice

Che cosa è stato migliorato nelle pulizie del 24 e 25-12, e che cosa resta. I percorsi partono da `validazione/`, quando non
c'è scritto altro. **Misurato** = provato qui, con AWS e modello finti. **Manca la prova vera** = va visto in QA. Le
migliorie chieste dal cliente restano in `validazione/docs/FUNZIONALITA_FUTURE.md`.

## Che cosa resta

Il codice è scritto; queste cose le può fare o decidere solo una persona.

| # | Che cosa | Chi | Perché |
|---|---|---|---|
| 4.1 | Controllare che il repository sia privato | utente | GitHub → Settings → General → Danger Zone → Change visibility. **Prima di tutto** |
| 4.3 | Accendere le metriche (`ENABLE_CLOUDWATCH_METRICS=true`) e creare gli allarmi | chi gestisce AWS, poi utente | serve un permesso; soglie in `DOCUMENTAZIONE.md`, 13.6 |
| 2.1 | Accendere il massimo alla fila (`API_MAX_QUEUE`, per esempio 20) | utente | è una risposta nuova (503): prima si avvisa il frontend |
| 3.1 | Scegliere il massimo di sessioni per ciclo (`agent.max_sessions`) e un avviso di spesa AWS | utente e chi gestisce AWS | troppo basso lascia operazioni non controllate; la cifra va scelta guardando il ciclo più lungo |
| 1.8 | Versioni vecchie su S3 accese e un ripristino provato | chi gestisce AWS | `controlla-qa` dice se sono accese |
| 1.7 | Le issue dei manuali con le lettere esistono? B è più nuova di A? | cliente | oggi si dà per buono di sì |
| 6 | `confronta` su RDR e cicli veri | utente, dopo la domanda G1 | dice quali regole di `generazione/config/operazioni.yaml` cambiare |
| 1.1, 2.2 | Provare una scansione in QA | utente, `COPILOT.md` passo 13 | mai viste con Bedrock vero |

I messaggi pronti per chi gestisce AWS e per il frontend sono in `validazione/docs/COPILOT.md`, passo 15.

## Già fatte

| Miglioria | Misurato |
|---|---|
| Scansioni: niente `temperature` ai modelli nuovi, spazio per il ragionamento | richiesta controllata con Bedrock finto; **manca la prova vera** |
| Tempi massimi AWS (`services/aws.py`), query di Redshift fermata allo scadere | con un servizio che non risponde: 20 s per Redshift e CloudWatch; prima 60 s per tentativo |
| Nuovi tentativi del modello: attese un po' a caso, mai oltre il tempo del ciclo | test |
| I file si leggono quando c'è posto | 4 richieste in fila da 60 MB: da 249 a 9 MB |
| MOS e DR scambiati: si continua con il tipo giusto | provati i 5 scambi dal servizio, con PDF inventati |
| Un file che non è un ciclo si rifiuta prima del modello | 0 $ invece di una lettura con il modello |
| DT, data module e RN nel riquadro sbagliato vanno al loro posto | 10 DT da 10 pagine: 0,16 s |
| Ricerche del modello che possono non finire: rifiutate | 6 espressioni cattive ferme subito, prima 1,4 s già su 24 caratteri |
| Richiesta annullata: i testi EJ200 si tolgono dal disco | test |
| PDF con una pagina rovinata: prima «Errore interno», e un DT così fermava tutto. Ora si dice la pagina | 1.500 PDF rovinati a caso: 0 errori interni (prima 124 letture su 800) |
| Testo di un manuale con caratteri non validi: si legge lo stesso | test |
| Controlli a ogni push (`.github/workflows/controlli.yml`) | stessi passi nello stesso contenitore: 55 s |
| 25-12: DT e data module scansionati, 4 pagine di un file insieme | 8 pagine con un modello finto da mezzo secondo: da 4,5 a 1,5 s |
| 25-12: i task della stessa famiglia SPM si cercano una volta per documento | su 2.900 righe: 392 ms la prima volta, poi meno di 0,1 (prima ogni volta) |
| 25-12: i valori di un documento restano in memoria anche con DT lunghi | 80 valori contro 800 KB di testo: da 164 a 0,3 ms |
| 25-12: generazione, l'Excel che non si può scrivere lo dice e non resta a metà | test |
| 25-12 (1.1): un tempo solo per tutta la richiesta, scansioni comprese; le pagine si fermano prima, per lasciare tempo ai controlli | trascrizione finta lenta: risposta parziale, con i file non letti nelle note |
| 25-12 (1.2): la chiamata a Bedrock si chiude a 90 s come la sua sessione (300 s per la lettura del ciclo) | test; **manca la prova vera** |
| 25-12 (1.3): due richieste uguali insieme, la seconda aspetta la prima; se la prima fallisce riparte | test: una sola validazione |
| 25-12 (1.5): la pulizia dei testi EJ200 non ferma le altre richieste | test |
| 25-12 (1.6): memorie con un massimo (500 pagine, 5.000 codici, 5.000 task), escono le più vecchie | test |
| 25-12 (1.7): disco pieno detto chiaro; issue con le lettere in ordine; due `prova-ej200` insieme non si cancellano i testi | test; il blocco del file su Windows **non è provato** |
| 25-12 (1.8): `controlla-qa` dice se S3 tiene le versioni vecchie | test con S3 finto |
| 25-12 (2.1): massimo alla fila, **spento** | test: 503 subito |
| 25-12 (2.2): cartellini e data module scansionati, 4 file insieme, note nello stesso ordine | test |
| 25-12 (2.3): tabelle con migliaia di linee | 18.000 linee e 3.000 caratteri: da 2,6 a 1,05 s, stesse celle |
| 25-12 (3.1): massimo di sessioni per ciclo, **spento** | test |
| 25-12 (3.2): regola «nessun cambio di modello o prompt senza `campagna`» | in `validazione/CLAUDE.md` |
| 25-12 (4.2): librerie aggiornate alle versioni uscite da almeno due settimane, uguali nei due progetti | tutti i test, stessi esiti su 1.035 gruppi di risultati registrati prima e dopo |
| 25-12 (4.3): metriche per guasti, Redshift giù e attesa in fila, **spente** | test con CloudWatch finto |
| 25-12 (4.4): test in parallelo su GitHub | qui da circa 23 a 12 s; sul PC non cambia niente |
| 25-12 (5): tolti `kb/structured.py` e un test sempre saltato; `export_machines` diviso in parti | stessi test; `macchine` con Redshift vero **non è provato** |
| 25-12 (6): `cycle-generation confronta`: la bozza contro il ciclo vero, solo conteggi | esempi inventati |

La query si ferma davvero solo se il ruolo ha `redshift-data:CancelStatement`; senza, finisce da sola.

**Controllato e già a posto** (24-12): calcolo del programma 0,2 s su 160 operazioni, 125 pagine lette in 0,2 s; memoria
ferma, a parte i risultati tenuti per il riuso (al massimo 200); 8.390 richieste a caso alle altre rotte senza un errore
interno; 20.000 stampe e DT con righe rovinate senza un guasto; nessuna funzione inutilizzata; un solo avviso di sicurezza
sulle librerie, `pillow` 13.0.0 (GHSA-rr9w-vmjp-9cg9, senza versione corretta), su `ImageMath`, che non usiamo.

## Da non fare, e perché

| Tema | Giudizio |
|---|---|
| Spendere meno sul modello | un ciclo costa 0,007-0,013 $ (prove in QA): conviene lavorare per qualità e tempo, non per il costo |
| Scelta del modello | Haiku per i controlli va bene. Sonnet solo se `campagna` trova più errori: costa circa 20 volte [3] |
| Cache dei prompt | c'è già. Il minimo è 512 token per Haiku 5.5 e 4.096 per Haiku 4.5 [4]: controllare «cache» nel report |
| Raggruppare le chiamate (batch) | costa la metà ma risponde anche dopo ore, e l'utente aspetta |
| Più processi per contenitore | le memorie sono per processo: per più carico meglio più contenitori |
| Database, code di messaggi, ricerca per somiglianza | il codice sa già dove cercare |
| Python senza GIL | qui si aspetta la rete, non il processore |
| Dividere i file molto lunghi (`evaluation/trials.py`, `checks/operation.py`, `checks/technical_sheet.py`) | solo quando ci si lavora |
| Togliere il motivo `PUBBLICAZIONE_PARZIALE` | non lo produce più nessuno, ma serve a rileggere i report vecchi: resta |

**Ogni mese:** guardare gli avvisi di sicurezza e aggiornare le librerie a gruppi (`DOCUMENTAZIONE.md`, «Dipendenze»).
Il 25-12 sono rimaste ferme, perché uscite da meno di due settimane, le ultime di pypdfium2 (5.16.0), starlette e mypy.

## Fonti (viste il 23-12-2026)

Lette dai risultati della ricerca, non aperte per intero: prima di scegliere un modello conviene rileggerle.

1. <https://platform.claude.com/docs/en/models/haiku-5-5/migration-guide>
2. <https://docs.aws.amazon.com/redshift-data/latest/APIReference/API_CancelStatement.html>
3. <https://platform.claude.com/docs/en/about-claude/pricing>
4. <https://docs.aws.amazon.com/bedrock/latest/userguide/prompt-caching.html>
