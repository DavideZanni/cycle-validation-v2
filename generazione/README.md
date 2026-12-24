# Generazione di un ciclo da una RDR

Legge il PDF di una RDR e scrive un Excel con la bozza del ciclo EJ200, da completare a mano. Solo codice: nessun
modello, niente AWS, 0 $. È un progetto a parte, accanto a `../validazione`: ne usa la lettura dei PDF e i controlli.

```bash
uv sync
uv run cycle-generation bozza <rdr.pdf>        # scrive runs/bozza-<impronta>.xlsx
uv run pytest
uv run ruff check . && uv run ruff format --check . && uv run mypy
```

- Come funziona e che cosa manca: `docs/DOCUMENTAZIONE.md`.
- Le operazioni e i loro testi si cambiano in `config/operazioni.yaml`, senza toccare il codice.
