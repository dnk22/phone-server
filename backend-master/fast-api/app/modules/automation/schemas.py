from datetime import datetime

from app.shared.schemas import APIModel


class AutomationWorkflowSummary(APIModel):
    name: str
    version: str
    status: str
    updated_at: datetime


class AutomationWorkflowListResponse(APIModel):
    items: list[AutomationWorkflowSummary]
