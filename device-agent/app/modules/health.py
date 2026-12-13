from __future__ import annotations

import asyncio
import logging
import re
import shutil
import subprocess
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

from .root_telemetry import RootTelemetry

_POWERED = re.compile(r"^[ \t]*(AC|USB|Wireless|Dock) powered:[ \t]*(true|false)", re.MULTILINE)
_STATUS = {1: "unknown", 2: "charging", 3: "discharging", 4: "not_charging", 5: "full"}
_HEALTH = {1: "unknown", 2: "good", 3: "overheat", 4: "dead", 5: "over_voltage", 6: "unspecified_failure", 7: "cold"}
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
        root_telemetry: bool = False,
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
        self.root = RootTelemetry(root_telemetry)
        self._memory_available: bool | None = None

    async def snapshot(self) -> dict[str, object] | None:
        async with self._lock:
            now = time.monotonic()
            if now - self._last_refresh < self._refresh_seconds:
                return self._latest

            include_storage = (
                now - self._last_storage_refresh >= self._storage_refresh_seconds
            )
            fast_task = asyncio.to_thread(_collect_fast_health, self.root)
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
            self._previous_cpu_times = fast.cpu_times
            memory_available = fast.memory.get("used_bytes") is not None
            if self._memory_available != memory_available:
                if not memory_available:
                    logging.warning("RAM telemetry unavailable: check native /proc/meminfo MemTotal/MemAvailable")
                elif self._memory_available is False:
                    logging.info("RAM telemetry restored")
                self._memory_available = memory_available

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


def _collect_fast_health(root: RootTelemetry | None = None) -> FastHealth:
    return FastHealth(
        battery=_collect_battery(root),
        cpu_times=_read_cpu_times(root),
        memory=_read_memory(),
        uptime_seconds=_read_uptime(),
    )


def _collect_battery(root: RootTelemetry | None = None) -> dict[str, object]:
    executable = shutil.which("dumpsys")
    if executable is None and Path("/system/bin/dumpsys").is_file():
        executable = "/system/bin/dumpsys"
    output = ""
    if executable:
        try:
            result = subprocess.run(
                [executable, "battery"], check=False, capture_output=True,
                text=True, timeout=3,
            )
            output = result.stdout if result.returncode == 0 else ""
        except (OSError, subprocess.SubprocessError):
            pass
    battery = _parse_battery(output)
    # Keep a valid native sample; use a single root sample when essential
    # fields are missing. Do not combine charging status from different reads.
    if root and root.enabled and any(battery[k] is None for k in ("level_percent", "temperature_c", "status")):
        privileged = _parse_battery(root.read("battery") or "")
        if privileged["level_percent"] is not None:
            return privileged
    return battery


def _parse_battery(output: str) -> dict[str, object]:
    def number(key: str, minimum: int, maximum: int) -> int | None:
        match = re.search(r"^[ \t]*" + re.escape(key) + r":[ \t]*(-?\d+)[ \t]*$", output, re.MULTILINE)
        if not match:
            return None
        value = int(match.group(1))
        return value if minimum <= value <= maximum else None

    level = number("level", 0, 100)
    scale = number("scale", 1, 100000)
    if scale is None and re.search(r"^[ \t]*scale:", output, re.MULTILINE):
        level = None
    elif scale is not None and scale != 100:
        raw = number("level", 0, scale)
        level = round(raw * 100 / scale) if raw is not None else None
    status = _STATUS.get(number("status", 1, 5))
    powered = _POWERED.findall(output)
    sources = [name.lower() for name, value in powered if value == "true"]
    temperature = number("temperature", -400, 1500)
    technology = re.search(r"^[ \t]*technology:[ \t]*([^\r\n]{1,32})$", output, re.MULTILINE)
    return {
        "level_percent": level,
        "charging": None if status in (None, "unknown") else status == "charging",
        "temperature_c": temperature / 10 if temperature is not None else None,
        "status": status,
        "health": _HEALTH.get(number("health", 1, 7)),
        "plugged": bool(sources) if powered else None,
        "power_sources": sources if powered else None,
        "voltage_mv": number("voltage", 0, 30000),
        "charge_counter_uah": number("Charge counter", 0, 100000000),
        "max_charging_current_ua": number("Max charging current", 0, 100000000),
        "max_charging_voltage_uv": number("Max charging voltage", 0, 100000000),
        "technology": technology.group(1).strip() if technology else None,
    }


def _read_cpu_times(root: RootTelemetry | None = None) -> CpuTimes | None:
    try:
        output = Path("/proc/stat").read_text()
    except OSError:
        output = ""
    parsed = _parse_cpu_times(output)
    if parsed is None and root and root.enabled:
        parsed = _parse_cpu_times(root.read("cpu") or "")
    return parsed


def _parse_cpu_times(output: str) -> CpuTimes | None:
    line = next((line for line in output.splitlines() if line.startswith("cpu ")), "")
    try:
        values = [int(value) for value in line.split()[1:]]
    except ValueError:
        return None
    if len(values) < 4 or any(value < 0 for value in values):
        return None
    idle = values[3] + (values[4] if len(values) > 4 else 0)
    non_idle = sum(values[index] for index in (0, 1, 2, 5, 6, 7) if index < len(values))
    return CpuTimes(total=idle + non_idle, idle=idle)


def _cpu_usage(previous: CpuTimes | None, current: CpuTimes | None) -> float | None:
    if previous is None or current is None:
        return None
    total_delta = current.total - previous.total
    idle_delta = current.idle - previous.idle
    if total_delta <= 0 or not 0 <= idle_delta <= total_delta:
        return None
    usage = (total_delta - idle_delta) * 100 / total_delta
    return round(usage, 1)


def _read_memory() -> dict[str, object]:
    try:
        output = Path("/proc/meminfo").read_text()
    except OSError:
        output = ""
    return _parse_memory(output)


def _parse_memory(output: str) -> dict[str, object]:
    values: dict[str, int] = {}
    for line in output.splitlines():
        match = re.match(r"(\w+):[ \t]+(\d+)[ \t]+kB[ \t]*$", line)
        if match:
            values[match.group(1)] = int(match.group(2)) * 1024
    total = values.get("MemTotal")
    available = values.get("MemAvailable")
    if total is None or total <= 0:
        total = None
    if total is None or available is None or not 0 <= available <= total:
        available = None
    return {
        "used_bytes": total - available if total is not None and available is not None else None,
        "physical_total_bytes": _normalize_capacity(total, _RAM_TIERS_BYTES),
        "usable_total_bytes": total,
        "available_bytes": available,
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
