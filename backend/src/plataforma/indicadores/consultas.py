"""Cálculo dos quadros: lê só a `gold`, aplica os filtros e devolve números prontos para a tela."""

import json
from collections.abc import Iterable
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Any, get_args

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from plataforma.aplicacao.catalogo import carregar_catalogo
from plataforma.indicadores.esquemas import (
    ConjuntoDoQuadro,
    Filtros,
    OrigemSolicitacao,
    Quadro,
    ResumoQuadro,
    Valor,
)
from plataforma.indicadores.prazos import prazos_em_dias
from plataforma.indicadores.quadros import QUADROS, DefinicaoQuadro


class QuadroInexistente(LookupError):
    pass


def catalogo() -> list[ResumoQuadro]:
    return [
        ResumoQuadro(
            nome=q.nome,
            titulo=q.titulo,
            descricao=q.descricao,
            usa_filtros=q.usa_filtros,
            conjunto=q.conjunto,
            forma=q.forma,
        )
        for q in QUADROS.values()
    ]


def _onde(filtros: Filtros, conjunto: ConjuntoDoQuadro) -> tuple[str, dict[str, Any]]:
    partes, parametros = ["TRUE"], dict[str, Any]()
    if filtros.de:
        partes.append("mes >= date_trunc('month', CAST(:de AS date))")
        parametros["de"] = filtros.de
    if filtros.ate:
        partes.append("mes <= :ate")
        parametros["ate"] = filtros.ate
    if conjunto == "atendimentos":
        if filtros.categoria:
            partes.append("assunto = :categoria")
            parametros["categoria"] = filtros.categoria
        if filtros.situacao:
            partes.append("situacao = :situacao")
            parametros["situacao"] = filtros.situacao.value
    elif conjunto == "solicitacoes":
        partes.append("origem = :origem")
        parametros["origem"] = filtros.origem_das_solicitacoes.value
        if filtros.servico:
            partes.append("servico = :servico")
            parametros["servico"] = filtros.servico.value
        if filtros.situacao_solicitacao:
            partes.append("situacao = :situacao")
            parametros["situacao"] = filtros.situacao_solicitacao.value
    return " AND ".join(partes), parametros


def _valor(bruto: object, tipo: str) -> Valor:
    if bruto is None:
        return None
    match tipo:
        case "mes":
            assert isinstance(bruto, date)
            return bruto.isoformat()
        case "inteiro":
            assert isinstance(bruto, int | Decimal)
            return int(bruto)
        case "taxa":
            assert isinstance(bruto, Decimal)
            return float(bruto)
        case _:
            return str(bruto)


async def versao_dos_dados(
    sessao: AsyncSession, conjuntos: tuple[str, ...] = ("atendimentos",)
) -> str:
    """O que identifica os dados usados: quantos lotes e o começo do sha do último, por conjunto."""
    linhas = {
        linha.conjunto: linha
        for linha in await sessao.execute(
            text(
                "SELECT conjunto, lotes, ultimo_lote FROM gold.versao_dos_dados "
                "WHERE conjunto = ANY(:conjuntos)"
            ),
            {"conjuntos": list(conjuntos)},
        )
    }
    partes = []
    for conjunto in conjuntos:
        linha = linhas.get(conjunto)
        if linha is None:
            partes.append(f"{conjunto}: sem dados carregados")
        else:
            partes.append(f"{conjunto}: {linha.lotes} lote(s), último {linha.ultimo_lote}")
    return "; ".join(partes)


def _das_camadas(conjunto: ConjuntoDoQuadro, filtros: Filtros) -> str:
    """O conjunto de que os números saíram: as solicitações da plataforma são o `pedidos`."""
    if (
        conjunto == "solicitacoes"
        and filtros.origem_das_solicitacoes is OrigemSolicitacao.PLATAFORMA
    ):
        return "pedidos"
    return conjunto


def conjuntos_usados(nomes: Iterable[str], filtros: Filtros) -> tuple[str, ...]:
    usados = {QUADROS[n].conjunto for n in nomes}
    # Na ordem do tipo, e não na dos quadros: a versão gravada no relatório não muda de forma
    # quando um quadro muda de lugar.
    return tuple(_das_camadas(c, filtros) for c in get_args(ConjuntoDoQuadro) if c in usados)


async def calcular(sessao: AsyncSession, nome: str, filtros: Filtros | None = None) -> Quadro:
    definicao = QUADROS.get(nome)
    if definicao is None:
        raise QuadroInexistente(nome)
    filtros = filtros or Filtros()
    linhas = await _linhas(sessao, definicao, filtros)
    return Quadro(
        nome=definicao.nome,
        titulo=definicao.titulo,
        descricao=definicao.descricao,
        usa_filtros=definicao.usa_filtros,
        conjunto=definicao.conjunto,
        forma=definicao.forma,
        colunas=definicao.colunas_publicas(),
        linhas=linhas,
        denominador=definicao.denominador,
        tratamento=definicao.tratamento,
        # Quadro que não usa filtros devolve os filtros vazios, e o que usa devolve só os do seu
        # conjunto: a tela não sugere um recorte que não se aplicou.
        filtros=filtros.do_conjunto(definicao.conjunto) if definicao.usa_filtros else Filtros(),
        versao_dados=await versao_dos_dados(sessao, (_das_camadas(definicao.conjunto, filtros),)),
        calculado_em=datetime.now(UTC),
    )


def _nomes_dos_servicos() -> dict[str, str]:
    return {s.codigo.value: s.nome for s in carregar_catalogo().servicos} | {"OUTROS": "Outros"}


async def _linhas(
    sessao: AsyncSession, definicao: DefinicaoQuadro, filtros: Filtros
) -> list[dict[str, Valor]]:
    if definicao.usa_filtros:
        onde, parametros = _onde(filtros, definicao.conjunto)
    else:
        onde, parametros = "TRUE", {}
    if definicao.usa_prazos:
        parametros["prazos"] = json.dumps(prazos_em_dias(carregar_catalogo().servicos))
    resultado = await sessao.execute(text(definicao.sql.format(onde=onde)), parametros)
    nomes = _nomes_dos_servicos()
    linhas = []
    for linha in resultado.mappings():
        valores = dict(linha)
        # O nome do serviço sai do catálogo, não do banco: a gold guarda só o código.
        if "servico" in valores:
            valores["servico_nome"] = nomes.get(str(valores["servico"]), str(valores["servico"]))
        linhas.append({nome: _valor(valores[nome], tipo) for nome, _t, tipo in definicao.colunas})
    return linhas
