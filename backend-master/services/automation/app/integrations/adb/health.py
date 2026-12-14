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

_POWERED = re.compile(
    r"^[ \t]*(AC|USB|Wireless|Dock) powered:[ \t]*(true|false)", re.MULTILINE
)
_STATUS = {1: "unknown", 2: "charging", 3: "discharging", 4: "not_charging", 5: "full"}
_HEALTH = {
    1: "unknown",
    2: "good",
    3: "overheat",
    4: "dead",
    5: "over_voltage",
    6: "unspecified_failure",
    7: "cold",
}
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
        self._cpu_max_frequency_hz: dict[str, int | None] = {}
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
        ]
        discover_cpu_frequency = serial not in self._cpu_max_frequency_hz
        if discover_cpu_frequency:
            tasks.extend(
                (
                    self._client.shell(
                        serial,
                        "cat",
                        "/sys/devices/system/cpu/cpufreq/policy*/cpuinfo_max_freq",
                    ),
                    self._client.shell(
                        serial,
                        "cat",
                        "/sys/devices/system/cpu/cpu*/cpufreq/cpuinfo_max_freq",
                    ),
                )
            )
        if include_storage:
            tasks.extend(
                (
                    self._client.shell(serial, "dumpsys", "diskstats"),
                    self._client.shell(serial, "df", "-k", "/data"),
                )
            )
        results = await asyncio.gather(*tasks, return_exceptions=True)

        result_index = 4
        if discover_cpu_frequency:
            self._cpu_max_frequency_hz[serial] = _parse_cpu_max_frequency(
                "\n".join(
                    _result_text(result)
                    for result in results[result_index : result_index + 2]
                )
            )
            result_index += 2
        if include_storage:
            storage = _parse_storage(
                _result_text(results[result_index])
                + "\n__DF__\n"
                + _result_text(results[result_index + 1])
            )
            if storage is not None:
                self._storage[serial] = storage
            self._last_storage_refresh[serial] = now

        cpu_times = _parse_cpu_times(_result_text(results[1]))
        memory = _parse_memory(_result_text(results[2]))
        uptime_seconds = _parse_uptime(_result_text(results[3]))
        usage_percent = _cpu_usage(self._cpu_times.get(serial), cpu_times)
        if cpu_times is None:
            self._cpu_times.pop(serial, None)
        else:
            self._cpu_times[serial] = cpu_times

        return DeviceHealth(
            battery=_parse_battery(_result_text(results[0])),
            cpu=CpuHealth(
                usage_percent=usage_percent,
                max_frequency_hz=self._cpu_max_frequency_hz.get(serial),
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
        self._cpu_max_frequency_hz.pop(serial, None)
        self._storage.pop(serial, None)


def _result_text(result: object) -> str:
    return result if isinstance(result, str) else ""


def _parse_battery(output: str) -> BatteryHealth:
    def number(key: str, minimum: int, maximum: int) -> int | None:
        match = re.search(
            r"^[ \t]*" + re.escape(key) + r":[ \t]*(-?\d+)[ \t]*$", output, re.MULTILINE
        )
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
    technology = re.search(
        r"^[ \t]*technology:[ \t]*([^\r\n]{1,32})$", output, re.MULTILINE
    )
    return BatteryHealth(
        level_percent=level,
        charging=None if status in (None, "unknown") else status == "charging",
        temperature_c=temperature / 10 if temperature is not None else None,
        status=status,
        health=_HEALTH.get(number("health", 1, 7)),
        plugged=bool(sources) if powered else None,
        power_sources=sources if powered else None,
        voltage_mv=number("voltage", 0, 30000),
        charge_counter_uah=number("Charge counter", 0, 100000000),
        max_charging_current_ua=number("Max charging current", 0, 100000000),
        max_charging_voltage_uv=number("Max charging voltage", 0, 100000000),
        technology=technology.group(1).strip() if technology else None,
    )


def _parse_cpu_times(output: str) -> CpuTimes | None:
    line = next((line for line in output.splitlines() if line.startswith("cpu ")), "")
    try:
        values = [int(value) for value in line.split()[1:]]
    except ValueError:
        return None
    if len(values) < 4 or any(value < 0 for value in values):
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
    if total_delta <= 0 or not 0 <= idle_delta <= total_delta:
        return None
    usage = (total_delta - idle_delta) * 100 / total_delta
    return round(usage, 1)


def _parse_memory(output: str) -> MemoryHealth:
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
    return MemoryHealth(
        used_bytes=total - available
        if total is not None and available is not None
        else None,
        physical_total_bytes=_normalize_capacity(total, _RAM_TIERS_BYTES),
        usable_total_bytes=total,
        available_bytes=available,
    )


def _parse_storage(output: str) -> StorageHealth | None:
    data_match = _DATA_FREE.search(output)
    usable_total = int(data_match.group(2)) * 1024 if data_match else None
    available = int(data_match.group(1)) * 1024 if data_match else None
    if usable_total is None or available is None:
        df_output = output.partition("__DF__")[2]
        columns = [line.split() for line in df_output.splitlines() if line.strip()]
        if len(columns) >= 2 and len(columns[-1]) >= 5:
            try:
                usable_total = int(columns[-1][-5]) * 1024
                available = int(columns[-1][-3]) * 1024
            except ValueError:
                pass
    system_match = _SYSTEM_SIZE.search(output)
    physical_total = (
        int(system_match.group(1))
        if system_match and usable_total and int(system_match.group(1)) >= usable_total
        else _normalize_capacity(usable_total, _STORAGE_TIERS_BYTES, minimum_ratio=0.6)
    )
    if usable_total is None and physical_total is None:
        return None
    used = (
        max(0, min(physical_total, physical_total - available))
        if physical_total is not None and available is not None
        else None
    )
    return StorageHealth(
        used_bytes=used,
        physical_total_bytes=physical_total,
        usable_total_bytes=usable_total,
    )


def _parse_uptime(output: str) -> int | None:
    try:
        return max(0, int(float(output.split()[0])))
    except (IndexError, ValueError):
        return None


def _parse_cpu_max_frequency(output: str) -> int | None:
    frequencies: list[int] = []
    for raw_value in output.splitlines():
        try:
            value = int(raw_value.strip())
        except ValueError:
            continue
        if value > 0:
            frequencies.append(value * 1000 if value < 100_000_000 else value)
    return max(frequencies) if frequencies else None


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
