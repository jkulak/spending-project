"""Change date column to datetime to include time information

Revision ID: 2e42a417b17a
Revises: bc11af8ea0c5
Create Date: 2025-08-13 10:17:23.623128

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '2e42a417b17a'
down_revision: Union[str, Sequence[str], None] = 'bc11af8ea0c5'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # Add new datetime column as nullable first
    op.add_column('spendings', sa.Column('datetime', sa.DateTime(), nullable=True))
    
    # Copy existing date data to datetime column (set time to midnight UTC)
    op.execute("""
        UPDATE spendings 
        SET datetime = date::timestamp AT TIME ZONE 'UTC'
        WHERE date IS NOT NULL
    """)
    
    # Make the datetime column non-nullable now that data is migrated
    op.alter_column('spendings', 'datetime', nullable=False)
    
    # Update indexes
    op.drop_index(op.f('ix_spendings_date'), table_name='spendings')
    op.create_index(op.f('ix_spendings_datetime'), 'spendings', ['datetime'], unique=False)
    
    # Drop the old date column
    op.drop_column('spendings', 'date')


def downgrade() -> None:
    """Downgrade schema."""
    # Add date column back as nullable first
    op.add_column('spendings', sa.Column('date', sa.DATE(), nullable=True))
    
    # Copy datetime data back to date column (extract date part)
    op.execute("""
        UPDATE spendings 
        SET date = datetime::date
        WHERE datetime IS NOT NULL
    """)
    
    # Make the date column non-nullable
    op.alter_column('spendings', 'date', nullable=False)
    
    # Update indexes
    op.drop_index(op.f('ix_spendings_datetime'), table_name='spendings')
    op.create_index(op.f('ix_spendings_date'), 'spendings', ['date'], unique=False)
    
    # Drop the datetime column
    op.drop_column('spendings', 'datetime')