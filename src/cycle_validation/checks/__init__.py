"""I controlli: uno per colonna del frontend. Tutti dal codice, tranne le descrizioni.

Le colonne:

- `source.py`: le fonti (manuali e task della testata);
- `task_code.py`: i codici dei task di ogni operazione;
- `machine_tag.py`: le targhe e le macchine attive;
- `process_sheet.py`: le schede di processo (esistenza, motore, materiale);
- `dr_recommendation.py`: la recommendation D.R. del serial number;
- `technical_sheet.py`: i cartellini operativi (DT) contro la stampa e le RN;
- `operation.py`: la descrizione contro il manuale (con il modello) e tra le due lingue.

Di aiuto alla descrizione e ai codici:

- `languages.py`: le differenze tra italiano e inglese trovate dal codice (numeri, limiti, azioni);
- `references.py`: i rimandi della descrizione (riga NOTE, altra operazione, metodo, manuale);
- `missing_details.py`: i dettagli che il modello non ha trovato, cercati dal codice;
- `figures.py`: gli stessi dettagli nei disegni dei PDF originali;
- `marking.py`: la marcatura EJ200 contro la RDR;
- `repair_notes.py`: i rimandi da una RN all'altra e i P/N per cui valgono.

Per tutti: `base.py` (contesto ed esiti comuni) e `uncertainty.py` (le voci che l'ingestion segnala
come incerte).
"""
