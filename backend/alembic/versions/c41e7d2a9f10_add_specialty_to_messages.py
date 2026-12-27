"""add specialty to messages

Revision ID: c41e7d2a9f10
Revises: 7c7cf0d87199
Create Date: 2026-12-26 12:30:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "c41e7d2a9f10"
down_revision: Union[str, Sequence[str], None] = "7c7cf0d87199"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Record which AI doctor's specialty answered each agent message."""
    op.add_column(
        "messages",
        sa.Column("specialty", sa.String(length=50), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("messages", "specialty")
