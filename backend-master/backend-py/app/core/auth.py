from __future__ import annotations

from fastapi import Header, HTTPException


def require_local_token(authorization: str | None = Header(default=None)) -> str:
    if authorization is None:
        return 'anonymous'

    token = authorization.removeprefix('Bearer ').strip()
    if token in {'', 'local-dev-token'}:
        return 'local-dev-token'

    raise HTTPException(status_code=401, detail='Invalid token')
