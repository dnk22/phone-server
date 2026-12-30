"""Optional DNS-SD advertisement for the dedicated TLS Agent ingress."""
import asyncio
from contextlib import asynccontextmanager
import ipaddress
import logging
import re
import socket
import ssl
from urllib.parse import urlsplit

from app.core.config import get_settings
from . import master_identity

TYPE = "_phone-master._tcp.local."
PRIVATE = tuple(ipaddress.ip_network(x) for x in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16"))
logger = logging.getLogger(__name__)


def address(name):
    if not re.fullmatch(r"[A-Za-z0-9_.-]{1,32}", name) or name.lower().startswith(
        ("lo", "tun", "tap", "utun", "wg", "tailscale", "docker", "veth", "ppp", "rmnet", "pdp")
    ):
        raise ValueError("Explicit LAN interface required")
    import ifaddr
    values = []
    for adapter in ifaddr.get_adapters():
        if adapter.name == name:
            for addr in adapter.ips:
                if isinstance(addr.ip, str):
                    interface = ipaddress.IPv4Interface(f"{addr.ip}/{addr.network_prefix}")
                    if any(interface.network.subnet_of(scope) for scope in PRIVATE):
                        values.append(interface)
    if len(values) != 1:
        raise ValueError("LAN interface unavailable or ambiguous")
    return str(values[0].ip)


def tls_ready(cfg, ip):
    origin = master_identity.origin(cfg.AGENT_DISCOVERY_ORIGIN)
    ctx = ssl.create_default_context(cafile=cfg.AGENT_DISCOVERY_CA or None)
    with socket.create_connection((ip, 8443), timeout=3) as raw:
        with ctx.wrap_socket(raw, server_hostname=urlsplit(origin).hostname):
            pass


def advertisement(cfg, ip, profile, approved):
    from zeroconf import ServiceInfo
    origin = master_identity.origin(cfg.AGENT_DISCOVERY_ORIGIN)
    if origin not in approved or urlsplit(origin).port != 8443 or len(origin.encode("ascii")) > 240:
        raise ValueError("Discovery must advertise the approved TLS ingress on port 8443")
    # Public identity hint only; SRV target is a DNS-SD name, TLS authority is
    # the independently approved origin, never the discovered address/name.
    suffix = profile["master_id"].split(":")[1][:24]
    return ServiceInfo(TYPE, f"phone-{suffix}.{TYPE}", port=8443,
                       parsed_addresses=[ip], server=f"phone-{suffix}.local.",
                       properties={"v": "1", "master_id": profile["master_id"], "origin": origin},
                       host_ttl=30, other_ttl=30)


async def advertise(cfg):
    from zeroconf import IPVersion
    from zeroconf.asyncio import AsyncZeroconf
    current = None
    zc = info = None

    async def close():
        nonlocal zc, info
        if zc is not None:
            try:
                if info is not None:
                    await zc.async_unregister_service(info)
            except Exception:
                logger.warning("LAN Master discovery unregister unavailable")
            finally:
                try:
                    await zc.async_close()
                except Exception:
                    logger.warning("LAN Master discovery close unavailable")
                zc = info = None

    try:
        while True:
            try:
                ip = await asyncio.to_thread(address, cfg.AGENT_DISCOVERY_INTERFACE)
                key, approved = master_identity.configured()
                profile = await asyncio.to_thread(master_identity.public_profile, key)
                signature = (ip, profile["master_id"], cfg.AGENT_DISCOVERY_ORIGIN)
                if signature != current:
                    await close()
                    info = advertisement(cfg, ip, profile, approved)
                    await asyncio.to_thread(tls_ready, cfg, ip)
                    zc = AsyncZeroconf(interfaces=[ip], ip_version=IPVersion.V4Only)
                    await zc.async_register_service(info, allow_name_change=False)
                    current = signature
                    logger.info("LAN Master discovery available")
            except Exception:
                await close()
                current = None
                logger.warning("LAN Master discovery unavailable; configured ingress unaffected")
            await asyncio.sleep(10)
    finally:
        await close()


@asynccontextmanager
async def lifespan(_app):
    task = None
    cfg = get_settings()
    if cfg.AGENT_DISCOVERY_ENABLED:
        try:
            import zeroconf  # optional, installed from reviewed offline wheels
            import ifaddr
            task = asyncio.create_task(advertise(cfg), name="master-mdns")
        except ImportError:
            logger.warning("LAN Master discovery unsupported; optional wheels unavailable")
    try:
        yield
    finally:
        if task:
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass
            except Exception:
                logger.warning("LAN Master discovery cleanup unavailable")
