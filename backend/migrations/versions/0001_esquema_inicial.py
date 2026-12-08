"""esquema inicial

Revision ID: 0001
Revises:
Create Date: 2026-12-08 17:24:53.762100
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.execute("CREATE SEQUENCE protocolo_seq")
    op.create_table(
        "segurados",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("matricula", sa.String(length=20), nullable=False),
        sa.Column("nome", sa.String(length=200), nullable=False),
        sa.Column("cpf", sa.CHAR(length=11), nullable=False),
        sa.Column("data_nascimento", sa.Date(), nullable=False),
        sa.Column("sexo", sa.CHAR(length=1), nullable=False),
        sa.Column(
            "plano",
            sa.Enum(
                "previdenciario",
                "financeiro",
                "militar",
                name="plano",
                native_enum=False,
                create_constraint=True,
                length=40,
            ),
            nullable=False,
        ),
        sa.Column(
            "situacao",
            sa.Enum(
                "ativo",
                "inativo",
                "pensionista",
                name="situacao",
                native_enum=False,
                create_constraint=True,
                length=40,
            ),
            nullable=False,
        ),
        sa.Column("orgao_sigla", sa.String(length=30), nullable=False),
        sa.Column("cargo", sa.String(length=120), nullable=True),
        sa.Column("municipio", sa.String(length=80), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_segurados")),
        sa.UniqueConstraint("cpf", name=op.f("uq_segurados_cpf")),
        sa.UniqueConstraint("matricula", name=op.f("uq_segurados_matricula")),
    )
    op.create_table(
        "solicitacoes",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("protocolo", sa.String(length=20), nullable=False),
        sa.Column("chave_idempotencia", sa.String(length=80), nullable=True),
        sa.Column("segurado_id", sa.Integer(), nullable=True),
        sa.Column(
            "servico_codigo",
            sa.Enum(
                "MTP01",
                "MTP02",
                "MTP03",
                "MTP04",
                "MTP05",
                "MTP06",
                "MTP07",
                "MTP08",
                "MTP09",
                "MTP10",
                "OUTROS",
                name="servico_codigo",
                native_enum=False,
                create_constraint=True,
                length=40,
            ),
            nullable=False,
        ),
        sa.Column(
            "situacao",
            sa.Enum(
                "recebida",
                "em_processamento",
                "aguardando_complementacao",
                "aguardando_revisao",
                "em_correcao",
                "reprovada",
                "aprovada",
                "respondida",
                "erro_processamento",
                name="situacao",
                native_enum=False,
                create_constraint=True,
                length=40,
            ),
            nullable=False,
        ),
        sa.Column(
            "canal",
            sa.Enum(
                "portal",
                "area_segurado",
                "whatsapp",
                "presencial",
                name="canal",
                native_enum=False,
                create_constraint=True,
                length=40,
            ),
            nullable=False,
        ),
        sa.Column("texto_original", sa.Text(), nullable=False),
        sa.Column(
            "criada_em", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
        ),
        sa.Column(
            "atualizada_em",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("versao_registro", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["segurado_id"], ["segurados.id"], name=op.f("fk_solicitacoes_segurado_id_segurados")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_solicitacoes")),
        sa.UniqueConstraint("chave_idempotencia", name=op.f("uq_solicitacoes_chave_idempotencia")),
        sa.UniqueConstraint("protocolo", name=op.f("uq_solicitacoes_protocolo")),
    )
    op.create_index(
        op.f("ix_solicitacoes_segurado_id"), "solicitacoes", ["segurado_id"], unique=False
    )
    op.create_index(
        op.f("ix_solicitacoes_servico_codigo"), "solicitacoes", ["servico_codigo"], unique=False
    )
    op.create_index(op.f("ix_solicitacoes_situacao"), "solicitacoes", ["situacao"], unique=False)
    op.create_table(
        "arquivos",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("solicitacao_id", sa.Integer(), nullable=False),
        sa.Column("sha256", sa.CHAR(length=64), nullable=False),
        sa.Column("nome_original", sa.String(length=255), nullable=False),
        sa.Column("tipo_mime", sa.String(length=100), nullable=False),
        sa.Column("tamanho_bytes", sa.Integer(), nullable=False),
        sa.Column(
            "criado_em", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
        ),
        sa.ForeignKeyConstraint(
            ["solicitacao_id"],
            ["solicitacoes.id"],
            name=op.f("fk_arquivos_solicitacao_id_solicitacoes"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_arquivos")),
        sa.UniqueConstraint("solicitacao_id", "sha256", name=op.f("uq_arquivos_solicitacao_id")),
    )
    op.create_index(
        op.f("ix_arquivos_solicitacao_id"), "arquivos", ["solicitacao_id"], unique=False
    )
    op.create_table(
        "dicionarios_resposta",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("solicitacao_id", sa.Integer(), nullable=False),
        sa.Column("versao", sa.Integer(), nullable=False),
        sa.Column("esquema_versao", sa.Integer(), nullable=False),
        sa.Column("conteudo", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column(
            "criado_em", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
        ),
        sa.ForeignKeyConstraint(
            ["solicitacao_id"],
            ["solicitacoes.id"],
            name=op.f("fk_dicionarios_resposta_solicitacao_id_solicitacoes"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_dicionarios_resposta")),
        sa.UniqueConstraint(
            "solicitacao_id", "versao", name=op.f("uq_dicionarios_resposta_solicitacao_id")
        ),
    )
    op.create_index(
        op.f("ix_dicionarios_resposta_solicitacao_id"),
        "dicionarios_resposta",
        ["solicitacao_id"],
        unique=False,
    )
    op.create_table(
        "historico_situacao",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("solicitacao_id", sa.Integer(), nullable=False),
        sa.Column(
            "de",
            sa.Enum(
                "recebida",
                "em_processamento",
                "aguardando_complementacao",
                "aguardando_revisao",
                "em_correcao",
                "reprovada",
                "aprovada",
                "respondida",
                "erro_processamento",
                name="de",
                native_enum=False,
                create_constraint=True,
                length=40,
            ),
            nullable=True,
        ),
        sa.Column(
            "para",
            sa.Enum(
                "recebida",
                "em_processamento",
                "aguardando_complementacao",
                "aguardando_revisao",
                "em_correcao",
                "reprovada",
                "aprovada",
                "respondida",
                "erro_processamento",
                name="para",
                native_enum=False,
                create_constraint=True,
                length=40,
            ),
            nullable=False,
        ),
        sa.Column(
            "ator_tipo",
            sa.Enum(
                "sistema",
                "agente",
                "humano",
                "solicitante",
                name="ator_tipo",
                native_enum=False,
                create_constraint=True,
                length=40,
            ),
            nullable=False,
        ),
        sa.Column("ator_id", sa.String(length=80), nullable=True),
        sa.Column(
            "perfil",
            sa.Enum(
                "atendente",
                "analista_beneficios",
                "analista_gestao",
                "gestor",
                "curador_acervo",
                "auditor",
                "admin",
                name="perfil",
                native_enum=False,
                create_constraint=True,
                length=40,
            ),
            nullable=True,
        ),
        sa.Column("justificativa", sa.Text(), nullable=True),
        sa.Column(
            "em", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
        ),
        sa.ForeignKeyConstraint(
            ["solicitacao_id"],
            ["solicitacoes.id"],
            name=op.f("fk_historico_situacao_solicitacao_id_solicitacoes"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_historico_situacao")),
    )
    op.create_index(
        op.f("ix_historico_situacao_solicitacao_id"),
        "historico_situacao",
        ["solicitacao_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_historico_situacao_solicitacao_id"), table_name="historico_situacao")
    op.drop_table("historico_situacao")
    op.drop_index(op.f("ix_dicionarios_resposta_solicitacao_id"), table_name="dicionarios_resposta")
    op.drop_table("dicionarios_resposta")
    op.drop_index(op.f("ix_arquivos_solicitacao_id"), table_name="arquivos")
    op.drop_table("arquivos")
    op.drop_index(op.f("ix_solicitacoes_situacao"), table_name="solicitacoes")
    op.drop_index(op.f("ix_solicitacoes_servico_codigo"), table_name="solicitacoes")
    op.drop_index(op.f("ix_solicitacoes_segurado_id"), table_name="solicitacoes")
    op.drop_table("solicitacoes")
    op.drop_table("segurados")
    op.execute("DROP SEQUENCE protocolo_seq")
