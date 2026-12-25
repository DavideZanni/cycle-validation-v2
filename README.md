# Cicli di riparazione

Due progetti separati, uno accanto all'altro:

| Cartella | Che cosa fa | Da dove cominciare |
|---|---|---|
| `validazione/` | controlla i cicli (MOS, DR, EJ200) contro manuali e dati | `validazione/README.md`; lavoro sul PC: `validazione/docs/COPILOT.md` |
| `generazione/` | scrive la bozza di un ciclo EJ200 da una RDR | `generazione/README.md` |

Ognuno ha il suo codice, i suoi test, le sue librerie e i suoi documenti. La generazione usa la validazione, mai il
contrario. A ogni push GitHub prova tutti e due.

Che cosa conviene migliorare nel codice, in ordine: `MIGLIORIE_CODICE.md`.
