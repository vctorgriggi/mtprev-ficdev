"""A tabela de auditoria (RF12): uma linha por execução de etapa do agente, do worker ou do
relatório, com quem fez, quanto durou, quanto custou e como terminou.

TODO(parte A): mover `EventoAuditoriaModelo` para `persistencia/modelos.py` (herdando de `Base`)
e gerar a migração com `alembic revision --autogenerate`. Até lá a tabela tem `MetaData` própria:
fora do `Base`, ela não entra no `alembic check` de `tests/test_esquema.py` nem exige migração
num arquivo que é da trilha A.
"""

from datetime import datetime
from decimal import Decimal
from enum import StrEnum

from sqlalchemy import (
    DateTime,
    Enum,
    Index,
    Integer,
    MetaData,
    Numeric,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from plataforma.contratos.enums import TipoAtor
from plataforma.persistencia.modelos import CONVENCAO_NOMES


class StatusEvento(StrEnum):
    OK = "ok"
    ERRO = "erro"
    # Passou do tempo limite: a etapa foi interrompida, não terminou com erro próprio.
    ABORTADO = "abortado"


def _enum[E: StrEnum](tipo: type[E], coluna: str) -> Enum:
    # Mesmo formato de `persistencia/modelos.py`: texto com CHECK, sem tipo nativo do Postgres.
    return Enum(
        tipo,
        name=coluna,
        native_enum=False,
        create_constraint=True,
        length=40,
        values_callable=lambda membros: [m.value for m in membros],
    )


class BaseAuditoria(DeclarativeBase):
    metadata = MetaData(naming_convention=CONVENCAO_NOMES)


class EventoAuditoriaModelo(BaseAuditoria):
    __tablename__ = "auditoria"
    __table_args__ = (Index("ix_auditoria_protocolo_inicio", "protocolo", "inicio"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    # Uma das duas: a solicitação do segurado ou o relatório gerencial que a etapa atendeu.
    protocolo: Mapped[str | None] = mapped_column(String(20))
    relatorio_id: Mapped[int | None] = mapped_column(Integer, index=True)

    etapa: Mapped[str] = mapped_column(String(60))
    ferramenta: Mapped[str | None] = mapped_column(String(80))
    ator: Mapped[TipoAtor] = mapped_column(_enum(TipoAtor, "ator"))
    modelo: Mapped[str | None] = mapped_column(String(60))
    versao_prompt: Mapped[str | None] = mapped_column(String(40))
    # Identificadores dos trechos do acervo que a etapa usou; nunca o texto.
    fontes: Mapped[list[str]] = mapped_column(JSONB, default=list)

    inicio: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    fim: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    duracao_ms: Mapped[int] = mapped_column(Integer)
    tentativa: Mapped[int] = mapped_column(Integer, default=1)
    status: Mapped[StatusEvento] = mapped_column(_enum(StatusEvento, "status"))
    erro: Mapped[str | None] = mapped_column(Text)

    tokens_entrada: Mapped[int | None] = mapped_column(Integer)
    tokens_saida: Mapped[int | None] = mapped_column(Integer)
    custo_usd: Mapped[Decimal | None] = mapped_column(Numeric(10, 6))

    # sha256 do que entrou e saiu: prova qual foi o conteúdo sem guardá-lo aqui.
    hash_entrada: Mapped[str | None] = mapped_column(String(64))
    hash_saida: Mapped[str | None] = mapped_column(String(64))
    # Etapa que não pode rodar duas vezes (ex.: "entrega:<protocolo>:<rodada>").
    chave_idempotencia: Mapped[str | None] = mapped_column(String(120), unique=True)
