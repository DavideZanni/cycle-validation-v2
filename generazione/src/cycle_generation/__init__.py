"""Bozza di un ciclo di riparazione EJ200 da una RDR. Solo codice, nessun modello.

- `rdr.py`: legge la RDR (codice, issue, pagine, risposta sulla marcatura);
- `rules.py`: le operazioni scritte in `config/operazioni.yaml`;
- `draft.py`: com'è fatta la bozza e come nasce dalla RDR;
- `review.py`: la bozza passata dai controlli della validazione;
- `workbook.py`: l'Excel da completare;
- `cli.py`: il comando `cycle-generation bozza`.

Usa `cycle_validation`; il contrario non succede mai.
"""
