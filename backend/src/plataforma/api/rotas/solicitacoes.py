from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Response, status
from sqlalchemy import select

from plataforma.api.dependencias import Sessao, exigir_perfil, obter_fila
from plataforma.api.esquemas import (
    AndamentoPublico,
    NovaSolicitacao,
    SolicitacaoDetalhe,
    SolicitacaoResumo,
)
from plataforma.api.fila import Fila
from plataforma.aplicacao import solicitacoes
from plataforma.contratos.enums import CodigoServico, Perfil, SituacaoSolicitacao
from plataforma.persistencia.modelos import SolicitacaoModelo

roteador = APIRouter(prefix="/solicitacoes", tags=["solicitacoes"])

# Quem trabalha a fila de solicitações individuais (plano do produto §2).
LEEM_SOLICITACOES = exigir_perfil(Perfil.ATENDENTE, Perfil.ANALISTA_BENEFICIOS, Perfil.AUDITOR)


@roteador.post("", status_code=status.HTTP_201_CREATED)
async def criar_solicitacao(
    dados: NovaSolicitacao,
    sessao: Sessao,
    fila: Annotated[Fila, Depends(obter_fila)],
    resposta: Response,
    chave_idempotencia: Annotated[str | None, Header(max_length=80)] = None,
) -> SolicitacaoDetalhe:
    solicitacao, criada = await solicitacoes.criar(
        sessao,
        servico=dados.servico,
        texto=dados.texto,
        canal=dados.canal,
        cpf=dados.cpf,
        chave_idempotencia=chave_idempotencia,
    )
    if criada:
        await fila.processar(solicitacao.protocolo)
    else:
        resposta.status_code = status.HTTP_200_OK
    return SolicitacaoDetalhe.model_validate(solicitacao)


@roteador.get("", dependencies=[Depends(LEEM_SOLICITACOES)])
async def listar_solicitacoes(
    sessao: Sessao,
    situacao: SituacaoSolicitacao | None = None,
    servico: CodigoServico | None = None,
    limite: Annotated[int, Query(ge=1, le=200)] = 50,
) -> list[SolicitacaoResumo]:
    consulta = select(SolicitacaoModelo).order_by(SolicitacaoModelo.id.desc()).limit(limite)
    if situacao is not None:
        consulta = consulta.where(SolicitacaoModelo.situacao == situacao)
    if servico is not None:
        consulta = consulta.where(SolicitacaoModelo.servico_codigo == servico)
    linhas = (await sessao.execute(consulta)).scalars().all()
    return [SolicitacaoResumo.model_validate(s) for s in linhas]


@roteador.get("/{protocolo}/andamento")
async def consultar_andamento(protocolo: str, sessao: Sessao) -> AndamentoPublico:
    solicitacao = await solicitacoes.buscar(sessao, protocolo)
    if solicitacao is None:
        raise HTTPException(404, "protocolo não encontrado")
    return AndamentoPublico.model_validate(solicitacao)


@roteador.get("/{protocolo}", dependencies=[Depends(LEEM_SOLICITACOES)])
async def obter_solicitacao(protocolo: str, sessao: Sessao) -> SolicitacaoDetalhe:
    solicitacao = await solicitacoes.buscar(sessao, protocolo)
    if solicitacao is None:
        raise HTTPException(404, "protocolo não encontrado")
    return SolicitacaoDetalhe.model_validate(solicitacao)
