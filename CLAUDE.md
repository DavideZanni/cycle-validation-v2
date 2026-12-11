# Istruzioni per Claude

Prima di lavorare con l'utente sulle prove aziendali leggi `docs/MEMORIA.md`: i fatti da sapere
(dove siamo, PC aziendale, Copilot, servizi, frontend, EJ200, problemi già visti, decisioni
prese). Prima di analizzare un problema guarda lì se è già risolto; quando impari qualcosa di
nuovo che serve ancora, aggiungilo lì in poche righe. La storia giorno per giorno non si scrive
più: sta nella cronologia di git (il diario completo fino al 30-11 è nelle versioni vecchie di
`MEMORIA.md`). Le regole che non si discutono:

- Si lavora su `main` del repository personale: niente branch.
- Claude non ha accesso al PC aziendale: l'utente lancia nel terminale di VS Code (PowerShell 7)
  i blocchi di `docs/COPILOT.md` e manda le foto. Copilot non modifica il codice e non può
  leggere `data/` (content exclusion dell'organizzazione: non si aggira).
- `docs/COPILOT.md`: blocchi PowerShell pronti da copiare, poi *Deve uscire* e *Manda a
  Claude*. Ogni volta si riordina e i passi fatti si segnano con ✅ (deciso dall'utente il
  7-12); una parte si toglie quando è tutta fatta. Niente più `$env:UV_PYTHON` (MG69, 1-12).
- Il repository è pubblico: mai nome del bucket, account, host, matricola, codici di manuali,
  numeri DR, serial o part number veri. Unica eccezione: `docs/CONFRONTO_V1_14_CICLI.md`
  (la v1 sui 14 cicli noti e il testo originale delle stampe, con i codici veri), che il
  responsabile dell'utente ha permesso di tenere nel repository pubblico (27-11): Claude lo
  usa, ma in quello che scrive lui restano impronte e numeri di operazione. Valori inventati negli esempi; i comandi leggono i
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
- Si scrive in italiano, in modo molto semplice. In `docs/` restano quattro file:
  `DOCUMENTAZIONE.md` (com'è fatto e come funziona oggi tutto il progetto, anche installare,
  configurare e avviare il servizio; niente date né storia), `COPILOT.md` (lavoro sul PC e
  domande aperte), `MEMORIA.md` (i fatti da sapere, corta), `MIGLIORIE.md` (una riga per
  miglioria: da fare in ordine, fatte, scartate). Documenti corti, precisi e diretti (deciso
  dall'utente il 30-11). Niente file
  nuovi in `docs/` senza motivo: si aggiunge a uno di questi. In più c'è
  `CONFRONTO_V1_14_CICLI.md`, messo dall'utente: è un dato, non si modifica. E
  `V1_CONTRO_V2.md` (chiesto dall'utente il 27-11): v1 contro v2 aspetto per aspetto ed errore
  per errore, solo impronte e numeri di operazione; Claude lo aggiorna dopo ogni campagna.
  E `FUNZIONALITA_FUTURE.md` (chiesto dall'utente il 9-12): le funzionalità future (documenti DT
  delle operazioni, cicli creati da un RDR), con strade, fasi e domande per il cliente.
  E `VALIDAZIONI_QA.md` (chiesto dall'utente l'11-12): il registro dei cicli provati in QA
  (esito v2 e v1, cosa rivedere, casi particolari) e i documenti che mancano; Claude aggiunge
  un ciclo a ogni giro di foto.
  E `GUIDA_STUDIO.pdf` (chiesto dall'utente il 28-11): la guida allo studio in PDF, fatta
  dall'artifact «Guida di studio Cycle Validation». È l'unico file che l'utente usa per
  studiare: deve ripetere tutta `DOCUMENTAZIONE.md`. Dal 30-11 sera (deciso dall'utente) la
  guida (artifact e PDF) si rifà **solo alla fine o quando l'utente la chiede**; nel frattempo
  si aggiornano solo i file `.md`.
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
  *Deve uscire* e *Mandami*. Lo stato del lavoro e il piano verso la presentazione sono in
  `docs/MEMORIA.md`, sezione 1.
