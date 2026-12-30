"""Bounded, untrusted DNS-SD hints. Import optional dependencies only on opt-in."""
import asyncio
import ipaddress
import logging
import re
import time
from dataclasses import dataclass
from urllib.parse import urlsplit

from app.master_trust import https_origin

TYPE = "_phone-master._tcp.local."
MAX_HINTS = 8
PRIVATE = tuple(ipaddress.ip_network(x) for x in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16"))


def lan_interface(name):
    if not name or not re.fullmatch(r"[A-Za-z0-9_.-]{1,32}", name):
        raise ValueError("Explicit LAN interface required")
    if name.lower().startswith(("lo", "tun", "tap", "utun", "wg", "tailscale", "docker", "veth", "ppp", "rmnet", "pdp")):
        raise ValueError("Not a LAN interface")
    import ifaddr
    values = []
    for adapter in ifaddr.get_adapters():
        if adapter.name != name:
            continue
        for addr in adapter.ips:
            if isinstance(addr.ip, str):
                interface = ipaddress.IPv4Interface(f"{addr.ip}/{addr.network_prefix}")
                if any(interface.network.subnet_of(scope) for scope in PRIVATE):
                    values.append(interface)
    if len(values) != 1:
        raise ValueError("LAN interface unavailable or ambiguous")
    return values[0]


@dataclass(frozen=True)
class Hint:
    origin: str
    address: str
    port: int
    interface: str
    master_id: str
    expires: float


def hints(info, local, interface, approved, master_id, now, ttl=None):
    try:
        props = info.properties
        if set(props) != {b"v", b"master_id", b"origin"} or props[b"v"] != b"1":
            return []
        raw = props[b"origin"]
        if not isinstance(raw, bytes) or len(raw) > 240:
            return []
        origin = https_origin(raw.decode("ascii"))
        identity = props[b"master_id"].decode("ascii")
        if not re.fullmatch(r"sha256:[0-9a-f]{64}", identity) or identity != master_id or origin not in approved:
            return []
        if type(info.port) is not int or info.port != (urlsplit(origin).port or 443):
            return []
        # DNS-SD address and service TTL values bound the hint lifetime. This
        # browser is fresh for each retry, never a persistent stale DNS cache.
        ttl = min(float(info.host_ttl), float(info.other_ttl), 10.0, float(ttl) if ttl is not None else 10.0)
        if not 0 < ttl <= 10:
            return []
        result = []
        for raw_address in info.addresses[:MAX_HINTS]:
            try:
                address = ipaddress.IPv4Address(raw_address)
            except ValueError:
                continue
            if address in local.network and address not in (
                local.network.network_address, local.network.broadcast_address, local.ip
            ) and any(address in scope for scope in PRIVATE):
                hint = Hint(origin, str(address), info.port, interface, identity, now + ttl)
                if hint not in result:
                    result.append(hint)
        return result
    except (AttributeError, KeyError, UnicodeError, ValueError, TypeError, OverflowError):
        return []


async def discover(settings, pinned):
    """One bounded discovery window, cancellable; no session preemption."""
    if not settings.discovery_enabled or pinned is None:
        return ()
    try:
        from zeroconf import IPVersion, ServiceStateChange, current_time_millis
        from zeroconf.asyncio import AsyncZeroconf, AsyncServiceBrowser, AsyncServiceInfo

        local = await asyncio.to_thread(lan_interface, settings.discovery_interface)
        approved = {https_origin(x) for x in (settings.origin, *settings.candidates)}
        active = {}
        changed = asyncio.Event()

        def event(zeroconf, service_type, name, state_change):
            if service_type != TYPE or not isinstance(name, str) or len(name) > 255:
                return
            if state_change == ServiceStateChange.Removed:
                active.pop(name, None)
            elif name in active or len(active) < MAX_HINTS:
                # Value generation detects removal/change during async resolution.
                active[name] = time.monotonic()
            changed.set()

        zc = AsyncZeroconf(interfaces=[str(local.ip)], ip_version=IPVersion.V4Only)
        browser = None
        try:
            browser = AsyncServiceBrowser(zc.zeroconf, TYPE, handlers=[event])
            try:
                await asyncio.wait_for(changed.wait(), 2)
                await asyncio.sleep(0.2)
            except TimeoutError:
                return ()
            async def resolve(name, generation):
                info = AsyncServiceInfo(TYPE, name)
                if await info.async_request(zc.zeroconf, 1800) and active.get(name) == generation:
                    # SRV/TXT and A records are required and must still be live.
                    # DNS types: A=1, TXT=16, SRV=33, class IN=1.
                    cache = zc.zeroconf.cache
                    records = [cache.get_by_details(name, typ, 1) for typ in (16, 33)]
                    records += cache.get_all_by_details(info.server, 1, 1)
                    if len(records) < 3 or any(r is None for r in records):
                        return name, generation, []
                    ttl = min(r.get_remaining_ttl(current_time_millis()) for r in records)
                    return name, generation, hints(info, local, settings.discovery_interface, approved,
                                                   pinned["master_id"], time.monotonic(), ttl)
                return name, generation, []

            batches = await asyncio.wait_for(asyncio.gather(
                *(resolve(name, generation) for name, generation in list(active.items()))
            ), 2.2)
            if await asyncio.to_thread(lan_interface, settings.discovery_interface) != local:
                return ()
            result = {}
            for name, generation, batch in batches:
                if active.get(name) != generation:
                    continue
                for hint in batch:
                    result[(hint.origin, hint.address, hint.port, hint.interface)] = hint
            return tuple(result.values())[:MAX_HINTS]
        finally:
            try:
                if browser is not None:
                    await browser.async_cancel()
            finally:
                await zc.async_close()
    except Exception:
        logging.warning("LAN discovery unavailable; using configured routes")
        return ()
