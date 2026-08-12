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

VIDEO_DOWNLOAD_FEATURE = FeatureDefinition(
    code="media.video.download",
    name="Video Download",
    description="Inspect and download online video media",
    product=MULTIMEDIA_PRODUCT,
)

VIDEO_DOWNLOAD_INFO = PermissionDefinition(
    code="media.video.download.info",
    name="Inspect video downloads",
    description="Inspect video metadata and available formats",
    feature=VIDEO_DOWNLOAD_FEATURE,
)

VIDEO_DOWNLOAD_EXECUTE = PermissionDefinition(
    code="media.video.download.execute",
    name="Execute video downloads",
    description="Create, inspect status, and cancel video downloads",
    feature=VIDEO_DOWNLOAD_FEATURE,
)
