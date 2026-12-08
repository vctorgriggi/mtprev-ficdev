from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Response, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from plataforma.api.dependencias import obter_fila
from plataforma.api.esquemas import NovaSolicitacao, SolicitacaoDetalhe, SolicitacaoResumo
from plataforma.api.fila import Fila
from plataforma.aplicacao import solicitacoes
from plataforma.contratos.enums import CodigoServico, SituacaoSolicitacao
from plataforma.persistencia.modelos import SolicitacaoModelo
from plataforma.persistencia.sessao import obter_sessao

roteador = APIRouter(prefix="/solicitacoes", tags=["solicitacoes"])

Sessao = Annotated[AsyncSession, Depends(obter_sessao)]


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


@roteador.get("")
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


@roteador.get("/{protocolo}")
async def obter_solicitacao(protocolo: str, sessao: Sessao) -> SolicitacaoDetalhe:
    solicitacao = await solicitacoes.buscar(sessao, protocolo)
    if solicitacao is None:
        raise HTTPException(404, "protocolo não encontrado")
    return SolicitacaoDetalhe.model_validate(solicitacao)
