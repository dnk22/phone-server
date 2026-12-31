import asyncio
import re
from datetime import UTC, datetime, timedelta
from typing import Annotated, Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Path
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.authorization.dependencies import require_all_permissions
from app.database.session import get_db_session, get_sessionmaker
from app.modules.identity.dependencies import AuthContext

from .definitions import DEPLOY, VIEW
from .enrollment import event, issue, lock_identity
from .models import audit, jobs, nodes, tickets
from .transport import request
from .admission import reserve, no_stream

router = APIRouter(prefix="/nodes/{device_id}/deployment")
Actor = Annotated[AuthContext, Depends(require_all_permissions(VIEW, DEPLOY))]
DB = Annotated[AsyncSession, Depends(get_db_session)]
Device = Annotated[str, Path(pattern=r"^device-[a-f0-9]{20}$")]
Operation = Literal["install", "update", "repair", "rollback", "uninstall"]
Phase = Literal[
    "pending", "running", "waiting_for_user", "completed", "skipped", "failed"
]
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
    state: Literal[
        "running",
        "waiting_for_user",
        "completed",
        "failed",
        "canceled",
        "awaiting_connection",
        "recovery",
    ]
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
    level = (
        "error"
        if state == "failed"
        else "info"
        if state in ("running", "completed")
        else "warning"
    )
    if re.search(
        r"(?i)bearer|credential|password|private key|token=|[\w-]{43}(?![\w-])", message
    ) and not (
        message.startswith(("Compare this SSH fingerprint", "Open Termux, Boot"))
    ):
        message = "Private output suppressed"
    entry = {
        "at": now.isoformat(),
        "level": level,
        "step": job["step"],
        "message": message[:900],
    }
    # Structured checkpoint: resume reads this, never parses human logs.
    job.setdefault("context", {})
    if state in ("waiting_for_user", "failed", "awaiting_connection", "recovery"):
        job["context"]["last_gate"] = {
            "state": state,
            "step": job["step"],
            "at": now.isoformat(),
            "message": message[:900],
        }
    job.update(
        state=state,
        updated_at=now,
        version=job["version"] + 1,
        logs=job["logs"][-79:] + [entry],
        active=state not in ("completed", "canceled"),
    )
    if state == "canceled":
        job["groups"][job["step"]] = "pending"
    else:
        job["groups"][job["step"]] = (
            "waiting_for_user"
            if state in ("awaiting_connection", "recovery")
            else state
        )


async def save(db, job):
    await db.execute(update(jobs).where(jobs.c.id == job["id"]).values(**job))
    await db.execute(
        update(audit).where(audit.c.id == job["id"]).values(outcome=job["state"])
    )
    await db.commit()


async def load(db, key, job_id=None):
    query = select(jobs).where(jobs.c.device_id == key, jobs.c.operation != "extension")
    if job_id:
        query = query.where(jobs.c.id == job_id)
    row = (
        (
            await db.execute(
                query.order_by(jobs.c.created_at.desc()).limit(1).with_for_update()
            )
        )
        .mappings()
        .first()
    )
    return dict(row) if row else None


def authorize(user, job):
    if (
        job["actor"] != user.user_id or job["operation"] == "uninstall"
    ) and not user.user.is_system_admin:
        raise HTTPException(403, "Administrator required")


async def eligible(db, key, operation):
    node = (await db.execute(select(nodes).where(nodes.c.device_id == key))).first()
    if (node and node.revoked_at) or bool(node) == (operation == "install"):
        raise HTTPException(409, "Review enrollment before proceeding")


async def dispatch(job, phase, **extra):
    payload = {k: job[k] for k in ("device_id", "binding", "operation", "release")}
    return await request("/provision", dict(payload, phase=phase, **extra), timeout=480)


async def phase_result(db, job, resumed=False):
    phase = PHASES[job["step"]]
    key = job["device_id"]
    op = job["operation"]
    extra = {}
    if phase != "verify" and not (phase == "apply" and op == "install"):
        await eligible(db, key, op)
        await db.commit()
    if phase == "packages":
        fingerprint = (job.get("context") or {}).get("fingerprint")
        if not fingerprint and job.get("logs"):
            match = re.search(
                r"SHA256:[a-zA-Z0-9+/]{43}$", job["logs"][-2]["message"]
            )
            fingerprint = match[0] if match else None
        if fingerprint:
            extra["fingerprint"] = fingerprint
    if phase == "apply":
        check = await dispatch(job, "inspect")
        if not check.get("ready"):
            return check
        await lock_identity(db)
        await eligible(db, key, op)
        if op == "install":
            await db.execute(
                update(tickets)
                .where(tickets.c.device_id == key, tickets.c.claim.is_(None))
                .values(expires_at=datetime.now(UTC))
            )
            extra["ticket"] = (await issue(db, job["actor"], key))["token"]
        else:
            await db.commit()
    if phase == "verify" and op == "install" and resumed:
        await lock_identity(db)
        enrolled = await db.scalar(
            select(nodes.c.device_id).where(nodes.c.device_id == key)
        )
        expiry = await db.scalar(
            select(tickets.c.expires_at)
            .where(tickets.c.device_id == key, tickets.c.claim.is_(None))
            .order_by(tickets.c.expires_at.desc())
            .limit(1)
        )
        if not enrolled and expiry and expiry <= datetime.now(UTC):
            invitation = await issue(db, job["actor"], key)
            refreshed = await dispatch(job, "refresh", ticket=invitation["token"])
            if refreshed.get("wait") or refreshed.get("failed"):
                return refreshed
        else:
            await db.commit()
    result = await dispatch(job, phase, **extra)
    if phase == "verify" and not result.get("verified"):
        return {"wait": True, "message": result["message"]}
    if phase == "verify":
        if op == "uninstall":
            await lock_identity(db)
            await db.execute(
                update(nodes)
                .where(nodes.c.device_id == key)
                .values(revoked_at=datetime.now(UTC), credential_digest=None)
            )
            await db.execute(
                update(tickets)
                .where(tickets.c.device_id == key)
                .values(expires_at=datetime.now(UTC))
            )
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
                if (
                    agent
                    and agent.get("health")
                    and agent["services"]["ssh_listening"]
                    and agent["services"]["device-agent"]["state"] == "running"
                    and datetime.fromisoformat(agent["checked_at"]) > job["updated_at"]
                ):
                    return result
                await asyncio.sleep(2)
            return {
                "awaiting": True,
                "message": "Installed. Check Master TLS and Wi-Fi, then verify connection",
            }
    return result


async def worker(key, job_id, version, resumed=False):
    async with get_sessionmaker()() as db:
        while True:
            job = await load(db, key, job_id)
            if not job or job["state"] != "running" or job["version"] != version:
                return
            await db.commit()
            try:
                result = await phase_result(db, job, resumed)
                resumed = False
            except (
                HTTPException,
                SQLAlchemyError,
                ValueError,
                KeyError,
                TypeError,
                TimeoutError,
            ):
                await db.rollback()
                result = {
                    "failed": True,
                    "message": "Operation interrupted. Inspect target before retry",
                }
            job = await load(db, key, job_id)
            if not job or job["version"] != version or job["state"] != "running":
                return
            message = result["message"]
            if PHASES[job["step"]] == "packages" and not result.get("failed"):
                match = re.search(r"SHA256:[a-zA-Z0-9+/]{43}$", message)
                if match:
                    job.setdefault("context", {})["fingerprint"] = match[0]
            if (
                job["cancel"]
                and job["operation"] == "uninstall"
                and job["step"] >= 2
                and not result.get("failed")
                and not result.get("wait")
            ):
                # Once quarantine has started, finalize revocation before releasing the lock.
                job["cancel"] = False
            if job["cancel"]:
                record(job, "canceled", "Stopped after checkpoint. Changes retained")
            elif result.get("wait") or result.get("failed") or result.get("awaiting"):
                state = (
                    "failed"
                    if result.get("failed")
                    else "awaiting_connection"
                    if result.get("awaiting")
                    else "waiting_for_user"
                )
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
        if job["state"] == "running" and datetime.now(UTC) - job[
            "updated_at"
        ] > timedelta(minutes=10):
            record(
                job,
                "recovery",
                "Worker expired. Inspect existing files and services before resuming",
            )
            job["cancel"] = False
            await save(db, job)
    return job


@router.post("", operation_id="startDeployment", status_code=202)
async def start(
    device_id: Device, body: Start, db: DB, user: Actor, tasks: BackgroundTasks
) -> Job:
    if body.operation == "uninstall" and (
        not user.user.is_system_admin
        or body.confirm != device_id
        or not body.recovery_verified
    ):
        raise HTTPException(403, "Administrator confirmation and SSH recovery required")
    await db.commit()
    identified = await request(
        "/provision",
        {"device_id": device_id, "operation": body.operation, "phase": "identify"},
    )
    if "binding" not in identified:
        raise HTTPException(409, "Unsupported or protected USB target")
    async with reserve(db, device_id, operation="deployments"):
        await no_stream(device_id)
        await lock_identity(db)
        await eligible(db, device_id, body.operation)
        job = {
            "id": uuid4(),
            "device_id": device_id,
            "actor": user.user_id,
            "operation": body.operation,
            "binding": identified["binding"],
            "release": identified["release"],
            "step": 0,
            "version": 0,
            "cancel": False,
            "context": {},
            "logs": [],
            "groups": ["pending"] * 4,
            "created_at": datetime.now(UTC),
        }
        record(job, "running", "Verifying USB, space, power and signed APKs")
        try:
            await db.execute(jobs.insert().values(**job))
            await db.execute(
                event(device_id, body.operation, user.user_id, "started", job["id"])
            )
            await db.commit()
        except IntegrityError:
            await db.rollback()
            raise HTTPException(409, "Active deployment exists") from None
    tasks.add_task(worker, device_id, job["id"], job["version"])
    return job


def transition(job, body):
    if (
        not job
        or not job["active"]
        or job["version"] != body.version
        or job["step"] != body.step
    ):
        raise HTTPException(409, "Expired gate")
    if body.action == "cancel":
        if job.get("operation") == "uninstall" and job["step"] >= 2:
            raise HTTPException(409, "Finish quarantine and revocation first")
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
async def resume(
    device_id: Device,
    job_id: UUID,
    body: Transition,
    db: DB,
    user: Actor,
    tasks: BackgroundTasks,
) -> Job:
    job = await load(db, device_id, job_id)
    if not job:
        raise HTTPException(404, "Unknown job")
    authorize(user, job)
    transition(job, body)
    await db.execute(event(device_id, body.action, user.user_id))
    await save(db, job)
    if body.action == "continue":
        tasks.add_task(worker, device_id, job_id, job["version"], True)
    return job
