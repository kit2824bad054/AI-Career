"""extend roadmap fields for llm generation

Revision ID: 9124d7a10c49
Revises: 0a5330c5db2a
Create Date: 2026-12-19 11:15:59.025169
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op



# revision identifiers, used by Alembic.
revision: str = '9124d7a10c49'
down_revision: str | Sequence[str] | None = '0a5330c5db2a'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    with op.batch_alter_table('roadmap_steps', schema=None) as batch_op:
        batch_op.add_column(sa.Column('month_number', sa.Integer(), nullable=False, server_default=sa.text('1')))
        batch_op.add_column(sa.Column('why_it_matters', sa.Text(), nullable=True))
        batch_op.add_column(sa.Column('mini_project', sa.Text(), nullable=True))
        batch_op.create_check_constraint(
            batch_op.f('ck_roadmap_steps_positive_month_number'),
            'month_number >= 1',
        )

    with op.batch_alter_table('roadmaps', schema=None) as batch_op:
        batch_op.add_column(sa.Column('is_ai_generated', sa.Boolean(), nullable=False, server_default=sa.text('1')))
        batch_op.add_column(sa.Column('provider', sa.String(length=40), nullable=True))
        batch_op.add_column(sa.Column('model_name', sa.String(length=100), nullable=True))
        batch_op.add_column(sa.Column('fallback_used', sa.Boolean(), nullable=False, server_default=sa.text('0')))


def downgrade() -> None:
    """Downgrade schema."""
    with op.batch_alter_table('roadmaps', schema=None) as batch_op:
        batch_op.drop_column('fallback_used')
        batch_op.drop_column('model_name')
        batch_op.drop_column('provider')
        batch_op.drop_column('is_ai_generated')

    with op.batch_alter_table('roadmap_steps', schema=None) as batch_op:
        batch_op.drop_constraint(
            batch_op.f('ck_roadmap_steps_positive_month_number'),
            type_='check',
        )
        batch_op.drop_column('mini_project')
        batch_op.drop_column('why_it_matters')
        batch_op.drop_column('month_number')
