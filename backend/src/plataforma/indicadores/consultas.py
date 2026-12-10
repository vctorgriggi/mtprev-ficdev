"""Cálculo dos quadros: lê só a `gold`, aplica os filtros e devolve números prontos para a tela."""

from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from plataforma.indicadores.esquemas import Filtros, Quadro, ResumoQuadro, Valor
from plataforma.indicadores.quadros import QUADROS, DefinicaoQuadro


class QuadroInexistente(LookupError):
    pass


def catalogo() -> list[ResumoQuadro]:
    return [
        ResumoQuadro(nome=q.nome, titulo=q.titulo, descricao=q.descricao, usa_filtros=q.usa_filtros)
        for q in QUADROS.values()
    ]


def _onde(filtros: Filtros) -> tuple[str, dict[str, Any]]:
    partes, parametros = ["TRUE"], dict[str, Any]()
    if filtros.de:
        partes.append("mes >= date_trunc('month', CAST(:de AS date))")
        parametros["de"] = filtros.de
    if filtros.ate:
        partes.append("mes <= :ate")
        parametros["ate"] = filtros.ate
    if filtros.categoria:
        partes.append("assunto = :categoria")
        parametros["categoria"] = filtros.categoria
    if filtros.situacao:
        partes.append("situacao = :situacao")
        parametros["situacao"] = filtros.situacao.value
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


async def versao_dos_dados(sessao: AsyncSession, conjunto: str = "atendimentos") -> str:
    """O que identifica os dados usados: quantos lotes e o começo do sha do último."""
    linha = (
        await sessao.execute(
            text(
                "SELECT lotes, ultimo_lote FROM gold.versao_dos_dados WHERE conjunto = :conjunto"
            ),
            {"conjunto": conjunto},
        )
    ).first()
    if linha is None:
        return f"{conjunto}: sem dados carregados"
    return f"{conjunto}: {linha.lotes} lote(s), último {linha.ultimo_lote}"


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
        colunas=definicao.colunas_publicas(),
        linhas=linhas,
        denominador=definicao.denominador,
        tratamento=definicao.tratamento,
        # Quadro que não usa filtros devolve os filtros vazios: a tela não sugere um recorte falso.
        filtros=filtros if definicao.usa_filtros else Filtros(),
        versao_dados=await versao_dos_dados(sessao),
        calculado_em=datetime.now(UTC),
    )


async def _linhas(
    sessao: AsyncSession, definicao: DefinicaoQuadro, filtros: Filtros
) -> list[dict[str, Valor]]:
    onde, parametros = _onde(filtros) if definicao.usa_filtros else ("TRUE", {})
    resultado = await sessao.execute(text(definicao.sql.format(onde=onde)), parametros)
    return [
        {nome: _valor(linha[nome], tipo) for nome, _titulo, tipo in definicao.colunas}
        for linha in resultado.mappings()
    ]
