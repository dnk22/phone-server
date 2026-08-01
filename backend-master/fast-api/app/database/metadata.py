from __future__ import annotations

from sqlmodel import SQLModel


def import_all_models() -> None:
    """Import module models here in later steps so Alembic sees metadata."""
    # Step 1 intentionally defines no table models.


import_all_models()

target_metadata = SQLModel.metadata
