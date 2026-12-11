# Memoria del progetto

I fatti da sapere prima di lavorare con l'utente. Corta di proposito: la storia è in git.
Come funziona il programma: `DOCUMENTAZIONE.md`. Cosa fare sul PC: `COPILOT.md`.

## 1. Dove siamo (4-12-2026)

**L'utente presenta la v2 verso metà dicembre.** Il messaggio: nella v1 «OK» vuol dire «non ho
visto contraddizioni»; nella v2 «ho controllato, e la frase citata l'ha ritrovata il programma
nel manuale». Dove il manuale non dice niente, la v2 lo dice invece di scrivere OK.

| | MOS e DR | EJ200 |
|---|---|---|
| Errori trovati | 43 su 45 stabili (piccolo), 31 su 31 (grande) | copie cieche 6 su 7, 0 sfuggite |
| Falsi errori | 0 | 0 (su poche operazioni) |
| Costo, tempo a ciclo | 0,007-0,013 $, 14 s | 0,012 $, 16-22 s |
| Conoscenza | di prova: mancano M4, M5, M6 | campione QA; alcune fonti non sono su S3 |

**Da fare, in ordine** (COPILOT sezione 1): ultime prove dal frontend; `qa`, Salvare, merge su
`develop` (dal PC: l'utente è il proprietario, niente pull request; dal 7-12 anche un collega
lavora sul ramo feature: l'utente fa la pull delle sue modifiche), prova dal frontend QA (tabella delle macchine uguale alla v1: MG108 fatta il 4-12); grande ingestion (MG73) e cancelli di `V1_CONTRO_V2.md`; produzione.

**Prove in QA (dall'11-12):** la v2 è in QA (MG161-MG167 visti dal frontend). Ogni ciclo
provato va in `VALIDAZIONI_QA.md` (esito v2 e v1, da rivedere, documenti che mancano). Primo:
`e9b74c84`, 3 errori veri su 3, nessun falso (la v1 un falso sulla 035); da lì MG177.

**Deciso dall'utente:** niente domande al collega del frontend né a chi ha dato le stampe EJ200;
una miglioria non può costare più del 10% di tempo per ciclo se non trova errori in più; grande
ingestion per ultima; EJ200 dal frontend in locale sì (1-12); nel frontend testi corti (perché
120 caratteri, frase del manuale 80, descrizione circa 150).

**Quando c'è tempo:** guida agli unit test chiesta in azienda. Ingestion e indice: repository
cartella `ingestion_v2` sul PC, il codice completo (COPILOT 7), in git sul ramo
`feature/ingestion-v2` (prima `pulizia-ingestion`, 8-12); la copia nel repository privato non si usa più (7-12).
**Modifiche del collega alla v2 (7-12):** l'utente fa la pull sul PC e le manda in foto
(COPILOT 2.4); Claude le porta su `main` e dice «portate» (fatto il 7-12 per il commit «new
routes»). Il collega ha chiesto test più veloci: nei test i nuovi tentativi non aspettano più
(`tests/conftest.py`), da 43 s a 13 s qui. Dopo «portate» (7-12, chiesto dall'utente): log del
caricamento (`Ciclo <impronta>: 0/4 … 4/4` o `FALLITA`, in `api/runner.py` e `pipeline.py`,
non in `app_backend.py`) e le migliorie MG142-MG155 (quelle incerte come Warning «da
guardare»: MG149, MG150, MG152). Sul PC (8-12): salvate nel repository aziendale in due commit,
prima la versione «portate» (Aggiornare con `$versione`), poi l'ultima; ora prove dal frontend
con i log, poi QA. La procedura per portare una pull del collega era COPILOT 2.4 (in git).
`app_backend.py`: dal 7-12 era del collega e Claude non lo toccava; il 9-12 l'utente ha deciso di
tornare alle rotte che funzionano col frontend, quindi Claude lo cura di nuovo e Aggiornare lo
copia (accesso, log e metriche del collega restano).
**9-12 sera (chiesto dall'utente: servizio solido, secret giusto, niente v1):** `null` nel secret
non diventa più "None"; log `Knowledge loaded in N s` e attesa del turno; risposte gzip;
`tests/test_robustezza.py` (avvio come in QA con solo `CV_ENV_SECRET`, carico misto, Redshift
giù, EJ200 rotto); comandi `controlla-qa` (secret chiave per chiave, gratis) e `carico` (MOS, DR,
EJ200 insieme sul PC) in COPILOT 6.0, prima di Salvare e `develop`. `qa` senza la v1 ora tiene
database e query già scritti in `data/cv-env-secret.json` (prima li perdeva). La v2 non usa
più la cartella della v1: in `develop` si può togliere.
Primo `controlla-qa` sul PC (9-12 sera): tutto OK (47 chiavi, conoscenza in 2,2 s, modello
uguale) tranne il certificato, che copia il buildspec al build: corretto il controllo.
Primo `carico` (9-12 sera): 10 cicli insieme (5 MOS, 2 DR, 3 EJ200) tutti riusciti, tetto 6,
avvio 2,1 s, mediana 19 s, massimo 53 s, 0,15 $. Un EJ200 (impronta che comincia per 4847) con 0 sessioni del modello:
nessuna descrizione confrontata col manuale (fonti forse non su S3), da guardare in QA.
**9-12 notte:** in locale le macchine da Redshift diretto: ogni targa Warning (l'host del
secret dal PC non si raggiunge; ora il testo dice «Elenco delle macchine attive non
raggiungibile (Redshift)», la causa nel log). EJ200: tanti Warning nel Task Code Feedback perché
i codici si cercano nel testo dei documenti citati, che nel campione mancano o hanno un'altra
issue. Aperto: la prima validazione di una chat nuova perde le righe e gira all'infinito (la
seconda va): servono log del terminale e F12 → Network. Grande ingestion EJ200 (300-400 file):
`ej200-scegli` (MG158) li sceglie dai metadati S3 e li copia nel campione di test; Copilot non
li sceglie (non legge EJ200); il Prompt L chiede a Copilot il tetto per tipo (20, del 28-11),
come lanciare da SageMaker, tempi e costi. COPILOT ridotto allo stretto necessario (chiesto
dall'utente).
9-12 sera, prima copia: 301 file tutti RDR (le cartelle dei citati hanno centinaia di RDR e
riempivano i posti). Ora i posti si dividono prima per tipo; per aggiungere RN ed EF a un
campione che ha già gli RDR c'è `ej200-aggiungi` (fino a 400, D-146). RN spesso scansionati:
costano di più (circa 0,45 $ l'uno contro 0,19 di media).
Campione di test EJ200 pronto (9-12 notte): 400 PDF, RDR 324 · RN 70 · RI 6.
SageMaker: lo spazio è `ml.t3.medium` (2 CPU, 3 GB visti, 5 GB di disco): troppo piccolo. Il giro
si fa il 10-12 di giorno su `ml.m5.xlarge` (o `2xlarge`), 20 GB, `WORKERS = 4`, codice di `develop`,
celle 1-6, l'utente davanti (deciso dall'utente): il guardiano resta per i giri di notte.
Giro EJ200 di notte (chiesto dall'utente, 9-12): Prompt N (COPILOT 7.5) fa scrivere a Copilot
un guardiano (`ingestion_v2/notte.py`, celle «Notte» e «Stato»): ferma il giro come Interrupt
per tempo, blocco, giro in tondo, costo (tetto notte 120 $), errori, disco o memoria; scrive
`FERMATO` e non riparte da solo; pubblica solo se finito con al massimo il 10% di falliti.
Rischio: lo spegnimento automatico dello spazio SageMaker lascia il lucchetto 24 ore.
Prompt N fatto (10-12 notte): `notte.py`, `src/ingestion/night.py`, celle 8 Notte e 9 Stato, 50 test
(uno solo su Linux: si lancia su SageMaker), suite verde; salvato su `feature/ingestion-v2` (7.1, 10-12 mattina). Giro EJ200 del 10-12: SageMaker
`ml.m5.xlarge` (4 CPU, 15 GB, 20 GB di disco), pull di `develop` (`a5e00b7`; due file cambiati a
mano, `batch.py` col D-140 già in `develop` e la task definition civil, messi in `git stash`),
versione EJ200 pubblicata prima del giro: quella del 29-11 (per tornare indietro).
Esito (cella 5): circa 20 minuti (non 2-5 ore), codice 0, indice `published`, 18 $ (stima era
75 $), 1187 chiamate; conteggi: input 400, falliti 0, saltati 48 (già fatti in giri prima), doppi 3,
`status_ok` 312, `status_needs_review` 88, JSON completi 400, markdown completi 332 e incompleti 68.
Da capire: cosa vuol dire «da rivedere» e «markdown incompleto» (forse RN scansionati) e se si
rifanno; un avviso «model output outside schema». Cella 6: versione nuova pubblicata (prima quella
del 29-11), indice con 391 documenti, 4 conflitti, 0 non letti; `tasks`, `tags`, `sheets`, `dr` a 0
(campi del civile). Da capire: i 4 conflitti e i 9 documenti in meno (400 input, 391 nell'indice).
Secondo giro del 10-12 (pomeriggio), lanciato dall'utente: **700 input** (300 in più nel campione:
D-146 ne autorizza 400, da chiarire), 397 saltati, 1 fallito, 3 doppi, 363 ok, **336 da rivedere**,
markdown completi 383 e incompleti 316, 104,8 $, 6195 chiamate, codice 1 «giro incompleto» ma
indice `published`. I nuovi 300 escono quasi tutti «da rivedere»: capire i motivi (solo conteggi). EJ200 dal frontend in locale (10-12 pomeriggio): 13 Warning Task Code, 9 solo perché il
ciclo scrive i codici attaccati e i documenti con i trattini: MG160 (trattini non contano, nota
quando la forma è diversa; la nota a schermo non si vede nelle celle OK, da decidere se metterla
dopo «Da guardare a mano»). Dopo: un solo Warning, vero. Copilot su Agent aveva letto dati EJ200:
ricordato di rimetterlo su Ask. Piano (COPILOT 1): chiudere il giro, Salvare + 6.1 + 6.2 per
portare MG159-MG160 in QA, prove QA, togliere la v1. Giro chiuso e MG159-MG160 in QA il 10-12 sera (detto dall'utente,
senza foto): i 300 file in più erano autorizzati (detto dall'utente,
10-12; da scrivere in `stato.yaml` come decisione dopo D-146); mancano la cella 6 e i motivi dei
«da rivedere». Prove QA fatte insieme, una validazione alla volta (chiesto dall'utente). Notebook di giorno: celle 1-6; la cella 3 stampa le impostazioni (bucket compreso: niente foto).
COPILOT ripulito il 10-12 notte (chiesto dall'utente): sezione 1 con i soli passi da fare, 7.5
corta (fatti e un blocco per scegliere altri file), tolta la vecchia 6.3 (ripeteva la sezione 4).
Prompt P (10-12 notte): il giro fa tutti i 400 PDF; tetto 300 $ (stime prenotate), 4 worker già
nella task definition, nessun limite di documenti o tempo; stima circa 75 $.
Funzionalità future (9-12, dal cliente): `FUNZIONALITA_FUTURE.md`. DT delle operazioni (docx non
su S3): consigliata la lettura automatica dalla conoscenza, caricamento solo di riserva. Cicli da
un RDR: la più importante; bozza con requisiti citati, codici scelti dal codice, validata dalla v2.
Dal 10-12 notte l'utente lavora sulla v2 direttamente su `develop` (detto dall'utente): in
COPILOT tolte la merge (vecchia 6.1) e la storia del ramo feature (vecchia 6.3); Salvare fa il
push su `develop`, dopo aver unito quello che c'è di nuovo, e la pipeline parte da lì.
Merge in `develop` fatta il 9-12 sera (228 file): domani pipeline verde e Force new deployment.
Prompt M: decisione D-146 in `stato.yaml` (fino a 400 PDF EJ200 nel campione di test).
Più di 400 file: un'autorizzazione nuova e più giri (tetto 300 $ e lucchetto 24 ore a giro).
**Prompt L (9-12):** nel codice dell'ingestion nessun tetto di file; il «20 per tipo» è D-144 di
`stato.yaml` (vale ancora per RN e RI): serve una decisione nuova (Prompt M). 0,19 $ a file
(giro del 19-11: 46 file, 8,35 $); 350 file circa 60-70 $ (fino a 170 $ con molti RN
scansionati), tetto 300 $ a giro, ore; ripresa saltando i file fatti; lucchetto 24 ore. Giro da
SageMaker: `avvio_sagemaker.ipynb`, `PROGRAM = "ej200"`, celle 1-6; foto solo della cella 6.
**Code review dell'ingestion (7-12, 8-12):** Copilot ha fatto i prompt A, D, C e B (test, lint e
tipi verdi, niente commit, «Pronto per QA: sì»): `uncertainty.json` con lo schema della v2 (il
resto in `ingestion_report.json`; `check_uncertainty` ferma la costruzione se il file è
sbagliato); i 5 task falsi corretti in `text.py` (riga dopo «Refer to», codice seguito da «(»,
capitolo 70 in un manuale motore; `capitoli_rimando` in `regole.json`), da ricontrollare alla
prossima ingestion (COPILOT 7.6). Prompt E (8-12): i 13 motivi dell'ingestion hanno ora una frase
in italiano nella v2 (`checks/uncertainty.py`: dubbio vero, incompleto, doppioni). Prompt F
(8-12): un documento o record incompleto si pubblica (`partial: true`, righe con
`needs_review`); fuori solo senza testo o illeggibile. Da decidere più avanti: i record `blocked`
si rifanno con il modello a ogni giro (costa). **8-12 sera:** un solo ramo fatto (`pulizia-ingestion` cancellato); la v2 con MG156 salvata nel
ramo feature (Aggiornare verde, 7 file); il collega ha finito: il 9-12 ingestion e v2 vanno in
`develop` (COPILOT 1). Prove dal frontend in locale fatte; si rifanno in QA (deciso dall'utente).
**Prompt G (8-12):** per `ingestion_v2` manca il buildspec, il Dockerfile va sistemato, su AWS
e nel repository dell'infrastruttura non c'è niente; il deploy (pipeline, ECR, ruoli, task
definition, primo giro con Run new task) lo fa l'utente a mano (COPILOT 7.5). Il buildspec della
cycle validation non aggiorna il servizio ECS: dopo la pipeline serve «Force new deployment» (6.2).
**Prompt H (8-12):** `ingestion_v2/buildspec.yml` nuovo (uv 0.13.1, test con `--all-groups`, push
SHA e `latest`; variabili `AWS_ACCOUNT_ID`, `AWS_REGION`, `ECR_REPO_NAME`; CodeBuild Privileged),
Dockerfile su `public.ecr.aws` con i certificati, policy senza `s3:DeleteObject` e con KMS; 2099
test verdi; `docker build` mai provato (sul PC niente Docker). Salvato (`ac34df4`).
**Prima del deploy (8-12, chiesto dall'utente):** Claude non conosce bucket, repository e risorse
AWS dell'ingestion: il Prompt I (COPILOT 7.3) chiede bucket e cartelle (con nomi descrittivi),
avvio, partenza automatica e attivazione; il blocco 7.4 (sola lettura) mostra cosa gira su AWS.
In `develop` non dovrebbero esserci servizi ECS dell'ingestion. La 7.2 (8-12) si è fermata: «conflitti con develop»
(in `develop` tolti tre documenti del deploy, cambiati `DOCUMENTAZIONE_TECNICA_INGESTION_V2.md` e
`metodo/stato.yaml`); merge annullata. Il blocco di sola lettura (8-12) ha mostrato: base comune 18-11; in `develop`
4 commit dell'utente su `ingestion_v2` (19-24 novembre: Python 3.13, RM/manuali nel batch, policy,
decisioni D-140…D-143, tolti `CHECKLIST_DEPLOY_QA.md`, `DEPLOY_QA.md`, `Guida_avvio_test_ingestion.md`).
Soluzione (COPILOT 7.2b): merge di `develop` nel ramo, `DEPLOY_QA.md` resta, gli altri due via,
Prompt J unisce `DOCUMENTAZIONE_TECNICA_INGESTION_V2.md` e `stato.yaml`; poi 7.2. Nel loro
`stato.yaml` la decisione D-138 (18-11) dice che l'infrastruttura AWS la crea un altro team e
la D-139 che il push su `develop` avvia la pipeline dell'immagine: confermato dall'utente
l'8-12 sera: l'infrastruttura c'è già (altro team); lui dopo `develop` controlla l'immagine in ECR e
fa «Force new deployment» su ECS (COPILOT 7.5). Non crea risorse. Il login AWS dell'utente usa `--profile`. COPILOT ripulito l'8-12 (tolti
macchine attive, analisi a mano, `qa`: in git). Sull'ingestion v2 lavora solo l'utente: tutto su
`feature/ingestion-v2` (fatto l'8-12), poi merge squash in `develop` (COPILOT 7.2).
**Obiettivo dell'utente (8-12):** dopo `develop` buildspec e Dockerfile costruiscono `ingestion_v2`
e una pipeline la mette su ECS. `indexing` è l'ingestion vecchia (nome sbagliato): girava solo su
SageMaker, mai su ECS, quindi pipeline, ECR ed ECS dell'ingestion sono da fare nuovi, copiando la
Cycle Validation; l'ingestion è un giro che finisce (task ECS lanciato o programmato, non servizio); prima di `develop` il prompt G
(fatto l'8-12) dice cosa c'è già e cosa manca (anche nel repository dell'infrastruttura). Aperto: togliere `s3:DeleteObject`
dal ruolo AWS.
**Prompt I e J (8-12 sera):** J ha risolto i due conflitti (D-140 di `develop` resta; il D-140 del
ramo, campione RDR, diventa D-144; un D-99 doppio diventa D-145), 2103 test verdi, pronto per il
commit. Salvato l'8-12 sera (`d6edede`, fuori da `ingestion_v2` solo il `.gitignore`
di `develop`), poi ingestion in `develop` (7.2, `a5e00b7`, 83 file). 7.4 (account QA): c'è il repository ECR
dell'ingestion e un cluster dedicato vuoto; nessun servizio né orario fisso dell'ingestion;
pipeline e CodeBuild sono nell'account CI/CD. **Cartelle (deciso dall'utente, 8-12):** in QA il
campione di test e l'output di test; in PROD altre cartelle, da scegliere insieme (variabili
della task definition). Prompt K (9-12): le cartelle QA sono già
decise e coincidono ovunque (campione di test → output di test, obbligato dal codice); la v2 punta
al `current.json` civile dell'output di test nel secret di ambiente (dal 9-12, non più nel
Dockerfile); una variabile nella task definition della v2 lo sovrascriverebbe. PROD: possibilità
A (`cv3/`, predefinito della v2), B, C, D (no); proposta A. Prossimo: blocco di controllo (7.3),
poi 7.5. I (sola lettura): un solo bucket per ambiente, lo stesso della cycle
validation; l'output QA ha un prefisso fisso (il codice lo obbliga col campione), PROD non ancora
deciso; la v2 QA legge il `current.json` civile di quell'output ogni 5 minuti; EJ200 sempre acceso (9-12).
Nei repository **non c'è infrastruttura dell'ingestion**: solo allegati, `DEPLOY_QA.md` e un
ticket all'altro team (ECR `cycle-validation-ingestion`, negli allegati `ingestion-v2`; tre
configurazioni; schedule PROD spente). Pipeline della cycle validation nell'account PROD (CI/CD,
`develop` → ECR QA). Quindi cosa esiste davvero lo dice la 7.4. L'ingestion è un **task**, non un
servizio: si lancia con **Run task** (un servizio la riaccenderebbe a ogni fine giro: giri
continui e spesa). **Mai Stop a mano:** SIGTERM non è gestito, il lucchetto resta 24 ore. I task
falliti sul cluster QA non mandano email di allarme. Il primo giro ECS salta quello che SageMaker
ha già fatto (stesso output). **Problema:** il ticket prevede tre schedule (civile, RN+RI, RDR
giornaliero), ma un giro con solo RDR (o solo RN+RI) fa calare l'indice oltre il 10%
(`drop_blocked`): servono due schedule (civile, ej200 completo). Documenti da allineare: log 14
o 30 giorni, `run.lock` «assente» contro `released: true`, RM escluso o incluso, nome ECR.
**Documenti «incompleti» (8-12, deciso dall'utente):** molti escono segnati come incompleti per
problemi di lettura anche se vanno bene; si sistema più avanti, intanto non deve bloccare. v2:
CORRETTO con una nota (MG156); ingestion: pubblicati comunque (prompt F fatto, 8-12).
Lasciati per dopo: comandi `review`/`rollback`/`publish`,
`CONVERTER_VERSION` (parole spezzate nei documenti vecchi: alla grande ingestion).

## 2. Come lavoriamo

Le regole sono in `CLAUDE.md`. In più:

- **Repository aziendale:** la v2 in `app_cycle_validation_v2/`, ramo `develop` (dal 10-12,
  deciso dall'utente: niente più ramo feature né merge; il push di Salvare fa partire la
  pipeline di QA); la v1 non si tocca. Commit e push solo dell'utente (COPILOT 2.2).
- **Una correzione arriva sul PC:** Claude su `main` → Aggiornare (COPILOT 2.1) → prova → Salvare.
- **Blocchi:** un blocco che può fare danni scrive `FERMO`; niente `Read-Host`; i valori veri si
  leggono dai file del PC (`data/pc.env`, `data/bucket.txt`). `test_copilot_blocks.py` li controlla.
- **`COPILOT.md` corto:** solo i passi da fare; le parti fatte si tolgono. **Come cercare nei
  manuali** Claude lo scrive in chat, molto semplice, con un riassunto v1 contro v2 riga per riga.

## 3. Il PC aziendale e Copilot

- Windows 11, VS Code, **PowerShell 7**, `uv`, Python 3.14. AWS con SSO, `eu-south-1`; proxy
  Zscaler (riga in COPILOT 0).
- Incollando un blocco le righe partono una alla volta: `} else {` sulla stessa riga della `}`.
- L'antivirus a volte dà `PermissionError [WinError 5]`: il codice riprova.
- **Copilot** in **Ask** (se nelle foto è su Agent, ricordarlo); non legge `data/`. Eccezione
  (decisa dall'utente il 7-12): su **Agent** nella cartella `ingestion_v2`, aperta da sola, per
  la code review e le correzioni (COPILOT 7), senza «Allow all»; poi di nuovo su Ask.
- **Cartelle (8-12, foto dell'utente):** VS Code aperto su `ProgettoDocumenti` (Desktop), il
  terminale parte da lì. La v2 (`app_cycle_validation_v2`, accanto alla v1 e a `buildspec.yml`) e
  l'ingestion (`ingestion_v2`, accanto a `indexing`) sono in due repository diversi: i due blocchi
  di COPILOT 0.1 entrano nella cartella giusta senza scriverne il nome. Nei blocchi niente
  `elseif`/`else` a capo dopo una `}` chiusa: incollando, la riga partirebbe da sola.
- Stampe civili in `ProgettoDocumenti`, stampe EJ200 in `C:\stampe-ej200`, fotografie della
  conoscenza in `eval/casi/aziendali/conoscenza/foto-*`.
- **Cercare nella conoscenza:** **Ctrl+Shift+F** nella cartella `documents/` (Ctrl+F cerca solo
  nel file aperto), codici con i trattini; `tasks.json` dice file e righe di ogni task; le schede
  sono in `process_sheets.json` (cercare solo il numero: `PG-128` può essere `PG 128`); una
  scheda non contiene task.

## 4. I servizi

- **Bedrock** `eu-south-1`, Haiku con il profilo `eu.`. In QA fino a 72 richieste insieme: con
  `ERRORE_TECNICO` per troppe richieste si abbassa `API_MAX_WORKERS`.
- **S3**, sotto `Manufacturing AI/`: `raw/` gli originali (**mai toccarli**);
  `ingestion-v2-test-qa-output/knowledge/civil/` ed `.../ej200/` la conoscenza della v2;
  `retrieval_output/` quella della v1.
- **Redshift** (macchine attive): in servizio come la v1 (`MACHINES_SOURCE=diretta`). Dal PC
  host, porta e database di DBeaver (`data/pc.env`), 3269 macchine in `data/macchine_attive.json`
  (comando `macchine`; il blocco era COPILOT 2.3, in git). **MG108 (4-12):** la v1 legge una targa alla volta da una tabella scritta
  fissa nella query (risposta di Copilot); il programma prendeva un nome sbagliato (una riga
  `from ... import`). Corretto: il 4-12 `macchine` e `qa` dicono «uguale» (3269 macchine). Se Redshift dà errore la v1
  salta il controllo in silenzio (e la cache lo ricorda).
- **Ingestion** da SageMaker: il tipo del documento lo decide la cartella (RDR, RN, EF = RI); con
  oltre il 10% di documenti in meno la pubblicazione si ferma.

## 5. Il frontend e la v1

- **Frontend** nel repository di un collega; in locale porta 3000, la v2 sulla 8003 (voce «CV
  v2»). Percorso: civile o EJ200 → «è un DR?» → serial e condition → PDF. **Confirm resta spento
  con i campi vuoti:** si scrive `-` (MG132).
- **Accesso e rotte (dal collega, 7-12):** i 3 middleware della libreria (`chatbot_ai_sdk`
  0.4.0rc2 `[auth]`); un solo router sotto `/cycle_validation` e `/cycle_validation/ej200`
  (`POST /validation`, sessioni, feedback); sotto `/ej200` solo chi ha `cv_ej200`. **9-12:** il
  frontend sul PC (fermo da 5 settimane su `develop`, nessun ramo più nuovo sul server) usa le
  rotte vecchie e con quelle del collega non funzionava (Copilot: 10 incompatibilità, `flow/start`,
  `conversation`, `upload` con `is_dr`, sessioni EJ200 senza `username`). **Decisione
  dell'utente (9-12): tornare alle rotte che funzionano.** `app_backend.py` ha di nuovo le rotte
  di `d95a919^` (errori `{"ok": false, "error"}`, `state: failed` sul caricamento civile), con
  accesso, log e metriche del collega; il suo `POST /validation` resta in più.
- **Libreria finta per i test qui:** `sdk_finto/` (stessi nomi della vera), il `.whl` si fa con
  `uv build sdk_finto --wheel -o vendor` (`vendor/` è in `.git/info/exclude`). Il `uv.lock` del
  repository ha l'impronta della finta: Aggiornare non lo copia (7-12). `app_backend.py` sì
  (di nuovo dal 9-12).
- **Bollini:** `N/A` grigio, `error…` rosso, `warning…` giallo, `no error…` verde, il resto
  «Info». «Completed with Errors» con un ERRATO o con il riquadro «Pipeline issues»,
  altrimenti «Validation Passed».
- **Riquadro «Pipeline issues»** (Copilot, 4-12): un testo com'è; di un oggetto solo `message`;
  al massimo 3 righe, poi «+N more — see raw JSON». La v2 manda solo testi (MG139).
- **Chat:** il frontend legge `sessions` (elenco) e `session` (una chat), tiene `useCase` `cv` e
  `cv_ej200` e toglie quelle di più di 30 giorni (MG111, MG119).
- **Tempi massimi:** frontend 660 s, Gunicorn 600 s; la v2 si ferma a 480 s.
- **La v1 non è un riferimento:** errori falsi, giudizi diversi per casi uguali, solo inglese.
- **Pubblicazione:** `buildspec.yml` nella radice del repository aziendale; develop = QA, main =
  produzione; configurazione dal secret di ambiente (`CV_ENV_SECRET`). `qa` sposta il buildspec
  sulla v2, `qa --torna-alla-v1` lo rimette. `data/settings.yaml` vale in locale e in QA.

## 6. EJ200

- Documenti e output restano su AWS EU; nessuna copia della conoscenza sul PC; Copilot non legge
  EJ200. Sul PC solo `prova-ej200` e il frontend in locale (MG88). A Claude solo foto.
- Le stampe delle prove sono cicli finti con errori messi apposta (codici veri mai scritti):
  fbd143b3 (13 operazioni), 6e57f7ae (10), la terza da 26 operazioni (3 fonti assenti, MG91).
- Descrizioni solo in italiano maiuscolo, fonti RDR/RN/EF, schede `PG …`. Si misura con le
  copie cieche e MG93. I codici SP.ORIG. non sono nelle RDR (MG89).

## 7. Regole sui dati

- **Mai guardare:** `runs/mutazioni/errori.yaml`, `data/errori-nascosti.yaml`, `data/nascosti/`,
  i `report.md`, i `prestazioni.md` interi, i `transcripts`, `runs/manuali-da-ingestionare.txt`,
  `data/pc.env`.
- **Nelle foto** bucket, matricola, nomi, account, secret, host, percorsi aziendali: mai ripeterli.
- **Nel diff** niente numeri di 6 o più cifre. Un file nuovo in `docs/` del repository
  personale va messo in git con `git add -f` (`.gitignore` lascia passare solo
  `DOCUMENTAZIONE.md`).
- **Repository aziendale** (deciso 7-12): di `docs/` solo `DOCUMENTAZIONE.md`. COPILOT,
  MEMORIA, MIGLIORIE, i due confronti e la guida restano sul PC ma fuori da git (Salvare li
  toglie con `git rm --cached`). Dal 10-12 si lavora direttamente su `develop` (prima: ramo
  feature e merge squash).
- **`GUIDA_STUDIO.pdf`** si rifà solo alla fine o quando l'utente la chiede.

## 8. Problemi già visti

| Cosa si vede | Cosa fare |
|---|---|
| `Token has expired`, `costo 0.00 $`, «il modello non ha risposto», `prova non valida` | `aws sso login`, riavviare «CV v2», rifare |
| `FERMO: ... non nella cartella`, `Failed to spawn: pytest` | `cd` nella cartella, rilanciare |
| Dal frontend POST 403 `Origine non ammessa.` | `FRONTEND_URL` = `http://localhost:3000` in «CV v2» |
| Avvio: `ResourceNotFoundException` sul secret | `CV_ENV_SECRET` come `load_secrets` della v1 |
| `ensure-opensearch-tunnels.ps1 … non esiste` | voce «CV v2» senza il task «Centralizer prerequisites» |
| `libreria pronta: False` | `chatbot_ai_sdk` 0.4.0rc2 `[auth]` |
| `127.0.0.1:8003` risponde 401 | giusto: si prova da `localhost:3000` |
| Targhe N/A `CONTROLLO_SPENTO` | `MACHINES_SOURCE=file` e `MACHINES_FILE` (comando `macchine`) |
| `42P01` da `macchine` | la tabella della query di DBeaver in `data/pc.env`; `qa` e `macchine` devono dire «uguale a quella della v1» (MG108; così dal 4-12) |
| Upload EJ200 `501` | `EJ200_VALIDATION_ENABLED` non `false` (nel secret non c'è: EJ200 sempre acceso) |
| Frontend `Not Found`; nel log 404 su `flow/start` e `conversation`, 405 o 422 su `ej200/sessions` | il frontend usa le rotte vecchie, tolte dal collega il 7-12 sera: dal 9-12 sono di nuovo in `app_backend.py` (Aggiornare lo copia) |
| `qa`: `No such file ... app_cycle_validation\Dockerfile` | codice vecchio: la v1 l'ha tolta l'utente per pulizia (9-12, `3d33f42`); dal 9-12 `qa` fa senza (Aggiornare) |
| Avvio: `MACHINES_SOURCE=file ma c'è anche REDSHIFT_DATABASE`; frontend `Not Found` | il secret ha `REDSHIFT_DATABASE`: in «CV v2» `"REDSHIFT_DATABASE": ""`, oppure `diretta` con host di DBeaver (DOCUMENTAZIONE 13.7) |
| Tanti `FONTE_ASSENTE` | manuali non ingestionati: grande ingestion |
| Stessa descrizione a volte ERRATO, a volte OK; «il manuale non basta» che va e viene | il modello non risponde sempre uguale: rifare 3 volte prima di correggere (MG130) |
| Test con `WinError 1314` | nei test solo copie, niente collegamenti |
| Un blocco va avanti senza il file | il comando dentro `if (…) { … }` sulla stessa riga |
| Un test legge il Dockerfile aziendale | i test saltano il Dockerfile scritto da `qa` |
| Copilot rifiuta un file o un comando | esclusione su `data/`: lo lancia l'utente |

## 9. Decisioni prese

**Regole del programma** (come funzionano: `DOCUMENTAZIONE.md` 6-7):

- DR: `Accept as is` e `Reject` = ERRATO e ciclo fermo (nel frontend Info azzurro senza «1
  error», più il riquadro in alto: MG137, deciso dall'utente il 4-12); serial e condition
  facoltativi (`-`), il serial dalla stampa. Nel campo S/N va il `serial_number` del pezzo
  (in `dr_recommendations.json`, la riga con il numero del DR in `reference`), non il numero
  del DR (sbagliato una volta il 7-12). Se la stampa non ha «S/N», il serial viene dal numero del
  DR citato (MG161, 10-12: capitano tutti e due i casi), solo se quel DR ha un solo serial. Un DR
  può coprire più pale (visto il 10-12: 6 recommendation, più serial): allora il serial lo scrive
  l'utente e il Warning dice quanti serial ha il DR (MG162).
  Con più serial e la condition data, vale il solo serial che ha quella condition, qualunque
  sia la recommendation (MG183, 11-12): mai «quello da riparare», se no il controllo passa sempre.
- Frontend più chiaro (deciso dall'utente il 10-12, il frontend non si tocca): MG163-MG167 (dove è
  stato trovato il dato, EJ200 codici e schede, manuale non caricato, riga DR, Warning ripetuti).
  Non fatta: le note nelle celle OK fuori da «Da guardare a mano» (la B).
- DR, condition (spiegato all'utente l'11-12: non sono Repair/Accept/Reject): i casi (difetti) numerati del DR; per ogni serial il DR dà a ognuna una
  recommendation (`Repair`, `Accept as is`, `Reject`). La condition sceglie solo quale vale; se
  due condition hanno la stessa `Repair`, il ciclo si controlla uguale (visto il 4-12: 1 e 3).
- Processo speciale senza scheda: avviso «Scheda mancante», mai ERRATO.
- «Almeno 4» contro «più di 4» non è un errore.
- Per i criteri d'ispezione vale il manuale del motore, non le definizioni generali dell'SPM.
- Un guasto o un dato che manca dà WARNING, mai ERRATO.

**Scelte sul progetto:**

- Si lavora su `main`; un codice vero in un vecchio commit resta (niente riscrittura della storia).
- Niente OpenSearch: conoscenza dalla grande ingestion; la v2 legge S3 e non scrive.
- Le migliorie si scelgono dagli errori mai visti (copie cieche); prova senza modello e `eval
  rigioca`; campagna solo se cambiano modello o prompt. Esperimenti civili chiusi.
- Struttura come gli altri servizi aziendali: `app_backend.py` e `requirements.txt` accanto al
  Dockerfile, `api_utils/` con i soli file comuni, il resto in `api/`; dipendenze `==` senza
  hash (deciso col responsabile, 7-12), un solo `pip install` per requirements e libreria.
- **Variabili nel secret (9-12, fatto prima da Copilot sul PC):** nel Dockerfile solo
  `CV_ENV_SECRET`; macchine, puntatori, `CV_BEDROCK_MODEL_ID`, `CV_BEDROCK_REGION`,
  `CV_TRANSCRIBE_MODEL_ID` nel secret di ambiente della v1 (`qa` le scrive in
  `data/cv-env-secret.json`); niente più `settings.azienda.yaml`. Le chiavi del modello hanno
  `CV_` perché nel secret la v1 usa già `BEDROCK_MODEL_ID` (embedding) e `MODEL_ID`. Secret QA
  aggiornato dall'utente il 9-12. In locale l'utente ha scelto Redshift (9-12).
- **Niente v1 nel repository aziendale** (tolta dall'utente per pulizia il 9-12, `3d33f42` sul
  ramo della v2): `qa` legge il Dockerfile della v2 già scritto; per tornare alla v1 in QA si
  annulla il commit della v2 su `develop` (COPILOT 6.4). **EJ200 sempre acceso**
  (deciso dall'utente): niente `EJ200_VALIDATION_ENABLED`, `--conoscenza-ej200` obbligatorio.
- Worker `uvicorn-worker`; se in QA dà problemi si torna a `uvicorn.workers.UvicornWorker` (CMD in
  `deploy.py` e Dockerfile, extra `server`, `uv lock`, `requirements.txt`).

## 10. Da correggere nell'indice (con MG73)

- I titoli dei task come `72-00-01 REPAIR 001` non sono registrati (la v2 li trova nel testo).
- Targa `90`: funzione con lettere rovinate in tre righe; se non c'è tempo `uncertainty.json`
  con `{"format": 1, "machine_tags": {"90": ["da_record_parziale"]}}`.
- Voci RDR «OTHER» e nomi dei manuali (`aliases.json`).
- Un task SPM (capitolo 70) citato dentro un manuale del motore diventa un task di quel
  documento e ne copre quasi tutto (visto il 7-12 nel file d'ispezione delle pale stadio 6:
  righe 75-1752). La v2 cerca il capitolo 70 prima nell'SPM, ma l'indice va corretto.
- Pale stadio 6 (sezione 31): nella conoscenza c'è l'ispezione e il REPAIR 004, manca il
  REPAIR 001 (7-12).
- Nei 14 cicli la 020 «presa in carico» ha sempre la targa della presa in carico; l'FPI locale
  …230-002 va sempre con la scheda locale, l'FPI del pezzo intero …230-001 con l'altra. L'SPM
  della raccordatura cita quattro volte l'attacco …110-033 e l'FPI locale …230-002, e dice 0,05 mm
  in più a mano dopo la raccordatura a macchina «of a titanium part» (visto il 7-12). Lo stadio 5
  GENX-2B non è tra i 14 cicli. Le schede FPI GENX (livello 3) si distinguono solo dal campo
  `treatment` in `process_sheets.json`: «LOCAL REMOVER» o no.
  Nei 14 cicli la scheda dell'attacco con …110-033 non ha mai la lettera della classe dopo lo
  SP.ORIG.; l'FPI ha sempre «D».
- Targhe (7-12): la targa del controllo visivo usata anche per la 020 ha tra le funzioni «presa
  in carico»; ci sono anche due targhe solo di presa in carico (interna ed esterna).
- Ispezione pale stadio 7 (…200-801): prima del bollettino di servizio il limite delle
  intaccature è 0,003 inch «after the removal of high metal»; dopo il bollettino 0,005 inch
  «accepted through FPI after the removal of high metal». Il ciclo A3 (4e64d49a) non ha l'FPI:
  se sia un errore lo sa solo chi conosce il ciclo (dove si fa l'FPI). Nell'indice il task finisce
  alla riga 161, a metà frase, e dalla 162 alla fine del file c'è un falso task …350-002 (MG155,
  visto il 7-12). In tutto l'indice i task falsi sono 5 su 28 (anche nei manuali motore stadio 6
  1B e 2B e in due file di riparazione): corretti nell'ingestion, da ricontrollare alla prossima (COPILOT 7.6).
- Gamma TiAl (7-12): l'SPM dell'attacco tratta le leghe di alluminuro di titanio a parte («all
  titanium alloys except titanium aluminide»). Quindi il passo di 0,05 mm «of a titanium part»
  non vale per forza per il gamma TiAl: la nota «da guardare» della v2 è giusta; il ciclo che lo
  chiede lo stesso non sbaglia (fa di più).
- Pale stadio 7 (sezione 32): nella conoscenza c'è anche il file dell'ispezione (…200-801,
  figura 801 con i limiti 4/2/2), visto aperto il 7-12. L'SPM della raccordatura (…350-002) cita
  l'attacco …110-033 e l'FPI spot …230-002: gli Error della v1 «il codice non esiste» su questi
  due sono falsi.
- Negli elenchi «Referenced Procedures» le righe `72-56-31 Repair 002` sembrano titoli: la v2
  le prende per il task (MG147). Il codice completo sta nel testo: «TASK …-300-802 (…, REPAIR 002)».

## 11. Le stampe viste

- MOS e DR: testata a ogni pagina, tabella ad asterischi, manuale nel piè di pagina; banner
  `*** C O N T I N U A ***`; una stampa DR scrive «D.R. CASE #…» e «APPLY ON S/N …», mai la
  condition; righe modificate a mano in fondo al PDF.
- **Ciclo combinato** (MG120): testata di un altro programma, `MODELLO`, `RIPARAZIONI : A2A4`,
  numero nuovo e sotto quello d'origine (`010/A4`), righe di `=`, una NOTE per riparazione.
- Manuale del motore, pale LPT: il terzo gruppo del task dice lo stadio (31 = stadio 6, 32 =
  stadio 7). «NO AREA X, Y» e «AREA X, Y» sono due casi diversi, non una contraddizione.
- **Rimandi «op.10»:** quando la NOTE è la 010 e l'identificazione la 020 (cicli kaizen e A4),
  «difetti identificati in OP.10» è sbagliato: la v2 dà Warning (MG124), la v1 no. Error solo se
  l'utente conferma.
- **M1, task di raccordatura (sezione 31):** attacco con i due task SPM …110-033 e …110-034,
  classe I; FPI spot …230-002 (o …230-001), classe D, limiti figura 905; ispezione finale «FPI non
  necessario»; L e W almeno 10 volte la profondità A (figura 903); notch R vietato.
- **SPM, rimozione del metallo in rilievo (…350-029):** pietra abrasiva fine, emery cloth o
  crocus cloth; la grana sta nei materiali (…350-026): «only use 120 grit or finer», quindi la
  grana 500 va bene. Le parti rotanti come dischi e blisk usano …350-038 (con FPI e pallinatura),
  le pale no. Dopo la rimozione si guarda nel manuale motore se serve l'FPI (visto il 7-12).
- **Cicli del 4-12 dal frontend** (dettagli in `V1_CONTRO_V2.md` sezione 4): la v1 ha dato 3
  Error falsi (A1 040, A3 stadio 6 025, combinata 030); la v2 ha trovato rimandi sbagliati e
  differenze tra le lingue che la v1 non vede; nessuna delle due vede frasi che mancano in una
  lingua (A4 140 «FPI not required», A3 stadio 6 050 solo italiano).
- CLEANING 001 della sezione: forse nel manuale c'è solo il titolo (da vedere con la grande
  ingestion).
- SPM: se il ciclo cita l'introduzione e i limiti stanno nella procedura, al modello vanno i
  task vicini (MG115-MG118). `leggi --testi` dice quante righe riceve il modello.
- Le 14 stampe note: `CONFRONTO_V1_14_CICLI.md`; errori noti per impronta: `eval/errori-noti.yaml`.
