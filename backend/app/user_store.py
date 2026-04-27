from __future__ import annotations

import hashlib
import json
import secrets
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.models import AuthUser, UserCreateRequest, UserRole, UserUpdateRequest
from app.settings import settings


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class UserStore:
    def __init__(self, path: Path) -> None:
        self.path = path
        self._sessions: dict[str, str] = {}
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            self._write(
                {
                    "users": [
                        self._build_user_record(
                            username=settings.default_admin_username,
                            password=settings.default_admin_password,
                            role=UserRole.admin,
                            active=True,
                        )
                    ]
                }
            )

    def _read(self) -> dict[str, Any]:
        try:
            payload = json.loads(self.path.read_text(encoding="utf-8"))
            if not isinstance(payload.get("users"), list):
                raise ValueError("Invalid users file")
            return payload
        except Exception:
            payload = {"users": []}
            self._write(payload)
            return payload

    def _write(self, payload: dict[str, Any]) -> None:
        self.path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    def _hash_password(self, password: str, salt: str | None = None) -> tuple[str, str]:
        target_salt = salt or secrets.token_hex(16)
        digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), target_salt.encode("utf-8"), 200_000)
        return target_salt, digest.hex()

    def _build_user_record(self, *, username: str, password: str, role: UserRole, active: bool) -> dict[str, Any]:
        now = _now_iso()
        salt, password_hash = self._hash_password(password)
        return {
            "id": f"usr_{uuid.uuid4().hex[:12]}",
            "username": username.strip(),
            "role": role.value,
            "active": active,
            "created_at": now,
            "updated_at": now,
            "password_salt": salt,
            "password_hash": password_hash,
        }

    def _public_user(self, record: dict[str, Any]) -> AuthUser:
        return AuthUser(
            id=record["id"],
            username=record["username"],
            role=UserRole(record["role"]),
            active=bool(record.get("active", True)),
            created_at=record["created_at"],
            updated_at=record["updated_at"],
        )

    def _find_record_by_id(self, user_id: str) -> dict[str, Any] | None:
        return next((item for item in self._read()["users"] if item.get("id") == user_id), None)

    def _find_record_by_username(self, username: str) -> dict[str, Any] | None:
        normalized = username.strip().lower()
        return next((item for item in self._read()["users"] if item.get("username", "").lower() == normalized), None)

    def list_users(self) -> list[AuthUser]:
        return [self._public_user(item) for item in self._read()["users"]]

    def get_user(self, user_id: str) -> AuthUser | None:
        record = self._find_record_by_id(user_id)
        if not record:
            return None
        return self._public_user(record)

    def authenticate(self, username: str, password: str) -> AuthUser | None:
        record = self._find_record_by_username(username)
        if not record or not record.get("active", True):
            return None
        salt = str(record.get("password_salt") or "")
        _, password_hash = self._hash_password(password, salt)
        if not secrets.compare_digest(password_hash, str(record.get("password_hash") or "")):
            return None
        return self._public_user(record)

    def create_session(self, user_id: str) -> str:
        token = secrets.token_urlsafe(32)
        self._sessions[token] = user_id
        return token

    def delete_session(self, token: str) -> None:
        self._sessions.pop(token, None)

    def get_user_by_token(self, token: str) -> AuthUser | None:
        user_id = self._sessions.get(token)
        if not user_id:
            return None
        user = self.get_user(user_id)
        if not user or not user.active:
            self._sessions.pop(token, None)
            return None
        return user

    def create_user(self, payload: UserCreateRequest) -> AuthUser:
        username = payload.username.strip()
        if not username:
            raise ValueError("用户名不能为空")
        if len(payload.password) < 6:
            raise ValueError("密码至少 6 位")
        data = self._read()
        if any(item.get("username", "").lower() == username.lower() for item in data["users"]):
            raise ValueError("用户名已存在")
        record = self._build_user_record(
            username=username,
            password=payload.password,
            role=payload.role,
            active=payload.active,
        )
        data["users"].append(record)
        self._write(data)
        return self._public_user(record)

    def update_user(self, user_id: str, payload: UserUpdateRequest) -> AuthUser:
        data = self._read()
        record = next((item for item in data["users"] if item.get("id") == user_id), None)
        if record is None:
            raise KeyError(user_id)
        if payload.password is not None:
            if len(payload.password) < 6:
                raise ValueError("密码至少 6 位")
            salt, password_hash = self._hash_password(payload.password)
            record["password_salt"] = salt
            record["password_hash"] = password_hash
        if payload.role is not None:
            record["role"] = payload.role.value
        if payload.active is not None:
            record["active"] = payload.active
        record["updated_at"] = _now_iso()
        active_admins = [
            item
            for item in data["users"]
            if item.get("role") == UserRole.admin.value and bool(item.get("active", True))
        ]
        if not active_admins:
            raise ValueError("至少保留一个可用超级管理员")
        self._write(data)
        return self._public_user(record)

    def delete_user(self, user_id: str) -> None:
        data = self._read()
        record = next((item for item in data["users"] if item.get("id") == user_id), None)
        if record is None:
            raise KeyError(user_id)
        remaining = [item for item in data["users"] if item.get("id") != user_id]
        active_admins = [
            item
            for item in remaining
            if item.get("role") == UserRole.admin.value and bool(item.get("active", True))
        ]
        if record.get("role") == UserRole.admin.value and not active_admins:
            raise ValueError("不能删除最后一个可用超级管理员")
        data["users"] = remaining
        self._write(data)
        for token, token_user_id in list(self._sessions.items()):
            if token_user_id == user_id:
                self._sessions.pop(token, None)


user_store = UserStore(settings.users_path)
