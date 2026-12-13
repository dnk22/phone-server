import os
import socket
import subprocess
from pathlib import Path

CORE = ("device-agent", "sshd")


def prefix():
    return Path(os.getenv("PREFIX", "/data/data/com.termux/files/usr"))


def run(args, timeout=2):
    try:
        result = subprocess.run(
            args,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            timeout=timeout,
        )
        return result.stdout.strip() if result.returncode == 0 else None
    except (OSError, subprocess.SubprocessError):
        return None


def status(name):
    if name not in CORE:
        raise ValueError("Unknown service")
    root = prefix() / "var/service" / name
    text = run(["sv", "status", str(root)])
    return {
        "enabled": not (root / "down").exists() if root.is_dir() else None,
        "state": "running"
        if text and text.startswith("run:")
        else "down"
        if text and text.startswith("down:")
        else "unavailable",
    }


def ssh_probe(port):
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=1) as sock:
            return sock.recv(32).startswith(b"SSH-")
    except OSError:
        return False


def services(settings):
    try:
        pid = int((prefix() / "var/run/service-daemon.pid").read_text())
        supervisor = Path(f"/proc/{pid}/exe").readlink().name == "runsvdir"
    except (OSError, ValueError):
        supervisor = None
    return {
        "supervisor": supervisor,
        "ssh_listening": ssh_probe(settings.port),
        "boot": (settings.home.parent / ".termux/boot/10-home-server").is_file(),
        **{key: status(key) for key in CORE},
    }


def restart(settings):
    if status("sshd")["enabled"] is not True or not ssh_probe(settings.port):
        raise ValueError("SSH unavailable")
    if run(["sshd", "-t", "-f", str(settings.home / "sshd_config")]) is None:
        raise ValueError("Invalid SSH config")
    if run(["sv", "-w", "5", "restart", str(prefix() / "var/service/sshd")], 6) is None:
        raise ValueError("Restart failed")
    return {"listening": ssh_probe(settings.port)}
