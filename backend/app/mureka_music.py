from __future__ import annotations

import re

import httpx

from app.settings import settings


class MurekaMusicClient:
    def __init__(self) -> None:
        self.base_url = settings.mureka_api_base.rstrip("/")
        self.timeout = settings.mureka_timeout_sec

    def _api_key(self) -> str:
        if settings.mureka_api_key.strip():
            return settings.mureka_api_key.strip()

        key_file = settings.mureka_api_key_file
        if key_file.exists():
            text = key_file.read_text(encoding="utf-8")
            match = re.search(r"MUREKA_API_KEY=([A-Za-z0-9_\-]+)", text)
            if match:
                return match.group(1)

        raise RuntimeError("未找到可用的 Mureka API Key，请检查配置或示例文档文件")

    async def _request(self, method: str, path: str, *, json_payload: dict | None = None) -> dict:
        headers = {"Authorization": f"Bearer {self._api_key()}"}
        async with httpx.AsyncClient(
            base_url=self.base_url,
            timeout=self.timeout,
            follow_redirects=True,
        ) as client:
            response = await client.request(method, path, headers=headers, json=json_payload)
        if response.is_success:
            return response.json()

        message = response.text
        try:
            payload = response.json()
            message = payload.get("error", {}).get("message") or payload.get("message") or payload.get("detail") or message
        except Exception:
            pass
        raise RuntimeError(f"Mureka 请求失败: {message}")

    async def generate_instrumental(self, *, prompt: str, model: str = "auto", n: int = 1) -> dict:
        payload = {
            "model": model,
            "n": n,
            "prompt": prompt,
        }
        return await self._request("POST", "/v1/instrumental/generate", json_payload=payload)

    async def query_instrumental(self, task_id: str) -> dict:
        return await self._request("GET", f"/v1/instrumental/query/{task_id}")

    async def download_audio(self, url: str) -> bytes:
        async with httpx.AsyncClient(timeout=self.timeout, follow_redirects=True) as client:
            response = await client.get(url)
        response.raise_for_status()
        return response.content


mureka_music_client = MurekaMusicClient()
