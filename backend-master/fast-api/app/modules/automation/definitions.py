from app.core.catalog_registry.definitions import (
    FeatureDefinition,
    PermissionDefinition,
    ProductDefinition,
)

AUTOMATION_PRODUCT = ProductDefinition(
    code="automation",
    name="Automation",
)

AUTO_WORKFLOW_FEATURE = FeatureDefinition(
    code="auto.workflow",
    name="Workflow",
    description="Manage automation workflows",
    product=AUTOMATION_PRODUCT,
)

AUTO_WORKFLOW_LIST = PermissionDefinition(
    code="auto.workflow.list",
    name="View workflows",
    description="View automation workflows",
    feature=AUTO_WORKFLOW_FEATURE,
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
