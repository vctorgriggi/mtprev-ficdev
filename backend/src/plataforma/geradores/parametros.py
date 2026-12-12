from datetime import date
from enum import StrEnum
from functools import cache
from pathlib import Path
from typing import Self

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator

from plataforma.config import configuracao
from plataforma.contratos.atendimento import Avaliacao, CanalAtendimento, MeioDigital
from plataforma.contratos.enums import (
    Canal,
    CodigoServico,
    Plano,
    SituacaoSegurado,
    SituacaoSolicitacao,
)


class _Modelo(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Carreira(StrEnum):
    PROFESSOR_EDUCACAO_BASICA = "professor_educacao_basica"
    DEMAIS_SERVIDORES = "demais_servidores"
    MAGISTRADO_MEMBRO = "magistrado_membro"
    PROFESSOR_ENSINO_SUPERIOR = "professor_ensino_superior"


class Faixas(_Modelo):
    faixas: list[tuple[int, int]]
    previdenciario: list[int]
    financeiro: list[int]
    militar: list[int]

    @model_validator(mode="after")
    def _um_peso_por_faixa(self) -> Self:
        for plano in Plano:
            if len(self.de(plano)) != len(self.faixas):
                raise ValueError(f"{plano}: um peso por faixa")
        return self

    def de(self, plano: Plano) -> list[int]:
        pesos: list[int] = getattr(self, plano.value)
        return pesos


class Nomes(_Modelo):
    femininos: list[str] = Field(min_length=1)
    masculinos: list[str] = Field(min_length=1)
    sobrenomes: list[str] = Field(min_length=2)


class Municipio(_Modelo):
    nome: str
    ibge: int
    pop: int


class Defeitos(_Modelo):
    duplicado: float = Field(ge=0, le=1)
    invalido: float = Field(ge=0, le=1)


class ParametrosAtendimentos(_Modelo):
    trimestres: dict[str, dict[CanalAtendimento, int]]
    peso_mes: dict[str, float]
    meio_digital: dict[MeioDigital, float]
    assunto: dict[CanalAtendimento, dict[str, float]]
    resolvido: dict[CanalAtendimento, float]
    avaliou: dict[CanalAtendimento, float]
    satisfeito: dict[CanalAtendimento, float]
    otimo_entre_satisfeitos: float = Field(ge=0, le=1)
    insatisfeito: dict[Avaliacao, float]
    defeitos: Defeitos


class Desvio(_Modelo):
    chance: float = Field(ge=0, le=1)
    dias: int = Field(ge=0)


class ParametrosSolicitacoes(_Modelo):
    inicio: date
    corte: date
    por_ano: dict[int, dict[CodigoServico, int]]
    canal: dict[Canal, float]
    mediana_dias: dict[CodigoServico, int]
    espalhamento: float = Field(gt=0)
    complementacao: Desvio
    reprovacao: Desvio
    em_aberto: dict[SituacaoSolicitacao, float]
    defeitos: Defeitos

    @model_validator(mode="after")
    def _coerentes(self) -> Self:
        if self.inicio >= self.corte:
            raise ValueError("inicio precisa vir antes de corte")
        servicos = {s for por_servico in self.por_ano.values() for s in por_servico}
        if not servicos <= set(self.mediana_dias):
            raise ValueError("todo serviço de por_ano precisa de mediana_dias")
        terminais = {SituacaoSolicitacao.RESPONDIDA, SituacaoSolicitacao.AGUARDANDO_COMPLEMENTACAO}
        if terminais & set(self.em_aberto):
            raise ValueError("em_aberto é de quem não respondeu nem espera complementação")
        return self


class Parametros(_Modelo):
    semente: int
    prefixo_matricula: str = Field(pattern=r"^[A-Z]+-$")
    nomes: Nomes
    data_base: date
    massa: dict[Plano, dict[SituacaoSegurado, int]]
    prob_feminino: dict[Plano, dict[SituacaoSegurado, float]]
    idade: dict[SituacaoSegurado, Faixas]
    carreira_civil: dict[Carreira, int]
    poder_civil: dict[str, int]
    orgao_executivo: dict[str, int]
    orgao_militar: dict[str, int]
    cargos: dict[str, list[str]]
    cargo_membro: dict[str, str]
    atendimentos: ParametrosAtendimentos
    solicitacoes: ParametrosSolicitacoes
    municipios: list[Municipio] = Field(min_length=1)

    @model_validator(mode="after")
    def _referencias_existem(self) -> Self:
        if "administracao" not in self.cargos:
            raise ValueError("cargos precisa de 'administracao', o padrão de quem não está lá")
        if not set(self.cargo_membro) <= set(self.poder_civil):
            raise ValueError("cargo_membro só para Poder que está em poder_civil")
        if not set(self.orgao_militar) <= set(self.cargos):
            raise ValueError("todo órgão militar precisa de cargos")
        return self


def ler(caminho: Path) -> Parametros:
    return Parametros.model_validate(yaml.safe_load(caminho.read_text(encoding="utf-8")))


@cache
def parametros() -> Parametros:
    return ler(configuracao().geradores_dir / "parametros.yaml")
