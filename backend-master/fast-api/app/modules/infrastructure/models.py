from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Table,
    Uuid,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlmodel import SQLModel

nodes = Table(
    "agent_nodes",
    SQLModel.metadata,
    Column("device_id", String(40), primary_key=True),
    Column("agent_id", Uuid, nullable=False, unique=True),
    Column("usb_device_id", String(40), unique=True),
    Column("name", String(80), nullable=False),
    Column("credential_digest", String(64), unique=True),
    Column("last_seen", DateTime(timezone=True)),
    Column("revoked_at", DateTime(timezone=True)),
)
tickets = Table(
    "agent_tickets",
    SQLModel.metadata,
    Column("digest", String(64), primary_key=True),
    Column("device_id", String(40), nullable=False),
    Column("expires_at", DateTime(timezone=True), nullable=False),
    Column("usb_device_id", String(40)),
    Column("claim", String(64)),
)
audit = Table(
    "agent_audit",
    SQLModel.metadata,
    Column("id", Uuid, primary_key=True),
    Column("device_id", String(40), nullable=False, index=True),
    Column("actor", Uuid),
    Column("action", String(40), nullable=False),
    Column("outcome", String(40), nullable=False),
    Column(
        "created_at", DateTime(timezone=True), nullable=False, server_default=func.now()
    ),
)


jobs = Table(
    "agent_jobs",
    SQLModel.metadata,
    Column("id", Uuid, primary_key=True),
    Column("device_id", String(40), nullable=False),
    Column("actor", Uuid, nullable=False),
    Column("operation", String(16), nullable=False),
    Column("release", String(64), nullable=False),
    Column("binding", String(64), nullable=False),
    Column("state", String(32), nullable=False),
    Column("active", Boolean, nullable=False),
    Column("cancel", Boolean, nullable=False),
    Column("step", Integer, nullable=False),
    Column("version", Integer, nullable=False),
    Column("groups", JSONB, nullable=False),
    Column("context", JSONB, nullable=False, server_default=text("{}")),
    Column("logs", JSONB, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("updated_at", DateTime(timezone=True), nullable=False),
    Index(
        "uq_agent_jobs_active",
        "device_id",
        unique=True,
        postgresql_where=text("active"),
    ),
)

# CE-06: durable desired policy, separate from live reachability.
network_policies = Table(
    "agent_network_policies", SQLModel.metadata,
    Column("device_id", String(40), ForeignKey("agent_nodes.device_id"), primary_key=True),
    Column("agent_id", Uuid, nullable=False),
    Column("version", Integer, nullable=False),
    Column("lan_access", String(8), nullable=False),
    Column("wan_stream", String(8), nullable=False),
    Column("agent_discovery", String(8), nullable=False),
    Column("fallback_origin_ids", JSONB, nullable=False),
    Column("origin_catalog_revision", String(64), nullable=False),
    Column("actor", Uuid, nullable=False),
    Column("updated_at", DateTime(timezone=True), nullable=False),
)
network_receipts = Table(
    "agent_network_receipts", SQLModel.metadata,
    Column("request_id", Uuid, primary_key=True),
    Column("device_id", String(40), ForeignKey("agent_nodes.device_id"), nullable=False),
    Column("actor", Uuid, nullable=False),
    Column("digest", String(64), nullable=False),
    Column("version", Integer, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
)

# Durable, non-expiring fences across process/network failure. No FK: a USB-only
# target may not be enrolled. Every admission of an alias reserves both IDs.
admission_reservations = Table(
    "agent_admission_reservations", SQLModel.metadata,
    Column("device_id", String(40), primary_key=True),
    Column("reservation_id", Uuid, nullable=False, index=True),
    Column("operation", String(32), nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
)
