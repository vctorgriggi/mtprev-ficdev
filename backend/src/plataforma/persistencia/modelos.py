from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum
from typing import Any

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    CHAR,
    Boolean,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    MetaData,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    false,
    func,
    true,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

from plataforma.contratos.acervo import AcaoAcervo, SituacaoAcervo
from plataforma.contratos.atendimento import Avaliacao, CanalAtendimento, MeioDigital
from plataforma.contratos.camadas import BRONZE, SILVER, FormatoBruto
from plataforma.contratos.enums import (
    Canal,
    CodigoServico,
    DecisaoRelatorio,
    Perfil,
    Plano,
    SituacaoRelatorio,
    SituacaoSegurado,
    SituacaoSolicitacao,
    StatusEvento,
    TipoAtor,
)
from plataforma.contratos.rpps_segurados import GrupoSegurados, MassaRpps, PlanoRpps

CONVENCAO_NOMES = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


def _enum[E: StrEnum](tipo: type[E], coluna: str) -> Enum:
    # O nome vira o do CHECK; sem ele, duas colunas do mesmo enum colidem na tabela.
    return Enum(
        tipo,
        name=coluna,
        native_enum=False,
        create_constraint=True,
        length=40,
        values_callable=lambda membros: [m.value for m in membros],
    )


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=CONVENCAO_NOMES)


class SeguradoModelo(Base):
    __tablename__ = "segurados"

    id: Mapped[int] = mapped_column(primary_key=True)
    matricula: Mapped[str] = mapped_column(String(20), unique=True)
    nome: Mapped[str] = mapped_column(String(200))
    cpf: Mapped[str] = mapped_column(CHAR(11), unique=True)
    data_nascimento: Mapped[date] = mapped_column(Date)
    sexo: Mapped[str] = mapped_column(CHAR(1))
    plano: Mapped[Plano] = mapped_column(_enum(Plano, "plano"))
    situacao: Mapped[SituacaoSegurado] = mapped_column(_enum(SituacaoSegurado, "situacao"))
    orgao_sigla: Mapped[str] = mapped_column(String(30))
    cargo: Mapped[str | None] = mapped_column(String(120))
    municipio: Mapped[str] = mapped_column(String(80))


class SolicitacaoModelo(Base):
    __tablename__ = "solicitacoes"

    id: Mapped[int] = mapped_column(primary_key=True)
    protocolo: Mapped[str] = mapped_column(String(20), unique=True)
    chave_idempotencia: Mapped[str | None] = mapped_column(String(80), unique=True)
    # Dono verificado: só o login da área do segurado grava. O CPF digitado no portal não prova
    # quem é a pessoa e fica à parte, em `cpf_informado`.
    segurado_id: Mapped[int | None] = mapped_column(ForeignKey("segurados.id"), index=True)
    cpf_informado: Mapped[str | None] = mapped_column(CHAR(11))
    servico_codigo: Mapped[CodigoServico] = mapped_column(
        _enum(CodigoServico, "servico_codigo"), index=True
    )
    situacao: Mapped[SituacaoSolicitacao] = mapped_column(
        _enum(SituacaoSolicitacao, "situacao"), index=True
    )
    canal: Mapped[Canal] = mapped_column(_enum(Canal, "canal"))
    texto_original: Mapped[str] = mapped_column(Text)
    # sha256 do código que o cidadão recebe na abertura; a consulta pública pede protocolo e código.
    codigo_acompanhamento_hash: Mapped[str | None] = mapped_column(CHAR(64))
    criada_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    atualizada_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
    # Trava otimista: duas transições concorrentes não passam as duas.
    versao_registro: Mapped[int] = mapped_column(Integer)

    historico: Mapped[list[HistoricoSituacaoModelo]] = relationship(
        back_populates="solicitacao", order_by="HistoricoSituacaoModelo.id"
    )
    arquivos: Mapped[list[ArquivoModelo]] = relationship(order_by="ArquivoModelo.id")
    complementacoes: Mapped[list[ComplementacaoModelo]] = relationship(
        order_by="ComplementacaoModelo.id"
    )

    __mapper_args__ = {"version_id_col": versao_registro}


class HistoricoSituacaoModelo(Base):
    __tablename__ = "historico_situacao"

    id: Mapped[int] = mapped_column(primary_key=True)
    solicitacao_id: Mapped[int] = mapped_column(ForeignKey("solicitacoes.id"), index=True)
    de: Mapped[SituacaoSolicitacao | None] = mapped_column(_enum(SituacaoSolicitacao, "de"))
    para: Mapped[SituacaoSolicitacao] = mapped_column(_enum(SituacaoSolicitacao, "para"))
    ator_tipo: Mapped[TipoAtor] = mapped_column(_enum(TipoAtor, "ator_tipo"))
    ator_id: Mapped[str | None] = mapped_column(String(80))
    perfil: Mapped[Perfil | None] = mapped_column(_enum(Perfil, "perfil"))
    justificativa: Mapped[str | None] = mapped_column(Text)
    em: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    solicitacao: Mapped[SolicitacaoModelo] = relationship(back_populates="historico")


class ArquivoModelo(Base):
    __tablename__ = "arquivos"
    __table_args__ = (UniqueConstraint("solicitacao_id", "sha256"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    solicitacao_id: Mapped[int] = mapped_column(ForeignKey("solicitacoes.id"), index=True)
    sha256: Mapped[str] = mapped_column(CHAR(64))
    nome_original: Mapped[str] = mapped_column(String(255))
    tipo_mime: Mapped[str] = mapped_column(String(100))
    tamanho_bytes: Mapped[int] = mapped_column(Integer)
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    # Vazio: veio na abertura do pedido.
    complementacao_id: Mapped[int | None] = mapped_column(
        ForeignKey("complementacoes.id"), index=True
    )


class ExtracaoAnexoModelo(Base):
    """O que a ingestão leu de um arquivo (RF03), pelo conteúdo: o mesmo original anexado em
    rodadas ou pedidos diferentes é lido uma vez só."""

    __tablename__ = "extracoes_anexo"

    sha256: Mapped[str] = mapped_column(CHAR(64), primary_key=True)
    # Quem leu (motor de OCR, com ou sem transcrição): trocar o leitor lê o arquivo de novo.
    leitor: Mapped[str] = mapped_column(String(200))
    resultado: Mapped[dict[str, Any]] = mapped_column(JSONB)
    criada_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class ComplementacaoModelo(Base):
    """O que o solicitante enviou quando o pedido esperava por ele."""

    __tablename__ = "complementacoes"

    id: Mapped[int] = mapped_column(primary_key=True)
    solicitacao_id: Mapped[int] = mapped_column(ForeignKey("solicitacoes.id"), index=True)
    texto: Mapped[str] = mapped_column(Text)
    # As pendências como o solicitante as viu: a minuta seguinte pode trocá-las.
    pendencias: Mapped[list[str]] = mapped_column(JSONB)
    criada_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    arquivos: Mapped[list[ArquivoModelo]] = relationship(order_by="ArquivoModelo.id")


class DicionarioRespostaModelo(Base):
    __tablename__ = "dicionarios_resposta"
    __table_args__ = (UniqueConstraint("solicitacao_id", "versao"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    solicitacao_id: Mapped[int] = mapped_column(ForeignKey("solicitacoes.id"), index=True)
    versao: Mapped[int] = mapped_column(Integer)
    esquema_versao: Mapped[int] = mapped_column(Integer)
    conteudo: Mapped[dict[str, Any]] = mapped_column(JSONB)
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class AvaliacaoAtendimentoModelo(Base):
    """A nota que o solicitante dá ao atendimento depois da resposta entregue. Uma por solicitação,
    sem troca: a primeira impressão é a que vale para o indicador."""

    __tablename__ = "avaliacoes_atendimento"

    id: Mapped[int] = mapped_column(primary_key=True)
    solicitacao_id: Mapped[int] = mapped_column(ForeignKey("solicitacoes.id"), unique=True)
    nota: Mapped[Avaliacao] = mapped_column(_enum(Avaliacao, "nota"))
    comentario: Mapped[str | None] = mapped_column(Text)
    criada_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class AudioRespostaModelo(Base):
    """Cache da leitura em voz da resposta: a chave junta texto, modelo, voz e instruções, e o
    áudio fica no armazenamento. Resposta editada ou voz trocada gera outra chave."""

    __tablename__ = "audios_resposta"

    id: Mapped[int] = mapped_column(primary_key=True)
    chave: Mapped[str] = mapped_column(CHAR(64), unique=True)
    sha256: Mapped[str] = mapped_column(CHAR(64))
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class UsuarioModelo(Base):
    """Servidor do MTPrev que entra no painel. Um perfil por usuário."""

    __tablename__ = "usuarios"

    id: Mapped[int] = mapped_column(primary_key=True)
    login: Mapped[str] = mapped_column(String(120), unique=True)
    nome: Mapped[str] = mapped_column(String(200))
    perfil: Mapped[Perfil] = mapped_column(_enum(Perfil, "perfil"))
    senha_hash: Mapped[str] = mapped_column(String(255))
    ativo: Mapped[bool] = mapped_column(Boolean, server_default=true())
    # Senha dada pelo admin: até trocar, a API recusa tudo que não seja a troca.
    troca_senha_pendente: Mapped[bool] = mapped_column(Boolean, server_default=false())
    # Criada por `usuarios_demo`: troca de perfil sem novo login, só para outra conta assim.
    demonstracao: Mapped[bool] = mapped_column(Boolean, server_default=false())
    ultimo_acesso_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class SessaoModelo(Base):
    """Sessão do painel. O banco guarda só o hash do token; o token fica no cookie do Next."""

    __tablename__ = "sessoes"

    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"), index=True)
    token_hash: Mapped[str] = mapped_column(CHAR(64), unique=True)
    criada_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    expira_em: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    encerrada_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    usuario: Mapped[UsuarioModelo] = relationship()


class ContaSeguradoModelo(Base):
    """Acesso do segurado à área logada: fora de `usuarios`, para que nenhum token de segurado
    sirva no painel nem o contrário (RF04, isolamento entre usuários)."""

    __tablename__ = "contas_segurado"

    id: Mapped[int] = mapped_column(primary_key=True)
    segurado_id: Mapped[int] = mapped_column(ForeignKey("segurados.id"), unique=True)
    senha_hash: Mapped[str] = mapped_column(String(255))
    ativo: Mapped[bool] = mapped_column(Boolean, server_default=true())
    ultimo_acesso_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    segurado: Mapped[SeguradoModelo] = relationship()


class SessaoSeguradoModelo(Base):
    __tablename__ = "sessoes_segurado"

    id: Mapped[int] = mapped_column(primary_key=True)
    conta_id: Mapped[int] = mapped_column(ForeignKey("contas_segurado.id"), index=True)
    token_hash: Mapped[str] = mapped_column(CHAR(64), unique=True)
    criada_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    expira_em: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    encerrada_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    conta: Mapped[ContaSeguradoModelo] = relationship()


class TentativaFalhaModelo(Base):
    __tablename__ = "tentativas_falhas"

    id: Mapped[int] = mapped_column(primary_key=True)
    chave: Mapped[str] = mapped_column(String(160), index=True)
    em: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


DIMENSOES_EMBEDDING = 1536


class AcervoDocumentoModelo(Base):
    """Estado de cada documento do manifesto no índice. O arquivo fica no volume, fora do git."""

    __tablename__ = "acervo_documentos"

    id: Mapped[int] = mapped_column(primary_key=True)
    identificador: Mapped[str] = mapped_column(String(20), unique=True)
    situacao: Mapped[SituacaoAcervo] = mapped_column(_enum(SituacaoAcervo, "situacao"))
    motivo: Mapped[str | None] = mapped_column(Text)
    # Do texto extraído, não do arquivo: mudança de recorte ou de extração também reindexa.
    sha256_texto: Mapped[str | None] = mapped_column(CHAR(64))
    paginas: Mapped[int] = mapped_column(Integer, server_default="0")
    trechos: Mapped[int] = mapped_column(Integer, server_default="0")
    modelo_embedding: Mapped[str | None] = mapped_column(String(80))
    parametros: Mapped[str | None] = mapped_column(String(80))
    coletado_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    indexado_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Suspenso pelo curador: some da busca na hora e volta sem gastar embeddings.
    suspenso: Mapped[bool] = mapped_column(Boolean, server_default=false())
    # Pedido do painel na fila do worker; outro só entra quando este termina ou envelhece.
    atualizacao_pedida_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class AcervoTrechoModelo(Base):
    __tablename__ = "acervo_trechos"
    __table_args__ = (
        UniqueConstraint("documento_id", "ordem"),
        Index(
            "ix_acervo_trechos_embedding",
            "embedding",
            postgresql_using="hnsw",
            postgresql_ops={"embedding": "vector_cosine_ops"},
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    documento_id: Mapped[int] = mapped_column(
        ForeignKey("acervo_documentos.id", ondelete="CASCADE"), index=True
    )
    ordem: Mapped[int] = mapped_column(Integer)
    pagina: Mapped[int | None] = mapped_column(Integer)
    secao: Mapped[str | None] = mapped_column(Text)
    texto: Mapped[str] = mapped_column(Text)
    embedding: Mapped[list[float]] = mapped_column(Vector(DIMENSOES_EMBEDDING))

    documento: Mapped[AcervoDocumentoModelo] = relationship()


class AcervoEventoModelo(Base):
    """O que o curador fez no painel e o que o worker respondeu: a trilha de cada documento."""

    __tablename__ = "acervo_eventos"

    id: Mapped[int] = mapped_column(primary_key=True)
    documento_id: Mapped[int] = mapped_column(ForeignKey("acervo_documentos.id"), index=True)
    acao: Mapped[AcaoAcervo] = mapped_column(_enum(AcaoAcervo, "acao"))
    detalhe: Mapped[str | None] = mapped_column(Text)
    # Vazio quando quem fez foi o worker.
    usuario_id: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id"))
    em: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    usuario: Mapped[UsuarioModelo | None] = relationship()


class LoteBronzeModelo(Base):
    """Um arquivo carregado. O sha do conteúdo torna a carga idempotente: o mesmo arquivo não
    entra duas vezes."""

    __tablename__ = "lotes"
    __table_args__ = (UniqueConstraint("conjunto", "sha256"), {"schema": BRONZE})

    id: Mapped[int] = mapped_column(primary_key=True)
    conjunto: Mapped[str] = mapped_column(String(40))
    origem: Mapped[str] = mapped_column(String(255))
    formato: Mapped[FormatoBruto] = mapped_column(_enum(FormatoBruto, "formato"))
    sha256: Mapped[str] = mapped_column(CHAR(64))
    linhas: Mapped[int] = mapped_column(Integer)
    carregado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class RegistroBronzeModelo(Base):
    """Uma linha do arquivo, como chegou: texto, sem parse. Nunca é alterada nem apagada."""

    __tablename__ = "registros"
    __table_args__ = (UniqueConstraint("lote_id", "linha"), {"schema": BRONZE})

    id: Mapped[int] = mapped_column(primary_key=True)
    lote_id: Mapped[int] = mapped_column(ForeignKey(f"{BRONZE}.lotes.id"), index=True)
    linha: Mapped[int] = mapped_column(Integer)
    conteudo: Mapped[str] = mapped_column(Text)


class RejeitadoModelo(Base):
    """Quarentena: o registro bronze que não passou para a silver, e por quê."""

    __tablename__ = "rejeitados"
    __table_args__ = {"schema": SILVER}

    id: Mapped[int] = mapped_column(primary_key=True)
    registro_id: Mapped[int] = mapped_column(ForeignKey(f"{BRONZE}.registros.id"), unique=True)
    conjunto: Mapped[str] = mapped_column(String(40), index=True)
    motivo: Mapped[str] = mapped_column(Text)
    em: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class SilverModelo(Base):
    """Tabela silver de um conjunto: as colunas do contrato, mais o registro bronze de origem."""

    __abstract__ = True

    id: Mapped[int] = mapped_column(primary_key=True)
    registro_id: Mapped[int] = mapped_column(ForeignKey(f"{BRONZE}.registros.id"), unique=True)


class AtendimentoSilverModelo(SilverModelo):
    """`contratos.atendimento.Atendimento` validado."""

    __tablename__ = "atendimentos"
    __table_args__ = {"schema": SILVER}

    identificador: Mapped[str] = mapped_column(String(20), unique=True)
    data: Mapped[date] = mapped_column(Date, index=True)
    canal: Mapped[CanalAtendimento] = mapped_column(_enum(CanalAtendimento, "canal"))
    meio_digital: Mapped[MeioDigital | None] = mapped_column(_enum(MeioDigital, "meio_digital"))
    assunto: Mapped[str] = mapped_column(String(60))
    resolvido: Mapped[bool | None] = mapped_column(Boolean)
    avaliacao: Mapped[Avaliacao | None] = mapped_column(_enum(Avaliacao, "avaliacao"))


class SolicitacaoSilverModelo(SilverModelo):
    """`contratos.registro_solicitacao.RegistroSolicitacao` validado."""

    __tablename__ = "solicitacoes"
    __table_args__ = {"schema": SILVER}

    protocolo: Mapped[str] = mapped_column(String(20), unique=True)
    servico: Mapped[CodigoServico] = mapped_column(_enum(CodigoServico, "servico"))
    canal: Mapped[Canal] = mapped_column(_enum(Canal, "canal"))
    recebida_em: Mapped[date] = mapped_column(Date, index=True)
    situacao: Mapped[SituacaoSolicitacao] = mapped_column(_enum(SituacaoSolicitacao, "situacao"))
    concluida_em: Mapped[date | None] = mapped_column(Date)
    complementacoes: Mapped[int] = mapped_column(Integer)
    reprovacoes: Mapped[int] = mapped_column(Integer)


class PedidoSilverModelo(SilverModelo):
    """`contratos.registro_pedido.RegistroPedido` validado: uma linha por versão do pedido."""

    __tablename__ = "pedidos"
    __table_args__ = (
        Index("ix_pedidos_protocolo_versao", "protocolo", "versao"),
        {"schema": SILVER},
    )

    identificador: Mapped[str] = mapped_column(String(40), unique=True)
    protocolo: Mapped[str] = mapped_column(String(20))
    versao: Mapped[int] = mapped_column(Integer)
    servico: Mapped[CodigoServico] = mapped_column(_enum(CodigoServico, "servico"))
    canal: Mapped[Canal] = mapped_column(_enum(Canal, "canal"))
    recebida_em: Mapped[date] = mapped_column(Date)
    situacao: Mapped[SituacaoSolicitacao] = mapped_column(_enum(SituacaoSolicitacao, "situacao"))
    concluida_em: Mapped[date | None] = mapped_column(Date)
    complementacoes: Mapped[int] = mapped_column(Integer)
    reprovacoes: Mapped[int] = mapped_column(Integer)


class RppsSeguradosSilverModelo(SilverModelo):
    """`contratos.rpps_segurados.RegistroRppsSegurados` validado: dado público real (CADPREV)."""

    __tablename__ = "rpps_segurados"
    __table_args__ = {"schema": SILVER}

    identificador: Mapped[str] = mapped_column(CHAR(24), unique=True)
    exercicio: Mapped[int] = mapped_column(Integer, index=True)
    enviado_em: Mapped[date] = mapped_column(Date)
    plano: Mapped[PlanoRpps] = mapped_column(_enum(PlanoRpps, "plano"))
    massa: Mapped[MassaRpps] = mapped_column(_enum(MassaRpps, "massa"))
    orgao_cnpj: Mapped[str] = mapped_column(CHAR(14))
    orgao: Mapped[str] = mapped_column(String(200))
    grupo: Mapped[GrupoSegurados] = mapped_column(_enum(GrupoSegurados, "grupo"))
    categoria: Mapped[str] = mapped_column(String(120))
    quantidade_masculina: Mapped[int] = mapped_column(Integer)
    quantidade_feminina: Mapped[int] = mapped_column(Integer)


class EventoAuditoriaModelo(Base):
    """Trilha de auditoria (RF12): uma linha por execução de etapa do agente, do worker ou do
    relatório, com quem fez, quanto durou, quanto custou e como terminou."""

    __tablename__ = "auditoria"
    __table_args__ = (Index("ix_auditoria_protocolo_inicio", "protocolo", "inicio"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    # Uma das duas: a solicitação do segurado ou o relatório gerencial que a etapa atendeu.
    protocolo: Mapped[str | None] = mapped_column(String(20))
    relatorio_id: Mapped[int | None] = mapped_column(Integer, index=True)

    etapa: Mapped[str] = mapped_column(String(60))
    ferramenta: Mapped[str | None] = mapped_column(String(80))
    ator: Mapped[TipoAtor] = mapped_column(_enum(TipoAtor, "ator"))
    # O login do servidor quando o ator é humano: quem decidiu ou reescreveu.
    responsavel: Mapped[str | None] = mapped_column(String(80))
    modelo: Mapped[str | None] = mapped_column(String(60))
    versao_prompt: Mapped[str | None] = mapped_column(String(40))
    # Identificadores dos documentos do acervo que a etapa usou; nunca o texto.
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
    # O que a etapa fez, em dados curtos que o código monta e mascara, para a ficha mostrar o
    # agente trabalhando. Do texto do modelo, só a busca que ele fez no acervo.
    resumo: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    # Etapa que não pode rodar duas vezes (ex.: "entrega:<protocolo>:<rodada>").
    chave_idempotencia: Mapped[str | None] = mapped_column(String(120), unique=True)


class RelatorioModelo(Base):
    """Relatório gerencial (RF08, RF09): os indicadores congelados no momento da geração e a
    situação na fila do analista de gestão. O texto vive nas versões."""

    __tablename__ = "relatorios"

    id: Mapped[int] = mapped_column(primary_key=True)
    situacao: Mapped[SituacaoRelatorio] = mapped_column(
        _enum(SituacaoRelatorio, "situacao"), index=True
    )
    # `indicadores.esquemas.Filtros` e a lista de `Quadro` usados, como saíram da gold.
    filtros: Mapped[dict[str, Any]] = mapped_column(JSONB)
    indicadores: Mapped[list[dict[str, Any]]] = mapped_column(JSONB)
    versao_dados: Mapped[str] = mapped_column(String(120))
    criado_por_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"))
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    atualizado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    criado_por: Mapped[UsuarioModelo] = relationship(lazy="selectin")
    versoes: Mapped[list[RelatorioVersaoModelo]] = relationship(
        order_by="RelatorioVersaoModelo.numero", lazy="selectin"
    )
    revisoes: Mapped[list[RelatorioRevisaoModelo]] = relationship(
        order_by="RelatorioRevisaoModelo.id", lazy="selectin"
    )


class RelatorioVersaoModelo(Base):
    """Cada texto do relatório: o do modelo e cada edição humana, sem apagar o anterior."""

    __tablename__ = "relatorios_versoes"
    __table_args__ = (UniqueConstraint("relatorio_id", "numero"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    relatorio_id: Mapped[int] = mapped_column(ForeignKey("relatorios.id"), index=True)
    numero: Mapped[int] = mapped_column(Integer)
    texto: Mapped[str] = mapped_column(Text)
    autor: Mapped[TipoAtor] = mapped_column(_enum(TipoAtor, "autor"))
    # Quem editou, quando o autor é humano.
    usuario_id: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id"))
    modelo: Mapped[str | None] = mapped_column(String(60))
    versao_prompt: Mapped[str | None] = mapped_column(String(40))
    # Número sem origem nos indicadores e afirmação de causa: o revisor vê antes de decidir.
    alertas: Mapped[list[str]] = mapped_column(JSONB, default=list)
    criada_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    usuario: Mapped[UsuarioModelo | None] = relationship(lazy="selectin")


class RelatorioRevisaoModelo(Base):
    """A decisão do revisor (RF09): quem, quando, sobre qual versão e por quê."""

    __tablename__ = "relatorios_revisoes"

    id: Mapped[int] = mapped_column(primary_key=True)
    relatorio_id: Mapped[int] = mapped_column(ForeignKey("relatorios.id"), index=True)
    versao: Mapped[int] = mapped_column(Integer)
    revisor_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"))
    decisao: Mapped[DecisaoRelatorio] = mapped_column(_enum(DecisaoRelatorio, "decisao"))
    justificativa: Mapped[str | None] = mapped_column(Text)
    em: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    revisor: Mapped[UsuarioModelo] = relationship(lazy="selectin")
