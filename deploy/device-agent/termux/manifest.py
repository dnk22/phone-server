"""Generate the reviewed source allowlist from the repository root."""

import hashlib
import json
from pathlib import Path

root = Path("deploy/device-agent/termux")
files = [
    *Path("device-agent/app").rglob("*.py"),
    Path("device-agent/requirements.txt"),
    Path("device-agent/requirements-discovery.txt"),
    *root.glob("*.sh"),
    root / "boot",
    *root.glob("services/*"),
    *root.glob("shortcuts/*"),
]
(root / "sources.json").write_text(
    json.dumps(
        {
            str(p): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(files)
            if p.is_file()
        },
        indent=2,
    )
    + "\n"
)
