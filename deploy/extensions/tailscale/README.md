# Tailscale extension (assisted Android setup)

Use the official Android client on Android 8+. No Android CLI, root,
APK download, account login automation or VPN consent bypass. Native Master
CLI must be installed independently from the official distribution and
running in TUN mode (Linux/macOS); no userspace proxy or subnet routes.

- [Android installation](https://tailscale.com/docs/install/android)
- [CLI availability](https://tailscale.com/docs/reference/tailscale-cli)
- [Android official app ID](https://tailscale.com/docs/integrations/mdm/android)
- [Native status fields](https://github.com/tailscale/tailscale/blob/main/ipn/ipnstate/ipnstate.go)

The extension manages **assisted setup/update/uninstall**, not the VPN app.
Start a job with enrolled node physically connected over authorized USB.
Use the OS app store/official app and the operator-owned tailnet. USB
package observation is distinct from verified tunnel readiness; no APK
is bundled and the app-store signing/update flow is operator-owned.
For update, the initial version must be observable and the verified new
version must be higher. For update/uninstall, USB key-only SSH recovery
must be working before instructions are issued. Cancel only before any
unresolved changes; stop if a provider cannot be verified.

## Master policy & local route profile

In a private, operator-owned directory create a mode 0600 JSON file outside
the repo, with this shape (all values illustrative; replace every value):

```json
{
  "tailnet": "example.ts.net",
  "master_id": "masterStableNodeID",
  "devices": {
    "device-00000000000000000000": {
      "agent_id": "00000000-0000-4000-8000-000000000000",
      "peer_id": "phoneStableNodeID"
    }
  }
}
```

Set Automation `PHONE_TAILSCALE_POLICY_PATH` to its absolute path and
`PHONE_TAILSCALE_CLI` to the absolute native executable path. Verify
`tailscale status --json` locally against the operator's Machines page:
current MagicDNS tailnet suffix, Self.ID, exact peer ID, assigned IPv4
addresses, native TUN, online and current network map; no shared peer.
Associate peer ID with the canonical node only after physically verifying
the selected phone; never infer identity from IP or name. Do not copy the
raw status JSON into tickets/logs: it may contain sensitive fields.

Restrict tailnet policy out of band: allow only enrolled node to the
Master's TLS Agent listener (8443), Master to that node's existing key-only
SSH (18022). No exit node, subnet router, public raw TCP, or ADB rule.
Provider policy is owner-controlled; actual WSS and SSH are verified
separately. In particular, an online peer does not prove permitted SSH.

On Master use the existing TLS Agent ingress bound to the verified
Tailscale address, with a certificate valid for the approved HTTPS host
and `AGENT_MASTER_ORIGINS` containing the exact origin. Maintain existing
LAN/USB listeners. Do not proxy the overlay listener through an ingress
which rewrites the client address. On the phone, transfer a mode 0600
`$SERVER_HOME/config/tailscale-route.json` through the existing trusted
USB/manual configuration path, after matching the policy and native
provider data:

```json
{
  "master_id": "sha256:REPLACE_WITH_EXISTING_MASTER_ID",
  "agent_id": "00000000-0000-4000-8000-000000000000",
  "device_id": "device-00000000000000000000",
  "origin": "https://master.example.ts.net:8443",
  "master_ip": "100.64.0.10",
  "node_ip": "100.64.0.20",
  "tailnet": "example.ts.net",
  "master_peer_id": "masterStableNodeID",
  "node_peer_id": "phoneStableNodeID"
}
```

Do not add this overlay authority to generic MASTER_ENDPOINTS. The profile
is local operator authorization; no credentials or keys belong in it.
Agent binds the exact overlay socket source/destination and verifies TLS
and pinned Master proof before authentication. Master independently checks
native membership on every ready/heartbeat against the authenticated
Agent identity and observed socket peer. On Android platforms which
cannot bind the assigned VPN source, route is unavailable (no fallback
to unverified CGNAT). Use separate `MASTER_LAN_ORIGINS` (comma-separated
subset of MASTER_URL/MASTER_ENDPOINTS) to prioritize configured LAN
origins; mDNS and USB retain priority. Healthy sessions aren't interrupted
on route appearance. Test reconnect intentionally during owner acceptance.

On update, keep USB connected, verify SSH recovery, update through the
official app and return to the approved overlay. On removal, first verify
USB SSH recovery, remove the local route profile, disconnect/uninstall
the native app using Android UI and recheck package absence over USB.
Remove the binding in private Master policy and revoke provider enrollment
out of band if desired. No application API modifies tailnet policy.
CE-05 is responsible for ADB/media; this extension never advertises WAN ADB.
