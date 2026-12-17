"""Formato dos indicadores para fora: o mesmo `Quadro` serve à tabela, ao gráfico do dashboard e,
no relatório gerencial, à cópia congelada dos números que a minuta comenta."""

from datetime import date, datetime
from enum import StrEnum
from typing import Literal, Self

from pydantic import BaseModel, Field, model_validator

from plataforma.contratos.enums import CodigoServico, SituacaoSolicitacao


class SituacaoAtendimento(StrEnum):
    RESOLVIDO = "resolvido"
    NAO_RESOLVIDO = "nao_resolvido"
    # O registro não diz se resolveu: fica fora do denominador da taxa de resolução.
    NAO_INFORMADO = "nao_informado"


class OrigemSolicitacao(StrEnum):
    # As duas nunca se somam: o histórico é sintético, e os pedidos sumiriam nele.
    HISTORICO = "historico"
    PLATAFORMA = "plataforma"


# rpps_segurados é o único conjunto real (CADPREV). `solicitacoes` tem duas origens, escolhidas no
# filtro: o histórico sintético e os pedidos feitos na plataforma.
ConjuntoDoQuadro = Literal["atendimentos", "solicitacoes", "rpps_segurados"]


class Filtros(BaseModel):
    """Período em meses inteiros: `de` e `ate` contam o mês em que caem. Categoria e situação têm
    um par de campos por conjunto, porque o assunto de um atendimento não é o serviço de uma
    solicitação; cada quadro aplica só o par do seu conjunto."""

    de: date | None = None
    ate: date | None = None
    categoria: str | None = Field(
        default=None, pattern=r"^[a-z0-9_]{1,60}$", description="Assunto do atendimento"
    )
    situacao: SituacaoAtendimento | None = None
    servico: CodigoServico | None = Field(default=None, description="Serviço da solicitação")
    situacao_solicitacao: SituacaoSolicitacao | None = None
    origem: OrigemSolicitacao | None = Field(
        default=None, description="De onde vêm as solicitações; vazia vale `historico`"
    )

    def do_conjunto(self, conjunto: ConjuntoDoQuadro) -> Self:
        """Só o período e o par do conjunto: o quadro não anuncia um recorte que não aplicou."""
        if conjunto == "atendimentos":
            return self.model_copy(
                update={"servico": None, "situacao_solicitacao": None, "origem": None}
            )
        return self.model_copy(
            update={"categoria": None, "situacao": None, "origem": self.origem_das_solicitacoes}
        )

    @property
    def origem_das_solicitacoes(self) -> OrigemSolicitacao:
        return self.origem or OrigemSolicitacao.HISTORICO

    @model_validator(mode="after")
    def _periodo_em_ordem(self) -> Self:
        if self.de and self.ate and self.de > self.ate:
            raise ValueError("de deve vir antes de ate")
        return self


TipoColuna = Literal["mes", "texto", "inteiro", "taxa"]
Valor = str | int | float | None


class Coluna(BaseModel):
    nome: str
    titulo: str
    tipo: TipoColuna


FormaQuadro = Literal["destaque", "detalhe"]


class ResumoQuadro(BaseModel):
    nome: str
    titulo: str
    descricao: str
    usa_filtros: bool
    conjunto: ConjuntoDoQuadro
    forma: FormaQuadro = Field(
        description="destaque: uma linha de números para o topo; detalhe: tabela e gráfico"
    )


class Quadro(ResumoQuadro):
    colunas: list[Coluna]
    # Mês em AAAA-MM-DD (primeiro dia); taxa entre 0 e 1 com 4 casas; nula sem denominador.
    linhas: list[dict[str, Valor]]
    denominador: str
    tratamento: str = Field(description="Como duplicados e dados ausentes entraram na conta")
    filtros: Filtros
    versao_dados: str
    calculado_em: datetime
