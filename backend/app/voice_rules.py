from __future__ import annotations

from app.models import BeatItem, CharacterProfile, DramaBinding, VoiceRuleConfig


ROMANCE_TAGS = {"romantic tension", "dominance", "ceo romance"}
DEFAULT_NARRATION_SLOT_ID = "female_young"
AGE_GROUP_LABELS = {
    "teen": "13-17",
    "young": "18-29",
    "middle": "30-49",
    "old": "50+",
}


def normalize_gender(value: str | None) -> str:
    raw = str(value or "").strip().lower()
    if raw in {"male", "man", "boy", "m"}:
        return "male"
    if raw in {"female", "woman", "girl", "f"}:
        return "female"
    return "female"


def age_group(age: int | None) -> str:
    if age is None:
        return "young"
    if 13 <= age <= 17:
        return "teen"
    if 18 <= age <= 29:
        return "young"
    if 30 <= age <= 49:
        return "middle"
    return "old"


def assign_slot_id(character: CharacterProfile, content_tags: list[str], rules: VoiceRuleConfig) -> str:
    gender = normalize_gender(character.gender)
    group = age_group(character.age)
    normalized_tags = {item.strip().lower() for item in content_tags}
    if rules.romance_male_min_young and gender == "male" and group == "teen" and normalized_tags.intersection(ROMANCE_TAGS):
        group = "young"
    return f"{gender}_{group}"


def pick_primary_character_name(characters: dict[str, CharacterProfile], beats: list[BeatItem]) -> str | None:
    for name, character in characters.items():
        if character.is_narration or name == "Narration":
            continue
        return name
    speaking_names = [beat.speaker for beat in beats if beat.speaker != "Narration"]
    if not speaking_names:
        return None
    return speaking_names[0]


def resolve_narration_slot_id(
    characters: dict[str, CharacterProfile],
    beats: list[BeatItem],
    content_tags: list[str],
    rules: VoiceRuleConfig,
) -> str:
    primary_name = pick_primary_character_name(characters, beats)
    if primary_name and primary_name in characters:
        return assign_slot_id(characters[primary_name], content_tags, rules)
    return DEFAULT_NARRATION_SLOT_ID


def binding_matches_slot(binding: DramaBinding | None, slot_id: str) -> bool:
    if binding is None:
        return False
    return binding.slot_id == slot_id
