"""solicitacoes nas camadas (RF07)

Revision ID: 0018
Revises: 0017
Create Date: 2026-12-11 20:00:00

O conjunto `solicitacoes` na silver e as duas views da gold que os quadros de solicitações leem.
`solicitacoes_agregadas` guarda contagens somáveis, como a de atendimentos; `solicitacoes_tempos`
fica linha a linha porque mediana e percentil não se somam.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0018"
down_revision: str | None = "0017"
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

SOLICITACOES_AGREGADAS = """
CREATE VIEW gold.solicitacoes_agregadas AS
SELECT
    date_trunc('month', recebida_em)::date AS mes,
    servico,
    canal,
    situacao,
    count(*) AS solicitacoes,
    count(*) FILTER (WHERE situacao IN ('aprovada', 'respondida')) AS aprovadas,
    count(*) FILTER (WHERE reprovacoes > 0) AS com_reprovacao,
    sum(reprovacoes) AS reprovacoes,
    sum(complementacoes) AS complementacoes
FROM silver.solicitacoes
GROUP BY 1, 2, 3, 4
"""

SOLICITACOES_TEMPOS = """
CREATE VIEW gold.solicitacoes_tempos AS
SELECT
    date_trunc('month', recebida_em)::date AS mes,
    servico,
    situacao,
    concluida_em - recebida_em AS dias
FROM silver.solicitacoes
"""

COMENTARIOS = {
    "solicitacoes_agregadas": {
        None: "Solicitações da silver por mês de recebimento, serviço, canal e situação; somáveis.",
        "aprovadas": "Passaram pela aprovação humana: aprovada ou respondida.",
        "reprovacoes": "Decisões do revisor que reprovaram ou devolveram a minuta.",
    },
    "solicitacoes_tempos": {
        None: "Uma linha por solicitação; dias da recepção à resposta, nulo se em aberto.",
    },
}


def upgrade() -> None:
    op.create_table(
        "solicitacoes",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("registro_id", sa.Integer(), nullable=False),
        sa.Column("protocolo", sa.String(length=20), nullable=False),
        sa.Column("servico", _enum("servico", *SERVICOS), nullable=False),
        sa.Column("canal", _enum("canal", *CANAIS), nullable=False),
        sa.Column("recebida_em", sa.Date(), nullable=False),
        sa.Column("situacao", _enum("situacao", *SITUACOES), nullable=False),
        sa.Column("concluida_em", sa.Date(), nullable=True),
        sa.Column("complementacoes", sa.Integer(), nullable=False),
        sa.Column("reprovacoes", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["registro_id"],
            ["bronze.registros.id"],
            name=op.f("fk_solicitacoes_registro_id_registros"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_solicitacoes")),
        sa.UniqueConstraint("protocolo", name=op.f("uq_solicitacoes_protocolo")),
        sa.UniqueConstraint("registro_id", name=op.f("uq_solicitacoes_registro_id")),
        schema="silver",
    )
    op.create_index(
        op.f("ix_silver_solicitacoes_recebida_em"),
        "solicitacoes",
        ["recebida_em"],
        unique=False,
        schema="silver",
    )
    for sql in (SOLICITACOES_AGREGADAS, SOLICITACOES_TEMPOS):
        op.execute(sql)
    for view, colunas in COMENTARIOS.items():
        for coluna, texto in colunas.items():
            if coluna is None:
                op.execute(f"COMMENT ON VIEW gold.{view} IS '{texto}'")
            else:
                op.execute(f"COMMENT ON COLUMN gold.{view}.{coluna} IS '{texto}'")


def downgrade() -> None:
    for view in ("solicitacoes_tempos", "solicitacoes_agregadas"):
        op.execute(f"DROP VIEW gold.{view}")
    op.drop_index(
        op.f("ix_silver_solicitacoes_recebida_em"), table_name="solicitacoes", schema="silver"
    )
    op.drop_table("solicitacoes", schema="silver")
