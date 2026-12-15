"""O que entra no modelo e o que ele devolve. A saída é proposta: o código confere e decide."""

from collections.abc import Awaitable, Callable
from contextvars import ContextVar
from dataclasses import dataclass, field
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from plataforma.contratos.enums import Canal, CodigoServico
from plataforma.contratos.orientacao import TurnoConversa
from plataforma.nucleo.barreira import Evidencia


class ServicoListado(BaseModel):
    codigo: CodigoServico
    nome: str


class ComplementacaoEnviada(BaseModel):
    """Resposta do solicitante às pendências; os arquivos só contam, o conteúdo vem da extração."""

    pendencias_pedidas: list[str]
    texto: str
    arquivos_enviados: int


class AnexoExtraidoEntrada(BaseModel):
    """Conteúdo extraído de um anexo pela ingestão, já mascarado contra dados pessoais."""

    arquivo_sha256: str
    nome_original: str
    tipo_mime: str
    complementacao_id: int | None = None
    sucesso: bool
    metodo: str
    conteudo_mascarado: str = ""
    erro: str | None = None
    inconsistencias: list[str] = Field(default_factory=list)


class CorrecaoPedida(BaseModel):
    """O revisor devolveu a minuta anterior: o que ela dizia e o que ele pediu para corrigir."""

    minuta_anterior: str | None
    pedido_do_revisor: str


class Entrada(BaseModel):
    """Dados minimizados: sem CPF, sem contato, sem dado funcional."""

    protocolo: str
    servico_escolhido: CodigoServico
    canal: Canal
    texto_do_solicitante: str
    complementacoes: list[ComplementacaoEnviada] = []
    anexos_extraidos: list[AnexoExtraidoEntrada] = Field(default_factory=list)
    correcao: CorrecaoPedida | None = None
    ficha_do_servico: str | None
    servicos: list[ServicoListado]
    # Segunda tentativa: o que a barreira achou na proposta anterior a este mesmo pedido.
    revisar: list[str] = Field(default_factory=list)


# Sem valor padrão: a saída estruturada estrita da OpenAI exige todo campo presente.
class CampoInformado(BaseModel):
    model_config = ConfigDict(extra="forbid")

    nome: str = Field(description="snake_case, como vinculo_com_falecido")
    valor: str
    trecho: str = Field(description="Cópia literal do texto do solicitante que mostra o valor")


class TrechoCitado(BaseModel):
    model_config = ConfigDict(extra="forbid")

    documento_id: str = Field(description="Um dos MTPREV-DOC-NN devolvidos pelas ferramentas")
    trecho: str = Field(description="Cópia literal de um texto devolvido pelas ferramentas")


class Proposta(BaseModel):
    model_config = ConfigDict(extra="forbid")

    categoria: CodigoServico = Field(description="O serviço de que o pedido trata de fato")
    tipo_pedido: Literal["informacao", "requerimento"]
    campos: list[CampoInformado]
    pendencias: list[str] = Field(description="O que falta para o requerimento andar")
    conclusao: str
    fundamentos: list[str]
    fontes: list[TrechoCitado]
    minuta: str | None = Field(description="null quando não há base para responder")


@dataclass(frozen=True)
class Metricas:
    modelo: str
    esforco: str | None
    duracao_s: float
    tokens_entrada: int
    tokens_cache: int
    tokens_saida: int
    tokens_raciocinio: int
    # Começo do sha256 das instruções: a auditoria (RF12) diz com qual prompt o modelo rodou.
    versao_prompt: str | None = None


@dataclass
class ChamadaFerramenta:
    """Uma chamada de ferramenta que o modelo escolheu fazer; vira um evento da auditoria."""

    nome: str
    argumentos: dict[str, str]
    inicio: datetime
    fim: datetime
    # Os documentos do acervo que a devolução trouxe; nunca o texto.
    fontes: list[str] = field(default_factory=list)
    erro: str | None = None


# Quem quer saber de cada chamada assim que ela termina (a auditoria ao vivo do worker). Contexto,
# e não argumento, para o proponente seguir com a mesma assinatura nos testes e no placar.
ANOTAR_CHAMADA: ContextVar[Callable[[ChamadaFerramenta], None] | None] = ContextVar(
    "anotar_chamada", default=None
)


@dataclass
class Proposicao:
    proposta: Proposta
    # O que as ferramentas devolveram durante a execução: a barreira só aceita o que está aqui.
    evidencias: list[Evidencia] = field(default_factory=list)
    metricas: Metricas | None = None
    chamadas: list[ChamadaFerramenta] = field(default_factory=list)


Proponente = Callable[[Entrada], Awaitable[Proposicao]]


class Consulta(BaseModel):
    """A pergunta do chatbot, já mascarada: sem CPF, contato nem número de documento."""

    pergunta: str
    historico: list[TurnoConversa]
    servicos: list[ServicoListado]
    # Segunda tentativa: o que a barreira achou na resposta anterior a esta mesma pergunta.
    revisar: list[str] = Field(default_factory=list)


class Orientacao(BaseModel):
    model_config = ConfigDict(extra="forbid")

    assunto: Literal["orientacao", "esclarecimento", "andamento", "pedido", "fora_do_escopo"]
    servico: CodigoServico | None = Field(description="O serviço de que a pergunta trata, se algum")
    resposta: str | None = Field(
        description=(
            "null quando os documentos não sustentam a resposta; no esclarecimento, a pergunta"
        )
    )
    fontes: list[TrechoCitado]


@dataclass
class Orientada:
    orientacao: Orientacao
    evidencias: list[Evidencia] = field(default_factory=list)
    metricas: Metricas | None = None


Orientador = Callable[[Consulta], Awaitable[Orientada]]
