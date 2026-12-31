"""Extension management: reviewed releases, fenced jobs and observed outcomes."""
from datetime import UTC, datetime, timedelta
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Path
from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictInt, StrictStr
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from app.core.authorization.dependencies import require_all_permissions, require_permission
from app.modules.identity.dependencies import AuthContext
from app.database.session import get_sessionmaker

from .definitions import VIEW, EXTENSIONS
from .deployments import DB, Device, Entry, Phase, record, save
from .enrollment import event, lock_identity
from .extension_catalog import CatalogItem, ID, DIGEST, DISRUPTIVE, Operation, catalog, catalog_item
from .extension_protocol import ExecutorResult, Observation, validated_result
from .models import jobs, nodes
from .transport import request
from .admission import reserve, no_stream

router = APIRouter()
View = Annotated[AuthContext, Depends(require_permission(VIEW))]
Actor = Annotated[AuthContext, Depends(require_all_permissions(VIEW, EXTENSIONS))]
Extension = Annotated[str, Path(pattern=ID)]
PREFIX = "/nodes/{device_id}/extensions/{extension_id}"


class ExtensionStart(BaseModel):
    model_config = ConfigDict(extra="forbid")
    request_id: UUID
    operation: Operation
    release: str = Field(pattern=DIGEST)
    config: dict[str, StrictBool | StrictInt | StrictStr] = Field(default_factory=dict, max_length=16)
    confirm: str = Field("", max_length=40)


class ExtensionTransition(BaseModel):
    model_config = ConfigDict(extra="forbid")
    version: int = Field(ge=0)
    action: Literal["continue", "cancel", "rollback"]
    confirm: str = Field("", max_length=40)


class ExtensionStatus(BaseModel):
    extension_id: str
    result: Literal["ready", "offline", "unsupported", "artifact_mismatch", "target_changed",
                    "dependency_missing", "waiting_for_user", "recovery_required", "busy",
                    "operation_failed", "outcome_unknown"]
    observation: Observation


class ExtensionJob(BaseModel):
    id: UUID
    device_id: str
    extension_id: str
    operation: Operation
    release: str
    state: Literal["running", "waiting_for_user", "awaiting_connection", "recovery", "failed", "completed", "canceled"]
    version: int
    step: int
    active: bool
    groups: list[Phase]
    logs: list[Entry]
    allowed_actions: list[Literal["continue", "cancel", "rollback"]] = Field(default_factory=list)
    manual_instruction: str | None = None
    created_at: datetime
    updated_at: datetime


def item_for(extension_id):
    try:
        return catalog_item(extension_id)
    except KeyError:
        raise HTTPException(404, "Unknown extension") from None
    except (ValueError, OSError):
        raise HTTPException(503, "Reviewed extension unavailable") from None


def public(job, item):
    context = job["context"]
    actions = []
    if job["active"] and job["state"] != "running":
        if item.release == job["release"] and context["action"] in item.manifest.operations:
            actions.append("continue")
        if not context.get("attempted") and not context.get("prior_mutation"):
            actions.append("cancel")
        if context.get("attempted") and context["action"] != "rollback" and "rollback" in item.manifest.operations and item.release == job["release"]:
            actions.append("rollback")
    return ExtensionJob(**{**job, "allowed_actions": actions, "extension_id": context["extension_id"],
                          "operation": context["action"],
                          "manual_instruction": item.manifest.manual_steps.get(context.get("manual_step"))})


async def identity(db, key):
    node = (await db.execute(select(nodes).where(nodes.c.device_id == key))).first()
    if node and node.revoked_at:
        raise HTTPException(409, "Revoked target")
    return str(node.agent_id) if node else None


async def load(db, key, extension_id, job_id=None):
    query = select(jobs).where(jobs.c.device_id == key, jobs.c.operation == "extension",
                               jobs.c.context["extension_id"].astext == extension_id)
    if job_id:
        query = query.where(jobs.c.id == job_id)
    row = (await db.execute(query.order_by(jobs.c.created_at.desc()).limit(1).with_for_update())).mappings().first()
    return dict(row) if row else None


def authorize(user, job):
    if job["actor"] != user.user_id and not user.user.is_system_admin:
        raise HTTPException(403, "Job owner or administrator required")


def confirm_risk(user, item, action, key, confirm):
    if action in DISRUPTIVE and (not user.user.is_system_admin or confirm != key):
        raise HTTPException(403, "Administrator and exact target confirmation required")


async def execute(item, key, expected, action="status", phase="inspect", **extra):
    try:
        raw = await request("/extensions/execute", {
            "device_id": key, "extension_id": item.manifest.id, "release": item.release,
            "expected_agent": expected, "operation": action, "phase": phase, **extra,
        }, timeout=90)
        return validated_result(raw, item.manifest)
    except HTTPException as error:
        return ExecutorResult(code="offline" if error.status_code == 503 and phase == "inspect" else "outcome_unknown")
    except (ValueError, TypeError):
        return ExecutorResult(code="outcome_unknown")


def observed(result, job):
    return result.binding == job["binding"] and result.code == "ready" and result.observation.fresh()


def gate(job, item, result):
    """Only fresh bound inspection can permit a mutation or prove completion."""
    ctx = job["context"]
    if result.binding and result.binding != job["binding"]:
        return "recovery", "Target binding changed"
    if result.code == "waiting_for_user" and result.manual_step and result.binding == job["binding"]:
        ctx["manual_step"] = result.manual_step
        return "waiting_for_user", "Follow the reviewed instruction, then recheck"
    if not observed(result, job):
        if result.code == "offline" and not ctx["attempted"]:
            return "awaiting_connection", "Target or executor unavailable"
        return "recovery", "Fresh bound observation unavailable; inspect before changing anything"
    if result.desired:
        return "completed", "Desired state verified"
    if result.observation.installed is None:
        return "recovery", "Installation baseline unknown"
    if ctx["attempted"] and not result.safe_to_retry:
        return "recovery", "Previous outcome unresolved; no replay"
    if ctx["action"] == "rollback" and not result.rollback_safe:
        return "recovery", "Rollback baseline not independently verified"
    if item.manifest.affects_connectivity and ctx["action"] in DISRUPTIVE and not result.independent_recovery:
        return "recovery", "Independent recovery route required"
    return None


async def owns_worker(db, job, version):
    current = await load(db, job["device_id"], job["context"]["extension_id"], job["id"])
    return current and current["version"] == version and current["state"] == "running"


async def worker(key, extension_id, job_id, version):
    async with get_sessionmaker()() as db:
        job = await load(db, key, extension_id, job_id)
        if not job or job["version"] != version or job["state"] != "running":
            return
        ctx = job["context"]
        try:
            item = item_for(extension_id)
            if item.release != job["release"] or await identity(db, key) != ctx["expected_agent"]:
                raise HTTPException(409, "Target or release changed")
            await db.commit()
            payload = dict(config=ctx["config"], binding=job["binding"], job_id=str(job_id),
                           baseline_version=ctx.get("baseline_version"))
            result = await execute(item, key, ctx["expected_agent"], ctx["action"], **payload)
            if not await owns_worker(db, job, version):
                return
            if (ctx["action"] == "update" and ctx.get("baseline_version") is None
                    and result.binding == job["binding"] and result.observation.fresh()
                    and result.observation.installed is True and result.observation.version):
                ctx["baseline_version"] = result.observation.version
            decision = gate(job, item, result)
            if decision:
                if decision[0] == "completed":
                    job["groups"] = ["completed"] * 3
                    job["step"] = 2
                record(job, *decision)
                await save(db, job)
                return
            if await identity(db, key) != ctx["expected_agent"]:
                raise HTTPException(409, "Target changed")
            # Durable checkpoint before any side effect. No automatic replay after crash.
            if not ctx["attempted"] and ctx["action"] != "rollback" and ctx.get("baseline_version") is None:
                ctx["baseline_version"] = result.observation.version
                payload["baseline_version"] = ctx["baseline_version"]
            ctx["attempted"] = True
            ctx.pop("manual_step", None)
            job["groups"][0] = "completed"
            job["step"] = 1
            record(job, "running", "Applying reviewed operation")
            await save(db, job)
            version = job["version"]
            result = await execute(item, key, ctx["expected_agent"], ctx["action"], "apply", **payload)
            if result.code == "waiting_for_user":
                decision = gate(job, item, result)
            else:
                # Independently re-observe, even after an executor error.
                verified = await execute(item, key, ctx["expected_agent"], ctx["action"], **payload)
                decision = ("completed", "Desired state verified") if observed(verified, job) and verified.desired else (
                    "recovery", "Operation not independently verified; explicit recheck required")
            if not await owns_worker(db, job, version):
                return
            if decision is None:
                decision = ("recovery", "Explicit recheck required")
            if decision[0] == "completed":
                job["groups"][1] = "completed"
                job["step"] = 2
            record(job, *decision)
            await save(db, job)
        except (HTTPException, SQLAlchemyError, ValueError, OSError):
            await db.rollback()
            # Re-read persisted checkpoint; never clear a possibly executed mutation.
            current = await load(db, key, extension_id, job_id)
            if current and current["state"] == "running" and current["version"] == version:
                record(current, "recovery", "Revalidation required")
                await save(db, current)


@router.get("/extensions", operation_id="listExtensions")
async def list_extensions(user: View) -> list[CatalogItem]:
    try:
        return catalog()
    except (ValueError, OSError):
        raise HTTPException(503, "Reviewed extension unavailable") from None


@router.get(PREFIX, operation_id="getExtensionStatus")
async def status(device_id: Device, extension_id: Extension, db: DB, user: View) -> ExtensionStatus:
    item = item_for(extension_id)
    expected = await identity(db, device_id)
    await db.commit()
    result = await execute(item, device_id, expected)
    return ExtensionStatus(extension_id=extension_id, result=result.code if result.observation.fresh() or result.code != "ready" else "outcome_unknown",
                  observation=result.observation)


@router.get(PREFIX + "/deployment", operation_id="getExtensionDeployment")
async def latest(device_id: Device, extension_id: Extension, db: DB, user: Actor) -> ExtensionJob | None:
    item = item_for(extension_id)
    job = await load(db, device_id, extension_id)
    if not job:
        return None
    authorize(user, job)
    if job["state"] == "running" and datetime.now(UTC) - job["updated_at"] > timedelta(minutes=10):
        record(job, "recovery", "Worker lease expired; recheck before resuming")
        await save(db, job)
    return public(job, item)


def same_request(job, user, body, key, extension_id):
    ctx = job["context"]
    return (job["operation"] == "extension" and job["device_id"] == key
            and job["actor"] == user.user_id and ctx.get("extension_id") == extension_id
            and ctx.get("initial_action") == body.operation and ctx.get("initial_config") == body.config
            and job["release"] == body.release)


async def existing(db, user, body, key, item):
    row = (await db.execute(select(jobs).where(jobs.c.id == body.request_id))).mappings().first()
    if row:
        if not same_request(row, user, body, key, item.manifest.id):
            raise HTTPException(409, "Request ID already used")
        return public(dict(row), item)


@router.post(PREFIX + "/deployment", operation_id="startExtensionDeployment", status_code=202)
async def start(device_id: Device, extension_id: Extension, body: ExtensionStart, db: DB, user: Actor,
                tasks: BackgroundTasks) -> ExtensionJob:
    item = item_for(extension_id)
    if body.release != item.release or body.operation not in item.manifest.operations or body.operation == "rollback":
        raise HTTPException(409, "Operation or release not reviewed")
    try:
        item.manifest.validate_config(body.config, body.operation)
    except ValueError:
        raise HTTPException(422, "Invalid reviewed configuration") from None
    confirm_risk(user, item, body.operation, device_id, body.confirm)
    prior = await existing(db, user, body, device_id, item)
    if prior:
        return prior
    expected = await identity(db, device_id)
    await db.commit()
    result = await execute(item, device_id, expected, body.operation, config=body.config)
    if not result.binding or result.code not in ("ready", "waiting_for_user"):
        raise HTTPException(503 if result.code == "offline" else 409, "Target not ready for reviewed operation")
    async with reserve(db, device_id, operation="extensions"):
        await no_stream(device_id)
        await lock_identity(db)
        if await identity(db, device_id) != expected:
            raise HTTPException(409, "Target changed")
        job = dict(id=body.request_id, device_id=device_id, actor=user.user_id, operation="extension",
                   binding=result.binding, release=item.release, step=0, version=0, cancel=False,
                   context=dict(extension_id=extension_id, action=body.operation, initial_action=body.operation,
                                config=body.config, initial_config=body.config, expected_agent=expected, attempted=False,
                                baseline_version=(result.observation.version if result.observation.fresh() else None)),
                   logs=[], groups=["pending"]*3, created_at=datetime.now(UTC))
        record(job, "running", "Rechecking target and reviewed release")
        try:
            await db.execute(jobs.insert().values(**job))
            await db.execute(event(device_id, "extension." + body.operation, user.user_id, "started", job["id"]))
            await db.commit()
        except IntegrityError:
            await db.rollback()
            prior = await existing(db, user, body, device_id, item)
            if prior:
                return prior
            raise HTTPException(409, "Active deployment exists") from None
    tasks.add_task(worker, device_id, extension_id, job["id"], job["version"])
    return public(job, item)


@router.post(PREFIX + "/deployment/{job_id}", operation_id="resumeExtensionDeployment", status_code=202)
async def resume(device_id: Device, extension_id: Extension, job_id: UUID, body: ExtensionTransition,
                 db: DB, user: Actor, tasks: BackgroundTasks) -> ExtensionJob:
    item = item_for(extension_id)
    job = await load(db, device_id, extension_id, job_id)
    if not job:
        raise HTTPException(404, "Unknown job")
    authorize(user, job)
    if not job["active"] or job["version"] != body.version or job["state"] == "running":
        raise HTTPException(409, "Expired or busy job")
    ctx = job["context"]
    if body.action == "cancel":
        if ctx["attempted"] or ctx.get("prior_mutation"):
            raise HTTPException(409, "Reconcile or rollback before releasing target")
        record(job, "canceled", "Canceled before automated mutation; recheck any manual changes")
    else:
        action = "rollback" if body.action == "rollback" else ctx["action"]
        if action not in item.manifest.operations or item.release != job["release"]:
            raise HTTPException(409, "Reviewed release changed")
        if body.action == "rollback":
            if not ctx["attempted"] or ctx["action"] == "rollback":
                raise HTTPException(409, "No eligible rollback checkpoint")
            ctx.update(action="rollback", config={}, attempted=False, prior_mutation=True)
        confirm_risk(user, item, action, device_id, body.confirm)
        record(job, "running", "Operator requested revalidation")
    await db.execute(event(device_id, "extension." + body.action, user.user_id))
    await save(db, job)
    if body.action != "cancel":
        tasks.add_task(worker, device_id, extension_id, job_id, job["version"])
    return public(job, item)
