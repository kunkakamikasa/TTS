from __future__ import annotations

from pathlib import Path

from app.config_store import config_store
from app.models import DramaBinding
from app.providers.aws_polly_provider import synthesize_aws_polly
from app.providers.mock_provider import synthesize_with_say
from app.providers.volcengine_provider import synthesize_volcengine


async def synthesize_to_file(*, text: str, binding: DramaBinding, fallback_voice_name: str, target_path: Path) -> None:
    config = config_store.get_config()
    default_speech_rate = config.defaults.speech_rate
    speech_rate = binding.speech_rate if binding.speech_rate is not None else default_speech_rate
    if binding.provider == "volcengine":
        audio_bytes, _ = await synthesize_volcengine(
            text=text,
            speaker=binding.voice_id,
            resource_id=binding.resource_id,
            speech_rate=speech_rate,
            volume=binding.volume,
        )
        target_path.write_bytes(audio_bytes)
        return

    if binding.provider == "aws_polly":
        audio_bytes, _ = await synthesize_aws_polly(
            text=text,
            voice_id=binding.voice_id,
            engine=None,
            speed=1.0,
            volume=binding.volume,
        )
        target_path.write_bytes(audio_bytes)
        return

    await synthesize_with_say(text=text, voice_name=fallback_voice_name, output_path=target_path)
