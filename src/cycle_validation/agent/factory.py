"""La sessione del modello usata dal servizio e dalle prove: la chiamata diretta a Bedrock."""

from pathlib import Path

from cycle_validation.agent.direct_session import DirectBedrockSession
from cycle_validation.agent.session import AgentSession
from cycle_validation.config import AgentSettings


def make_agent_session(
    settings: AgentSettings, transcripts_dir: Path | None = None
) -> AgentSession:
    """La sessione del modello per le impostazioni date."""
    return DirectBedrockSession(settings, transcripts_dir)
