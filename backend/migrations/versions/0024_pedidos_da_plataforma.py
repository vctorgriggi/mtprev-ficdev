"""pedidos da plataforma nas camadas (RF07)

Revision ID: 0024
Revises: 0023
Create Date: 2026-12-16 21:00:00

O conjunto `pedidos` na silver, com uma linha por versão do pedido, e as duas views de
solicitações com a coluna `origem`: `historico` (sintético) ou `plataforma` (a versão mais recente
de cada pedido). Quem lê escolhe uma origem; somar as duas mistura dado sintético com pedido feito.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0024"
down_revision: str | None = "0023"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _enum(nome: str, *valores: str) -> sa.Enum:
    return sa.Enum(*valores, name=nome, native_enum=False, create_constraint=True, length=40)


SERVICOS = (*(f"MTP{n:02d}" for n in range(1, 11)), "OUTROS")
CANAIS = ("portal", "area_segurado", "whatsapp", "presencial")
SITUACOES = (
    "recebida",
    "em_processamento",
    "aguardando_complementacao",
    "aguardando_revisao",
    "em_correcao",
    "reprovada",
    "aprovada",
    "respondida",
    "erro_processamento",
)

_COLUNAS = """
    servico, canal, situacao, recebida_em, concluida_em, reprovacoes, complementacoes"""
TODAS = f"""
WITH pedidos_atuais AS (
    SELECT DISTINCT ON (protocolo) * FROM silver.pedidos ORDER BY protocolo, versao DESC
),
todas AS (
    SELECT 'historico' AS origem, {_COLUNAS} FROM silver.solicitacoes
    UNION ALL
    SELECT 'plataforma' AS origem, {_COLUNAS} FROM pedidos_atuais
)"""

SOLICITACOES_AGREGADAS = """
CREATE VIEW gold.solicitacoes_agregadas AS {fonte}
SELECT
    date_trunc('month', recebida_em)::date AS mes,
    servico,
    canal,
    situacao,
    count(*) AS solicitacoes,
    count(*) FILTER (WHERE situacao IN ('aprovada', 'respondida')) AS aprovadas,
    count(*) FILTER (WHERE reprovacoes > 0) AS com_reprovacao,
    sum(reprovacoes) AS reprovacoes,
    sum(complementacoes) AS complementacoes{origem}
FROM {tabela}
GROUP BY 1, 2, 3, 4{origem}
"""

SOLICITACOES_TEMPOS = """
CREATE VIEW gold.solicitacoes_tempos AS {fonte}
SELECT
    date_trunc('month', recebida_em)::date AS mes,
    servico,
    situacao,
    concluida_em - recebida_em AS dias{origem}
FROM {tabela}
"""

COMENTARIOS = {
    "solicitacoes_agregadas": {
        None: "Solicitações por mês de recebimento, serviço, canal, situação e origem; somáveis.",
        "aprovadas": "Passaram pela aprovação humana: aprovada ou respondida.",
        "reprovacoes": "Decisões do revisor que reprovaram ou devolveram a minuta.",
        "origem": "historico (sintético) ou plataforma (pedido feito no sistema).",
    },
    "solicitacoes_tempos": {
        None: "Uma linha por solicitação; dias da recepção à resposta, nulo se em aberto.",
        "origem": "historico (sintético) ou plataforma (pedido feito no sistema).",
    },
}


def _recriar_views(*, com_origem: bool) -> None:
    partes = (
        {"fonte": TODAS, "tabela": "todas", "origem": ", origem"}
        if com_origem
        else {"fonte": "", "tabela": "silver.solicitacoes", "origem": ""}
    )
    for view, sql in (
        ("solicitacoes_tempos", SOLICITACOES_TEMPOS),
        ("solicitacoes_agregadas", SOLICITACOES_AGREGADAS),
    ):
        op.execute(f"DROP VIEW gold.{view}")
        op.execute(sql.format(**partes))
        for coluna, texto in COMENTARIOS[view].items():
            if coluna is None:
                op.execute(f"COMMENT ON VIEW gold.{view} IS '{texto}'")
            elif coluna != "origem" or com_origem:
                op.execute(f"COMMENT ON COLUMN gold.{view}.{coluna} IS '{texto}'")


def upgrade() -> None:
    op.create_table(
        "pedidos",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("registro_id", sa.Integer(), nullable=False),
        sa.Column("identificador", sa.String(length=40), nullable=False),
        sa.Column("protocolo", sa.String(length=20), nullable=False),
        sa.Column("versao", sa.Integer(), nullable=False),
        sa.Column("servico", _enum("servico", *SERVICOS), nullable=False),
        sa.Column("canal", _enum("canal", *CANAIS), nullable=False),
        sa.Column("recebida_em", sa.Date(), nullable=False),
        sa.Column("situacao", _enum("situacao", *SITUACOES), nullable=False),
        sa.Column("concluida_em", sa.Date(), nullable=True),
        sa.Column("complementacoes", sa.Integer(), nullable=False),
        sa.Column("reprovacoes", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["registro_id"], ["bronze.registros.id"], name=op.f("fk_pedidos_registro_id_registros")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_pedidos")),
        sa.UniqueConstraint("identificador", name=op.f("uq_pedidos_identificador")),
        sa.UniqueConstraint("registro_id", name=op.f("uq_pedidos_registro_id")),
        schema="silver",
    )
    op.create_index(
        "ix_pedidos_protocolo_versao", "pedidos", ["protocolo", "versao"], schema="silver"
    )
    _recriar_views(com_origem=True)


def downgrade() -> None:
    _recriar_views(com_origem=False)
    op.drop_index("ix_pedidos_protocolo_versao", table_name="pedidos", schema="silver")
    op.drop_table("pedidos", schema="silver")
