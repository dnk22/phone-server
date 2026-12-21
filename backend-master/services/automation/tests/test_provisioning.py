import shlex
import subprocess
import unittest
from contextlib import nullcontext
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from app.integrations.provisioning.service import Phase
from app.integrations.provisioning.target import Gate, Target


class Provisioning(unittest.TestCase):
    def test_wrong_target_or_detached(self):
        for serial, physical in [
            ("24d08b85", "24d08b85"),
            ("abcd", "efgh"),
            ("127.0.0.1:5555", ""),
        ]:
            with self.assertRaises(Gate):
                Target(serial, physical, "device-" + "a" * 20)
        with (
            patch(
                "app.integrations.provisioning.target.run",
                return_value="abcd unauthorized usb:1",
            ),
            self.assertRaises(Gate),
        ):
            Target("abcd", "abcd", "device-" + "a" * 20)

    def test_no_shell_or_url(self):
        with self.assertRaises(ValueError):
            Phase(
                device_id="device-" + "b" * 20,
                operation="install",
                phase="runtime",
                script="oops",
            )

    def test_data_filesystem(self):
        target = object.__new__(Target)
        with patch.object(
            target,
            "cmd",
            side_effect=[
                "29",
                "arm64-v8a",
                "/dev/block/dm-2 51335768 8480784 42707528 17% /data",
                "level: 42",
            ],
        ):
            target.preflight()

    def test_pin_accepts_ssh_keyscan_banner_and_verifies_fingerprint(self):
        key = "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
        fingerprint = "SHA256:" + "A" * 43
        record = f"[127.0.0.1]:12345 {key}"
        banner = "# 127.0.0.1:12345 SSH-2.0-OpenSSH_10.6"
        target = object.__new__(Target)
        target.device_id = "device-" + "a" * 20
        with TemporaryDirectory() as directory:
            target.known = Path(directory) / "known"
            with (
                patch.object(target, "forward", return_value=nullcontext("12345")),
                patch(
                    "app.integrations.provisioning.target.run",
                    side_effect=[f"{banner}\n{record}", f"256 {fingerprint} key (ED25519)"],
                ),
            ):
                target.pin(fingerprint)
            self.assertEqual(target.known.read_text(), f"{target.device_id} {key}\n")

            for invalid in (
                banner, f"{record}\n{record}", record.replace("12345", "12346")
            ):
                with (
                    patch.object(target, "forward", return_value=nullcontext("12345")),
                    patch("app.integrations.provisioning.target.run", return_value=invalid),
                    self.assertRaisesRegex(Gate, "Invalid SSH host key"),
                ):
                    target.pin(fingerprint)

    def test_ssh_quotes_known_hosts_path_with_spaces(self):
        target = object.__new__(Target)
        target.device_id = "device-" + "a" * 20
        with TemporaryDirectory(prefix="Phone Server ") as directory:
            target.known = Path(directory) / "known"
            target.known.touch()
            with (
                patch.object(target, "forward", return_value=nullcontext("12345")),
                patch("app.integrations.provisioning.target.run") as run,
            ):
                target.ssh(18023, "id -u")
            self.assertIn(f'-oUserKnownHostsFile="{target.known}"', run.call_args.args)
            self.assertIn("-oStrictHostKeyChecking=yes", run.call_args.args)

    def test_verify_accepts_new_openssh_capitalization(self):
        from app.integrations.provisioning.native import VERIFY

        check = next(
            line for line in VERIFY.splitlines() if "authenticationmethods" in line
        )
        grep = check.split(" | ", 1)[1]
        for value, expected in (
            ("AuthenticationMethods publickey", 0),
            ("authenticationmethods publickey", 0),
            ("AuthenticationMethods publickey,password", 1),
            ("AuthenticationMethods any", 1),
        ):
            result = subprocess.run(shlex.split(grep), input=value + "\n", text=True)
            self.assertEqual(result.returncode, expected)


class Lifecycle(unittest.TestCase):
    def test_rollback_rejects_arbitrary_paths(self):
        from app.integrations.provisioning.lifecycle import rollback_check

        for value in ["", "../agent", "0000;echo bad", "a" * 17]:
            with self.assertRaises(Gate):
                rollback_check(value)

    def test_repair_healthy_does_not_write(self):
        from unittest.mock import Mock

        from app.integrations.provisioning.lifecycle import current_id, maintain

        target = Mock(device_id="device-" + "b" * 20)
        target.ssh.return_value = current_id()
        result = maintain(
            target,
            Phase(device_id=target.device_id, operation="repair", phase="inspect"),
        )
        self.assertTrue(result["skipped"])
        for call in target.ssh.call_args_list:
            self.assertEqual(len(call.args), 2)
            self.assertNotIn("install.sh", call.args[1])


class ResumableProfile(unittest.TestCase):
    def test_resumable_accepts_managed_partial_rejects_foreign(self):
        from app.integrations.provisioning.native import RESUMABLE

        self.assertIn('exit 2', RESUMABLE)
        self.assertIn('install.manifest', RESUMABLE)
        self.assertNotIn('test ! -e "$HOME/server"', RESUMABLE)

    def test_repair_via_bootstrap_when_managed_ssh_down(self):
        from unittest.mock import Mock

        from app.integrations.provisioning import service
        from app.integrations.provisioning.lifecycle import repair_via_bootstrap
        from app.integrations.provisioning.service import Phase

        target = Mock(device_id='device-' + '7' * 20)
        target.ssh.side_effect = [None, None]
        phase = Phase(
            device_id='device-' + '7' * 20,
            operation='repair',
            phase='apply',
            binding='x',
            release=service.release(),
        )
        with patch('app.integrations.provisioning.lifecycle.bundle', return_value=b''):
            result = repair_via_bootstrap(target, phase)
        self.assertTrue(result['message'].startswith('Repaired'))
        self.assertEqual(target.ssh.call_args.args[0], 18023)
        self.assertIn('install.sh', target.ssh.call_args.args[1])

    def test_repair_via_bootstrap_reports_gate_when_both_down(self):
        from unittest.mock import Mock

        import subprocess

        from app.integrations.provisioning.lifecycle import repair_via_bootstrap
        from app.integrations.provisioning.service import Phase
        from app.integrations.provisioning.target import Gate

        target = Mock(device_id='device-' + '7' * 20)
        target.ssh.side_effect = subprocess.CalledProcessError(1, 'ssh')
        phase = Phase(
            device_id='device-' + '7' * 20,
            operation='repair',
            phase='apply',
            binding='x',
            release='r',
        )
        with self.assertRaises(Gate):
            repair_via_bootstrap(target, phase)


class Reconnect(unittest.TestCase):
    def test_changed_binding_stops_before_maintenance(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory

        from app.integrations.provisioning import service

        body = Phase(
            device_id="device-" + "9" * 20,
            operation="install",
            phase="runtime",
            binding="original",
            release=service.release(),
        )
        with (
            TemporaryDirectory() as folder,
            patch.object(service, "CACHE", Path(folder)),
            patch.object(service, "Target") as target,
            self.assertRaises(Gate),
        ):
            target.return_value.binding = "different"
            service.perform("other", "other", body)
        target.return_value.runtime.assert_not_called()


class Invitations(unittest.TestCase):
    def test_refresh_never_places_secret_in_command(self):
        from unittest.mock import Mock

        from app.integrations.provisioning.native import refresh_invitation

        target = Mock()
        token = "T" * 43
        phase = Phase(
            device_id="device-" + "8" * 20,
            operation="install",
            phase="refresh",
            ticket=token,
        )
        refresh_invitation(target, phase)
        port, command, payload = target.ssh.call_args.args
        self.assertEqual(port, 18022)
        self.assertIn('"credential" in state', command)
        self.assertNotIn(token, command)
        self.assertNotIn(token, repr(phase))
        self.assertEqual(payload, token.encode())
