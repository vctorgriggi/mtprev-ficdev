"""leitura guardada sem as caixas de palavras (RF03)

Revision ID: 0020
Revises: 0019
Create Date: 2026-12-13 12:30:00

A extração deixou de produzir as coordenadas de palavras do PDF, que nada lia. O contrato
`ResultadoExtracao` recusa campo desconhecido: a chave sai das leituras já guardadas, ou a
próxima rodada de um pedido antigo falharia ao ler o cache.
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0020"
down_revision: str | None = "0019"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("UPDATE extracoes_anexo SET resultado = resultado - 'palavras'")


def downgrade() -> None:
    op.execute("UPDATE extracoes_anexo SET resultado = resultado || '{\"palavras\": []}'::jsonb")
