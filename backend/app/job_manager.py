from __future__ import annotations

import asyncio
import csv
import uuid
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

from app.audio import normalize_and_trim_audio
from app.config_store import config_store
from app.models import (
    BeatItem,
    BeatResult,
    BeatStatus,
    CharacterProfile,
    DramaBinding,
    GenerateRequest,
    JobSnapshot,
    JobStatus,
    Manifest,
    ManifestBeat,
    OverrideVoice,
    VoicePool,
    VoicePoolItem,
)
from app.parser import collect_characters, parse_script_beats
from app.project_store import project_store
from app.settings import settings
from app.tts_service import synthesize_to_file
from app.usage_store import usage_store
from app.voice_rules import assign_slot_id, binding_matches_slot, pick_primary_character_name, resolve_narration_slot_id


def _safe_name(value: str) -> str:
    return "".join(ch for ch in value if ch.isalnum() or ch in {"_", "-"}).strip() or "Unknown"


def _beat_file_name(episode: str, beat: int, speaker: str) -> str:
    return f"{episode}_B{beat:02d}_{_safe_name(speaker)}.mp3"


@dataclass
class JobState:
    job_id: str
    episode: str
    drama_id: str
    episode_id: str
    request: GenerateRequest
    job_dir: Path
    audio_dir: Path
    status: JobStatus = JobStatus.pending
    error: str | None = None
    download_url: str | None = None
    manifest_url: str | None = None
    csv_url: str | None = None
    beats: list[BeatItem] = field(default_factory=list)
    characters: dict[str, CharacterProfile] = field(default_factory=dict)
    voices: dict[str, str] = field(default_factory=dict)
    bindings: dict[str, DramaBinding] = field(default_factory=dict)
    task: asyncio.Task[None] | None = None

    def snapshot(self) -> JobSnapshot:
        total = len(self.beats)
        completed = sum(1 for beat in self.beats if beat.status == BeatStatus.completed)
        progress = (completed / total) if total else 0.0
        return JobSnapshot(
            job_id=self.job_id,
            episode=self.episode,
            drama_id=self.drama_id,
            episode_id=self.episode_id,
            status=self.status,
            progress=progress,
            completed=completed,
            total=total,
            download_url=self.download_url,
            manifest_url=self.manifest_url,
            csv_url=self.csv_url,
            error=self.error,
            voices=dict(self.voices),
            beats=[
                BeatResult(
                    beat=beat.beat,
                    speaker=beat.speaker,
                    text=beat.text,
                    voice_id=beat.voice_id or "",
                    provider=beat.provider,
                    slot_id=beat.slot_id,
                    file=beat.file_name,
                    status=beat.status,
                    retries=beat.retries,
                    error=beat.error,
                    duration_sec=beat.duration_sec,
                    output_url=beat.output_url,
                )
                for beat in self.beats
            ],
            characters=self.characters,
            meta={"jobDir": str(self.job_dir)},
        )


class JobManager:
    def __init__(self) -> None:
        self._jobs: dict[str, JobState] = {}
        self._lock = asyncio.Lock()

    async def create_job(self, request: GenerateRequest) -> JobSnapshot:
        parsed_beats = parse_script_beats(request.script_text)
        characters = collect_characters(request.script_text, parsed_beats)
        project = project_store.get_project(request.drama_id)
        config = config_store.get_config()
        bindings = self._resolve_bindings(project.id, characters, parsed_beats, request, config.voice_pools, config.rules)

        for beat in parsed_beats:
            binding = bindings[beat.speaker]
            beat.voice_id = binding.voice_id
            beat.provider = binding.provider
            beat.slot_id = binding.slot_id
            beat.file_name = _beat_file_name(request.episode, beat.beat, beat.speaker)
            beat.status = BeatStatus.queued

        job_id = uuid.uuid4().hex
        job_dir = settings.jobs_dir / job_id
        audio_dir = job_dir / "audio"
        audio_dir.mkdir(parents=True, exist_ok=True)
        state = JobState(
            job_id=job_id,
            episode=request.episode,
            drama_id=request.drama_id,
            request=request,
            job_dir=job_dir,
            audio_dir=audio_dir,
            status=JobStatus.processing,
            episode_id=request.episode_id,
            beats=parsed_beats,
            characters=characters,
            voices={name: binding.voice_id for name, binding in bindings.items()},
            bindings=bindings,
        )
        async with self._lock:
            self._jobs[job_id] = state
        state.task = asyncio.create_task(self._run_job(state))
        return state.snapshot()

    def _resolve_bindings(
        self,
        drama_id: str,
        characters: dict[str, CharacterProfile],
        beats: list[BeatItem],
        request: GenerateRequest,
        voice_pools: dict[str, VoicePool],
        rules,
    ) -> dict[str, DramaBinding]:
        project = project_store.get_project(drama_id)
        bindings: dict[str, DramaBinding] = {}
        used_voice_ids: set[str] = set()

        primary_name = pick_primary_character_name(characters, beats)
        primary_slot_id = None
        if primary_name and primary_name in characters:
            primary_slot_id = assign_slot_id(characters[primary_name], request.content_tags, rules)
        narration_slot_id = primary_slot_id or resolve_narration_slot_id(characters, beats, request.content_tags, rules)

        existing_primary_binding = project.character_bindings.get(primary_name) if primary_name else None
        if primary_slot_id and not binding_matches_slot(existing_primary_binding, primary_slot_id):
            existing_primary_binding = None
        primary_voice_id = existing_primary_binding.voice_id if existing_primary_binding else None

        for name, character in characters.items():
            existing = project.character_bindings.get(name)
            slot_id = narration_slot_id if character.is_narration else assign_slot_id(character, request.content_tags, rules)
            if existing and binding_matches_slot(existing, slot_id):
                used_voice_ids.add(existing.voice_id)

        def resolved_slot_id(character: CharacterProfile) -> str:
            if character.is_narration:
                return narration_slot_id
            return assign_slot_id(character, request.content_tags, rules)

        ordered_names = sorted(
            characters.keys(),
            key=lambda item: (item != "Narration", item != (primary_name or ""), item.lower()),
        )

        for name in ordered_names:
            character = characters[name]
            slot_id = resolved_slot_id(character)
            character.slot_id = slot_id
            override = request.overrides.get(name)

            if override:
                binding = self._binding_from_override(name, slot_id, override, is_narration=character.is_narration)
                if character.is_narration and binding.voice_id in used_voice_ids:
                    pool = voice_pools.get(slot_id)
                    if pool is None:
                        raise ValueError(f"未配置音色槽: {slot_id}")
                    avoid = {primary_voice_id} if primary_voice_id else set()
                    binding = self._pick_from_items(
                        character_name=name,
                        slot_id=slot_id,
                        pool_items=pool.items,
                        used_voice_ids=used_voice_ids,
                        is_narration=True,
                        avoid_voice_ids=avoid,
                    )
                project.character_bindings[name] = binding
                bindings[name] = binding
                used_voice_ids.add(binding.voice_id)
                self._apply_binding_to_character(character, binding, source="override")
                if name == primary_name:
                    primary_voice_id = binding.voice_id
                continue

            existing = project.character_bindings.get(name)
            if existing and binding_matches_slot(existing, slot_id):
                existing.slot_id = slot_id
                bindings[name] = existing
                used_voice_ids.add(existing.voice_id)
                self._apply_binding_to_character(character, existing, source="project")
                if name == primary_name:
                    primary_voice_id = existing.voice_id
                continue

            pool = voice_pools.get(slot_id)
            if pool is None:
                raise ValueError(f"未配置音色槽: {slot_id}")
            avoid = {primary_voice_id} if character.is_narration and primary_voice_id else set()
            binding = self._pick_from_items(
                character_name=name,
                slot_id=slot_id,
                pool_items=pool.items,
                used_voice_ids=used_voice_ids,
                is_narration=character.is_narration,
                avoid_voice_ids=avoid,
            )
            project.character_bindings[name] = binding
            bindings[name] = binding
            used_voice_ids.add(binding.voice_id)
            self._apply_binding_to_character(character, binding, source="new")
            if name == primary_name:
                primary_voice_id = binding.voice_id

        project_store.save_project(project)
        return bindings

    def _binding_from_override(self, name: str, slot_id: str, override: OverrideVoice, *, is_narration: bool) -> DramaBinding:
        return DramaBinding(
            character_name=name,
            slot_id=slot_id,
            provider=override.provider,
            voice_id=override.voice_id,
            voice_name=override.voice_name,
            locked=True,
            is_narration=is_narration,
        )

    def _pick_from_items(
        self,
        *,
        character_name: str,
        slot_id: str,
        pool_items: list[VoicePoolItem],
        used_voice_ids: set[str],
        is_narration: bool,
        avoid_voice_ids: set[str] | None = None,
    ) -> DramaBinding:
        enabled_items = [item for item in pool_items if item.enabled]
        if not enabled_items:
            raise ValueError(f"槽位 {slot_id} 没有可用音色，请先在配置页添加音色")

        avoid = avoid_voice_ids or set()
        candidates = [item for item in enabled_items if item.voice_id not in used_voice_ids and item.voice_id not in avoid]
        if not candidates:
            candidates = [item for item in enabled_items if item.voice_id not in avoid]
        if not candidates:
            candidates = enabled_items
        chosen = candidates[0]
        return DramaBinding(
            character_name=character_name,
            slot_id=slot_id,
            provider=chosen.provider,
            voice_id=chosen.voice_id,
            voice_name=chosen.voice_name,
            resource_id=chosen.resource_id,
            speech_rate=chosen.speech_rate,
            volume=chosen.volume,
            locked=True,
            is_narration=is_narration,
        )

    def _apply_binding_to_character(self, character: CharacterProfile, binding: DramaBinding, *, source: str) -> None:
        character.auto_voice = binding.slot_id
        character.selected_voice = binding.voice_id
        character.provider = binding.provider
        character.provider_voice_id = binding.voice_id
        character.provider_voice_name = binding.voice_name
        character.binding_source = source
        character.locked = binding.locked
        character.slot_id = binding.slot_id

    async def get_job(self, job_id: str) -> JobSnapshot:
        state = self._jobs.get(job_id)
        if state is None:
            raise KeyError(job_id)
        return state.snapshot()

    async def retry_beat(self, job_id: str, beat_number: int) -> JobSnapshot:
        state = self._jobs.get(job_id)
        if state is None:
            raise KeyError(job_id)
        target = next((beat for beat in state.beats if beat.beat == beat_number), None)
        if target is None:
            raise KeyError(f"Beat {beat_number} not found")
        if state.status == JobStatus.processing:
            raise RuntimeError("Job still processing")
        target.status = BeatStatus.queued
        target.error = None
        state.status = JobStatus.processing
        state.error = None
        state.download_url = None
        state.manifest_url = None
        state.csv_url = None
        state.task = asyncio.create_task(self._run_job(state, only_beats={beat_number}))
        return state.snapshot()

    async def _run_job(self, state: JobState, only_beats: set[int] | None = None) -> None:
        semaphore = asyncio.Semaphore(settings.max_concurrency)
        targets = [beat for beat in state.beats if only_beats is None or beat.beat in only_beats]
        try:
            is_retry = only_beats is not None
            await asyncio.gather(*(self._generate_beat(state, beat, semaphore, is_retry=is_retry) for beat in targets))
            failed = [beat for beat in state.beats if beat.status == BeatStatus.failed]
            if failed:
                state.status = JobStatus.failed
                state.error = failed[0].error or "One or more beats failed"
                return
            await self._build_exports(state)
            state.status = JobStatus.completed
        except Exception as exc:
            state.status = JobStatus.failed
            state.error = str(exc)

    async def _generate_beat(
        self,
        state: JobState,
        beat: BeatItem,
        semaphore: asyncio.Semaphore,
        *,
        is_retry: bool,
    ) -> None:
        async with semaphore:
            beat.status = BeatStatus.generating
            raw_path = state.job_dir / f"tmp_{beat.file_name}"
            final_path = state.audio_dir / str(beat.file_name)
            binding = state.bindings[beat.speaker]
            config = config_store.get_config()
            fallback_voice_name = config.voice_pools[beat.slot_id or ""].fallback_voice_name
            provider_config = next((item for item in config.providers if item.id == binding.provider), None)
            price_per_1k_chars = float(provider_config.price_per_1k_chars if provider_config else 0.0)
            max_attempts = settings.max_retries + 1
            for attempt in range(max_attempts):
                try:
                    await synthesize_to_file(
                        text=beat.text,
                        binding=binding,
                        fallback_voice_name=fallback_voice_name,
                        target_path=raw_path,
                    )
                    beat.duration_sec = await normalize_and_trim_audio(
                        input_path=raw_path,
                        output_path=final_path,
                        normalize_audio=state.request.normalize_audio,
                        trim_silence=state.request.trim_silence,
                    )
                    beat.output_url = f"{settings.public_api_base}/jobs/{state.job_id}/files/audio/{beat.file_name}"
                    beat.status = BeatStatus.completed
                    beat.error = None
                    character_count = len(beat.text or "")
                    usage_store.record_tts_usage(
                        user_id=state.request.user_id,
                        username=state.request.username,
                        drama_id=state.drama_id,
                        drama_name=project_store.get_project(state.drama_id).name,
                        episode_id=state.episode_id,
                        episode=state.episode,
                        job_id=state.job_id,
                        beat=beat.beat,
                        speaker=beat.speaker,
                        provider=binding.provider or "unknown",
                        voice_id=binding.voice_id,
                        character_count=character_count,
                        price_per_1k_chars=price_per_1k_chars,
                        cost=round((character_count / 1000) * price_per_1k_chars, 6),
                        is_retry=is_retry,
                    )
                    break
                except Exception as exc:
                    beat.retries = attempt + 1
                    beat.error = str(exc)
                    beat.status = BeatStatus.failed
                    if attempt >= max_attempts - 1:
                        break
                    await asyncio.sleep(0.8 * (attempt + 1))
                finally:
                    if raw_path.exists():
                        raw_path.unlink()

    async def _build_exports(self, state: JobState) -> None:
        manifest = Manifest(
            episode=state.episode,
            drama_id=state.drama_id,
            voices=state.voices,
            beats=[
                ManifestBeat(
                    beat=beat.beat,
                    speaker=beat.speaker,
                    file=str(beat.file_name),
                    provider=beat.provider,
                    slot_id=beat.slot_id,
                    voice_id=beat.voice_id,
                )
                for beat in state.beats
            ],
        )
        manifest_path = state.job_dir / "manifest.json"
        manifest_path.write_text(manifest.model_dump_json(indent=2), encoding="utf-8")

        csv_path = state.job_dir / "script.csv"
        with csv_path.open("w", encoding="utf-8", newline="") as fh:
            writer = csv.writer(fh)
            writer.writerow(["beat", "speaker", "text", "slot_id", "provider", "voice_id", "file"])
            for beat in state.beats:
                writer.writerow([beat.beat, beat.speaker, beat.text, beat.slot_id, beat.provider, beat.voice_id, beat.file_name])

        zip_path = state.job_dir / f"{state.episode}_audio_bundle.zip"
        if zip_path.exists():
            zip_path.unlink()
        with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            for audio_file in sorted(state.audio_dir.glob("*.mp3")):
                archive.write(audio_file, arcname=f"audio/{audio_file.name}")
            archive.write(manifest_path, arcname="manifest.json")
            archive.write(csv_path, arcname="script.csv")

        state.manifest_url = f"{settings.public_api_base}/jobs/{state.job_id}/files/manifest.json"
        state.csv_url = f"{settings.public_api_base}/jobs/{state.job_id}/files/script.csv"
        state.download_url = f"{settings.public_api_base}/jobs/{state.job_id}/download"


job_manager = JobManager()
