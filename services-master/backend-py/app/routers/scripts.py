from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel, Field
from sqlalchemy.exc import SQLAlchemyError

from ..core.state import farm_state
from ..database.models import ScriptRun
from ..database.session import SessionLocal

router = APIRouter(prefix='/api', tags=['scripts'])


class RunScriptRequest(BaseModel):
    script_name: str = Field(min_length=1)
    payload: dict[str, object] = Field(default_factory=dict)


@router.post('/run-script')
def run_script(request: RunScriptRequest) -> dict[str, object]:
    queued = farm_state.record_script_run(request.script_name, request.payload)

    try:
        with SessionLocal() as session:
            session.add(
                ScriptRun(
                    script_name=request.script_name,
                    payload=request.payload,
                    status='queued',
                )
            )
            session.commit()
    except SQLAlchemyError as exc:
        return {
            'ok': False,
            'queued': queued,
            'warning': f'Database write skipped: {exc.__class__.__name__}',
        }

    return {
        'ok': True,
        'queued': queued,
    }
