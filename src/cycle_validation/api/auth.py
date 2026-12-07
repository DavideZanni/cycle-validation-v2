"""Accesso come la v1: tutto lo fa la libreria interna `chatbot_ai_sdk` (il `.whl` in
`vendor/` della v1, `[auth]`).

Tre middleware, aggiunti in `create_app` (`app_backend.py`) in quest'ordine:

- `ServiceAccessMiddleware`: i permessi di `permissions.json` su S3; entra chi ha `cv` (403).
  Una chiave sola, come MRB: tutti gli utenti hanno `cv`, nessuno ha solo `cv_ej200`. Per ora
  nessuna regola per percorso: tutti vedono tutti i cicli, civili ed EJ200, finché la libreria
  e il frontend non controlleranno `cv_ej200` (allora `/cycle_validation/ej200` chiederà
  `SERVICE_EJ200`);
- `AuthMiddleware`: il token del cookie (401), `/cycle_validation/health` pubblica, `Origin`
  uguale a `FRONTEND_URL`;
- `CORSMiddleware` (di FastAPI): il frontend.

Starlette: l'ultimo aggiunto è il più esterno, quindi una richiesta passa da CORS, token,
permessi, poi arriva alle rotte. Le rotte leggono l'utente con `sso(request)`.

L'utente finisce nel percorso S3 delle sessioni e dei feedback: si accettano solo lettere,
cifre e `.`, `_`, `@`, `-`, così nessuno può puntare ai file di un altro.
"""

import re
from typing import Any

from cycle_validation.errors import ConfigError

PREFIX = "/cycle_validation"
PUBLIC_PATHS = frozenset({f"{PREFIX}/health"})

SERVICE_CIVIL = "cv"
SERVICE_EJ200 = "cv_ej200"

_USER = re.compile(r"[A-Za-z0-9._@-]{1,128}")


def valid_user(user: str) -> bool:
    """L'utente può stare in un percorso S3 senza uscire dalla sua cartella."""
    return _USER.fullmatch(user) is not None and set(user) != {"."}


def load_library(library: Any = None) -> Any:
    """La libreria di accesso: quella passata (i test ne passano una finta) o quella installata."""
    if library is not None:
        return library
    try:
        import chatbot_ai_sdk.auth as installed  # type: ignore[import-not-found]
    except ImportError as exc:
        raise ConfigError(
            "La libreria chatbot_ai_sdk non è installata (è il .whl in vendor/ della v1)."
        ) from exc
    return installed
