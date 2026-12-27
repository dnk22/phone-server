from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict

from app.domain.streams.models import StreamSession


class APIModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class CreateStreamRequest(APIModel):
    profile: Literal["preview", "focus"] | None = None
    allow_control: bool = False


class StreamViewerResponse(APIModel):
    ws_url: str
    token: str
    expires_at: datetime
    can_control: bool


class StreamSessionResponse(APIModel):
    session_id: str
    device_id: str
    status: str
    profile: Literal["preview", "focus"]
    viewer: StreamViewerResponse

    @classmethod
    def from_domain(cls, session: StreamSession) -> StreamSessionResponse:
        return cls(
            session_id=session.session_id,
            device_id=session.device_id,
            status=session.status,
            profile=session.profile,
            viewer=StreamViewerResponse(
                ws_url=session.viewer_ws_url,
                token=session.viewer_token,
                expires_at=session.viewer_expires_at,
                can_control=session.allow_control,
            ),
        )
