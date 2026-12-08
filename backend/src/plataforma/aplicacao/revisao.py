"""Dicionário de resposta (Final §9) e a decisão humana sobre a minuta."""

from datetime import UTC, datetime
from typing import Literal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from plataforma.aplicacao import solicitacoes
from plataforma.contratos.dicionario import DicionarioResposta, Revisao
from plataforma.contratos.enums import SituacaoSolicitacao, TipoAtor
from plataforma.nucleo.estados import validar_transicao
from plataforma.persistencia.modelos import (
    DicionarioRespostaModelo,
    SolicitacaoModelo,
    UsuarioModelo,
)

Decisao = Literal["aprovada", "reprovada", "em_correcao", "aguardando_complementacao"]


class ForaDaRevisao(Exception):
    """A solicitação não está aguardando revisão."""


class SemMinuta(Exception):
    """Não há minuta para aprovar."""


async def _ultimo(
    sessao: AsyncSession, solicitacao: SolicitacaoModelo
) -> DicionarioRespostaModelo | None:
    consulta = (
        select(DicionarioRespostaModelo)
        .where(DicionarioRespostaModelo.solicitacao_id == solicitacao.id)
        .order_by(DicionarioRespostaModelo.versao.desc())
        .limit(1)
    )
    return (await sessao.execute(consulta)).scalar_one_or_none()


async def ultimo_dicionario(
    sessao: AsyncSession, solicitacao: SolicitacaoModelo
) -> DicionarioResposta | None:
    linha = await _ultimo(sessao, solicitacao)
    return DicionarioResposta.model_validate(linha.conteudo) if linha else None


async def _adicionar(
    sessao: AsyncSession, solicitacao: SolicitacaoModelo, dicionario: DicionarioResposta
) -> DicionarioResposta:
    """Nova versão; a anterior fica como estava (RF10). Não confirma a transação."""
    anterior = await _ultimo(sessao, solicitacao)
    versao = anterior.versao + 1 if anterior else 1
    novo = DicionarioResposta.model_validate({**dicionario.model_dump(), "versao": versao})
    sessao.add(
        DicionarioRespostaModelo(
            solicitacao_id=solicitacao.id,
            versao=novo.versao,
            esquema_versao=novo.esquema_versao,
            conteudo=novo.model_dump(mode="json"),
        )
    )
    return novo


async def gravar_dicionario(
    sessao: AsyncSession, solicitacao: SolicitacaoModelo, dicionario: DicionarioResposta
) -> DicionarioResposta:
    novo = await _adicionar(sessao, solicitacao, dicionario)
    await sessao.commit()
    return novo


async def propor_minuta(
    sessao: AsyncSession, solicitacao: SolicitacaoModelo, dicionario: DicionarioResposta
) -> DicionarioResposta:
    """O agente propõe: grava o dicionário como nova versão e põe na fila de revisão, numa
    transação só."""
    novo = await _adicionar(sessao, solicitacao, dicionario)
    await solicitacoes.transicionar(
        sessao, solicitacao, SituacaoSolicitacao.AGUARDANDO_REVISAO, ator=TipoAtor.AGENTE
    )
    return novo


async def revisar(
    sessao: AsyncSession,
    solicitacao: SolicitacaoModelo,
    revisor: UsuarioModelo,
    decisao: Decisao,
    justificativa: str | None,
) -> None:
    """Registra a decisão na versão revisada do dicionário e transiciona a solicitação.
    Quem pode decidir o quê é da tabela de transições; aqui não se repete."""
    if solicitacao.situacao is not SituacaoSolicitacao.AGUARDANDO_REVISAO:
        raise ForaDaRevisao
    linha = await _ultimo(sessao, solicitacao)
    if linha is None:
        raise SemMinuta
    dicionario = DicionarioResposta.model_validate(linha.conteudo)
    if decisao == "aprovada" and not (dicionario.minuta_resposta or "").strip():
        raise SemMinuta
    para = SituacaoSolicitacao(decisao)
    # Antes de montar a revisão, para a recusa vir da tabela e não do contrato.
    validar_transicao(solicitacao.situacao, para, TipoAtor.HUMANO, revisor.perfil, justificativa)
    revisao = Revisao(
        decisao=decisao,
        responsavel_id=revisor.login,
        perfil=revisor.perfil,
        em=datetime.now(UTC),
        versao_revisada=dicionario.versao,
        justificativa=justificativa,
    )
    revisado = {**dicionario.model_dump(), "situacao": para, "revisao": revisao.model_dump()}
    linha.conteudo = DicionarioResposta.model_validate(revisado).model_dump(mode="json")
    await solicitacoes.transicionar(
        sessao,
        solicitacao,
        para,
        ator=TipoAtor.HUMANO,
        ator_id=revisor.login,
        perfil=revisor.perfil,
        justificativa=justificativa,
    )


async def entregar(sessao: AsyncSession, solicitacao: SolicitacaoModelo) -> None:
    """Aprovada → respondida. No portal, entregar é liberar a resposta no acompanhamento."""
    linha = await _ultimo(sessao, solicitacao)
    assert linha is not None, "aprovada sem dicionário"
    conteudo = dict(linha.conteudo)
    conteudo["situacao"] = SituacaoSolicitacao.RESPONDIDA.value
    linha.conteudo = DicionarioResposta.model_validate(conteudo).model_dump(mode="json")
    await solicitacoes.transicionar(
        sessao, solicitacao, SituacaoSolicitacao.RESPONDIDA, ator=TipoAtor.SISTEMA
    )
