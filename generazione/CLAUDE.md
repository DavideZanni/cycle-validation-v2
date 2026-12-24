# Istruzioni per la generazione

Valgono anche le regole comuni di `../CLAUDE.md`. Prima di lavorare qui leggi `docs/DOCUMENTAZIONE.md`.

- La generazione può usare `cycle_validation`; la validazione non usa mai `cycle_generation`
  (lo controlla `tests/test_separation.py`). Se serve cambiare la validazione, girano i test di tutti e due.
- Quello che la RDR non dice non si inventa: resta «da completare».
- Le RDR vere non si provano finché l'utente non risponde alla domanda G1 della documentazione. Esempi e test: solo
  codici inventati.
- Le operazioni si cambiano in `config/operazioni.yaml`, le frasi tradotte in `config/frasi.yaml`. Quando cambia
  come funziona, si aggiorna `docs/DOCUMENTAZIONE.md` nello stesso commit. In `docs/` solo quel file.
- Prima di ogni commit, da questa cartella: `uv run pytest -q`, `uv run ruff check .`,
  `uv run ruff format --check .`, `uv run mypy`.
