"""resize embeddings to 1024

Revision ID: 5c1e0b7d9a24
Revises: 871f7daaf12a
Create Date: 2026-12-28 14:30:00

"""

from collections.abc import Sequence

import pgvector.sqlalchemy
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "5c1e0b7d9a24"
down_revision: str | Sequence[str] | None = "871f7daaf12a"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def resize(dim: int) -> None:
    # Vectors from one model cannot be turned into another's, so the documents are
    # removed and have to be uploaded again (ADR 0011). Their chunks go with them.
    op.execute("DELETE FROM documents")
    op.alter_column("chunks", "embedding", type_=pgvector.sqlalchemy.vector.VECTOR(dim=dim))


def upgrade() -> None:
    """Upgrade schema."""
    resize(1024)


def downgrade() -> None:
    """Downgrade schema."""
    resize(384)
