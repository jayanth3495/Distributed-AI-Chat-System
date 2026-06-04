"""Add memory summary support to chat sessions

Revision ID: 0002_add_chat_session_summary
Revises: 0001_create_chat_schema
Create Date: 2026-06-02 00:00:00.000000
"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = "0002_add_chat_session_summary"
down_revision = "0001_create_chat_schema"
branch_labels = None
depend_on = None


def upgrade():
    op.add_column(
        "chat_sessions",
        sa.Column("summary", sa.Text(), nullable=True),
    )


def downgrade():
    op.drop_column("chat_sessions", "summary")
