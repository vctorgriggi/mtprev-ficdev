"""audios da resposta

Revision ID: 0009
Revises: 0008
Create Date: 2026-12-09 03:44:28.088951
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0009"
down_revision: str | None = "0008"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "audios_resposta",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("chave", sa.CHAR(length=64), nullable=False),
        sa.Column("sha256", sa.CHAR(length=64), nullable=False),
        sa.Column(
            "criado_em", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_audios_resposta")),
        sa.UniqueConstraint("chave", name=op.f("uq_audios_resposta_chave")),
    )


def downgrade() -> None:
    op.drop_table("audios_resposta")
