"""camadas de dados

Revision ID: 0006
Revises: 0005
Create Date: 2026-12-08 22:41:39.063595
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0006"
down_revision: str | None = "0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

SCHEMAS = {
    "bronze": "Dado como chegou: uma linha de arquivo por registro, só acréscimo.",
    "silver": "Dado validado pelos contratos, sem duplicidade; o recusado fica em rejeitados.",
    "gold": "Indicadores do dashboard e do relatório, calculados só a partir da silver.",
}


def upgrade() -> None:
    for schema, descricao in SCHEMAS.items():
        op.execute(f"CREATE SCHEMA {schema}")
        op.execute(f"COMMENT ON SCHEMA {schema} IS '{descricao}'")

    op.create_table(
        "lotes",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("conjunto", sa.String(length=40), nullable=False),
        sa.Column("origem", sa.String(length=255), nullable=False),
        sa.Column(
            "formato",
            sa.Enum("jsonl", name="formato", native_enum=False, create_constraint=True, length=40),
            nullable=False,
        ),
        sa.Column("sha256", sa.CHAR(length=64), nullable=False),
        sa.Column("linhas", sa.Integer(), nullable=False),
        sa.Column(
            "carregado_em",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_lotes")),
        sa.UniqueConstraint("conjunto", "sha256", name=op.f("uq_lotes_conjunto")),
        schema="bronze",
    )
    op.create_table(
        "registros",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("lote_id", sa.Integer(), nullable=False),
        sa.Column("linha", sa.Integer(), nullable=False),
        sa.Column("conteudo", sa.Text(), nullable=False),
        sa.ForeignKeyConstraint(
            ["lote_id"], ["bronze.lotes.id"], name=op.f("fk_registros_lote_id_lotes")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_registros")),
        sa.UniqueConstraint("lote_id", "linha", name=op.f("uq_registros_lote_id")),
        schema="bronze",
    )
    op.create_index(
        op.f("ix_bronze_registros_lote_id"), "registros", ["lote_id"], unique=False, schema="bronze"
    )
    # Só acréscimo: o que chegou não muda. Corrigir um dado é carregar um lote novo.
    op.execute(
        """
        CREATE FUNCTION bronze.recusar_alteracao() RETURNS trigger
        LANGUAGE plpgsql AS $$
        BEGIN
            RAISE EXCEPTION 'bronze é só acréscimo: % em %', TG_OP, TG_TABLE_NAME;
        END
        $$
        """
    )
    for tabela in ("lotes", "registros"):
        op.execute(
            f"CREATE TRIGGER so_acrescimo BEFORE UPDATE OR DELETE ON bronze.{tabela} "
            "FOR EACH ROW EXECUTE FUNCTION bronze.recusar_alteracao()"
        )

    op.create_table(
        "atendimentos",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("registro_id", sa.Integer(), nullable=False),
        sa.Column("identificador", sa.String(length=20), nullable=False),
        sa.Column("data", sa.Date(), nullable=False),
        sa.Column(
            "canal",
            sa.Enum(
                "presencial",
                "telefone",
                "digital",
                name="canal",
                native_enum=False,
                create_constraint=True,
                length=40,
            ),
            nullable=False,
        ),
        sa.Column(
            "meio_digital",
            sa.Enum(
                "chat_whatsapp",
                "email",
                name="meio_digital",
                native_enum=False,
                create_constraint=True,
                length=40,
            ),
            nullable=True,
        ),
        sa.Column("assunto", sa.String(length=60), nullable=False),
        sa.Column("resolvido", sa.Boolean(), nullable=True),
        sa.Column(
            "avaliacao",
            sa.Enum(
                "otimo",
                "bom",
                "regular",
                "ruim",
                "pessimo",
                name="avaliacao",
                native_enum=False,
                create_constraint=True,
                length=40,
            ),
            nullable=True,
        ),
        sa.ForeignKeyConstraint(
            ["registro_id"],
            ["bronze.registros.id"],
            name=op.f("fk_atendimentos_registro_id_registros"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_atendimentos")),
        sa.UniqueConstraint("identificador", name=op.f("uq_atendimentos_identificador")),
        sa.UniqueConstraint("registro_id", name=op.f("uq_atendimentos_registro_id")),
        schema="silver",
    )
    op.create_index(
        op.f("ix_silver_atendimentos_data"), "atendimentos", ["data"], unique=False, schema="silver"
    )
    op.create_table(
        "rejeitados",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("registro_id", sa.Integer(), nullable=False),
        sa.Column("conjunto", sa.String(length=40), nullable=False),
        sa.Column("motivo", sa.Text(), nullable=False),
        sa.Column(
            "em", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
        ),
        sa.ForeignKeyConstraint(
            ["registro_id"],
            ["bronze.registros.id"],
            name=op.f("fk_rejeitados_registro_id_registros"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_rejeitados")),
        sa.UniqueConstraint("registro_id", name=op.f("uq_rejeitados_registro_id")),
        schema="silver",
    )
    op.create_index(
        op.f("ix_silver_rejeitados_conjunto"),
        "rejeitados",
        ["conjunto"],
        unique=False,
        schema="silver",
    )

    op.execute(
        """
        CREATE VIEW gold.atendimentos_mensais AS
        SELECT
            date_trunc('month', data)::date AS mes,
            canal,
            count(*) AS atendimentos,
            count(resolvido) AS com_resolucao_informada,
            count(*) FILTER (WHERE resolvido) AS resolvidos,
            round(
                count(*) FILTER (WHERE resolvido)::numeric / nullif(count(resolvido), 0), 4
            ) AS taxa_resolucao,
            count(avaliacao) AS avaliados,
            count(*) FILTER (WHERE avaliacao IN ('otimo', 'bom')) AS satisfeitos,
            round(
                count(*) FILTER (WHERE avaliacao IN ('otimo', 'bom'))::numeric
                / nullif(count(avaliacao), 0),
                4
            ) AS taxa_satisfacao
        FROM silver.atendimentos
        GROUP BY 1, 2
        """
    )
    comentarios = {
        "atendimentos": "Atendimentos do mês no canal; duplicados e recusados ficaram na silver.",
        "taxa_resolucao": "resolvidos / com_resolucao_informada; sem a informação, fora da conta.",
        "taxa_satisfacao": "satisfeitos (ótimo ou bom) / avaliados; quem não avaliou fica fora.",
    }
    for coluna, texto in comentarios.items():
        op.execute(f"COMMENT ON COLUMN gold.atendimentos_mensais.{coluna} IS '{texto}'")


def downgrade() -> None:
    op.execute("DROP VIEW gold.atendimentos_mensais")
    op.drop_index(op.f("ix_silver_rejeitados_conjunto"), table_name="rejeitados", schema="silver")
    op.drop_table("rejeitados", schema="silver")
    op.drop_index(
        op.f("ix_silver_atendimentos_data"), table_name="atendimentos", schema="silver"
    )
    op.drop_table("atendimentos", schema="silver")
    op.drop_index(op.f("ix_bronze_registros_lote_id"), table_name="registros", schema="bronze")
    op.drop_table("registros", schema="bronze")
    op.drop_table("lotes", schema="bronze")
    op.execute("DROP FUNCTION bronze.recusar_alteracao()")
    # Sem CASCADE: se sobrou algo numa camada, a migração falha em vez de apagar o que não criou.
    for schema in reversed(SCHEMAS):
        op.execute(f"DROP SCHEMA {schema}")
