from __future__ import annotations

import base64
import hashlib
import json
import os
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from urllib.parse import quote

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.exceptions import InvalidTag

from app.core.errors import ServiceError
from app.domain.video_download.models import UpstreamRequestHeaders


class StreamTicketService:
    def __init__(self, *, secret: str, stream_base_url: str, public_base_url: str, ttl_seconds: int) -> None:
        self._cipher = AESGCM(hashlib.sha256(secret.encode()).digest())
        self._stream_base_url = stream_base_url.rstrip("/")
        self._public_base_url = public_base_url.rstrip("/")
        self._ttl_seconds = ttl_seconds

    def issue_upstream(
        self,
        *,
        upstream_url: str,
        filename: str,
        content_type: str,
        headers: UpstreamRequestHeaders | None = None,
    ) -> tuple[str, datetime]:
        payload: dict[str, Any] = {
            "kind": "upstream",
            "url": upstream_url,
            "filename": filename,
            "content_type": content_type,
        }
        if headers is not None:
            payload["headers"] = {
                key: value
                for key, value in {
                    "user_agent": headers.user_agent,
                    "referer": headers.referer,
                    "origin": headers.origin,
                }.items()
                if value is not None
            }
        token, expires_at = self._issue(payload)
        return f"{self._stream_base_url}/d/{token}", expires_at

    def issue_processed(self, *, job_id: str, path: Path, filename: str) -> str:
        token, _ = self._issue(
            {
                "kind": "processed",
                "job_id": job_id,
                "path": str(path),
                "filename": filename,
            }
        )
        return f"{self._public_base_url}/files/{quote(token, safe='')}"

    def read_processed(self, token: str) -> dict[str, Any]:
        payload = self._decrypt(token)
        if payload.get("kind") != "processed":
            raise ServiceError("INVALID_URL", "Download ticket không hợp lệ.", status_code=403)
        return payload

    def _issue(self, payload: dict[str, Any]) -> tuple[str, datetime]:
        expires_at = datetime.now(UTC) + timedelta(seconds=self._ttl_seconds)
        payload["exp"] = int(expires_at.timestamp())
        nonce = os.urandom(12)
        encrypted = self._cipher.encrypt(nonce, json.dumps(payload, separators=(",", ":")).encode(), None)
        token = base64.urlsafe_b64encode(nonce + encrypted).rstrip(b"=").decode()
        return token, expires_at

    def _decrypt(self, token: str) -> dict[str, Any]:
        try:
            padding = "=" * (-len(token) % 4)
            raw = base64.urlsafe_b64decode(token + padding)
            payload = json.loads(self._cipher.decrypt(raw[:12], raw[12:], None))
        except (ValueError, TypeError, json.JSONDecodeError, InvalidTag) as exc:
            raise ServiceError("INVALID_URL", "Download ticket không hợp lệ.", status_code=403) from exc
        if not isinstance(payload, dict) or int(payload.get("exp", 0)) <= int(datetime.now(UTC).timestamp()):
            raise ServiceError("INVALID_URL", "Download ticket đã hết hạn hoặc không hợp lệ.", status_code=403)
        return payload
