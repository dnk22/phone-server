import os
import re
import stat

from .services import CORE, prefix

SENSITIVE = re.compile(
    r"token|auth|secret|password|cookie|credential|bearer|private key|proof|://[^/ ]+@|[a-z0-9_-]{32,}",
    re.I,
)


def tail(service, lines):
    if service not in CORE or type(lines) is not int or not 1 <= lines <= 100:
        raise ValueError("Invalid log request")
    root = prefix().resolve() / "var/log/sv"
    path = root / service / "current"
    if path.resolve() != path.absolute():
        raise ValueError("Linked log")
    fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
    with os.fdopen(fd, "rb") as f:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode):
            raise ValueError("Invalid log")
        f.seek(max(0, info.st_size - 8192))
        data = f.read(8192).decode("utf8", "replace").splitlines()
    if info.st_size > 8192:
        data = data[1:]
    return {
        "lines": [
            "[redacted]" if SENSITIVE.search(line) else line[:256]
            for line in data[-lines:]
        ]
    }
