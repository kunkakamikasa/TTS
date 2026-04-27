from __future__ import annotations

import json
from pathlib import Path

from app.models import BgmChoice, BgmJob, BgmLibraryItem
from app.settings import settings


class BgmStore:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)

    def _path(self, job_id: str) -> Path:
        return self.root / f"{job_id}.json"

    def job_dir(self, job_id: str) -> Path:
        path = self.root / job_id
        path.mkdir(parents=True, exist_ok=True)
        return path

    def _job_dir_path(self, job_id: str) -> Path:
        return self.root / job_id

    def _choice_local_url(self, job_id: str, file_name: str) -> str:
        return f"{settings.public_api_base}/bgm/jobs/{job_id}/files/{file_name}"

    def _normalize_choice(self, job_id: str, choice: BgmChoice) -> BgmChoice:
        if not choice.file_name:
            return choice
        local_path = self._job_dir_path(job_id) / choice.file_name
        if local_path.exists():
            choice.local_mp3_path = str(local_path)
            choice.local_mp3_url = self._choice_local_url(job_id, choice.file_name)
        return choice

    def _normalize_job(self, job: BgmJob) -> BgmJob:
        job.choices = [self._normalize_choice(job.id, choice) for choice in job.choices]
        return job

    def _library_item_id(self, job_id: str, choice_index: int) -> str:
        return f"lib_{job_id}_{choice_index + 1:02d}"

    def _library_title(self, job: BgmJob, choice_index: int) -> str:
        if job.versions <= 1:
            return job.title
        return f"{job.title} · 结果 {choice_index + 1}"

    def save_job(self, job: BgmJob) -> BgmJob:
        path = self._path(job.id)
        path.write_text(job.model_dump_json(indent=2), encoding="utf-8")
        return job

    def get_job(self, job_id: str) -> BgmJob:
        path = self._path(job_id)
        if not path.exists():
            raise KeyError(job_id)
        return self._normalize_job(BgmJob.model_validate_json(path.read_text(encoding="utf-8")))

    def list_jobs(self, *, owner_user_id: str | None = None, include_all: bool = False) -> list[BgmJob]:
        items: list[BgmJob] = []
        for path in sorted(self.root.glob("bgm_*.json"), key=lambda item: item.stat().st_mtime, reverse=True):
            try:
                job = self._normalize_job(BgmJob.model_validate_json(path.read_text(encoding="utf-8")))
            except Exception:
                continue
            if not include_all and job.owner_user_id != owner_user_id:
                continue
            items.append(job)
        return items

    def list_library_items(
        self,
        *,
        owner_user_id: str | None = None,
        include_all: bool = False,
        category_id: str | None = None,
    ) -> list[BgmLibraryItem]:
        items: list[BgmLibraryItem] = []
        jobs = self.list_jobs(owner_user_id=owner_user_id, include_all=include_all)
        for job in jobs:
            if job.status.value != "succeeded":
                continue
            if category_id and job.category_id != category_id:
                continue
            for index, choice in enumerate(job.choices):
                normalized_choice = self._normalize_choice(job.id, choice)
                audio_ready = bool(normalized_choice.local_mp3_url or normalized_choice.remote_mp3_url)
                if not audio_ready:
                    continue
                items.append(
                    BgmLibraryItem(
                        id=self._library_item_id(job.id, index),
                        job_id=job.id,
                        choice_index=index,
                        choice_id=normalized_choice.id,
                        owner_user_id=job.owner_user_id,
                        owner_username=job.owner_username,
                        title=self._library_title(job, index),
                        job_title=job.title,
                        category_id=job.category_id,
                        category_label=job.category_label,
                        scene_description=job.scene_description,
                        prompt_final=job.prompt_final,
                        duration_ms=normalized_choice.duration_ms,
                        created_at=job.created_at,
                        updated_at=job.updated_at,
                        finished_at=job.finished_at,
                        file_name=normalized_choice.file_name,
                        remote_mp3_url=normalized_choice.remote_mp3_url,
                        remote_flac_url=normalized_choice.remote_flac_url,
                        remote_wav_url=normalized_choice.remote_wav_url,
                        local_mp3_url=normalized_choice.local_mp3_url,
                        local_mp3_path=normalized_choice.local_mp3_path,
                    )
                )
        return sorted(items, key=lambda item: (item.finished_at or item.updated_at or item.created_at), reverse=True)


bgm_store = BgmStore(settings.bgm_jobs_dir)
