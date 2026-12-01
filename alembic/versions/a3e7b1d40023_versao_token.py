import sqlalchemy as sa
from alembic import op

revision = "a3e7b1d40023"
down_revision = "f7c9f3e80022"
branch_labels = None
depends_on = None

TABELAS = ("usuario_admin", "cliente")


def upgrade() -> None:
    for tabela in TABELAS:
        op.add_column(
            tabela,
            sa.Column("versao_token", sa.Integer(), nullable=False, server_default="0"),
        )


def downgrade() -> None:
    for tabela in reversed(TABELAS):
        op.drop_column(tabela, "versao_token")