"""avaliacoes do atendimento

Revision ID: 0010
Revises: 0009
Create Date: 2026-12-09 03:51:02.697588
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0010"
down_revision: str | None = "0009"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "avaliacoes_atendimento",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("solicitacao_id", sa.Integer(), nullable=False),
        sa.Column(
            "nota",
            sa.Enum(
                "otimo",
                "bom",
                "regular",
                "ruim",
                "pessimo",
                name="nota",
                native_enum=False,
                create_constraint=True,
                length=40,
            ),
            nullable=False,
        ),
        sa.Column("comentario", sa.Text(), nullable=True),
        sa.Column(
            "criada_em", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
        ),
        sa.ForeignKeyConstraint(
            ["solicitacao_id"],
            ["solicitacoes.id"],
            name=op.f("fk_avaliacoes_atendimento_solicitacao_id_solicitacoes"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_avaliacoes_atendimento")),
        sa.UniqueConstraint(
            "solicitacao_id", name=op.f("uq_avaliacoes_atendimento_solicitacao_id")
        ),
    )


def downgrade() -> None:
    op.drop_table("avaliacoes_atendimento")
