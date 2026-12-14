"""responsável na auditoria (RF12)

Revision ID: 0019
Revises: 0018
Create Date: 2026-12-13 12:00:00

As decisões humanas (aprovar, reprovar, pedir complementação, reescrever a minuta ou o relatório)
entram na trilha com o login de quem as tomou.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0019"
down_revision: str | None = "0018"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("auditoria", sa.Column("responsavel", sa.String(length=80), nullable=True))


def downgrade() -> None:
    op.drop_column("auditoria", "responsavel")
