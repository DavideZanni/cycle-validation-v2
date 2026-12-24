"""Cycle Validation v2: controlla un ciclo di riparazione (la stampa PDF) contro i manuali, i
dati delle macchine, delle schede e delle D.R., e dice operazione per operazione se è giusto.

Le cartelle, nell'ordine in cui lavora una validazione (`pipeline.py`):

- `ingest/`: dal file caricato al testo delle pagine;
- `extract/`: dal testo al ciclo (testata, fonti, operazioni) e controllo della lettura;
- `resolve/`: dove sono, nella conoscenza, i manuali e i task citati dal ciclo;
- `kb/`: la conoscenza (manuali, task, targhe, schede, D.R.; EJ200 a parte);
- `checks/`: i controlli, uno per colonna del frontend; solo le descrizioni usano il modello;
- `agent/`: le sessioni del modello (prompt, strumenti, chiamata a Bedrock);
- `verdict/`: citazioni verificate, regole finali, conteggi e stato;
- `report/`: i file del report e il JSON per il frontend;
- `domain/`: i tipi di base (ciclo, esito, report);
- `api/`: le parti del servizio web (le rotte sono in `app_backend.py`);
- `api_utils/`: gli aiuti del servizio, gli stessi file degli altri servizi (log, metriche,
  S3, funzioni delle rotte);
- `cli/`: la riga di comando;
- `evaluation/`: le prove sui cicli (campagne, copie cieche, banco, EJ200 sul PC);
- `services/`: le macchine attive (file o Redshift).

File singoli: `config.py` (impostazioni e profili), `pipeline.py` (gli stadi in ordine),
`errors.py`, `text.py` (normalizzazione dei testi), `module_kind.py` (MOS, DR o EJ200),
`selection.py` (il ciclo scelto nel frontend), `deploy.py` (Dockerfile per la QA).
"""

__version__ = "0.1.0"
