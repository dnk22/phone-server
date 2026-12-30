# Device Agent V2

Native Python 3.11+ with one pinned pure Python WebSocket dependency. No inbound listener.
See [Termux deployment](../deploy/device-agent/termux/README.md) and
[wire contract](../docs/device-agent-v2/contracts.md).

Set MASTER_URL to the HTTPS origin, AGENT_NAME to a display name, SSH_PORT to
the local OpenSSH port and optionally MASTER_CA to a private CA file. Loopback
HTTP is supported locally. SERVER_HOME defaults to ~/server. Supply a short
lived admin enrollment token via config/enrollment (0600). Run `python -m app.main`
in the installed venv. A private state/identity.json persists the random
installation ID, retry proof and issued credential. Never copy it between nodes.
A changed Master origin or invalid state fails closed. Revoke before replacing
a device. Run `python -m unittest discover -s tests` in device-agent.

The main loop runs independent telemetry collection and reconnection.
`identity.py` and `enrollment.py` own the installation state.
`connection.py` verifies the protocol envelope and manages commands.
Health, network, core status and bounded logs are under `app/modules`.
The runit service executes the Agent as an unprivileged Termux process.

## Enhanced telemetry (DA-12)

Native reads remain the default. For a rooted Android device with a locally
approved Magisk Superuser grant, optionally set `AGENT_ROOT_TELEMETRY=true` in
`~/server/config/agent.env`. The service continues to run as the Termux UID.
Only fixed read-only `/system/bin/cat /proc/stat` and
`/system/bin/dumpsys battery` are executed through `su -c` if native
collection fails; the probe uses `/system/bin/id -u`. Each subprocess has a
three-second timeout. Failed root probes and individual source failures are
retried no more frequently than once per 60 seconds. No Master API or remote
command can change this setting or supply a root command.

Root grant is a local operator decision. Magisk authorization for Termux is
UID-wide, not limited to the collector. A non-root phone, a denied grant or a
missing source must continue to enroll and report unavailable values as null.
RAM uses native MemTotal and MemAvailable; missing values are not zero.
Battery charging follows Android status, not plugged power. See the contract
for units and optional fields. Update Master before deploying this Agent.

## CE-01 — verified Master endpoint fallback (opt-in)

Upgrade Master ingress first, configure its dedicated identity key and TLS
origins (see [Core CE-01 setup](../backend-master/fast-api/README.md#ce-01-verified-master-endpoint-fallback)),
then upgrade the Agent while its original authenticated HTTPS origin is still
available. Existing IDs, proof, credential and USB association are unchanged.
The Agent obtains a public Master profile over the original verified TLS
origin, then proves its key on the same new TLS WebSocket before presenting
a credential; only after authenticated ready.ack does it atomically pin the
profile to the installation in private state/master-trust.json. No new
native Python dependency: OpenSSH ssh-keygen -Y verification is required for
this opt-in mode. Unsupported verification fails closed.

The private config/agent.env may list up to seven extra, operator-approved
HTTPS origins in MASTER_ENDPOINTS (comma-separated). MASTER_URL is still
the default bootstrap origin. For example:

```sh
export MASTER_ENDPOINTS='https://master.example.net:8443,https://master-private.example.net:8443'
```

Every candidate must use a valid TLS certificate for its hostname, the
configured trust CA, and the same Master identity. On failed session the
Agent rotates configured candidates with existing bounded backoff; it prefers
the last authenticated ready endpoint in state/master-route.json and does not
interrupt a healthy connection. That cache is an optimization, not authority.
Once pinned, no fallback to legacy bearer-in-header on a new or old origin.
With no opt-in Master profile (HTTP 404), V2 stays on the original origin;
plaintext loopback never bootstraps a trusted profile. Fresh enrollment uses
the existing authorized TLS bootstrap; a pinned reissue uses the same
verified channel and existing invitation/claim rules. Preserve both private
identity and trust files during update, backup, credential reissue and
rollback. Never delete trust to bypass verification or modify credentials.

The ready/heartbeat network snapshot uses the actual socket local IP and
rechecks interfaces instead of the old origin route. Alternate origins
(and verified non-private peers) are conservatively remote until LAN/overlay
capability proof is implemented; no new remote SSH or ADB connection is
authorized by telemetry alone. LAN discovery, USB forwarding, verified
SSH/ADB resolver and provider-specific routes remain later CE phases.

### CE-02 — optional LAN discovery and USB recovery

The existing Agent, runit and SSH install is unchanged. Discovery and reverse
are off by default. Configure a stable approved HTTPS hostname (certificate SAN
must match it; Master must allow the origin). An IPv4 address in an advertisement
is a temporary dial hint, not the TLS name or Master identity. Retain the
original reachable origin during CE-01 migration; do not reset existing pins.

For a fresh assisted setup, the administrator provides the approved Master
public profile as `~/server/config/master-profile.json` (0600), the approved
`MASTER_URL`, CA via `MASTER_CA`, and a one-use invitation. Verify the profile
fingerprint out of band or use existing verified USB SSH provisioning. Fresh
discovery/reverse enrollment without that approval refuses to send the invite.
Legacy manual setup remains supported. Enrolled installations retain their
identity, credential and pin through IP changes.

Optional entries in private `~/server/config/agent.env`:
```sh
export MASTER_DISCOVERY_ENABLED=true
export MASTER_DISCOVERY_INTERFACE=wlan0
export MASTER_USB_REVERSE_ENABLED=false
```
Use the actual authorized LAN interface, not a VPN/tunnel; if Android denies
interface or multicast access, approved configured DNS/HTTPS remains the
fallback. Prepare/install the two reviewed discovery wheels as described in
the [Termux guide](../deploy/device-agent/termux/README.md#ce-02-optional-discovery-artifacts).
Reverse uses the fixed device loopback TCP 18443 to Master ingress TCP 8443
only after Automation has authorized and verified the physical USB binding.
TLS Host, SNI and key proof are unchanged; the route does not imply SSH or ADB
readiness. The Agent never opens an inbound listener. Restart only the Agent
via the existing supervised recovery process after approved config changes.
Rollback: disable both switches, retain pin/identity/CA/original URL and SSH.
Android multicast, USB reverse scope, and actual IP-change recovery require
owner device acceptance; no desktop test proves them.

### CE-04 — optional Tailscale route

Use the local operator-approved private route profile described in
[the extension guide](../deploy/extensions/tailscale/README.md) after
native Agent enrollment and verified Master trust. No Tailscale CLI on
Android, no dependency on the VPN app at Agent startup, no credential
transmission before source/destination binding, TLS and Master proof.
USB and LAN hints remain preferred; explicitly list configured LAN origins
with MASTER_LAN_ORIGINS. The operator may configure a separate HTTPS
public fallback via MASTER_ENDPOINTS; it does not enable SSH/ADB.
