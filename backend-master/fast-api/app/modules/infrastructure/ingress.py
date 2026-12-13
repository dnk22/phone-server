from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Request, WebSocket
from pydantic import UUID4, BaseModel, ConfigDict, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.session import get_db_session

from .enrollment import claim
from .transport import relay

router = APIRouter()


class Enrollment(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    agent_id: UUID4
    proof: str = Field(pattern=r"^[a-zA-Z0-9_-]{43}$")
    name: str = Field(min_length=1, max_length=80)


class Issued(BaseModel):
    agent_id: UUID
    device_id: str
    credential: str
    ws_path: str


def secure(scope):
    return (
        scope.url.scheme in ("https", "wss")
        or scope.client
        and scope.client.host in ("127.0.0.1", "::1", "testclient")
    )


@router.post("/api/v1/device-agents/enroll", operation_id="enrollAgent")
async def enroll(
    body: Enrollment,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> Issued:
    header = request.headers.get("authorization", "")
    if not secure(request) or not header.startswith("Bearer ") or len(header) != 50:
        raise HTTPException(401, "Invalid invitation")
    return Issued(**await claim(db, header[7:], body))


@router.websocket("/ws/v1/device-agents")
async def socket(websocket: WebSocket):
    if not secure(websocket) or websocket.headers.get("origin"):
        return await websocket.close(code=1008)
    await relay(websocket)


# Separate TLS listener for devices. Never expose internal Automation over LAN.
app = FastAPI(openapi_url=None, docs_url=None, redoc_url=None)
app.include_router(router)
