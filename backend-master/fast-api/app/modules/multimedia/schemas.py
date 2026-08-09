from datetime import datetime

from app.shared.schemas import APIModel


class MultimediaWorkflowSummary(APIModel):
    name: str
    type: str
    version: str
    status: str
    updated_at: datetime


class MultimediaWorkflowListResponse(APIModel):
    items: list[MultimediaWorkflowSummary]
