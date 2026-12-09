"""contas do segurado

Revision ID: 0008
Revises: 0007
Create Date: 2026-12-09 03:25:16.190348
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0008"
down_revision: str | None = "0007"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "contas_segurado",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("segurado_id", sa.Integer(), nullable=False),
        sa.Column("senha_hash", sa.String(length=255), nullable=False),
        sa.Column("ativo", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("ultimo_acesso_em", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "criado_em", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
        ),
        sa.ForeignKeyConstraint(
            ["segurado_id"], ["segurados.id"], name=op.f("fk_contas_segurado_segurado_id_segurados")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_contas_segurado")),
        sa.UniqueConstraint("segurado_id", name=op.f("uq_contas_segurado_segurado_id")),
    )
    op.create_table(
        "sessoes_segurado",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("conta_id", sa.Integer(), nullable=False),
        sa.Column("token_hash", sa.CHAR(length=64), nullable=False),
        sa.Column(
            "criada_em", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
        ),
        sa.Column("expira_em", sa.DateTime(timezone=True), nullable=False),
        sa.Column("encerrada_em", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["conta_id"],
            ["contas_segurado.id"],
            name=op.f("fk_sessoes_segurado_conta_id_contas_segurado"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_sessoes_segurado")),
        sa.UniqueConstraint("token_hash", name=op.f("uq_sessoes_segurado_token_hash")),
    )
    op.create_index(
        op.f("ix_sessoes_segurado_conta_id"), "sessoes_segurado", ["conta_id"], unique=False
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_sessoes_segurado_conta_id"), table_name="sessoes_segurado")
    op.drop_table("sessoes_segurado")
    op.drop_table("contas_segurado")
