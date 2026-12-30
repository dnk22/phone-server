# Stream — assisted setup capability

No permanent phone application, daemon, Node.js or Producer is installed by this
extension. The optional Master Stream service (API/Gateway/Producer) uses the
same Master-local ADB server as Automation. scrcpy pushes its compatible server
for the session; USB-only viewing does not require enrollment or this job.

- USB: authorize the Master ADB key on the selected phone. No agent required.
- LAN: enroll and explicitly confirm the phone USB association in Core. Use CE-02
  authenticated LAN ingress, interface and device allowlist, plus pinned SSH.
  Prefer Android 11+ Wireless debugging; already enabled legacy 5555 is allowed
  only on the approved local LAN. Never expose that port on the Internet.
- WAN: CE-04 verified Tailscale peer plus a separate Master-side
  `PHONE_STREAM_OVERLAY_DEVICE_IDS` allowlist, Android 11+ Wireless debugging
  TLS, local owner pairing, and owner-scoped private tailnet policy. Never use
  legacy ADB 5555 over WAN or Cloudflare. Android Wireless debugging may turn
  off when Wi-Fi changes, or OEMs may restrict the TLS listener; unavailable is
  the correct result in these cases. ADB reachability is not Agent presence.

With the phone in hand, use Android's Developer options > Wireless debugging
and the official Android pairing dialog. Pair the Master during trusted LAN
setup using `adb pair <phone-LAN-IP>:<pairing-port>` locally (enter the code
interactively; do not store it or send it to Web). Pairing port is not the
stream connection port. Enable Wireless debugging only on trusted networks.
The Master reads the current TLS connection port via the existing pinned
key-only SSH connection, then verifies ADB and the confirmed USB identity.
For WAN, verify this TLS listener is reachable through only the authorized
native tailnet peer; grant only required access from the approved Master.
If the OS disallows the port observation or the listener, do not bypass it,
enable legacy TCP/IP, expose a public port or change Android security settings.
Recheck in Web after local setup; no button executes arbitrary shell commands.

Reference: https://developer.android.com/tools/adb#wireless-android11-command-line
and AOSP AdbDebuggingManager (service.adb.tls.port).

Readiness is a recent real ADB check, not a permanent installation or proof of
video. The Master refreshes eligible network targets; stale routes and changed
identities lose readiness. Close the old session and reopen after a route/port
change; the current session never migrates to a different endpoint. If cleanup
is unconfirmed, resolve it before acquiring another capture. Revoke the ADB
pairing in Android settings and remove the Master opt-in when no longer needed.
Keep USB recovery for all connectivity changes. Deploy Automation and Stream
API/Producer together (the internal target response now contains physical ID).
Real USB/LAN/WAN acceptance is separate from fixture tests.
