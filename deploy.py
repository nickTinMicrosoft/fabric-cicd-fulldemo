"""Deploy Microsoft Fabric items to a target workspace using fabric-cicd.

Git is the source of truth. This script is run by GitHub Actions on every push
to `main` (and on manual dispatch). It publishes everything under the
`workspace/` folder to the target (Production) workspace, and unpublishes any
items that no longer exist in Git so that a `git revert` performs a true
rollback rather than just an overwrite.

Required environment variables (provided by the GitHub Action):
    AZURE_TENANT_ID       - Entra tenant ID of the service principal
    AZURE_CLIENT_ID       - Service principal (app) client ID
    AZURE_CLIENT_SECRET   - Service principal client secret
    PROD_WORKSPACE_ID     - Target Fabric workspace GUID to deploy into
"""

from __future__ import annotations

import os
import sys

from azure.identity import ClientSecretCredential
from fabric_cicd import (
    FabricWorkspace,
    publish_all_items,
    unpublish_all_orphan_items,
)

# Folder (relative to repo root) that Fabric Git integration serializes items
# into. This MUST match the "Git folder" configured on the Dev workspace.
REPOSITORY_DIRECTORY = "workspace"

# Item types the deployment is allowed to manage. Notebook is the demo item;
# the others are included up front so artifacts you add later (pipelines,
# lakehouses, environments) deploy and roll back with no code change.
ITEM_TYPE_IN_SCOPE = [
    "Notebook",
    "DataPipeline",
    "Lakehouse",
    "Environment",
    "SemanticModel",
    "Report",
]


def _require_env(name: str) -> str:
    value = os.environ.get(name)
    if not value:
        print(f"ERROR: required environment variable '{name}' is not set.")
        sys.exit(1)
    return value


def main() -> None:
    tenant_id = _require_env("AZURE_TENANT_ID")
    client_id = _require_env("AZURE_CLIENT_ID")
    client_secret = _require_env("AZURE_CLIENT_SECRET")
    workspace_id = _require_env("PROD_WORKSPACE_ID")

    credential = ClientSecretCredential(
        tenant_id=tenant_id,
        client_id=client_id,
        client_secret=client_secret,
    )

    workspace = FabricWorkspace(
        workspace_id=workspace_id,
        repository_directory=REPOSITORY_DIRECTORY,
        item_type_in_scope=ITEM_TYPE_IN_SCOPE,
        token_credential=credential,
        environment="Prod",
    )

    print(f"Publishing items from '{REPOSITORY_DIRECTORY}' to workspace {workspace_id}...")
    publish_all_items(workspace)

    print("Removing orphaned items no longer present in Git (true rollback)...")
    unpublish_all_orphan_items(workspace)

    print("Deployment complete.")


if __name__ == "__main__":
    main()
