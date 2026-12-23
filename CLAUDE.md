# Istruzioni per Claude

Prima di lavorare con l'utente sulle prove aziendali leggi `docs/MEMORIA.md`: i fatti da sapere
(dove siamo, PC aziendale, Copilot, servizi, frontend, EJ200, problemi già visti, decisioni
prese). Prima di analizzare un problema guarda lì se è già risolto; quando impari qualcosa di
nuovo che serve ancora, aggiungilo lì in poche righe. La storia giorno per giorno non si scrive
più: sta nella cronologia di git (il diario completo fino al 30-11 è nelle versioni vecchie di
`MEMORIA.md`). Le regole che non si discutono:

- Si lavora su `main` del repository personale: niente branch. Unica eccezione (decisa
  dall'utente il 16-12): il ramo `dt` per il cartellino (DT), dove il lavaggio è acceso
  (`washing_words: [CLEANING]` in `config/profiles/ej200.yaml`; su `main` è `[]`). Le cose
  nuove del DT si scrivono su `dt`; tutto il resto, documenti compresi, su `main`, che dopo ogni
  commit si unisce in `dt` (`git merge main`, stessi controlli, push di tutti e due).
- Claude non ha accesso al PC aziendale: l'utente lancia nel terminale di VS Code (PowerShell 7)
  i blocchi di `docs/COPILOT.md` e manda le foto. Copilot non modifica il codice e non può
  leggere `data/` (content exclusion dell'organizzazione: non si aggira).
- `docs/COPILOT.md`: blocchi PowerShell pronti da copiare, poi *Deve uscire* e *Manda a
  Claude*. Ogni volta si riordina e i passi fatti si segnano con ✅ (deciso dall'utente il
  7-12); una parte si toglie quando è tutta fatta. Il messaggio del commit in 2.2 Blocco 1 Claude lo
  riscrive a ogni consegna: poche parole su che cosa cambia («DT: controllo data module»), mai
  «aggiornamento» generico né il repository personale (deciso dall'utente il 23-12). Niente più `$env:UV_PYTHON` (MG69, 1-12). Ogni comando per il PC sta in `COPILOT.md`
  (deciso dall'utente il 21-12): in chat solo il rimando al passo, mai blocchi che lì non ci sono.
- Il repository è privato dal 22-12 (prima era pubblico); la regola resta: mai nome del bucket, account, host, matricola, codici di manuali,
  numeri DR, serial o part number veri. Unica eccezione: `tests/fixtures/CONFRONTO_V1_14_CICLI.md`
  (la v1 sui 14 cicli noti e il testo originale delle stampe, con i codici veri), che il
  responsabile dell'utente ha permesso di tenere nel repository pubblico (27-11): Claude lo
  usa, ma in quello che scrive lui restano impronte e numeri di operazione. Dal 22-12 anche
  `docs/DOCUMENTI_MANCANTI.txt` (chiesto dall'utente, a repository privato): i codici veri
  dei cicli e dei documenti da cercare; niente nomi di persone né azienda. In chat, dal 23-12
  (chiesto dall'utente, che cerca le stampe per numero), ogni ciclo EJ200 da provare si nomina sempre con
  il **numero della stampa**, preso dal paragrafo CICLI di quel file; negli altri documenti no, lì si rimanda al file. Valori inventati negli esempi; i comandi leggono i
  codici dai file sul PC. Nelle foto può comparire il nome del bucket: non ripeterlo.
- Documenti e output EJ200 restano su AWS EU: nessuna copia locale della conoscenza EJ200.
  Dal 27-11 l'utente ha l'autorizzazione a provare cicli EJ200 sul suo PC, solo con
  `prova-ej200` (testi dei manuali in una cartella temporanea cancellata alla fine; a
  schermo e nel riepilogo `runs/ej200/<data>/riepilogo.md`, dal 28-11 sera, solo esiti,
  controlli, motivi, conteggi e numeri di operazione). A Claude solo foto dello schermo; Copilot non legge EJ200.
  Dal 1-12 (detto dall'utente) anche dal frontend in locale, per mostrare gli esempi che gli
  hanno dato: con MG88 (testi su disco solo durante la validazione, niente transcript).
  Dal 28-11 (detto dall'utente): le stampe EJ200 delle prove sono cicli finti, fatti apposta
  con errori; l'utente è autorizzato a usarle come le stampe civili (fuori dalle cartelle
  git; errori noti per impronta e numero di operazione; metriche). Codici veri mai scritti.
- Prima di ogni commit: `uv run pytest -q`, `uv run ruff check .`, `uv run ruff format --check .`,
  `uv run mypy` (controlla `src` e `app_backend.py`).
- Si scrive in italiano, in modo molto semplice. In `docs/` (deciso dall'utente l'11-12: solo
  l'indispensabile) restano: `DOCUMENTAZIONE.md` (com'è fatto e come funziona oggi tutto il
  progetto, anche installare, configurare e avviare il servizio; niente date né storia),
  `COPILOT.md` (lavoro sul PC: solo i passi da fare), `MEMORIA.md` (in un solo file i fatti da
  sapere, le migliorie da fare, la v1 contro la v2 e il registro delle validazioni in QA, con i
  documenti che mancano: Claude aggiunge un ciclo a ogni giro di foto),
  `FUNZIONALITA_FUTURE.md` (le migliorie chieste dal cliente, in ordine di priorità con le
  scadenze, e le domande aperte). Solo questi quattro (deciso dall'utente il 15-12), più
  `REGOLE_CARTELLINI_OPERATIVI.md` (chiesto dall'utente il 23-12: la lista corta delle regole del DT; si aggiorna
  quando cambia una regola del DT). Documenti
  corti, precisi e diretti. Niente file nuovi in `docs/`: si aggiunge a uno di questi.
  `tests/fixtures/CONFRONTO_V1_14_CICLI.md` (spostato dall'utente il 15-12, lo leggono
  `test_real_prints.py` ed `eval banco`) è un dato: non si modifica.
- `app_backend.py`: dal 7-12 era del collega e Claude non lo modificava. Il 9-12 l'utente ha
  deciso di tornare alle rotte che funzionano col frontend («Le rotte nuove non funzionano torna
  a quelle funzionanti»): Claude lo cura di nuovo e Aggiornare lo copia. Le rotte del frontend
  non si cambiano senza dirlo all'utente.
- Quando cambia come funziona il programma (regole, controlli, comandi, impostazioni, rotte),
  si aggiorna `docs/DOCUMENTAZIONE.md` nello stesso commit (la guida no: vedi sopra).
- Regole fisse dell'utente (dettagli in `docs/MEMORIA.md`, sezione 7): mai scrivere (repository,
  documenti, chat) nome utente Windows o matricola, nomi di colleghi, nome dell'azienda o del
  repository aziendale, oltre ai codici veri; i manuali si chiamano M1…M6, le impronte di 8
  caratteri vanno bene. Mai chiedere né guardare i file degli errori nascosti, i `report.md`,
  i `prestazioni.md` interi, i `transcripts`, `runs/manuali-da-ingestionare.txt`. Nel diff di
  ogni commit niente numeri di 6 o più cifre e niente sigle dei codici veri (le lettere
  G-E-K dei manuali GE e T-E-C-P-R, scritte attaccate).
- Se nelle foto Copilot è su **Agent** (spesso con «Allow all»), ricordare all'utente di
  rimetterlo su **Ask**. Eccezione (decisa dall'utente il 7-12): Agent nella cartella
  `ingestion_v2` per la code review e le correzioni (`COPILOT.md` sezione 7).
- Le cose da fare per l'utente si scrivono in ordine, ognuna con il paragrafo di `COPILOT.md`,
  *Deve uscire* e *Mandami*. Lo stato del lavoro e il piano sono in
  `docs/MEMORIA.md`, sezione 1.
