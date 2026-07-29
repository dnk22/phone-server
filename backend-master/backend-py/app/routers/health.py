from __future__ import annotations

from fastapi import APIRouter

from ..core.state import farm_state

router = APIRouter(prefix='/api', tags=['health'])


@router.get('/health')
def health() -> dict[str, object]:
    return {
        'status': 'ok',
        'service': 'services-master-backend',
        'snapshot': farm_state.snapshot(),
    }
