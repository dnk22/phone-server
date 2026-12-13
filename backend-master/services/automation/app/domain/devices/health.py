from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True, slots=True)
class BatteryHealth:
    level_percent: int | None = None
    charging: bool | None = None
    temperature_c: float | None = None
    status: str | None = None
    health: str | None = None
    plugged: bool | None = None
    power_sources: list[str] | None = None
    voltage_mv: int | None = None
    charge_counter_uah: int | None = None
    max_charging_current_ua: int | None = None
    max_charging_voltage_uv: int | None = None
    technology: str | None = None


@dataclass(frozen=True, slots=True)
class CpuHealth:
    usage_percent: float | None = None
    max_frequency_hz: int | None = None


@dataclass(frozen=True, slots=True)
class MemoryHealth:
    used_bytes: int | None = None
    physical_total_bytes: int | None = None
    usable_total_bytes: int | None = None
    available_bytes: int | None = None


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
            status=_choice(battery.get("status"), ("unknown", "charging", "discharging", "not_charging", "full")),
            health=_choice(battery.get("health"), ("unknown", "good", "overheat", "dead", "over_voltage", "unspecified_failure", "cold")),
            plugged=_bool(battery.get("plugged")),
            power_sources=_sources(battery.get("power_sources")),
            voltage_mv=_bounded_int(battery.get("voltage_mv"), 0, 30000),
            charge_counter_uah=_bounded_int(battery.get("charge_counter_uah"), 0, 100000000),
            max_charging_current_ua=_bounded_int(battery.get("max_charging_current_ua"), 0, 100000000),
            max_charging_voltage_uv=_bounded_int(battery.get("max_charging_voltage_uv"), 0, 100000000),
            technology=_short_string(battery.get("technology")),
        ),
        cpu=CpuHealth(
            usage_percent=_bounded_float(cpu.get("usage_percent"), 0, 100),
            max_frequency_hz=_non_negative_int(cpu.get("max_frequency_hz")),
        ),
        memory=MemoryHealth(
            used_bytes=_non_negative_int(memory.get("used_bytes")),
            available_bytes=_non_negative_int(memory.get("available_bytes")),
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


def _choice(value: object, choices: tuple[str, ...]) -> str | None:
    return value if isinstance(value, str) and value in choices else None


def _sources(value: object) -> list[str] | None:
    if not isinstance(value, list) or len(value) > 4:
        return None
    if any(not isinstance(item, str) or item not in ("ac", "usb", "wireless", "dock") for item in value):
        return None
    return list(dict.fromkeys(value))


def _short_string(value: object) -> str | None:
    return value if isinstance(value, str) and len(value) <= 32 else None
