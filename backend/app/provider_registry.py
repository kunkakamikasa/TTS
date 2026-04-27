from __future__ import annotations

from app.config_store import config_store
from app.models import TtsProviderConfig


def get_provider_config(provider_id: str) -> TtsProviderConfig | None:
    config = config_store.get_config()
    for provider in config.providers:
        if provider.id == provider_id:
            return provider
    return None


def get_default_provider() -> TtsProviderConfig:
    config = config_store.get_config()
    for provider in config.providers:
        if provider.is_default:
            return provider
    return config.providers[0]
