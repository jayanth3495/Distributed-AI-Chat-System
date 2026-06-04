"""Add username and is_verified to users table.

Revision ID: 0002_add_username_verified
Revises: 0001_create_chat_schema
Create Date: 2026-06-03 10:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '0002_add_username_verified'
down_revision = '0001_create_chat_schema'
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Add username and is_verified columns to users table."""
    # Add username column with default value for existing rows
    op.add_column('users', sa.Column('username', sa.String(128), nullable=True))
    
    # Create index for username
    op.create_index(op.f('ix_users_username'), 'users', ['username'], unique=True)
    
    # Add is_verified column with default False
    op.add_column('users', sa.Column('is_verified', sa.Boolean(), nullable=False, server_default='false'))


def downgrade() -> None:
    """Remove username and is_verified columns from users table."""
    # Drop is_verified column
    op.drop_column('users', 'is_verified')
    
    # Drop username column and its index
    op.drop_index(op.f('ix_users_username'), table_name='users')
    op.drop_column('users', 'username')
