"""create vehicles table

Revision ID: ff1d36e7ef01
Revises: 
Create Date: 2025-09-13 21:00:00.000000
"""

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic
revision = 'ff1d36e7ef01'
down_revision = None
branch_labels = None
depends_on = None

def upgrade():
    # ensure schema exists
    op.execute("CREATE SCHEMA IF NOT EXISTS vehicles")
    
    # create the 'vehicles' table under 'vehicles' schema
    op.create_table(
        'vehicles',
        sa.Column('id', sa.String(length=36), primary_key=True),
        sa.Column('owner_id', sa.String(length=36), nullable=False),
        sa.Column('make', sa.String(length=50), nullable=False),
        sa.Column('model', sa.String(length=50), nullable=False),
        sa.Column('plate', sa.String(length=20), nullable=False, unique=True),
        sa.Column('mileage', sa.Integer(), nullable=True),
        schema='vehicles'
    )

def downgrade():
    # drop the 'vehicles' table
    op.drop_table('vehicles', schema='vehicles')
    # optionally drop schema
    op.execute("DROP SCHEMA IF EXISTS vehicles CASCADE")
