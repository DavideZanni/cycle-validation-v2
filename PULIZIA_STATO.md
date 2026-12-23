# Stato della pulizia (file temporaneo, si toglie alla fine)

- **Partenza:** tag locale `pre-pulizia-2026-12-23` = commit `dc12574`, uguale a `origin/dt` di quel giorno (il push dei tag è
  rifiutato dall'ambiente). `dt` contiene tutto `main` più il lavoro sui cartellini: quindi PR, niente unione a `main`.
- **Prima:** 1880 test circa in 32,5 s (un processo solo), copertura 96%; ruff, format e mypy puliti.
- **Tempi prima (ms):** import servizio 561, `--help` 479, lettura PDF + parser 16, lavaggio completo 74, HTTP 4 × 40 documenti 5821.
- **Rete di sicurezza** (fuori dal repository): 14.494 registrazioni (esiti, payload, letture, messaggi) confrontate dopo ogni modulo.

| Modulo | Righe | Stato |
|---|--:|---|
| tests | 27.000 | in analisi |
| domain, text, config, errors | 1.500 | in analisi |
| ingest, extract, kb, services | 8.100 | in analisi |
| resolve, checks, verdict | 8.400 | in analisi |
| agent, report, pipeline, api, api_utils, app_backend | 7.000 | in analisi |
| evaluation, cli | 8.900 | in analisi |

## Decisioni
- I comandi `eval …` restano tutti: sono funzioni usate dall'utente.

## Dubbi

## Prossimo passo
Leggere le analisi, poi i test.
