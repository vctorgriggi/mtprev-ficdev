"""auditoria

Revision ID: 0015
Revises: 0014
Create Date: 2026-12-10 00:28:30.717039
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0015"
down_revision: str | None = "0014"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "auditoria",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("protocolo", sa.String(length=20), nullable=True),
        sa.Column("relatorio_id", sa.Integer(), nullable=True),
        sa.Column("etapa", sa.String(length=60), nullable=False),
        sa.Column("ferramenta", sa.String(length=80), nullable=True),
        sa.Column(
            "ator",
            sa.Enum(
                "sistema",
                "agente",
                "humano",
                "solicitante",
                name="ator",
                native_enum=False,
                create_constraint=True,
                length=40,
            ),
            nullable=False,
        ),
        sa.Column("modelo", sa.String(length=60), nullable=True),
        sa.Column("versao_prompt", sa.String(length=40), nullable=True),
        sa.Column("fontes", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("inicio", sa.DateTime(timezone=True), nullable=False),
        sa.Column("fim", sa.DateTime(timezone=True), nullable=False),
        sa.Column("duracao_ms", sa.Integer(), nullable=False),
        sa.Column("tentativa", sa.Integer(), nullable=False),
        sa.Column(
            "status",
            sa.Enum(
                "ok",
                "erro",
                "abortado",
                name="status",
                native_enum=False,
                create_constraint=True,
                length=40,
            ),
            nullable=False,
        ),
        sa.Column("erro", sa.Text(), nullable=True),
        sa.Column("tokens_entrada", sa.Integer(), nullable=True),
        sa.Column("tokens_saida", sa.Integer(), nullable=True),
        sa.Column("custo_usd", sa.Numeric(precision=10, scale=6), nullable=True),
        sa.Column("hash_entrada", sa.String(length=64), nullable=True),
        sa.Column("hash_saida", sa.String(length=64), nullable=True),
        sa.Column("chave_idempotencia", sa.String(length=120), nullable=True),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_auditoria")),
        sa.UniqueConstraint("chave_idempotencia", name=op.f("uq_auditoria_chave_idempotencia")),
    )
    op.create_index(op.f("ix_auditoria_inicio"), "auditoria", ["inicio"], unique=False)
    op.create_index(
        "ix_auditoria_protocolo_inicio", "auditoria", ["protocolo", "inicio"], unique=False
    )
    op.create_index(op.f("ix_auditoria_relatorio_id"), "auditoria", ["relatorio_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_auditoria_relatorio_id"), table_name="auditoria")
    op.drop_index("ix_auditoria_protocolo_inicio", table_name="auditoria")
    op.drop_index(op.f("ix_auditoria_inicio"), table_name="auditoria")
    op.drop_table("auditoria")
