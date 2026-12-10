"""Formato dos indicadores para fora: o mesmo `Quadro` serve à tabela, ao gráfico do dashboard e,
no relatório gerencial, à cópia congelada dos números que a minuta comenta.

TODO(parte A): ao registrar a rota no `app.py`, estes esquemas entram no `openapi.json`.
"""

from datetime import date, datetime
from enum import StrEnum
from typing import Literal, Self

from pydantic import BaseModel, Field, model_validator


class SituacaoAtendimento(StrEnum):
    RESOLVIDO = "resolvido"
    NAO_RESOLVIDO = "nao_resolvido"
    # O registro não diz se resolveu: fica fora do denominador da taxa de resolução.
    NAO_INFORMADO = "nao_informado"


class Filtros(BaseModel):
    """Período em meses inteiros: `de` e `ate` contam o mês em que caem."""

    de: date | None = None
    ate: date | None = None
    categoria: str | None = Field(
        default=None, pattern=r"^[a-z0-9_]{1,60}$", description="Assunto do atendimento"
    )
    situacao: SituacaoAtendimento | None = None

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


class ResumoQuadro(BaseModel):
    nome: str
    titulo: str
    descricao: str
    usa_filtros: bool


class Quadro(ResumoQuadro):
    colunas: list[Coluna]
    # Mês em AAAA-MM-DD (primeiro dia); taxa entre 0 e 1 com 4 casas; nula sem denominador.
    linhas: list[dict[str, Valor]]
    denominador: str
    tratamento: str = Field(description="Como duplicados e dados ausentes entraram na conta")
    filtros: Filtros
    versao_dados: str
    calculado_em: datetime
