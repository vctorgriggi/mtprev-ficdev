"""cpf informado

Revision ID: 0011
Revises: 0010
Create Date: 2026-12-09 03:58:49.624636
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0011"
down_revision: str | None = "0010"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("solicitacoes", sa.Column("cpf_informado", sa.CHAR(length=11), nullable=True))
    # O vínculo que veio de CPF digitado fora da área não é verificado: vira só CPF informado.
    op.execute(
        """
        UPDATE solicitacoes s
        SET cpf_informado = g.cpf, segurado_id = NULL
        FROM segurados g
        WHERE g.id = s.segurado_id AND s.canal <> 'area_segurado'
        """
    )


def downgrade() -> None:
    op.execute(
        """
        UPDATE solicitacoes s
        SET segurado_id = g.id
        FROM segurados g
        WHERE g.cpf = s.cpf_informado AND s.segurado_id IS NULL
        """
    )
    op.drop_column("solicitacoes", "cpf_informado")
