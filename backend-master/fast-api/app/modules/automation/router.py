from fastapi import APIRouter, Depends

from app.core.authorization.dependencies import require_permission
from app.modules.automation.definitions import AUTO_WORKFLOW_LIST
from app.modules.automation.schemas import AutomationWorkflowListResponse
from app.shared.schemas import ErrorResponse

router = APIRouter(prefix="/automation", tags=["Automation"])


@router.get(
    "/workflows",
    response_model=AutomationWorkflowListResponse,
    operation_id="listAutomationWorkflows",
    dependencies=[Depends(require_permission(AUTO_WORKFLOW_LIST))],
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}},
)
async def list_automation_workflows() -> AutomationWorkflowListResponse:
    return AutomationWorkflowListResponse(items=[])
