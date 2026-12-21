from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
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
