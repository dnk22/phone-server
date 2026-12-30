"""Local operator-approved provider route, independent of Android VPN runtime."""
import ipaddress
import json
import os
import re
import stat
from urllib.parse import urlsplit

from app.master_trust import https_origin

OVERLAY = ipaddress.IPv4Network("100.64.0.0/10")


def overlay_ip(value):
    if not isinstance(value, str):
        raise ValueError("Invalid overlay IP")
    address = ipaddress.IPv4Address(value)
    if address not in OVERLAY or address in (OVERLAY.network_address, OVERLAY.broadcast_address):
        raise ValueError("Invalid overlay IP")
    return str(address)


def approved_route(settings, state, pinned):
    """Only an enrolled installation with a private local operator profile.

    The operator verifies peer IDs against the Master native status before
    transferring this profile. Runtime TLS + Master proof and explicit source
    binding are still mandatory; Master re-verifies native membership.
    """
    path = settings.home / "config/tailscale-route.json"
    try:
        if path.is_symlink() or path.parent.is_symlink() or not pinned or "credential" not in state:
            return None
        info = path.stat()
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.geteuid()
                or info.st_mode & 0o077 or info.st_size > 4096):
            return None
        record = json.loads(path.read_text())
        if set(record) != {"master_id", "agent_id", "device_id", "origin", "master_ip", "node_ip",
                           "tailnet", "master_peer_id", "node_peer_id"}:
            return None
        if (record["master_id"] != pinned["master_id"] or record["agent_id"] != state["agent_id"]
                or record["device_id"] != state["device_id"]
                or not re.fullmatch(r"[A-Za-z0-9_-]{1,128}", record["master_peer_id"])
                or not re.fullmatch(r"[A-Za-z0-9_-]{1,128}", record["node_peer_id"])
                or record["master_peer_id"] == record["node_peer_id"]
                or not re.fullmatch(r"[a-z0-9][a-z0-9.-]{0,251}", record["tailnet"])
                or not record["tailnet"].endswith(".ts.net")):
            return None
        origin = https_origin(record["origin"])
        master, node = overlay_ip(record["master_ip"]), overlay_ip(record["node_ip"])
        # TLS name belongs to the operator-approved tailnet. Owner may use a
        # private CA for this name, but not an arbitrary public endpoint.
        if not urlsplit(origin).hostname.endswith("." + record["tailnet"]):
            return None
        if master == node:
            return None
        from dataclasses import replace
        return replace(settings, origin=origin, dial_host=master, dial_port=urlsplit(origin).port or 443,
                       route_source="tailscale", route_interface="", dial_source=node)
    except (OSError, ValueError, TypeError, KeyError):
        return None
