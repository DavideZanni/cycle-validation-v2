"""Dal testo della stampa al ciclo, e controllo della lettura.

- `pvrm320_report.py`: il parser della stampa vera (layout a colonne), senza modello;
- `pvrm320.py`: il parser e l'estrattore PVRM320; `llm.py`: la lettura con il modello;
- `composite.py`, `factory.py`: prima il parser, poi il modello; `from_file.py`: ciclo da JSON;
- `integrity.py`: ogni valore letto deve esserci nel PDF; `base.py`: la porta.
"""
