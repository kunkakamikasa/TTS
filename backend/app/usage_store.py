from __future__ import annotations

import json
import uuid
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from app.models import UsageSummaryItem, UsageSummaryResponse
from app.settings import settings


SHANGHAI_TZ = timezone(timedelta(hours=8))


def _now_iso() -> str:
    return datetime.now(SHANGHAI_TZ).isoformat()


def _date_from_iso(value: str) -> str:
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(SHANGHAI_TZ).date().isoformat()
    except ValueError:
        return value[:10]


class UsageStore:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def record_tts_usage(
        self,
        *,
        user_id: str | None,
        username: str | None,
        drama_id: str | None,
        drama_name: str | None,
        episode_id: str | None,
        episode: str | None,
        job_id: str,
        beat: int,
        speaker: str,
        provider: str,
        voice_id: str | None,
        character_count: int,
        price_per_1k_chars: float,
        cost: float,
        is_retry: bool,
    ) -> None:
        payload = {
            "id": f"use_{uuid.uuid4().hex[:12]}",
            "created_at": _now_iso(),
            "user_id": user_id,
            "username": username,
            "drama_id": drama_id,
            "drama_name": drama_name,
            "episode_id": episode_id,
            "episode": episode,
            "job_id": job_id,
            "beat": beat,
            "speaker": speaker,
            "provider": provider,
            "voice_id": voice_id,
            "characters": character_count,
            "price_per_1k_chars": price_per_1k_chars,
            "cost": cost,
            "is_retry": is_retry,
        }
        with self.path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(payload, ensure_ascii=False) + "\n")

    def _iter_records(self) -> list[dict[str, Any]]:
        if not self.path.exists():
            return []
        records: list[dict[str, Any]] = []
        for line in self.path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                payload = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(payload, dict):
                records.append(payload)
        return records

    def summarize(self, *, start_date: str | None = None, end_date: str | None = None) -> UsageSummaryResponse:
        groups: dict[tuple[str, str | None, str | None, str | None, str | None, str], dict[str, Any]] = defaultdict(
            lambda: {
                "characters": 0,
                "cost": 0.0,
                "request_count": 0,
            }
        )
        for record in self._iter_records():
            date = _date_from_iso(str(record.get("created_at") or ""))
            if start_date and date < start_date:
                continue
            if end_date and date > end_date:
                continue
            provider = str(record.get("provider") or "unknown")
            key = (
                date,
                record.get("user_id"),
                record.get("username"),
                record.get("drama_id"),
                record.get("drama_name"),
                provider,
            )
            item = groups[key]
            try:
                item["characters"] += int(record.get("characters") or 0)
            except (TypeError, ValueError):
                pass
            try:
                item["cost"] += float(record.get("cost") or 0)
            except (TypeError, ValueError):
                pass
            item["request_count"] += 1

        items = [
            UsageSummaryItem(
                date=date,
                user_id=user_id,
                username=username,
                drama_id=drama_id,
                drama_name=drama_name,
                provider=provider,
                characters=int(values["characters"]),
                cost=round(float(values["cost"]), 6),
                request_count=int(values["request_count"]),
            )
            for (date, user_id, username, drama_id, drama_name, provider), values in groups.items()
        ]
        items.sort(key=lambda item: (item.date, item.username or "", item.drama_name or "", item.provider), reverse=True)
        return UsageSummaryResponse(
            items=items,
            total_characters=sum(item.characters for item in items),
            total_cost=round(sum(item.cost for item in items), 6),
            total_request_count=sum(item.request_count for item in items),
        )


usage_store = UsageStore(settings.usage_path)
