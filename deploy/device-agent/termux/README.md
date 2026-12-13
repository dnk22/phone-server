# Deploy Device Agent on Termux

## Prepare the Master

Start the project database and run `make backend-migrate`. Set the same
strong random `AGENT_INTERNAL_KEY` in the private Core and Automation env
files. Restart both processes after a change. Start Web, Core and Automation
with `make run`. Keep the internal listeners on loopback. For a separate
Android host, start the Agent-only listener on the intended LAN interface.

```sh
make agent-ingress AGENT_BIND=<master-lan-ip> AGENT_CERT=<certificate> AGENT_KEY=<private-key>
```

Use a trusted certificate with a subject alternative name matching the
configured origin. For a private CA, install its public certificate as
`~/server/config/master.crt` on the phone. Restrict access to the listener
to the intended network using the host or network policy. Keep the private
key on the Master.

Use an authenticated system-admin session to POST to
`/api/v1/infrastructure/invitations`. Use an empty JSON object for an
Agent-only node. To match an existing USB device, use
`{"usb_device_id":"<id-from-automation-devices>"}` while USB is connected.
Save the returned token directly into the device's private enrollment file.
The invitation expires in ten minutes. Keep tokens out of terminal history,
logs and Git.

## Prepare Android

Install compatible Termux, Termux:Boot and Termux:Widget from the same trusted
distribution. Open each app once and allow the app to run as needed after
unlock. Use the launcher widget or shortcut picker to add **Server Status**
and **Restart SSH** after installation. On a pre-provisioned K20, retain a
verified USB recovery path and the existing SSH host key and authorized keys.

In the native Termux shell, install the base packages.

```sh
pkg install python openssh termux-services termux-api util-linux
umask 077
mkdir -p ~/server/config
chmod 700 ~/server/config
```

Stage `device-agent/` and `deploy/device-agent/termux/` in the same
relative layout as the checkout. Use an existing authenticated SSH session
or copy the artifact to shared storage over USB and move it into Termux's
private home. Download the pinned pure Python wheel on the staging host
with the following command from the checkout, then copy it to the staging
root beside `device-agent/`.

```sh
python3 -m pip download --only-binary=:all: --platform any --no-deps \
  --require-hashes -r device-agent/requirements.txt -d <staging-root>
```

Place the operator's **public** Ed25519 key at `~/server/config/operator.pub`
for a clean installation. Use trusted local input or a secure transfer to
write the invitation into `~/server/config/enrollment` with mode 600. Keep
the invitation and credentials in private app storage. The installer checks
plugin presence. If Android hides the packages from Termux, verify imports
from the same trusted source and matching signatures via ADB before setting
`PLUGINS_VERIFIED=yes`. On a clean install with a stock disabled sshd runit
definition, only set `ADOPT_DISABLED_SSH=yes` after confirming it is stopped.

```sh
cd ~/da-v2-stage
MASTER_URL=https://<master-lan-ip>:8443 AGENT_NAME='Node name' SSH_PORT=18022 \
  bash deploy/device-agent/termux/install.sh
~/bin/server-status
```

Verify the Ed25519 host key fingerprint out of band before trusting the
first SSH connection. Confirm the node is online in Web Infrastructure,
then check key-only SSH over Wi-Fi with the USB cable removed.

## Update, recover or remove

Stage the new artifact at the same path and run
`bash deploy/device-agent/termux/update.sh`. An update validates a separate
release before switching `~/server/agent`. Run
`bash deploy/device-agent/termux/rollback.sh` to select the previous completed
release. Identity and SSH keys are outside release directories.
Use `~/bin/server-start`, `~/bin/server-status` and `~/bin/ssh-restart`
locally. runit logs are under `$PREFIX/var/log/sv/{device-agent,sshd}/current`.
The Boot script leaves its last output at `$PREFIX/var/log/sv/bootstrap.log`.

To rotate a credential, revoke via the system-admin node endpoint, then POST
to `/api/v1/infrastructure/nodes/<id>/reissue`. In Termux close the Agent
using `sv down "$PREFIX/var/service/device-agent"`. Back up the private
identity file and remove only its `credential`, `ws_path`, `origin` and
`device_id` fields with a local editor. Preserve the installation ID and proof.
Save the new token to the private enrollment file and use `sv up` on the
same service. This retains the canonical node ID. Record the prior origin
and confirm the replacement is pointed at the intended Master.

On a disposable or recoverable node, revoke the credential and run
`bash deploy/device-agent/termux/uninstall.sh`. It quarantines Agent service
and restores backed-up helpers where available, retaining SSH recovery,
configuration, keys, identity, optional apps and data. Use a local Termux
session or alternate path while verifying recovery. Delete quarantined
releases and credentials only after any desired retention period.

For a full Master code rollback, stop the Agent TLS listener, stop the
device-agent service, revert the V2 commits on a review branch, and restart
the previous app versions. Preserve the additive Agent tables for recovery.
Restore an archive only into an isolated database to verify it first.
