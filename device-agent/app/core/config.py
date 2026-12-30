import os
import ssl
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit


@dataclass(frozen=True)
class Settings:
    origin: str
    name: str
    home: Path
    port: int
    ca: str | None = None
    root_telemetry: bool = False
    candidates: tuple[str, ...] = ()
    discovery_enabled: bool = False
    discovery_interface: str = ""
    usb_reverse_enabled: bool = False
    # Dial overrides are runtime-only. Never written as trusted identity.
    dial_host: str | None = None
    dial_port: int | None = None
    route_source: str = "configured"
    route_interface: str = ""
    dial_expires: float | None = None
    dial_source: str | None = None
    lan_origins: tuple[str, ...] = ()

    @classmethod
    def load(cls):
        origin = os.environ["MASTER_URL"].rstrip("/")
        url = urlsplit(origin)
        local = url.hostname in ("localhost", "127.0.0.1", "::1")
        if (
            not origin.startswith(("https://", "http://"))
            or not url.hostname
            or url.path
            or url.username is not None
            or url.query
            or url.fragment
            or any(c.isspace() or c in "\\?#" for c in origin)
            or url.port == 0
            or not (url.scheme == "https" or (local and url.scheme == "http"))
        ):
            raise ValueError("Expected a single HTTPS origin or loopback HTTP")
        name = os.environ["AGENT_NAME"].strip()
        port = int(os.getenv("SSH_PORT", "18022"))
        if not 1 <= len(name) <= 80 or not 1 <= port <= 65535:
            raise ValueError("Invalid name or port")
        from app.master_trust import https_origin

        raw = os.getenv("MASTER_ENDPOINTS", "")
        candidates = tuple(dict.fromkeys(https_origin(x.strip()) for x in raw.split(",") if x.strip()))
        if len(candidates) > 7:
            raise ValueError("Too many Master endpoints")
        lan_origins = tuple(dict.fromkeys(https_origin(x.strip()) for x in
                            os.getenv("MASTER_LAN_ORIGINS", "").split(",") if x.strip()))
        if lan_origins and not set(lan_origins) <= {https_origin(origin), *candidates}:
            raise ValueError("LAN origins must be configured endpoints")
        return cls(
            origin,
            name,
            Path(os.getenv("SERVER_HOME", Path.home() / "server")),
            port,
            os.getenv("MASTER_CA"),
            os.getenv("AGENT_ROOT_TELEMETRY", "false").lower() == "true",
            candidates,
            os.getenv("MASTER_DISCOVERY_ENABLED", "false").lower() == "true",
            os.getenv("MASTER_DISCOVERY_INTERFACE", ""),
            os.getenv("MASTER_USB_REVERSE_ENABLED", "false").lower() == "true",
            lan_origins=lan_origins,
        )

    def tls(self):
        return (
            ssl.create_default_context(cafile=self.ca)
            if self.origin.startswith("https://")
            else None
        )

    def websocket(self, path):
        if path != "/ws/v1/device-agents":
            raise ValueError("Unexpected WebSocket path")
        return "ws" + self.origin[4:] + path
