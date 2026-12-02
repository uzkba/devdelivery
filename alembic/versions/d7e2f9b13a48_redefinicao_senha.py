"""redefinicao de senha da equipe

Revision ID: d7e2f9b13a48
Revises: c4d1e8a92f36
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "d7e2f9b13a48"
down_revision = "c4d1e8a92f36"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "redefinicao_senha",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "usuario_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("usuario_admin.id"),
            nullable=False,
        ),
        sa.Column("token_hash", sa.String(64), nullable=False, unique=True),
        sa.Column("expira_em", sa.DateTime(timezone=True), nullable=False),
        sa.Column("usado_em", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revogado_em", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "criado_por",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("usuario_admin.id"),
            nullable=False,
        ),
        sa.Column(
            "criado_em",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )
    op.create_index(
        "uq_redefinicao_senha_pendente",
        "redefinicao_senha",
        ["usuario_id"],
        unique=True,
        postgresql_where=sa.text("usado_em IS NULL AND revogado_em IS NULL"),
    )


def downgrade() -> None:
    op.drop_index("uq_redefinicao_senha_pendente", table_name="redefinicao_senha")
    op.drop_table("redefinicao_senha")