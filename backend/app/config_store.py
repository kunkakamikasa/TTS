from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path
from typing import Any

from app.models import TtsConfigResponse, TtsDefaultsConfig, TtsProviderConfig, VoicePool, VoiceRuleConfig
from app.settings import settings


DEFAULT_FALLBACKS = {
    "male_teen": "Junior",
    "male_young": "Daniel",
    "male_middle": "Reed (英语（美国）)",
    "male_old": "Grandpa (英语（美国）)",
    "female_teen": "Flo (英语（美国）)",
    "female_young": "Samantha",
    "female_middle": "Karen",
    "female_old": "Grandma (英语（美国）)",
}

DEFAULT_LABELS = {
    "male_teen": "男声 Teen",
    "male_young": "男声 Young",
    "male_middle": "男声 Middle",
    "male_old": "男声 Old",
    "female_teen": "女声 Teen",
    "female_young": "女声 Young",
    "female_middle": "女声 Middle",
    "female_old": "女声 Old",
}


def _normalize_provider_id(value: str | None) -> str:
    provider_id = str(value or "").strip().lower()
    if provider_id == "eventlab":
        return "elevenlabs"
    return provider_id or "volcengine"


def _default_pool_item(pool_item_id: str, voice_id: str, voice_name: str, provider: str = "volcengine") -> dict[str, Any]:
    return {
        "pool_item_id": pool_item_id,
        "provider": _normalize_provider_id(provider),
        "voice_id": voice_id,
        "voice_name": voice_name,
        "resource_id": settings.volc_tts_resource_id or "seed-tts-1.0",
        "speech_rate": None,
        "volume": None,
        "enabled": True,
        "note": None,
    }


DEFAULT_POOL_ITEMS: dict[str, list[dict[str, Any]]] = {
    "male_teen": [
        _default_pool_item("male_teen_1", "ICL_en_male_kevin2_tob", "Kevin McCallister"),
        _default_pool_item("male_teen_2", "ICL_en_male_aussie_v1_tob", "Ethan"),
    ],
    "male_young": [
        _default_pool_item("male_young_1", "en_male_corey_emo_v2_mars_bigtts", "Corey"),
        _default_pool_item("male_young_2", "en_male_glen_emo_v2_mars_bigtts", "Glen"),
        _default_pool_item("male_young_3", "en_male_jackson_mars_bigtts", "Jackson"),
        _default_pool_item("male_young_4", "en_male_charlie_conversation_wvae_bigtts", "Owen"),
        _default_pool_item("male_young_5", "ICL_en_male_michael_tob", "Michael"),
        _default_pool_item("male_young_6", "ICL_en_male_zayne_tob", "Zayne"),
    ],
    "male_middle": [
        _default_pool_item("male_middle_1", "en_male_sylus_emo_v2_mars_bigtts", "Sylus"),
        _default_pool_item("male_middle_2", "en_male_adam_mars_bigtts", "Adam"),
        _default_pool_item("male_middle_3", "en_male_bruce_moon_bigtts", "Bruce"),
        _default_pool_item("male_middle_4", "zh_male_jieshuonansheng_mars_bigtts", "Morgan"),
        _default_pool_item("male_middle_5", "en_male_dave_moon_bigtts", "Dave"),
    ],
    "male_old": [
        _default_pool_item("male_old_1", "ICL_en_male_cc_penny_v1_tob", "Clown Man"),
        _default_pool_item("male_old_2", "zh_male_jieshuonansheng_mars_bigtts", "Morgan"),
    ],
    "female_teen": [
        _default_pool_item("female_teen_1", "zh_female_mengyatou_mars_bigtts", "Cutey"),
        _default_pool_item("female_teen_2", "en_female_daisy_moon_bigtts", "Delicate Girl"),
    ],
    "female_young": [
        _default_pool_item("female_young_1", "en_female_lauren_moon_bigtts", "Lauren"),
        _default_pool_item("female_young_2", "en_female_skye_emo_v2_mars_bigtts", "Serena"),
        _default_pool_item("female_young_3", "en_female_candice_emo_v2_mars_bigtts", "Candice"),
        _default_pool_item("female_young_4", "en_female_amanda_mars_bigtts", "Amanda"),
        _default_pool_item("female_young_5", "en_female_dacey_conversation_wvae_bigtts", "Daisy"),
        _default_pool_item("female_young_6", "zh_female_sophie_conversation_wvae_bigtts", "Sophie"),
        _default_pool_item("female_young_7", "en_female_sarah_new_conversation_wvae_bigtts", "Luna"),
    ],
    "female_middle": [
        _default_pool_item("female_middle_1", "en_female_anna_mars_bigtts", "Anna"),
        _default_pool_item("female_middle_2", "zh_female_jitangmeimei_mars_bigtts", "Hope"),
        _default_pool_item("female_middle_3", "en_female_onez_moon_bigtts", "Onez"),
        _default_pool_item("female_middle_4", "en_female_sarah_mars_bigtts", "Sarah"),
    ],
    "female_old": [
        _default_pool_item("female_old_1", "en_female_onez_moon_bigtts", "Onez"),
        _default_pool_item("female_old_2", "zh_female_jitangmeimei_mars_bigtts", "Hope"),
    ],
}

DEFAULT_CONFIG = {
    "providers": [
        {
            "id": "volcengine",
            "label": "豆包 TTS",
            "enabled": True,
            "is_default": True,
            "endpoint": settings.volc_tts_endpoint,
            "resource_id": settings.volc_tts_resource_id or "seed-tts-1.0",
            "model_name": "seed-tts-1.0",
            "description": "当前先接豆包英文音色池",
            "supports_voice_listing": True,
            "supports_preview": True,
            "price_per_1k_chars": 0.0,
        },
        {
            "id": "elevenlabs",
            "label": "ElevenLabs",
            "enabled": False,
            "is_default": False,
            "endpoint": None,
            "resource_id": None,
            "model_name": None,
            "description": "预留第二服务商",
            "supports_voice_listing": False,
            "supports_preview": False,
            "price_per_1k_chars": 0.0,
        },
    ],
    "defaults": {
        "speech_rate": None,
    },
    "rules": {
        "romance_male_min_young": True,
    },
    "voice_pools": {
        slot_id: {
            "slot_id": slot_id,
            "label": DEFAULT_LABELS[slot_id],
            "gender": slot_id.split("_", 1)[0],
            "age_group": slot_id.split("_", 1)[1],
            "fallback_voice_name": DEFAULT_FALLBACKS[slot_id],
            "note": None,
            "items": deepcopy(DEFAULT_POOL_ITEMS.get(slot_id, [])),
        }
        for slot_id in DEFAULT_FALLBACKS
    },
}


class ConfigStore:
    def __init__(self, path: Path) -> None:
        self.path = path
        if not self.path.exists():
            self.save_raw(DEFAULT_CONFIG)
        else:
            migrated = self._normalize_payload(self.load_raw())
            self.save_raw(migrated)

    def load_raw(self) -> dict[str, Any]:
        try:
            return json.loads(self.path.read_text(encoding="utf-8"))
        except Exception:
            self.save_raw(DEFAULT_CONFIG)
            return deepcopy(DEFAULT_CONFIG)

    def save_raw(self, payload: dict[str, Any]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    def _normalize_payload(self, payload: dict[str, Any]) -> dict[str, Any]:
        source = deepcopy(payload or {})
        normalized = deepcopy(DEFAULT_CONFIG)
        if source.get("providers"):
            providers: list[dict[str, Any]] = []
            for item in source["providers"]:
                provider = deepcopy(item)
                provider["id"] = _normalize_provider_id(provider.get("id"))
                if provider["id"] == "elevenlabs":
                    provider["label"] = "ElevenLabs"
                providers.append(provider)
            normalized["providers"] = providers
        if source.get("defaults"):
            normalized["defaults"].update(source["defaults"])
        if source.get("rules"):
            normalized["rules"].update(source["rules"])

        if source.get("voice_pools"):
            for slot_id, value in source["voice_pools"].items():
                if slot_id in normalized["voice_pools"]:
                    normalized["voice_pools"][slot_id].update({k: v for k, v in value.items() if k != "items"})
                    if isinstance(value.get("items"), list):
                        normalized_items: list[dict[str, Any]] = []
                        for item in value["items"]:
                            pool_item = deepcopy(item)
                            pool_item["provider"] = _normalize_provider_id(pool_item.get("provider"))
                            normalized_items.append(pool_item)
                        normalized["voice_pools"][slot_id]["items"] = normalized_items
        elif source.get("slot_assignments"):
            for slot_id, value in source["slot_assignments"].items():
                if slot_id not in normalized["voice_pools"]:
                    continue
                pool = normalized["voice_pools"][slot_id]
                pool["note"] = value.get("note")
                if value.get("voice_id"):
                    pool["items"] = [
                        {
                            "pool_item_id": f"{slot_id}_migrated_1",
                            "provider": _normalize_provider_id(value.get("provider") or "volcengine"),
                            "voice_id": value["voice_id"],
                            "voice_name": value.get("voice_name"),
                            "resource_id": value.get("resource_id") or settings.volc_tts_resource_id or "seed-tts-1.0",
                            "speech_rate": value.get("speech_rate"),
                            "volume": value.get("volume"),
                            "enabled": True,
                            "note": value.get("note"),
                        }
                    ]

        return normalized

    def get_config(self) -> TtsConfigResponse:
        payload = self._normalize_payload(self.load_raw())
        return TtsConfigResponse(
            providers=[TtsProviderConfig.model_validate(item) for item in payload.get("providers", [])],
            defaults=TtsDefaultsConfig.model_validate(payload.get("defaults", {})),
            rules=VoiceRuleConfig.model_validate(payload.get("rules", {})),
            voice_pools={
                slot_id: VoicePool.model_validate(value)
                for slot_id, value in (payload.get("voice_pools") or {}).items()
            },
        )

    def update_config(self, config: TtsConfigResponse) -> TtsConfigResponse:
        payload = config.model_dump(mode="json")
        self.save_raw(self._normalize_payload(payload))
        return self.get_config()


config_store = ConfigStore(settings.tts_config_path)
