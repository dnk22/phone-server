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
