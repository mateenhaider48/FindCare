"""add clinical state to conversations

Revision ID: d52f8a1c3b20
Revises: c41e7d2a9f10
Create Date: 2026-12-27 00:30:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "d52f8a1c3b20"
down_revision: Union[str, Sequence[str], None] = "c41e7d2a9f10"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """What the doctors have learnt so far: symptoms, duration, severity."""
    op.add_column(
        "conversations",
        sa.Column("clinical_state", sa.JSON(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("conversations", "clinical_state")
