"""extracoes anexo

Revision ID: 0017
Revises: 0016
Create Date: 2026-12-11 23:21:42.953850
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0017"
down_revision: str | None = "0016"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "extracoes_anexo",
        sa.Column("sha256", sa.CHAR(length=64), nullable=False),
        sa.Column("leitor", sa.String(length=200), nullable=False),
        sa.Column("resultado", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column(
            "criada_em", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
        ),
        sa.PrimaryKeyConstraint("sha256", name=op.f("pk_extracoes_anexo")),
    )


def downgrade() -> None:
    op.drop_table("extracoes_anexo")
