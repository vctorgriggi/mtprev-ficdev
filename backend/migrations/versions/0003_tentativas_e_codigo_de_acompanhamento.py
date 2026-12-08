"""tentativas e codigo de acompanhamento

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-08 19:04:49.688798
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "tentativas_falhas",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("chave", sa.String(length=160), nullable=False),
        sa.Column(
            "em", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_tentativas_falhas")),
    )
    op.create_index(
        op.f("ix_tentativas_falhas_chave"), "tentativas_falhas", ["chave"], unique=False
    )
    op.add_column(
        "solicitacoes", sa.Column("codigo_acompanhamento_hash", sa.CHAR(length=64), nullable=True)
    )


def downgrade() -> None:
    op.drop_column("solicitacoes", "codigo_acompanhamento_hash")
    op.drop_index(op.f("ix_tentativas_falhas_chave"), table_name="tentativas_falhas")
    op.drop_table("tentativas_falhas")
