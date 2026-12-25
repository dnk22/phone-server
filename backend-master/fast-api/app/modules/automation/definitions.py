from app.core.catalog_registry.definitions import (
    FeatureDefinition,
    PermissionDefinition,
    ProductDefinition,
)

AUTOMATION_PRODUCT = ProductDefinition(
    code="automation",
    name="Automation",
)

AUTO_DEVICE_FEATURE = FeatureDefinition(
    code="auto.device",
    name="Devices",
    description="Monitor and control connected Android devices",
    product=AUTOMATION_PRODUCT,
)

AUTO_DEVICE_VIEW = PermissionDefinition(
    code="auto.device.view",
    name="View devices",
    description="View devices and live screen streams",
    feature=AUTO_DEVICE_FEATURE,
)

AUTO_DEVICE_CONTROL = PermissionDefinition(
    code="auto.device.control",
    name="Control devices",
    description="Send realtime controls to connected devices",
    feature=AUTO_DEVICE_FEATURE,
)
