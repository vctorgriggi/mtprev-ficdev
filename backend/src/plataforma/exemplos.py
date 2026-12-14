"""Exemplos para quem lê o repositório sem subir o ambiente (Final §11): o que a API devolve para
um pedido respondido, um devolvido ao solicitante, um relatório aprovado e os quadros do
dashboard, mais a trilha de auditoria de cada um em JSONL.

docker compose run --rm -v ./dados/exemplos:/saida api python -m plataforma.exemplos /saida

Lê a base de demonstração depois do `fila_demo` e do `relatorios_demo`; não chama modelo.
"""

import argparse
import asyncio
import json
import sys
from collections.abc import Sequence
from pathlib import Path

from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from plataforma.api.esquemas import SolicitacaoDetalhe
from plataforma.api.rotas.solicitacoes import detalhar
from plataforma.aplicacao import solicitacoes
from plataforma.auditoria import consultas as auditoria
from plataforma.auditoria.esquemas import EventoAuditoria
from plataforma.contratos.enums import SituacaoRelatorio, SituacaoSolicitacao
from plataforma.indicadores import consultas as indicadores
from plataforma.persistencia.modelos import (
    DicionarioRespostaModelo,
    RelatorioModelo,
    SolicitacaoModelo,
)
from plataforma.persistencia.sessao import fabrica_sessoes
from plataforma.relatorios.esquemas import detalhe

# Arquivo de saída → situação do pedido que ele mostra.
PEDIDOS = {
    "pedido-respondido": SituacaoSolicitacao.RESPONDIDA,
    "pedido-devolvido-ao-solicitante": SituacaoSolicitacao.AGUARDANDO_COMPLEMENTACAO,
}


class SemExemplo(Exception):
    pass


def _json(modelo: BaseModel | Sequence[BaseModel]) -> str:
    dados: object = (
        modelo.model_dump(mode="json")
        if isinstance(modelo, BaseModel)
        else [m.model_dump(mode="json") for m in modelo]
    )
    return json.dumps(dados, ensure_ascii=False, indent=2) + "\n"


def _jsonl(eventos: Sequence[object]) -> str:
    return "".join(f"{EventoAuditoria.model_validate(e).model_dump_json()}\n" for e in eventos)


async def _pedido(sessao: AsyncSession, situacao: SituacaoSolicitacao) -> SolicitacaoDetalhe:
    """O mais recente na situação que tenha passado pelo agente; o detalhe é o da API."""
    protocolo = await sessao.scalar(
        select(SolicitacaoModelo.protocolo)
        .where(
            SolicitacaoModelo.situacao == situacao,
            select(DicionarioRespostaModelo.id)
            .where(DicionarioRespostaModelo.solicitacao_id == SolicitacaoModelo.id)
            .exists(),
        )
        .order_by(SolicitacaoModelo.atualizada_em.desc())
        .limit(1)
    )
    solicitacao = await solicitacoes.buscar(sessao, protocolo) if protocolo else None
    if solicitacao is None:
        raise SemExemplo(f"nenhum pedido em {situacao.value} com minuta: rode o fila_demo")
    return await detalhar(sessao, solicitacao)


async def gerar(sessao: AsyncSession) -> dict[str, str]:
    """Nome do arquivo → conteúdo."""
    arquivos: dict[str, str] = {}
    for nome, situacao in PEDIDOS.items():
        pedido = await _pedido(sessao, situacao)
        arquivos[f"{nome}.json"] = _json(pedido)
        trilha = await auditoria.trilha(sessao, protocolo=pedido.protocolo)
        arquivos[f"{nome}.auditoria.jsonl"] = _jsonl(trilha)

    relatorio = await sessao.scalar(
        select(RelatorioModelo)
        .where(RelatorioModelo.situacao == SituacaoRelatorio.APROVADO)
        .order_by(RelatorioModelo.atualizado_em.desc())
        .limit(1)
    )
    if relatorio is None:
        raise SemExemplo("nenhum relatório aprovado: rode o relatorios_demo")
    arquivos["relatorio-aprovado.json"] = _json(detalhe(relatorio))
    trilha = await auditoria.trilha(sessao, relatorio_id=relatorio.id)
    arquivos["relatorio-aprovado.auditoria.jsonl"] = _jsonl(trilha)

    quadros = [await indicadores.calcular(sessao, q.nome) for q in indicadores.catalogo()]
    arquivos["dashboard.json"] = _json(quadros)
    return arquivos


async def _rodar(pasta: Path) -> None:
    async with fabrica_sessoes()() as sessao:
        arquivos = await gerar(sessao)
    for nome, conteudo in arquivos.items():
        (pasta / nome).write_text(conteudo, encoding="utf-8")
        print(f"{pasta / nome}", file=sys.stderr)


def principal(argumentos: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m plataforma.exemplos", description=__doc__)
    parser.add_argument("pasta", type=Path)
    args = parser.parse_args(argumentos)
    try:
        asyncio.run(_rodar(args.pasta))
    except SemExemplo as falta:
        print(falta, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(principal())
