from __future__ import annotations

from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Shortdrama TTS MVP"
    app_env: str = "development"
    api_prefix: str = "/api"
    app_base_path: str = ""
    cors_origins: list[str] = Field(
        default_factory=lambda: [
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "http://localhost:5174",
            "http://127.0.0.1:5174",
            "http://localhost:5175",
            "http://127.0.0.1:5175",
        ]
    )

    workspace_root: Path = Field(default_factory=lambda: Path(__file__).resolve().parents[2])
    runtime_dir: Path = Field(default_factory=lambda: Path(__file__).resolve().parents[1] / "runtime")
    jobs_dir: Path = Field(default_factory=lambda: Path(__file__).resolve().parents[1] / "runtime" / "jobs")
    bgm_jobs_dir: Path = Field(default_factory=lambda: Path(__file__).resolve().parents[1] / "runtime" / "bgm_jobs")
    config_dir: Path = Field(default_factory=lambda: Path(__file__).resolve().parents[1] / "runtime" / "config")
    projects_dir: Path = Field(default_factory=lambda: Path(__file__).resolve().parents[1] / "runtime" / "projects")
    tts_config_path: Path = Field(default_factory=lambda: Path(__file__).resolve().parents[1] / "runtime" / "config" / "tts_config.json")
    users_path: Path = Field(default_factory=lambda: Path(__file__).resolve().parents[1] / "runtime" / "config" / "users.json")
    usage_path: Path = Field(default_factory=lambda: Path(__file__).resolve().parents[1] / "runtime" / "usage" / "tts_usage.jsonl")
    default_admin_username: str = "admin"
    default_admin_password: str = "admin123"

    max_concurrency: int = 3
    max_retries: int = 2

    tts_provider: str = "mock"
    voice_map_json: str = ""

    volc_access_key: str = ""
    volc_secret_key: str = ""
    volc_tts_endpoint: str = "https://openspeech.bytedance.com"
    volc_tts_app_id: str = ""
    volc_tts_access_token: str = ""
    volc_tts_resource_id: str = ""
    volc_tts_timeout_sec: float = 180.0
    volc_tts_default_audio_format: str = "mp3"
    volc_tts_default_sample_rate: int = 24000

    aws_access_key_id: str = ""
    aws_secret_access_key: str = ""
    aws_region: str = ""
    aws_polly_region: str = ""
    aws_default_region: str = ""
    aws_polly_engine: str = "generative"
    aws_polly_endpoint: str = ""
    aws_polly_timeout_sec: float = 180.0

    mureka_api_base: str = "https://api.mureka.ai"
    mureka_api_key: str = ""
    mureka_api_key_file: Path = Field(
        default_factory=lambda: Path(__file__).resolve().parents[2] / "mureka音乐接口示例文档.txt"
    )
    mureka_timeout_sec: float = 180.0

    @property
    def public_api_base(self) -> str:
        base = (self.app_base_path or "").rstrip("/")
        prefix = self.api_prefix if self.api_prefix.startswith("/") else f"/{self.api_prefix}"
        return f"{base}{prefix}"


settings = Settings()
settings.runtime_dir.mkdir(parents=True, exist_ok=True)
settings.jobs_dir.mkdir(parents=True, exist_ok=True)
settings.bgm_jobs_dir.mkdir(parents=True, exist_ok=True)
settings.config_dir.mkdir(parents=True, exist_ok=True)
settings.projects_dir.mkdir(parents=True, exist_ok=True)
settings.usage_path.parent.mkdir(parents=True, exist_ok=True)
