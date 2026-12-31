"""Independent, read-only capability observations; no probes on inventory reads."""
from .network_policy import policy


def observations(device, snapshot=None):
    agent = device.agent if device.agent and device.agent.fresh() else None
    seen = snapshot.get("checked_at") if snapshot else None
    net = agent.network if agent else None

    def obs(state="unknown", transport=None, timestamp=None, reason=None):
        return {"state": state, "transport": transport, "observed_at": timestamp, "reason": reason}

    management = obs()
    ssh = obs()
    lan = obs()
    tailscale = obs()
    usb = obs("ready", "adb_usb", device.adb_seen) if device.adb_usb else obs("unavailable")
    if net:
        lan_allowed = policy.allows(device.device_id, agent.agent_id, "lan")
        route = net.management_route
        probe_seen = net.reachability_checked_at or seen
        verified_lan = net.reachability_fresh() and agent.link == "lan" and net.ssh_reachability == "ready" and lan_allowed
        verified_overlay = net.reachability_fresh() and route == "tailscale" and net.overlay_verified
        management = obs("ready", "usb_reverse" if route == "usb_reverse" else
                         "tailscale" if verified_overlay else "lan" if verified_lan else
                         "configured_unknown", seen)
        lan = obs("ready", "lan", probe_seen) if verified_lan else obs("unknown", reason="LAN access not verified")
        tailscale = obs("ready", "tailscale", probe_seen) if verified_overlay else obs("unknown")
        if verified_lan or verified_overlay:
            ssh = obs("ready" if net.ssh_reachability == "ready" else "unavailable",
                      "lan" if verified_lan else "tailscale", probe_seen)
    proof = device.stream_proof
    if device.stream_available:
        target = obs("ready", "adb_usb", device.adb_seen) if device.adb_usb else obs("ready", proof.transport, proof.verified_at)
    else:
        target = obs("stale" if proof else "unavailable", reason="No current verified ADB target")
    return {"management": management, "ssh": ssh, "usb": usb, "lan": lan,
            "tailscale": tailscale, "stream_target": target}
