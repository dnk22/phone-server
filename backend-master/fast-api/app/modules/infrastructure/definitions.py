from app.core.catalog_registry.definitions import (
    FeatureDefinition,
    PermissionDefinition,
    ProductDefinition,
)

PRODUCT = ProductDefinition("infrastructure", "Infrastructure")
NODES = FeatureDefinition("infra.nodes", "Nodes", "Monitor enrolled devices", PRODUCT)
VIEW = PermissionDefinition(
    "infra.nodes.view", "View nodes", "Read inventory and telemetry", NODES
)
CONTROL = PermissionDefinition(
    "infra.nodes.control", "Control SSH", "Restart SSH on a selected node", NODES
)
LOGS = PermissionDefinition(
    "infra.nodes.logs", "View core logs", "Read bounded Agent and SSH logs", NODES
)
DEPLOY = PermissionDefinition(
    "infra.nodes.deploy",
    "Manage Device Agent",
    "Provision and maintain a selected USB node",
    NODES,
)

EXTENSIONS = PermissionDefinition(
    "infra.nodes.extensions", "Manage extensions", "Deploy reviewed node extensions", NODES
)
