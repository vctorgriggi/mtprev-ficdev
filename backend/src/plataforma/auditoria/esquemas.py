"""Formato de um evento para fora: rota do painel e exportação JSONL.

TODO(parte A): ao registrar a rota no `app.py`, este esquema entra no `openapi.json`; mova-o para
onde a API guarda os esquemas dela, se o grupo preferir.
"""

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict

from plataforma.auditoria.modelos import StatusEvento
from plataforma.contratos.enums import TipoAtor


class EventoAuditoria(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    protocolo: str | None
    relatorio_id: int | None
    etapa: str
    ferramenta: str | None
    ator: TipoAtor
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
