"""Dicionário de resposta (Final §9) e a decisão humana sobre a minuta."""

from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Literal

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm.exc import StaleDataError

from plataforma.aplicacao import solicitacoes
from plataforma.auditoria.registro import anotar_decisao
from plataforma.contratos.dicionario import DicionarioResposta, Edicao, Revisao, Verificacao
from plataforma.contratos.enums import SituacaoSolicitacao, TipoAtor
from plataforma.nucleo import barreira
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


class VersaoDesatualizada(Exception):
    """Alguém gravou outra versão depois da que o revisor abriu."""


class AutorNaoAprova(Exception):
    """Quem escreveu a minuta não a aprova: outra pessoa confere antes de ir ao cidadão."""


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


async def autores_da_minuta(sessao: AsyncSession, solicitacao: SolicitacaoModelo) -> list[str]:
    """Os logins de quem escreveu a minuta atual, inclusive nas edições de que ela partiu: senão,
    bastaria outra pessoa mexer numa vírgula para o autor aprovar o próprio texto. Versão do
    agente, ou sem minuta, recomeça a conta."""
    consulta = (
        select(DicionarioRespostaModelo.conteudo)
        .where(DicionarioRespostaModelo.solicitacao_id == solicitacao.id)
        .order_by(DicionarioRespostaModelo.versao.desc())
    )
    autores: list[str] = []
    for conteudo in await sessao.scalars(consulta):
        edicao = DicionarioResposta.model_validate(conteudo).edicao
        if edicao is None:
            break
        autores.append(edicao.responsavel_id)
    return sorted(set(autores))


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


async def editar_minuta(
    sessao: AsyncSession,
    solicitacao: SolicitacaoModelo,
    editor: UsuarioModelo,
    *,
    versao: int,
    texto: str,
) -> DicionarioResposta:
    """O revisor reescreve a minuta: nova versão, sem a revisão anterior, na mesma fila."""
    if solicitacao.situacao is not SituacaoSolicitacao.AGUARDANDO_REVISAO:
        raise ForaDaRevisao
    atual = await ultimo_dicionario(sessao, solicitacao)
    if atual is None:
        raise SemMinuta
    # Versão com decisão já saiu da revisão, mesmo que a ficha aberta ainda não saiba.
    if atual.versao != versao or atual.revisao is not None:
        raise VersaoDesatualizada
    edicao = Edicao(responsavel_id=editor.login, perfil=editor.perfil, em=datetime.now(UTC))
    # A barreira conferiu o texto do agente; o texto novo é responsabilidade de quem o escreveu.
    verificacoes = [
        Verificacao(
            regra=barreira.REGRA,
            resultado="inconclusivo",
            detalhe=f"minuta reescrita por {editor.login}; a barreira conferiu a do agente",
        )
        if v.regra == barreira.REGRA
        else v
        for v in atual.verificacoes
    ]
    editado = DicionarioResposta.model_validate(
        {
            **atual.model_dump(),
            "minuta_resposta": texto,
            "verificacoes": [v.model_dump() for v in verificacoes],
            "revisao": None,
            "edicao": edicao.model_dump(),
        }
    )
    novo = await _adicionar(sessao, solicitacao, editado)
    anotar_decisao(
        sessao,
        etapa="revisao.editar",
        responsavel=editor.login,
        acao=f"versão {novo.versao}",
        protocolo=solicitacao.protocolo,
        entrada=atual.model_dump(mode="json"),
        saida=texto,
    )
    # A versão nova muda o que vai ser aprovado: passa pela trava otimista da solicitação, ou
    # uma aprovação da versão anterior, ao mesmo tempo, deixaria a edição por cima dela.
    solicitacao.atualizada_em = datetime.now(UTC)
    try:
        await sessao.commit()
    except IntegrityError, StaleDataError:
        # Duas edições da mesma versão batem na chave única; edição e decisão, na trava.
        await sessao.rollback()
        raise VersaoDesatualizada from None
    return novo


async def revisar(
    sessao: AsyncSession,
    solicitacao: SolicitacaoModelo,
    revisor: UsuarioModelo,
    decisao: Decisao,
    justificativa: str | None,
    *,
    versao: int,
    pendencias: Sequence[str] = (),
) -> None:
    """Registra a decisão na versão revisada do dicionário e transiciona a solicitação.
    Quem pode decidir o quê é da tabela de transições; aqui não se repete.

    Reprovar descarta a minuta do agente: uma versão nova, sem minuta, volta à revisão para o
    analista escrever a resposta. O pedido não fica sem resposta."""
    if solicitacao.situacao is not SituacaoSolicitacao.AGUARDANDO_REVISAO:
        raise ForaDaRevisao
    linha = await _ultimo(sessao, solicitacao)
    if linha is None:
        raise SemMinuta
    dicionario = DicionarioResposta.model_validate(linha.conteudo)
    if dicionario.versao != versao:
        raise VersaoDesatualizada
    if decisao == "aprovada" and not (dicionario.minuta_resposta or "").strip():
        raise SemMinuta
    para = SituacaoSolicitacao(decisao)
    # Antes de montar a revisão, para a recusa vir da tabela e não do contrato.
    validar_transicao(solicitacao.situacao, para, TipoAtor.HUMANO, revisor.perfil, justificativa)
    if decisao == "aprovada" and revisor.login in await autores_da_minuta(sessao, solicitacao):
        raise AutorNaoAprova
    revisao = Revisao(
        decisao=decisao,
        responsavel_id=revisor.login,
        perfil=revisor.perfil,
        em=datetime.now(UTC),
        versao_revisada=dicionario.versao,
        justificativa=justificativa,
        pendencias=list(pendencias),
    )
    revisado = {**dicionario.model_dump(), "situacao": para, "revisao": revisao.model_dump()}
    linha.conteudo = DicionarioResposta.model_validate(revisado).model_dump(mode="json")
    anotar_decisao(
        sessao,
        etapa="revisao.decidir",
        responsavel=revisor.login,
        acao=decisao,
        protocolo=solicitacao.protocolo,
        entrada=dicionario.model_dump(mode="json"),
        saida=revisao.model_dump(mode="json"),
    )
    solicitacoes.registrar_transicao(
        solicitacao,
        para,
        ator=TipoAtor.HUMANO,
        ator_id=revisor.login,
        perfil=revisor.perfil,
        justificativa=justificativa,
    )
    if para is SituacaoSolicitacao.REPROVADA:
        await _adicionar(sessao, solicitacao, _sem_minuta(dicionario, revisor))
        solicitacoes.registrar_transicao(
            solicitacao, SituacaoSolicitacao.AGUARDANDO_REVISAO, ator=TipoAtor.SISTEMA
        )
    try:
        await sessao.commit()
    except IntegrityError:
        # Uma edição gravou a mesma versão nova ao mesmo tempo que a reprovação.
        await sessao.rollback()
        raise VersaoDesatualizada from None


def _sem_minuta(dicionario: DicionarioResposta, revisor: UsuarioModelo) -> DicionarioResposta:
    verificacoes = [
        Verificacao(
            regra=barreira.REGRA,
            resultado="inconclusivo",
            detalhe=f"minuta do agente reprovada por {revisor.login}; a resposta é do analista",
        )
        if v.regra == barreira.REGRA
        else v
        for v in dicionario.verificacoes
    ]
    return DicionarioResposta.model_validate(
        {
            **dicionario.model_dump(),
            "minuta_resposta": None,
            "verificacoes": [v.model_dump() for v in verificacoes],
            "situacao": SituacaoSolicitacao.AGUARDANDO_REVISAO,
            "revisao": None,
            "edicao": None,
        }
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
