from __future__ import annotations

import re

from app.models import BgmCategory


_BASE_PROMPT_PARTS = [
    "Create instrumental background music for a short-form drama or social video.",
    "Instrumental only, no vocals, no lyrics, no spoken words, no choir.",
    "Keep the arrangement supportive for dialogue and voice-over, with a clear emotional hook in the first 3 seconds.",
    "Modern cinematic production, concise structure, polished mix, and a clean ending suitable for editing.",
    "Avoid imitating any famous copyrighted melody, song structure, or recognizable motif.",
]

_CATEGORY_DEFINITIONS: list[dict[str, object]] = [
    {
        "id": "suspense",
        "label": "惊悚悬疑",
        "description": "适合跟踪、秘密揭露、危险逼近、反转前夕。",
        "use_cases": ["夜路跟踪", "门后异响", "秘密文件", "反派现身"],
        "tempo_hint": "85-105 BPM",
        "energy_hint": "中",
        "prompt_focus": [
            "dark cinematic suspense",
            "low drones",
            "ticking percussion",
            "eerie textures",
            "restrained strings",
        ],
    },
    {
        "id": "tension",
        "label": "紧张压迫",
        "description": "适合争执、审讯、对峙、倒计时、压迫感场面。",
        "use_cases": ["法庭对峙", "争吵升级", "倒计时", "真相逼问"],
        "tempo_hint": "95-120 BPM",
        "energy_hint": "中高",
        "prompt_focus": [
            "urgent tension underscore",
            "heartbeat pulse",
            "staccato strings",
            "rising pressure",
            "unresolved tension",
        ],
    },
    {
        "id": "action",
        "label": "刺激动作",
        "description": "适合追逐、打斗、逃跑、爆点推进的高燃片段。",
        "use_cases": ["追车", "追逐逃跑", "冲突爆发", "营救反击"],
        "tempo_hint": "120-145 BPM",
        "energy_hint": "高",
        "prompt_focus": [
            "hybrid action cue",
            "aggressive percussion",
            "fast pulse",
            "brass hits",
            "cinematic risers",
        ],
    },
    {
        "id": "energetic",
        "label": "动感节奏",
        "description": "适合快剪、爽点、成长逆袭、节奏型短视频。",
        "use_cases": ["换装快剪", "爽点 montage", "逆袭出场", "职场节奏"],
        "tempo_hint": "110-135 BPM",
        "energy_hint": "高",
        "prompt_focus": [
            "modern energetic rhythm",
            "punchy drums",
            "electronic pulse",
            "forward momentum",
            "catchy but not distracting",
        ],
    },
    {
        "id": "epic",
        "label": "史诗高燃",
        "description": "适合逆袭、胜利、重大揭晓、情绪顶峰时刻。",
        "use_cases": ["逆袭翻盘", "高光登场", "大结局升华", "荣耀时刻"],
        "tempo_hint": "100-130 BPM",
        "energy_hint": "高",
        "prompt_focus": [
            "epic heroic rise",
            "hybrid orchestra",
            "big drums",
            "wide strings",
            "triumphant climax",
        ],
    },
    {
        "id": "mystery",
        "label": "神秘调查",
        "description": "适合铺线索、推理、试探、未知人物出场。",
        "use_cases": ["调查线索", "偷听观察", "试探谈判", "神秘人出现"],
        "tempo_hint": "70-95 BPM",
        "energy_hint": "低中",
        "prompt_focus": [
            "mysterious investigative underscore",
            "minimal piano",
            "ambient textures",
            "soft pulse",
            "subtle curiosity",
        ],
    },
    {
        "id": "tender",
        "label": "柔情抒情",
        "description": "适合安静对话、内心独白、关系推进、温柔陪伴。",
        "use_cases": ["夜聊", "回忆独白", "照顾陪伴", "细腻情绪"],
        "tempo_hint": "60-85 BPM",
        "energy_hint": "低",
        "prompt_focus": [
            "tender emotional underscore",
            "warm piano",
            "soft strings",
            "intimate and gentle",
            "subtle crescendos",
        ],
    },
    {
        "id": "sweet",
        "label": "甜蜜恋爱",
        "description": "适合心动、暧昧、初遇、撒糖、浪漫互动。",
        "use_cases": ["初遇心动", "牵手对视", "甜蜜互动", "恋爱 montage"],
        "tempo_hint": "72-95 BPM",
        "energy_hint": "低中",
        "prompt_focus": [
            "sweet romantic cue",
            "bright piano",
            "light strings",
            "dreamy sparkle",
            "heart-fluttering warmth",
        ],
    },
    {
        "id": "sentimental",
        "label": "感动温情",
        "description": "适合和解、亲情、友情、触动人心的情感段落。",
        "use_cases": ["重逢", "和解", "亲情时刻", "感动揭晓"],
        "tempo_hint": "65-90 BPM",
        "energy_hint": "低中",
        "prompt_focus": [
            "heartfelt sentimental underscore",
            "piano and cello",
            "warm strings",
            "bittersweet emotion",
            "human and moving",
        ],
    },
    {
        "id": "heartbreak",
        "label": "伤感虐心",
        "description": "适合分手、误会、遗憾、低谷、自我崩塌场面。",
        "use_cases": ["分离告别", "误会爆发", "失落独处", "虐心回忆"],
        "tempo_hint": "55-80 BPM",
        "energy_hint": "低",
        "prompt_focus": [
            "sad heartbreak underscore",
            "melancholy piano",
            "slow strings",
            "aching restraint",
            "reflective atmosphere",
        ],
    },
    {
        "id": "healing",
        "label": "希望治愈",
        "description": "适合恢复、释怀、重新开始、温暖积极的结尾。",
        "use_cases": ["重新振作", "释怀", "朝阳结尾", "温暖希望"],
        "tempo_hint": "75-105 BPM",
        "energy_hint": "低中",
        "prompt_focus": [
            "hopeful healing background music",
            "airy piano",
            "acoustic guitar",
            "soft pads",
            "uplifting warmth",
        ],
    },
    {
        "id": "light",
        "label": "轻松喜剧",
        "description": "适合搞笑、反差、轻松日常、小机灵和可爱桥段。",
        "use_cases": ["误会喜剧", "轻松日常", "反差萌", "可爱互动"],
        "tempo_hint": "95-120 BPM",
        "energy_hint": "中",
        "prompt_focus": [
            "light playful cue",
            "pizzicato strings",
            "marimba",
            "breezy rhythm",
            "mischievous charm",
        ],
    },
    {
        "id": "underscore",
        "label": "对白铺底",
        "description": "适合旁白、对白密集段落、信息说明、情绪轻铺底。",
        "use_cases": ["旁白说明", "长对白", "采访感", "信息铺陈"],
        "tempo_hint": "60-90 BPM",
        "energy_hint": "低",
        "prompt_focus": [
            "subtle dialogue-friendly underscore",
            "minimal motif",
            "soft pads",
            "light pulse",
            "leave space for narration",
        ],
    },
]

_CATEGORY_MAP = {item["id"]: item for item in _CATEGORY_DEFINITIONS}


def _collapse_prompt(parts: list[str]) -> str:
    text = " ".join(part.strip() for part in parts if part and str(part).strip())
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) <= 1024:
        return text
    return text[:1021].rstrip() + "..."


def get_bgm_category(category_id: str) -> dict[str, object] | None:
    return _CATEGORY_MAP.get(category_id)


def list_bgm_categories() -> list[BgmCategory]:
    categories: list[BgmCategory] = []
    for item in _CATEGORY_DEFINITIONS:
        preview_prompt = build_bgm_prompt(str(item["id"]))
        categories.append(
            BgmCategory(
                id=str(item["id"]),
                label=str(item["label"]),
                description=str(item["description"]),
                use_cases=[str(value) for value in item.get("use_cases", [])],
                prompt_focus=[str(value) for value in item.get("prompt_focus", [])],
                tempo_hint=str(item["tempo_hint"]) if item.get("tempo_hint") else None,
                energy_hint=str(item["energy_hint"]) if item.get("energy_hint") else None,
                preview_prompt=preview_prompt,
            )
        )
    return categories


def build_bgm_prompt(category_id: str, scene_description: str | None = None, prompt_extra: str | None = None) -> str:
    category = get_bgm_category(category_id)
    if category is None:
        raise KeyError(category_id)

    prompt_parts = list(_BASE_PROMPT_PARTS)
    prompt_parts.append(
        "The cue should feel suitable for short-form vertical storytelling on YouTube Shorts or TikTok, ideally fitting a 45-90 second scene."
    )
    prompt_parts.append(
        f"Core mood and style: {', '.join(str(value) for value in category.get('prompt_focus', []))}."
    )
    if category.get("tempo_hint"):
        prompt_parts.append(f"Suggested tempo: {category['tempo_hint']}.")
    if scene_description and scene_description.strip():
        prompt_parts.append(f"Scene context: {scene_description.strip()}.")
    if prompt_extra and prompt_extra.strip():
        prompt_parts.append(f"Extra direction: {prompt_extra.strip()}.")
    return _collapse_prompt(prompt_parts)


def build_bgm_title(category_id: str, title: str | None = None, scene_description: str | None = None) -> str:
    if title and title.strip():
        return title.strip()
    category = get_bgm_category(category_id)
    label = str(category["label"]) if category else "BGM"
    if scene_description and scene_description.strip():
        cleaned = re.sub(r"\s+", " ", scene_description.strip())
        return f"{label} · {cleaned[:18]}"
    return label
