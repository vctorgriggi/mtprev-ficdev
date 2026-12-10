"""Quem redige a minuta (RF08): o modelo recebe só os quadros calculados, sem ferramentas e sem
acesso ao banco. O resto do relatório não depende de qual modelo é; os testes usam um falso."""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from pydantic import BaseModel, Field

from plataforma.agente.contratos import Metricas
from plataforma.agente.modelo import chave_da_openai, executar, instrucoes
from plataforma.config import Esforco, configuracao
from plataforma.indicadores.esquemas import Filtros, Quadro

TEXTO_MAX = 8000


class EntradaMinuta(BaseModel):
    filtros: Filtros
    versao_dados: str
    quadros: list[Quadro]
    # A justificativa de quem pediu correção ou reprovou: o que o texto novo precisa resolver.
    observacao_do_revisor: str | None = None
    # O que a barreira recusou na tentativa anterior.
    revisar: list[str] = Field(default_factory=list)


class Minuta(BaseModel):
    texto: str = Field(min_length=1, max_length=TEXTO_MAX)


@dataclass
class Redigida:
    minuta: Minuta
    metricas: Metricas


Redator = Callable[[EntradaMinuta], Awaitable[Redigida]]


def criar_redator(modelo: str, esforco: Esforco | None = None) -> Redator:
    chave_da_openai()

    async def redigir(entrada: EntradaMinuta) -> Redigida:
        minuta, metricas = await executar(
            modelo=modelo,
            esforco=esforco,
            instrucoes=instrucoes("relatorio"),
            ferramentas=[],
            esquema=Minuta,
            mensagem=entrada.model_dump_json(indent=2),
        )
        return Redigida(minuta=minuta, metricas=metricas)

    return redigir


def redator_configurado() -> Redator:
    cfg = configuracao()
    return criar_redator(cfg.modelo_agente, cfg.esforco_agente)
