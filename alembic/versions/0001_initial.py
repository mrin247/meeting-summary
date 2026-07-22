"""initial schema: meetings and dialogs

Revision ID: 0001
Revises:
Create Date: 2026-07-22

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "meetings",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("meeting_identifier", sa.String(), nullable=False),
        sa.Column("title", sa.String(), nullable=True),
        sa.Column("metadata", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_meetings_meeting_identifier", "meetings", ["meeting_identifier"], unique=True)

    op.create_table(
        "dialogs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("dialog_identifier", sa.String(), nullable=False),
        sa.Column(
            "meeting_id",
            sa.Integer(),
            sa.ForeignKey("meetings.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("speaker", sa.String(), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("turn_number", sa.Integer(), nullable=False),
        sa.Column("start_time", sa.Float(), nullable=True),
        sa.Column("end_time", sa.Float(), nullable=True),
        sa.UniqueConstraint("meeting_id", "turn_number", name="uq_dialog_meeting_turn"),
    )
    op.create_index("ix_dialogs_dialog_identifier", "dialogs", ["dialog_identifier"], unique=True)
    op.create_index("ix_dialogs_meeting_id", "dialogs", ["meeting_id"])


def downgrade() -> None:
    op.drop_index("ix_dialogs_meeting_id", table_name="dialogs")
    op.drop_index("ix_dialogs_dialog_identifier", table_name="dialogs")
    op.drop_table("dialogs")
    op.drop_index("ix_meetings_meeting_identifier", table_name="meetings")
    op.drop_table("meetings")
