from __future__ import annotations

import asyncio
import re
from dataclasses import dataclass

from app.domain.devices.models import AdbDeviceProbe


class AdbCommandError(RuntimeError):
    pass


@dataclass(frozen=True, slots=True)
class AdbDeviceState:
    serial: str
    state: str
    is_usb: bool = False


class AdbClient:
    def __init__(self, executable: str, timeout_seconds: float) -> None:
        self._executable = executable
        self._timeout_seconds = timeout_seconds

    async def version(self) -> str:
        return await self._run("version")

    async def devices(self) -> list[AdbDeviceState]:
        output = await self._run("devices", "-l")
        states: list[AdbDeviceState] = []
        for line in output.splitlines()[1:]:
            parts = line.strip().split()
            if len(parts) >= 2:
                states.append(AdbDeviceState(serial=parts[0], state=parts[1],
                                             is_usb=any(p.startswith("usb:") for p in parts[2:])))
        return states

    async def probe(self, serial: str) -> AdbDeviceProbe:
        values = await asyncio.gather(
            self._shell(serial, "getprop", "ro.serialno"),
            self._shell(serial, "getprop", "ro.product.model"),
            self._shell(serial, "getprop", "ro.build.version.release"),
            self._shell(serial, "wm", "size"),
        )
        physical_id, model, android_version, raw_size = values
        abi = address = None
        try:
            abi = (await self._shell(serial, "getprop", "ro.product.cpu.abi")).strip()
            raw = await self._shell(serial, "ip", "-4", "addr", "show", "wlan0")
            if match := re.search(r"inet ([0-9.]+)/", raw):
                address = match.group(1)
        except AdbCommandError:
            pass
        size_match = re.search(r"(?:Physical|Override) size:\s*(\d+x\d+)", raw_size)
        return AdbDeviceProbe(
            serial=serial,
            physical_id=physical_id.strip() or serial,
            name=model.strip() or "Android device",
            model=model.strip() or None,
            android_version=android_version.strip() or None,
            abi=abi,
            ip=address,
            resolution=size_match.group(1) if size_match else None,
        )

    async def shell(self, serial: str, *args: str) -> str:
        return await self._shell(serial, *args)

    async def connect_tcpip(self, endpoint: str) -> None:
        output = await self._run("connect", endpoint)
        if (
            "connected to" not in output.lower()
            and "already connected" not in output.lower()
        ):
            raise AdbCommandError("ADB TCP/IP endpoint is unreachable")
        state = (await self._run("-s", endpoint, "get-state")).strip()
        if state != "device":
            raise AdbCommandError("ADB TCP/IP endpoint is not usable")

    async def reboot(self, target: str) -> None:
        await self._run("-s", target, "reboot")

    async def screenshot(self, target: str) -> bytes:
        return await self._run_bytes("-s", target, "exec-out", "screencap", "-p")

    async def _shell(self, serial: str, *args: str) -> str:
        return await self._run("-s", serial, "shell", *args)

    async def _run(self, *args: str) -> str:
        return (await self._run_bytes(*args)).decode(errors="replace")

    async def _run_bytes(self, *args: str) -> bytes:
        try:
            process = await asyncio.create_subprocess_exec(
                self._executable,
                *args,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
        except OSError as exc:
            raise AdbCommandError("ADB executable is unavailable") from exc
        try:
            stdout, stderr = await asyncio.wait_for(
                process.communicate(),
                timeout=self._timeout_seconds,
            )
        except asyncio.CancelledError:
            if process.returncode is None:
                process.kill()
            await process.wait()
            raise
        except TimeoutError as exc:
            process.kill()
            await process.wait()
            raise AdbCommandError("ADB command timed out") from exc
        if process.returncode != 0:
            message = stderr.decode(errors="replace").strip()
            raise AdbCommandError(message or "ADB command failed")
        return stdout
