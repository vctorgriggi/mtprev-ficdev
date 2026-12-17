"""`GET /indicadores` (o catálogo) e `GET /indicadores/{nome}` (um quadro com os filtros)."""

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import ValidationError

from plataforma.api.dependencias import Sessao, exigir_perfil
from plataforma.contratos.enums import CodigoServico, Perfil, SituacaoSolicitacao
from plataforma.indicadores import consultas
from plataforma.indicadores.esquemas import (
    Filtros,
    OrigemSolicitacao,
    Quadro,
    ResumoQuadro,
    SituacaoAtendimento,
)
from plataforma.persistencia.modelos import UsuarioModelo

roteador = APIRouter(prefix="/indicadores", tags=["indicadores"])

# Plano do produto, seção 2: o gestor vê o dashboard; o analista de gestão gera o relatório dele.
VeIndicadores = Annotated[
    UsuarioModelo, Depends(exigir_perfil(Perfil.GESTOR, Perfil.ANALISTA_GESTAO))
]


@roteador.get("", response_model=list[ResumoQuadro])
async def listar(_usuario: VeIndicadores) -> list[ResumoQuadro]:
    return consultas.catalogo()


@roteador.get("/{nome}", response_model=Quadro, responses={404: {"description": "Sem esse quadro"}})
async def ler_quadro(
    nome: str,
    sessao: Sessao,
    _usuario: VeIndicadores,
    de: date | None = None,
    ate: date | None = None,
    categoria: Annotated[str | None, Query(max_length=60)] = None,
    situacao: SituacaoAtendimento | None = None,
    servico: CodigoServico | None = None,
    situacao_solicitacao: SituacaoSolicitacao | None = None,
    origem: OrigemSolicitacao | None = None,
) -> Quadro:
    try:
        filtros = Filtros(
            de=de,
            ate=ate,
            categoria=categoria,
            situacao=situacao,
            servico=servico,
            situacao_solicitacao=situacao_solicitacao,
            origem=origem,
        )
    except ValidationError as erro:
        detalhe = [e["msg"] for e in erro.errors(include_url=False, include_input=False)]
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detalhe) from None
    try:
        return await consultas.calcular(sessao, nome, filtros)
    except consultas.QuadroInexistente:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "quadro inexistente") from None
