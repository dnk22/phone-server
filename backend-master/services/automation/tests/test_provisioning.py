import unittest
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
