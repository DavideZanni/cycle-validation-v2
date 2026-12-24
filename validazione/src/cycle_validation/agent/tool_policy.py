"""Regole degli strumenti del modello (Read e Grep): lettura a paragrafo e solo file ammessi.

GRASP: dopo un Grep che restituisce `numero: riga`, si legge solo una finestra attorno alla
riga, mai il file intero. La regola non è un consiglio nel prompt: una Read senza `limit`, o con
`limit` oltre soglia, viene rifiutata con le istruzioni per rifarla. `direct_session.py` esegue
gli strumenti solo dopo `check_tool_call`.
"""

from dataclasses import dataclass
from pathlib import Path
from typing import Any, TypeGuard

# Lo strumento con cui il modello consegna la risposta (schema = `output_schema`): non legge
# niente, si ammette sempre.
OUTPUT_TOOL = "StructuredOutput"
_GREP_CONTEXT_KEYS = ("-A", "-B", "-C", "context")


@dataclass(frozen=True)
class ToolPolicy:
    """Le regole di una sessione: i file ammessi e i limiti di Read e Grep."""

    allowed_files: frozenset[Path]
    base_dir: Path
    read_limit: int = 40
    read_window: int = 30
    read_before: int = 15
    grep_max_context: int = 10

    @classmethod
    def for_files(cls, files: list[Path], base_dir: Path, **limits: int) -> "ToolPolicy":
        return cls(frozenset(path.resolve() for path in files), base_dir.resolve(), **limits)


@dataclass(frozen=True)
class Decision:
    """Ammessa o no una chiamata a uno strumento, e perché."""

    allowed: bool
    reason: str = ""


_ALLOW = Decision(allowed=True)


def _deny(reason: str) -> Decision:
    return Decision(allowed=False, reason=reason)


def _is_positive_int(value: object) -> TypeGuard[int]:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 1


def _resolve(raw: object, policy: ToolPolicy) -> Path | None:
    if not isinstance(raw, str) or not raw.strip():
        return None
    path = Path(raw)
    resolved = (path if path.is_absolute() else policy.base_dir / path).resolve()
    return resolved if resolved in policy.allowed_files else None


def _files_hint(policy: ToolPolicy) -> str:
    names = ", ".join(sorted(path.name for path in policy.allowed_files))
    return f"File ammessi in questa sessione: {names}."


def _check_read(tool_input: dict[str, Any], policy: ToolPolicy) -> Decision:
    if _resolve(tool_input.get("file_path"), policy) is None:
        return _deny(f"Puoi leggere solo i file indicati nel messaggio. {_files_hint(policy)}")
    limit = tool_input.get("limit")
    if not _is_positive_int(limit) or limit > policy.read_limit:
        return _deny(
            "Lettura del file intero vietata (regola GRASP). Richiama Read con "
            f"offset = riga_del_match - {policy.read_before} e limit = {policy.read_window} "
            f"(massimo {policy.read_limit})."
        )
    return _ALLOW


def _check_grep(tool_input: dict[str, Any], policy: ToolPolicy) -> Decision:
    """Grep solo su un file ammesso e con poche righe di contesto (se no legge il manuale
    intero)."""
    if _resolve(tool_input.get("path"), policy) is None:
        return _deny(
            "Grep va eseguito su un singolo file ammesso: imposta `path` al percorso "
            f"completo del file. {_files_hint(policy)}"
        )
    for key in _GREP_CONTEXT_KEYS:
        if key not in tool_input:
            continue
        # solo un intero (non `"500"` né `500.0`, che Grep convertirebbe passando il tetto)
        value = tool_input[key]
        valid = isinstance(value, int) and not isinstance(value, bool) and value >= 0
        if not valid or value > policy.grep_max_context:
            return _deny(
                f"Contesto del Grep troppo ampio: al massimo {policy.grep_max_context} righe. "
                "Per leggere di più usa Read con offset e limit."
            )
    return _ALLOW


def check_tool_call(tool_name: str, tool_input: dict[str, Any], policy: ToolPolicy) -> Decision:
    """Decide se una chiamata tool dell'agente è ammessa. Funzione pura."""
    if tool_name == "Read":
        return _check_read(tool_input, policy)
    if tool_name == "Grep":
        return _check_grep(tool_input, policy)
    if tool_name == OUTPUT_TOOL:
        return _ALLOW
    return _deny(f"Tool '{tool_name}' non consentito. Usa solo Read e Grep.")
