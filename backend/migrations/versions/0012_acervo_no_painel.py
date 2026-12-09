"""acervo no painel

Revision ID: 0012
Revises: 0011
Create Date: 2026-12-09 04:06:41.841525
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0012"
down_revision: str | None = "0011"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "acervo_eventos",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("documento_id", sa.Integer(), nullable=False),
        sa.Column(
            "acao",
            sa.Enum(
                "suspendeu",
                "autorizou",
                "enviou_arquivo",
                "pediu_coleta",
                "pediu_indexacao",
                "concluiu",
                "falhou",
                name="acao",
                native_enum=False,
                create_constraint=True,
                length=40,
            ),
            nullable=False,
        ),
        sa.Column("detalhe", sa.Text(), nullable=True),
        sa.Column("usuario_id", sa.Integer(), nullable=True),
        sa.Column(
            "em", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
        ),
        sa.ForeignKeyConstraint(
            ["documento_id"],
            ["acervo_documentos.id"],
            name=op.f("fk_acervo_eventos_documento_id_acervo_documentos"),
        ),
        sa.ForeignKeyConstraint(
            ["usuario_id"], ["usuarios.id"], name=op.f("fk_acervo_eventos_usuario_id_usuarios")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_acervo_eventos")),
    )
    op.create_index(
        op.f("ix_acervo_eventos_documento_id"), "acervo_eventos", ["documento_id"], unique=False
    )
    op.add_column(
        "acervo_documentos",
        sa.Column("suspenso", sa.Boolean(), server_default=sa.text("false"), nullable=False),
    )
    op.add_column(
        "acervo_documentos",
        sa.Column("atualizacao_pedida_em", sa.DateTime(timezone=True), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("acervo_documentos", "atualizacao_pedida_em")
    op.drop_column("acervo_documentos", "suspenso")
    op.drop_index(op.f("ix_acervo_eventos_documento_id"), table_name="acervo_eventos")
    op.drop_table("acervo_eventos")
