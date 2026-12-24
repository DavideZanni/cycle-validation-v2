"""Dal testo della stampa al ciclo, e controllo della lettura.

- `pvrm320_report.py`: il parser della stampa vera (layout a colonne), senza modello;
- `pvrm320.py`: sceglie tra la stampa vera e il layout semplice degli esempi;
- `llm.py`: la lettura con il modello; `composite.py`, `factory.py`: prima il parser, poi il
  modello; `from_file.py`: ciclo da JSON; `base.py`: la porta;
- `integrity.py`: ogni valore letto deve esserci nel PDF;
- `technical_sheet.py`: i cartellini operativi (DT); `data_module.py`: i data module caricati.
"""
