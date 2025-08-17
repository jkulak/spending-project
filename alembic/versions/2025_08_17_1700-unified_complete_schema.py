"""Complete unified database schema

Revision ID: unified_schema_2025
Revises: 
Create Date: 2025-08-17 17:00:00.000000

This migration creates the complete database schema in a single file including:
- Categories table
- Spendings table with all fields and constraints
- Tags table  
- Spending-Tags many-to-many relationship
- Full-text search support with triggers and functions
- All indexes and constraints

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = 'unified_schema_2025'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create complete database schema."""
    
    # ========================================
    # 1. CREATE CATEGORIES TABLE
    # ========================================
    op.create_table('categories',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('color', sa.String(length=7), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_categories_id'), 'categories', ['id'], unique=False)
    op.create_index(op.f('ix_categories_name'), 'categories', ['name'], unique=True)

    # ========================================
    # 2. CREATE TAGS TABLE
    # ========================================
    op.create_table('tags',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('name', sa.String(length=50), nullable=False),
        sa.Column('color', sa.String(length=7), nullable=True),
        sa.Column('description', sa.Text(), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_tags_id'), 'tags', ['id'], unique=False)
    op.create_index(op.f('ix_tags_name'), 'tags', ['name'], unique=True)

    # ========================================
    # 3. CREATE SPENDINGS TABLE
    # ========================================
    op.create_table('spendings',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('amount', sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column('category', sa.String(length=100), nullable=True),
        sa.Column('datetime', sa.DateTime(), nullable=False),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('currency', sa.String(length=3), nullable=False, server_default='USD'),
        sa.Column('account', sa.String(length=100), nullable=True),
        sa.Column('payee', sa.String(length=200), nullable=True),
        sa.Column('is_income', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('cleared', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('search_vector', postgresql.TSVECTOR(), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )
    
    # Create indexes for spendings table
    op.create_index(op.f('ix_spendings_id'), 'spendings', ['id'], unique=False)
    op.create_index(op.f('ix_spendings_category'), 'spendings', ['category'], unique=False)
    op.create_index(op.f('ix_spendings_datetime'), 'spendings', ['datetime'], unique=False)
    op.create_index(op.f('ix_spendings_currency'), 'spendings', ['currency'], unique=False)
    op.create_index(op.f('ix_spendings_account'), 'spendings', ['account'], unique=False)
    op.create_index(op.f('ix_spendings_payee'), 'spendings', ['payee'], unique=False)
    op.create_index(op.f('ix_spendings_is_income'), 'spendings', ['is_income'], unique=False)
    
    # Create GIN index for full-text search
    op.create_index('ix_spendings_search_vector', 'spendings', ['search_vector'], 
                    postgresql_using='gin')
    
    # Create unique constraint to prevent duplicates
    op.create_unique_constraint('uix_spending_duplicate_check', 'spendings', 
                               ['amount', 'datetime', 'account', 'payee'])

    # ========================================
    # 4. CREATE SPENDING-TAGS ASSOCIATION TABLE
    # ========================================
    op.create_table('spending_tags',
        sa.Column('spending_id', sa.Integer(), nullable=False),
        sa.Column('tag_id', sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(['spending_id'], ['spendings.id'], ),
        sa.ForeignKeyConstraint(['tag_id'], ['tags.id'], ),
        sa.PrimaryKeyConstraint('spending_id', 'tag_id')
    )

    # ========================================
    # 5. CREATE FULL-TEXT SEARCH FUNCTIONS
    # ========================================
    
    # Function to update search vector for spendings
    op.execute("""
        CREATE OR REPLACE FUNCTION update_spending_search_vector()
        RETURNS TRIGGER AS $$
        DECLARE
            tag_names TEXT := '';
            tag_descriptions TEXT := '';
        BEGIN
            -- Get all tag names and descriptions for this spending
            SELECT COALESCE(string_agg(t.name, ' '), ''),
                   COALESCE(string_agg(t.description, ' '), '')
            INTO tag_names, tag_descriptions
            FROM tags t
            JOIN spending_tags st ON t.id = st.tag_id
            WHERE st.spending_id = NEW.id;
            
            -- Update search vector with all searchable fields including tags
            NEW.search_vector := to_tsvector('english',
                COALESCE(NEW.notes, '') || ' ' ||
                COALESCE(NEW.category, '') || ' ' ||
                COALESCE(NEW.payee, '') || ' ' ||
                COALESCE(NEW.account, '') || ' ' ||
                COALESCE(NEW.currency, '') || ' ' ||
                COALESCE(NEW.amount::text, '') || ' ' ||
                COALESCE(to_char(NEW.datetime, 'YYYY-MM-DD'), '') || ' ' ||
                tag_names || ' ' ||
                tag_descriptions
            );
            
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql;
    """)
    
    # Function to update search vector when tags change
    op.execute("""
        CREATE OR REPLACE FUNCTION update_spending_search_vector_on_tag_change()
        RETURNS TRIGGER AS $$
        BEGIN
            -- Update search vector for the affected spending
            UPDATE spendings 
            SET search_vector = to_tsvector('english',
                COALESCE(notes, '') || ' ' ||
                COALESCE(category, '') || ' ' ||
                COALESCE(payee, '') || ' ' ||
                COALESCE(account, '') || ' ' ||
                COALESCE(currency, '') || ' ' ||
                COALESCE(amount::text, '') || ' ' ||
                COALESCE(to_char(datetime, 'YYYY-MM-DD'), '') || ' ' ||
                COALESCE((
                    SELECT string_agg(t.name, ' ')
                    FROM tags t
                    JOIN spending_tags st ON t.id = st.tag_id
                    WHERE st.spending_id = COALESCE(NEW.spending_id, OLD.spending_id)
                ), '') || ' ' ||
                COALESCE((
                    SELECT string_agg(t.description, ' ')
                    FROM tags t
                    JOIN spending_tags st ON t.id = st.tag_id
                    WHERE st.spending_id = COALESCE(NEW.spending_id, OLD.spending_id)
                ), '')
            )
            WHERE id = COALESCE(NEW.spending_id, OLD.spending_id);
            
            RETURN COALESCE(NEW, OLD);
        END;
        $$ LANGUAGE plpgsql;
    """)
    
    # Function to update search vector when tags themselves are updated
    op.execute("""
        CREATE OR REPLACE FUNCTION update_spending_search_vector_on_tag_update()
        RETURNS TRIGGER AS $$
        BEGIN
            -- Update search vector for all spendings that use this tag
            UPDATE spendings 
            SET search_vector = to_tsvector('english',
                COALESCE(notes, '') || ' ' ||
                COALESCE(category, '') || ' ' ||
                COALESCE(payee, '') || ' ' ||
                COALESCE(account, '') || ' ' ||
                COALESCE(currency, '') || ' ' ||
                COALESCE(amount::text, '') || ' ' ||
                COALESCE(to_char(datetime, 'YYYY-MM-DD'), '') || ' ' ||
                COALESCE((
                    SELECT string_agg(t.name, ' ')
                    FROM tags t
                    JOIN spending_tags st ON t.id = st.tag_id
                    WHERE st.spending_id = spendings.id
                ), '') || ' ' ||
                COALESCE((
                    SELECT string_agg(t.description, ' ')
                    FROM tags t
                    JOIN spending_tags st ON t.id = st.tag_id
                    WHERE st.spending_id = spendings.id
                ), '')
            )
            WHERE id IN (
                SELECT st.spending_id
                FROM spending_tags st
                WHERE st.tag_id = NEW.id
            );
            
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql;
    """)

    # ========================================
    # 6. CREATE TRIGGERS
    # ========================================
    
    # Trigger to automatically update search vector on spendings changes
    op.execute("""
        CREATE TRIGGER update_spending_search_vector_trigger
        BEFORE INSERT OR UPDATE ON spendings
        FOR EACH ROW EXECUTE FUNCTION update_spending_search_vector();
    """)
    
    # Trigger for when tags are added/removed from spendings
    op.execute("""
        CREATE TRIGGER update_spending_search_vector_on_tag_change_trigger
        AFTER INSERT OR UPDATE OR DELETE ON spending_tags
        FOR EACH ROW EXECUTE FUNCTION update_spending_search_vector_on_tag_change();
    """)
    
    # Trigger for when tags themselves are updated
    op.execute("""
        CREATE TRIGGER update_spending_search_vector_on_tag_update_trigger
        AFTER UPDATE ON tags
        FOR EACH ROW EXECUTE FUNCTION update_spending_search_vector_on_tag_update();
    """)


def downgrade() -> None:
    """Drop complete database schema."""
    
    # Drop triggers
    op.execute("DROP TRIGGER IF EXISTS update_spending_search_vector_trigger ON spendings;")
    op.execute("DROP TRIGGER IF EXISTS update_spending_search_vector_on_tag_change_trigger ON spending_tags;")
    op.execute("DROP TRIGGER IF EXISTS update_spending_search_vector_on_tag_update_trigger ON tags;")
    
    # Drop functions
    op.execute("DROP FUNCTION IF EXISTS update_spending_search_vector();")
    op.execute("DROP FUNCTION IF EXISTS update_spending_search_vector_on_tag_change();")
    op.execute("DROP FUNCTION IF EXISTS update_spending_search_vector_on_tag_update();")
    
    # Drop tables (in reverse order due to foreign key constraints)
    op.drop_table('spending_tags')
    op.drop_table('spendings')
    op.drop_table('tags')
    op.drop_table('categories')