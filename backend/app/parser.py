from __future__ import annotations

import re

from app.models import BeatItem, CharacterProfile

SUMMARY_HEADER_PATTERNS = (
    "summary",
    "story summary",
    "剧情简介",
    "故事简介",
    "剧情总结",
)

CHARACTER_HEADER_PATTERNS = (
    "character list",
    "characters",
    "character sheet",
    "cast",
    "角色信息",
    "角色列表",
    "角色表",
    "人物信息",
    "人物列表",
)

SCRIPT_HEADER_PATTERNS = (
    "audio script",
    "voice script",
    "tts script",
    "dialogue script",
    "script",
    "听觉脚本",
    "配音脚本",
    "配音文本",
)

_BEAT_HEADER_RE = re.compile(r"^\s*(?:\*{0,2})\s*beat\s+(\d+)\s*(?:\*{0,2})\s*$", re.IGNORECASE)
_SPEAKER_LINE_RE = re.compile(r"^\s*([A-Za-z][A-Za-z0-9_ \-']*|Narration)\s*:\s*(.+?)\s*$", re.IGNORECASE)
_CHARACTER_NAME_RE = re.compile(r"^\s*(?:\*{0,2})([A-Za-z][A-Za-z0-9_ \-']*)(?:\*{0,2})\s*$")
_GENDER_RE = re.compile(r"^\s*(?:[-*]\s+)?(?:\*{1,2})?gender(?:\*{1,2})?\s*:\s*(.+?)\s*$", re.IGNORECASE)
_AGE_RE = re.compile(r"^\s*(?:[-*]\s+)?(?:\*{1,2})?age(?:\*{1,2})?\s*:\s*(.+?)\s*$", re.IGNORECASE)


def _normalize_header(line: str) -> str:
    text = line.strip().strip("#").strip()
    text = re.sub(r"^\d+[\.\)]\s*", "", text)
    text = text.strip("*").strip()
    return text.lower()


def _strip_wrapping_quotes(value: str) -> str:
    text = value.strip()
    if len(text) >= 2 and text[0] == text[-1] and text[0] in {'"', "'"}:
        return text[1:-1].strip()
    return text


def _strip_markdown(value: str) -> str:
    text = value.strip()
    text = re.sub(r"^\s*[*-]\s+", "", text)
    text = text.strip()
    if text.startswith("**") and text.endswith("**") and len(text) >= 4:
        text = text[2:-2].strip()
    if text.startswith("*") and text.endswith("*") and len(text) >= 2:
        text = text[1:-1].strip()
    return text


def _normalize_name_key(value: str) -> str:
    text = _strip_markdown(value).strip().lower()
    text = re.sub(r"[^a-z0-9' -]+", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def _extract_age(value: str) -> int | None:
    raw = _strip_markdown(value).lower()
    direct_match = re.search(r"(\d{1,2})", raw)
    if direct_match and raw.isdigit():
        return int(direct_match.group(1))
    if re.search(r"early\s+(\d{2})s", raw):
        decade = int(re.search(r"early\s+(\d{2})s", raw).group(1))
        return decade + 2
    if re.search(r"mid\s+(\d{2})s", raw):
        decade = int(re.search(r"mid\s+(\d{2})s", raw).group(1))
        return decade + 5
    if re.search(r"late\s+(\d{2})s", raw):
        decade = int(re.search(r"late\s+(\d{2})s", raw).group(1))
        return decade + 8
    if re.search(r"(\d{2})s", raw):
        decade = int(re.search(r"(\d{2})s", raw).group(1))
        return decade + 5
    if direct_match:
        return int(direct_match.group(1))
    return None


def _build_character_alias_map(characters: dict[str, CharacterProfile]) -> dict[str, str]:
    candidates: dict[str, set[str]] = {}

    def add_alias(alias: str, canonical: str) -> None:
        key = _normalize_name_key(alias)
        if not key:
            return
        bucket = candidates.get(key)
        if bucket is None:
            candidates[key] = {canonical}
            return
        bucket.add(canonical)

    for canonical in characters:
        add_alias(canonical, canonical)
        tokens = canonical.split()
        for idx in range(1, len(tokens)):
            add_alias(" ".join(tokens[:idx]), canonical)

    return {alias: next(iter(names)) for alias, names in candidates.items() if len(names) == 1}


def _canonicalize_beat_speakers(characters: dict[str, CharacterProfile], beats: list[BeatItem]) -> None:
    if not characters:
        return
    alias_map = _build_character_alias_map(characters)
    for beat in beats:
        if beat.speaker == "Narration":
            continue
        canonical = alias_map.get(_normalize_name_key(beat.speaker))
        if canonical:
            beat.speaker = canonical


def split_sections(raw: str) -> tuple[list[str], list[str]]:
    lines = raw.splitlines()
    character_start = None
    script_start = None
    for idx, line in enumerate(lines):
        header = _normalize_header(line)
        if header in SUMMARY_HEADER_PATTERNS:
            continue
        if character_start is None and header in CHARACTER_HEADER_PATTERNS:
            character_start = idx
        if script_start is None and header in SCRIPT_HEADER_PATTERNS:
            script_start = idx

    if script_start is None:
        for idx, line in enumerate(lines):
            if _BEAT_HEADER_RE.match(_strip_markdown(line)):
                script_start = idx
                break

    if character_start is None:
        character_lines: list[str] = []
    else:
        end = script_start if script_start is not None and script_start > character_start else len(lines)
        character_lines = lines[character_start + 1 : end]

    script_lines = lines[script_start + 1 :] if script_start is not None else []
    if script_start is not None:
        if script_lines and not any(_BEAT_HEADER_RE.match(_strip_markdown(line)) for line in script_lines):
            script_lines = lines[script_start:]

    return character_lines, script_lines


def parse_character_list(raw: str) -> dict[str, CharacterProfile]:
    character_lines, _ = split_sections(raw)
    characters: dict[str, CharacterProfile] = {}
    current_name: str | None = None
    for line in character_lines:
        stripped = _strip_markdown(line)
        if not stripped:
            continue
        gender_match = _GENDER_RE.match(stripped)
        if gender_match and current_name:
            characters[current_name].gender = _strip_markdown(gender_match.group(1)).lower()
            continue
        age_match = _AGE_RE.match(stripped)
        if age_match and current_name:
            characters[current_name].age = _extract_age(age_match.group(1))
            continue
        name_match = _CHARACTER_NAME_RE.match(stripped)
        if name_match and ":" not in stripped:
            candidate = _strip_markdown(name_match.group(1))
            if candidate and _normalize_header(candidate) not in SCRIPT_HEADER_PATTERNS:
                current_name = candidate
                characters[current_name] = CharacterProfile(name=current_name)
    return characters


def parse_script_beats(raw: str) -> list[BeatItem]:
    _, script_lines = split_sections(raw)
    if not script_lines:
        script_lines = raw.splitlines()

    beats: list[BeatItem] = []
    current_beat: int | None = None
    buffer: list[str] = []

    def flush() -> None:
        nonlocal buffer, current_beat
        if current_beat is None or not buffer:
            buffer = []
            return
        speaker_line = " ".join(part.strip() for part in buffer if part.strip())
        speaker_line = _strip_markdown(speaker_line)
        match = _SPEAKER_LINE_RE.match(speaker_line)
        if not match:
            raise ValueError(f"Beat {current_beat} 格式不正确，请检查是否为 `角色名: 台词`")
        speaker = _strip_markdown(match.group(1).strip())
        text = _strip_wrapping_quotes(_strip_markdown(match.group(2)))
        beats.append(BeatItem(beat=current_beat, speaker=speaker, text=text))
        buffer = []

    for raw_line in script_lines:
        normalized = _strip_markdown(raw_line)
        beat_match = _BEAT_HEADER_RE.match(normalized)
        if beat_match:
            flush()
            current_beat = int(beat_match.group(1))
            continue
        if current_beat is None:
            continue
        if normalized:
            buffer.append(normalized)
    flush()
    if not beats:
        raise ValueError("未识别到 Beat 内容，请检查 Audio Script 是否包含 `Beat 1 / Beat 2` 这样的标题")
    return beats


def collect_characters(raw: str, beats: list[BeatItem]) -> dict[str, CharacterProfile]:
    characters = parse_character_list(raw)
    _canonicalize_beat_speakers(characters, beats)
    if "Narration" not in characters:
        characters["Narration"] = CharacterProfile(
            name="Narration",
            gender="female",
            age=24,
            is_narration=True,
        )
    for beat in beats:
        if beat.speaker not in characters:
            characters[beat.speaker] = CharacterProfile(name=beat.speaker)
    return characters
