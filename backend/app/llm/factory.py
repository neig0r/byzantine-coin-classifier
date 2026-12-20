from __future__ import annotations

from app.config import Settings
from app.llm.anthropic_provider import AnthropicVisionProvider
from app.llm.base import VisionProvider
from app.llm.demo import DemoVisionProvider
from app.llm.gemini import GeminiVisionProvider
from app.llm.openai_provider import OpenAIVisionProvider
from app.schemas.coin import ProviderInfo, ProviderName, ProvidersResponse


def list_providers(settings: Settings) -> ProvidersResponse:
    providers = [
        ProviderInfo(
            id="gemini",
            name="Google Gemini",
            default_model=settings.gemini_model,
            models=["gemini-2.5-pro", "gemini-2.5-flash", "gemini-2.0-flash"],
            requires_api_key=True,
            server_key_configured=bool(settings.gemini_api_key),
            description="Recommended for high-detail legend transcription, irregular Byzantine flans, and strict structured attribution.",
        ),
        ProviderInfo(
            id="openai",
            name="OpenAI Vision",
            default_model=settings.openai_model,
            models=["gpt-4.1", "gpt-4o", "gpt-4.1-mini"],
            requires_api_key=True,
            server_key_configured=bool(settings.openai_api_key),
            description="Strong structured attribution and seller-claim discrepancy reasoning.",
        ),
        ProviderInfo(
            id="anthropic",
            name="Anthropic Claude",
            default_model=settings.anthropic_model,
            models=["claude-sonnet-4-20250514", "claude-3-7-sonnet-20250219"],
            requires_api_key=True,
            server_key_configured=bool(settings.anthropic_api_key),
            description="Strong nuanced numismatic analysis and cautious counterfeit risk assessment.",
        ),
        ProviderInfo(
            id="demo",
            name="Offline Demo Mode",
            default_model="numisma-demo-offline-v1",
            models=["numisma-demo-offline-v1"],
            requires_api_key=False,
            server_key_configured=True,
            description="No API key needed. Runs live OpenCV coin splitting, Byzantine regnal-year math, metrology checks, and seller verification.",
        ),
    ]
    default_prov: ProviderName = (
        settings.default_provider
        if settings.default_provider in ("demo", "gemini", "openai", "anthropic")
        else "demo"
    )
    return ProvidersResponse(default_provider=default_prov, providers=providers)


def get_vision_provider(
    *,
    provider: ProviderName,
    model: str | None,
    api_key: str | None,
    settings: Settings,
) -> VisionProvider:
    if provider == "demo":
        return DemoVisionProvider()
    if provider == "gemini":
        key = (api_key or settings.gemini_api_key).strip()
        return GeminiVisionProvider(api_key=key, model=(model or settings.gemini_model).strip())
    if provider == "openai":
        key = (api_key or settings.openai_api_key).strip()
        return OpenAIVisionProvider(api_key=key, model=(model or settings.openai_model).strip())
    if provider == "anthropic":
        key = (api_key or settings.anthropic_api_key).strip()
        return AnthropicVisionProvider(api_key=key, model=(model or settings.anthropic_model).strip())
    raise ValueError(f"Unsupported vision provider: {provider}")
