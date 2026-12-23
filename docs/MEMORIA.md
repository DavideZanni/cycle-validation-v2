# Memoria del progetto

I fatti da sapere, le migliorie, la v1 contro la v2 e le validazioni in QA. Come funziona il
programma: `DOCUMENTAZIONE.md`; cosa fare sul PC: `COPILOT.md`; la storia: git. Repository
privato dal 22-12, ma la regola resta: solo impronte, numeri di operazione, M1…M6, «SPM»,
«manuale motore» e task accorciati (`…350-029`).

## 1. Dove siamo (22-12-2026)

- **PC aziendale nuovo** (21-12; il vecchio si è rotto il 17-12): pronto (programmi,
  repository, certificati, AWS, `data/`, «CV v2», login, frontend, fotografia). Il 21-12 Salvare
  ha portato `main` su `develop`; la sera del 21-12 il deploy con MG195 è in QA (si vede: la
  preservazione è N/A fissa). Dopo le prime prove EJ200 in QA, MG197: «Nel catalogo: …» come
  prima frase del Task Code (la cella ne mostra una sola, prima si perdeva) e nel «Già
  segnalato» il nome della colonna («colonna Targa», non `machine_tag`): da portare in QA
  (fatto il 22-12), poi le prove in QA. Il ramo lo dice il blocco «Entrare nella v2», non la barra di VS Code
  (cartella dei progetti con più repository). 2.3 Blocco 2 porta su `develop` da qualunque ramo
  (mette da parte con `git stash` i file non salvati).
  Fatto senza PC dal 17-12: sul ramo `dt` il cartiglio del DT (ciclo, data uguale = Error,
  revisione, descrizione, «ATTENZIONE»); su `main` MG189-MG192; PVRM340 letta come PVRM320
  con la testata in più forme (MG196, 21-12: stampe vere non ci saranno).
- **QA del 22-12 (MG197 dentro), tre cicli EJ200:** corretti con MG199 (in QA dalle 11 del 22-12): la 020
  dice la differenza e non si ferma dentro una parentesi; i codici trovati altrove scritti una
  volta, con anche quelli che non ci sono; «Dato incerto» con il motivo; note degli OK solo con
  numeri o limiti che il manuale non scrive, mai nella 005; «prelievo e identificazione» non
  chiede la scheda per la parola «rivestimento». I numeri della marcatura (altezza, profondità)
  stanno in due data module che non sono nella conoscenza. L'utente può dare i cicli EJ200 veri
  (detto il 22-12: li può divulgare): Claude li tiene fuori dal repository.
- **QA del 22-12 con MG199, stampe a fianco, quattro cicli EJ200 (A3, C3, D1, C1):** 0 Error. Da
  portare in QA MG200: «sotto cartelle» non è un limite (D1 010 diventa N/A); «Verifiche in
  disaccordo» dice la differenza; il «non basta» della marcatura rimanda ai codici; niente «Forse
  intendevi» se la stampa scrive il codice in due posti (C1); trattini anche senza documento.
  Il modello non è stabile su due righe: D1 020 (prima Error, poi 2 verifiche su 3) e C3 080
  (prima OK, poi «non basta»). Per la 020 serve la pagina 3 della RI con le tabelle 1 e 2.
- **QA del 22-12 con MG199, altri due cicli EJ200 (C2 e «supporto cuscinetto»), stampe a
  fianco:** 0 Error, nessun esito falso, ma quasi niente è verificato: mancano le RI. Corretti,
  da portare in QA. MG201: la issue scritta solo in testata non si perde; niente «Forse
  intendevi» se il codice è uguale in due operazioni; «PRESA IN CARICO» da sola è N/A; la data
  D.T. accanto a «* FASE VITALE *» non entra nella descrizione. MG202: testata «METODO 2» e
  operazione «METODO 1» dello stesso documento → Warning (C2 005; da chiedere all'utente se è un
  errore voluto). MG203: testata PVRM340 letta anche quando il PDF riduce a uno gli spazi tra le
  colonne (prima il codice del ciclo si prendeva dietro la descrizione); nota vuota in testata =
  nessuna nota. MG205 (chiesto
  dall'utente: un 340 va sempre letto e analizzato): non si rifiuta se manca «EJ200», basta
  «PVRM340» o un codice `EJ…-`; con la tabella diversa legge il modello. MG204: la sola rimozione di protezioni e mascherature è N/A; la regola nuova del
  prompt non è ancora misurata con il modello vero. MG206 (deciso dall'utente il 22-12): negli
  EJ200 un numero, un limite, un materiale o un codice che i documenti non dicono è un Warning
  «Punto non trovato»; anche la frase nuova del prompt è da misurare. MG207: il payload ha
  `cycle_warnings_count` (MG208: tipo del documento per esteso in Reference, anche se manca) per la testata «Completed with Warnings» (fatto il 22-12, online; l'utente **non può modificare né mettere online il frontend**, detto il 22-12). Warning sulle
  schede EJ200: solo dopo le schede dal NAS (deciso il 22-12). Non corretto: le parole divise dal trattino a fine riga («RIPRI- STINO»),
  solo estetica.
- **QA del 22-12 con MG208, cinque cicli EJ200 rifatti:** C2 e supporto cuscinetto come atteso; un
  Error solo, D1 020. MG209: «Punto non trovato» segnalava anche note senza niente da cercare
  («materiale non nominato», «codice DT»; D1 025, C3 037, A3 050): ora il numero o il nome deve
  essere nella descrizione. 0,31 mm di A3 si calcola (MG193). La 020 di D1 mostrava la frase che
  corrisponde, non la differenza. D1 022: per una verifica su 3 il documento rimanda alla figura 4:
  da guardare sulla stampa quale figura cita il ciclo.
- **QA del 22-12, ore 14:43, D1, C3 e A3:** in QA c'era ancora MG208, non MG209 (C3 050 «Macchina …» e
  D1 040 «Area A5» con MG209 non escono): sul PC e su `develop` MG209 non c'era, Aggiornare era
  stato fatto prima (visto alle 14:57). Visto sulle stampe: D1 020 cita la figura 5, la
  RI la figura 4, ma la 022 dice «figura 5 **del DT**»: forse sono due disegni diversi e l'Error è
  falso; il DT non lo leggiamo. Trovati, da correggere (chiesto all'utente, **non cambiare le
  risposte senza il suo sì**): un limite con minimo e massimo insieme non conta come limite, quindi C3
  080 resta N/A mentre A3 070, stessa marcatura, è Warning; di due righe OEM nel piè di pagina si
  legge solo la prima (D1); «non basta per decidere» senza dire cosa guardare (D1 016, C3 005).
- **MG210 (22-12, approvato dall'utente, da portare in QA):** D1 016 e C1 025 (mascheratura con le
  protezioni del DT) N/A; testi corti per fonte che manca, dato letto male, codici in un altro
  documento e targa senza dati; negli OK il numero del passo; se il valore può stare in una figura,
  quale e a che pagina. «DT» è il dettaglio tecnico; la data «D.T.» della
  stampa: vedi Lavaggio, sezione 1. **L'utente vuole pochi Warning** (22-12): una modifica che ne aggiunge uno si chiede prima.
  RN controllata: va bene.
- **MG211 (22-12, «Falle tutte», da portare in QA con MG209 e MG210):** Error «Nel ciclo: … Nel
  manuale: …» (anche civili: cambia la risposta chiesta al modello, **da misurare**); D1 020 Warning
  sulla figura e 022 N/A «già segnalato»; marcatura (C3 080, A3 070) N/A, il Warning resta sui codici;
  C3 005: la SD si cerca nella RDR; seconda riga OEM di D1 in grigio; D1 040 già tolto da MG209. La
  figura 5 di D1 020 non è un errore messo apposta (detto dall'utente il 22-12): il Warning va bene.
- **QA del 22-12, ore 15:24, con MG211 (D1, C3, A3, supporto cuscinetto):** 0 Error, MG209-MG211 si
  vedono. Ne è nata **MG212** (sì dell'utente a tutte e 6, da portare in QA): (1) la RN citata con la issue
  09 e caricata con la 15 è «Edizione diversa» e si usa **solo** per le operazioni che la citano (067, 069),
  se no le altre si confrontano con la RN invece che con la RI che manca; (2) niente avviso se il ciclo
  non dà un numero («il minimo necessario», A3 020); (3) la seconda riga OEM senza cifre non è una
  fonte (D1); (4) figura OK se il ciclo dice che è del DT (D1 020); (5) la lente non è un avviso (C3 037);
  (6) «Valori da controllare: rugosità 1,6 Ra» (C3 035) e Targa sempre per intero (D1 035). Test in
  `tests/test_qa_afternoon.py`. Da chiedere al cliente: altezza della marcatura max 6,5 mm in C3 080
  e 4,00 mm in A3 070 e supporto 075, con gli stessi due data module.
- **QA del 22-12, ore 15:48, con MG212 (D1, C3, A3; manca il supporto cuscinetto):** 0 Error, D1 e C3
  come previsto. A3 020 e 040: Warning falsi su 0,31 mm, che è 1,25 × 0,25. Prima il conto si riconosceva;
  stavolta il modello ha scritto la nota in un altro modo e `_computed` (`missing_details.py`) non
  la capisce: non legge «×», si ferma se la nota ha due misure in mm (040), vuole il fattore nella
  nota (020). Corretto con MG213.
- **MG213-MG216 (22-12 sera, «Procedi con tutte e scelta A», da portare in QA):** MG213 il conto 1,25 ×
  0,25 si riconosce comunque sia scritta la nota; MG214 via «per esempio in …» dai codici in un altro
  documento; MG215 la marcatura si confronta con la RDR (numero di pagina 1, «Parts to be marked with
  RDR No»: Yes) e, se torna, i suoi codici sono Info. La scritta vera nella RDR non l'abbiamo vista: se
  A3 070 resta N/A «Già segnalato» non è stata letta. **C3 080 alle 17:37 era un errore nostro:**
  la cella diceva «la RDR dice di non marcare», ma a pag. 5 c'è scritto YES (foto). Probabilmente nel
  testo dell'ingestion il YES è lontano dalla domanda e il primo NO dopo è di «Future arising». **MG220**:
  la risposta deve seguire la domanda; se no, o prima di dire No, si legge la riga nel PDF originale. MG216 le chat: sotto.
- **Chat che non restano (22-12):** nella barra di QA le civili dal 9 al 16-12 ci sono, delle tante
  EJ200 del 22-12 solo quella aperta; al cliente nessuna. **Il salvataggio funziona:** su S3 (16:50)
  `EJ200/ChatSessions` ha 67 chat, 5 utenti, 17 di oggi, ultima 16:40; civili 116 (337 nella copia
  completa). **La causa (F12, 22-12): la v2.** Il frontend chiede l'elenco EJ200 come
  nel civile, `GET /ej200/sessions/<utente>` (Copilot aveva detto `/ej200/sessions`); la v2 leggeva
  l'utente come id di una chat e rispondeva 404 «Sessione non trovata». **MG218** risponde l'elenco:
  **✅ in QA alle 17:36**, 50 chat EJ200 di nuovo nella barra. Il frontend toglie le chat oltre i
  30 giorni e le cancella anche dal server (resta la copia completa). MG216: una chat rovinata si salta;
  il log dice `Chat saved`, `Chats listed`, `Chat request refused`.
- **MG217, disegni dei manuali (22-12, «soluzione A», in QA dalle 17:35):** il cliente dice che prima il
  sistema leggeva le immagini. Ora, quando un valore EJ200 non è nel testo, la v2 prende la pagina con
  la figura dal PDF originale su S3, il modello trascrive le quote senza sapere cosa si cerca e il
  codice confronta: uguale = OK con figura e pagina, diverso o illeggibile = Warning (DOCUMENTAZIONE,
  «Disegni dei manuali»). I PDF si
  trovano: il 22-12, 693 documenti su 693 per nome, nelle cartelle del codice (copia QA e `raw/`). Il
  `document_id` è il nome del file senza `_revN`, tagliato a 80 caratteri, più 8 caratteri del percorso;
  il numero di pagina è quello del PDF; il percorso del PDF è in `<nome>.source.json` (`source_key`),
  non nel catalogo. Prima prova, C3 alle 17:37: il PDF si apre
  (il permesso c'è), ma 020 non è partita («raggio spigoli» preso per due grandezze) e 035 ha guardato la
  figura 1 senza leggere la rugosità. **MG219** (da portare in QA): «raggio spigoli» è una grandezza
  sola, sei riquadri ingranditi invece di due metà (oltre 1,15 megapixel il modello rimpicciolisce),
  anche le altre figure della stessa pagina, e nel log le quote lette. **Foto di pag. 6:** i valori ci sono
  tutti e due nella **figura 2**, «chamfer or blend / rompere gli spigoli 0,1/0,6» e «surf. roughness 1,6»
  con il simbolo; la figura 1 ha solo una tolleranza di posizione ø0,2. La 035 guardava la figura
  sbagliata. MG220: «0,1/0,6» con la barra è un intervallo, le tolleranze di posizione non sono quote.
  Le quote sono nel PDF come disegno: nel testo dell'ingestion non ci sono. Se le cartelle
  sono altre: `EJ200_ORIGINALS` nel secret. Dopo si passa alla soluzione C, le quote trascritte
  nell'ingestion (sotto).
- **MG217-MG221 provate in QA alle 17:59:** C3 020 e 035 OK con il valore letto nella figura 2, 080 OK
  («YES» letto sul PDF).
- **MG222-MG225 (22-12 sera, sì dell'utente; in QA dalle 18:26, viste MG222, MG224 e MG225):** MG222 «min 0,75 max 6,5» letto giusto
  nella cella e nel confronto con i disegni; MG223 la issue diversa la dice solo la fonte (supporto 067 e
  069); MG224 la frase «azione diversa» intera («A3 errori» 040); MG225 Warning quando l'operazione cita un
  manuale diverso da quello del ciclo (stadio 5 060: chiedere a chi scrive i cicli). **MG226 non fatta:** la
  contraddizione vista da 1 verifica su 3 resta Warning (stadio 7 040), se no un errore vero può sparire.
- **MG223 completata (22-12, dopo le 18:31):** la 067 del supporto era ancora Warning perché il modello ha
  scritto «rev. 15» e la regola conosceva solo «revisione» e «issue». Ora valgono anche le abbreviazioni.
- **MG227 e MG130 (22-12, sì dell'utente; da portare in QA con MG223):** MG227 «Materiale della soluzione
  non nominato» (D1 035) non fa più Warning: «soluzione» è una parola generica. MG130: «il manuale non basta»
  si rifà una volta prima del Warning (stadio 7 060: Warning alle 18:28, OK lo stesso testo sullo stadio 6).
- **MG130 e MG227 sono in QA** (servizio ripartito alle 18:45; nel log «rifatte»): D1 035 e stadio 7 060 OK.
  Stadio 7: 2 righe rifatte. La 010 resta Warning anche dopo il secondo controllo: i limiti 4/2/2 delle
  raccordature il modello non li trova nel manuale, li controlla una persona. Non si cambia.
- **MG228 (22-12, sì dell'utente; 067 OK in QA il 23-12):** supporto 067 «Limite residui non quantificato»: un limite
  senza numero non fa Warning se neanche la descrizione scrive un valore o rimanda a una tabella o a una figura.
- **MG229 (22-12, sì dell'utente):** «Ra 1,6» nel ciclo vale come «rugosità»: con la nota
  «limite di rugosità non trovato» il Warning resta (prima, senza la parola «rugosità», spariva).
- **QA del 23-12, ore 9:50-9:55, sei cicli EJ200:** 0 Error, 26 Warning: 14 per documenti che mancano (OEM e RI, anche
  sulle operazioni), 7 targhe fuori dai dati TM (sono solo due: quella della 010 e quella di D1 035, C1 e C2 060),
  2 issue diverse (A3, RN), RI di D1 con un numero incerto, C2 005 «METODO 1» contro 2, D1 022.
- **MG230 (23-12, sì dell'utente; D1 022 OK in QA alle 10:14):** D1 022 Warning falso. Il ciclo dice «figura 5 del DT», ma il modello
  ha scritto due figure della RI («figura 4; figura 5 è vista flangia») e la regola di MG212 ne voleva una sola. Ora, se
  la figura del ciclo è del DT, le figure della RI non contano. Un'altra differenza (valore, divieto, materiale) resta.
- **QA del 23-12, ore 10:11-10:15, gli stessi sei cicli dopo il riavvio delle 10:09:** 0 Error, 27 Warning. Cambiano tre
  celle: D1 022 ora OK, supporto 067 e 069 da OK a «il manuale non basta». La 067 è stata OK una volta su cinque
  dalle 18:00 del 22-12; tre Warning su quattro parlano della issue (09 citata, 15 caricata). Il modello non sa che
  quella differenza la dice già la fonte. Da qui MG231.
- **MG231 (23-12, sì dell'utente; 067 e 069 OK in QA due volte di fila, 10:46 e 11:16):** se l'operazione cita un documento caricato con un'altra issue, il
  modello lo trova tra i fatti già verificati e giudica sulla issue caricata. La riga della fonte resta Warning.
- **MG232 (23-12, sì dell'utente; A3 070 e C3 080 OK in QA):** la colonna Task Code della marcatura (A3 070, C3 080) dice cosa
  risponde la RDR a «Parts to be marked with RDR No.»: YES = OK con la pagina, NO = Warning, non si legge = Warning.
  Prima era Info «Codici della marcatura, non scritti nella RDR». Le altre celle non cambiano. Tolta dalla cella
  la frase «I codici non sono scritti nella RDR» (sì dell'utente, in QA dalle 11:12); nel report i codici restano.
- **QA del 23-12, ore 10:42-10:48, i sei cicli EJ200:** 0 Error, 25 Warning (alle 10:15 erano 27), nessuno falso: 14
  documenti che mancano, 7 targhe (due sole macchine), 2 issue diverse, RI di D1 con un numero incerto, C2 005.
- **C2 010 Op. (23-12):** Warning, in C1 è N/A: la 010 di C2 scrive «che non siano A4» e quel «non» sembra un
  divieto. Non si cambia: il Warning vero è la RI che manca e passerebbe alla 032.
- **Figure nell'ingestion (Copilot, 22-12):** RN e RI mandano al modello l'immagine di ogni pagina (200 dpi)
  e trascrivono didascalia ed etichette del disegno; il prompt non nomina quote, tolleranze e rugosità. Le
  **RDR** si leggono solo come testo (`rdr_text_only=True`): le figure si perdono, resta la loro posizione.
  Le immagini non si salvano su S3. Una versione nuova del prompt rifà tutti gli RN e RI, non le RDR; non si
  possono rifare solo le pagine con una figura. Cambiare il testo senza cambiare versione vale solo per i
  documenti nuovi. Quindi la soluzione C sono due lavori: prompt v2 per RN e RI, lettura delle figure per le RDR.
  Non blocca l'ingestion: la soluzione A legge già il disegno dal PDF durante la validazione.
- **Test che passa qui e non sul PC (22-12):** `test_a_value_computed_from_the_manual_is_ok`. La copia
  in memoria dei documenti guardava solo l'ora del file, e su Windows due scritture vicine possono
  avere la stessa ora: leggeva il testo di prima. MG221: conta anche il peso del file.
- **Ricerca dei 7 documenti (22-12, S3 e dischi di rete):** su S3 nessuno; trovati i 2 data module, il
  manuale OEM alla issue 57 (manca la 56; dal nome del file sembra un «Repair Index»: da chiedere
  se «Manuale OEM» è il nome giusto), la RN alla issue 15 (il ciclo cita la 09). Le 3 RI vanno
  chieste a chi ha il gestionale.
- **Documenti da cercare:** `docs/DOCUMENTI_MANCANTI.txt`, con i codici veri: lo ha chiesto
  l'utente il 22-12, a repository reso privato; è l'unico file di `docs/` in più.
- **Repository personale privato dal 22-12:** Aggiornare (2.1) la prima volta chiede l'accesso a
  GitHub con l'account personale. Se il repository torna pubblico, prima si toglie quel file
  anche dalla cronologia.
- **Colonna scheda EJ200:** mostra il codice corto scritto nella stampa dopo «SCHEDA :», «—» se
  l'operazione non ne ha; l'esito è N/A perché le schede EJ200 non sono nei nostri dati
  (`verify_process_sheet: false`; FUNZIONALITA_FUTURE 1.6 e 4.2).
- **Presentazione del 22-12:** rivedere le risposte una per una (troppi testi ripetuti, detto
  dall'utente). Comando `risposte` (testi per colonna senza codici, quante volte e dove);
  Stampe di esempio del bucket di QA in `C:\stampe-civili`, poi `run` su
  qualche ciclo MOS e `risposte`. 21-12, 5 cicli MOS: 218 celle, 51 testi diversi (37 nella
  Descrizione, 20 per le note «Da guardare a mano» degli OK). Scelte dell'utente (MG195): nota
  sugli OK solo con numeri o limiti; preservazione N/A fissa; una frase sola dove titolo e
  frase dicevano la stessa cosa (N/A fisse, scheda non nei dati, lingue, «non basta» che ripete
  la descrizione). Targhe 45× «Macchine attive non disponibili qui»: solo in locale (senza
  `data/macchine_attive.json`), in QA c'è Redshift.
  Dopo MG195 (3 cicli): 131 celle, 24 testi diversi; Descrizione 14 su 31 celle, OK senza
  note inutili, preservazione fissa. «Trovato in» uguale in Descrizione e Task: si tengono
  tutti e due (scelta dell'utente).
- **Produzione (dal 22-12):** in prod il bucket con la conoscenza ingestionata è un altro
  (detto dall'utente il 21-12): bucket, prefissi e secret della conoscenza vanno puntati lì.
  Il programma ha un bucket solo (`BUCKETNAME`): conoscenza e chat stanno nello stesso. Il nome
  del secret è nel Dockerfile, uguale in QA e in produzione: da vedere se in produzione c'è
  (P1-P2 di COPILOT nella versione `55aad41`, solo lettura).
  Poi la v2 anche dentro il Copilot (più avanti).
- **Tolto da `COPILOT.md` il 22-12** (solo lo stretto necessario, detto dall'utente); i blocchi
  sono nella versione `bb6f191`: controllo a mano di un ciclo e di un DR (3.1, 3.2), analisi
  delle risposte (R2, R3), ingestion su ECS (5). Prove in QA ancora da fare: il ciclo MOS più
  lungo (meno di 10 minuti), un DR scegliendo MOS («Modulo sbagliato»), la prima validazione
  di una chat nuova. Il 22-12 pomeriggio, seconda pulizia (solo le cose da fare adesso, in fila da 1 a
  10); nella versione `55aad41` ci sono: produzione (P1-P5), DT (6-15, 2.3 ramo `feature/dt`), ricerca e
  caricamento dei documenti (I1-I3), prova dal frontend in locale (3). Si rimettono quando servono.
  Il 23-12 tolti anche, nella versione `c1e416b`: push su `develop` e deploy in QA (2.8), struttura di un DT (2.7),
  conteggio durante l'ingestion (2.3).
- **RN alla issue 15 caricata nel campione di test su S3** (22-12, dall'utente). Risposte
  di Copilot e ok del responsabile arrivati: giro fatto. MG209 non è ancora in QA (22-12, 14:43).
- **La v2 è in QA**, su `develop` del repository aziendale: il push di Salvare fa partire la
  pipeline, poi «Force new deployment». La v1 è stata tolta da `develop` (16-12).
- **Ultimo deploy in QA** (16-12): `Configurazione` con Haiku, 12 sessioni insieme, 90 s,
  480 s, 2 tentativi, EJ200 acceso; Redshift diretto; catalogo EJ200 con 692 voci; conoscenza in
  0,6 s; log con una riga per controllo, tornata e sessione (DOCUMENTAZIONE 13.1). Il codice di
  `main` dal 17-12 non è ancora in QA.
- **Ramo del cartellino** (deciso dall'utente): le cose nuove del DT sul ramo `dt` del
  repository personale e su `feature/dt` in quello aziendale (2.3 di COPILOT nella versione `55aad41`; il push non va in
  QA). Lì il lavaggio è acceso; su `main`/`develop` è spento (`washing_words: []`). Claude
  unisce `main` in `dt` dopo ogni commit.
- **Frontend con DT e DM** (fatto dal collega che lo cura): pulsanti facoltativi «Dettaglio
  tecnico (DT)» (`dt_files`) e «Data Module (DM)» (`dm_files`), colonna «Dettaglio tecnico
  (DT)» da `technicalDetail`. **Il 21-12 Copilot non li trova** nel frontend della cartella dei
  progetti (solo `/validation` con `file`, `civil_type`, `dr_serial_number`, `dr_condition`):
  sono solo sul ramo `develop` del frontend (commit del 16-12; la cartella è su `main`: il passo 11 di COPILOT nella versione `55aad41` la porta su `develop`). Colori del frontend
  (`feedbackSeverity`, maiuscole ignorate): vuoto o «N/A» grigio, inizia con «error» rosso,
  «warning» arancione, «no error» verde, il resto blu «Info». Colonna Scheda (`SchedaCell`):
  sotto il codice `task` e «Class …»; `task` null = «–», `""` = niente (dal 21-12 la v2 manda
  `""`).
- **Documenti nel repository aziendale:** oltre a `DOCUMENTAZIONE.md` anche
  `NUOVE_FUNZIONALITA.md`, `REGOLE_CARTELLINI_OPERATIVI.md` (dal 23-12) e la cartella degli appunti del cliente (`docs/Appunti…`, con l'Excel
  della lista dei task): sono dell'utente, Aggiornare non li tocca, Salvare li tiene in git.
- **Migliorie del cliente:** `FUNZIONALITA_FUTURE.md`, riscritto il 22-12 con l'ordine deciso
  dall'utente: prima l'agente su `main` (PVRM340 e comportamento, poi i controlli nuovi entro il
  23-01), il DT solo nel branch, la generazione da RDR più avanti. Tabelle per argomento con ordine, difficoltà e stato, il dettaglio, le domande aperte
  (Q2-Q19) e ogni appunto con la sua voce. Dal 23-12 ogni voce ha «che cosa c'è già» e «che cosa manca», con in alto il
  conto degli stati: si aggiorna quando una voce cambia. La versione lunga (com'è fatto un DT, il «come si farebbe», le domande
  già decise) è in git, `d065f2d`.
- **MG233 (23-12, sì dell'utente; ramo `dt`, da provare sul PC con COPILOT, passi 1-6):** il DT anche nelle
  riparazioni. Dei DT caricati si controlla solo l'intestazione (ciclo, data, revisione, descrizione,
  «ATTENZIONE»), esito solo nella colonna DT. Un DT citato e non caricato non si segnala: Q6 è aperta.
- **La data «D.T.» della stampa** è quella dell'ultima modifica del DT, non dell'emissione: visto il 23-12 sul
  primo DT di lavaggio vero (020). Sta in fondo alla pagina, nella tabella «Modifiche».
- **Primo lavaggio vero (foto del 23-12):** 6 operazioni con «D.T.» e 6 DT, uno per operazione; prelievo (010) e
  controllo finale (060) non ce l'hanno. Il DT della 020 ha 9 pagine e 36 righe, quello della 030 due. Cartiglio in
  italiano, tabella «Modifiche» in fondo, stampa «CON TEMPI». Sotto l'operazione c'è «Fonte OEM / Change / Task», e il
  Task è una RN (esempio per Q2): quella della 020 non è tra le 9 del suo DT, da chiedere al cliente. Le 8 RN dei
  Task non sono nella conoscenza: per provare P/N e data module vanno prima ingestionate.
- **MG234 (23-12, ramo `dt`, commit `26881d8`; provato solo con file inventati):** il programma legge quel tipo di DT e di
  stampa. **Regole decise dall'utente:** le RN dei «Task» del ciclo devono essere nel DT (solo in questo verso), se no
  Error; la «SCHEDA» del ciclo è uguale a quella che nel DT sta sopra il data module (lo spazio non conta), se no Error;
  «ATTENZIONE» si scrive nell'OK e non è un Warning. **Scelte di Claude, dette all'utente:** una scheda nominata nel testo
  dell'operazione va bene; «SEGUITA DA» e «è consentito utilizzare»: conta la prima, la seconda si dice nell'OK; senza
  «SCHEDA» (050) valgono quelle del testo; se non ce ne sono (045, 055) non si confronta; «Da … A …»: il primo e l'ultimo
  P/N; operazione senza «D.T.» nella stampa: N/A. **Mancano le foto di:** DT di 040, 045 e 050
  (prima pagina con «Modifiche»). Il DT di preservazione può
  non avere data module: allora uscirebbe «cartellino non letto», da vedere.
- **RN 1001 vera (foto del 23-12, issue 15, 30 pagine):** i P/N sono elencati a pagina 1 («PART NO.») e ci sono tutti e due
  quelli della riga 1 del DT 030. A pagina 2 «2 Cleaning Procedure» dice «Clean to …04A…», il DT scrive **…04E…**: data
  module diverso, oggi Warning. Anche un altro ciclo (supporto cuscinetto, 032) ha 04A per la PG 115. Da chiedere al
  cliente se 04E è un errore del DT o una variante. L'utente ripete: la RN si prende dalla conoscenza (va ingestionata), lui
  carica solo DT e data module. MG235 (`dt`, `e766062`): RN e P/N divisi tra le righe in ordine, anche con il testo cella
  per cella.
- **MG236 (23-12, ramo `dt`, `f873799`), deciso dall'utente:** nel lavaggio girano anche gli altri controlli del ciclo
  (prima erano N/A), il DT sta nella sua colonna; data module diverso resta **Warning** e la cella dice i due codici.
  La tabella «Modifiche» del DT 030 è in fondo alla pagina, con il titolo in verticale: l'ultima data è 09/03/2022, come
  nel ciclo. L'ultima modifica cita la RN 1001 issue **10**, la RN trovata è la **15**: il 04E del DT può essere dell'issue vecchia.
- **MG237 (23-12, ramo `dt`, `e4da7fc`):** prima lettura vera della 020 sul PC: 36 righe giuste, cartiglio giusto, ma in 4
  pagine su 9 qualche P/N finiva nella riga vicina (visto confrontando con le foto del DT). Ora i P/N si dividono per
  cella: dopo un U.I.N. comincia il pezzo sotto. Chiesto dall'utente: la **cartella** dei DT in un colpo solo e l'uscita corta
  (meno foto): righe uguali insieme, una riga per RN.
- **MG238 (23-12, `main`, sì dell'utente):** i tempi della stampa «CON TEMPI» fuori da titolo e descrizioni anche su `main`:
  si vede in QA al prossimo deploy.
- **MG239 (23-12, ramo `dt`, `789e299`, sì dell'utente):** il file del data module caricato: METODO del DT, motore e
  versione; se no Warning; non caricato, niente. Primo data module visto (foto, il «17E»): 6 pagine in inglese, codice accanto
  a «DMC:» e in fondo a ogni pagina, «Effectivity: motore, versione»; dentro passi, tempi, temperature e altri data module.
  **Non ha** scheda PG, METODO, RN e P/N. Il 17E non è nei DT della 020 e della 030: di quale operazione è? Come scrive il
  metodo il «01A» (nel DT 020 «METODO B») non si è ancora visto: se lo scrive in un altro modo uscirebbe un Warning
  falso; lo dice la riga `metodi` della diagnosi (`--dm`). L'utente vuole anche sapere se altri data module scrivono RN
  o P/N: la stessa riga li conta. Rimandato: titolo del data module («senza rivestimenti duri») contro il materiale.
- **PC, 23-12 ore 14:04:** MG236-MG240 su `feature/dt` aziendale (commit `6fd70d8`), non in QA.
- **MG240 (23-12, ramo `dt`, `789e299`, chiesto dall'utente):** `rn-dei-dt`: dai DT (e dalla stampa) l'elenco delle RN da
  cercare e di quelle già nella conoscenza, con i codici veri, solo a schermo.
- **Cinque lavaggi veri sul PC (23-12, 15:28-15:35, `prova-ej200 --dt --dm --diagnosi`):** M01, M03, M04, M10, M12 (il pezzo
  che cambia nel numero della stampa; non sono i manuali M1…M6).
  - **M01 (`144b495d`) e M04 (`bc1be652`): la stampa non si legge.** La pagina 3 comincia con «continuazione dalla pagina
    precedente» e subito un tratteggio, poi il seguito dell'operazione (gli altri «Task», la SCHEDA): il parser crede che
    l'operazione sia chiusa. Il difetto è anche su `main`. **MG241** (`main` `cd3d273` e `dt`): dopo quel tratteggio il
    blocco senza numero va all'operazione della pagina prima. Arriva in QA al prossimo deploy; da rivedere sul PC.
  - **M03 (`0005c0c3`), M10 (`cd212472`), M12 (`d4ea4f76`):** stampe lette, ciclo uguale in tutti i DT, schede uguali dove
    lette. La 020 di M03 ha le 36 righe e i P/N attesi. M10 torna tutto, mancano solo RN.
  - **Data module:** i 5 file non scrivono né METODO, né RN, né P/N. Così la regola «METODO» darebbe un Warning falso a ogni DT
    con «METODO B»: **MG242** (`dt`): se il file non scrive metodi non si confronta. Motore e versione si leggono sempre.
  - **P/N che la RN non ha: 30** (M01 12, M03 8, M04 7, M12 3): oggi Error. Da capire se sono scritti in un altro modo.
    Uno di M12 (020 riga 2) è un Error falso: la riga ha due RN, una non è nella conoscenza e il P/N può essere lì. **MG246**
    (`dt`): finché manca una RN della riga, solo il Warning della RN che manca (non per le coppie).
  - **Data module del DT che la RN non ha:** M01 030 (23 righe su 23), M04 030, 040 e 050 riga 2; M03 020 riga 35 ce l'ha
    ma non sotto Cleaning.
  - **Date:** M12 050 e 055 «un'altra» (055: revisione non letta). M03 050 e M12 070: revisione non letta, ma la data della
    stampa è quella dell'emissione: **MG243** (`dt`): ora è OK e lo dice.
  - **RN dell'operazione che il DT non ha:** M03 020 (la 1049), M12 030 (2 su 6), 050 (1 su 2), 060 (1 su 1).
  - **DT letti male o vuoti:** M03 040 e 050; `righe 0` M03 045 e 055, M12 060; senza RN: M01 030 righe 20 e 34, M04 050
    riga 1. Visti nelle foto (punto sotto).
  - **MG244** (`dt`): la diagnosi dice che cosa di simile c'è nella RN al posto di un P/N o di un data module non trovato, e
    quante RN nominate dalla RN non sono nella conoscenza. **MG245** (`dt`): `rn-dei-dt --lavaggi`, l'elenco delle RN di tutti
    i lavaggi in un colpo solo. MG241-MG246: sì dell'utente il 23-12, provate solo con file inventati.
- **Deciso con il cliente (23-12):** in futuro RN, RI e RDR le carica l'utente con il ciclo e la validazione usa solo
  quelle, senza cercare tra i documenti ingestionati. Il progetto è in `FUNZIONALITA_FUTURE.md` 4.9: non si scrive finché
  l'utente non lo dice. L'ingestion la sistema l'utente. **Adesso si continua con i DT.**
- **I DT dei cinque lavaggi, dalle foto (23-12, 15:49-15:54):**
  - Una riga letta male veniva da celle vicine mescolate nel testo del PDF: due schede nella stessa cella («PG100 … e a
    seguire PG190», «PG115 seguita da PG541 … pulire con PG100+PG120»), la RN unita su più righe o vuota perché continua
    dalla pagina prima. `righe 0`: DT di preservazione (nessuna RN né scheda) o scheda scritta a parole senza data module.
    **MG247** (`dt`): le righe si leggono dalle linee della tabella nel PDF; il testo solo se le linee non ci sono.
  - Prima revisione: «- DEL data» o «- data», senza numero: **MG248** (`dt`), si legge. Lo stesso MG dice nell'Error se la
    data della stampa è solo nella tabella «Revision» in fondo. **MG249** (`dt`): RN della stampa uguale a quella del DT
    tranne una cifra, la cella lo dice. MG247-MG249 provate solo con PDF inventati, da rivedere sul PC.
  - **Errori veri tra stampa e DT** (tabella in COPILOT, messaggio al cliente). Il programma vede: M12 030 (2 RN), 050 (RN e data), 060
    (gruppo 176 al posto di 156), M03 020. **Non li vede:** M01 030 (PG116 nel testo; RN 3010 solo nel DT), M03 050
    (PG115 contro PG120; codice del secondo data module incompleto). Proposte due regole nuove, si aspetta il sì.
  - Le stampe M01 e M04 hanno a pagina 3 la forma prevista da MG241. Di M01 030 è arrivata pagina 1 e non 6: si vede dalla
    prova se serve ancora.
- **Seconda prova sul PC con MG247-MG249 (23-12, 17:12-17:26):** M03, M04 e M12: **celle lette in tutte le pagine** di tutti i
  16 DT, nessuna `righe 0`; le stampe M01 e M04 ora si leggono (MG241 confermata), M12 050 dice «tabella Revision in
  fondo» (MG248 confermata). M01 rifatto alle 17:32 con la cartella giusta: 2 DT su 2, celle lette in tutte le pagine.
  - **P/N che la RN non ha:** in M03 020 sei sono scritti nella RN come intervallo («P99 TO P99») e uno (riga 32) con un «a
    capo» in mezzo (`<BR>`); in M04 030 uno come «G99/G99». Erano Error falsi: da MG252 vanno bene.
    Altri da guardare: M03 020 riga 31, M04 020 righe 2, 3 e 5, M04 030 riga 2.
  - **M01 030:** 11 RN dell'operazione su 12 nel DT; le RN lette scrivono 01A, il DT 04A (al cliente). Righe 24-32: nella RN
    un numero più lungo che inizia uguale («9) | xxx»): non si sa ancora, resta Error, chieste le foto (COPILOT, «Tre foto»). Riga 20
    senza RN, 33 senza P/N. **M01 050:** tutto bene, tranne 3 P/N («G99 (xxx xxx<BR>», «(xxx xxx M99999») e una RN che manca.
  - **M04 040:** la stampa ha PG115, il DT PG120 in tutte e 4 le righe (visto nella foto): Error giusto. M04 030, 040 e 050: sotto «Cleaning» della RN non c'è
    nessun data module (8 righe); la 030 riga 4 ha 04A nel DT e 01A nella RN. Chiesta la foto (COPILOT, «Tre foto»).
  - **Righe senza P/N:** M04 020 riga 1 e M12 020 riga 6 (questa anche senza RN).
  - **Data module dell'utente:** 01A, 04A, 13E, 17E, 19E. Primo data module di qualche riga: 01A in M03 020, M04 020 e 050, M12
    020; 04A in M03 050, M04 030 e 040. Gli altri tre in nessuna di queste.
- **MG250 (23-12, `dt`, chiesto dall'utente):** `dm-dei-dt`: per ogni lavaggio e DT il file del data module giusto, e quelli da
  cercare. Vale il codice dentro il file. Provato sul PC (23-12): 01A serve in tutti e 5 i lavaggi, 04A in quattro (
  non in M12); 13E, 17E e 19E in nessuno, i DT vogliono 13A, 17A e 19A. Da cercare 14, ma due erano lo stesso codice senza un
  trattino nella stampa di M01 (corretto): sono 12, di cui 2 scritti solo nella stampa.
- **MG251 (23-12, `dt`, sì dell'utente):** due Warning nuovi: una RN del DT che l'operazione non cita; una scheda nominata nel
  testo dell'operazione che nel DT non c'è. Non ripetono quello che dice già un Error.
- **MG252 (23-12, `dt`, sì dell'utente):** P/N in elenco, intervallo o spezzato; il file del secondo data module della cella
  conta; la chiave del risultato riusato ha anche i data module. **Il secondo data module non si cerca nella RN:** è della
  scheda dopo o di quella in alternativa, che la RN di solito non scrive (darebbe Warning falsi).
- **MG253 (23-12, `dt`, chiesto dall'utente):** ora ogni lavaggio ha `DT`, `RN`, `DM` e la stampa; i data module copiati a
  mano in `DM`. `dm-dei-dt` in fondo dice se ogni `DM` è giusta (`MANCA`, `DI TROPPO`, `da scaricare`). Provato alle 17:54: **tutte e 5 le `DM` giuste**;
  mancano 10 data module (M03 6, M04 1, M12 3). L'utente ha solo i 5 file: si chiedono al cliente, con la domanda se la E
  (13E, 17E, 19E) ha sostituito la A dei DT.
- **MG254 (23-12, `dt`):** `rn-dei-dt` sui 5 lavaggi (18:05): i 20 DT letti, poi `conoscenza non letta (SourceUnavailableError)`,
  quasi di sicuro l'accesso AWS scaduto. Il messaggio ora dice il motivo vero e che cosa fare. Blocco `aws sso login`: COPILOT 2.0.
- **Lavoro fatto in autonomia (23-12 sera, chiesto dall'utente: chiudere i DT, poi tutte le funzionalità tranne la
  generazione).** Niente di questo è stato ancora provato su documenti veri né in QA:
  - **MG255** (`main`): PDFium toglieva l'a capo dopo un trattino in fondo alla riga: codici spezzati e operazioni perse.
  - **MG256** (`dt`): cartiglio, firme e note del DT letti dalle celle. Firma vuota: Error; basta un nome o una figura (Q7).
  - **MG257** (`dt`): il DT risponde agli avvisi sulla descrizione, anche con i disegni (al massimo 3 pagine); valori della RN
    che né DT né operazione scrivono: Warning; ciclo fermo senza DT (`stop_without_sheets`), **spento** (Q6).
  - **MG258** (`main`): P/N della stampa e codici cercati nella RN giusta, rimandi fino a 3 salti, «Fonte OEM» e «Task».
    Pochi avvisi: uno solo sul P/N per ciclo, e solo se nessuna RN lo ha. **MG259** (`main`): pagina nei Warning.
  - **MG260** (`main`): RN, RI, RDR caricate con il ciclo (`doc_files`, DOCUMENTAZIONE 10.5). Con almeno un file si usano solo
    quelli (Q18). Mai «forse intendevi» tra RN vicine; il manuale OEM non si chiede. Prova HTTP: 40 documenti, 2.300 pagine, 6 s.
  - **MG261** (`dt`): valori e limiti della marcatura cercati nel data module caricato.
  - **MG262** (`dt`): `prova-cartelle`, la validazione vera senza modello e senza AWS con i file delle cartelle dei lavaggi.
    Per le prove le RN non si ingestionano più (il blocco per ingestionarle è in COPILOT nella versione `4007fcc`).
  - **MG263** (`dt`): la riga «LAVAGGIO ALTERNATIVO» dello stesso pezzo (vista in M03 050) dava un Error falso sulla scheda.
  - Ricontrollo: 18 errori messi uno alla volta su DT inventati ma fatti come quelli veri, tutti segnalati nel modo giusto; 400
    prove con documenti rovinati a caso, nessuna eccezione.
  - Messe da parte: foto (3.7), confronto tra figure (3.9), RDR-QA (4.5: mai visto un esempio), «CHANGE» sotto l'operazione.
- **Deciso dall'utente (23-12, sera):** nelle ferie si sistema l'ingestion. Solo se il cliente le chiede: verbale CND, codici
  SAP, timbro, attrezzature, RDR-QA, data module della marcatura e manuale OEM (`FUNZIONALITA_FUTURE.md`, sezione 7). DT di
  riparazione, foto e disegni: quando il cliente dà i cartellini. Generazione: più avanti.
- **Lavaggio:** nel codice (`technical_sheet`, 0 $), da provare sul PC con il DT vero
  (passi 6-14 di COPILOT nella versione `55aad41`). Il DT non si ingestiona (arriva con la validazione, resta in memoria); gli RN si
  caricano con il ciclo (MG260) o sono su S3. MG198 (22-12, ramo `dt`): la stampa scrive la data del DT su una riga
  «D.T. gg-mm-aa» sopra l'operazione, prima si buttava; ora è quella che si confronta con il
  DT (è quella dell'ultima modifica, visto il 23-12). Il DT
  **resta solo nel branch**: lo presenta l'utente più avanti (deciso il 22-12). In QA mai prima
  della produzione di agente e PVRM340; `dt` si unisce in `main` solo quando lo dice l'utente
  (passo 15 di COPILOT nella versione `55aad41`). Non ancora visti: il testo vero del DT e come l'ingestion scrive
  «Cleaning Procedure» negli RN.
- **Deciso dall'utente:** niente domande al collega del frontend né a chi ha dato le stampe
  EJ200; la v2 aggiunge campi nuovi senza togliere né rinominare quelli di oggi; una miglioria
  che costa più del 10% di tempo per ciclo si tiene solo se trova errori in più; nel frontend
  testi corti (120 caratteri, frase del manuale 80, descrizione circa 150); EJ200 dal frontend
  sì; prove QA una validazione alla volta, insieme; `tests/fixtures/CONFRONTO_V1_14_CICLI.md`
  può andare anche nel repository aziendale con Salvare.

| | MOS e DR | EJ200 |
|---|---|---|
| Errori trovati | 43 su 45 stabili (piccolo), 31 su 31 (grande) | copie cieche 6 su 7, 0 sfuggite |
| Falsi errori | 0 | 0 (su poche operazioni) |
| Costo, tempo a ciclo | 0,007-0,013 $, 14 s | 0,012 $, 16-22 s |
| Conoscenza | di prova: mancano M4, M5, M6 | campione QA da 400 PDF (RDR 324, RN 70, RI 6) |

## 2. PC, Copilot e cartelle

- Windows 11, VS Code, **PowerShell 7**, `uv`, Python 3.14; AWS con SSO e `--profile`,
  `eu-south-1`; proxy Zscaler.
- Ogni comando per il PC si scrive in `COPILOT.md`, con *Deve uscire* e *Mandami*: l'utente copia
  da lì (deciso il 21-12); in chat solo il passo da fare.
- Incollando un blocco le righe partono una alla volta: `} else {` sulla stessa riga della `}`;
  un blocco con `Read-Host` (il percorso di un file) sta dentro `if ($true) { … }`, mai un
  percorso d'esempio da cambiare; un blocco che può fare danni scrive `FERMO`; i valori veri si
  leggono dai file del PC. `tests/test_copilot_blocks.py` controlla i blocchi.
- **Copilot** su **Ask** (se nelle foto è su Agent, ricordarlo); non legge `data/` né EJ200.
  Eccezione: **Agent** nella cartella `ingestion_v2`, aperta da sola, per code review e
  correzioni, senza «Allow all».
- VS Code sulla cartella dei progetti, salvata nella variabile dell'utente `CV_PROGETTI` (il
  nome non si scrive: contiene quello dell'azienda). Dentro i repository aziendali, tutti su
  GitHub nella stessa organizzazione: la v2 in `app_cycle_validation_v2/` (ramo `develop`),
  l'ingestion in `ingestion_v2` (un altro repository, accanto a `indexing`, ramo `develop`:
  `feature/ingestion-v2` è già unito e non c'è più); login (`login`) e frontend
  (`app_frontend_react`, Vite, con la guida «HOW TO RUN…» per avviarli sul PC) in due repository
  a parte; il repository dell'infrastruttura (Terraform) non si tocca. Stampe
  civili nella cartella dei progetti, EJ200 in `C:\stampe-ej200`, `zscaler.pem` nella cartella
  dei progetti, fotografie della conoscenza civile in `C:\cv2-conoscenza\foto-*` (variabile `CV_CONOSCENZA`:
  nella cartella della v2 i percorsi superavano i 260 caratteri di Windows, 21-12).
- Variabili dell'utente sul PC: `CV_PROGETTI`, `AWS_PROFILE` (profilo SSO di QA, con lo stesso
  nome della guida «HOW TO RUN…»: i blocchi lo leggono da lì, non si scrive; P3 lo scrive senza
  `aws configure sso`, che il 21-12 falliva: session name, link senza `/start` esatto, regione
  `eu-south` senza `-1`; poi con `eu-south-1` `StartDeviceAuthorization InvalidRequest`: la regione
  SSO è `us-east-1`, P3 la cerca da sola; l'account di QA è quello con «noprod» nel nome), certificati in
  `Documenti\certs` (P2.3: `SSL_CERT_FILE`, `REQUESTS_CA_BUNDLE`, `PIP_CERT`, `AWS_CA_BUNDLE` col
  bundle certifi + Zscaler; `NODE_EXTRA_CA_CERTS`, `CERT_FILE` col solo Zscaler: mai il solo
  Zscaler per pip o Python),   `UV_SYSTEM_CERTS=true` (proxy; nei `uv` vecchi era `UV_NATIVE_TLS`). Git con `http.sslBackend schannel`. Python 3.14 va installato
  (`python-preference = "only-system"`: `uv` non lo scarica).
- Solo sul PC, fuori da git: `data/settings.yaml` e `data/bucket.txt` (dal secret di ambiente,
  COPILOT P5), `data/pc.env`, `data/macchine_attive.json` (comando `macchine`, con DBeaver),
  `.vscode/launch.json` nella cartella dei progetti (COPILOT P5: `login` e `app_frontend` presi
  dalla guida, più «CV v2 (porta 8003)»). Dalla guida: il ramo `develop` va in QA, `main` in
  produzione; il login in locale torna su `localhost:3000` e serve essere nel `permissions.json`
  di QA; i tunnel di OpenSearch e il modello di embedding alla v2 non servono.
- **Cercare nella conoscenza:** Ctrl+Shift+F nella cartella `documents/`; `tasks.json` dice file
  e righe di ogni task; schede in `process_sheets.json` (cercare solo il numero).
- Nel repository aziendale di `docs/` vanno solo i file ammessi dal `.gitignore` (Salvare toglie gli altri).
  `app_backend.py` lo cura Claude e Aggiornare lo copia; `uv.lock` no (sul PC c'è la libreria
  vera, qui `sdk_finto/` e `vendor/`).

## 3. Servizi, frontend e v1

- **Bedrock** `eu-south-1`, Haiku con il profilo `eu.`; con `ERRORE_TECNICO` per troppe
  richieste si abbassa `API_MAX_WORKERS`.
- **S3**, sotto `Manufacturing AI/`: `raw/` gli originali (**mai toccarli**);
  `ingestion-v2-test-qa-output/knowledge/civil/` ed `.../ej200/` la conoscenza della v2 (letta
  dal `current.json` ogni 5 minuti); `retrieval_output/` quella della v1.
- **Redshift** (macchine attive): come la v1, una targa alla volta dalla tabella della sua query
  (MG108, 3269 macchine). Dal PC l'host del secret non si raggiunge: in locale `diretta` con
  l'host di DBeaver o `file`.
- **Redshift in QA:** la v2 si collega come la v1 (host e porta del secret, SSL). «Server refuses
  SSL» vuol dire anche «il server chiude subito»: il cluster è in pausa (stato *Paused*, a volte
  per giorni; non lo riprende l'utente). Non serve `REDSHIFT_SSL=no`.
- **CloudWatch in QA:** `AccessDenied`, al ruolo del task manca `cloudwatch:PutMetricData`; non
  ferma niente. Mai fotografare i valori dei secret (solo la scheda *Panoramica*).
- **Secret:** nel Dockerfile solo `CV_ENV_SECRET`; il resto nel secret di ambiente (`qa` lo
  scrive in `data/cv-env-secret.json`). EJ200 sempre acceso.
- **Frontend** (di un collega): in locale porta 3000, la v2 sulla 8003 («CV v2»). Civile o EJ200
  → «è un DR?» → serial e condition (vuoti: `-`) → PDF. Bollini: `N/A` grigio, `error…` rosso,
  `warning…` giallo, `no error…` verde, il resto Info azzurro. «Completed with Errors» con un
  Error o con il riquadro «Pipeline issues» (anche un modello che non risponde in tempo).
  Colonna Type: «DR Case» o «Manual», fissa. Le rotte sono quelle vecchie, in `app_backend.py`
  (decisione dell'utente del 9-12); `POST /validation` del collega resta in più.
- **Tempi massimi:** frontend 660 s, Gunicorn 600 s, la v2 480 s.
- **La v1 non è un riferimento:** errori falsi, giudizi diversi per casi uguali, solo inglese.

## 4. Ingestion

- Il tipo del documento lo decide la cartella (RDR, RN, EF = RI); con oltre il 10% di documenti
  in meno la pubblicazione si ferma (un giro con un tipo solo farebbe calare l'indice: servono
  due schedule, civile ed EJ200 completo, non tre).
- Su AWS è un **task**, non un servizio: **Run task**, mai Stop a mano (SIGTERM non gestito,
  lucchetto 24 ore). L'infrastruttura la fa un altro team; l'utente non crea risorse.
- Giri EJ200 del 10-12 da SageMaker (`ml.m5.xlarge`, celle 1-6): il primo 400 input, 18 $, 88
  «da rivedere»; il secondo 700 input, 104,8 $, 336 «da rivedere», 316 markdown incompleti.
  **Da capire:** i motivi dei «da rivedere» e dei markdown incompleti (forse RN scansionati), i 4
  conflitti, i 9 documenti in meno.
- Giro della RN issue 15 (22-12, cella 5): 702 input, 698 saltati, 4 lavorati, 0 falliti, 0,71 $, 29
  chiamate, pochi minuti; indice pubblicato, 693 documenti, 4 conflitti. Rispetto al 10-12: +2 «da
  rivedere» e +2 markdown incompleti (338 e 318). La RN: 29 pagine, nessuna vuota, 163 righe di
  tabella, incompleta per `fidelity_check_failed` (un valore non si ritrova nel testo; quale, non lo
  dice): da confrontare con il PDF. Nella v2 la sua fonte sarà Warning «Dato incerto».
- I documenti «incompleti» si pubblicano lo stesso (`partial: true`); nella v2 un documento
  incompleto dà CORRETTO con una nota (MG156).
- I documenti EJ200 che mancano (22-12): COPILOT 4. Sono 7; trovati la RN (issue 15, ingestionata il 22-12), il
  manuale OEM (57) e i 2 data module: li ingestiona l'utente (detto il 22-12), prima la RN;
  le SD citate dai cicli sono i numeri di invio delle RDR, non documenti a parte. Oggi il campione accetta solo RDR, RN e RI;
  manuale OEM e data module non hanno una cartella
  (più avanti, deciso dall'utente il 22-12: tipi `OEM` e `DM`, i nomi che la v2 conosce già).
  Quando i data module ci sono, la v2 deve ancora imparare a leggerli per le operazioni che li
  citano tra i codici (A3 070, C3 080): oggi legge solo le fonti della testata. Nessun
  limite al numero di documenti (ok del responsabile, 22-12; D-150 e D-151 hanno superato i 400 di D-146).
- **Cosa rifà un giro** (Copilot sul codice, 22-12): salta i file con la stessa nota, lo stesso
  convertitore, lo stesso modello e lo stesso PDF, anche i «da rivedere» (nel secondo giro del 10-12
  397 saltati su 400); rifà `blocked` e JSON non completi. Con un convertitore nuovo rifà tutto:
  niente pull su SageMaker prima di un giro piccolo. Il guardiano `notte.py` (celle 8 e 9) si
  ferma ancora sopra i 400 PDF; la cella 5 no.

## 5. EJ200

- Documenti e output restano su AWS EU; nessuna copia della conoscenza sul PC. Sul PC solo
  `prova-ej200` e il frontend in locale (MG88). A Claude solo foto; nel repository solo esiti,
  controlli, motivi, conteggi e numeri di operazione.
- Le stampe di prova sono cicli finti con errori messi apposta: si usano come le civili, codici
  veri mai scritti. Note: fbd143b3 (13 operazioni), 6e57f7ae (10), una da 26 (3 fonti assenti).
- Descrizioni solo in italiano; fonti RDR, RN, EF (sigla nella colonna Reference, MG185);
  schede `PG …` non controllate (N/A grigio); codici SP.ORIG. che non sono nelle RDR (MG89);
  codici scritti attaccati nella stampa e con i trattini nei documenti (MG160, MG187; i non
  trovati con la forma dei trovati, MG188). Sotto la scheda il frontend scrive «–» (campo
  SP.ORIG. vuoto negli EJ200): cosa disegna lo chiede COPILOT compito 8.

## 6. Regole del programma decise

- DR: `Accept as is` e `Reject` fermano il ciclo (riga DR Info azzurro, MG137). Serial e
  condition facoltativi. Nel campo S/N va il serial del pezzo, non il numero del DR. Senza «S/N»
  nella stampa il serial viene dal DR citato se ha un solo serial (MG161); con più serial e la
  condition data, vale il solo serial che ha quella condition (MG183); se no Warning «N serial
  number diversi, scrivi quello del pezzo» (MG162).
- La condition è il caso (difetto) numerato del DR, non Repair/Accept/Reject: sceglie quale
  recommendation vale. Due condition con la stessa `Repair` danno lo stesso esito.
- Nei cicli DR la riga del manuale («RM ·») non ha task: la stampa scrive solo «RIP: … OEM:
  <manuale>»; le istruzioni sono nel DR (task SPM citati nel suo testo).
- Processo speciale senza scheda: avviso «Scheda mancante», mai ERRATO. Un guasto o un dato che
  manca: WARNING, mai ERRATO. «Almeno 4» contro «più di 4» non è un errore.
- Per i criteri d'ispezione vale il manuale del motore, non le definizioni generali dell'SPM.
- Il modello non risponde sempre uguale («il manuale non basta» che va e viene): rifare 3 volte
  prima di correggere. Dal 22-12 la v2 lo rifà da sola una volta (MG130).
- N/A dal codice, senza modello: NOTE con le sole fonti (MG178), collaudo finale con checklist
  (MG177), prelievo e identificazione senza limiti (MG180), presa in carico, da perizia
  o da sola (MG192, MG201), sola rimozione delle protezioni (MG204); il «non basta» del modello su un controllo visivo del lavoro di un'altra operazione
  (MG186).

## 7. Problemi già visti

| Cosa si vede | Cosa fare |
|---|---|
| `Token has expired`, `costo 0.00 $`, «il modello non ha risposto», `prova non valida` | `aws sso login`, riavviare «CV v2», rifare |
| `FERMO: ... non nella cartella`, `Failed to spawn: pytest` | `cd` nella cartella, rilanciare |
| Dal frontend POST 403 `Origine non ammessa.` | `FRONTEND_URL` = `http://localhost:3000` in «CV v2» |
| Avvio: `ResourceNotFoundException` sul secret | `CV_ENV_SECRET` come `load_secrets` della v1 |
| `libreria pronta: False` | `chatbot_ai_sdk` 0.4.0rc2 `[auth]` |
| pytest sul PC: `VerifiedUser.__init__() missing ... 'client_id'` | nei test `VerifiedUser(sso=..., client_id=...)`, come la libreria vera |
| In QA targhe Warning e nel log `Server refuses SSL` | cluster Redshift in pausa: console → Redshift → Cluster, stato; si aspetta che torni *Available* |
| `127.0.0.1:8003` risponde 401 | giusto: si prova da `localhost:3000` |
| Targhe N/A `CONTROLLO_SPENTO` o Warning «non raggiungibile (Redshift)» in locale | `MACHINES_SOURCE=file` con `MACHINES_FILE`, o `diretta` con l'host di DBeaver |
| Avvio: `MACHINES_SOURCE=file ma c'è anche REDSHIFT_DATABASE` | in «CV v2» `"REDSHIFT_DATABASE": ""` |
| Frontend `Not Found`, 404 su `flow/start` | rotte vecchie mancanti: Aggiornare copia `app_backend.py` |
| «Completed with Errors» con 0 Error | una parte non controllata (modello senza risposta): rifare |
| Tanti `FONTE_ASSENTE` o «Manuale non ancora caricato» | manuali non ingestionati: grande ingestion |
| Test con `WinError 1314`; `PermissionError [WinError 5]` | nei test solo copie; l'antivirus: il codice riprova |
| Copilot rifiuta un file o un comando | esclusione su `data/`: lo lancia l'utente |

## 8. Migliorie

Fatte: MG01-MG208 tranne quelle qui sotto (cosa fanno: `DOCUMENTAZIONE.md`; quando: git).
**Da vedere in QA** (dal compito 4 al 6 di allora): MG184, MG186, MG192; MG189 (quanto dura la ricerca
nel catalogo: riga del log), MG190 (se crescono i «il manuale non basta»), MG191 (se i testi
EJ200 hanno titoli). MG179 (testo intero delle celle) serve una modifica del frontend, oggi non
prevista.

**Da fare, in ordine** (importanza 5 = serve per la produzione … 1 = forse):

| Sigla | Cosa | Imp. | Quando |
|---|---|:-:|---|
| MG73 | grande ingestion civile (classe dell'acido, schede con materiale, M4-M6, task SPM delle schede) e le correzioni della sezione 10 | 5 | per ultima, prima della produzione |
| MG42 | EJ200: chiudere con 30 copie cieche (MG92) e le fonti mancanti su S3 | 5 | subito |
| MG93 | civili «solo italiano» come misura per EJ200: 22 su 45 e 15 su 31 stabili, 0 falsi | 4 | subito |
| MG140 | code review: tempo massimo dalla lettura della stampa; thread EJ200 non fermabile; tetto di token della lettura | 3 | in QA |
| MG52 | una fonte per ogni coppia manuale-task della nota in testata | 3 | in QA |
| MG50 | DR senza serial: le recommendation da decidere con le persone | 3 | in QA |
| MG63 | prova ombra: la v2 riceve una copia delle richieste della v1 | 3 | in QA |
| MG57 | numeri e classi della descrizione confrontati dal codice | 3 | dopo MG73 |
| — | riga DR Case: nella colonna Task i task che il DR cita | 3 | se l'utente vuole |
| MG130 | «il manuale non basta» che cambia: rifare una volta la sessione prima del Warning | 2 | ✅ in QA il 22-12 |
| MG70 | cicli veri con esito atteso riga per riga | 2 | in QA |
| MG193 | numeri calcolati: «1,25 × 0,25 mm» contro «0,31 mm» | 2 | ✅ negli EJ200, solo profondità (MG209); da vedere in QA. Gli altri dopo MG57 |
| MG194 | EJ200: schede `PG …` controllate nell'elenco delle schede | 2 | se il cliente dice che sono le stesse dei civili |
| MG62 | `kb-check` nell'ingestion: una conoscenza rotta non si pubblica | 4 | dopo la produzione |
| MG89 | codici SP.ORIG. EJ200 (0 su 11 nelle RDR): trovarli o non controllarli | 3 | dopo la produzione |
| MG94 | regole proposte dal modello, provate a 0 $ con `eval rigioca` | 3 | dopo la produzione |
| MG65, MG106, MG107 | ciclo da tabella; tornate senza attesa; sessioni con ricerca più corte | 2 | dopo la produzione |

**Scartate:** MG21, MG22, MG25, MG59 (stessi errori, costo più alto); MG28, MG29 (perdono errori o
danno falsi); MG48, MG153 (nessun caso, l'Error della v1 era falso); MG51, MG64, MG98 (il
frontend non cambia); MG66-MG68, MG72 (non servono); MG90 (errori noti EJ200 non si chiedono);
MG131 (la classe sta nel manuale motore: falsi avvisi).

## 9. v1 contro v2

**Cancelli.** QA: tutto ✅ tranne `kb-check` dopo la grande ingestion. EJ200 in QA: copie cieche
6 su 7 (servono 30), un esperto sugli ERRATO. Produzione: QA con MOS, DR e targhe vere, un
esperto su 5-10 risultati (0 falsi, almeno 80% trovati), avvisi per ciclo ≤ 5 (oggi 2,2-3,4).

| Aspetto | v1 | v2 |
|---|---|---|
| Falsi errori sulle stampe giuste | 6 | 0 |
| Errori trovati sui 14 cicli (19 operazioni) | 15 | 16 (manca la classe dell'acido: documento) |
| Prova di ogni errore | testo libero | frase del manuale ritrovata dal codice |
| Cosa non ha controllato | non lo dice | `[non controllabile]` e `[da guardare]` |
| Lingue | solo inglese | italiano e inglese, dal codice |
| Stampe lette | 10/14 (si ferma sui DR senza serial) | 14/14 |
| Redshift che non risponde | targa saltata in silenzio | Warning |
| Costo e tempo | non misurati | 0,007-0,013 $, 14 s |
| Avvisi per ciclo | 1-2 | 2,2-3,4 |

**Dal frontend (3-12 → 11-12):** la v1 dà Error falsi dove la v2 ha ragione (grana 500, attacco
…110-033 «non esiste», targa della presa in carico, «op.10» nel collaudo eventuale, aree
«contraddittorie» della combinata); la v2 trova numeri, limiti al contrario e frasi diverse
tra le lingue che la v1 non vede. Dove la v1 è meglio: suggerisce il task o la scheda giusti
(stadio 5 050: scheda dell'FPI del pezzo intero con il task locale, MG152). Nessuna delle due
vede una frase che manca in una lingua.

## 10. Validazioni in QA

**Per ogni ciclo l'utente manda:** foto della stampa, intestazione e righe del risultato v2 e,
se c'è, della v1; se la stampa è giusta o con errori messi. Claude aggiunge una riga qui.

| Data | Ciclo | Rip. | Error v2 | Veri trovati | Falsi | v1 | Aperto |
|---|---|---|:-:|:-:|:-:|---|---|
| 11-12 | `e9b74c84` MOS st.6, con errori | A3 | 3 | 3 su 3 | 0 | 4, 1 falso (035) | — |
| 11-12 | `3896…` MOS st.6, con errori | A1 | 6 | 7 su 7 | 0 | 4, perde 010 e 050 | — |
| 11-12 | `f355dc3c` MOS st.7, con errori | A1 | 5 | 6 su 8 + 1 Warning | 0 | 1 vero, 1 falso | «rugosità» solo nella frase dei numeri |
| 11-12 | `04ecaabe` MOS st.7, giusta | A1 | 0 | — | 0 | 1 falso (040) | 040 e 060 Warning che cambiano (MG130) |
| 11-12 | stadio 5, stampa nuova | A1 | 0 | — | 0 | 2 sulle schede (040 falso, 050 da guardare) | riprova con 010 N/A: COPILOT compito 5 |
| 11-12 | stadio 6 B1, stampa nuova giusta | B1 | 0 | — | 0 | 0, 5 Warning | — |
| 11-12 | `737dec71` DR, S/N vuoto, cond. 2 | A6 | 1 | 1 su 1 (060) | 0 | — | serial non scelto: 2 pale con la cond. 2 (giusto) |
| 11-12 | DR st.7, S/N dato, cond. 2 | A9 | 1 | 060 (lente «superiore a 4X», il DR dice «not to exceed») | 0 | — | 010 Warning «non basta» |
| 11-12 | EJ200 A3, stampa nuova | A3 | 0 | — | 0 | — | rifatta in QA: 050 OK, 080 N/A (MG186), codici con i trattini (MG187); la 070 Warning: 2 codici non nella RDR (MG188, MG189) |
| 11-12 | EJ200, seconda stampa | — | — | — | — | — | foto solo fino alla 060: mancano le righe dopo e la parte destra |
| 12-12 | EJ200 A3, con MG188 | A3 | 0 | — | 0 | — | 020, 030, 080-095 N/A; 070 con i trattini, «RDR · »; il motivo del Task Code 070 scrive i codici senza trattini; targhe Warning (Redshift in pausa) |
| 21-12 | EJ200 rip. D1, stampa finta | D1 | 1 (020 raccordatura, «il manuale dice altro») | da dire (utente) | da dire | — | la prima volta 016, 018, 020 «non ha risposto in tempo» (non si riusa: rifatta, poi niente); 010 Scheda Warning «Manca la scheda» per un rivestimento; 040 Targa «(machine_tag)» (MG197) |
| 21-12 | EJ200 rip. C3, stampa finta | C3 | 0 | — | — | — | Validation Passed; 080 Task Code «Codici in un documento non citato» senza dove (MG197); 080 Op «non basta»: il documento è una RDR |
| 22-12 | EJ200 A3 (MG197 in QA) | A3 | 0 | — | 0 | — | 10 s; 070 «Nel catalogo: …» si vede; edizione 01 citata, c'è la 02; 0,31 mm di 020 e 040 = 1,25 × 0,25 (giusto) |
| 22-12 | EJ200 C3 (MG197 in QA) | C3 | 0 | — | 0 | — | manca una RI citata; 080 come la 070 di A3 |
| 22-12 | EJ200 D1 (MG197 in QA) | D1 | 1 (020) | da dire (utente) | da dire | 010 Scheda falso (MG199); 010 e 035 Targa: attiva ma non nei dati TM | manca un documento citato; RI «dato incerto»; il testo della 020 non diceva la differenza (MG199) |
| 22-12 | EJ200 A3 (MG199 in QA) | A3 | 0 | — | 0 | — | tutto come atteso; i codici della 070 sono in 14 e 13 pubblicazioni |
| 22-12 | EJ200 C3 (MG199 in QA) | C3 | 0 | — | 0 | — | 080 «non basta» (prima OK); la RI mancante è di un altro ciclo |
| 22-12 | EJ200 D1 (MG199 in QA) | D1 | 0 | da dire (020) | 0 | 010 Op.: «sotto cartelle» (MG200) | 020 in disaccordo, 2 su 3; 016 «non basta» |
| 22-12 | EJ200 C1 (MG199 in QA) | C1 | 0 | — | 0 | «Forse intendevi» sulla RI (MG200) | manca la RI: descrizioni e codici non verificati; 010 e 060 Targa fuori dai dati TM |
| 22-12 | EJ200 C2 (MG199 in QA) | C2 | 0 | da dire (005, METODO 1 contro METODO 2 in testata: MG202) | 0 | «Forse intendevi» sulla RI (MG200) | manca la RI (la stessa di C1); 020 «già segnalato» invece di N/A (MG201); 010 e 060 Targa fuori dai dati TM |
| 22-12 | EJ200 supporto cuscinetto (MG199 in QA) | C1 | 0 | — | 0 | «Forse intendevi» su RI e RN (MG200, MG201) | mancano RI e RN; issue 05 persa nella fonte (MG201); 010 Targa fuori dai dati TM |
| 22-12 | EJ200 C2 (MG208 in QA) | C2 | 0 | da dire (005, METODO 1 contro 2: Warning) | 0 | — | tutto come atteso; manca la RI |
| 22-12 | EJ200 supporto cuscinetto (MG208 in QA) | C1 | 0 | — | 0 | — | tutto come atteso; mancano RI e RN |
| 22-12 | EJ200 D1 (MG208 in QA) | D1 | 1 (020) | 0 (figura non messa apposta) | 0 | 025 Op. (MG209) | la 020 non dice la differenza (MG209); 022 in disaccordo sulla figura 4; 040 Tabella 3 non nel testo: da guardare |
| 22-12 | EJ200 C3 (MG208 in QA) | C3 | 0 | — | 0 | 037 Op. (MG209) | 020 spigoli e 035 rugosità: numeri non nel testo |
| 22-12 | EJ200 A3 (MG208 in QA) | A3 | 0 | — | 0 | 020, 040 e 050 Op. (MG209) | 070: numeri della marcatura, stanno nei data module |
| 22-12 | EJ200 D1, ore 14:43 (ancora MG208) | D1 | 1 (020: figura 5 contro 4) | 0 (figura non messa apposta) | 0 | 040 «Area A5» da guardare sulla RI | 016 «non basta» senza dire cosa; 022 Warning per la stessa figura della 020; manca la seconda riga OEM |
| 22-12 | EJ200 C3, ore 14:44 (ancora MG208) | C3 | 0 | — | 0 | 050 Op. «Macchina» (MG209) | 080 Op. N/A con 3 limiti scritti: doveva essere Warning come A3 070; 020 e 035 giuste |
| 22-12 | EJ200 A3, ore 14:45 (ancora MG208) | A3 | 0 | — | 0 | 020 e 040 Op. (MG209: 1,25 × 0,25 = 0,31) | 070 giusta; «Completed with Warnings» si vede |
| 22-12 | EJ200 D1, ore 15:24 (MG211) | D1 | 0 | — | 0 | — | 020 Warning sulla figura; 022 OK; sigla OEM da togliere dalle fonti |
| 22-12 | EJ200 C3, ore 15:25 (MG211) | C3 | 0 | — | 0 | 037 Op. (lente 10X) | 005 SD trovata; 080 N/A; 035 non dice quale valore manca (rugosità) |
| 22-12 | EJ200 A3, ore 15:26 (MG211) | A3 | 0 | — | 0 | 020 Op. (limite senza numero) | 040 calcolo 0,31 giusto; 070 N/A |
| 22-12 | EJ200 supporto cuscinetto, ore 15:26 (MG211) | C1 | 0 | — | 0 | fonte RN «non caricata»: c'è la 15 | 067 e 069 non controllate; manca la RI |
| 22-12 | EJ200 D1, ore 15:48 (MG212) | D1 | 0 | — | 0 | — | 020 OK, due fonti, Targa 035 per intero |
| 22-12 | EJ200 C3, ore 15:49 (MG212) | C3 | 0 | — | 0 | — | 037 OK; 035 dice «rugosità 1.6 Ra», da guardare nella figura 1 |
| 22-12 | EJ200 A3, ore 15:49 (MG212) | A3 | 0 | — | 0 | 020 e 040 Op. (conto 1,25 × 0,25) | niente più avviso su lunghezza e larghezza |
| 22-12 | EJ200 A3, ore 16:26 (MG212) | A3 | 0 | — | 0 | come alle 15:49 (MG213) | uguale alle 15:49; la RDR è citata alla issue 01, c'è la 02 |
| 22-12 | EJ200 C3, ore 16:40 (MG212) | C3 | 0 | — | 0 | — | 020 e 035 Warning giusti: valori forse nelle figure 2 e 1; 080 aspetta MG214-MG215 |
| 22-12 | EJ200 C3, ore 17:37 (MG218) | C3 | 0 | — | 0 | 020 e 035 da ripetere con MG219 | 080 Warning sbagliato: la RDR dice YES (MG220). Il passo 5 della RDR (bilanciatura, con la RI alla issue 08) non è tra le operazioni: da chiedere |
| 22-12 | EJ200 C3, ore 17:59 (MG221) | C3 | 0 | — | 0 | 080: «altezza min 6,5», nel ciclo è il max (MG222) | **020 e 035 OK dal disegno** (figura 2, pag. 6); 080 OK, codici Info; resta solo la RI mancante |
| 22-12 | EJ200 A3, ore 18:00 (MG221) | A3 | 0 | — | 0 | — | 020 e 040 OK con il conto 0,31; 070 OK, codici Info; resta solo l'edizione della RDR (01, c'è la 02) |
| 22-12 | EJ200 D1, ore 18:01 (MG221) | D1 | 0 | — | 0 | — | descrizioni e codici tutti OK o N/A; 010 e 035 Targa fuori dai dati TM; OEM non caricato; RI «dato incerto» |
| 22-12 | EJ200 supporto cuscinetto, ore 18:00 (MG221) | C1 | 0 | — | 0 | 067 e 069: il punto «non trovato» è solo la issue, già detta nella fonte (MG223) | la RN issue 15 si usa: 067 e 069 controllate, testo trovato a pag. 8; manca la RI |
| 22-12 | `e9b74c84` MOS st.6, con errori, ore 18:06 (MG221) | A3 | 3 | 3 su 3 | 0 | 040: la cella perde «raccordare» (MG224) | 025 numero e task, 040 azione; niente falso sulla 035 |
| 22-12 | stadio 5, ore 18:08 (MG221) | A1 | 0 | da dire (060) | 0 | la 060 cita il manuale dell'altro motore e la v2 non lo dice (MG225) | 010 N/A giusto; 060 «non basta»: c'è solo il titolo del subtask |
| 22-12 | stadio 7, stampa giusta, ore 18:08 (MG221) | A1 | 0 | — | 0 | 040 Warning falso, 1 verifica su 3 (MG226, non fatta) | dice che la classe I dell'attacco non esiste; stesso testo OK sullo stadio 6 |
| 22-12 | stadio 6, stampa giusta, ore 18:09 (MG221) | A1 | 0 | — | 0 | — | «Validation Passed», tutto OK o N/A |
| 22-12 | stadio 6, stampa giusta, ore 18:26 (MG225) | A1 | 0 | — | 0 | — | «Validation Passed» |
| 22-12 | stadio 7, con errori, ore 18:27 (MG225) | A1 | 5 | 010, 030 (testo e task), 040, 050 Targa | 0 | 060 «non basta» | 050 Op. Warning: valore solo in inglese |
| 22-12 | stadio 7, stampa giusta, ore 18:28 (MG225) | A1 | 0 | — | 0 | 060 «non basta» (MG130) | 040 OK, alle 18:08 era Warning: il modello cambia |
| 22-12 | stadio 5, ore 18:28 (MG225) | A1 | 0 | — | 0 | — | 060 Warning «Manuale diverso da quello del ciclo»: come atteso |
| 22-12 | EJ200 A3, ore 18:29 (MG225) | A3 | 0 | — | 0 | — | uguale alle 18:00 |
| 22-12 | EJ200 C3, ore 18:30 (MG225) | C3 | 0 | — | 0 | — | 080 «altezza min 0,75 max 6,5 mm»; 020 e 035 OK dal disegno |
| 22-12 | EJ200 supporto cuscinetto, ore 18:31 (MG225) | C1 | 0 | — | 0 | 067: «rev. 15» (MG223, completata dopo) | 069 OK |
| 22-12 | EJ200 D1, ore 18:32 (MG225) | D1 | 0 | — | 0 | 035 Op. «materiale della soluzione» (MG227) | alle 18:01 la 035 era OK |
| 22-12 | `e9b74c84` MOS st.6, con errori, ore 18:36 (MG225) | A3 | 3 | 3 su 3 | 0 | — | 040: frase intera, «solo in inglese: raccordare» (MG224); nessun Warning |
| 22-12 | EJ200 supporto cuscinetto, ore 18:47 | C1 | 0 | — | 0 | 067: «limite residui» (MG228, fatta dopo) | l'avviso sulla issue non c'è più; 069 OK |
| 22-12 | EJ200 D1, ore 18:48 | D1 | 0 | — | 0 | — | 035 OK (MG227); descrizioni e codici tutti OK o N/A |
| 22-12 | stadio 5, ore 18:49 | A1 | 0 | — | 0 | — | uguale alle 18:28; 060 da chiedere a chi scrive i cicli |
| 22-12 | stadio 7, stampa giusta, ore 18:52 | A1 | 0 | — | 0 | 010 «non basta» (alle 18:28 OK con «Da guardare a mano») | 060 e 040 OK; nel log 2 righe rifatte (MG130 è in QA) |
| 23-12 | EJ200 A3, ore 9:50 | A3 | 0 | — | 0 | — | 1 Warning: issue 01 citata, c'è la 02 |
| 23-12 | EJ200 C3, ore 9:51 | C3 | 0 | — | 0 | — | 1 Warning: manca la RI; 020 e 035 OK dal disegno |
| 23-12 | EJ200 supporto cuscinetto, ore 9:52 | C1 | 0 | — | 0 | — | 067 e 069 OK (MG228); mancano OEM e RI |
| 23-12 | EJ200 D1, ore 9:53 | D1 | 0 | — | 0 | 022 figura del DT (MG230, fatta dopo) | alle 18:48 del 22-12 la 022 era OK |
| 23-12 | EJ200 C1, ore 9:54 | C1 | 0 | — | 0 | — | mancano OEM e RI; 010 e 060 Targa fuori dai dati TM |
| 23-12 | EJ200 C2, ore 9:54 | C2 | 0 | 005 METODO 1 contro 2: Warning | 0 | — | mancano OEM e RI (la stessa di C1); 010 e 060 Targa |
| 23-12 | EJ200 A3, ore 10:11 (MG230) | A3 | 0 | — | 0 | — | uguale alle 9:50 |
| 23-12 | EJ200 C3, ore 10:12 (MG230) | C3 | 0 | — | 0 | — | uguale alle 9:51 |
| 23-12 | EJ200 supporto cuscinetto, ore 10:13 (MG230) | C1 | 0 | — | 0 | 067 e 069 «non basta» (alle 9:52 OK) | la 067 si ferma sulla issue 09 contro 15 |
| 23-12 | EJ200 D1, ore 10:14 (MG230) | D1 | 0 | — | 0 | — | 022 e 035 OK |
| 23-12 | EJ200 C1, ore 10:15 (MG230) | C1 | 0 | — | 0 | — | uguale alle 9:54 |
| 23-12 | EJ200 C2, ore 10:15 (MG230) | C2 | 0 | 005 METODO 1 contro 2: Warning | 0 | — | uguale alle 9:54 |
| 23-12 | EJ200 A3, ore 10:25 (MG230) | A3 | 0 | — | 0 | — | uguale alle 10:11 |
| 23-12 | EJ200 A3, ore 10:42 (MG232) | A3 | 0 | — | 0 | — | 070 Task Code OK: la RDR dice YES, pag. 3 |
| 23-12 | EJ200 C3, ore 10:43 (MG232) | C3 | 0 | — | 0 | — | 080 Task Code OK: la RDR dice YES, pag. 5 |
| 23-12 | EJ200 supporto cuscinetto, ore 10:46 (MG232) | C1 | 0 | — | 0 | — | 067 e 069 OK, pag. 8 della RN 15 (MG231) |
| 23-12 | EJ200 D1, ore 10:47 (MG232) | D1 | 0 | — | 0 | — | 022 e 035 OK, uguale alle 10:14 |
| 23-12 | EJ200 C1, ore 10:47 (MG232) | C1 | 0 | — | 0 | — | uguale alle 10:15 |
| 23-12 | EJ200 C2, ore 10:48 (MG232) | C2 | 0 | 005 METODO 1 contro 2: Warning | 0 | — | uguale alle 10:15 |
| 23-12 | EJ200 A3, ore 11:16 (deploy delle 11:12) | A3 | 0 | — | 0 | — | 070 Task Code OK, solo «La RDR chiede la marcatura: YES (pag. 3).» |
| 23-12 | EJ200 supporto cuscinetto, ore 11:16 | C1 | 0 | — | 0 | — | 067 e 069 OK, seconda volta di fila (MG231) |

**Da controllare a mano** (dove guardare):
- EJ200 A3: cosa cambia nella issue 02 della RDR; limiti della raccordatura (020, 040); schede
  `PG …`; attacco chimico della 050; marcatura della 070 nel documento dei codici.
- Stadio 5 A1: 030 l'SPM `…350-002` (0,05 mm dopo la macchina); 040 `…110-033` gamma TiAl classe
  I; 050 la scheda del penetrante (`…230-001` o `…230-002`); 060 il subtask `…220-001`.
- `04ecaabe`: 010 figura 801 (4/2/2); 050 ispezione `…200-801` e `…230-002`.

**Documenti che mancano:**

| Documento | Visto in | Stato |
|---|---|---|
| M4, M5, M6; un capitolo di M3; 3 task di M1 | piano MG73 | da ingestionare |
| Manuale motore st.6: REPAIR 001 (sezione 31); task `…220-265`, `…220-267`, `…200-268`; SPM `…340-031` | stadio 6 | da cercare |
| Manuale motore st.5: testo del subtask `…220-001` (c'è solo il titolo) | stadio 5 060 | da reingestionare |
| Documento della classe dell'acido | 2 errori noti non trovati | da cercare |
| DT delle operazioni (non su S3) | 050/070 di molti cicli | li carica l'utente con la validazione (lavaggio, ramo `dt`) |
| Dettagli tecnici dell'officina; checklist del collaudo finale | stadio 5 010; `e9b74c84` 060 | restano a mano |

## 11. Da correggere nell'indice (con MG73)

- Task falsi: un «TASK …» a inizio riga dentro un rimando apre un task (5 su 28; corretti
  nell'ingestion, da ricontrollare alla prossima); un task SPM (capitolo 70) citato in un manuale
  motore diventa un task di quel file (la v2 cerca prima nell'SPM).
- Titoli come `72-00-01 REPAIR 001` non registrati (la v2 li trova nel testo); righe
  `… Repair 002` degli elenchi «Referenced Procedures» prese per il task (MG147).
- Targa `90` con lettere rovinate; voci RDR «OTHER» e nomi dei manuali (`aliases.json`).
- Schede FPI GENX livello 3: si distinguono solo dal campo `treatment` («LOCAL REMOVER» o no).

## 12. Le stampe viste

- MOS e DR: testata a ogni pagina, tabella ad asterischi, manuale nel piè di pagina («RIP: …
  OEM: …»), banner `*** C O N T I N U A ***`; una stampa DR scrive «D.R. CASE #…» e «APPLY ON
  S/N …», mai la condition; righe modificate a mano in fondo al PDF.
- Ciclo combinato (MG120): `RIPARAZIONI : A2A4`, numero nuovo con sotto quello d'origine.
- Pale LPT: il terzo gruppo del task dice lo stadio (31 = stadio 6, 32 = stadio 7).
- «Operazione eventuale» (025, 035): si annulla se non c'è metallo in rilievo; il collaudo della
  035 riguarda la 025. «Op.10» è sbagliato quando la 010 è la NOTE (cicli kaizen e A4).
- M1, raccordatura: attacco `…110-033` e `…110-034` classe I; FPI spot `…230-002` classe D;
  L e W almeno 10 volte la profondità. SPM, metallo in rilievo `…350-029`: «120 grit or finer»,
  la grana 500 va bene. Gamma TiAl: l'SPM dell'attacco lo tratta a parte.
- Errori noti per impronta: `eval/errori-noti.yaml`.
