import asyncio
import re
from datetime import UTC, datetime, timedelta
from typing import Annotated, Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Path
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError

from app.core.authorization.dependencies import require_all_permissions
from app.database.session import get_db_session, get_sessionmaker
from app.modules.identity.dependencies import AuthContext
from sqlalchemy.ext.asyncio import AsyncSession

from .definitions import DEPLOY, VIEW
from .enrollment import event, issue, lock_identity
from .models import audit, jobs, nodes, tickets
from .transport import request

router = APIRouter(prefix="/nodes/{device_id}/deployment")
Actor = Annotated[AuthContext, Depends(require_all_permissions(VIEW, DEPLOY))]
DB = Annotated[AsyncSession, Depends(get_db_session)]
Device = Annotated[str, Path(pattern=r"^device-[a-f0-9]{20}$")]
Operation = Literal["install", "update", "repair", "rollback", "uninstall"]
Phase = Literal["pending", "running", "waiting_for_user", "completed", "skipped", "failed"]
PHASES = ("runtime", "packages", "apply", "verify")


class Start(BaseModel):
    model_config = ConfigDict(extra="forbid")
    operation: Operation
    confirm: str = ""
    recovery_verified: bool = False


class Transition(BaseModel):
    model_config = ConfigDict(extra="forbid")
    version: int
    step: int = Field(ge=0, le=3)
    action: Literal["continue", "cancel"]


class Entry(BaseModel):
    at: datetime
    step: int
    level: Literal["info", "warning", "error"]
    message: str


class Job(BaseModel):
    id: UUID
    device_id: str
    operation: Operation
    state: Literal["running", "waiting_for_user", "completed", "failed", "canceled",
                   "awaiting_connection", "recovery"]
    release: str
    step: int
    version: int
    active: bool
    cancel: bool
    logs: list[Entry]
    groups: list[Phase]
    created_at: datetime
    updated_at: datetime


def record(job, state, message):
    now = datetime.now(UTC)
    level = "error" if state == "failed" else "info" if state in ("running", "completed") else "warning"
    if re.search(r"(?i)bearer|credential|password|private key|token=|[\w-]{43}(?![\w-])", message) and not (
        message.startswith("Compare this SSH fingerprint") or message.startswith("Open Termux, Boot")
    ):
        message = "Private output suppressed"
    entry = dict(at=now.isoformat(), level=level, step=job["step"], message=message[:900])
    job.update(state=state, updated_at=now, version=job["version"] + 1,
               logs=job["logs"][-79:] + [entry], active=state not in ("completed", "canceled"))
    if state != "canceled":
        job["groups"][job["step"]] = (
            "waiting_for_user" if state in ("awaiting_connection", "recovery") else state
        )


async def save(db, job):
    await db.execute(update(jobs).where(jobs.c.id == job["id"]).values(**job))
    await db.execute(update(audit).where(audit.c.id == job["id"]).values(outcome=job["state"]))
    await db.commit()


async def load(db, key, job_id=None):
    query = select(jobs).where(jobs.c.device_id == key)
    if job_id:
        query = query.where(jobs.c.id == job_id)
    row = (await db.execute(query.order_by(jobs.c.created_at.desc()).limit(1).with_for_update())).mappings().first()
    return dict(row) if row else None


def authorize(user, job):
    if (job["actor"] != user.user_id or job["operation"] == "uninstall") and not user.user.is_system_admin:
        raise HTTPException(403, "Administrator required")


async def eligible(db, key, operation):
    node = (await db.execute(select(nodes).where(nodes.c.device_id == key))).first()
    if (node and node.revoked_at) or bool(node) == (operation == "install"):
        raise HTTPException(409, "Review enrollment before proceeding")


async def dispatch(job, phase, **extra):
    payload = {k: job[k] for k in ("device_id", "binding", "operation", "release")}
    return await request("/provision", dict(payload, phase=phase, **extra), timeout=480)


async def phase_result(db, job):
    phase = PHASES[job["step"]]
    key = job["device_id"]
    op = job["operation"]
    extra = {}
    if phase != "verify" and not (phase == "apply" and op == "install"):
        await eligible(db, key, op)
        await db.commit()
    if phase == "packages":
        match = re.search(r"SHA256:[a-zA-Z0-9+/]{43}$", job["logs"][-2]["message"])
        if match:
            extra["fingerprint"] = match[0]
    if phase == "apply":
        check = await dispatch(job, "inspect")
        if not check.get("ready"):
            return check
        await lock_identity(db)
        await eligible(db, key, op)
        if op == "install":
            extra["ticket"] = (await issue(db, job["actor"], key))["token"]
        else:
            await db.commit()
    result = await dispatch(job, phase, **extra)
    if phase == "verify" and not result.get("verified"):
        return dict(wait=True, message=result["message"])
    if phase == "verify" and result.get("verified"):
        if op == "uninstall":
            await lock_identity(db)
            await db.execute(update(nodes).where(nodes.c.device_id == key).values(
                revoked_at=datetime.now(UTC), credential_digest=None))
            await db.execute(update(tickets).where(tickets.c.device_id == key)
                             .values(expires_at=datetime.now(UTC)))
            await db.execute(event(key, "revoke", job["actor"]))
            await db.commit()
            try:
                await request("/" + key + "/disconnect", {})
            except HTTPException:
                pass
        else:
            for _ in range(8):
                live = await request("/inventory")
                agent = live["items"].get(key, {}).get("agent")
                if (agent and agent.get("health") and agent["services"]["ssh_listening"]
                        and agent["services"]["device-agent"]["state"] == "running"
                        and datetime.fromisoformat(agent["checked_at"]) > job["created_at"]):

                    return result
                await asyncio.sleep(2)
            return dict(awaiting=True, message="Installed. Check Master TLS and Wi-Fi, then verify connection")
    return result


async def worker(key, job_id, version):
    async with get_sessionmaker()() as db:
        while True:
            job = await load(db, key, job_id)
            if not job or job["state"] != "running" or job["version"] != version:
                return
            await db.commit()
            try:
                result = await phase_result(db, job)
            except Exception:
                await db.rollback()
                result = dict(failed=True, message="Operation interrupted. Inspect target before retry")
            job = await load(db, key, job_id)
            if job["version"] != version or job["state"] != "running":
                return
            message = result["message"]
            if job["cancel"]:
                record(job, "canceled", "Stopped after checkpoint. Changes retained")
            elif result.get("wait") or result.get("failed") or result.get("awaiting"):
                state = "failed" if result.get("failed") else "awaiting_connection" if result.get("awaiting") else "waiting_for_user"
                record(job, state, message)
            else:
                record(job, "completed", message)
                if result.get("skipped"):
                    job["groups"][job["step"]] = "skipped"
                if job["step"] < 3:
                    job["step"] += 1
                    if result.get("prepared"):
                        record(job, "waiting_for_user", message)
                    else:
                        record(job, "running", "Checking " + PHASES[job["step"]])
            await save(db, job)
            if job["state"] != "running":
                return
            version = job["version"]


@router.get("", operation_id="latestDeployment")
async def latest(device_id: Device, db: DB, user: Actor) -> Job | None:
    job = await load(db, device_id)
    if job:
        authorize(user, job)
        if job["state"] == "running" and datetime.now(UTC) - job["updated_at"] > timedelta(minutes=10):
            record(job, "recovery", "Worker expired. Inspect existing files and services before resuming")
            await save(db, job)
    return job


@router.post("", operation_id="startDeployment", status_code=202)
async def start(device_id: Device, body: Start, db: DB, user: Actor, tasks: BackgroundTasks) -> Job:
    if body.operation == "uninstall" and (
        not user.user.is_system_admin or body.confirm != device_id or not body.recovery_verified
    ):
        raise HTTPException(403, "Administrator confirmation and SSH recovery required")
    identified = await request("/provision", dict(device_id=device_id, operation=body.operation, phase="identify"))
    if "binding" not in identified:
        raise HTTPException(409, "Unsupported or protected USB target")
    await lock_identity(db)
    await eligible(db, device_id, body.operation)
    job = dict(id=uuid4(), device_id=device_id, actor=user.user_id, operation=body.operation,
               binding=identified["binding"], release=identified["release"], step=0, version=0,
               cancel=False, logs=[], groups=["pending"] * 4, created_at=datetime.now(UTC))
    record(job, "running", "Verifying USB, space, power and signed APKs")
    try:
        await db.execute(jobs.insert().values(**job))
        await db.execute(event(device_id, body.operation, user.user_id, "started", job["id"]))
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(409, "Active deployment exists") from None
    tasks.add_task(worker, device_id, job["id"], job["version"])
    return job


def transition(job, body):
    if not job or not job["active"] or job["version"] != body.version or job["step"] != body.step:
        raise HTTPException(409, "Expired gate")
    if body.action == "cancel":
        if job["state"] == "running":
            if job["cancel"]:
                raise HTTPException(409, "Already canceling")
            job["cancel"] = True
        else:
            record(job, "canceled", "Canceled. Existing changes retained")
    elif job["state"] == "running" or job["cancel"]:
        raise HTTPException(409, "Worker busy")
    else:
        record(job, "running", "Operator requested revalidation")


@router.post("/{job_id}", operation_id="resumeDeployment", status_code=202)
async def resume(device_id: Device, job_id: UUID, body: Transition, db: DB, user: Actor,
                 tasks: BackgroundTasks) -> Job:
    job = await load(db, device_id, job_id)
    if not job:
        raise HTTPException(404, "Unknown job")
    authorize(user, job)
    transition(job, body)
    await db.execute(event(device_id, body.action, user.user_id))
    await save(db, job)
    if body.action == "continue":
        tasks.add_task(worker, device_id, job_id, job["version"])
    return job
