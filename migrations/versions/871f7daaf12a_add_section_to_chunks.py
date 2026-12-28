"""add section to chunks

Revision ID: 871f7daaf12a
Revises: 194eaa4152e1
Create Date: 2026-12-28 12:55:43.850718

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "871f7daaf12a"
down_revision: str | Sequence[str] | None = "194eaa4152e1"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    # Nullable: chunks from before this have no section until the file is uploaded again
    op.add_column("chunks", sa.Column("section", sa.String(), nullable=True))


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column("chunks", "section")
