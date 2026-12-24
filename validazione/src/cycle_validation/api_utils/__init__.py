"""Gli aiuti del servizio web, con gli stessi file di `api_utils` degli altri servizi; le rotte
sono in `app_backend.py`, le altre parti del servizio in `api/`.

- `utils.py`: le funzioni di supporto delle rotte (selettori DR, file, errori);
- `ec2_to_s3.py`: il client S3 del servizio, sessioni e feedback su S3.

Log e metriche CloudWatch vengono da `chatbot_ai_sdk` (`get_logger`, `CloudWatchWrapper`).
"""
