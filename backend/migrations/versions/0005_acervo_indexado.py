"""acervo indexado

Revision ID: 0005
Revises: 0004
Create Date: 2026-12-08 20:46:16.488657
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from pgvector.sqlalchemy import Vector

revision: str = "0005"
down_revision: str | None = "0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.create_table(
        "acervo_documentos",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("identificador", sa.String(length=20), nullable=False),
        sa.Column(
            "situacao",
            sa.Enum(
                "pendente",
                "coletado",
                "indexado",
                "desautorizado",
                name="situacao",
                native_enum=False,
                create_constraint=True,
                length=40,
            ),
            nullable=False,
        ),
        sa.Column("motivo", sa.Text(), nullable=True),
        sa.Column("sha256_texto", sa.CHAR(length=64), nullable=True),
        sa.Column("paginas", sa.Integer(), server_default="0", nullable=False),
        sa.Column("trechos", sa.Integer(), server_default="0", nullable=False),
        sa.Column("modelo_embedding", sa.String(length=80), nullable=True),
        sa.Column("parametros", sa.String(length=80), nullable=True),
        sa.Column("coletado_em", sa.DateTime(timezone=True), nullable=True),
        sa.Column("indexado_em", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_acervo_documentos")),
        sa.UniqueConstraint("identificador", name=op.f("uq_acervo_documentos_identificador")),
    )
    op.create_table(
        "acervo_trechos",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("documento_id", sa.Integer(), nullable=False),
        sa.Column("ordem", sa.Integer(), nullable=False),
        sa.Column("pagina", sa.Integer(), nullable=True),
        sa.Column("secao", sa.Text(), nullable=True),
        sa.Column("texto", sa.Text(), nullable=False),
        sa.Column("embedding", Vector(1536), nullable=False),
        sa.ForeignKeyConstraint(
            ["documento_id"],
            ["acervo_documentos.id"],
            name=op.f("fk_acervo_trechos_documento_id_acervo_documentos"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_acervo_trechos")),
        sa.UniqueConstraint("documento_id", "ordem", name=op.f("uq_acervo_trechos_documento_id")),
    )
    op.create_index(
        op.f("ix_acervo_trechos_documento_id"), "acervo_trechos", ["documento_id"], unique=False
    )
    op.create_index(
        "ix_acervo_trechos_embedding",
        "acervo_trechos",
        ["embedding"],
        unique=False,
        postgresql_using="hnsw",
        postgresql_ops={"embedding": "vector_cosine_ops"},
    )


def downgrade() -> None:
    op.drop_index(
        "ix_acervo_trechos_embedding",
        table_name="acervo_trechos",
        postgresql_using="hnsw",
        postgresql_ops={"embedding": "vector_cosine_ops"},
    )
    op.drop_index(op.f("ix_acervo_trechos_documento_id"), table_name="acervo_trechos")
    op.drop_table("acervo_trechos")
    op.drop_table("acervo_documentos")
