"""extend student profile fields

Revision ID: 0a5330c5db2a
Revises: 0c9853f1c38e
Create Date: 2026-12-19 10:14:36.001778
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op



# revision identifiers, used by Alembic.
revision: str = '0a5330c5db2a'
down_revision: str | Sequence[str] | None = '0c9853f1c38e'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    with op.batch_alter_table('student_profiles', schema=None) as batch_op:
        batch_op.add_column(sa.Column('branch', sa.String(length=120), nullable=True))
        batch_op.add_column(sa.Column('marks_percentage', sa.Float(), nullable=True))
        batch_op.add_column(sa.Column('projects', sa.JSON(), nullable=False, server_default=sa.text("'[]'")))
        batch_op.add_column(sa.Column('work_style', sa.JSON(), nullable=False, server_default=sa.text("'[]'")))
        batch_op.create_check_constraint(
            batch_op.f('ck_student_profiles_valid_marks_percentage'),
            'marks_percentage IS NULL OR (marks_percentage >= 0.0 AND marks_percentage <= 100.0)',
        )


def downgrade() -> None:
    """Downgrade schema."""
    with op.batch_alter_table('student_profiles', schema=None) as batch_op:
        batch_op.drop_constraint(
            batch_op.f('ck_student_profiles_valid_marks_percentage'),
            type_='check',
        )
        batch_op.drop_column('work_style')
        batch_op.drop_column('projects')
        batch_op.drop_column('marks_percentage')
        batch_op.drop_column('branch')
