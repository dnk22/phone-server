from __future__ import annotations

from fastapi import APIRouter

from ..core.state import farm_state

router = APIRouter(prefix='/api', tags=['watch'])


@router.get('/watch')
def watch() -> dict[str, object]:
    snapshot = farm_state.snapshot()
    return {
        'status': 'ok',
        'watchers': len(snapshot['devices']),
        'snapshot': snapshot,
    }
