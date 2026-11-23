"""convite por login, entregador e revogação

Revision ID: b8c2d94e1a57
Revises: a3e7b1d40023
"""
import sqlalchemy as sa
from alembic import op

revision = "b8c2d94e1a57"
down_revision = "a3e7b1d40023"
branch_labels = None
depends_on = None

TABELA = "convite_usuario"
INDICE = "idx_convite_usuario_restaurante"
CHECK = "ck_convite_usuario_papel"


def _nome_do_check_de_papel(bind) -> str | None:
    for restricao in sa.inspect(bind).get_check_constraints(TABELA):
        if "papel" in (restricao.get("sqltext") or ""):
            return restricao["name"]
    return None


def upgrade() -> None:
    bind = op.get_bind()
    nome = _nome_do_check_de_papel(bind)
    if nome:
        op.drop_constraint(nome, TABELA, type_="check")
    op.drop_index(INDICE, table_name=TABELA)

    op.add_column(TABELA, sa.Column("login", sa.String(60), nullable=False, server_default=""))
    op.alter_column(TABELA, "login", server_default=None)
    op.drop_column(TABELA, "email")
    op.add_column(TABELA, sa.Column("revogado_em", sa.DateTime(timezone=True), nullable=True))

    op.create_check_constraint(CHECK, TABELA, "papel IN ('atendente','caixa','entregador')")
    op.create_index(INDICE, TABELA, ["restaurante_id", "login"])


def downgrade() -> None:
    bind = op.get_bind()
    op.execute(f"DELETE FROM {TABELA} WHERE papel = 'entregador'")
    nome = _nome_do_check_de_papel(bind)
    if nome:
        op.drop_constraint(nome, TABELA, type_="check")
    op.drop_index(INDICE, table_name=TABELA)

    op.drop_column(TABELA, "revogado_em")
    op.add_column(TABELA, sa.Column("email", sa.String(150), nullable=False, server_default=""))
    op.alter_column(TABELA, "email", server_default=None)
    op.drop_column(TABELA, "login")

    op.create_check_constraint(CHECK, TABELA, "papel IN ('atendente','caixa')")
    op.create_index(INDICE, TABELA, ["restaurante_id", "email"])