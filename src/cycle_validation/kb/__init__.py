"""La conoscenza: manuali e task, targhe, schede di processo, recommendation D.R.

- `port.py`: le domande che i controlli fanno (`KnowledgeBase`);
- `published.py`: la conoscenza civile pubblicata su S3 (puntatore `current.json`, `pointer.py`),
  scaricata con `snapshot.py`; `local.py`: la stessa da una cartella; `memory.py`: gli indici;
- `ej200.py`: la conoscenza EJ200 (catalogo e testi su S3); `uploaded.py`: quella fatta con i soli
  documenti caricati con il ciclo;
- `documents.py`, `task_text.py`: leggere i documenti a righe e trovare un task nel testo;
- `stores.py`: S3, cartella e memoria come archivi di oggetti; `structured.py`: i JSON.
"""
