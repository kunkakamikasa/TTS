from __future__ import annotations

from app.config_store import DEFAULT_FALLBACKS, DEFAULT_LABELS
from app.models import VoiceSlot


def list_voice_slots() -> list[VoiceSlot]:
    slots: list[VoiceSlot] = []
    for slot_id in sorted(DEFAULT_LABELS.keys()):
        gender, age_group = slot_id.split("_", 1)
        slots.append(
            VoiceSlot(
                id=slot_id,
                label=DEFAULT_LABELS[slot_id],
                gender=gender,
                age_group=age_group,
                fallback_voice_name=DEFAULT_FALLBACKS[slot_id],
                note=None,
            )
        )
    return slots
