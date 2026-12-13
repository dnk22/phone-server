import json
import os
import secrets
from pathlib import Path
from uuid import UUID, uuid4


def save(path: Path, data: dict):
    tmp = path.with_name("." + secrets.token_hex(12))
    with os.fdopen(os.open(tmp, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "w") as f:
        json.dump(data, f)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def identity(path: Path):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    if path.is_symlink() or path.parent.is_symlink():
        raise ValueError("Invalid state path")
    if not path.exists():
        save(path, {"agent_id": str(uuid4()), "proof": secrets.token_urlsafe(32)})
    if path.stat().st_mode & 0o077:
        raise ValueError("Identity must be private")
    data = json.loads(path.read_text())
    if UUID(data["agent_id"]).version != 4 or len(data["proof"]) != 43:
        raise ValueError("Invalid installation state")
    return data
