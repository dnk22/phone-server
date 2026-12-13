from sqlalchemy import Column, DateTime, String, Table, Uuid, func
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
