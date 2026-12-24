"""I client AWS del servizio con tempi massimi, tutti fatti qui.

Di fabbrica boto3 aspetta 60 secondi per tentativo e riprova più volte: con la rete bloccata un
pezzo della validazione resterebbe fermo per minuti. Qui ogni servizio ha il suo tempo. Le sessioni
del modello (`agent/direct_session.py`) e le figure (`ingest/figures.py`) hanno già i loro.
"""

import threading
from typing import Any

CONNECT_TIMEOUT_S = 5
# S3 e Secrets Manager, come gli altri servizi: danno errore in secondi e riprovano.
READ_TIMEOUT_S = 20
MAX_ATTEMPTS = 3
# Una pagina intera scritta dal modello, che prima può ragionare.
TRANSCRIBE_TIMEOUT_S = 90
# Chiamate corte: una query che parte, il suo stato, una metrica. Un solo nuovo tentativo.
SHORT_TIMEOUT_S = 10

_transcribe_clients: dict[str | None, Any] = {}
_LOCK = threading.Lock()


def aws_client(
    boto3: Any,
    service: str,
    region: str | None,
    *,
    read_timeout_s: float = READ_TIMEOUT_S,
    retries: int = MAX_ATTEMPTS,
    connections: int = 10,
) -> Any:
    """Un client con i tempi massimi. `boto3` arriva da chi chiama: i test e i comandi senza AWS
    non lo hanno. `retries`: nuovi tentativi di boto3; `connections`: connessioni tenute aperte."""
    from botocore.config import Config

    return boto3.client(
        service,
        region_name=region,
        config=Config(
            connect_timeout=CONNECT_TIMEOUT_S,
            read_timeout=read_timeout_s,
            retries={"max_attempts": retries},
            max_pool_connections=connections,
        ),
    )


def short_client(boto3: Any, service: str, region: str | None) -> Any:
    """Redshift Data API e CloudWatch: chiamate corte, un guasto si dice subito."""
    return aws_client(boto3, service, region, read_timeout_s=SHORT_TIMEOUT_S, retries=1)


def transcribe_client(boto3: Any, region: str | None) -> Any:
    """Il client di Bedrock per le pagine fotografate: uno solo per regione, usato da tutti i
    profili (i client di boto3 si possono usare da più thread)."""
    with _LOCK:
        if region not in _transcribe_clients:
            _transcribe_clients[region] = aws_client(
                boto3,
                "bedrock-runtime",
                region,
                read_timeout_s=TRANSCRIBE_TIMEOUT_S,
                retries=1,
                connections=32,
            )
        return _transcribe_clients[region]
