"""Dal servizio a S3, come `ec2_to_s3.py` degli altri servizi: il client S3 con tempi e
tentativi fissi, poi sessioni e feedback con le stesse chiavi del sistema attuale.

Due correzioni rispetto ad allora: il feedback civile è un oggetto per feedback (non più
un file condiviso in lettura-modifica-scrittura) e un errore di scrittura risale al chiamante.
Gli altri servizi copiano file con `aws s3 cp`; qui non serve: la conoscenza la scarica
`kb/published.py` con lo stesso client.
"""

import json
import logging
from concurrent.futures import ThreadPoolExecutor
from typing import Any

from cycle_validation.errors import SourceUnavailableError
from cycle_validation.kb.stores import ObjectNotFoundError, WritableObjectStore

log = logging.getLogger(__name__)

# Come gli altri servizi: un S3 che non risponde dà errore in secondi, non blocca la richiesta.
CONNECT_TIMEOUT_S = 5
READ_TIMEOUT_S = 20
MAX_ATTEMPTS = 3
# Chat lette insieme per l'elenco
_LIST_WORKERS = 8


def s3_client(boto3: Any, region: str | None) -> Any:
    """Il client S3 del servizio. `boto3` arriva da chi chiama (qui non si importa: i test e
    i comandi senza AWS non lo hanno)."""
    from botocore.config import Config

    return boto3.client(
        "s3",
        region_name=region,
        config=Config(
            connect_timeout=CONNECT_TIMEOUT_S,
            read_timeout=READ_TIMEOUT_S,
            retries={"max_attempts": MAX_ATTEMPTS},
        ),
    )


CIVIL = "Manufacturing AI/CycleValidationMemory"
EJ200 = f"{CIVIL}/EJ200"


class SessionStore:
    """Una sessione attiva e una copia completa (mirror) che l'eliminazione non tocca."""

    def __init__(self, store: WritableObjectStore, root: str) -> None:
        self._store = store
        self._root = root

    def _active(self, sso: str, session_id: str) -> str:
        return f"{self._root}/ChatSessions/{sso}/{session_id}.json"

    def _complete(self, sso: str, session_id: str) -> str:
        return f"{self._root}/ChatSessionsComplete/{sso}/{session_id}.json"

    def save(self, sso: str, session_id: str, session: dict[str, Any]) -> int:
        """Scrive la chat e la sua copia; restituisce i byte. La copia che non si scrive non fa
        fallire il salvataggio (MG216)."""
        data = json.dumps(session, ensure_ascii=False).encode("utf-8")
        self._store.put_bytes(self._active(sso, session_id), data)
        try:
            self._store.put_bytes(self._complete(sso, session_id), data)
        except SourceUnavailableError as exc:
            log.warning("Copia completa della chat non scritta: %s", exc)
        return len(data)

    def get(self, sso: str, session_id: str) -> dict[str, Any] | None:
        """La chat dell'utente; None se non c'è."""
        try:
            loaded: dict[str, Any] = json.loads(
                self._store.get_bytes(self._active(sso, session_id))
            )
            return loaded
        except ObjectNotFoundError:
            return None

    def _read_or_error(self, key: str) -> dict[str, Any] | SourceUnavailableError | None:
        """Una chat dell'elenco: l'errore di S3 si restituisce, perché le letture sono in parallelo;
        None se nel frattempo è stata cancellata o non è leggibile."""
        try:
            loaded = json.loads(self._store.get_bytes(key))
        except SourceUnavailableError as exc:
            return exc
        except (ObjectNotFoundError, ValueError):
            return None  # cancellata nel frattempo, o un file rovinato
        return loaded if isinstance(loaded, dict) else None

    def list(self, sso: str) -> list[dict[str, Any]]:
        """Le chat dell'utente, dalla più recente. MG216: una chat che non si legge si salta
        (prima bastava quella per non vedere più nessuna chat); se non se ne legge nessuna è S3
        che non risponde."""
        keys = [
            key
            for key in self._store.list_keys(f"{self._root}/ChatSessions/{sso}/")
            if key.endswith(".json")
        ]
        if not keys:
            return []
        with ThreadPoolExecutor(max_workers=min(_LIST_WORKERS, len(keys))) as pool:
            read = list(pool.map(self._read_or_error, keys))
        sessions = [item for item in read if isinstance(item, dict)]
        failed = [item for item in read if isinstance(item, SourceUnavailableError)]
        if failed and not sessions:
            raise failed[0]
        if len(sessions) < len(read):
            log.warning("Chat non lette, saltate: %d su %d", len(read) - len(sessions), len(read))
        return sorted(
            sessions,
            # come la v1: `updated_at` per le chat salvate con il nome vecchio
            key=lambda s: str(
                s.get("updatedAt") or s.get("updated_at") or s.get("createdAt") or ""
            ),
            reverse=True,
        )

    def delete(self, sso: str, session_id: str) -> None:
        self._store.delete(self._active(sso, session_id))


class FeedbackStore:
    """Un oggetto per feedback: nessuna lettura-modifica-scrittura, nessuna perdita."""

    def __init__(self, store: WritableObjectStore, root: str) -> None:
        self._store = store
        self._root = root

    def save(self, sso: str, timestamp: str, identifier: str, feedback: dict[str, Any]) -> str:
        """Scrive un voto in un oggetto suo; restituisce la chiave."""
        safe = "".join(c for c in f"{timestamp}_{identifier}" if c.isalnum() or c in "-_.:")
        key = f"{self._root}/Feedback/{sso}/{safe}.json"
        self._store.put_bytes(key, json.dumps(feedback, ensure_ascii=False).encode("utf-8"))
        return key
