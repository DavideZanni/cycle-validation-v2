"""Dall'inglese della RDR all'italiano dei cicli, senza modello: solo con le frasi scritte in
`config/frasi.yaml`. Una frase si traduce tutta o niente: se resta anche una parola sola che non si
conosce, la traduce la persona."""

import re
from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict, ValidationError

from cycle_generation.documents import CODE, codes_in
from cycle_generation.errors import GenerationError

DEFAULT_PHRASES = Path(__file__).parents[2] / "config" / "frasi.yaml"
_NUMBER = re.compile(r"\d+(?:[.,]\d+)*(?!\w)")
_UNIT = re.compile(r"(mm|µm|°C|bar)(?!\w)", re.IGNORECASE)
_MARK = re.compile(r"[.,;:()%±/-]")
_VALUE = re.compile(r"\d+(?:[.,]\d+)*")


class _File(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    phrases: dict[str, str]


class Phrases:
    """Le frasi note. `{code}` è il codice di un documento."""

    def __init__(self, phrases: dict[str, str]) -> None:
        # prima le frasi più lunghe: «sharp edges, if present» prima di «sharp edges»
        ordered = sorted(phrases.items(), key=lambda item: len(item[0]), reverse=True)
        self._known = [(_pattern(english), italian) for english, italian in ordered]

    def translate(self, sentence: str) -> str | None:
        """La frase in italiano, maiuscola come nei cicli; None se non si conosce tutta."""
        out: list[str] = []
        at = 0
        while at < len(sentence):
            if sentence[at].isspace():
                at += 1
                continue
            for pattern, italian in self._known:
                if match := pattern.match(sentence, at):
                    code = match.groupdict().get("code") or ""
                    out.append(italian.replace("{code}", code.rstrip("-").upper()))
                    break
            else:
                match = (
                    CODE.match(sentence, at)
                    or _NUMBER.match(sentence, at)
                    or _UNIT.match(sentence, at)
                    or _MARK.match(sentence, at)
                )
                if match is None:
                    return None
                out.append(match[0].upper())
            at = match.end()
        text = " ".join(part for part in out if part)
        text = re.sub(r"\s+([.,;:)%])", r"\1", text).replace("( ", "(")
        return text if _same_facts(sentence, text) else None


def _same_facts(english: str, italian: str) -> bool:
    """Numeri e codici sono gli stessi, nello stesso numero: una frase scritta male in
    `frasi.yaml` non cambia un limite."""
    return codes_in(english) == codes_in(italian) and sorted(_VALUE.findall(english)) == sorted(
        _VALUE.findall(italian)
    )


def _pattern(english: str) -> re.Pattern[str]:
    """La frase inglese, con qualunque spazio tra le parole e un codice vero al posto di `{code}`."""
    parts = [re.escape(word) for word in english.split()]
    body = r"\s+".join(parts).replace(r"\{code\}", f"(?P<code>{CODE.pattern})")
    return re.compile(rf"{body}(?!\w)", re.IGNORECASE)


def load_phrases(path: Path = DEFAULT_PHRASES) -> Phrases:
    try:
        return Phrases(_File.model_validate(yaml.safe_load(path.read_text("utf-8"))).phrases)
    except (OSError, yaml.YAMLError, ValidationError, re.error) as error:
        raise GenerationError(f"{path.name} non si legge: {type(error).__name__}.") from error
