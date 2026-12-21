import unittest

from app.integrations.adb.health import _parse_storage


class StorageTests(unittest.TestCase):
    def test_system_partition_is_not_device_capacity(self):
        sample = _parse_storage(
            "Data-Free: 42707528K / 51335768K total\nSystem Size: 11432173568"
        )
        self.assertGreater(sample.used_bytes, 0)
        self.assertGreaterEqual(sample.physical_total_bytes, sample.usable_total_bytes)
