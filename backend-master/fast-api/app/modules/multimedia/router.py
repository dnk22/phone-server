from fastapi import APIRouter, Depends

from app.core.authorization.dependencies import require_permission
from app.modules.multimedia.definitions import MEDIA_WORKFLOW_LIST
from app.modules.multimedia.schemas import MultimediaWorkflowListResponse
from app.shared.schemas import ErrorResponse

router = APIRouter(prefix="/multimedia", tags=["Multimedia"])


@router.get(
    "/workflows",
    response_model=MultimediaWorkflowListResponse,
    operation_id="listMultimediaWorkflows",
    dependencies=[Depends(require_permission(MEDIA_WORKFLOW_LIST))],
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}},
)
async def list_multimedia_workflows() -> MultimediaWorkflowListResponse:
    return MultimediaWorkflowListResponse(items=[])
