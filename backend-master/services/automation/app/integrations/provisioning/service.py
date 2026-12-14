import asyncio
import fcntl
import subprocess
from typing import Literal

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field, SecretStr

from app.dependencies import get_container

from .artifacts import CACHE, bundle, release, verify_apks
from .target import Gate, Target


class Phase(BaseModel):
    model_config = ConfigDict(extra="forbid")
    device_id: str = Field(pattern=r"^device-[0-9a-f]{20}$")
    operation: Literal["install", "update", "rollback", "uninstall", "repair"]
    phase: Literal[
        "identify", "runtime", "packages", "apply", "verify", "inspect", "refresh"
    ]
    binding: str = ""
    release: str = ""
    fingerprint: str = ""
    ticket: SecretStr | None = None


def perform(serial, physical, body):
    with (CACHE / (body.device_id + ".lock")).open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        target = Target(serial, physical, body.device_id)
        if body.phase == "identify":
            return {"binding": target.binding, "release": release()}
        if target.binding != body.binding or release() != body.release:
            raise Gate("USB target or reviewed release changed. Cancel and review")
        install = body.operation == "install"
        if body.phase == "runtime":
            target.preflight()
            verify_apks()
            bundle(body.release, "preflight")
            changed = target.runtime(install)
            if install:
                return {
                    "message": target.assist(),
                    "prepared": True,
                    "skipped": not changed,
                }
            return {
                "message": "Verified installed APK hashes and USB target",
                "skipped": True,
            }
        target.runtime(False)
        if body.phase == "packages" and install:
            target.first_launch()
            target.pin(body.fingerprint)
        from .native import execute, refresh_invitation

        if body.phase == "refresh":
            return refresh_invitation(target, body)

        return execute(target, body)


async def execute_phase(body):
    device = await get_container().devices.get(body.device_id)
    if not device.adb_usb:
        raise HTTPException(409, "USB required")
    try:
        return await asyncio.to_thread(
            perform, device.adb_usb.serial, device.physical_id, body
        )
    except Gate as error:
        return {"wait": True, "message": str(error)}
    except (OSError, ValueError, IndexError, subprocess.SubprocessError):
        return {
            "failed": True,
            "message": "Verification failed. Check USB, artifacts, Termux and SSH locally",
        }
