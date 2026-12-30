"""Remote SSH readiness is scoped to a current authenticated ingress peer.

No arbitrary probe API. Explicit Master-side LAN interface and per-device
allowlist are required for CE-02 paths. Legacy V2 observations are unchanged.
"""
import asyncio
import ipaddress
import re
import subprocess
import socket

from app.core.config import get_settings
from app.integrations.provisioning.artifacts import CACHE, KEY

PRIVATE = tuple(ipaddress.ip_network(x) for x in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16"))


def private_scope(name, peer):
    if not re.fullmatch(r"[A-Za-z0-9_.-]{1,32}", name) or name.lower().startswith(
        ("lo", "tun", "tap", "utun", "wg", "tailscale", "docker", "veth", "ppp", "rmnet", "pdp")
    ):
        return False
    import ifaddr
    address = ipaddress.IPv4Address(peer)
    for adapter in ifaddr.get_adapters():
        if adapter.name != name:
            continue
        for addr in adapter.ips:
            if isinstance(addr.ip, str):
                interface = ipaddress.IPv4Interface(f"{addr.ip}/{addr.network_prefix}")
                if (any(interface.network.subnet_of(scope) for scope in PRIVATE)
                        and address in interface.network and address not in (
                            interface.ip, interface.network.network_address, interface.network.broadcast_address)):
                    # UDP connect selects the local route without sending data.
                    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as route:
                        route.connect((str(address), 18022))
                        if route.getsockname()[0] == str(interface.ip):
                            return str(interface.ip)
    return None


def verified_ssh(device_id, peer, port):
    if port != 18022 or not re.fullmatch(r"device-[0-9a-f]{20}", device_id):
        return False
    source = private_scope(get_settings().PHONE_LAN_INTERFACE, peer)
    if not source:
        return False
    return verified_ssh_at(device_id, peer, source)


def verified_ssh_at(device_id, peer, source, port=18022):
    result = _verified_ssh_command(device_id, peer, source, port, False)
    return result is not None and result.returncode == 0


def verified_adb_tls_port(device_id, peer, source):
    """Only the pinned SSH host may report its current Android TLS port."""
    result = _verified_ssh_command(device_id, peer, source, 18022, True)
    if result is None or result.returncode != 0:
        return None
    raw = result.stdout.decode("ascii", errors="replace").strip()
    if not re.fullmatch(r"[0-9]{1,5}", raw):
        return None
    port = int(raw)
    return port if 1024 <= port <= 65535 and port not in (5555, 18022) else None


def _verified_ssh_command(device_id, peer, source, port, tls_port):
    if not re.fullmatch(r"device-[0-9a-f]{20}", device_id):
        return None
    known = CACHE / (device_id + ".host")
    if (known.is_symlink() or not known.is_file() or known.stat().st_size > 1024):
        return None
    record = known.read_text().strip()
    if not re.fullmatch(re.escape(device_id) + r" ssh-ed25519 [A-Za-z0-9+/=]+", record):
        return None
    known_path = str(known).replace("\\", "\\\\").replace('"', '\\"')
    result = subprocess.run(["ssh", "-F", "/dev/null", "-i", str(KEY),
                             "-oIdentitiesOnly=yes", "-oBatchMode=yes",
                             "-oConnectTimeout=3", "-oStrictHostKeyChecking=yes",
                             "-oHostKeyAlgorithms=ssh-ed25519",
                             "-oHostKeyAlias=" + device_id, "-oGlobalKnownHostsFile=/dev/null",
                             f'-oUserKnownHostsFile="{known_path}"',
                             "-oUpdateHostKeys=no", "-b", source, "-p", str(port), peer, "getprop service.adb.tls.port" if tls_port else "true"],
                            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE if tls_port else subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL, timeout=4)
    return result


def scoped(device_id, peer, network, agent_id=None):
    from .network_policy import policy
    cfg = get_settings()
    try:
        return (policy.allows(device_id, agent_id, "lan")
                and peer is not None and peer == network.get("active_address")
                and peer == network.get("lan_ip_candidate")
                and private_scope(cfg.PHONE_LAN_INTERFACE, peer))
    except (ImportError, OSError, ValueError, TypeError):
        return False


async def resolve_snapshot(device_id, peer, snapshot, agent_id=None, direct_ingress=False):
    net = snapshot["network"]
    route = net.get("management_route")
    if route is None:
        return snapshot  # legacy CE-01 contract
    net["ssh_reachability"] = "unavailable"
    # The peer is observed by Core, never accepted from the claimed snapshot.
    net["master_observed_peer"] = peer
    if route == "tailscale":
        from .overlay import authorized_peer
        # A VPN source claim cannot create LAN/ADB or SSH authority.
        net["lan_ip_candidate"] = None
        net["adb_tcpip_ready"] = False
        snapshot["device"]["link"] = "wan"
        net["overlay_verified"] = False
        net["overlay_master_ip"] = None
        if direct_ingress and peer and net.get("management_local") == peer and net.get("management_peer"):
            bound = await asyncio.to_thread(authorized_peer, device_id, agent_id, peer,
                                            net["management_peer"])
            if bound:
                net["overlay_verified"] = True
                net["overlay_master_ip"] = bound[1]
                try:
                    if net["ssh_port"] == 18022 and await asyncio.to_thread(
                        verified_ssh_at, device_id, bound[0], bound[1]
                    ):
                        net["ssh_reachability"] = "ready"
                except (OSError, ValueError, subprocess.SubprocessError):
                    pass
        return snapshot
    if (route == "usb_reverse" or snapshot["device"]["link"] != "lan"
            or not await asyncio.to_thread(scoped, device_id, peer, net, agent_id)):
        net["lan_ip_candidate"] = None
        net["adb_tcpip_ready"] = False
        return snapshot
    try:
        if await asyncio.to_thread(verified_ssh, device_id, peer, net["ssh_port"]):
            net["ssh_reachability"] = "ready"
            if net.get("adb_tcpip_port") != 5555:
                net["adb_tcpip_ready"] = False
        else:
            net["adb_tcpip_ready"] = False
    except (OSError, ValueError, subprocess.SubprocessError):
        net["adb_tcpip_ready"] = False
    return snapshot
