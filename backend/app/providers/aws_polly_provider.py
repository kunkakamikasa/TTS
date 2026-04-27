from __future__ import annotations

import asyncio
import hashlib
import hmac
import io
import json
import re
import wave
from datetime import datetime, timezone
from typing import Any
from xml.sax.saxutils import escape

import httpx

from app.settings import settings


SERVICE = "polly"
ALGORITHM = "AWS4-HMAC-SHA256"
CONTENT_TYPE = "application/json"
DEFAULT_SAMPLE_RATE = 16000
TEXT_LIMIT = 2500


def _resolve_region() -> str:
    return settings.aws_region or settings.aws_polly_region or settings.aws_default_region


def _sha256_hex(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _hmac_sha256(key: bytes, msg: str) -> bytes:
    return hmac.new(key, msg.encode("utf-8"), hashlib.sha256).digest()


def _get_signature_key(secret_key: str, date_stamp: str, region: str) -> bytes:
    k_date = _hmac_sha256(("AWS4" + secret_key).encode("utf-8"), date_stamp)
    k_region = hmac.new(k_date, region.encode("utf-8"), hashlib.sha256).digest()
    k_service = hmac.new(k_region, SERVICE.encode("utf-8"), hashlib.sha256).digest()
    return hmac.new(k_service, b"aws4_request", hashlib.sha256).digest()


def _build_ssml(text: str, *, speed: float = 1.0, volume: float | None = None) -> str:
    escaped = escape(text.strip())
    rate = max(50, min(int(round(float(speed) * 100)), 200))
    resolved_volume = 0.0 if volume is None else max(-10.0, min(float(volume), 10.0))
    volume_db = "0dB" if resolved_volume == 0 else f"{resolved_volume:+g}dB"
    return f"<speak><prosody rate=\"{rate}%\" volume=\"{volume_db}\">{escaped}</prosody></speak>"


def _split_text_by_limit(text: str) -> list[str]:
    normalized = re.sub(r"[\r\n]+", "\n", text.strip())
    if not normalized:
        return []
    parts = re.split(r"(?<=[。！？；\.\!\?;\n])", normalized)
    segments: list[str] = []
    current = ""
    for part in parts:
        if not part:
            continue
        if len(part) > TEXT_LIMIT:
            if current:
                segments.append(current)
                current = ""
            for start in range(0, len(part), TEXT_LIMIT):
                segments.append(part[start : start + TEXT_LIMIT])
            continue
        if current and len(current) + len(part) > TEXT_LIMIT:
            segments.append(current)
            current = part
        else:
            current += part
    if current:
        segments.append(current)
    return [segment.strip() for segment in segments if segment.strip()]


def _build_headers(payload: str, *, region: str, endpoint: str, amz_date: str, date_stamp: str) -> dict[str, str]:
    credential_scope = f"{date_stamp}/{region}/{SERVICE}/aws4_request"
    payload_hash = _sha256_hex(payload)
    canonical_headers = (
        f"content-type:{CONTENT_TYPE}\n"
        f"host:{endpoint}\n"
        f"x-amz-content-sha256:{payload_hash}\n"
        f"x-amz-date:{amz_date}\n"
    )
    signed_headers = "content-type;host;x-amz-content-sha256;x-amz-date"
    canonical_request = "\n".join([
        "POST",
        "/v1/speech",
        "",
        canonical_headers,
        signed_headers,
        payload_hash,
    ])
    string_to_sign = "\n".join([
        ALGORITHM,
        amz_date,
        credential_scope,
        hashlib.sha256(canonical_request.encode("utf-8")).hexdigest(),
    ])
    signature_key = _get_signature_key(settings.aws_secret_access_key, date_stamp, region)
    signature = hmac.new(signature_key, string_to_sign.encode("utf-8"), hashlib.sha256).hexdigest()
    authorization = (
        f"{ALGORITHM} Credential={settings.aws_access_key_id}/{credential_scope}, "
        f"SignedHeaders={signed_headers}, Signature={signature}"
    )
    return {
        "Authorization": authorization,
        "Content-Type": CONTENT_TYPE,
        "Host": endpoint,
        "X-Amz-Content-Sha256": payload_hash,
        "X-Amz-Date": amz_date,
    }


def _merge_pcm_segments_to_wav(chunks: list[bytes], *, sample_rate: int = DEFAULT_SAMPLE_RATE) -> bytes:
    sample_width = 2
    channels = 1
    silence_frames = int(sample_rate * 0.05)
    silence = b"\x00" * silence_frames * channels * sample_width
    merged = io.BytesIO()
    with wave.open(merged, "wb") as wav_writer:
        wav_writer.setnchannels(channels)
        wav_writer.setsampwidth(sample_width)
        wav_writer.setframerate(sample_rate)
        for index, chunk in enumerate(chunks):
            wav_writer.writeframes(chunk)
            if index < len(chunks) - 1:
                wav_writer.writeframes(silence)
    return merged.getvalue()


async def synthesize_aws_polly(
    *,
    text: str,
    voice_id: str,
    engine: str | None = None,
    speed: float = 1.0,
    volume: float | None = None,
) -> tuple[bytes, str]:
    region = _resolve_region()
    if not region or not settings.aws_access_key_id or not settings.aws_secret_access_key:
        raise RuntimeError("AWS Polly credentials not configured")
    resolved_engine = engine or settings.aws_polly_engine or "generative"
    endpoint = settings.aws_polly_endpoint or f"polly.{region}.amazonaws.com"
    timeout = httpx.Timeout(settings.aws_polly_timeout_sec)
    chunks: list[bytes] = []
    async with httpx.AsyncClient(timeout=timeout) as client:
        for segment in _split_text_by_limit(text):
            payload = json.dumps(
                {
                    "Engine": resolved_engine,
                    "OutputFormat": "pcm",
                    "SampleRate": str(DEFAULT_SAMPLE_RATE),
                    "Text": _build_ssml(segment, speed=speed, volume=volume),
                    "TextType": "ssml",
                    "VoiceId": voice_id,
                },
                ensure_ascii=False,
            )
            now = datetime.now(timezone.utc)
            amz_date = now.strftime("%Y%m%dT%H%M%SZ")
            date_stamp = now.strftime("%Y%m%d")
            headers = _build_headers(payload, region=region, endpoint=endpoint, amz_date=amz_date, date_stamp=date_stamp)
            response = await client.post(
                f"https://{endpoint}/v1/speech",
                content=payload.encode("utf-8"),
                headers=headers,
            )
            response.raise_for_status()
            chunks.append(response.content)
            await asyncio.sleep(0)
    return _merge_pcm_segments_to_wav(chunks), "audio/wav"
