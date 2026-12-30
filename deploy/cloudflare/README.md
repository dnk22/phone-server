# Optional Master HTTPS/WSS ingress (CE-04)

Cloudflare is an optional **Master role** extension, not a phone VPN and
not a node catalog entry. The reviewed configuration is an operator-assisted
template; there is no cloud API, DNS mutation, tunnel credential handling,
or automatic installation. Node-side tunnels and unsupported hosts are
not offered. Keep existing LAN/USB and Tailscale available during setup.

References: [Cloudflare tunnel configuration](https://developers.cloudflare.com/tunnel/configuration/),
[HTTPS origin verification](https://developers.cloudflare.com/tunnel/troubleshooting/https-origins/).

1. On approved Master Linux/macOS host, install official native cloudflared
   and nginx using the operator's trusted package workflow. Android/Termux
   hosting of this profile is not verified. Configure a named tunnel and
   DNS in the operator's account; keep token/credential file private and
   out of the repo, environment shared with Web, and diagnostic logs.
2. Replace example hostnames consistently in the templates; provision
   origin certificates trusted by the connector CA pools, with SANs for
   respective hosts. Do not disable TLS verification. Bind the dedicated
   Core Agent TLS ingress on loopback 8443 (existing `make agent-ingress`
   with the approved cert/key and `--no-proxy-headers`). If using native
   Tailscale also, run its dedicated bind separately on the overlay IP.
   Include exact `https://agent.example.com` in Core AGENT_MASTER_ORIGINS.
   Existing enrolled Agents use their already verified HTTPS origin before
   trust migration; new WAN fallback requires the pinned Master and an
   explicitly approved `MASTER_ENDPOINTS` entry.
3. Use `nginx.conf` on a loopback-only 8444 listener with Web production
   build in its static root. Keep Core :8000, Automation :8300, Stream
   API :8302, Gateway :8301 and PostgreSQL loopback; set backend trusted
   proxy scope to the local nginx only, not arbitrary forwarded headers.
   Web same-origin API base `/api/v1`. When Stream is enabled, set
   `SCREEN_STREAM_GATEWAY_PUBLIC_URL=wss://app.example.com`; only viewer
   WSS is routed, not ingest, raw ADB, SSH, IPC or internal APIs. Configure
   Core production cookie/auth settings for HTTPS, do not weaken RBAC.
4. Validate nginx config with `nginx -t` and cloudflared ingress with
   `cloudflared tunnel ingress validate` locally against your selected
   config. Activate the named tunnel using existing host supervisor.
   Neither config validation nor cloudflared running implies readiness.
5. Owner acceptance: verify public TLS cert/Host, Web login and authorized
   Core API, verified Agent WSS challenge and authenticated rejoin from
   outside LAN, viewer WSS with permitted token and denial for invalid
   token; verify 404 for internal/ingest/other hosts and no public raw
   TCP ports. Record real observations, not provider dashboard green
   state. Cloudflare never grants private SSH or WAN ADB readiness.
6. Rollback only after proving an independent management path: stop only
   the selected tunnel, remove approved DNS route via provider console,
   remove local public origin candidate; keep native Agent/runit/SSH and
   unrelated services untouched. Do not revoke device identity or modify
   provider secrets in the application.

Status is manual/unverified until real TLS and authenticated transport
checks pass; the Android extension catalog intentionally does not claim
Cloudflare installed on any phone.
