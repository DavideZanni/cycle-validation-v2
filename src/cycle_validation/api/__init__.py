"""Le parti del servizio web che gli altri servizi non hanno; le rotte sono in `app_backend.py`,
gli aiuti (log, metriche, funzioni delle rotte) in `api_utils/`.

- `models.py`: richieste e risposte; `services.py`: quello che serve alle rotte;
- `production.py`: il montaggio in azienda dalle variabili d'ambiente; `settings.py`: le
  impostazioni del servizio; `secret_loader.py`: il secret di ambiente;
- `runner.py`: una validazione per profilo; `storage.py`: sessioni e feedback su S3;
- `auth.py`: chi è l'utente e quali servizi può usare.
"""
