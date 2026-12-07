"""Le costanti di accesso del servizio. L'accesso lo fa la libreria interna `chatbot_ai_sdk`
(il `.whl` in `vendor/`, `[auth]`), con i tre middleware aggiunti in `create_app`
(`app_backend.py`), dal più esterno:

- `CORSMiddleware` (di FastAPI): il frontend;
- `AuthMiddleware`: il token (401), `/cycle_validation/health` pubblica, `Origin` uguale a
  `FRONTEND_URL`;
- `ServiceAccessMiddleware`: i permessi di `permissions.json` su S3 (403). Entra chi ha `cv` o
  `cv_ej200`; sotto `/cycle_validation/ej200` (i cicli militari) solo chi ha `cv_ej200`.
  `all` entra ovunque.

Le rotte leggono l'utente verificato con `current_user` dell'SDK (SSO di 9 cifre).
"""

PREFIX = "/cycle_validation"
MILITARY_PREFIX = f"{PREFIX}/ej200"
PUBLIC_PATHS = frozenset({f"{PREFIX}/health"})

SERVICE_CIVIL = "cv"
SERVICE_EJ200 = "cv_ej200"


def is_military_path(path: str) -> bool:
    """Il percorso è dei cicli militari. Stessa regola di `ServiceAccessMiddleware`: conta il
    segmento intero (`/cycle_validation/ej200-altro` non è militare)."""
    return path == MILITARY_PREFIX or path.startswith(MILITARY_PREFIX + "/")
