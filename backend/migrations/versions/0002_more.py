"""seed placeholder or future changes"""
from alembic import op

revision = '0002_more'
down_revision = '0001_init'
branch_labels = None
depends_on = None

def upgrade():
    # Place for future schema changes; kept empty in this export
    op.execute("SELECT 1")
def downgrade():
    pass
