from __future__ import annotations

import asyncio
import re
import time
from dataclasses import dataclass
from datetime import UTC, datetime

from app.domain.devices.health import (
    BatteryHealth,
    CpuHealth,
    DeviceHealth,
    MemoryHealth,
    StorageHealth,
)
from app.integrations.adb.client import AdbClient

_BATTERY_LEVEL = re.compile(r"^\s*level:\s*(\d+)", re.MULTILINE)
_BATTERY_TEMPERATURE = re.compile(r"^\s*temperature:\s*(-?\d+)", re.MULTILINE)
_POWERED = re.compile(r"^\s*(?:AC|USB|Wireless) powered:\s*(true|false)", re.MULTILINE)
_CPU_SENSOR = re.compile(r"(?:^|[-_\s])cpu(?:\d+|[-_\s]|$)", re.IGNORECASE)


@dataclass(frozen=True, slots=True)
class CpuTimes:
    total: int
    idle: int


class AdbHealthCollector:
    def __init__(
        self,
        client: AdbClient,
        *,
        refresh_seconds: float,
        storage_refresh_seconds: float,
    ) -> None:
        self._client = client
        self._refresh_seconds = refresh_seconds
        self._storage_refresh_seconds = storage_refresh_seconds
        self._last_refresh: dict[str, float] = {}
        self._last_storage_refresh: dict[str, float] = {}
        self._cpu_times: dict[str, CpuTimes] = {}
        self._storage: dict[str, StorageHealth] = {}

    async def refresh(self, serial: str) -> DeviceHealth | None:
        now = time.monotonic()
        if now - self._last_refresh.get(serial, 0) < self._refresh_seconds:
            return None
        self._last_refresh[serial] = now

        include_storage = (
            now - self._last_storage_refresh.get(serial, 0)
            >= self._storage_refresh_seconds
        )
        tasks = [
            self._client.shell(serial, "dumpsys", "battery"),
            self._client.shell(serial, "cat", "/proc/stat"),
            self._client.shell(serial, "cat", "/proc/meminfo"),
            self._client.shell(serial, "cat", "/proc/uptime"),
            self._client.shell(serial, "sh", "-c", _CPU_THERMAL_SCRIPT),
        ]
        if include_storage:
            tasks.append(self._client.shell(serial, "df", "-k", "/data"))
        results = await asyncio.gather(*tasks, return_exceptions=True)

        if include_storage:
            storage = _parse_storage(_result_text(results[5]))
            if storage is not None:
                self._storage[serial] = storage
            self._last_storage_refresh[serial] = now

        cpu_times = _parse_cpu_times(_result_text(results[1]))
        memory = _parse_memory(_result_text(results[2]))
        uptime_seconds = _parse_uptime(_result_text(results[3]))
        usage_percent = _cpu_usage(self._cpu_times.get(serial), cpu_times)
        if cpu_times is not None:
            self._cpu_times[serial] = cpu_times

        return DeviceHealth(
            battery=_parse_battery(_result_text(results[0])),
            cpu=CpuHealth(
                usage_percent=usage_percent,
                temperature_c=_parse_cpu_temperature(_result_text(results[4])),
            ),
            memory=memory,
            storage=self._storage.get(serial, StorageHealth()),
            uptime_seconds=uptime_seconds,
            updated_at=datetime.now(UTC),
        )

    def remove(self, serial: str) -> None:
        self._last_refresh.pop(serial, None)
        self._last_storage_refresh.pop(serial, None)
        self._cpu_times.pop(serial, None)
        self._storage.pop(serial, None)


_CPU_THERMAL_SCRIPT = """
for zone in /sys/class/thermal/thermal_zone*; do
  if [ -r "$zone/type" ] && [ -r "$zone/temp" ]; then
    printf '%s|' "$(cat "$zone/type" 2>/dev/null)"
    cat "$zone/temp" 2>/dev/null
  fi
done
""".strip()


def _result_text(result: object) -> str:
    return result if isinstance(result, str) else ""


def _parse_battery(output: str) -> BatteryHealth:
    level_match = _BATTERY_LEVEL.search(output)
    temperature_match = _BATTERY_TEMPERATURE.search(output)
    powered = _POWERED.findall(output)
    level = int(level_match.group(1)) if level_match else None
    temperature = (
        round(int(temperature_match.group(1)) / 10, 1)
        if temperature_match
        else None
    )
    return BatteryHealth(
        level_percent=level if level is not None and 0 <= level <= 100 else None,
        charging=any(value == "true" for value in powered) if powered else None,
        temperature_c=_valid_temperature(temperature),
    )


def _parse_cpu_times(output: str) -> CpuTimes | None:
    line = next((line for line in output.splitlines() if line.startswith("cpu ")), "")
    try:
        values = [int(value) for value in line.split()[1:]]
    except ValueError:
        return None
    if len(values) < 4:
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


def _parse_memory(output: str) -> MemoryHealth:
    values: dict[str, int] = {}
    for line in output.splitlines():
        match = re.match(r"(\w+):\s+(\d+)\s+kB", line)
        if match:
            values[match.group(1)] = int(match.group(2)) * 1024
    total = values.get("MemTotal")
    available = values.get("MemAvailable")
    if available is None:
        parts = [values.get(key) for key in ("MemFree", "Buffers", "Cached")]
        available = sum(parts) if all(value is not None for value in parts) else None
    used = total - available if total is not None and available is not None else None
    percent = round(used * 100 / total, 1) if used is not None and total else None
    return MemoryHealth(
        total_bytes=total,
        used_bytes=used,
        available_bytes=available,
        used_percent=percent,
    )


def _parse_storage(output: str) -> StorageHealth | None:
    lines = [line.split() for line in output.splitlines() if line.strip()]
    if len(lines) < 2 or len(lines[-1]) < 5:
        return None
    columns = lines[-1]
    try:
        total = int(columns[-5]) * 1024
        used = int(columns[-4]) * 1024
        available = int(columns[-3]) * 1024
    except ValueError:
        return None
    percent = round(used * 100 / total, 1) if total else None
    return StorageHealth(
        total_bytes=total,
        used_bytes=used,
        available_bytes=available,
        used_percent=percent,
    )


def _parse_uptime(output: str) -> int | None:
    try:
        return max(0, int(float(output.split()[0])))
    except (IndexError, ValueError):
        return None


def _parse_cpu_temperature(output: str) -> float | None:
    temperatures: list[float] = []
    for line in output.splitlines():
        label, separator, raw_value = line.partition("|")
        if not separator or not _CPU_SENSOR.search(label.strip()):
            continue
        try:
            value = float(raw_value.strip())
        except ValueError:
            continue
        temperature = value / 1000 if abs(value) >= 1000 else value
        valid = _valid_temperature(temperature)
        if valid is not None:
            temperatures.append(valid)
    return round(max(temperatures), 1) if temperatures else None


def _valid_temperature(value: float | None) -> float | None:
    return value if value is not None and -40 <= value <= 150 else None
