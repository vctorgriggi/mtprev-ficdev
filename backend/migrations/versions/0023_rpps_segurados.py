"""rpps_segurados: conjunto público real nas camadas

Revision ID: 0023
Revises: 0022
Create Date: 2026-12-16 21:00:00

Segurados do RPPS de Mato Grosso, da API CADPREV (DRAA), na silver, e a view da gold que o quadro
lê. Duas regras da origem ficam na view: de cada exercício conta só o envio mais recente (o Estado
pode retificar o DRAA), e os militares contam uma vez, porque de 2025 em diante a API repete a
mesma massa no plano previdenciário e no "mantidos pelo Tesouro".
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0023"
down_revision: str | None = "0022"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _enum(nome: str, *valores: str) -> sa.Enum:
    return sa.Enum(*valores, name=nome, native_enum=False, create_constraint=True, length=40)


RPPS_SEGURADOS = """
CREATE VIEW gold.rpps_segurados AS
WITH ultimo_envio AS (
    SELECT exercicio, max(enviado_em) AS enviado_em
    FROM silver.rpps_segurados
    GROUP BY exercicio
),
vigentes AS (
    SELECT s.*
    FROM silver.rpps_segurados s
    JOIN ultimo_envio u ON u.exercicio = s.exercicio AND u.enviado_em = s.enviado_em
),
militares_no_tesouro AS (
    SELECT DISTINCT exercicio
    FROM vigentes
    WHERE massa = 'militar' AND plano = 'mantidos_pelo_tesouro'
)
SELECT
    exercicio,
    massa,
    grupo,
    max(enviado_em) AS enviado_em,
    sum(quantidade_masculina + quantidade_feminina) AS segurados
FROM vigentes
WHERE NOT (
    massa = 'militar'
    AND plano <> 'mantidos_pelo_tesouro'
    AND exercicio IN (SELECT exercicio FROM militares_no_tesouro)
)
GROUP BY 1, 2, 3
"""

COMENTARIOS = {
    None: "Segurados do RPPS de MT por exercício, massa e grupo; dado real do CADPREV (DRAA).",
    "enviado_em": "Quando o Estado enviou o DRAA do exercício ao Ministério da Previdência.",
    "segurados": "Homens e mulheres; militares uma vez só, mesmo quando a API os repete.",
}


def upgrade() -> None:
    op.create_table(
        "rpps_segurados",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("registro_id", sa.Integer(), nullable=False),
        sa.Column("identificador", sa.CHAR(length=24), nullable=False),
        sa.Column("exercicio", sa.Integer(), nullable=False),
        sa.Column("enviado_em", sa.Date(), nullable=False),
        sa.Column(
            "plano",
            _enum("plano", "previdenciario", "financeiro", "mantidos_pelo_tesouro"),
            nullable=False,
        ),
        sa.Column("massa", _enum("massa", "civil", "militar"), nullable=False),
        sa.Column("orgao_cnpj", sa.CHAR(length=14), nullable=False),
        sa.Column("orgao", sa.String(length=200), nullable=False),
        sa.Column("grupo", _enum("grupo", "ativos", "aposentados", "pensionistas"), nullable=False),
        sa.Column("categoria", sa.String(length=120), nullable=False),
        sa.Column("quantidade_masculina", sa.Integer(), nullable=False),
        sa.Column("quantidade_feminina", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["registro_id"],
            ["bronze.registros.id"],
            name=op.f("fk_rpps_segurados_registro_id_registros"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_rpps_segurados")),
        sa.UniqueConstraint("identificador", name=op.f("uq_rpps_segurados_identificador")),
        sa.UniqueConstraint("registro_id", name=op.f("uq_rpps_segurados_registro_id")),
        schema="silver",
    )
    op.create_index(
        op.f("ix_silver_rpps_segurados_exercicio"),
        "rpps_segurados",
        ["exercicio"],
        unique=False,
        schema="silver",
    )
    op.execute(RPPS_SEGURADOS)
    for coluna, texto in COMENTARIOS.items():
        if coluna is None:
            op.execute(f"COMMENT ON VIEW gold.rpps_segurados IS '{texto}'")
        else:
            op.execute(f"COMMENT ON COLUMN gold.rpps_segurados.{coluna} IS '{texto}'")


def downgrade() -> None:
    op.execute("DROP VIEW gold.rpps_segurados")
    op.drop_index(
        op.f("ix_silver_rpps_segurados_exercicio"), table_name="rpps_segurados", schema="silver"
    )
    op.drop_table("rpps_segurados", schema="silver")
