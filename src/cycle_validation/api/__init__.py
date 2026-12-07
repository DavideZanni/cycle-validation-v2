"""Le parti del servizio web che gli altri servizi non hanno; le rotte sono in `app_backend.py`,
gli aiuti (log, metriche, S3, funzioni delle rotte) in `api_utils/`.

- `models.py`: richieste e risposte; `services.py`: quello che serve alle rotte;
- `production.py`: il montaggio in azienda dalle variabili d'ambiente; `settings.py`: le
  impostazioni del servizio; `secret_loader.py`: il secret di ambiente;
- `runner.py`: una validazione per profilo;
- `auth.py`: l'accesso con la libreria della v1 (i tre middleware) e il controllo dell'utente.
"""
