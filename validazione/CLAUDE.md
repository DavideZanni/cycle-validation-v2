# Istruzioni per la validazione

Valgono anche le regole comuni di `../CLAUDE.md`. Prima di tutto leggi `docs/MEMORIA.md`. I percorsi e i comandi partono da
questa cartella.

- `docs/COPILOT.md`: blocchi PowerShell pronti da copiare, poi *Deve uscire* e *Manda a
  Claude*. Ogni volta si riordina e i passi fatti si segnano con ✅ (deciso dall'utente il
  7-12); una parte si toglie quando è tutta fatta. Il messaggio del commit in 2.2 Blocco 1 Claude lo
  riscrive a ogni consegna: poche parole su che cosa cambia («DT: controllo data module»), mai
  «aggiornamento» generico né il repository personale (deciso dall'utente il 23-12). Niente più `$env:UV_PYTHON` (MG69, 1-12). Ogni comando per il PC sta in `COPILOT.md`
  (deciso dall'utente il 21-12): in chat solo il rimando al passo, mai blocchi che lì non ci sono.
- Prima di ogni commit: `uv run pytest -q`, `uv run ruff check .`, `uv run ruff format --check .`,
  `uv run mypy` (controlla `src` e `app_backend.py`).
- Si scrive in italiano, in modo molto semplice. In `docs/` (deciso dall'utente l'11-12: solo
  l'indispensabile) restano: `DOCUMENTAZIONE.md` (com'è fatto e come funziona oggi tutto il
  progetto, anche installare, configurare e avviare il servizio; niente date né storia),
  `COPILOT.md` (lavoro sul PC: solo i passi da fare), `MEMORIA.md` (in un solo file i fatti da
  sapere, le migliorie da fare, la v1 contro la v2 e il registro delle validazioni in QA, con i
  documenti che mancano: a ogni giro di foto Claude aggiorna la riga di quel ciclo, resta solo l'ultima prova),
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
- **Modello e prompt:** nessun cambio di modello, di `effort` o di un file in `prompts/` senza una prova `campagna` salvata prima e
  una dopo (errori trovati e falsi errori). La lancia l'utente sul PC: costa, quindi prima si chiede.
- Quando cambia come funziona il programma (regole, controlli, comandi, impostazioni, rotte),
  si aggiorna `docs/DOCUMENTAZIONE.md` nello stesso commit (la guida no: vedi sopra).
