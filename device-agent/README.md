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
