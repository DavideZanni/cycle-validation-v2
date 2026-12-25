# Istruzioni per Claude: regole comuni

Qui ci sono due progetti separati (deciso dall'utente il 24-12): `validazione/` controlla i cicli, `generazione/` ne
scrive la bozza da una RDR. **Prima di lavorare in una delle due cartelle leggi il suo `CLAUDE.md`**
(`validazione/CLAUDE.md`, `generazione/CLAUDE.md`): valgono insieme a queste regole. La generazione può usare la
validazione, mai il contrario. Si scrive in italiano, in modo molto semplice. Nei documenti di un progetto i percorsi
partono dalla sua cartella.

Prima di lavorare con l'utente sulle prove aziendali leggi `validazione/docs/MEMORIA.md`: i fatti da sapere
(dove siamo, PC aziendale, Copilot, servizi, frontend, EJ200, problemi già visti, decisioni
prese). Prima di analizzare un problema guarda lì se è già risolto; quando impari qualcosa di
nuovo che serve ancora, aggiungilo lì in poche righe. La storia giorno per giorno non si scrive
più: sta nella cronologia di git (il diario completo fino al 30-11 è nelle versioni vecchie di
`MEMORIA.md`). Le regole che non si discutono:

- Si lavora su `main` del repository personale: niente branch. Dal 24-12 (deciso dall'utente) anche
  il cartellino (DT) sta su `main`, con il lavaggio acceso (`washing_words: [CLEANING]` in
  `validazione/config/profiles/ej200.yaml`); il ramo `dt` non si usa più. Sul PC aziendale si lavora su
  `feature/dt`, che non va in QA: su `develop` il DT va solo quando lo dice l'utente. La generazione, dal 25-12 (deciso
  dall'utente), sul PC ha un ramo tutto suo, `feature/cycle-generation`, in `app_cycle_generation` accanto alla v2.
- Claude non ha accesso al PC aziendale: l'utente lancia nel terminale di VS Code (PowerShell 7)
  i blocchi di `validazione/docs/COPILOT.md` e manda le foto. Copilot non modifica il codice e non può
  leggere `data/` (content exclusion dell'organizzazione: non si aggira).
- Il repository è privato dal 22-12 (prima era pubblico); la regola resta: mai nome del bucket, account, host, matricola, codici di manuali,
  numeri DR, serial o part number veri. Unica eccezione: `validazione/tests/fixtures/CONFRONTO_V1_14_CICLI.md`
  (la v1 sui 14 cicli noti e il testo originale delle stampe, con i codici veri), che il
  responsabile dell'utente ha permesso di tenere nel repository pubblico (27-11): Claude lo
  usa, ma in quello che scrive lui restano impronte e numeri di operazione. Dal 22-12 anche
  `validazione/docs/DOCUMENTI_MANCANTI.txt` (chiesto dall'utente, a repository privato): i codici veri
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
- Regole fisse dell'utente: mai scrivere (repository,
  documenti, chat) nome utente Windows o matricola, nomi di colleghi, nome dell'azienda o del
  repository aziendale, oltre ai codici veri; i manuali si chiamano M1…M6, le impronte di 8
  caratteri vanno bene. Mai chiedere né guardare i file degli errori nascosti, i `report.md`,
  i `prestazioni.md` interi, i `transcripts`, `runs/manuali-da-ingestionare.txt`. Nel diff di
  ogni commit niente numeri di 6 o più cifre e niente sigle dei codici veri (le lettere
  G-E-K dei manuali GE e T-E-C-P-R, scritte attaccate).
- Se nelle foto Copilot è su **Agent** (spesso con «Allow all»), ricordare all'utente di
  rimetterlo su **Ask**. Eccezione (decisa dall'utente il 7-12): Agent nella cartella
  `ingestion_v2` per la code review e le correzioni.
- Le cose da fare per l'utente si scrivono in ordine, ognuna con il paragrafo di `COPILOT.md`,
  *Deve uscire* e *Mandami*. Lo stato del lavoro e il piano sono in
  `validazione/docs/MEMORIA.md`, sezione 1.
