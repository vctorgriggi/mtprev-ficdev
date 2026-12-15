"""Formato de um evento para fora: rota do painel e exportação JSONL."""

from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict

from plataforma.contratos.enums import StatusEvento, TipoAtor


class EventoAuditoria(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    protocolo: str | None
    relatorio_id: int | None
    etapa: str
    ferramenta: str | None
    ator: TipoAtor
    responsavel: str | None
    modelo: str | None
    versao_prompt: str | None
    fontes: list[str]
    inicio: datetime
    fim: datetime
    duracao_ms: int
    tentativa: int
    status: StatusEvento
    erro: str | None
    tokens_entrada: int | None
    tokens_saida: int | None
    custo_usd: Decimal | None
    hash_entrada: str | None
    hash_saida: str | None


TipoPasso = Literal[
    "leitura",
    "ficha",
    "busca",
    "calculo",
    "redacao",
    "barreira",
    "verificacao",
    "encaminhamento",
    "erro",
]


class PassoDoAgente(BaseModel):
    """Um passo da última rodada do agente, em palavras para a ficha do pedido ou do relatório."""

    tipo: TipoPasso
    titulo: str
    detalhe: str | None
    fontes: list[str]
    inicio: datetime
    fim: datetime
    duracao_ms: int
    status: StatusEvento
    tentativa: int
    modelo: str | None


class ExecucaoDoAgente(BaseModel):
    em_andamento: bool
    # Quando o pedido entrou em processamento pela última vez.
    desde: datetime | None
    # O que o agente faz agora, enquanto o pedido está com ele.
    agora: str | None
    passos: list[PassoDoAgente]
