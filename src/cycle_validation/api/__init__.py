"""Il servizio web per il frontend: stesse rotte e stesso JSON della v1.

- `app.py`: le rotte FastAPI; `models.py`: richieste e risposte;
- `production.py`: il montaggio in azienda dalle variabili d'ambiente; `entry.py`, `main.py`:
  l'avvio (Gunicorn o uvicorn); `settings.py`: le impostazioni del servizio;
- `runner.py`: una validazione per profilo; `storage.py`: sessioni e feedback su S3;
- `auth.py`: chi è l'utente e quali servizi può usare; `aws.py`: S3, Redshift, CloudWatch.
"""
