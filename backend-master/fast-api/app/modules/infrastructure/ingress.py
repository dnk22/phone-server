import asyncio
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Request, WebSocket
from pydantic import UUID4, BaseModel, ConfigDict, Field, ValidationError
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.websockets import WebSocketDisconnect
from starlette.responses import JSONResponse

from . import master_identity, discovery

from app.database.session import get_db_session, get_sessionmaker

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


@router.get("/api/v1/device-agents/master-profile", include_in_schema=False)
async def master_profile(request: Request):
    key, endpoints = master_identity.configured()
    try:
        master_identity.checked_endpoint(request.url.scheme, request.headers.get("host", ""), endpoints)
    except ValueError:
        raise HTTPException(403, "Unconfigured Master endpoint") from None
    if master_identity.slots.locked():
        raise HTTPException(503, "Master identity busy")
    async with master_identity.slots:
        value = await asyncio.to_thread(master_identity.public_profile, key)
        return JSONResponse(value, headers={"Cache-Control": "no-store"})


@router.websocket(master_identity.PATH)
async def verified_socket(websocket: WebSocket):
    if websocket.headers.get("origin") or websocket.headers.get("authorization"):
        return await websocket.close(code=1008)
    try:
        auth = await master_identity.authenticate(websocket)
        if auth["type"] == "agent.enroll":
            body = Enrollment.model_validate(auth["body"])
            async with get_sessionmaker()() as db:
                issued = Issued(**await claim(db, auth["invitation"], body))
            await websocket.send_json(issued.model_dump(mode="json"))
            return await websocket.close(code=1000)
    except (HTTPException, ValueError, OSError, TimeoutError, ValidationError, WebSocketDisconnect):
        try:
            return await websocket.close(code=1008)
        except RuntimeError:
            return
    try:
        await relay(websocket, credential=auth["credential"], accepted=True)
    except HTTPException:
        try:
            await websocket.close(code=1008)
        except RuntimeError:
            pass


# Separate TLS listener for devices. Never expose internal Automation over LAN.
app = FastAPI(openapi_url=None, docs_url=None, redoc_url=None, lifespan=discovery.lifespan)
app.state.direct_agent_ingress = True
app.include_router(router)
