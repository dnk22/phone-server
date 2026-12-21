#!/data/data/com.termux/files/usr/bin/bash
# Public bootstrap only. Run manually after checking SHA-256 in Termux.
set -euo pipefail
umask 077
[[ "$PREFIX" == /data/data/com.termux/files/usr && $(id -u) != 0 ]]
[[ ! -e ~/server && ! -e ~/.ssh/authorized_keys && ! -e "$PREFIX/var/service/device-agent" ]] || {
  echo "Existing installation requires review"
  exit 1
}
pkg install -y python openssh termux-services termux-api util-linux
ssh-keygen -A
mkdir -p ~/.phone-setup
printf '%s\n' '@OPERATOR@' > ~/.phone-setup/operator
ssh-keygen -lf "$PREFIX/etc/ssh/ssh_host_ed25519_key.pub"
sshd -f /dev/null -p 18023 -h "$PREFIX/etc/ssh/ssh_host_ed25519_key" \
  -o ListenAddress=127.0.0.1 -o AuthenticationMethods=publickey \
  -o PasswordAuthentication=no -o KbdInteractiveAuthentication=no \
  -o DisableForwarding=yes -o PermitTTY=no -o PidFile="$HOME/.phone-setup/pid" \
  -o AuthorizedKeysFile="$HOME/.phone-setup/operator"
echo 'Compare the host fingerprint in Nodes before continuing'
