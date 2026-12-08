from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Response, status
from sqlalchemy import select
from sqlalchemy.orm.exc import StaleDataError

from plataforma.api.dependencias import Sessao, exigir_perfil, obter_fila
from plataforma.api.esquemas import (
    AndamentoPublico,
    ConsultaAndamento,
    DecisaoRevisao,
    EdicaoMinuta,
    NovaSolicitacao,
    SolicitacaoDetalhe,
    SolicitacaoRegistrada,
    SolicitacaoResumo,
)
from plataforma.api.fila import Fila
from plataforma.aplicacao import limites, revisao, solicitacoes
from plataforma.contratos.enums import CodigoServico, Perfil, SituacaoSolicitacao
from plataforma.nucleo.estados import TransicaoInvalida
from plataforma.persistencia.modelos import SolicitacaoModelo, UsuarioModelo

roteador = APIRouter(prefix="/solicitacoes", tags=["solicitacoes"])

# Quem trabalha a fila de solicitações individuais (plano do produto §2).
LEEM_SOLICITACOES = exigir_perfil(Perfil.ATENDENTE, Perfil.ANALISTA_BENEFICIOS, Perfil.AUDITOR)
SoAnalista = Annotated[UsuarioModelo, Depends(exigir_perfil(Perfil.ANALISTA_BENEFICIOS))]
# A tabela de transições decide qual decisão cada um pode tomar.
Revisor = Annotated[
    UsuarioModelo, Depends(exigir_perfil(Perfil.ATENDENTE, Perfil.ANALISTA_BENEFICIOS))
]


@roteador.post("", status_code=status.HTTP_201_CREATED)
async def criar_solicitacao(
    dados: NovaSolicitacao,
    sessao: Sessao,
    fila: Annotated[Fila, Depends(obter_fila)],
    resposta: Response,
    chave_idempotencia: Annotated[str | None, Header(max_length=80)] = None,
) -> SolicitacaoRegistrada:
    solicitacao, criada, codigo = await solicitacoes.criar(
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
    return SolicitacaoRegistrada(
        protocolo=solicitacao.protocolo,
        situacao=solicitacao.situacao,
        criada_em=solicitacao.criada_em,
        codigo_acompanhamento=codigo,
    )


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


# POST: o código vai no corpo, não na URL, que acaba em log.
@roteador.post("/andamento")
async def consultar_andamento(consulta: ConsultaAndamento, sessao: Sessao) -> AndamentoPublico:
    try:
        solicitacao = await solicitacoes.consultar_andamento(
            sessao, consulta.protocolo, consulta.codigo
        )
    except limites.MuitasTentativas:
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS, "muitas tentativas; espere alguns minutos"
        ) from None
    if solicitacao is None:
        raise HTTPException(404, "protocolo ou código não conferem")
    andamento = AndamentoPublico.model_validate(solicitacao)
    dicionario = await revisao.ultimo_dicionario(sessao, solicitacao)
    if dicionario is None:
        return andamento
    publica = dicionario.resposta_publica()
    return andamento.model_copy(
        update={
            "resposta": publica.resposta,
            "fontes": publica.fontes,
            "pendencias": publica.pendencias,
        }
    )


@roteador.get("/{protocolo}", dependencies=[Depends(LEEM_SOLICITACOES)])
async def obter_solicitacao(protocolo: str, sessao: Sessao) -> SolicitacaoDetalhe:
    solicitacao = await solicitacoes.buscar(sessao, protocolo)
    if solicitacao is None:
        raise HTTPException(404, "protocolo não encontrado")
    detalhe = SolicitacaoDetalhe.model_validate(solicitacao)
    detalhe.dicionario = await revisao.ultimo_dicionario(sessao, solicitacao)
    return detalhe


@roteador.post("/{protocolo}/revisao", status_code=status.HTTP_204_NO_CONTENT)
async def revisar_minuta(
    protocolo: str,
    decisao: DecisaoRevisao,
    revisor: Revisor,
    sessao: Sessao,
    fila: Annotated[Fila, Depends(obter_fila)],
) -> None:
    solicitacao = await solicitacoes.buscar(sessao, protocolo)
    if solicitacao is None:
        raise HTTPException(404, "protocolo não encontrado")
    try:
        await revisao.revisar(
            sessao,
            solicitacao,
            revisor,
            decisao.decisao,
            decisao.justificativa,
            versao=decisao.versao,
        )
    except revisao.ForaDaRevisao:
        raise HTTPException(409, "a solicitação não está aguardando revisão") from None
    except revisao.SemMinuta:
        raise HTTPException(409, "não há minuta para aprovar") from None
    except revisao.VersaoDesatualizada:
        raise HTTPException(409, "há uma versão mais nova da minuta") from None
    except StaleDataError:
        raise HTTPException(409, "a solicitação mudou enquanto você revisava") from None
    except TransicaoInvalida:
        raise HTTPException(403, "seu perfil não toma essa decisão") from None
    if decisao.decisao == "aprovada":
        await fila.entregar(protocolo)


@roteador.put("/{protocolo}/minuta", status_code=status.HTTP_204_NO_CONTENT)
async def editar_minuta(
    protocolo: str, edicao: EdicaoMinuta, analista: SoAnalista, sessao: Sessao
) -> None:
    """Reescreve a minuta: nova versão do dicionário, que volta a precisar de aprovação."""
    solicitacao = await solicitacoes.buscar(sessao, protocolo)
    if solicitacao is None:
        raise HTTPException(404, "protocolo não encontrado")
    try:
        await revisao.editar_minuta(
            sessao, solicitacao, analista, versao=edicao.versao, texto=edicao.texto
        )
    except revisao.ForaDaRevisao:
        raise HTTPException(409, "a solicitação não está aguardando revisão") from None
    except revisao.SemMinuta:
        raise HTTPException(409, "o agente ainda não preparou o dicionário") from None
    except revisao.VersaoDesatualizada:
        raise HTTPException(409, "há uma versão mais nova da minuta") from None
