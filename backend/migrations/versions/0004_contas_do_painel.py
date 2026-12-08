"""contas do painel

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-08 19:12:40.185235
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0004"
down_revision: str | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "usuarios",
        sa.Column(
            "troca_senha_pendente", sa.Boolean(), server_default=sa.text("false"), nullable=False
        ),
    )
    op.add_column(
        "usuarios", sa.Column("ultimo_acesso_em", sa.DateTime(timezone=True), nullable=True)
    )


def downgrade() -> None:
    op.drop_column("usuarios", "ultimo_acesso_em")
    op.drop_column("usuarios", "troca_senha_pendente")
