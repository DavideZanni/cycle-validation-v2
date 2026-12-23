# Stato della pulizia (file temporaneo, si toglie alla fine)

- **Partenza:** tag locale `pre-pulizia-2026-12-23` = commit `dc12574`, uguale a `origin/dt` di quel giorno (il push dei tag è
  rifiutato dall'ambiente). `dt` contiene tutto `main` più il lavoro sui cartellini: quindi PR, niente unione a `main`.
- **Prima:** 1880 test circa in 32,5 s (un processo solo), copertura 96%; ruff, format e mypy puliti.
- **Tempi prima (ms):** import servizio 561, `--help` 479, lettura PDF + parser 16, lavaggio completo 74, HTTP 4 × 40 documenti 5821.
- **Rete di sicurezza** (fuori dal repository): 14.494 registrazioni (esiti, payload, letture, messaggi) confrontate dopo ogni modulo.

| Modulo | Stato |
|---|---|
| tests | fatto |
| domain, text, config, errors | fatto |
| ingest, extract, kb, services | fatto |
| resolve, checks, verdict | fatto |
| agent, report, pipeline, api, api_utils, app_backend | fatto |
| evaluation, cli | fatto |

## Decisioni
- I comandi `eval …` restano tutti: sono funzioni usate dall'utente.
- `sdk_finto/` resta: serve a rifare il pacchetto finto dell'SDK su una copia pulita.
- Non si uniscono le funzioni che si somigliano ma non sono uguali (mutazioni di blind e bench, `_value_below`, `_joined`,
  `parse_yes_no`, elenchi di PDF): cambierebbero i risultati.

## Da scrivere in MIGLIORIE (non si fanno qui)
Timeout di Bedrock nella trascrizione, `redshift-data`, Secrets Manager e CloudWatch · upload letti in RAM prima del turno · attesa tra i
tentativi oltre il tempo massimo · DT e DM scansionati letti uno alla volta · cache senza limite (`_rows`, `_elsewhere`, `_from_text`) ·
`remove_leftovers` toglie le cartelle di un'altra prova in corso · `kb/structured.py` usato solo dai test · issue con lettere ·
`UnicodeDecodeError` e disco pieno non trasformati in un errore chiaro · testo «2 minuti» contro 10 nel riepilogo prove ·
guasto della fonte in `_source_has_text` e `_other_dr`.

## Dubbi
- `kb/structured.py` lo usano solo i test (la conoscenza EJ200 vera passa sempre le targhe da fuori): non tolto, va in MIGLIORIE.

## Prossimo passo
Fase 4: revisione indipendente, installazione pulita, tempi, prova del servizio. Poi MIGLIORIE_CODICE.md, PR verso `dt`, rami.
