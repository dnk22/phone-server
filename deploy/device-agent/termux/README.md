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

## DA-12 optional root telemetry on an existing node

Update Core and Automation to the DA-12 release first; older strict Master
schemas reject the expanded Agent payload. No database migration or new
Termux dependency is needed. Existing non-root nodes may leave root telemetry
disabled. On a new installation the installer persists
`AGENT_ROOT_TELEMETRY` (default false); updates preserve the existing
private configuration.

On an existing rooted node, use a trusted local Termux session (or verified
SSH recovery) and check the optional grant with the fixed read-only probes:

```sh
su -c '/system/bin/id -u'
su -c '/system/bin/cat /proc/stat' | head -1
su -c '/system/bin/dumpsys battery'
```

Confirm the grant locally if prompted. Do not grant unrestricted access to
untrusted apps or disable SELinux. Back up the private env file locally,
edit it (do not overwrite other settings), and add or replace:

```sh
export AGENT_ROOT_TELEMETRY=true
```

Stage the DA-12 checkout and wheel as above and run the existing
`bash deploy/device-agent/termux/update.sh` from the staging root. If the
release has already been updated, restart only the Agent:

```sh
sv -w 10 restart device-agent
sv status device-agent sshd
```

Check the node is online and wait for two CPU samples. Use the existing
Infrastructure Health tab / authenticated node API and compare native RAM and
root battery output. The initial CPU sample has no percentage. If RAM remains
unavailable, inspect the actual Agent snapshot and API values for
`memory.used_bytes`, `usable_total_bytes`, and `available_bytes`; check
the bounded Agent logs for the RAM diagnostic without sharing credentials.
Use a private SSH connection; never paste the full agent.env or identity file
into a report.

To disable root fallback, set the same local option to false and restart only
device-agent. To roll back code, use the existing rollback script; if reverting
Master too, roll back the Agent first. No reenrollment or SSH restart is
required for this checkpoint. Preserve the previous release, identity, SSH
keys, optional applications and Magisk/SELinux settings.

### CMS assisted setup and recovery (DA-14–15)
1. Back up development with `make db-backup DB_ARCHIVE=/private/path/before.dump`.
   Verify on isolated phone_server_test first. Run `make backend-migrate`
   against the selected development database. Start the existing Core,
   Automation, gateway, producer, UI and TLS ingress as documented above.
2. Set Automation's PHONE_MASTER_URL to the actual certificate-matching
   https://<Master-LAN-IP>:8443 origin. Place public master.crt in the v2
   sibling of the private provision directory. Default directory is
   `$HOME/Library/Application Support/PhoneServer/provision`. Override with
   PHONE_PROVISION_DIR in the process environment. Set mode 700. Supply an
   approved Ed25519 key through PHONE_OPERATOR_KEY (default ~/.ssh/id_ed25519)
   and APKSIGNER if Android build tools 36.0.0 are elsewhere.
3. Cache com.termux_1002.apk, com.termux.boot_1000.apk and
   com.termux.widget_1001.apk from https://f-droid.org/repo/ plus
   websockets-16.0-py3-none-any.whl. Check official index-v1 metadata,
   hashes and the common signing certificate against provisioning/artifacts.py.
   Run `python3 deploy/device-agent/termux/manifest.py` from the repo root
   only when reviewing an intentional release change. Inspect sources.json
   against the reviewed changes before committing it. Keep private files,
   APKs and wheels out of Git.
4. Select the authorized USB phone in Infrastructure → Nodes → Deploy →
   Start installation. Check target ID, battery, free space and USB trust.
   Complete Android prompts on the phone. If USB installation is declined,
   only use the exact verified APKs via a locally permitted installer.
   Open Termux and both add-ons once.

   **Play Protect on unrooted Android (operator troubleshooting).**
   If Termux:Boot installation opens Google Play Protect, first allow the
   normal scan to finish and review the exact warning. The CMS job waits
   while installation is declined. On a personally owned, unmanaged test
   phone, the owner can review the Play Protect setting in Google Play Store
   → profile picture → Play Protect → Settings → Scan apps with Play Protect.
   On the Mi 8 Lite Android 10 test device, the owner chose to temporarily
   switch off scanning manually and installed the verified F-Droid Boot APK.
   This reduces malware protection. It is optional and must be the owner's
   explicit local decision. Re-enable scanning immediately after installation.
   Never use this procedure for a managed-device policy denial or an
   identified harmful app, and never automate changes to Play Protect.
   No root is needed. Before resuming, verify the installed APK hash against
   the pinned manifest; on mismatch, stop and review locally. Reopen the
   existing deployment and select Continue once the package is installed.
   Reopen View deployment and use Continue. Check the copied setup script's
   hash with the displayed command before execution in native Termux.
   Keep existing SSH/config files and stop on conflicts. Compare the host
   fingerprint on the phone with the next gate before confirming. Never
   accept a changed host pin without independent review.
   On MIUI (Mi 8 Lite Android 10), open Settings → Apps → permissions →
   Autostart (Vietnamese: Tự khởi chạy), or open the same page from the
   Security app. Enable Termux and Termux:Boot; enable Termux:Widget for
   recovery shortcuts if the owner wants them. Confirm these locally.
   For a dedicated background device, also review Termux's per-app Battery
   saver (Tiết kiệm pin) setting and choose No restrictions (Không hạn chế)
   with the owner's approval. This allows background work and can increase
   battery use. On the Mi 8 Lite, SSH and WSS briefly timed out after MIUI
   marked the app idle even though both runit services were still running.
   After reboot and first unlock, verify fresh Agent telemetry and pinned
   SSH. If either service is absent, open Termux and use the installed
   `server-start` helper, then review boot restrictions. Do not change
   global Android policy or enable root.
   If the fresh-profile bootstrap reports an existing installation, inspect
   the managed markers and SSH files without reading credentials. In the
   Mi 8 Lite recovery, the only conflicting file was an empty regular
   `~/.ssh/authorized_keys` from the previous stock OpenSSH setup, with no
   managed state or running SSH service. Preserve that file under an unused
   private backup name before retrying the verified bootstrap. A nonempty
   key file or an existing managed/foreign service needs separate review.
5. Wait for verified membership and check SSH on port 18022 with the pinned
   key. For example, use `ssh -o BatchMode=yes -o StrictHostKeyChecking=yes
   -o HostKeyAlias=<canonical-id> -o 'UserKnownHostsFile="<cache>/<canonical-id>.host"'
   -i <operator-key> -p 18022 <phone-ip> uptime`. Check Agent connectivity
   again after unplugging. A waiting network gate needs reachable TLS and
   Wi-Fi. Continue rechecks the session and may refresh an expired, pending
   invitation only if Core has no enrollment and the local identity is unclaimed.
6. Manage Agent exposes Update, Repair and Rollback over the same verified
   USB target. Repair requires a matching release. Rollback checks the saved
   previous path, completion marker, source digest with retained requirements
   and local TLS import before switching. Legacy releases lacking requirements
   need manual review. Uninstall needs explicit owner authorization, system
   admin, typed target and verified SSH recovery. It quarantines the Agent
   and revokes its credential while preserving SSH, Termux and user files.
   Never use the protected K20 for acceptance.
7. Closing the dialog leaves the job active. Cancel stops at a checkpoint
   without undoing changes. After a worker interruption inspect the phone,
   reopen after the ten-minute expiry and verify before continuing. If
   private setup was interrupted midway, preserve the files and inspect
   them manually. Do not wipe an installation or delete a host pin to retry.

### CE-02 optional discovery artifacts

Existing baseline installation still requires only the reviewed websockets wheel.
For DNS-SD opt-in, prepare **both** universal wheels in the existing
`PHONE_PROVISION_DIR` artifact cache or the root of a manual installer bundle:
- `zeroconf-0.154.1-py3-none-any.whl` (LGPL-2.1-or-later), from reviewed upstream
  source archive `zeroconf-0.154.1.tar.gz` (SHA-256
  `2fca3578ef75cbb4d623b35679849b7dfbb2ed956910153039354d297e1910b9`).
- `ifaddr-0.2.0-py3-none-any.whl` (MIT), exact hash in the lock.

The upstream distribution uses optional Cython; do **not** build native code on
Android or install an old unmaintained pure wheel. Download the source/archive
and ifaddr wheel from the official PyPI release with operator review. In an
isolated Master-side preparation venv with Python 3.12+ and reviewed
`poetry-core==2.2.1`/pip, run from repository root:
```sh
python deploy/device-agent/termux/prepare-discovery.py /path/zeroconf-0.154.1.tar.gz /path/wheel-cache
```
The script verifies the source, disables only the optional native build hook,
preserves Python sources/license, fixes build timestamp and rejects any output
other than the reviewed lock hash. Verify the ifaddr hash too. The installer
and Automation bundle enforce the hash lock; no runtime fetching. If artifacts
are absent, default Agent still installs; enabled discovery reports unavailable
and uses configured routes. For an existing configured Agent, opt in using
private agent.env and rerun its approved update/installer with those wheels;
no reset of identity or SSH. For Master ingress/Automation environments:
```sh
python -m pip install --no-index --find-links=/path/wheel-cache --require-hashes -r device-agent/requirements-discovery.txt
```
Use each service's own venv. Desktop hash/install checks are not proof of
Termux multicast availability.
