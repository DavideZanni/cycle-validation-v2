# Cycle Validation v2

Validazione dei cicli di riparazione (MOS, DR, EJ200) contro manuali e dati strutturati.
Una pipeline, tre profili: `ingest → extract → integrity → check → consolidate → report`.

Il codice trova il dove (documento e righe), l'agente confronta, il codice verifica la citazione
e assegna l'esito. Tutto ciò che è esterno (S3, Redshift, Bedrock) sta
dietro una porta con un'implementazione di prova: la suite gira offline.

```bash
uv build sdk_finto --wheel -o vendor   # solo fuori dal PC aziendale: lì in vendor/ c'è la libreria vera
uv sync --all-groups --extra aws
uv run pytest -q                   # suite completa, offline
uv run ruff check .
uv run ruff format --check .
uv run mypy                        # src e app_backend.py
uv run cycle-validation kb-check examples/sintetico/knowledge
uv run cycle-validation run examples/sintetico/ciclo.pdf --cycle-json examples/sintetico/ciclo.json \
    --knowledge examples/sintetico/knowledge --machines examples/sintetico/macchine_attive.json
```

`run` senza `--cycle-json` legge il ciclo con il parser o con il modello (serve Bedrock).

Il servizio, come la v1: `app_backend.py` (le rotte; `uv run uvicorn app_backend:app`) e
`requirements.txt` (le dipendenze del Docker, versioni `==`, fatto da `uv.lock`) accanto
al Dockerfile. Il codice è in `src/cycle_validation/`: ogni cartella dice nel suo
`__init__.py` che cosa contiene, file per file.

Documenti (in `docs/`, scritti in modo semplice):

- `docs/DOCUMENTAZIONE.md`: com'è fatto e come funziona tutto il progetto, nei dettagli
  (pipeline, controlli, esiti, conoscenza, servizio, comandi, prove, pubblicazione);
- `docs/COPILOT.md`: il file per lavorare sul PC aziendale: cosa fare adesso, i comandi da
  lanciare, le domande per Copilot e per chi conosce i cicli;
- `docs/MEMORIA.md`: in un solo file i fatti da sapere, le migliorie da fare, la v1 contro la
  v2 e le validazioni in QA (la storia è nella cronologia di git);
- `docs/FUNZIONALITA_FUTURE.md`: che cosa chiede il cliente, che cosa è fatto e che cosa manca;
- `docs/REGOLE_CARTELLINI_OPERATIVI.md`: la lista corta delle regole dei cartellini (DT).

Nella cartella sopra, `MIGLIORIE_CODICE.md`: che cosa conviene migliorare nel codice dei due progetti, in ordine.

In `tests/fixtures/CONFRONTO_V1_14_CICLI.md` la v1 sui 14 cicli noti e il testo delle stampe
(un dato per i test, non si modifica).

