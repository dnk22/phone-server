from app.core.catalog_registry.definitions import (
    FeatureDefinition,
    PermissionDefinition,
    ProductDefinition,
)

MULTIMEDIA_PRODUCT = ProductDefinition(
    code="multimedia",
    name="Multimedia",
)

MEDIA_WORKFLOW_FEATURE = FeatureDefinition(
    code="media.workflow",
    name="Workflow",
    description="Manage multimedia workflows",
    product=MULTIMEDIA_PRODUCT,
)

MEDIA_WORKFLOW_LIST = PermissionDefinition(
    code="media.workflow.list",
    name="View workflows",
    description="View multimedia workflows",
    feature=MEDIA_WORKFLOW_FEATURE,
)
