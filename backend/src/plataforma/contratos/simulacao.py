"""Simulador de aposentadoria do portal: os parâmetros de `dominio/mtprev/regras/`, o que o
cidadão informa e o que volta. Nenhum dado pessoal além de datas e tempos; nada é gravado."""

from datetime import date
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class Sexo(StrEnum):
    HOMEM = "homem"
    MULHER = "mulher"


class Categoria(StrEnum):
    GERAL = "geral"
    PROFESSOR = "professor"
    POLICIAL = "policial"


class Bloco(StrEnum):
    TRANSICAO = "transicao"
    GERAL = "geral"


class PorSexo(BaseModel):
    model_config = ConfigDict(extra="forbid")

    homem: float
    mulher: float

    def de(self, sexo: Sexo) -> float:
        return self.homem if sexo is Sexo.HOMEM else self.mulher


class IdadeAte(PorSexo):
    """Idade mínima que valia até o fim de `ano`; a virada de ano é a única fronteira, para que
    dentro de um ano civil toda exigência fique parada."""

    ano: int


class Pontos(BaseModel):
    model_config = ConfigDict(extra="forbid")

    base_2019: PorSexo
    limite: PorSexo


class ProventoDaRegra(BaseModel):
    """`ingresso`: integral para quem entrou até a data de integralidade; `ingresso_e_idade`: e
    ainda com `idade_integral`. Fora disso, `percentual` sobre a `media`."""

    model_config = ConfigDict(extra="forbid")

    integral: Literal["sempre", "ingresso", "ingresso_e_idade", "nunca"]
    idade_integral: PorSexo | None = None
    media: Literal["maiores_80", "todas"] | None = None
    percentual: Literal["base_mais_acrescimo", "cem"] | None = None

    @model_validator(mode="after")
    def _coerente(self) -> ProventoDaRegra:
        if (self.integral == "ingresso_e_idade") != (self.idade_integral is not None):
            raise ValueError("idade_integral só com integral: ingresso_e_idade")
        if self.integral != "sempre" and (self.media is None or self.percentual is None):
            raise ValueError("sem integral garantida, diga a média e o percentual")
        return self


class DivergenciaDaRegra(BaseModel):
    """O valor que outra fonte usa no lugar do da regra; o simulador calcula os dois."""

    model_config = ConfigDict(extra="forbid")

    sexo: Sexo | None = None
    idade: float | None = None
    pontos_limite: float | None = None
    descricao: str
    fonte: str

    @model_validator(mode="after")
    def _diz_o_que_muda(self) -> DivergenciaDaRegra:
        if self.idade is None and self.pontos_limite is None:
            raise ValueError("a divergência troca a idade ou o limite de pontos")
        return self


class RegraAposentadoria(BaseModel):
    model_config = ConfigDict(extra="forbid")

    codigo: str
    nome: str
    fundamento: str
    bloco: Bloco
    categorias: list[Categoria] = Field(min_length=1)
    tempo: Literal["contribuicao", "magisterio"]
    idade: PorSexo
    idade_ate: IdadeAte | None = None
    contribuicao: PorSexo
    servico_publico: float = 0
    cargo: float = 0
    atividade: PorSexo | None = Field(
        default=None, description="Tempo de atividade estritamente policial"
    )
    pedagio: float | None = Field(
        default=None, description="Fração do tempo que faltava no corte, somada ao exigido"
    )
    carreira_ate_o_corte: bool = False
    pontos: Pontos | None = None
    provento: ProventoDaRegra
    divergencias: list[DivergenciaDaRegra] = Field(default_factory=list)

    @model_validator(mode="after")
    def _uma_divergencia_por_sexo(self) -> RegraAposentadoria:
        # O simulador compara duas fontes; uma segunda divergência pediria combinar variantes.
        for sexo in Sexo:
            if sum(d.sexo in (None, sexo) for d in self.divergencias) > 1:
                raise ValueError(f"mais de uma divergência para {sexo.value}")
        return self


class Criterio(BaseModel):
    model_config = ConfigDict(extra="forbid")

    descricao: str
    fonte: str


class CriteriosDoCorte(BaseModel):
    model_config = ConfigDict(extra="forbid")

    mtprev: Criterio
    filiacao: Criterio
    dia_anterior: Criterio


class DatasDasRegras(BaseModel):
    model_config = ConfigDict(extra="forbid")

    corte: date
    corte_dia_anterior: date
    integralidade: date


class Calculo(BaseModel):
    model_config = ConfigDict(extra="forbid")

    percentual_base: int
    acrescimo_por_ano: int
    anos_sem_acrescimo: int


class ParametrosAposentadoria(BaseModel):
    model_config = ConfigDict(extra="forbid")

    versao: int
    datas: DatasDasRegras
    calculo: Calculo
    compulsoria: int
    criterios_do_corte: CriteriosDoCorte
    regras: list[RegraAposentadoria] = Field(min_length=1)

    @model_validator(mode="after")
    def _codigos_unicos(self) -> ParametrosAposentadoria:
        codigos = [r.codigo for r in self.regras]
        if len(codigos) != len(set(codigos)):
            raise ValueError("código de regra repetido")
        return self


# --- O que o cidadão informa -------------------------------------------------------------


class Duracao(BaseModel):
    model_config = ConfigDict(extra="forbid")

    anos: int = Field(ge=0, le=60)
    meses: int = Field(ge=0, le=11)


class PedidoSimulacao(BaseModel):
    """Contribui sem parar desde o ingresso no serviço público e segue no cargo atual: é o que o
    simulador supõe para projetar as datas."""

    model_config = ConfigDict(extra="forbid")

    nascimento: date
    sexo: Sexo
    categoria: Categoria
    ingresso_servico_publico: date = Field(description="Primeiro cargo público, em qualquer ente")
    ingresso_estado: date | None = Field(
        default=None,
        description="Posse no Estado de MT, se veio de outro ente; sem ela, vale o ingresso",
    )
    ingresso_cargo: date = Field(description="No cargo (ou carreira policial) atual")
    contribuicao_anterior: Duracao = Field(
        description="Contribuição antes do serviço público (INSS e outros regimes)"
    )
    tempo_especifico_anterior: Duracao = Field(
        default_factory=lambda: Duracao(anos=0, meses=0),
        description="Magistério ou atividade policial antes do cargo atual",
    )

    @model_validator(mode="after")
    def _ordem_das_datas(self) -> PedidoSimulacao:
        estado = self.ingresso_estado or self.ingresso_servico_publico
        if self.ingresso_servico_publico <= self.nascimento:
            raise ValueError("o ingresso no serviço público vem depois do nascimento")
        if estado < self.ingresso_servico_publico:
            raise ValueError("a posse no Estado não vem antes do ingresso no serviço público")
        if self.ingresso_cargo < estado:
            raise ValueError("o cargo atual não começa antes da posse no Estado")
        return self


# --- O que volta -------------------------------------------------------------------------


TipoRequisito = Literal[
    "idade",
    "contribuicao",
    "magisterio",
    "atividade_policial",
    "servico_publico",
    "cargo",
    "pontos",
]


class Requisito(BaseModel):
    tipo: TipoRequisito
    exigido: float = Field(description="Em anos, ou em pontos; inclui o pedágio")
    pedagio: float | None = Field(default=None, description="A parte do exigido que é pedágio")
    atual: float = Field(description="Na data da simulação")
    cumprido: bool


class Provento(BaseModel):
    integral: bool = Field(description="Remuneração do cargo, com paridade")
    percentual: int | None = None
    media: Literal["maiores_80", "todas"] | None = None


class Divergencia(BaseModel):
    descricao: str
    fonte: str
    cumpre_em: date | None


class ResultadoRegra(BaseModel):
    codigo: str
    nome: str
    fundamento: str
    cumpre_hoje: bool
    cumpre_em: date | None = Field(
        description="Primeira data; None se não chega antes da compulsória"
    )
    requisitos: list[Requisito]
    provento: Provento | None = Field(description="Na data em que cumpre")
    divergencias: list[Divergencia]


class Leitura(BaseModel):
    criterios: list[Criterio] = Field(min_length=1)
    bloco: Bloco
    regras: list[ResultadoRegra]
    melhor_hoje: str | None = Field(
        description="Código da regra mais vantajosa entre as que já cumpre"
    )
    mais_proxima: str | None = Field(description="Sem nenhuma cumprida hoje, a que cumpre primeiro")


class Simulacao(BaseModel):
    referencia: date
    compulsoria_em: date
    leituras: list[Leitura] = Field(min_length=1, description="A primeira é a do MTPrev")
    conflito_de_fontes: bool = Field(
        description="As leituras divergem, ou a outra fonte muda a melhor regra ou a próxima data"
    )
