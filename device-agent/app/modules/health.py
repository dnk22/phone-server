from __future__ import annotations

import asyncio
import re
import shutil
import subprocess
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

_BATTERY_LEVEL = re.compile(r"^\s*level:\s*(\d+)", re.MULTILINE)
_BATTERY_TEMPERATURE = re.compile(r"^\s*temperature:\s*(-?\d+)", re.MULTILINE)
_POWERED = re.compile(r"^\s*(?:AC|USB|Wireless) powered:\s*(true|false)", re.MULTILINE)
_DATA_FREE = re.compile(r"Data-Free:\s*(\d+)K\s*/\s*(\d+)K total")
_SYSTEM_SIZE = re.compile(r"System Size:\s*(\d+)")
_RAM_TIERS_BYTES = tuple(value * 1024**3 for value in (2, 3, 4, 6, 8, 12, 16, 24))
_STORAGE_TIERS_BYTES = tuple(
    value * 1_000_000_000 for value in (16, 32, 64, 128, 256, 512, 1024, 2048)
)


@dataclass(frozen=True, slots=True)
class CpuTimes:
    total: int
    idle: int


@dataclass(frozen=True, slots=True)
class FastHealth:
    battery: dict[str, object]
    cpu_times: CpuTimes | None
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
        self._last_refresh = -float("inf")
        self._last_storage_refresh = -float("inf")
        self._previous_cpu_times: CpuTimes | None = None
        self._cpu_max_frequency_hz: int | None = None
        self._cpu_max_frequency_loaded = False
        self._storage = _empty_capacity()
        self._latest: dict[str, object] | None = None
        self._lock = asyncio.Lock()

    async def snapshot(self) -> dict[str, object] | None:
        async with self._lock:
            now = time.monotonic()
            if now - self._last_refresh < self._refresh_seconds:
                return self._latest

            include_storage = (
                now - self._last_storage_refresh >= self._storage_refresh_seconds
            )
            fast_task = asyncio.to_thread(_collect_fast_health)
            tasks = [fast_task]
            load_cpu_frequency = not self._cpu_max_frequency_loaded
            if load_cpu_frequency:
                tasks.append(asyncio.to_thread(_read_cpu_max_frequency))
            if include_storage:
                tasks.append(asyncio.to_thread(_collect_storage))
            results = await asyncio.gather(*tasks)
            fast = cast(FastHealth, results[0])
            result_index = 1
            if load_cpu_frequency:
                self._cpu_max_frequency_hz = cast(int | None, results[result_index])
                self._cpu_max_frequency_loaded = True
                result_index += 1
            if include_storage:
                self._storage = cast(dict[str, object], results[result_index])
                self._last_storage_refresh = now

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
                    "max_frequency_hz": self._cpu_max_frequency_hz,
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
        round(int(temperature_match.group(1)) / 10, 1) if temperature_match else None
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
    non_idle_indexes = (0, 1, 2, 5, 6, 7)
    non_idle = sum(values[index] for index in non_idle_indexes if index < len(values))
    return CpuTimes(total=idle + non_idle, idle=idle)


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
        return _empty_capacity()
    for line in lines:
        match = re.match(r"(\w+):\s+(\d+)\s+kB", line)
        if match:
            values[match.group(1)] = int(match.group(2)) * 1024
    total = values.get("MemTotal")
    available = values.get("MemAvailable")
    used = total - available if total is not None and available is not None else None
    return {
        "used_bytes": used,
        "physical_total_bytes": _normalize_capacity(total, _RAM_TIERS_BYTES),
        "usable_total_bytes": total,
    }


def _collect_storage() -> dict[str, object]:
    diskstats = _read_diskstats()
    data_match = _DATA_FREE.search(diskstats)
    system_match = _SYSTEM_SIZE.search(diskstats)
    usable_total = int(data_match.group(2)) * 1024 if data_match else None
    available = int(data_match.group(1)) * 1024 if data_match else None
    physical_total = int(system_match.group(1)) if system_match else None

    if usable_total is not None or physical_total is not None:
        physical_total = physical_total or _normalize_capacity(
            usable_total,
            _STORAGE_TIERS_BYTES,
            minimum_ratio=0.6,
        )
        return _storage_capacity(usable_total, available, physical_total)

    for path in ("/data", "/storage/emulated/0", Path.home()):
        try:
            usage = shutil.disk_usage(path)
        except OSError:
            continue
        physical_total = _normalize_capacity(
            usage.total,
            _STORAGE_TIERS_BYTES,
            minimum_ratio=0.6,
        )
        return _storage_capacity(usage.total, usage.free, physical_total)
    return _empty_capacity()


def _read_uptime() -> int | None:
    try:
        value = Path("/proc/uptime").read_text().split()[0]
        return max(0, int(float(value)))
    except (OSError, IndexError, ValueError):
        try:
            return int(time.clock_gettime(time.CLOCK_BOOTTIME))
        except (AttributeError, OSError):
            return None


def _read_cpu_max_frequency() -> int | None:
    frequencies: list[int] = []
    paths = list(
        Path("/sys/devices/system/cpu/cpufreq").glob("policy*/cpuinfo_max_freq")
    )
    if not paths:
        paths = list(
            Path("/sys/devices/system/cpu").glob("cpu*/cpufreq/cpuinfo_max_freq")
        )
    for path in paths:
        try:
            value = int(path.read_text().strip())
        except (OSError, ValueError):
            continue
        if value > 0:
            frequencies.append(value * 1000 if value < 100_000_000 else value)
    return max(frequencies) if frequencies else None


def _read_diskstats() -> str:
    executable = shutil.which("dumpsys")
    if executable is None and Path("/system/bin/dumpsys").is_file():
        executable = "/system/bin/dumpsys"
    if executable is None:
        return ""
    try:
        result = subprocess.run(
            [executable, "diskstats"],
            check=False,
            capture_output=True,
            text=True,
            timeout=10,
        )
    except (OSError, subprocess.SubprocessError):
        return ""
    return result.stdout if result.returncode == 0 else ""


def _storage_capacity(
    usable_total: int | None,
    available: int | None,
    physical_total: int | None,
) -> dict[str, object]:
    used = (
        max(0, min(physical_total, physical_total - available))
        if physical_total is not None and available is not None
        else None
    )
    return {
        "used_bytes": used,
        "physical_total_bytes": physical_total,
        "usable_total_bytes": usable_total,
    }


def _empty_capacity() -> dict[str, object]:
    return {
        "used_bytes": None,
        "physical_total_bytes": None,
        "usable_total_bytes": None,
    }


def _empty_battery() -> dict[str, object]:
    return {
        "level_percent": None,
        "charging": None,
        "temperature_c": None,
    }


def _valid_temperature(value: float | None) -> float | None:
    return value if value is not None and -40 <= value <= 150 else None


def _normalize_capacity(
    value: int | None,
    tiers: tuple[int, ...],
    *,
    minimum_ratio: float = 0.75,
) -> int | None:
    if value is None or value <= 0:
        return None
    return next(
        (tier for tier in tiers if value <= tier and value / tier >= minimum_ratio),
        None,
    )
