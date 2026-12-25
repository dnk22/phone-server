"""Guard against resurrecting editor-only routes and catalog entries."""

import unittest

from app.core.catalog_registry.collector import collect_catalog_definitions
from app.scripts.openapi_common import get_openapi_schema
from app.scripts.seed_core import CORE_MENUS


class ExternalRuntimeRemovalTest(unittest.TestCase):
    def test_removed_routes_and_retained_services(self):
        paths = get_openapi_schema()["paths"]
        for path in (
            "/api/v1/automation/workflows",
            "/api/v1/multimedia/workflows",
        ):
            self.assertNotIn(path, paths)
        for path in (
            "/api/v1/automation/devices",
            "/api/v1/automation/devices/{device_id}/streams",
            "/api/v1/multimedia/video-downloads/inspect",
        ):
            self.assertIn(path, paths)

    def test_catalog_and_navigation(self):
        from app.main import app

        definitions = collect_catalog_definitions(app)
        products = {item.code for item in definitions.products}
        features = {item.code for item in definitions.features}
        permissions = {item.code for item in definitions.permissions}
        menus = {item.code: item for item in CORE_MENUS}
        self.assertTrue({"automation", "multimedia"} <= products)
        self.assertTrue({"auto.device", "media.video.download"} <= features)
        self.assertTrue({"auto.device.view", "media.video.download.info"} <= permissions)
        for code in ("auto.workflow", "media.workflow"):
            self.assertNotIn(code, features)
            self.assertNotIn(f"{code}.list", permissions)
            self.assertNotIn(code, menus)
        self.assertEqual(menus["auto.device"].path, "/cms/infrastructure/screen-streaming")
        self.assertEqual(menus["multimedia.video.download"].feature_code, "media.video.download")
