# Cycle Validation v2

Validazione dei cicli di riparazione (MOS, DR, EJ200) contro manuali e dati strutturati.
Una pipeline, tre profili: `ingest → extract → integrity → check → consolidate → report`.

Il codice trova il dove (documento e righe), l'agente confronta, il codice verifica la citazione
e assegna l'esito. Tutto ciò che è esterno (S3, Redshift, Bedrock) sta
dietro una porta con un'implementazione di prova: la suite gira offline.

```bash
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
`requirements.txt` (le dipendenze del Docker, versioni `==` e hash, fatto da `uv.lock`) accanto
al Dockerfile. Il codice è in `src/cycle_validation/`: ogni cartella dice nel suo
`__init__.py` che cosa contiene, file per file.

Documenti (in `docs/`, scritti in modo semplice):

- `docs/DOCUMENTAZIONE.md`: com'è fatto e come funziona tutto il progetto, nei dettagli
  (pipeline, controlli, esiti, conoscenza, servizio, comandi, prove, pubblicazione);
- `docs/COPILOT.md`: il file per lavorare sul PC aziendale: cosa fare adesso, i comandi da
  lanciare, le domande per Copilot e per chi conosce i cicli;
- `docs/MEMORIA.md`: i fatti da sapere: dove siamo, PC, servizi, regole, problemi già visti,
  decisioni prese (la storia completa è nella cronologia di git);
- `docs/MIGLIORIE.md`: le migliorie: da fare (in ordine), fatte, scartate;
- `docs/V1_CONTRO_V2.md`: v1 contro v2, aspetto per aspetto, e i cancelli per QA, EJ200 e
  produzione;
- `docs/GUIDA_STUDIO.pdf`: la guida allo studio (si rifà alla fine o su richiesta);
- `docs/CONFRONTO_V1_14_CICLI.md`: la v1 sui 14 cicli noti (un dato, non si modifica).

