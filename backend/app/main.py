from __future__ import annotations

from datetime import datetime, timezone
import os
from pathlib import Path
import re
import tempfile
import unicodedata
import uuid
import zipfile

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from starlette.background import BackgroundTask

from app.bgm_catalog import build_bgm_prompt, build_bgm_title, get_bgm_category, list_bgm_categories
from app.bgm_store import bgm_store
from app.config_store import config_store
from app.job_manager import job_manager
from app.mureka_music import mureka_music_client
from app.models import (
    AuthUser,
    BgmCategory,
    BgmChoice,
    BgmGenerateRequest,
    BgmJob,
    BgmLibraryItem,
    DramaBindingListResponse,
    DramaEpisodeCreateRequest,
    DramaEpisodeUpdateRequest,
    DramaProjectCreateRequest,
    DramaProjectUpdateRequest,
    GenerateRequest,
    LoginRequest,
    LoginResponse,
    ParseRequest,
    ParseResponse,
    RetryBeatRequest,
    TtsConfigResponse,
    UserCreateRequest,
    UserRole,
    UserUpdateRequest,
    UsageSummaryResponse,
    VoicePreviewRequest,
    MusicTaskStatus,
)
from app.parser import collect_characters, parse_script_beats
from app.project_store import project_store
from app.providers.mock_provider import synthesize_with_say
from app.providers.volcengine_provider import list_volcengine_voices, synthesize_volcengine
from app.settings import settings
from app.user_store import user_store
from app.usage_store import usage_store
from app.voice_catalog import list_voice_slots
from app.voice_rules import assign_slot_id, binding_matches_slot, resolve_narration_slot_id


app = FastAPI(title=settings.app_name, root_path=settings.app_base_path or "")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

_FRONTEND_DIST_DIR = settings.workspace_root / "frontend" / "dist"
_FRONTEND_INDEX = _FRONTEND_DIST_DIR / "index.html"
_FRONTEND_ASSETS = _FRONTEND_DIST_DIR / "assets"

if _FRONTEND_ASSETS.exists():
    app.mount("/assets", StaticFiles(directory=_FRONTEND_ASSETS), name="frontend-assets")


@app.get(f"{settings.api_prefix}/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


def _bearer_token(authorization: str | None) -> str | None:
    if not authorization:
        return None
    prefix = "Bearer "
    if not authorization.startswith(prefix):
        return None
    return authorization[len(prefix) :].strip() or None


async def get_current_user(authorization: str | None = Header(default=None)) -> AuthUser:
    token = _bearer_token(authorization)
    user = user_store.get_user_by_token(token) if token else None
    if user is None:
        raise HTTPException(status_code=401, detail="请先登录")
    return user


async def require_admin(current_user: AuthUser = Depends(get_current_user)) -> AuthUser:
    if current_user.role != UserRole.admin:
        raise HTTPException(status_code=403, detail="只有超级管理员可以操作")
    return current_user


def ensure_project_access(drama_id: str, current_user: AuthUser) -> None:
    try:
        project = project_store.get_project(drama_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="任务不存在") from exc
    if current_user.role == UserRole.admin:
        return
    if project.owner_user_id != current_user.id:
        raise HTTPException(status_code=404, detail="任务不存在")


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _iso_from_unix(value: int | None) -> str | None:
    if not value:
        return None
    return datetime.fromtimestamp(value, timezone.utc).isoformat()


def _is_terminal_music_status(status: MusicTaskStatus | str | None) -> bool:
    return str(status or "") in {
        MusicTaskStatus.succeeded.value,
        MusicTaskStatus.failed.value,
        MusicTaskStatus.timeouted.value,
        MusicTaskStatus.cancelled.value,
    }


def _music_status(value: str | None, fallback: MusicTaskStatus = MusicTaskStatus.preparing) -> MusicTaskStatus:
    if not value:
        return fallback
    try:
        return MusicTaskStatus(value)
    except ValueError:
        return fallback


def ensure_bgm_job_access(job_id: str, current_user: AuthUser) -> BgmJob:
    try:
        job = bgm_store.get_job(job_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="音乐任务不存在") from exc
    if current_user.role == UserRole.admin or job.owner_user_id == current_user.id:
        return job
    raise HTTPException(status_code=404, detail="音乐任务不存在")


def _bgm_choice_file_name(index: int) -> str:
    return f"choice_{index + 1:02d}.mp3"


def _safe_archive_component(value: str, *, fallback: str) -> str:
    normalized = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode("ascii")
    normalized = re.sub(r"[^A-Za-z0-9._-]+", "_", normalized).strip("._-")
    return normalized or fallback


async def _sync_bgm_job(job: BgmJob, *, force: bool = False) -> BgmJob:
    missing_local_mp3 = any(choice.remote_mp3_url and not choice.local_mp3_path for choice in job.choices)
    if _is_terminal_music_status(job.status) and not force and not missing_local_mp3 and job.choices:
        return job

    remote = await mureka_music_client.query_instrumental(job.remote_task_id)
    job.model_actual = remote.get("model") or job.model_actual
    job.status = _music_status(remote.get("status"), fallback=_music_status(str(job.status)))
    job.trace_id = remote.get("trace_id") or job.trace_id
    job.failed_reason = remote.get("failed_reason") or job.failed_reason
    job.finished_at = _iso_from_unix(remote.get("finished_at")) or job.finished_at
    job.updated_at = _now_iso()

    next_choices = []
    for index, item in enumerate(remote.get("choices") or []):
        remote_mp3_url = item.get("url")
        file_name = _bgm_choice_file_name(index)
        local_path = bgm_store.job_dir(job.id) / file_name
        local_url: str | None = None

        if remote_mp3_url:
            if not local_path.exists():
                try:
                    local_path.write_bytes(await mureka_music_client.download_audio(remote_mp3_url))
                except Exception:
                    pass
            if local_path.exists():
                local_url = f"{settings.public_api_base}/bgm/jobs/{job.id}/files/{file_name}"

        next_choices.append(
            BgmChoice(
                index=item.get("index", index),
                id=item.get("id"),
                duration_ms=item.get("duration"),
                remote_mp3_url=remote_mp3_url,
                remote_flac_url=item.get("flac_url"),
                remote_wav_url=item.get("wav_url"),
                stream_url=item.get("stream_url"),
                file_name=file_name if remote_mp3_url else None,
                local_mp3_url=local_url,
                local_mp3_path=str(local_path) if local_path.exists() else None,
            )
        )

    if next_choices:
        job.choices = next_choices

    bgm_store.save_job(job)
    return job


@app.post(f"{settings.api_prefix}/auth/login", response_model=LoginResponse)
async def login(payload: LoginRequest) -> LoginResponse:
    user = user_store.authenticate(payload.username, payload.password)
    if user is None:
        raise HTTPException(status_code=401, detail="用户名或密码错误")
    token = user_store.create_session(user.id)
    return LoginResponse(token=token, user=user)


@app.get(f"{settings.api_prefix}/auth/me", response_model=AuthUser)
async def me(current_user: AuthUser = Depends(get_current_user)) -> AuthUser:
    return current_user


@app.post(f"{settings.api_prefix}/auth/logout")
async def logout(authorization: str | None = Header(default=None)) -> dict[str, bool]:
    token = _bearer_token(authorization)
    if token:
        user_store.delete_session(token)
    return {"ok": True}


@app.get(f"{settings.api_prefix}/users", response_model=list[AuthUser])
async def list_users(_: AuthUser = Depends(require_admin)) -> list[AuthUser]:
    return user_store.list_users()


@app.get(f"{settings.api_prefix}/usage/tts", response_model=UsageSummaryResponse)
async def get_tts_usage(
    start_date: str | None = None,
    end_date: str | None = None,
    _: AuthUser = Depends(require_admin),
) -> UsageSummaryResponse:
    return usage_store.summarize(start_date=start_date, end_date=end_date)


@app.post(f"{settings.api_prefix}/users", response_model=AuthUser)
async def create_user(payload: UserCreateRequest, _: AuthUser = Depends(require_admin)) -> AuthUser:
    try:
        return user_store.create_user(payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.put(f"{settings.api_prefix}/users/{{user_id}}", response_model=AuthUser)
async def update_user(user_id: str, payload: UserUpdateRequest, _: AuthUser = Depends(require_admin)) -> AuthUser:
    try:
        return user_store.update_user(user_id, payload)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="账号不存在") from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.delete(f"{settings.api_prefix}/users/{{user_id}}")
async def delete_user(user_id: str, current_user: AuthUser = Depends(require_admin)) -> dict[str, bool]:
    if current_user.id == user_id:
        raise HTTPException(status_code=400, detail="不能删除当前登录账号")
    try:
        user_store.delete_user(user_id)
        return {"ok": True}
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="账号不存在") from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get(f"{settings.api_prefix}/voices")
async def voices(_: AuthUser = Depends(get_current_user)) -> list[dict]:
    return [slot.model_dump(mode="json") for slot in list_voice_slots()]


@app.get(f"{settings.api_prefix}/tts/config")
async def get_tts_config(_: AuthUser = Depends(get_current_user)):
    return config_store.get_config()


@app.put(f"{settings.api_prefix}/tts/config")
async def update_tts_config(payload: TtsConfigResponse, _: AuthUser = Depends(require_admin)):
    return config_store.update_config(payload)


@app.get(f"{settings.api_prefix}/tts/providers/{{provider_id}}/voices")
async def get_provider_voices(provider_id: str, english_only: bool = True, _: AuthUser = Depends(require_admin)):
    config = config_store.get_config()
    provider = next((item for item in config.providers if item.id == provider_id), None)
    if provider_id == "volcengine":
        items = await list_volcengine_voices(
            resource_ids=[provider.resource_id or settings.volc_tts_resource_id or "seed-tts-1.0"] if provider else None,
            english_only=english_only,
        )
        return [item.model_dump(mode="json") for item in items]
    if provider_id == "elevenlabs":
        return []
    raise HTTPException(status_code=404, detail="Provider not found")


@app.post(f"{settings.api_prefix}/tts/preview")
async def preview_voice(payload: VoicePreviewRequest, _: AuthUser = Depends(get_current_user)):
    preview_id = uuid.uuid4().hex
    preview_dir = settings.runtime_dir / "previews"
    preview_dir.mkdir(parents=True, exist_ok=True)
    output_path = preview_dir / f"{preview_id}.mp3"
    config = config_store.get_config()
    speech_rate = payload.speech_rate if payload.speech_rate is not None else config.defaults.speech_rate
    if payload.provider == "volcengine":
        audio_bytes, _ = await synthesize_volcengine(
            text=payload.text,
            speaker=payload.voice_id,
            resource_id=payload.resource_id or settings.volc_tts_resource_id,
            speech_rate=speech_rate,
            volume=payload.volume,
        )
        output_path.write_bytes(audio_bytes)
        return {"preview_url": f"{settings.public_api_base}/tts/previews/{preview_id}.mp3"}
    if payload.provider == "mock":
        await synthesize_with_say(text=payload.text, voice_name=payload.voice_name or "Samantha", output_path=output_path)
        return {"preview_url": f"{settings.public_api_base}/tts/previews/{preview_id}.mp3"}
    raise HTTPException(status_code=400, detail="Preview not supported for this provider")


@app.get(f"{settings.api_prefix}/bgm/categories", response_model=list[BgmCategory])
async def get_bgm_categories(_: AuthUser = Depends(get_current_user)) -> list[BgmCategory]:
    return list_bgm_categories()


@app.get(f"{settings.api_prefix}/bgm/jobs", response_model=list[BgmJob])
async def list_bgm_jobs(current_user: AuthUser = Depends(get_current_user)) -> list[BgmJob]:
    return bgm_store.list_jobs(
        owner_user_id=current_user.id,
        include_all=current_user.role == UserRole.admin,
    )


@app.get(f"{settings.api_prefix}/bgm/library", response_model=list[BgmLibraryItem])
async def list_bgm_library(
    category_id: str | None = None,
    current_user: AuthUser = Depends(get_current_user),
) -> list[BgmLibraryItem]:
    return bgm_store.list_library_items(
        owner_user_id=current_user.id,
        include_all=current_user.role == UserRole.admin,
        category_id=category_id,
    )


@app.get(f"{settings.api_prefix}/bgm/library/download")
async def download_bgm_library(
    category_id: str,
    current_user: AuthUser = Depends(get_current_user),
):
    if not category_id.strip():
        raise HTTPException(status_code=400, detail="请选择要下载的音乐分类")

    library_items = bgm_store.list_library_items(
        owner_user_id=current_user.id,
        include_all=current_user.role == UserRole.admin,
        category_id=category_id,
    )
    local_items = [item for item in library_items if item.local_mp3_path and Path(item.local_mp3_path).exists()]
    if not local_items:
        raise HTTPException(status_code=404, detail="该分类下暂无可打包下载的本地音乐文件")

    category = get_bgm_category(category_id)
    category_label = str(category["label"]) if category else local_items[0].category_label
    category_slug = _safe_archive_component(category_id, fallback="bgm")
    folder_name = _safe_archive_component(category_label, fallback=category_slug)

    fd, archive_path_str = tempfile.mkstemp(prefix=f"bgm_library_{category_slug}_", suffix=".zip")
    os.close(fd)
    archive_path = Path(archive_path_str)

    archive_names: set[str] = set()
    with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for index, item in enumerate(local_items, start=1):
            source = Path(str(item.local_mp3_path))
            title_slug = _safe_archive_component(item.title, fallback=item.job_id)
            arcname = f"{folder_name}/{index:02d}_{title_slug}.mp3"
            dedupe_index = 2
            while arcname in archive_names:
                arcname = f"{folder_name}/{index:02d}_{title_slug}_{dedupe_index}.mp3"
                dedupe_index += 1
            archive_names.add(arcname)
            archive.write(source, arcname=arcname)

    download_name = f"bgm_library_{category_slug}.zip"
    return FileResponse(
        archive_path,
        filename=download_name,
        media_type="application/zip",
        background=BackgroundTask(archive_path.unlink, missing_ok=True),
    )


@app.post(f"{settings.api_prefix}/bgm/jobs", response_model=BgmJob)
async def create_bgm_job(payload: BgmGenerateRequest, current_user: AuthUser = Depends(get_current_user)) -> BgmJob:
    category = get_bgm_category(payload.category_id)
    if category is None:
        raise HTTPException(status_code=400, detail="无效的音乐分类")

    prompt_final = build_bgm_prompt(
        payload.category_id,
        scene_description=payload.scene_description,
        prompt_extra=payload.prompt_extra,
    )
    title = build_bgm_title(
        payload.category_id,
        title=payload.title,
        scene_description=payload.scene_description,
    )

    try:
        remote = await mureka_music_client.generate_instrumental(
            prompt=prompt_final,
            model="auto",
            n=payload.versions,
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    now = _now_iso()
    job = BgmJob(
        id=f"bgm_{uuid.uuid4().hex[:12]}",
        remote_task_id=str(remote.get("id") or ""),
        owner_user_id=current_user.id,
        owner_username=current_user.username,
        title=title,
        category_id=payload.category_id,
        category_label=str(category["label"]),
        scene_description=(payload.scene_description or "").strip() or None,
        prompt_extra=(payload.prompt_extra or "").strip() or None,
        prompt_final=prompt_final,
        versions=payload.versions,
        model_requested="auto",
        model_actual=remote.get("model"),
        status=_music_status(remote.get("status")),
        created_at=now,
        updated_at=now,
        trace_id=remote.get("trace_id"),
    )
    bgm_store.save_job(job)
    return await _sync_bgm_job(job)


@app.get(f"{settings.api_prefix}/bgm/jobs/{{job_id}}", response_model=BgmJob)
async def get_bgm_job(job_id: str, current_user: AuthUser = Depends(get_current_user)) -> BgmJob:
    job = ensure_bgm_job_access(job_id, current_user)
    try:
        return await _sync_bgm_job(job)
    except RuntimeError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get(f"{settings.api_prefix}/dramas")
async def list_dramas(current_user: AuthUser = Depends(get_current_user)):
    return [
        item.model_dump(mode="json")
        for item in project_store.list_projects(
            owner_user_id=current_user.id,
            include_all=current_user.role == UserRole.admin,
        )
    ]


@app.post(f"{settings.api_prefix}/dramas")
async def create_drama(payload: DramaProjectCreateRequest, current_user: AuthUser = Depends(get_current_user)):
    if not payload.name.strip():
        raise HTTPException(status_code=400, detail="剧目名称不能为空")
    return project_store.create_project(payload, owner_user_id=current_user.id, owner_username=current_user.username)


@app.delete(f"{settings.api_prefix}/dramas/{{drama_id}}")
async def delete_drama(drama_id: str, current_user: AuthUser = Depends(get_current_user)):
    ensure_project_access(drama_id, current_user)
    try:
        project_store.delete_project(drama_id)
        return {"ok": True}
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="剧目不存在") from exc


@app.get(f"{settings.api_prefix}/dramas/{{drama_id}}")
async def get_drama(drama_id: str, current_user: AuthUser = Depends(get_current_user)):
    ensure_project_access(drama_id, current_user)
    try:
        return project_store.get_project(drama_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="任务不存在") from exc


@app.put(f"{settings.api_prefix}/dramas/{{drama_id}}")
async def update_drama(drama_id: str, payload: DramaProjectUpdateRequest, current_user: AuthUser = Depends(get_current_user)):
    ensure_project_access(drama_id, current_user)
    if payload.name is not None and not payload.name.strip():
        raise HTTPException(status_code=400, detail="剧目名称不能为空")
    try:
        return project_store.update_project(drama_id, payload)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="剧目不存在") from exc


@app.get(f"{settings.api_prefix}/dramas/{{drama_id}}/bindings", response_model=DramaBindingListResponse)
async def get_drama_bindings(drama_id: str, current_user: AuthUser = Depends(get_current_user)):
    ensure_project_access(drama_id, current_user)
    try:
        drama = project_store.get_project(drama_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="任务不存在") from exc
    bindings = list(drama.character_bindings.values())
    return DramaBindingListResponse(drama=drama, bindings=bindings)


@app.get(f"{settings.api_prefix}/dramas/{{drama_id}}/episodes")
async def list_drama_episodes(drama_id: str, current_user: AuthUser = Depends(get_current_user)):
    ensure_project_access(drama_id, current_user)
    try:
        return project_store.list_episodes(drama_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="剧目不存在") from exc


@app.post(f"{settings.api_prefix}/dramas/{{drama_id}}/episodes")
async def create_drama_episode(drama_id: str, payload: DramaEpisodeCreateRequest, current_user: AuthUser = Depends(get_current_user)):
    ensure_project_access(drama_id, current_user)
    if not payload.episode.strip():
        raise HTTPException(status_code=400, detail="剧集编号不能为空")
    try:
        return project_store.create_episode(drama_id, payload)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="剧目不存在") from exc


@app.delete(f"{settings.api_prefix}/dramas/{{drama_id}}/episodes/{{episode_id}}")
async def delete_drama_episode(drama_id: str, episode_id: str, current_user: AuthUser = Depends(get_current_user)):
    ensure_project_access(drama_id, current_user)
    try:
        project_store.delete_episode(drama_id, episode_id)
        return {"ok": True}
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="剧集不存在") from exc


@app.get(f"{settings.api_prefix}/dramas/{{drama_id}}/episodes/{{episode_id}}")
async def get_drama_episode(drama_id: str, episode_id: str, current_user: AuthUser = Depends(get_current_user)):
    ensure_project_access(drama_id, current_user)
    try:
        return project_store.get_episode(drama_id, episode_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="剧集不存在") from exc


@app.put(f"{settings.api_prefix}/dramas/{{drama_id}}/episodes/{{episode_id}}")
async def update_drama_episode(
    drama_id: str,
    episode_id: str,
    payload: DramaEpisodeUpdateRequest,
    current_user: AuthUser = Depends(get_current_user),
):
    ensure_project_access(drama_id, current_user)
    try:
        return project_store.update_episode(drama_id, episode_id, payload)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="剧集不存在") from exc


@app.post(f"{settings.api_prefix}/parse", response_model=ParseResponse)
async def parse_script(payload: ParseRequest, current_user: AuthUser = Depends(get_current_user)) -> ParseResponse:
    try:
        beats = parse_script_beats(payload.script_text)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    characters = collect_characters(payload.script_text, beats)
    config = config_store.get_config()
    rules = config.rules
    project = None
    if payload.drama_id:
        ensure_project_access(payload.drama_id, current_user)
        try:
            project = project_store.get_project(payload.drama_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail="任务不存在") from exc
        if payload.episode_id:
            try:
                project_store.update_episode(
                    payload.drama_id,
                    payload.episode_id,
                    DramaEpisodeUpdateRequest(
                        episode=payload.episode,
                        script_text=payload.script_text,
                        content_tags=payload.content_tags,
                    ),
                )
            except KeyError as exc:
                raise HTTPException(status_code=404, detail="剧集不存在") from exc

    narration_slot_id = resolve_narration_slot_id(characters, beats, payload.content_tags, rules)

    for beat in beats:
        character = characters[beat.speaker]
        slot_id = narration_slot_id if character.is_narration else assign_slot_id(character, payload.content_tags, rules)
        beat.slot_id = slot_id
        if project:
            binding = project.character_bindings.get(character.name)
            if binding and binding_matches_slot(binding, slot_id):
                beat.voice_id = binding.voice_id
                beat.provider = binding.provider
            else:
                beat.voice_id = slot_id
        else:
            beat.voice_id = slot_id

    for name, character in characters.items():
        slot_id = narration_slot_id if character.is_narration else assign_slot_id(character, payload.content_tags, rules)
        character.auto_voice = slot_id
        character.slot_id = slot_id
        if project:
            binding = project.character_bindings.get(name)
            if binding and binding_matches_slot(binding, slot_id):
                character.selected_voice = binding.voice_id
                character.provider = binding.provider
                character.provider_voice_id = binding.voice_id
                character.provider_voice_name = binding.voice_name
                character.binding_source = "project"
                character.locked = binding.locked
            else:
                character.selected_voice = slot_id
                character.binding_source = "unbound"
                character.locked = True
        else:
            character.selected_voice = slot_id
            character.binding_source = "preview"
            character.locked = True
    response = ParseResponse(
        episode=payload.episode,
        drama_id=payload.drama_id,
        episode_id=payload.episode_id,
        beats=beats,
        characters=characters,
    )
    if payload.drama_id and payload.episode_id:
        project_store.save_episode_parse(payload.drama_id, payload.episode_id, response)
    return response


@app.post(f"{settings.api_prefix}/generate")
async def generate(payload: GenerateRequest, current_user: AuthUser = Depends(get_current_user)):
    ensure_project_access(payload.drama_id, current_user)
    payload.user_id = current_user.id
    payload.username = current_user.username
    try:
        snapshot = await job_manager.create_job(payload)
        project_store.update_episode(
            payload.drama_id,
            payload.episode_id,
            DramaEpisodeUpdateRequest(
                episode=payload.episode,
                script_text=payload.script_text,
                content_tags=payload.content_tags,
            ),
        )
        project_store.save_episode_job(payload.drama_id, payload.episode_id, snapshot)
        return snapshot
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="任务不存在") from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get(f"{settings.api_prefix}/jobs/{{job_id}}")
async def get_job(job_id: str, current_user: AuthUser = Depends(get_current_user)):
    try:
        snapshot = await job_manager.get_job(job_id)
        if snapshot.drama_id:
            ensure_project_access(snapshot.drama_id, current_user)
        if snapshot.drama_id and snapshot.episode_id:
            project_store.save_episode_job(snapshot.drama_id, snapshot.episode_id, snapshot)
        return snapshot
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Job not found") from exc


@app.post(f"{settings.api_prefix}/jobs/{{job_id}}/retry")
async def retry_beat(job_id: str, payload: RetryBeatRequest, current_user: AuthUser = Depends(get_current_user)):
    try:
        current_snapshot = await job_manager.get_job(job_id)
        if current_snapshot.drama_id:
            ensure_project_access(current_snapshot.drama_id, current_user)
        snapshot = await job_manager.retry_beat(job_id, payload.beat)
        if snapshot.drama_id and snapshot.episode_id:
            project_store.save_episode_job(snapshot.drama_id, snapshot.episode_id, snapshot)
        return snapshot
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


def _resolve_job_file(job_id: str, relative_path: str) -> Path:
    base = settings.jobs_dir / job_id
    target = (base / relative_path).resolve()
    if not str(target).startswith(str(base.resolve())):
        raise HTTPException(status_code=400, detail="Invalid file path")
    if not target.exists():
        raise HTTPException(status_code=404, detail="File not found")
    return target


@app.get(f"{settings.api_prefix}/jobs/{{job_id}}/download")
async def download_job(job_id: str):
    job_dir = settings.jobs_dir / job_id
    if not job_dir.exists():
        raise HTTPException(status_code=404, detail="Job not found")
    zip_files = list(job_dir.glob("*_audio_bundle.zip"))
    if not zip_files:
        raise HTTPException(status_code=404, detail="Bundle not ready")
    return FileResponse(zip_files[0], filename=zip_files[0].name, media_type="application/zip")


@app.get(f"{settings.api_prefix}/jobs/{{job_id}}/files/{{file_path:path}}")
async def job_file(job_id: str, file_path: str):
    target = _resolve_job_file(job_id, file_path)
    return FileResponse(target)


@app.get(f"{settings.api_prefix}/bgm/jobs/{{job_id}}/files/{{filename}}")
async def bgm_file(job_id: str, filename: str, download: bool = False):
    job_dir = bgm_store.job_dir(job_id).resolve()
    target = (job_dir / filename).resolve()
    if not str(target).startswith(str(job_dir)):
        raise HTTPException(status_code=400, detail="Invalid file path")
    if not target.exists():
        raise HTTPException(status_code=404, detail="BGM file not found")
    if download:
        return FileResponse(target, media_type="audio/mpeg", filename=filename)
    return FileResponse(target, media_type="audio/mpeg")


@app.get(f"{settings.api_prefix}/tts/previews/{{filename}}")
async def preview_file(filename: str):
    target = (settings.runtime_dir / "previews" / filename).resolve()
    preview_root = (settings.runtime_dir / "previews").resolve()
    if not str(target).startswith(str(preview_root)):
        raise HTTPException(status_code=400, detail="Invalid preview path")
    if not target.exists():
        raise HTTPException(status_code=404, detail="Preview not found")
    return FileResponse(target, media_type="audio/mpeg")


@app.get("/")
async def frontend_index():
    if not _FRONTEND_INDEX.exists():
        raise HTTPException(status_code=404, detail="Frontend build not found")
    return FileResponse(_FRONTEND_INDEX)


@app.get("/{full_path:path}")
async def frontend_spa(full_path: str):
    normalized_api_prefix = settings.api_prefix.lstrip("/")
    if full_path == normalized_api_prefix or full_path.startswith(f"{normalized_api_prefix}/"):
        raise HTTPException(status_code=404, detail="Not found")
    if not _FRONTEND_INDEX.exists():
        raise HTTPException(status_code=404, detail="Frontend build not found")
    candidate = (_FRONTEND_DIST_DIR / full_path).resolve()
    if str(candidate).startswith(str(_FRONTEND_DIST_DIR.resolve())) and candidate.exists() and candidate.is_file():
        return FileResponse(candidate)
    return FileResponse(_FRONTEND_INDEX)
