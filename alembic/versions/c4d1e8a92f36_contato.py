"""contato em usuario_admin e convite_usuario

Revision ID: c4d1e8a92f36
Revises: b8c2d94e1a57
"""
import sqlalchemy as sa
from alembic import op

revision = "c4d1e8a92f36"
down_revision = "b8c2d94e1a57"
branch_labels = None
depends_on = None

TABELAS = ("usuario_admin", "convite_usuario")


def upgrade() -> None:
    for tabela in TABELAS:
        op.add_column(tabela, sa.Column("contato", sa.String(150), nullable=True))


def downgrade() -> None:
    for tabela in reversed(TABELAS):
        op.drop_column(tabela, "contato")