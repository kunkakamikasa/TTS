from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

from app.models import (
    DramaBinding,
    DramaEpisode,
    DramaEpisodeCreateRequest,
    DramaEpisodeListResponse,
    DramaEpisodeSummary,
    DramaEpisodeUpdateRequest,
    DramaProject,
    DramaProjectCreateRequest,
    DramaProjectSummary,
    DramaProjectUpdateRequest,
)
from app.settings import settings


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class ProjectStore:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)

    def _path(self, project_id: str) -> Path:
        return self.root / f"{project_id}.json"

    def create_project(
        self,
        payload: DramaProjectCreateRequest,
        *,
        owner_user_id: str | None = None,
        owner_username: str | None = None,
    ) -> DramaProject:
        project_id = f"drm_{uuid.uuid4().hex[:12]}"
        now = _now_iso()
        project = DramaProject(
            id=project_id,
            name=payload.name.strip(),
            description=(payload.description or "").strip() or None,
            owner_user_id=owner_user_id,
            owner_username=owner_username,
            created_at=now,
            updated_at=now,
        )
        self.save_project(project)
        return project

    def delete_project(self, project_id: str) -> None:
        path = self._path(project_id)
        if not path.exists():
            raise KeyError(project_id)
        path.unlink()

    def list_projects(self, *, owner_user_id: str | None = None, include_all: bool = False) -> list[DramaProjectSummary]:
        items: list[DramaProjectSummary] = []
        for path in sorted(self.root.glob("*.json"), key=lambda item: item.stat().st_mtime, reverse=True):
            try:
                project = DramaProject.model_validate(json.loads(path.read_text(encoding="utf-8")))
            except Exception:
                continue
            if not include_all and project.owner_user_id != owner_user_id:
                continue
            items.append(
                DramaProjectSummary(
                    id=project.id,
                    name=project.name,
                    description=project.description,
                    owner_user_id=project.owner_user_id,
                    owner_username=project.owner_username,
                    created_at=project.created_at,
                    updated_at=project.updated_at,
                    character_count=len(project.character_bindings),
                    episode_count=len(project.episodes),
                    has_narration_binding="Narration" in project.character_bindings,
                )
            )
        return items

    def get_project(self, project_id: str) -> DramaProject:
        path = self._path(project_id)
        if not path.exists():
            raise KeyError(project_id)
        payload = json.loads(path.read_text(encoding="utf-8"))
        payload.pop("narration_binding", None)
        project = DramaProject.model_validate(payload)
        if not isinstance(project.episodes, dict):
            project.episodes = {}
        for binding in project.character_bindings.values():
            binding.locked = True
        return project

    def save_project(self, project: DramaProject) -> DramaProject:
        payload = project.model_dump(mode="json")
        path = self._path(project.id)
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        return project

    def update_project(self, project_id: str, payload: DramaProjectUpdateRequest) -> DramaProject:
        project = self.get_project(project_id)
        if payload.name is not None:
            project.name = payload.name.strip()
        if payload.description is not None:
            project.description = payload.description.strip() or None
        project.updated_at = _now_iso()
        return self.save_project(project)

    def upsert_binding(self, project_id: str, binding: DramaBinding) -> DramaProject:
        project = self.get_project(project_id)
        project.updated_at = _now_iso()
        project.character_bindings[binding.character_name] = binding
        return self.save_project(project)

    def list_episodes(self, project_id: str) -> DramaEpisodeListResponse:
        project = self.get_project(project_id)
        episodes = sorted(project.episodes.values(), key=lambda item: item.updated_at, reverse=True)
        return DramaEpisodeListResponse(
            drama=project,
            episodes=[
                DramaEpisodeSummary(
                    id=item.id,
                    drama_id=item.drama_id,
                    episode=item.episode,
                    name=item.name,
                    created_at=item.created_at,
                    updated_at=item.updated_at,
                    has_script=bool(item.script_text.strip()),
                    beat_count=len(item.last_parse.beats) if item.last_parse else 0,
                    last_job_status=item.last_job.status if item.last_job else None,
                )
                for item in episodes
            ],
        )

    def create_episode(self, project_id: str, payload: DramaEpisodeCreateRequest) -> DramaEpisode:
        project = self.get_project(project_id)
        episode_id = f"ep_{uuid.uuid4().hex[:12]}"
        now = _now_iso()
        episode = DramaEpisode(
            id=episode_id,
            drama_id=project_id,
            episode=payload.episode.strip().upper(),
            name=(payload.name or "").strip() or None,
            created_at=now,
            updated_at=now,
        )
        project.episodes[episode_id] = episode
        project.updated_at = now
        self.save_project(project)
        return episode

    def delete_episode(self, project_id: str, episode_id: str) -> DramaProject:
        project = self.get_project(project_id)
        if episode_id not in project.episodes:
            raise KeyError(episode_id)
        project.episodes.pop(episode_id, None)
        project.updated_at = _now_iso()
        return self.save_project(project)

    def get_episode(self, project_id: str, episode_id: str) -> DramaEpisode:
        project = self.get_project(project_id)
        episode = project.episodes.get(episode_id)
        if episode is None:
            raise KeyError(episode_id)
        return episode

    def update_episode(self, project_id: str, episode_id: str, payload: DramaEpisodeUpdateRequest) -> DramaEpisode:
        project = self.get_project(project_id)
        episode = project.episodes.get(episode_id)
        if episode is None:
            raise KeyError(episode_id)
        if payload.episode is not None:
            episode.episode = payload.episode.strip().upper()
        if payload.name is not None:
            episode.name = payload.name.strip() or None
        if payload.script_text is not None:
            episode.script_text = payload.script_text
        if payload.content_tags is not None:
            episode.content_tags = payload.content_tags
        now = _now_iso()
        episode.updated_at = now
        project.updated_at = now
        project.episodes[episode_id] = episode
        self.save_project(project)
        return episode

    def save_episode_parse(self, project_id: str, episode_id: str, parse_result) -> DramaEpisode:
        project = self.get_project(project_id)
        episode = project.episodes.get(episode_id)
        if episode is None:
            raise KeyError(episode_id)
        now = _now_iso()
        episode.last_parse = parse_result
        episode.updated_at = now
        project.updated_at = now
        project.episodes[episode_id] = episode
        self.save_project(project)
        return episode

    def save_episode_job(self, project_id: str, episode_id: str, job_snapshot) -> DramaEpisode:
        project = self.get_project(project_id)
        episode = project.episodes.get(episode_id)
        if episode is None:
            raise KeyError(episode_id)
        now = _now_iso()
        episode.last_job = job_snapshot
        episode.updated_at = now
        project.updated_at = now
        project.episodes[episode_id] = episode
        self.save_project(project)
        return episode


project_store = ProjectStore(settings.projects_dir)
