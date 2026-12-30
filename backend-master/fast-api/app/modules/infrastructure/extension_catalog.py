"""Closed, reviewed extension catalog. No dynamic imports or directory scanning."""
from hashlib import sha256
from pathlib import Path
import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

ID = r"^[a-z][a-z0-9-]{0,39}$"
VERSION = r"^[0-9]+\.[0-9]+\.[0-9]+(?:-[a-z0-9.-]+)?$"
DIGEST = r"^[0-9a-f]{64}$"
FILENAME = r"^[a-zA-Z0-9][a-zA-Z0-9._-]{0,95}$"
Operation = Literal["setup", "configure", "update", "uninstall", "rollback", "start", "stop", "restart", "enable", "disable"]
DISRUPTIVE = {"uninstall", "rollback", "update", "stop", "restart", "disable", "configure"}
ROOT = Path(__file__).resolve().parents[5] / "deploy" / "extensions"
# CE-04/05 add explicit reviewed ID -> manifest SHA-256 registrations.
# No fake provider or dynamic discovery of arbitrary packages.
REVIEWED: dict[str, str] = {"stream": "05284d55e1c8218d3bc9ec703d1b8f4ec7ba16aa22644fc94d425a0662be5fbd", "tailscale": "de2775874d346555922426f5ecda290e4c4119da2239b2c59cf6e0a494b5fee2"}


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)


class Artifact(Strict):
    filename: str = Field(pattern=FILENAME)
    sha256: str = Field(pattern=DIGEST)
    provenance: Literal["repo-reviewed", "upstream-reviewed"]
    source: str = Field(pattern=r"^[a-zA-Z0-9][a-zA-Z0-9._:/@+-]{0,159}$")


class Setting(Strict):
    kind: Literal["boolean", "integer", "enum"]
    required: bool = False
    minimum: int | None = None
    maximum: int | None = None
    choices: list[str] = Field(default_factory=list, max_length=16)

    @model_validator(mode="after")
    def coherent(self):
        if self.kind == "integer":
            if (self.minimum is None or self.maximum is None or self.minimum > self.maximum
                    or self.choices or abs(self.minimum) > 10**9 or abs(self.maximum) > 10**9):
                raise ValueError("Invalid integer range")
        elif self.minimum is not None or self.maximum is not None:
            raise ValueError("Unexpected range")
        if self.kind == "enum":
            if not self.choices or len(set(self.choices)) != len(self.choices) or any(
                not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,39}", c) for c in self.choices
            ):
                raise ValueError("Invalid reviewed enum")
        elif self.choices:
            raise ValueError("Unexpected choices")
        return self

    def accept(self, value):
        if self.kind == "boolean":
            return type(value) is bool
        if self.kind == "integer":
            return type(value) is int and self.minimum <= value <= self.maximum
        return type(value) is str and value in self.choices


class Manifest(Strict):
    id: str = Field(pattern=ID)
    version: str = Field(pattern=VERSION, max_length=40)
    title: str = Field(min_length=1, max_length=80)
    kind: Literal["setup-only", "native-service"]
    platforms: list[Literal["android-termux", "linux", "macos"]] = Field(min_length=1, max_length=3)
    target_modes: list[Literal["usb", "agent"]] = Field(min_length=1, max_length=2)
    dependencies: list[str] = Field(default_factory=list, max_length=16)
    capabilities: list[str] = Field(min_length=1, max_length=16)
    operations: list[Operation] = Field(min_length=1, max_length=10)
    config: dict[str, Setting] = Field(default_factory=dict, max_length=16)
    artifacts: list[Artifact] = Field(default_factory=list, max_length=16)
    affects_connectivity: bool = False
    manual_steps: dict[str, str] = Field(default_factory=dict, max_length=16)

    @model_validator(mode="after")
    def coherent(self):
        for values in (self.platforms, self.target_modes, self.dependencies, self.capabilities, self.operations,
                       [a.filename for a in self.artifacts]):
            if len(values) != len(set(values)):
                raise ValueError("Duplicate manifest field")
        if self.kind == "setup-only" and set(self.operations) & {"start", "stop", "restart", "enable", "disable"}:
            raise ValueError("Setup-only extension has no service lifecycle")
        for key in (*self.config, *self.manual_steps, *self.capabilities, *self.dependencies):
            if not re.fullmatch(ID, key):
                raise ValueError("Invalid manifest identifier")
        if any(not text or len(text) > 300 or any(c in text for c in "\r\n\x00")
               for text in self.manual_steps.values()):
            raise ValueError("Invalid assisted instruction")
        return self

    def validate_config(self, config, operation):
        if not isinstance(config, dict) or set(config) - set(self.config):
            raise ValueError("Unreviewed configuration key")
        if operation not in ("setup", "configure") and config:
            raise ValueError("Configuration not accepted for this operation")
        if operation in ("setup", "configure"):
            for key, setting in self.config.items():
                if (setting.required and key not in config) or (key in config and not setting.accept(config[key])):
                    raise ValueError("Invalid reviewed configuration")


class CatalogItem(Strict):
    manifest: Manifest
    release: str = Field(pattern=DIGEST)


def catalog_item(extension_id: str) -> CatalogItem:
    if not re.fullmatch(ID, extension_id) or extension_id not in REVIEWED:
        raise KeyError(extension_id)
    base = ROOT / extension_id
    file = base / "manifest.json"
    if ROOT.is_symlink() or base.is_symlink() or file.is_symlink() or not file.is_file() or file.stat().st_size > 32768:
        raise ValueError("Reviewed manifest unavailable")
    raw = file.read_bytes()
    release = sha256(raw).hexdigest()
    if release != REVIEWED[extension_id]:
        raise ValueError("Manifest digest mismatch")
    manifest = Manifest.model_validate_json(raw)
    if manifest.id != extension_id:
        raise ValueError("Manifest identity mismatch")
    return CatalogItem(manifest=manifest, release=release)


def catalog() -> list[CatalogItem]:
    return [catalog_item(key) for key in sorted(REVIEWED)]
