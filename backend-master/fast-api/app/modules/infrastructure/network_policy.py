"""Bounded, audited network policy. Host/operator trust remains external."""
import hashlib
import json
import secrets
from datetime import UTC, datetime
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictInt, field_validator
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError

from app.core.authorization.dependencies import require_permission, require_system_admin
from app.core.config import get_settings
from app.modules.identity.dependencies import AuthContext
from .admission import reserve, no_jobs, no_stream
from .definitions import VIEW
from .deployments import DB, Device
from .enrollment import event, lock_identity
from .master_identity import origin
from .models import nodes, network_policies as policies, network_receipts as receipts
from .transport import request
from .usb_links import bind_reserved_usb

router = APIRouter()
internal_router = APIRouter()
View = Annotated[AuthContext, Depends(require_permission(VIEW))]
Admin = Annotated[AuthContext, Depends(require_system_admin())]

Choice = Literal["inherit", "allow", "deny"]
Discovery = Literal["inherit", "enable", "disable"]
ID = r"^device-[a-f0-9]{20}$"


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class OriginChoice(Strict):
    id: str
    origin: str
    kind: Literal["lan", "public"]


class Options(Strict):
    enabled: bool
    lan_configured: bool = False
    overlay_configured: bool = False
    discovery_configured: bool = False
    origins: list[OriginChoice]
    origin_catalog_revision: str


class Desired(Strict):
    lan_access: Choice = "inherit"
    wan_stream: Choice = "inherit"
    agent_discovery: Discovery = "inherit"
    fallback_origin_ids: list[str] = Field(default_factory=list, max_length=8)

    @field_validator("fallback_origin_ids")
    @classmethod
    def distinct(cls, values):
        if len(set(values)) != len(values) or any(len(v) != 32 or not all(c in "0123456789abcdef" for c in v) for v in values):
            raise ValueError("Invalid approved origin identifiers")
        return values


class PolicyWrite(Desired):
    expected_version: StrictInt = Field(ge=0)
    request_id: UUID
    origin_catalog_revision: str = Field(pattern=r"^[a-f0-9]{64}$")
    confirm_device_id: str = Field(pattern=ID)


class Effective(Strict):
    lan_allowed: bool | None = None
    wan_stream_allowed: bool | None = None
    lan_source: Literal["inherited", "explicit", "host_disabled", "unknown"] = "unknown"
    wan_source: Literal["inherited", "explicit", "host_disabled", "unknown"] = "unknown"
    applied_revision: int | None = None
    observed_at: datetime | None = None


class Policy(Strict):
    device_id: str
    agent_id: UUID | None
    usb_associated: bool
    editable: bool
    version: int
    desired: Desired
    effective: Effective
    status: Literal["inherited", "pending", "applied", "not_applicable", "unknown", "binding_changed"]
    setup_pending: bool = False
    updated_at: datetime | None = None


class Setup(Strict):
    version: int
    master_endpoints: list[str]
    master_lan_origins: list[str]
    master_discovery_enabled: bool | None
    instruction: str


class UsbCandidate(Strict):
    usb_device_id: str = Field(pattern=ID)
    name: str
    model: str | None = None


class Association(Strict):
    usb_device_id: str = Field(pattern=ID)
    expected_agent_id: UUID
    confirm_device_id: str = Field(pattern=ID)
    physical_verified: StrictBool


class AssociationResult(Strict):
    linked: bool
    changed: bool


def catalog(cfg):
    """Host-classified subset of already approved Master origins."""
    try:
        allowed = {origin(x.strip()) for x in cfg.AGENT_MASTER_ORIGINS.split(",") if x.strip()}
        choices = []
        for kind, values in (("lan", cfg.AGENT_WEB_LAN_ORIGINS), ("public", cfg.AGENT_WEB_PUBLIC_ORIGINS)):
            for value in values.split(","):
                if not value.strip():
                    continue
                endpoint = origin(value.strip())
                if endpoint not in allowed or any(c.origin == endpoint for c in choices):
                    raise ValueError()
                choices.append(OriginChoice(id=hashlib.sha256(f"{kind}:{endpoint}".encode()).hexdigest()[:32],
                                            origin=endpoint, kind=kind))
        if len(choices) > 8:
            raise ValueError()
        choices.sort(key=lambda x: x.id)
    except (ValueError, TypeError):
        raise HTTPException(503, "Approved origin catalog unavailable") from None
    revision = hashlib.sha256(json.dumps([x.model_dump() for x in choices], sort_keys=True).encode()).hexdigest()
    return choices, revision


async def safe_observe(path):
    try:
        return await request(path)
    except HTTPException:
        return {}


async def options():
    cfg = get_settings()
    choices, revision = catalog(cfg)
    host = await safe_observe("/network/host")
    return Options(enabled=cfg.AGENT_WEB_NETWORK_POLICY_ENABLED,
                   lan_configured=host.get("lan_configured") is True,
                   overlay_configured=host.get("overlay_configured") is True,
                   discovery_configured=bool(cfg.AGENT_DISCOVERY_ENABLED and host.get("discovery_configured") is True),
                   origins=choices, origin_catalog_revision=revision)


async def node_row(db, device_id):
    return (await db.execute(select(nodes).where(nodes.c.device_id == device_id))).mappings().first()


async def policy_row(db, device_id):
    return (await db.execute(select(policies).where(policies.c.device_id == device_id))).mappings().first()


def desired(row):
    return Desired(**{key: row[key] for key in Desired.model_fields}) if row else Desired()


async def present(db, device_id):
    row = await node_row(db, device_id)
    policy = await policy_row(db, device_id)
    await db.commit()
    observation = await safe_observe(f"/network/status/{device_id}")
    valid = bool(row and not row["revoked_at"])
    mismatch = bool(policy and (not valid or policy["agent_id"] != row["agent_id"]))
    revision = policy["version"] if policy else 0
    try:
        effective = Effective.model_validate(observation.get("effective", {}))
    except ValueError:
        effective = Effective()
    if not valid or mismatch:
        effective = Effective()
    status = ("not_applicable" if not valid else "binding_changed" if mismatch else
              "applied" if policy and effective.applied_revision == revision else
              "pending" if policy else "inherited" if effective.applied_revision == 0 else "unknown")
    values = desired(policy)
    return Policy(device_id=device_id, agent_id=row["agent_id"] if row else None,
                  usb_associated=bool(valid and row["usb_device_id"]),
                  editable=bool(valid and get_settings().AGENT_WEB_NETWORK_POLICY_ENABLED and not mismatch
                                and observation.get("protected") is False and observation.get("bound") is True),
                  version=revision, desired=values, effective=effective, status=status,
                  setup_pending=values.agent_discovery != "inherit" or bool(values.fallback_origin_ids),
                  updated_at=policy["updated_at"] if policy else None)


@router.get("/network/options", operation_id="getNetworkOptions")
async def get_options(user: View) -> Options:
    return await options()


@router.get("/nodes/{device_id}/network-policy", operation_id="getNetworkPolicy")
async def get_policy(device_id: Device, db: DB, user: View) -> Policy:
    return await present(db, device_id)


def request_digest(body):
    return hashlib.sha256(body.model_dump_json().encode()).hexdigest()


def validate_desired(body, opts, row, previous):
    if not opts.enabled:
        raise HTTPException(409, "Web policy disabled by Master")
    if body.origin_catalog_revision != opts.origin_catalog_revision:
        raise HTTPException(409, "Approved origin catalog changed")
    if not set(body.fallback_origin_ids) <= {x.id for x in opts.origins}:
        raise HTTPException(422, "Select approved fallback origins")
    if body.lan_access == "allow" and (not opts.lan_configured or not row["usb_device_id"]):
        raise HTTPException(409, "Scoped LAN and confirmed USB association required")
    if body.wan_stream == "allow" and (not opts.overlay_configured or not row["usb_device_id"]):
        raise HTTPException(409, "Scoped Tailscale and confirmed USB association required")
    if body.agent_discovery == "enable" and not opts.discovery_configured:
        raise HTTPException(409, "Master discovery not configured")
    # Conservative: reductions or changes to assisted route configuration require
    # independent recovery, even when the affected route isn't currently active.
    return (body.lan_access != previous.lan_access and body.lan_access != "allow"
            or body.wan_stream != previous.wan_stream and body.wan_stream != "allow"
            or body.agent_discovery != previous.agent_discovery
            or body.fallback_origin_ids != previous.fallback_origin_ids)


@router.put("/nodes/{device_id}/network-policy", operation_id="updateNetworkPolicy")
async def put_policy(device_id: Device, body: PolicyWrite, db: DB, user: Admin) -> Policy:
    if body.confirm_device_id != device_id:
        raise HTTPException(403, "Exact target confirmation required")
    async with reserve(db, device_id, operation="network-policy"):
        prior = (await db.execute(select(receipts).where(receipts.c.request_id == body.request_id))).mappings().first()
        if prior:
            if prior["actor"] != user.user_id or prior["device_id"] != device_id or prior["digest"] != request_digest(body):
                raise HTTPException(409, "Request ID already used")
            await db.commit()
            return await present(db, device_id)
        await no_jobs(db, device_id)
        row = await node_row(db, device_id)
        previous = await policy_row(db, device_id)
        if not row or row["revoked_at"] or previous and previous["agent_id"] != row["agent_id"]:
            raise HTTPException(409, "Enrolled identity unavailable or changed")
        version = previous["version"] if previous else 0
        if body.expected_version != version:
            raise HTTPException(409, "Policy revision changed")
        await db.commit()
        await no_stream(device_id)
        recovery = validate_desired(body, await options(), row, desired(previous))
        checked = await request("/network/check", {"device_id": device_id, "agent_id": str(row["agent_id"]),
                                 "usb_device_id": row["usb_device_id"], "recovery": recovery,
                                 "overlay": body.wan_stream == "allow"})
        if checked.get("protected") is not False:
            raise HTTPException(403, "Protected or unknown target")
        if not checked.get("bound") or recovery and checked.get("recovery") is not True or body.wan_stream == "allow" and checked.get("overlay") is not True:
            raise HTTPException(409, "Verified identity, overlay or USB SSH recovery required")
        await lock_identity(db)
        current = await node_row(db, device_id)
        if not current or current["revoked_at"] or current["agent_id"] != row["agent_id"] or current["usb_device_id"] != row["usb_device_id"]:
            raise HTTPException(409, "Target changed during verification")
        current_policy = await policy_row(db, device_id)
        if (current_policy["version"] if current_policy else 0) != version:
            raise HTTPException(409, "Policy revision changed during verification")
        now = datetime.now(UTC)
        values = dict(device_id=device_id, agent_id=row["agent_id"], version=version + 1,
                      **Desired.model_validate(body.model_dump(include=set(Desired.model_fields))).model_dump(),
                      origin_catalog_revision=body.origin_catalog_revision, actor=user.user_id, updated_at=now)
        if previous:
            await db.execute(update(policies).where(policies.c.device_id == device_id).values(**values))
        else:
            await db.execute(policies.insert().values(**values))
        try:
            await db.execute(receipts.insert().values(request_id=body.request_id, device_id=device_id,
                             actor=user.user_id, digest=request_digest(body), version=version + 1, created_at=now))
            await db.execute(event(device_id, "network.policy", user.user_id, "saved"))
            await db.commit()
        except IntegrityError:
            await db.rollback()
            raise HTTPException(409, "Policy or request ID changed") from None
        return await present(db, device_id)


@router.get("/nodes/{device_id}/network-policy/setup", operation_id="getNetworkSetup")
async def setup(device_id: Device, db: DB, user: Admin) -> Setup:
    row, policy = await node_row(db, device_id), await policy_row(db, device_id)
    if not row or row["revoked_at"] or not policy or row["agent_id"] != policy["agent_id"]:
        raise HTTPException(409, "Policy or identity unavailable")
    choices, revision = catalog(get_settings())
    if revision != policy["origin_catalog_revision"]:
        raise HTTPException(409, "Approved origin catalog changed")
    lookup = {v.id: v for v in choices}
    try:
        selected = [lookup[x] for x in policy["fallback_origin_ids"]]
    except KeyError:
        raise HTTPException(409, "Approved origin removed") from None
    return Setup(version=policy["version"], master_endpoints=[x.origin for x in selected],
                 master_lan_origins=[x.origin for x in selected if x.kind == "lan"],
                 master_discovery_enabled=None if policy["agent_discovery"] == "inherit" else policy["agent_discovery"] == "enable",
                 instruction="Owner-assisted setup: retain the enrolled MASTER_URL and pinned profile/CA. Merge only selected approved fallback origins through the reviewed local USB recovery setup. Do not change keys or overlay profile. Recheck actual connection; prepared settings are not applied automatically.")


@router.get("/network/usb-candidates", operation_id="listNetworkUsbCandidates")
async def candidates(db: DB, user: Admin) -> list[UsbCandidate]:
    data = await request("/network/usb-candidates")
    rows = (await db.execute(select(nodes.c.usb_device_id, nodes.c.device_id))).all()
    reserved = {i for r in rows for i in r if i}
    return [UsbCandidate.model_validate(x) for x in data["items"] if x["usb_device_id"] not in reserved]


@router.post("/nodes/{device_id}/usb-association", operation_id="associateNetworkUsb")
async def associate(device_id: Device, body: Association, db: DB, user: Admin) -> AssociationResult:
    if body.confirm_device_id != device_id or not body.physical_verified:
        raise HTTPException(403, "Explicit physical target confirmation required")
    async with reserve(db, device_id, body.usb_device_id, operation="usb-association"):
        await no_jobs(db, device_id, body.usb_device_id)
        row = await node_row(db, device_id)
        if not row or row["revoked_at"] or row["agent_id"] != body.expected_agent_id:
            raise HTTPException(409, "Enrolled identity changed")
        await db.commit()
        await no_stream(device_id, body.usb_device_id)
        checked = await request("/network/check", {"device_id": device_id, "agent_id": str(row["agent_id"]),
                                 "usb_device_id": body.usb_device_id, "recovery": False,
                                 "overlay": False, "associate": True})
        if checked.get("protected") is not False:
            raise HTTPException(403, "Protected target")
        if checked.get("bound") is not True:
            raise HTTPException(409, "Authorized USB/Agent target unavailable")
        changed = await bind_reserved_usb(db, device_id, body.usb_device_id, expected_agent_id=body.expected_agent_id)
        await db.execute(event(device_id, "network.usb_association", user.user_id, "linked"))
        await db.commit()
        return AssociationResult(linked=True, changed=changed)


@internal_router.get("/internal/network-policies", include_in_schema=False)
async def snapshot(req: Request, response: Response, db: DB):
    cfg = get_settings()
    key = cfg.AGENT_INTERNAL_KEY
    if not req.client or req.client.host not in ("127.0.0.1", "::1") or len(key) < 32 or not secrets.compare_digest(req.headers.get("authorization", "").encode(), b"Bearer " + key.encode()):
        raise HTTPException(401, "Unauthorized")
    response.headers["Cache-Control"] = "no-store"
    # Include revoked / mismatched policies as explicit denied bindings, never let
    # them disappear and inherit a potentially permissive env allowlist.
    rows = (await db.execute(select(policies, nodes.c.revoked_at, nodes.c.agent_id.label("current_agent"))
                            .join(nodes, nodes.c.device_id == policies.c.device_id))).mappings().all()
    return {"enabled": cfg.AGENT_WEB_NETWORK_POLICY_ENABLED, "policies": [
        {"device_id": r["device_id"], "agent_id": str(r["agent_id"]), "version": r["version"],
         "lan_access": r["lan_access"], "wan_stream": r["wan_stream"],
         "valid": not r["revoked_at"] and r["agent_id"] == r["current_agent"]} for r in rows]}
