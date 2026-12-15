"""perfil coringa da apresentação

Revision ID: 0022
Revises: 0021
Create Date: 2026-12-14 13:00:00

Uma conta que age como qualquer perfil, exceção à regra de ouro aberta para a apresentação
(AGENTS.md). Os CHECKs das duas colunas de perfil passam a aceitá-la.
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0022"
down_revision: str | None = "0021"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

ANTES = (
    "atendente",
    "analista_beneficios",
    "analista_gestao",
    "gestor",
    "curador_acervo",
    "auditor",
    "admin",
)
DEPOIS = (*ANTES, "coringa")
COLUNAS = (
    ("usuarios", "ck_usuarios_perfil"),
    ("historico_situacao", "ck_historico_situacao_perfil"),
)


def _trocar(perfis: tuple[str, ...]) -> None:
    lista = ", ".join(f"'{p}'" for p in perfis)
    for tabela, restricao in COLUNAS:
        op.execute(f"ALTER TABLE {tabela} DROP CONSTRAINT {restricao}")
        op.execute(f"ALTER TABLE {tabela} ADD CONSTRAINT {restricao} CHECK (perfil IN ({lista}))")


def upgrade() -> None:
    _trocar(DEPOIS)


def downgrade() -> None:
    # Sem o perfil, a conta fica desativada e o histórico guarda quem agiu, sem o perfil.
    op.execute("UPDATE historico_situacao SET perfil = NULL WHERE perfil = 'coringa'")
    op.execute("UPDATE usuarios SET perfil = 'admin', ativo = false WHERE perfil = 'coringa'")
    _trocar(ANTES)
