from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time
import uuid
from datetime import datetime, timezone
from typing import Any
from urllib.parse import urlencode

import httpx

from app.models import VoiceLibraryItem
from app.settings import settings


LIST_SPEAKERS_ACTION = "ListSpeakers"
LIST_CACHE_TTL_SEC = 600
UNIDIRECTIONAL_SSE_URI = "/api/v3/tts/unidirectional/sse"
SUCCESS_CODES = {0, 20000000}
SSE_AUDIO_EVENT_NAMES = {"352", "TTSResponse"}
SSE_SESSION_FINISHED_EVENT_NAMES = {"152", "SessionFinished"}
SSE_SESSION_FAILED_EVENT_NAMES = {"153", "SessionFailed"}
LIST_CACHE: dict[tuple[str, ...], tuple[float, list[VoiceLibraryItem]]] = {}


def _normalize_gender(value: Any) -> str:
    raw = str(value or "").strip()
    lowered = raw.lower()
    if lowered in {"male", "boy"} or "男" in raw:
        return "male"
    if lowered in {"female", "girl"} or "女" in raw:
        return "female"
    return "neutral"


def _normalize_primary_language(value: Any) -> str:
    raw = str(value or "").strip().lower()
    if raw.startswith("en"):
        return "en"
    if raw.startswith("zh"):
        return "zh"
    return raw or "unknown"


def _extract_language_codes(languages: Any) -> list[str]:
    if not isinstance(languages, list):
        return []
    codes: list[str] = []
    seen: set[str] = set()
    for item in languages:
        if not isinstance(item, dict):
            continue
        code = str(item.get("Language") or "").strip().lower()
        if code and code not in seen:
            seen.add(code)
            codes.append(code)
    return codes


def _flatten_categories(categories: Any) -> list[str]:
    result: list[str] = []
    seen: set[str] = set()
    if not isinstance(categories, list):
        return result
    for item in categories:
        if isinstance(item, dict):
            nested = item.get("Categories")
            if isinstance(nested, list):
                for raw in nested:
                    value = str(raw or "").strip()
                    if value and value not in seen:
                        seen.add(value)
                        result.append(value)
            continue
        value = str(item or "").strip()
        if value and value not in seen:
            seen.add(value)
            result.append(value)
    return result


def _normalize_speaker_item(raw: Any) -> VoiceLibraryItem | None:
    item = raw if isinstance(raw, dict) else {}
    voice_id = str(item.get("VoiceType") or "").strip()
    if not voice_id:
        return None
    languages = _extract_language_codes(item.get("Languages"))
    language = _normalize_primary_language(languages[0] if languages else "")
    emotions = [
        str((emotion if isinstance(emotion, dict) else {}).get("Value") or "").strip()
        for emotion in (item.get("Emotions") or [])
        if str((emotion if isinstance(emotion, dict) else {}).get("Value") or "").strip()
    ]
    categories = _flatten_categories(item.get("Categories"))
    style_parts = [part for part in categories if part]
    return VoiceLibraryItem(
        provider="volcengine",
        voice_id=voice_id,
        voice_name=str(item.get("Name") or voice_id).strip() or voice_id,
        gender=_normalize_gender(item.get("Gender")),
        age=str(item.get("Age") or "").strip() or None,
        language=language,
        languages=languages,
        style=" / ".join(style_parts) or None,
        category=categories[0] if categories else None,
        emotions=emotions,
        resource_id=str(item.get("ResourceID") or "").strip() or None,
        recommended=False,
    )


def _sha256_hex(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _hmac_sha256(key: bytes, value: str) -> bytes:
    return hmac.new(key, value.encode("utf-8"), hashlib.sha256).digest()


def _build_list_speakers_headers(payload: str, *, action: str = LIST_SPEAKERS_ACTION) -> dict[str, str]:
    host = "open.volcengineapi.com"
    region = "cn-beijing"
    service = "speech_saas_prod"
    x_date = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    short_date = x_date[:8]
    content_sha256 = _sha256_hex(payload)
    canonical_query = urlencode({"Action": action, "Version": "2025-05-20"})
    canonical_headers = (
        f"host:{host}\n"
        f"x-content-sha256:{content_sha256}\n"
        f"x-date:{x_date}\n"
    )
    signed_headers = "host;x-content-sha256;x-date"
    canonical_request = (
        "POST\n"
        "/\n"
        f"{canonical_query}\n"
        f"{canonical_headers}\n"
        f"{signed_headers}\n"
        f"{content_sha256}"
    )
    credential_scope = f"{short_date}/{region}/{service}/request"
    string_to_sign = (
        "HMAC-SHA256\n"
        f"{x_date}\n"
        f"{credential_scope}\n"
        f"{_sha256_hex(canonical_request)}"
    )
    signing_secret = _hmac_sha256(settings.volc_secret_key.encode("utf-8"), short_date)
    signing_region = hmac.new(signing_secret, region.encode("utf-8"), hashlib.sha256).digest()
    signing_service = hmac.new(signing_region, service.encode("utf-8"), hashlib.sha256).digest()
    signing_key = hmac.new(signing_service, b"request", hashlib.sha256).digest()
    signature = hmac.new(signing_key, string_to_sign.encode("utf-8"), hashlib.sha256).hexdigest()
    authorization = (
        "HMAC-SHA256 "
        f"Credential={settings.volc_access_key}/{credential_scope}, "
        f"SignedHeaders={signed_headers}, "
        f"Signature={signature}"
    )
    return {
        "Authorization": authorization,
        "Content-Type": "application/json; charset=UTF-8",
        "Host": host,
        "X-Date": x_date,
        "X-Content-Sha256": content_sha256,
    }


async def list_volcengine_voices(*, resource_ids: list[str] | None = None, english_only: bool = False) -> list[VoiceLibraryItem]:
    if not settings.volc_access_key or not settings.volc_secret_key:
        raise RuntimeError("豆包音色列表查询凭证未配置")
    normalized_resource_ids = tuple(sorted({str(item or "").strip() for item in (resource_ids or [settings.volc_tts_resource_id]) if str(item or "").strip()}))
    cache_key = normalized_resource_ids
    cached = LIST_CACHE.get(cache_key)
    if cached and cached[0] > time.time():
        items = list(cached[1])
        if english_only:
            return [item for item in items if item.language == "en" or "en" in item.languages]
        return items

    host = "open.volcengineapi.com"
    timeout = httpx.Timeout(float(settings.volc_tts_timeout_sec or 180))
    page = 1
    limit = 100
    total = None
    normalized: list[VoiceLibraryItem] = []
    seen_voice_ids: set[str] = set()
    async with httpx.AsyncClient(timeout=timeout) as client:
      while True:
        payload_dict = {
            "ResourceIDs": list(cache_key),
            "Page": page,
            "Limit": limit,
        }
        payload = json.dumps(payload_dict, ensure_ascii=False)
        headers = _build_list_speakers_headers(payload)
        response = await client.post(
            f"https://{host}/?{urlencode({'Action': LIST_SPEAKERS_ACTION, 'Version': '2025-05-20'})}",
            content=payload.encode("utf-8"),
            headers=headers,
        )
        response.raise_for_status()
        data = response.json()
        result = data.get("Result") if isinstance(data, dict) else None
        if not isinstance(result, dict):
            raise RuntimeError("豆包音色列表响应格式非法")
        if total is None:
            try:
                total = int(result.get("Total") or 0)
            except (TypeError, ValueError):
                total = 0
        page_items = result.get("Speakers") or []
        page_count = 0
        for raw in page_items:
            item = _normalize_speaker_item(raw)
            if item is None:
                continue
            if item.voice_id in seen_voice_ids:
                continue
            seen_voice_ids.add(item.voice_id)
            normalized.append(item)
            page_count += 1
        if page_count < limit or (total is not None and len(normalized) >= total):
            break
        page += 1
    LIST_CACHE[cache_key] = (time.time() + LIST_CACHE_TTL_SEC, normalized)
    if english_only:
        return [item for item in normalized if item.language == "en" or "en" in item.languages]
    return normalized


def _normalize_output_format(value: Any) -> str:
    raw = str(value or settings.volc_tts_default_audio_format or "mp3").strip().lower()
    return raw if raw in {"mp3", "ogg_opus", "ogg", "pcm", "wav"} else "mp3"


def _normalize_sample_rate(value: Any) -> int:
    try:
        resolved = int(value) if value is not None else int(settings.volc_tts_default_sample_rate or 24000)
    except (TypeError, ValueError):
        resolved = int(settings.volc_tts_default_sample_rate or 24000)
    return max(8000, min(resolved, 48000))


def _normalize_speech_rate(value: float | int | None) -> int | None:
    if value is None or value == "":
        return None
    try:
        resolved = int(round(float(value)))
    except (TypeError, ValueError):
        return None
    return max(-50, min(resolved, 100))


def _normalize_loudness_rate(value: float | None) -> int | None:
    if value is None:
        return None
    try:
        resolved = float(value)
    except (TypeError, ValueError):
        return None
    if resolved >= 0:
        mapped = round(resolved * 10)
    else:
        mapped = round(resolved * 5)
    return max(-50, min(int(mapped), 100))


def _extract_error_message(event_name: str | None, payload: Any) -> str | None:
    data = payload if isinstance(payload, dict) else {}
    try:
        code = int(data.get("code")) if data.get("code") is not None else None
    except (TypeError, ValueError):
        code = None
    normalized_event_name = str(event_name or "").strip()
    if code is not None and code not in SUCCESS_CODES:
        message = str(data.get("message") or data.get("status_text") or data.get("error") or "").strip()
        return f"豆包 TTS 失败: {message or code}"
    if normalized_event_name in SSE_SESSION_FAILED_EVENT_NAMES or normalized_event_name.lower() == "error":
        message = str(data.get("message") or data.get("error") or "").strip()
        return f"豆包 TTS 失败: {message or 'unknown error'}"
    return None


def _dispatch_event(event_name: str | None, raw_data: list[str], audio_chunks: list[bytes], meta: dict[str, Any]) -> None:
    if not raw_data:
        return
    payload_text = "\n".join(raw_data).strip()
    if not payload_text:
        return
    payload = json.loads(payload_text)
    error_message = _extract_error_message(event_name, payload)
    if error_message:
        raise RuntimeError(error_message)
    if isinstance(payload, dict) and str(event_name or "").strip() in SSE_AUDIO_EVENT_NAMES:
        data = payload.get("data")
        if isinstance(data, str) and data.strip():
            audio_chunks.append(base64.b64decode(data))
            meta["chunks"] = int(meta.get("chunks") or 0) + 1


async def synthesize_volcengine(
    *,
    text: str,
    speaker: str,
    resource_id: str | None = None,
    speech_rate: float | int | None = None,
    volume: float | None = None,
    output_format: str | None = None,
    sample_rate: int | None = None,
) -> tuple[bytes, str]:
    if not settings.volc_tts_app_id or not settings.volc_tts_access_token or not (resource_id or settings.volc_tts_resource_id):
        raise RuntimeError("豆包 TTS 凭证未配置")
    normalized_format = _normalize_output_format(output_format)
    normalized_sample_rate = _normalize_sample_rate(sample_rate)
    payload: dict[str, Any] = {
        "user": {"uid": uuid.uuid4().hex},
        "event": 100,
        "namespace": "BidirectionalTTS",
        "req_params": {
            "text": text.strip(),
            "speaker": speaker,
            "audio_params": {
                "format": normalized_format,
                "sample_rate": normalized_sample_rate,
            },
        },
    }
    normalized_speech_rate = _normalize_speech_rate(speech_rate)
    normalized_volume = _normalize_loudness_rate(volume)
    if normalized_speech_rate is not None:
        payload["req_params"]["audio_params"]["speech_rate"] = normalized_speech_rate
    if normalized_volume is not None:
        payload["req_params"]["audio_params"]["loudness_rate"] = normalized_volume

    headers = {
        "Accept": "text/event-stream",
        "Content-Type": "application/json",
        "X-Api-App-Key": settings.volc_tts_app_id,
        "X-Api-Access-Key": settings.volc_tts_access_token,
        "X-Api-Resource-Id": resource_id or settings.volc_tts_resource_id,
        "X-Api-Request-Id": uuid.uuid4().hex,
        "X-Api-Sequence": "-1",
    }
    url = f"{settings.volc_tts_endpoint.rstrip('/')}{UNIDIRECTIONAL_SSE_URI}"
    timeout = httpx.Timeout(settings.volc_tts_timeout_sec)
    audio_chunks: list[bytes] = []
    meta: dict[str, Any] = {"chunks": 0}
    async with httpx.AsyncClient(timeout=timeout) as client:
        async with client.stream("POST", url, json=payload, headers=headers) as response:
            response.raise_for_status()
            current_event: str | None = None
            current_data: list[str] = []
            async for line in response.aiter_lines():
                stripped = line.rstrip("\r")
                if stripped == "":
                    _dispatch_event(current_event, current_data, audio_chunks, meta)
                    if current_event in SSE_SESSION_FINISHED_EVENT_NAMES:
                        break
                    current_event = None
                    current_data = []
                    continue
                if stripped.startswith("event:"):
                    current_event = stripped.partition(":")[2].strip() or None
                    continue
                if stripped.startswith("data:"):
                    current_data.append(stripped.partition(":")[2].strip())
            if current_data:
                _dispatch_event(current_event, current_data, audio_chunks, meta)
    if not audio_chunks:
        raise RuntimeError("豆包未返回音频")
    return b"".join(audio_chunks), "audio/mpeg"
