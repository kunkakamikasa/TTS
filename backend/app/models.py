from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class JobStatus(str, Enum):
    pending = "pending"
    processing = "processing"
    completed = "completed"
    failed = "failed"


class BeatStatus(str, Enum):
    pending = "pending"
    queued = "queued"
    generating = "generating"
    completed = "completed"
    failed = "failed"


class ProviderId(str, Enum):
    volcengine = "volcengine"
    elevenlabs = "elevenlabs"
    mock = "mock"


class UserRole(str, Enum):
    admin = "admin"
    user = "user"


class AuthUser(BaseModel):
    id: str
    username: str
    role: UserRole
    active: bool = True
    created_at: str
    updated_at: str


class LoginRequest(BaseModel):
    username: str
    password: str


class LoginResponse(BaseModel):
    token: str
    user: AuthUser


class UserCreateRequest(BaseModel):
    username: str
    password: str
    role: UserRole = UserRole.user
    active: bool = True


class UserUpdateRequest(BaseModel):
    password: str | None = None
    role: UserRole | None = None
    active: bool | None = None


class UsageSummaryItem(BaseModel):
    date: str
    user_id: str | None = None
    username: str | None = None
    drama_id: str | None = None
    drama_name: str | None = None
    provider: str
    characters: int = 0
    cost: float = 0.0
    request_count: int = 0


class UsageSummaryResponse(BaseModel):
    items: list[UsageSummaryItem]
    total_characters: int = 0
    total_cost: float = 0.0
    total_request_count: int = 0


class CharacterProfile(BaseModel):
    name: str
    gender: str = "unknown"
    age: int | None = None
    auto_voice: str | None = None
    selected_voice: str | None = None
    locked: bool = True
    is_narration: bool = False
    slot_id: str | None = None
    provider: str | None = None
    provider_voice_id: str | None = None
    provider_voice_name: str | None = None
    binding_source: str | None = None


class BeatItem(BaseModel):
    beat: int
    speaker: str
    text: str
    voice_id: str | None = None
    provider: str | None = None
    slot_id: str | None = None
    file_name: str | None = None
    status: BeatStatus = BeatStatus.pending
    retries: int = 0
    error: str | None = None
    output_url: str | None = None
    duration_sec: float | None = None


class ParseRequest(BaseModel):
    episode: str
    script_text: str
    content_tags: list[str] = Field(default_factory=list)
    drama_id: str | None = None
    episode_id: str | None = None


class ParseResponse(BaseModel):
    episode: str
    drama_id: str | None = None
    episode_id: str | None = None
    beats: list[BeatItem]
    characters: dict[str, CharacterProfile]
    warnings: list[str] = Field(default_factory=list)


class OverrideVoice(BaseModel):
    slot_id: str | None = None
    provider: str | None = None
    voice_id: str
    voice_name: str | None = None
    locked: bool = True


class GenerateRequest(BaseModel):
    episode: str
    script_text: str
    drama_id: str
    episode_id: str
    user_id: str | None = None
    username: str | None = None
    content_tags: list[str] = Field(default_factory=list)
    overrides: dict[str, OverrideVoice] = Field(default_factory=dict)
    normalize_audio: bool = True
    trim_silence: bool = True


class RetryBeatRequest(BaseModel):
    beat: int


class BeatResult(BaseModel):
    beat: int
    speaker: str
    text: str
    voice_id: str
    provider: str | None = None
    slot_id: str | None = None
    file: str | None = None
    status: BeatStatus
    retries: int = 0
    error: str | None = None
    duration_sec: float | None = None
    output_url: str | None = None


class ManifestBeat(BaseModel):
    beat: int
    speaker: str
    file: str
    provider: str | None = None
    slot_id: str | None = None
    voice_id: str | None = None


class Manifest(BaseModel):
    episode: str
    drama_id: str | None = None
    voices: dict[str, str]
    beats: list[ManifestBeat]


class JobSnapshot(BaseModel):
    job_id: str
    episode: str
    drama_id: str | None = None
    episode_id: str | None = None
    status: JobStatus
    progress: float
    completed: int
    total: int
    download_url: str | None = None
    manifest_url: str | None = None
    csv_url: str | None = None
    error: str | None = None
    voices: dict[str, str]
    beats: list[BeatResult]
    characters: dict[str, CharacterProfile]
    meta: dict[str, Any] = Field(default_factory=dict)


class ProviderVoiceSpec(BaseModel):
    provider: str
    voice_key: str | None = None
    voice_type: str | None = None
    speaker: str | None = None
    engine: str | None = None
    resource_id: str | None = None
    speech_rate: float | int | None = None
    volume: float | None = None


class VoiceSlot(BaseModel):
    id: str
    label: str
    gender: str
    age_group: str
    fallback_voice_name: str
    note: str | None = None


class TtsProviderConfig(BaseModel):
    id: str
    label: str
    enabled: bool = False
    is_default: bool = False
    endpoint: str | None = None
    resource_id: str | None = None
    model_name: str | None = None
    description: str | None = None
    supports_voice_listing: bool = False
    supports_preview: bool = False
    price_per_1k_chars: float = 0.0


class VoiceLibraryItem(BaseModel):
    provider: str
    voice_id: str
    voice_name: str
    gender: str
    age: str | None = None
    language: str = "en"
    languages: list[str] = Field(default_factory=list)
    style: str | None = None
    category: str | None = None
    emotions: list[str] = Field(default_factory=list)
    resource_id: str | None = None
    recommended: bool = False


class VoiceRuleConfig(BaseModel):
    romance_male_min_young: bool = True


class VoicePoolItem(BaseModel):
    pool_item_id: str
    provider: str
    voice_id: str
    voice_name: str | None = None
    resource_id: str | None = None
    speech_rate: float | int | None = None
    volume: float | None = None
    enabled: bool = True
    note: str | None = None


class VoicePool(BaseModel):
    slot_id: str
    label: str
    gender: str
    age_group: str
    fallback_voice_name: str
    note: str | None = None
    items: list[VoicePoolItem] = Field(default_factory=list)


class TtsDefaultsConfig(BaseModel):
    speech_rate: float | int | None = None


class TtsConfigResponse(BaseModel):
    providers: list[TtsProviderConfig]
    defaults: TtsDefaultsConfig = Field(default_factory=TtsDefaultsConfig)
    rules: VoiceRuleConfig
    voice_pools: dict[str, VoicePool]


class VoicePreviewRequest(BaseModel):
    provider: str
    voice_id: str
    voice_name: str | None = None
    resource_id: str | None = None
    speech_rate: float | int | None = None
    volume: float | None = None
    text: str = "This is a preview for our English short drama voice selection."


class DramaProjectCreateRequest(BaseModel):
    name: str
    description: str | None = None


class DramaProjectUpdateRequest(BaseModel):
    name: str | None = None
    description: str | None = None


class DramaEpisodeCreateRequest(BaseModel):
    episode: str
    name: str | None = None


class DramaEpisodeUpdateRequest(BaseModel):
    episode: str | None = None
    name: str | None = None
    script_text: str | None = None
    content_tags: list[str] | None = None


class DramaBinding(BaseModel):
    character_name: str
    slot_id: str
    provider: str | None = None
    voice_id: str
    voice_name: str | None = None
    resource_id: str | None = None
    speech_rate: float | int | None = None
    volume: float | None = None
    locked: bool = True
    is_narration: bool = False


class DramaProject(BaseModel):
    id: str
    name: str
    description: str | None = None
    owner_user_id: str | None = None
    owner_username: str | None = None
    created_at: str
    updated_at: str
    character_bindings: dict[str, DramaBinding] = Field(default_factory=dict)
    episodes: dict[str, "DramaEpisode"] = Field(default_factory=dict)


class DramaProjectSummary(BaseModel):
    id: str
    name: str
    description: str | None = None
    owner_user_id: str | None = None
    owner_username: str | None = None
    created_at: str
    updated_at: str
    character_count: int = 0
    episode_count: int = 0
    has_narration_binding: bool = False


class DramaBindingListResponse(BaseModel):
    drama: DramaProject
    bindings: list[DramaBinding]


class DramaEpisode(BaseModel):
    id: str
    drama_id: str
    episode: str
    name: str | None = None
    script_text: str = ""
    content_tags: list[str] = Field(default_factory=list)
    created_at: str
    updated_at: str
    last_parse: ParseResponse | None = None
    last_job: JobSnapshot | None = None


class DramaEpisodeSummary(BaseModel):
    id: str
    drama_id: str
    episode: str
    name: str | None = None
    created_at: str
    updated_at: str
    has_script: bool = False
    beat_count: int = 0
    last_job_status: JobStatus | None = None


class DramaEpisodeListResponse(BaseModel):
    drama: DramaProject
    episodes: list[DramaEpisodeSummary]


class MusicTaskStatus(str, Enum):
    preparing = "preparing"
    queued = "queued"
    running = "running"
    streaming = "streaming"
    succeeded = "succeeded"
    failed = "failed"
    timeouted = "timeouted"
    cancelled = "cancelled"


class BgmCategory(BaseModel):
    id: str
    label: str
    description: str
    use_cases: list[str] = Field(default_factory=list)
    prompt_focus: list[str] = Field(default_factory=list)
    tempo_hint: str | None = None
    energy_hint: str | None = None
    preview_prompt: str | None = None


class BgmGenerateRequest(BaseModel):
    title: str | None = None
    category_id: str
    scene_description: str | None = None
    prompt_extra: str | None = None
    versions: int = Field(default=1, ge=1, le=3)


class BgmChoice(BaseModel):
    index: int
    id: str | None = None
    duration_ms: int | None = None
    remote_mp3_url: str | None = None
    remote_flac_url: str | None = None
    remote_wav_url: str | None = None
    stream_url: str | None = None
    file_name: str | None = None
    local_mp3_url: str | None = None
    local_mp3_path: str | None = None


class BgmJob(BaseModel):
    id: str
    remote_task_id: str
    owner_user_id: str | None = None
    owner_username: str | None = None
    title: str
    category_id: str
    category_label: str
    scene_description: str | None = None
    prompt_extra: str | None = None
    prompt_final: str
    versions: int = 1
    model_requested: str = "auto"
    model_actual: str | None = None
    status: MusicTaskStatus = MusicTaskStatus.preparing
    created_at: str
    updated_at: str
    finished_at: str | None = None
    failed_reason: str | None = None
    trace_id: str | None = None
    choices: list[BgmChoice] = Field(default_factory=list)


class BgmLibraryItem(BaseModel):
    id: str
    job_id: str
    choice_index: int
    choice_id: str | None = None
    owner_user_id: str | None = None
    owner_username: str | None = None
    title: str
    job_title: str
    category_id: str
    category_label: str
    scene_description: str | None = None
    prompt_final: str
    duration_ms: int | None = None
    created_at: str
    updated_at: str
    finished_at: str | None = None
    file_name: str | None = None
    remote_mp3_url: str | None = None
    remote_flac_url: str | None = None
    remote_wav_url: str | None = None
    local_mp3_url: str | None = None
    local_mp3_path: str | None = None
