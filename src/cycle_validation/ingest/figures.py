"""Leggere i disegni di una pagina con il modello (MG217, scelta dell'utente del 22-12).

La conoscenza EJ200 ha il testo delle pubblicazioni, non le quote scritte nei disegni. Quando un
valore del ciclo non è nel testo si guarda la pagina con la figura nel PDF originale. Il modello
trascrive soltanto: non sa quale valore si cerca, il confronto lo fa il codice
(`checks/figures.py`). Nei log e negli errori mai il testo letto."""

import base64
import json
import re
import threading
from collections import OrderedDict
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from typing import Any, Literal

from cycle_validation.agent.direct_session import BEDROCK_VERSION, price_of
from cycle_validation.config import AgentSettings
from cycle_validation.domain.check import Usage
from cycle_validation.errors import SourceUnavailableError
from cycle_validation.kb.port import DocumentInfo

FIGURE_PROMPT = """\
Le immagini sono una pagina di un manuale tecnico: prima la pagina intera, poi sei \
riquadri ingranditi della stessa pagina, da sinistra a destra e dall'alto in basso, che si \
sovrappongono un po'. Guarda solo i DISEGNI (figure, viste, sezioni, dettagli) con le note e i simboli \
scritti dentro o accanto, non il testo della procedura. I valori sono spesso piccoli: controlla \
ogni riquadro.

Per ogni figura scrivi una riga `FIGURA <numero>` (il numero della didascalia, `?` se non c'è), poi \
una riga per ogni quota o nota scritta nel disegno:
<grandezza>: <valore con unità e tolleranza> (<parole scritte nel disegno, se ci sono>)

- La grandezza è una di queste: diametro, raggio, spigoli (smussi, chamfer, break edges), rugosità, \
lunghezza, larghezza, profondità, spessore, altezza, distanza, angolo, tolleranza, altro.
- Copia i numeri come sono scritti. Se c'è «min» o «max» scrivilo prima del valore. Un intervallo \
va su una riga sola: 0,2-0,5 mm (nel disegno può essere scritto 0,2/0,5).
- Il simbolo di rugosità è un segno di spunta (√) con un numero sopra o accanto: scrivi \
rugosità: <numero> Ra.
- Un riquadro di tolleranza di forma o di posizione (simboli e lettere di riferimento) va in \
tolleranza, anche se ha ø.
- Un raggio scritto su uno spigolo da rompere o smussare va in spigoli.
- Una quota che si vede in più riquadri scrivila una volta sola.
- Se la pagina dice l'unità di tutte le quote, scrivila accanto a ogni valore. Con due unità \
(mm e pollici) scrivile tutte e due.
- Non calcolare, non misurare il disegno, non dedurre. Se un carattere non si legge bene scrivi [?].
- Se nella pagina non c'è nessun disegno rispondi solo: NESSUN DISEGNO
Rispondi solo con le righe."""

MAX_TOKENS = 8000
READ_TIMEOUT_S = 40
_CACHE_PAGES = 300

Images = Sequence[tuple[bytes, str]]
Ask = Callable[[Images], tuple[str, Usage]]
# Le immagini di una pagina (da 1) di un documento della conoscenza; None = PDF non trovato
PageViews = Callable[[DocumentInfo, int], Images | None]
State = Literal["letta", "pdf non trovato", "s3 non risponde", "modello non risponde", "tempo"]

_HEADER = re.compile(r"^\W*figura\s+([\w.-]+|\?)", re.IGNORECASE)


@dataclass(frozen=True)
class FigureLine:
    """Una quota letta in un disegno: il numero della figura (None se non c'è) e la riga."""

    figure: str | None
    text: str


@dataclass(frozen=True)
class Reading:
    """Una pagina guardata: com'è andata, le righe lette, il consumo (zero se era già letta)."""

    state: State
    lines: tuple[FigureLine, ...] = ()
    usage: Usage = field(default_factory=Usage)


def parse_figures(text: str) -> tuple[FigureLine, ...]:
    """Le righe della risposta. Una riga con un carattere illeggibile non si usa."""
    lines: list[FigureLine] = []
    figure: str | None = None
    for raw in text.splitlines():
        line = " ".join(raw.replace("*", " ").replace("`", " ").split()).lstrip("-• ")
        if header := _HEADER.match(line):
            figure = header[1].strip(".-") or None
            if figure == "?":
                figure = None
        elif ":" in line and "[?]" not in line and any(char.isdigit() for char in line):
            lines.append(FigureLine(figure, line))
    return tuple(lines)


class BedrockFigureReader:
    """La domanda al modello delle sessioni, con `invoke_model` come loro (stesso permesso)."""

    def __init__(self, settings: AgentSettings, client: Any | None = None) -> None:
        self._settings = settings
        self._client = client
        self._lock = threading.Lock()

    def _boto(self) -> Any:
        """Il client di Bedrock, creato alla prima figura e poi riusato."""
        with self._lock:
            if self._client is None:
                import boto3
                from botocore.config import Config

                self._client = boto3.client(
                    "bedrock-runtime",
                    region_name=self._settings.aws_region,
                    config=Config(
                        retries={"max_attempts": 2, "mode": "standard"},
                        read_timeout=READ_TIMEOUT_S,
                        connect_timeout=10,
                    ),
                )
            return self._client

    def __call__(self, images: Images) -> tuple[str, Usage]:
        """Manda le immagini della pagina al modello: il testo della risposta e i token usati."""
        content: list[dict[str, Any]] = [
            {
                "type": "image",
                "source": {
                    "type": "base64",
                    "media_type": media_type,
                    "data": base64.b64encode(image).decode("ascii"),
                },
            }
            for image, media_type in images
        ]
        body = {
            "anthropic_version": BEDROCK_VERSION,
            "max_tokens": MAX_TOKENS,
            "thinking": {"type": "adaptive"},
            "output_config": {"effort": "medium"},
            "messages": [
                {"role": "user", "content": [*content, {"type": "text", "text": FIGURE_PROMPT}]}
            ],
        }
        raw = self._boto().invoke_model(
            modelId=self._settings.model,
            body=json.dumps(body),
            contentType="application/json",
            accept="application/json",
        )
        answer = json.loads(raw["body"].read())
        if answer.get("stop_reason") == "max_tokens":
            raise ValueError("risposta troncata")
        text = "\n".join(
            part.get("text", "") for part in answer["content"] if part.get("type") == "text"
        )
        used = answer.get("usage", {})
        usage = Usage(
            input_tokens=int(used.get("input_tokens", 0)),
            output_tokens=int(used.get("output_tokens", 0)),
            sessions=1,
            turns=1,
        )
        return text, usage.model_copy(update={"cost_usd": price_of(usage, self._settings)})


class FigureReader:
    """Guarda le pagine e ricorda quelle lette: due operazioni, o due cicli, che citano la stessa
    figura la pagano una volta. Un guasto non si ricorda: si riprova la volta dopo."""

    def __init__(self, views: PageViews, ask: Ask) -> None:
        self._views, self._ask = views, ask
        self._read: OrderedDict[tuple[str, str, int], tuple[FigureLine, ...]] = OrderedDict()
        self._busy: dict[tuple[str, str, int], threading.Lock] = {}
        self._lock = threading.Lock()

    def with_views(self, views: PageViews) -> "FigureReader":
        """MG260: lo stesso lettore con le pagine prese da un'altra parte (i PDF caricati con il ciclo).
        Le pagine già lette valgono per tutti: la chiave ha l'impronta del contenuto."""
        other = FigureReader(views, self._ask)
        other._read, other._busy, other._lock = self._read, self._busy, self._lock
        return other

    def read(self, document: DocumentInfo, page: int, *, late: Callable[[], bool]) -> Reading:
        """La pagina `page` del documento; `late` dice se il tempo per le figure è finito."""
        # la cartella del documento cambia con il contenuto
        key = (document.key, document.path.parent.name, page)
        return self.look(key, lambda: self._views(document, page), late=late)

    def look(
        self,
        key: tuple[str, str, int],
        views: Callable[[], Images | None],
        *,
        late: Callable[[], bool],
    ) -> Reading:
        """Come `read`, con le immagini date da `views` (MG257: la pagina di un DT caricato). `key`:
        nome, impronta del contenuto e pagina."""
        with self._lock:
            busy = self._busy.setdefault(key, threading.Lock())
        with busy:
            with self._lock:
                if key in self._read:
                    self._read.move_to_end(key)
                    self._busy.pop(key, None)
                    return Reading("letta", self._read[key])
            if late():
                return Reading("tempo")
            try:
                images = views()
            except SourceUnavailableError:
                return Reading("s3 non risponde")
            except Exception:  # un PDF rovinato: l'aggiunta non ferma la validazione
                return Reading("pdf non trovato")
            if not images:
                return Reading("pdf non trovato")
            try:
                text, usage = self._ask(images)
            except Exception:  # rete, permessi, risposta non valida: resta l'avviso di prima
                return Reading("modello non risponde")
            lines = parse_figures(text)
            with self._lock:
                self._read[key] = lines
                while len(self._read) > _CACHE_PAGES:
                    self._read.popitem(last=False)
                self._busy.pop(key, None)
            return Reading("letta", lines, usage)
