"""Le parti del servizio web per il frontend; le rotte sono in `app_backend.py`, accanto al
Dockerfile (stesse rotte e stesso JSON della v1).

- `utils.py`: funzioni di supporto delle rotte; `models.py`: richieste e risposte;
- `services.py`: quello che serve alle rotte; `production.py`: il montaggio in azienda dalle
  variabili d'ambiente; `settings.py`: le impostazioni del servizio;
- `runner.py`: una validazione per profilo; `storage.py`: sessioni e feedback su S3;
- `auth.py`: chi è l'utente e quali servizi può usare; `secret_loader.py`: il secret di
  ambiente; `cloudwatch_metrics.py`: il costo su CloudWatch.
"""
