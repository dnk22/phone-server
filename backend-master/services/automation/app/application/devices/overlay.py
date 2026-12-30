"""Tailscale-only observation through an operator-owned native Master client.

The provider control plane remains external. A CGNAT address or node claim
is never sufficient: require configured stable IDs and current provider data.
"""
import ipaddress
import json
import os
import re
import stat
import subprocess
from pathlib import Path
from uuid import UUID

from app.core.config import get_settings

OVERLAY = ipaddress.IPv4Network("100.64.0.0/10")
DEVICE = r"device-[a-f0-9]{20}"
NODE = r"[A-Za-z0-9_-]{1,128}"
DNS = r"[a-z0-9](?:[a-z0-9.-]{0,251}[a-z0-9])?"


def overlay_ip(value):
    if not isinstance(value, str):
        raise ValueError("Invalid overlay address")
    address = ipaddress.IPv4Address(value)
    if address not in OVERLAY or address in (OVERLAY.network_address, OVERLAY.broadcast_address):
        raise ValueError("Invalid overlay address")
    return str(address)


def binding_config():
    """Private operator policy: no browser API can write this file."""
    settings = get_settings()
    if not settings.PHONE_TAILSCALE_POLICY_PATH:
        return None
    path = Path(settings.PHONE_TAILSCALE_POLICY_PATH)
    if not path.is_absolute() or path.is_symlink() or path.parent.is_symlink():
        raise ValueError("Invalid overlay policy")
    info = path.stat()
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.geteuid()
            or info.st_mode & 0o077 or info.st_size > 65536):
        raise ValueError("Invalid overlay policy")
    data = json.loads(path.read_text())
    if (not isinstance(data, dict) or set(data) != {"tailnet", "master_id", "devices"}
            or not isinstance(data["tailnet"], str) or not re.fullmatch(DNS, data["tailnet"]) or not data["tailnet"].endswith(".ts.net")
            or not isinstance(data["master_id"], str) or not re.fullmatch(NODE, data["master_id"])
            or not isinstance(data["devices"], dict) or len(data["devices"]) > 256):
        raise ValueError("Invalid overlay policy")
    seen = set()
    for key, entry in data["devices"].items():
        if (not re.fullmatch(DEVICE, key) or not isinstance(entry, dict)
                or set(entry) != {"agent_id", "peer_id"}
                or not isinstance(entry["peer_id"], str) or not re.fullmatch(NODE, entry["peer_id"])
                or entry["peer_id"] == data["master_id"] or entry["peer_id"] in seen
                or not isinstance(entry["agent_id"], str)
                or str(UUID(entry["agent_id"])) != entry["agent_id"]):
            raise ValueError("Invalid overlay binding")
        seen.add(entry["peer_id"])
    return data


def native_status():
    # Administrator-configured local native executable, never a request argument.
    path = Path(get_settings().PHONE_TAILSCALE_CLI)
    if not path.is_absolute() or not path.is_file() or not os.access(path, os.X_OK):
        raise ValueError("Native Tailscale CLI unavailable")
    process = subprocess.run([str(path), "status", "--json"], stdin=subprocess.DEVNULL,
                             stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=3, check=True)
    if len(process.stdout) > 2 * 1024**2:
        raise ValueError("Oversized provider status")
    return json.loads(process.stdout)


def verified_peer(policy, status, device_id, agent_id, peer=None, master=None):
    """Return only the unique native peer and Master IPv4 from current status."""
    if not policy or not agent_id or not isinstance(status, dict) or status.get("BackendState") != "Running" or status.get("TUN") is not True:
        return None
    entry = policy["devices"].get(device_id)
    tailnet = status.get("CurrentTailnet")
    own = status.get("Self")
    peers = status.get("Peer")
    if (not entry or entry["agent_id"] != agent_id or not isinstance(tailnet, dict)
            or tailnet.get("MagicDNSSuffix") != policy["tailnet"] or not isinstance(own, dict)
            or own.get("ID") != policy["master_id"] or own.get("Online") is not True
            or not isinstance(peers, dict)):
        return None
    matches = [p for p in peers.values() if isinstance(p, dict) and p.get("ID") == entry["peer_id"]]
    if len(matches) != 1 or matches[0].get("Online") is not True or matches[0].get("InNetworkMap") is not True or matches[0].get("ShareeNode") is not False:
        return None

    for node in (own, matches[0]):
        dns = node.get("DNSName")
        if not isinstance(dns, str) or not dns.rstrip(".").endswith("." + policy["tailnet"]):
            return None

    def addresses(node):
        values = node.get("TailscaleIPs")
        if not isinstance(values, list):
            return []
        result = []
        for value in values:
            try:
                result.append(overlay_ip(value))
            except ValueError:
                continue  # IPv6 not enabled by this initial transport.
        return result

    own_ips, peer_ips = addresses(own), addresses(matches[0])
    if len(own_ips) != 1 or len(peer_ips) != 1 or own_ips == peer_ips:
        return None
    # Do not accept a second peer claiming the same address.
    if sum(peer_ips[0] in addresses(p) for p in peers.values() if isinstance(p, dict)) != 1:
        return None
    if (peer is not None and peer != peer_ips[0]) or (master is not None and master != own_ips[0]):
        return None
    return peer_ips[0], own_ips[0]


def authorized_peer(device_id, agent_id, peer=None, master=None):
    try:
        policy = binding_config()
        if not policy or device_id not in policy["devices"]:
            return None
        return verified_peer(policy, native_status(), device_id, agent_id, peer, master)
    except (OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError):
        return None
