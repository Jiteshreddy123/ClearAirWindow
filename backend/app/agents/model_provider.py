"""LLM provider selection for Strands Agents (Gemini or deterministic fallback)."""

from dataclasses import dataclass
from strands.models.gemini import GeminiModel
from strands.models.model import Model

from app.config import Settings


@dataclass
class ProviderSelection:
    provider_name: str
    model_id: str
    model: Model | None
    fallback_reason: str | None = None


def build_strands_model(settings: Settings) -> ProviderSelection:
    """Instantiate GeminiModel from .env or return deterministic fallback."""
    provider = settings.llm_provider.strip().lower()
    if provider == "gemini":
        api_key = settings.llm_api_key.strip()
        if not api_key:
            return ProviderSelection(
                provider_name="mock_fallback",
                model_id="deterministic-fallback",
                model=None,
                fallback_reason="LLM_API_KEY is empty in .env; running deterministic advisory fallback.",
            )
        raw = settings.llm_model_id.strip() or "gemini-2.5-flash"
        model_id = raw.removeprefix("models/").strip().lower().replace(" ", "-")
        return ProviderSelection(
            provider_name="gemini",
            model_id=model_id,
            model=GeminiModel(
                client_args={"api_key": api_key},
                model_id=model_id,
                params={"temperature": 0.2},
            ),
        )

    return ProviderSelection(
        provider_name="mock_fallback",
        model_id="deterministic-fallback",
        model=None,
        fallback_reason=f"LLM_PROVIDER is set to '{provider}'.",
    )
