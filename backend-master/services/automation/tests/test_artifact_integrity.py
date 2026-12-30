"""FIX2-01: deterministic manifest integrity and real bundle-path tests.

test_full_manifest_matches_repository_bytes would have caught the FIX2-01
regression (rollback.sh modified without regenerating sources.json). The
bundle tests exercise the real artifacts.bundle() logic against a hermetic
fixture tree, including rejection of deliberately modified artifacts.
"""

import hashlib
import io
import json
import tarfile
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app.integrations.provisioning import artifacts


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


class FullManifestIntegrity(unittest.TestCase):
    def test_full_manifest_matches_repository_bytes(self):
        manifest = (artifacts.INSTALLER / "sources.json").read_bytes()
        entries = json.loads(manifest)
        self.assertTrue(entries)
        mismatches = [
            name
            for name, pin in entries.items()
            if sha((artifacts.ROOT / name).read_bytes()) != pin
        ]
        self.assertEqual(mismatches, [], f"manifest pins stale for: {mismatches}")

    def test_release_identity_is_manifest_digest(self):
        manifest = (artifacts.INSTALLER / "sources.json").read_bytes()
        self.assertEqual(artifacts.release(), sha(manifest))


class BundlePath(unittest.TestCase):
    """Hermetic end-to-end exercise of the real bundle() code path."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        root = Path(self._tmp.name) / "repo"
        installer = root / "deploy/device-agent/termux"
        installer.mkdir(parents=True)
        cache = Path(self._tmp.name) / "cache"
        cache.mkdir()
        wheel = b"hermetic-websockets-wheel"
        (cache / artifacts.WHEEL).write_bytes(wheel)
        self.root = root
        self.cache = cache
        self.wheel = wheel
        sources = {
            "deploy/device-agent/termux/rollback.sh": b"#!/bin/sh\nset -eu\n",
            "deploy/device-agent/termux/install.sh": b"#!/bin/sh\nset -eu\n",
            "device-agent/app/main.py": b"print('agent')\n",
            "device-agent/requirements.txt": b"websockets==16.0\n",
        }
        for name, data in sources.items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        self.sources = {name: sha(data) for name, data in sources.items()}
        manifest = json.dumps(self.sources, indent=2) + "\n"
        (installer / "sources.json").write_text(manifest)
        self.manifest = manifest.encode()
        self.stack = patch.multiple(
            artifacts,
            ROOT=root,
            INSTALLER=installer,
            CACHE=cache,
            PIN=sha(wheel),
        )
        self.stack.start()
        self.addCleanup(self._tmp.cleanup)
        self.addCleanup(self.stack.stop)

    def bundle(self):
        return artifacts.bundle(sha(self.manifest))

    def members(self, archive_bytes):
        with tarfile.open(fileobj=io.BytesIO(archive_bytes), mode="r") as archive:
            return {
                member.name: archive.extractfile(member).read()
                for member in archive.getmembers()
            }

    def test_bundle_produces_expected_archive(self):
        contents = self.members(self.bundle())
        self.assertEqual(set(contents), {*self.sources, artifacts.WHEEL})
        for name in self.sources:
            self.assertEqual(contents[name], (self.root / name).read_bytes())
        self.assertEqual(contents[artifacts.WHEEL], self.wheel)

    def test_discovery_wheels_are_optional_and_all_or_nothing(self):
        wheel_names = list(artifacts.DISCOVERY_WHEELS)
        contents = {name: ("fixture-" + name).encode() for name in wheel_names}
        with patch.object(artifacts, "DISCOVERY_WHEELS", {name: sha(data) for name, data in contents.items()}):
            (self.cache / wheel_names[0]).write_bytes(contents[wheel_names[0]])
            with self.assertRaises(ValueError):
                self.bundle()
            (self.cache / wheel_names[1]).write_bytes(contents[wheel_names[1]])
            archive = self.members(self.bundle())
            for name in wheel_names:
                self.assertEqual(archive[name], contents[name])
            (self.cache / wheel_names[0]).write_bytes(b"tampered")
            with self.assertRaises(ValueError):
                self.bundle()

    def test_bundle_rejects_modified_artifact(self):
        (self.root / "deploy/device-agent/termux/rollback.sh").write_bytes(b"tampered")
        with self.assertRaises(ValueError):
            self.bundle()

    def test_bundle_rejects_modified_wheel(self):
        (self.cache / artifacts.WHEEL).write_bytes(b"tampered")
        with self.assertRaises(ValueError):
            self.bundle()

    def test_bundle_rejects_wrong_release_identity(self):
        with self.assertRaises(ValueError):
            artifacts.bundle(sha(b"not the manifest"))

    def test_bundle_rejects_missing_source_file(self):
        (self.root / "device-agent/app/main.py").unlink()
        with self.assertRaises((ValueError, FileNotFoundError)):
            self.bundle()


if __name__ == "__main__":
    unittest.main()