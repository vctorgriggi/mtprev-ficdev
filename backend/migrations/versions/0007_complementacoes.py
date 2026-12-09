"""complementacoes

Revision ID: 0007
Revises: 0006
Create Date: 2026-12-08 23:59:26.408353
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0007"
down_revision: str | None = "0006"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "complementacoes",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("solicitacao_id", sa.Integer(), nullable=False),
        sa.Column("texto", sa.Text(), nullable=False),
        sa.Column("pendencias", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column(
            "criada_em", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
        ),
        sa.ForeignKeyConstraint(
            ["solicitacao_id"],
            ["solicitacoes.id"],
            name=op.f("fk_complementacoes_solicitacao_id_solicitacoes"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_complementacoes")),
    )
    op.create_index(
        op.f("ix_complementacoes_solicitacao_id"),
        "complementacoes",
        ["solicitacao_id"],
        unique=False,
    )
    op.add_column("arquivos", sa.Column("complementacao_id", sa.Integer(), nullable=True))
    op.create_index(
        op.f("ix_arquivos_complementacao_id"), "arquivos", ["complementacao_id"], unique=False
    )
    op.create_foreign_key(
        op.f("fk_arquivos_complementacao_id_complementacoes"),
        "arquivos",
        "complementacoes",
        ["complementacao_id"],
        ["id"],
    )


def downgrade() -> None:
    op.drop_constraint(
        op.f("fk_arquivos_complementacao_id_complementacoes"), "arquivos", type_="foreignkey"
    )
    op.drop_index(op.f("ix_arquivos_complementacao_id"), table_name="arquivos")
    op.drop_column("arquivos", "complementacao_id")
    op.drop_index(op.f("ix_complementacoes_solicitacao_id"), table_name="complementacoes")
    op.drop_table("complementacoes")
