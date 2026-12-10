"""`/relatorios`: gerar, ler, editar, decidir e regerar o relatório gerencial (RF08, RF09).

Grava só o `analista_gestao`; o `gestor` lê só os aprovados. A tela de revisão é do painel.
"""

from typing import Annotated, Any, cast

from fastapi import APIRouter, Depends, HTTPException, Request, status

from plataforma.agente.modelo import FalhaDoModelo
from plataforma.api.dependencias import Sessao, exigir_perfil
from plataforma.contratos.enums import Perfil, SituacaoRelatorio
from plataforma.indicadores.esquemas import Filtros
from plataforma.persistencia.modelos import UsuarioModelo
from plataforma.relatorios import estados, servico
from plataforma.relatorios.esquemas import (
    DecisaoSobreRelatorio,
    EdicaoDoTexto,
    Relatorio,
    ResumoRelatorio,
    detalhe,
    resumo,
)
from plataforma.relatorios.minuta import Redator

roteador = APIRouter(prefix="/relatorios", tags=["relatorios"])

Analista = Annotated[UsuarioModelo, Depends(exigir_perfil(Perfil.ANALISTA_GESTAO))]
Leitor = Annotated[UsuarioModelo, Depends(exigir_perfil(Perfil.ANALISTA_GESTAO, Perfil.GESTOR))]


def obter_redator(request: Request) -> Redator:
    redator = cast(Redator | None, getattr(request.app.state, "redator", None))
    if redator is None:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "relatório sem modelo configurado")
    return redator


RedatorDaMinuta = Annotated[Redator, Depends(obter_redator)]

_NAO_ACHADO: dict[int | str, dict[str, Any]] = {404: {"description": "Relatório inexistente"}}
_ACOES: dict[int | str, dict[str, Any]] = {
    **_NAO_ACHADO,
    409: {"description": "A ação não cabe na situação do relatório"},
}
_GERACAO: dict[int | str, dict[str, Any]] = {
    502: {"description": "O modelo falhou ou citou número fora dos indicadores duas vezes"},
    503: {"description": "Sem modelo configurado"},
    504: {"description": "O modelo passou do tempo limite"},
}


async def _carregar(
    sessao: Sessao, relatorio_id: int, perfil: Perfil, *, para_gravar: bool = False
) -> Any:
    try:
        return await servico.obter(sessao, relatorio_id, perfil, para_gravar=para_gravar)
    except servico.RelatorioInexistente:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "relatório inexistente") from None


def _falha_da_geracao(erro: Exception) -> HTTPException:
    # A tela escolhe a frase pelo código; o texto do servidor não vai ao usuário.
    if isinstance(erro, TimeoutError):
        return HTTPException(status.HTTP_504_GATEWAY_TIMEOUT, "o modelo passou do tempo limite")
    if isinstance(erro, servico.MinutaRecusada):
        return HTTPException(status.HTTP_502_BAD_GATEWAY, "minuta com número fora dos indicadores")
    return HTTPException(status.HTTP_502_BAD_GATEWAY, "o modelo não produziu a minuta")


_FALHAS_DA_GERACAO = (TimeoutError, servico.MinutaRecusada, FalhaDoModelo)


@roteador.post(
    "", response_model=Relatorio, status_code=status.HTTP_201_CREATED, responses=_GERACAO
)
async def gerar(
    filtros: Filtros, sessao: Sessao, usuario: Analista, redator: RedatorDaMinuta
) -> Relatorio:
    try:
        return detalhe(await servico.gerar(sessao, redator, usuario, filtros))
    except _FALHAS_DA_GERACAO as erro:
        raise _falha_da_geracao(erro) from None


@roteador.get("", response_model=list[ResumoRelatorio])
async def listar(
    sessao: Sessao, usuario: Leitor, situacao: SituacaoRelatorio | None = None
) -> list[ResumoRelatorio]:
    return [resumo(r) for r in await servico.listar(sessao, usuario.perfil, situacao)]


@roteador.get("/{relatorio_id}", response_model=Relatorio, responses=_NAO_ACHADO)
async def ler(relatorio_id: int, sessao: Sessao, usuario: Leitor) -> Relatorio:
    return detalhe(await _carregar(sessao, relatorio_id, usuario.perfil))


@roteador.put("/{relatorio_id}/texto", response_model=Relatorio, responses=_ACOES)
async def editar(
    relatorio_id: int, corpo: EdicaoDoTexto, sessao: Sessao, usuario: Analista
) -> Relatorio:
    relatorio = await _carregar(sessao, relatorio_id, usuario.perfil, para_gravar=True)
    try:
        return detalhe(await servico.editar(sessao, relatorio, usuario, corpo.texto))
    except estados.TransicaoInvalida as erro:
        raise HTTPException(status.HTTP_409_CONFLICT, str(erro)) from None


@roteador.post("/{relatorio_id}/decisao", response_model=Relatorio, responses=_ACOES)
async def decidir(
    relatorio_id: int, corpo: DecisaoSobreRelatorio, sessao: Sessao, usuario: Analista
) -> Relatorio:
    relatorio = await _carregar(sessao, relatorio_id, usuario.perfil, para_gravar=True)
    try:
        return detalhe(
            await servico.decidir(sessao, relatorio, usuario, corpo.decisao, corpo.justificativa)
        )
    except servico.JustificativaObrigatoria as erro:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(erro)) from None
    except estados.TransicaoInvalida as erro:
        raise HTTPException(status.HTTP_409_CONFLICT, str(erro)) from None


@roteador.post(
    "/{relatorio_id}/regerar", response_model=Relatorio, responses={**_ACOES, **_GERACAO}
)
async def regerar(
    relatorio_id: int, sessao: Sessao, usuario: Analista, redator: RedatorDaMinuta
) -> Relatorio:
    relatorio = await _carregar(sessao, relatorio_id, usuario.perfil, para_gravar=True)
    try:
        return detalhe(await servico.regerar(sessao, redator, relatorio))
    except estados.TransicaoInvalida as erro:
        raise HTTPException(status.HTTP_409_CONFLICT, str(erro)) from None
    except _FALHAS_DA_GERACAO as erro:
        raise _falha_da_geracao(erro) from None
