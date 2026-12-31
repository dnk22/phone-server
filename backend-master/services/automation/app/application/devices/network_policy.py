"""Master policy cache: authenticated, bounded, no fallback on invalid/stale data."""
import asyncio
import time
from datetime import UTC, datetime
from typing import Literal
from urllib.parse import urlsplit

import httpx
from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictInt

from app.core.config import get_settings


class PolicyRow(BaseModel):
    model_config = ConfigDict(extra="forbid")
    device_id: str = Field(pattern=r"^device-[a-f0-9]{20}$")
    agent_id: str = Field(min_length=36, max_length=36)
    version: StrictInt = Field(ge=1)
    lan_access: Literal["inherit", "allow", "deny"]
    wan_stream: Literal["inherit", "allow", "deny"]
    valid: StrictBool


class Snapshot(BaseModel):
    model_config = ConfigDict(extra="forbid")
    enabled: StrictBool
    policies: list[PolicyRow] = Field(max_length=4096)


class PolicyCache:
    def __init__(self):
        self.snapshot: Snapshot | None = None
        self.rows: dict[str, PolicyRow] = {}
        self.observed = 0.0
        self.observed_at = None
        self.lock = asyncio.Lock()
        self.client = None

    async def close(self):
        if self.client is not None:
            await self.client.aclose()
            self.client = None

    @staticmethod
    def configured():
        return bool(getattr(get_settings(), "AGENT_INTERNAL_KEY", ""))

    def fresh(self):
        return self.snapshot is not None and self.observed_at is not None and time.monotonic() - self.observed < 30

    def accept(self, payload):
        snapshot = Snapshot.model_validate(payload)
        rows = {x.device_id: x for x in snapshot.policies}
        if len(rows) != len(snapshot.policies):
            raise ValueError("Duplicate binding")
        for key, previous in self.rows.items():
            current = rows.get(key)
            if current is None or current.version < previous.version or (
                current.version == previous.version and
                current.model_dump(exclude={"valid"}) != previous.model_dump(exclude={"valid"})
            ):
                raise ValueError("Policy revision regressed")
        self.snapshot, self.rows = snapshot, rows
        self.observed = time.monotonic()
        self.observed_at = datetime.now(UTC)

    async def refresh(self, force=False):
        if not self.configured():
            return
        async with self.lock:
            if not force and self.fresh() and time.monotonic() - self.observed < 5:
                return
            cfg = get_settings()
            try:
                url = urlsplit(cfg.CORE_INTERNAL_URL)
                if (url.scheme not in ("http", "https") or url.hostname not in ("localhost", "127.0.0.1", "::1")
                        or url.username or url.password or url.path not in ("", "/") or url.query or url.fragment
                        or len(cfg.AGENT_INTERNAL_KEY) < 32):
                    raise ValueError("Invalid Core address")
                if self.client is None:
                    self.client = httpx.AsyncClient(timeout=3, trust_env=False, limits=httpx.Limits(max_connections=4, max_keepalive_connections=2))
                result = await self.client.get(cfg.CORE_INTERNAL_URL.rstrip("/") + "/internal/network-policies",
                                               headers={"Authorization": "Bearer " + cfg.AGENT_INTERNAL_KEY})
                result.raise_for_status()
                self.accept(result.json())
            except (httpx.HTTPError, ValueError, TypeError):
                # Failure invalidates current admissions immediately. Preserve prior rows
                # against revision regressions; never fall back to the old allowlist.
                self.observed = 0.0
                self.observed_at = None

    def decision(self, device_id, agent_id, kind):
        cfg = get_settings()
        env = cfg.PHONE_LAN_DEVICE_IDS if kind == "lan" else cfg.PHONE_STREAM_OVERLAY_DEVICE_IDS
        legacy = device_id in {v.strip() for v in env.split(",")}
        if not self.configured():
            return legacy, "inherited", 0
        if not self.fresh():
            return False, "unknown", None
        row = self.rows.get(device_id)
        if row is None:
            return legacy, "inherited", 0
        if not row.valid or row.agent_id != agent_id:
            return False, "unknown", None
        if not self.snapshot.enabled:
            # Managed rows cannot silently revert when the host switch is turned off.
            return False, "host_disabled", row.version
        value = row.lan_access if kind == "lan" else row.wan_stream
        return (legacy, "inherited", row.version) if value == "inherit" else (value == "allow", "explicit", row.version)

    def allows(self, device_id, agent_id, kind):
        return self.decision(device_id, agent_id, kind)[0]


policy = PolicyCache()
