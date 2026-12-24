# Generazione di un ciclo da una RDR

Legge il PDF di una RDR e scrive un Excel con il ciclo EJ200, passo per passo, da completare a mano. Solo codice: nessun
modello, niente AWS, 0 $. È un progetto a parte, accanto a `../validazione`: ne usa la lettura dei PDF e i controlli.

```bash
uv sync
uv run cycle-generation bozza <rdr.pdf>        # scrive runs/bozza-<impronta>.xlsx
# se ci sono: data module, RN o RI citati, e la tabella di correlazione di FPI e attacco acido
uv run cycle-generation bozza <rdr.pdf> --documento <dm.pdf> --tabella <tabella.xlsx>
uv run pytest
uv run ruff check . && uv run ruff format --check . && uv run mypy
```

- Come funziona e che cosa manca: `docs/DOCUMENTAZIONE.md`.
- Senza toccare il codice si cambiano le operazioni (`config/operazioni.yaml`) e le frasi tradotte (`config/frasi.yaml`).
