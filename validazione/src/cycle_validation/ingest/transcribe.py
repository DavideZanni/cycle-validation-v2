"""Trascrizione di immagini di pagina in testo con un modello (Bedrock, es. Haiku).

Serve solo quando l'ingresso non ha un livello di testo: foto, scansioni, PDF di immagini.
Un PDF con testo passa da PDFium e non tocca il modello. Il client Bedrock è iniettato; boto3
si importa solo in `make_transcriber`, senza credenziali nel codice. I test usano un client finto.
Nei log e negli errori non entra mai il testo trascritto.
"""

import re
import threading
import time
from collections.abc import Callable
from typing import TYPE_CHECKING, Any, Protocol

from cycle_validation.domain.check import Usage
from cycle_validation.errors import IngestError, OutOfTimeError, aws_error_code
from cycle_validation.services.aws import transcribe_client

if TYPE_CHECKING:
    from cycle_validation.config import AgentSettings

TRANSCRIBE_PROMPT = (
    "Trascrivi fedelmente tutto il testo di questa pagina di un ciclo di lavorazione, "
    "riga per riga, mantenendo l'ordine e le colonne (usa gli spazi e il carattere * come "
    "nell'originale). Non tradurre, non correggere, non riassumere e non aggiungere commenti. "
    "Riporta numeri, unità e codici esattamente come sono scritti. Dove un carattere non è "
    "leggibile scrivi [?]. Rispondi solo con la trascrizione."
)

# MG260: una pagina di RN, RI, RDR o data module caricata con il ciclo
MANUAL_PROMPT = (
    "Trascrivi fedelmente tutto il testo di questa pagina di un manuale tecnico (riparazione, "
    "pulizia o ispezione di un motore), riga per riga, nell'ordine in cui si legge, testata e piè "
    "di pagina compresi. Una tabella va scritta una riga per riga, con le celle separate da «|»: "
    "| cella | cella |. Di una casella da barrare scrivi [X] se è segnata e [ ] se è vuota, "
    "accanto alla sua parola. Se c'è un disegno, dopo il testo scrivi una riga per ogni quota o "
    "nota che contiene, senza misurare né dedurre. Non tradurre, non correggere, non riassumere e "
    "non aggiungere commenti. Riporta numeri, unità, tolleranze e codici esattamente come sono "
    "scritti. Dove un carattere non è leggibile scrivi [?]. Rispondi solo con la trascrizione."
)

# I modelli fino a Haiku 4.5, Sonnet 4.6 e Opus 4.6 accettano `temperature` e non ragionano se non
# lo si chiede. Quelli dopo rifiutano `temperature` e ragionano di serie: il ragionamento conta nei token
# della risposta, quindi serve un tetto più alto o la pagina uscirebbe tagliata.
_OLD_MODEL = re.compile(r"claude-(?:3|(?:haiku|sonnet)-4|opus-4(?!-[78]))")
_OLD_MAX_TOKENS = 4096
_MAX_TOKENS = 16_000
# Come finisce una risposta intera; ogni altra fine (tagliata, bloccata) non è una pagina.
_COMPLETE = frozenset({None, "end_turn", "stop_sequence"})

_BEDROCK_FORMATS = {"image/png": "png", "image/jpeg": "jpeg"}
# Errori passeggeri del servizio: si ritenta. Gli altri (richiesta non valida, accesso negato)
# si ripeterebbero identici.
_RETRYABLE = frozenset(
    {
        "ThrottlingException",
        "ModelTimeoutException",
        "ModelNotReadyException",
        "ServiceUnavailableException",
        "InternalServerException",
    }
)


class PageTranscriber(Protocol):
    """La porta del trascrittore: il testo di una pagina fotografata."""

    def transcribe(self, image: bytes, media_type: str) -> tuple[str, Usage]:
        """Il testo della pagina (immagine nel formato `media_type`) e il consumo."""
        ...


class PacedTranscriber:
    """Il trascrittore di una sola validazione: al massimo `together` pagine insieme tra tutti i suoi
    file, e nessuna pagina nuova dopo `until` (orologio `clock`): così resta tempo ai controlli."""

    def __init__(
        self,
        inner: PageTranscriber,
        together: int,
        until: float | None = None,
        clock: Callable[[], float] = time.perf_counter,
    ) -> None:
        self._inner, self._until, self._clock = inner, until, clock
        self._slots = threading.BoundedSemaphore(together)

    def transcribe(self, image: bytes, media_type: str) -> tuple[str, Usage]:
        """Come `inner`; `OutOfTimeError` se il tempo è finito prima di cominciare la pagina."""
        with self._slots:
            if self._until is not None and self._clock() >= self._until:
                raise OutOfTimeError(
                    "Troppe pagine scansionate: il tempo per leggerle è finito. Carica meno pagine "
                    "o un PDF con il testo.",
                    http_status=502,
                )
            return self._inner.transcribe(image, media_type)


class BedrockPageTranscriber:
    """Chiama `converse` di Bedrock Runtime. `client` è un `boto3` `bedrock-runtime` o un finto."""

    def __init__(
        self,
        client: Any,
        model_id: str,
        prompt: str = TRANSCRIBE_PROMPT,
        max_tokens: int | None = None,
        *,
        retries: int = 2,
        backoff_s: float = 1.0,
        sleep: Callable[[float], object] = time.sleep,
    ) -> None:
        self._client = client
        self._model_id = model_id
        self._prompt = prompt
        self._old_model = _OLD_MODEL.search(model_id) is not None
        self._max_tokens = max_tokens or (_OLD_MAX_TOKENS if self._old_model else _MAX_TOKENS)
        self._retries = retries
        self._backoff_s = backoff_s
        self._sleep = sleep

    def transcribe(self, image: bytes, media_type: str) -> tuple[str, Usage]:
        """Il testo della pagina e i token usati. `IngestError` se il modello non risponde, risponde
        male o taglia la pagina a metà."""
        image_format = _BEDROCK_FORMATS.get(media_type)
        if image_format is None:
            raise IngestError(f"Formato immagine non supportato: {media_type}.", http_status=415)
        limits: dict[str, Any] = {"maxTokens": self._max_tokens}
        if self._old_model:
            limits["temperature"] = 0
        request = {
            "modelId": self._model_id,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"image": {"format": image_format, "source": {"bytes": image}}},
                        {"text": self._prompt},
                    ],
                }
            ],
            "inferenceConfig": limits,
        }
        response = self._converse(request)
        try:
            parts = response["output"]["message"]["content"]
            text = "\n".join(part["text"] for part in parts if "text" in part).strip()
            usage = response.get("usage", {})
            used = Usage(
                input_tokens=int(usage.get("inputTokens", 0)),
                output_tokens=int(usage.get("outputTokens", 0)),
                sessions=1,
                turns=1,
            )
        except Exception as exc:
            raise IngestError(
                f"La trascrizione della pagina non è riuscita ({type(exc).__name__}).",
                http_status=502,
            ) from exc
        stop = response.get("stopReason")
        if stop == "max_tokens":
            # una pagina tagliata a metà darebbe un ciclo con operazioni mancanti, senza avviso
            raise IngestError(
                f"La trascrizione della pagina è troncata: supera {self._max_tokens} token.",
                http_status=502,
            )
        if stop not in _COMPLETE:
            raise IngestError(
                f"La trascrizione della pagina non è completa ({stop}).", http_status=502
            )
        return text, used

    def _converse(self, request: dict[str, Any]) -> Any:
        """Una chiamata a Bedrock; gli errori passeggeri si riprovano con attese che raddoppiano."""
        attempt = 0
        while True:
            try:
                return self._client.converse(**request)
            except Exception as exc:
                code = aws_error_code(exc) or type(exc).__name__
                if code in _RETRYABLE and attempt < self._retries:
                    self._sleep(self._backoff_s * 2**attempt)
                    attempt += 1
                    continue
                raise IngestError(
                    f"La trascrizione della pagina non è riuscita ({code}).", http_status=502
                ) from exc


def make_transcriber(
    settings: "AgentSettings", prompt: str = TRANSCRIBE_PROMPT
) -> PageTranscriber | None:
    """Trascrittore Bedrock se `transcribe_model` è impostato, altrimenti None.

    boto3 si importa qui, solo se serve: non è una dipendenza obbligatoria. Le credenziali
    vengono dall'ambiente AWS (ruolo, profilo), mai dalla configurazione.
    """
    if not settings.transcribe_model:
        return None
    try:
        import boto3
    except ImportError as exc:
        raise IngestError(
            "La trascrizione richiede boto3, che non è installato.", http_status=500
        ) from exc
    client = transcribe_client(boto3, settings.aws_region)
    return BedrockPageTranscriber(client, settings.transcribe_model, prompt)
