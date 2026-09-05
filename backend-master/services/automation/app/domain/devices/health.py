from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True, slots=True)
class BatteryHealth:
    level_percent: int | None = None
    charging: bool | None = None
    temperature_c: float | None = None


@dataclass(frozen=True, slots=True)
class CpuHealth:
    usage_percent: float | None = None
    max_frequency_hz: int | None = None


@dataclass(frozen=True, slots=True)
class MemoryHealth:
    used_bytes: int | None = None
    physical_total_bytes: int | None = None
    usable_total_bytes: int | None = None


@dataclass(frozen=True, slots=True)
class StorageHealth:
    used_bytes: int | None = None
    physical_total_bytes: int | None = None
    usable_total_bytes: int | None = None


@dataclass(frozen=True, slots=True)
class DeviceHealth:
    battery: BatteryHealth
    cpu: CpuHealth
    memory: MemoryHealth
    storage: StorageHealth
    uptime_seconds: int | None
    updated_at: datetime


def health_from_payload(value: object) -> DeviceHealth | None:
    if not isinstance(value, dict):
        return None
    updated_at = _datetime(value.get("updated_at"))
    if updated_at is None:
        return None

    battery = _mapping(value.get("battery"))
    cpu = _mapping(value.get("cpu"))
    memory = _mapping(value.get("memory"))
    storage = _mapping(value.get("storage"))
    return DeviceHealth(
        battery=BatteryHealth(
            level_percent=_bounded_int(battery.get("level_percent"), 0, 100),
            charging=_bool(battery.get("charging")),
            temperature_c=_temperature(battery.get("temperature_c")),
        ),
        cpu=CpuHealth(
            usage_percent=_bounded_float(cpu.get("usage_percent"), 0, 100),
            max_frequency_hz=_non_negative_int(cpu.get("max_frequency_hz")),
        ),
        memory=MemoryHealth(
            used_bytes=_non_negative_int(memory.get("used_bytes")),
            physical_total_bytes=_non_negative_int(memory.get("physical_total_bytes")),
            usable_total_bytes=_non_negative_int(memory.get("usable_total_bytes")),
        ),
        storage=StorageHealth(
            used_bytes=_non_negative_int(storage.get("used_bytes")),
            physical_total_bytes=_non_negative_int(storage.get("physical_total_bytes")),
            usable_total_bytes=_non_negative_int(storage.get("usable_total_bytes")),
        ),
        uptime_seconds=_non_negative_int(value.get("uptime_seconds")),
        updated_at=updated_at,
    )


def _mapping(value: object) -> dict[object, object]:
    return value if isinstance(value, dict) else {}


def _datetime(value: object) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed if parsed.tzinfo is not None else None


def _bool(value: object) -> bool | None:
    return value if isinstance(value, bool) else None


def _non_negative_int(value: object) -> int | None:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        return None
    return value


def _bounded_int(value: object, minimum: int, maximum: int) -> int | None:
    parsed = _non_negative_int(value)
    return parsed if parsed is not None and minimum <= parsed <= maximum else None


def _bounded_float(value: object, minimum: float, maximum: float) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    parsed = float(value)
    return parsed if math.isfinite(parsed) and minimum <= parsed <= maximum else None


def _temperature(value: object) -> float | None:
    return _bounded_float(value, -40, 150)
