"""Bozza di un ciclo di riparazione EJ200 da una RDR. Solo codice, nessun modello.

Che cosa si legge:
- `rdr.py`: la RDR (codice, issue, pagine, foto, risposta sulla marcatura), con l'aiuto di
  `form.py` (i campi del modulo) e `steps.py` (i passi della decisione);
- `documents.py`: i data module e le RN dati insieme alla RDR;
- `tables.py`: la tabella di correlazione, che dà scheda e impianto;
- `rules.py` e `italian.py`: le operazioni e le frasi tradotte, scritte in `config/`.

Che cosa se ne fa:
- `works.py`: i lavori che la RDR chiede;
- `draft.py`: la bozza, cioè le operazioni in ordine e che cosa manca;
- `review.py`: la bozza passata dai controlli della validazione;
- `workbook.py`: l'Excel da completare;
- `cli.py`: il comando `cycle-generation bozza`, che mette tutto in fila.

Usa `cycle_validation`; il contrario non succede mai.
"""
