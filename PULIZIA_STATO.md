# Stato della pulizia (file temporaneo, si toglie alla fine)

- **Partenza:** `main` = `e92d14c` (25-12). Tag `pre-pulizia-2026-12-25` solo locale: il push dei tag è rifiutato dall'ambiente.
- **Push:** partono solo i controlli di `controlli.yml`, nessun deploy.
- **Prima:** validazione 1940 test passati e 1 saltato, 4 gruppi insieme in 10 s; generazione 43 in 3 s; ruff, format, mypy puliti.
- **Rete di sicurezza** (fuori dal repository): 15.453 registrazioni uguali in due giri; si confrontano dopo ogni modulo.

| Modulo | Stato |
|---|---|
| generazione | in corso |
| test della validazione | da fare |
| domain, text, ingest, extract, kb, resolve | da fare |
| checks, verdict, report | da fare |
| agent, api, api_utils, services, pipeline, app_backend | da fare |
| evaluation, cli | da fare |

## Decisioni
- Le due pulizie sono vicine (24 e 25-12): nella validazione si guarda che cosa è sfuggito e che cosa è nuovo.

## Dubbi
- Il repository risulta pubblico su GitHub, le regole dicono privato: lo cambia l'utente.
