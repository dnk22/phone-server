from __future__ import annotations

import asyncio
import re
import shutil
import subprocess
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

_BATTERY_LEVEL = re.compile(r"^\s*level:\s*(\d+)", re.MULTILINE)
_BATTERY_TEMPERATURE = re.compile(r"^\s*temperature:\s*(-?\d+)", re.MULTILINE)
_POWERED = re.compile(r"^\s*(?:AC|USB|Wireless) powered:\s*(true|false)", re.MULTILINE)
_CPU_SENSOR = re.compile(r"(?:^|[-_\s])cpu(?:\d+|[-_\s]|$)", re.IGNORECASE)


@dataclass(frozen=True, slots=True)
class CpuTimes:
    total: int
    idle: int


@dataclass(frozen=True, slots=True)
class FastHealth:
    battery: dict[str, object]
    cpu_times: CpuTimes | None
    cpu_temperature_c: float | None
    memory: dict[str, object]
    uptime_seconds: int | None


class DeviceHealthCollector:
    def __init__(
        self,
        *,
        refresh_seconds: float,
        storage_refresh_seconds: float,
    ) -> None:
        self._refresh_seconds = refresh_seconds
        self._storage_refresh_seconds = storage_refresh_seconds
        self._last_refresh = 0.0
        self._last_storage_refresh = 0.0
        self._previous_cpu_times: CpuTimes | None = None
        self._storage = _empty_usage()
        self._latest: dict[str, object] | None = None
        self._lock = asyncio.Lock()

    async def snapshot(self) -> dict[str, object] | None:
        async with self._lock:
            now = time.monotonic()
            if now - self._last_refresh < self._refresh_seconds:
                return self._latest

            include_storage = (
                now - self._last_storage_refresh
                >= self._storage_refresh_seconds
            )
            fast_task = asyncio.to_thread(_collect_fast_health)
            if include_storage:
                fast, storage = await asyncio.gather(
                    fast_task,
                    asyncio.to_thread(_collect_storage),
                )
                self._storage = storage
                self._last_storage_refresh = now
            else:
                fast = await fast_task

            usage_percent = _cpu_usage(
                self._previous_cpu_times,
                fast.cpu_times,
            )
            if fast.cpu_times is not None:
                self._previous_cpu_times = fast.cpu_times

            self._latest = {
                "battery": fast.battery,
                "cpu": {
                    "usage_percent": usage_percent,
                    "temperature_c": fast.cpu_temperature_c,
                },
                "memory": fast.memory,
                "storage": self._storage,
                "uptime_seconds": fast.uptime_seconds,
                "updated_at": datetime.now(UTC).isoformat(),
            }
            self._last_refresh = now
            return self._latest


def _collect_fast_health() -> FastHealth:
    return FastHealth(
        battery=_collect_battery(),
        cpu_times=_read_cpu_times(),
        cpu_temperature_c=_read_cpu_temperature(),
        memory=_read_memory(),
        uptime_seconds=_read_uptime(),
    )


def _collect_battery() -> dict[str, object]:
    executable = shutil.which("dumpsys")
    if executable is None and Path("/system/bin/dumpsys").is_file():
        executable = "/system/bin/dumpsys"
    if executable is None:
        return _empty_battery()
    try:
        result = subprocess.run(
            [executable, "battery"],
            check=False,
            capture_output=True,
            text=True,
            timeout=3,
        )
    except (OSError, subprocess.SubprocessError):
        return _empty_battery()
    output = result.stdout if result.returncode == 0 else ""
    level_match = _BATTERY_LEVEL.search(output)
    temperature_match = _BATTERY_TEMPERATURE.search(output)
    powered = _POWERED.findall(output)
    level = int(level_match.group(1)) if level_match else None
    temperature = (
        round(int(temperature_match.group(1)) / 10, 1)
        if temperature_match
        else None
    )
    return {
        "level_percent": level if level is not None and 0 <= level <= 100 else None,
        "charging": any(value == "true" for value in powered) if powered else None,
        "temperature_c": _valid_temperature(temperature),
    }


def _read_cpu_times() -> CpuTimes | None:
    try:
        line = Path("/proc/stat").read_text().splitlines()[0]
        values = [int(value) for value in line.split()[1:]]
    except (OSError, IndexError, ValueError):
        return None
    if not line.startswith("cpu ") or len(values) < 4:
        return None
    idle = values[3] + (values[4] if len(values) > 4 else 0)
    return CpuTimes(total=sum(values), idle=idle)


def _cpu_usage(previous: CpuTimes | None, current: CpuTimes | None) -> float | None:
    if previous is None or current is None:
        return None
    total_delta = current.total - previous.total
    idle_delta = current.idle - previous.idle
    if total_delta <= 0 or idle_delta < 0:
        return None
    usage = (total_delta - idle_delta) * 100 / total_delta
    return round(max(0.0, min(100.0, usage)), 1)


def _read_memory() -> dict[str, object]:
    values: dict[str, int] = {}
    try:
        lines = Path("/proc/meminfo").read_text().splitlines()
    except OSError:
        return _empty_usage()
    for line in lines:
        match = re.match(r"(\w+):\s+(\d+)\s+kB", line)
        if match:
            values[match.group(1)] = int(match.group(2)) * 1024
    total = values.get("MemTotal")
    available = values.get("MemAvailable")
    if available is None:
        parts = [values.get(key) for key in ("MemFree", "Buffers", "Cached")]
        available = sum(parts) if all(value is not None for value in parts) else None
    return _normalized_usage(total, available)


def _collect_storage() -> dict[str, object]:
    for path in ("/data", "/storage/emulated/0"):
        try:
            usage = shutil.disk_usage(path)
        except OSError:
            continue
        return _normalized_usage(usage.total, usage.free)
    return _empty_usage()


def _read_uptime() -> int | None:
    try:
        value = Path("/proc/uptime").read_text().split()[0]
        return max(0, int(float(value)))
    except (OSError, IndexError, ValueError):
        return None


def _read_cpu_temperature() -> float | None:
    temperatures: list[float] = []
    for zone in Path("/sys/class/thermal").glob("thermal_zone*"):
        try:
            label = (zone / "type").read_text().strip()
            raw_value = float((zone / "temp").read_text().strip())
        except (OSError, ValueError):
            continue
        if not _CPU_SENSOR.search(label):
            continue
        value = raw_value / 1000 if abs(raw_value) >= 1000 else raw_value
        temperature = _valid_temperature(value)
        if temperature is not None:
            temperatures.append(temperature)
    return round(max(temperatures), 1) if temperatures else None


def _normalized_usage(total: int | None, available: int | None) -> dict[str, object]:
    used = total - available if total is not None and available is not None else None
    percent = round(used * 100 / total, 1) if used is not None and total else None
    return {
        "total_bytes": total,
        "used_bytes": used,
        "available_bytes": available,
        "used_percent": percent,
    }


def _empty_usage() -> dict[str, object]:
    return _normalized_usage(None, None)


def _empty_battery() -> dict[str, object]:
    return {
        "level_percent": None,
        "charging": None,
        "temperature_c": None,
    }


def _valid_temperature(value: float | None) -> float | None:
    return value if value is not None and -40 <= value <= 150 else None
