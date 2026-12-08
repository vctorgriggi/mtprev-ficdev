"""Criação e transição de solicitações. Toda mudança de situação passa por `transicionar`."""

from datetime import UTC, datetime

from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from plataforma.contratos.enums import (
    Canal,
    CodigoServico,
    Perfil,
    SituacaoSolicitacao,
    TipoAtor,
)
from plataforma.nucleo.estados import validar_transicao
from plataforma.persistencia.modelos import (
    HistoricoSituacaoModelo,
    SeguradoModelo,
    SolicitacaoModelo,
)


async def _novo_protocolo(sessao: AsyncSession) -> str:
    numero = (await sessao.execute(text("SELECT nextval('protocolo_seq')"))).scalar_one()
    return f"MTP-{datetime.now(UTC).year}-{numero:06d}"


async def buscar(sessao: AsyncSession, protocolo: str) -> SolicitacaoModelo | None:
    consulta = (
        select(SolicitacaoModelo)
        .where(SolicitacaoModelo.protocolo == protocolo)
        .options(selectinload(SolicitacaoModelo.historico))
    )
    return (await sessao.execute(consulta)).scalar_one_or_none()


async def criar(
    sessao: AsyncSession,
    *,
    servico: CodigoServico,
    texto: str,
    canal: Canal,
    cpf: str | None,
    chave_idempotencia: str | None,
) -> tuple[SolicitacaoModelo, bool]:
    """Devolve (solicitação, criada_agora). Mesma chave de idempotência devolve a existente."""
    if chave_idempotencia is not None:
        existente = (
            await sessao.execute(
                select(SolicitacaoModelo.protocolo).where(
                    SolicitacaoModelo.chave_idempotencia == chave_idempotencia
                )
            )
        ).scalar_one_or_none()
        if existente is not None:
            encontrada = await buscar(sessao, existente)
            assert encontrada is not None
            return encontrada, False

    segurado_id = None
    if cpf is not None:
        segurado_id = (
            await sessao.execute(select(SeguradoModelo.id).where(SeguradoModelo.cpf == cpf))
        ).scalar_one_or_none()

    solicitacao = SolicitacaoModelo(
        protocolo=await _novo_protocolo(sessao),
        chave_idempotencia=chave_idempotencia,
        segurado_id=segurado_id,
        servico_codigo=servico,
        situacao=SituacaoSolicitacao.RECEBIDA,
        canal=canal,
        texto_original=texto,
    )
    solicitacao.historico.append(
        HistoricoSituacaoModelo(
            de=None, para=SituacaoSolicitacao.RECEBIDA, ator_tipo=TipoAtor.SOLICITANTE
        )
    )
    sessao.add(solicitacao)
    try:
        await sessao.commit()
    except IntegrityError:
        # Corrida entre dois envios com a mesma chave: o segundo devolve o primeiro.
        await sessao.rollback()
        if chave_idempotencia is None:
            raise
        return await criar(
            sessao,
            servico=servico,
            texto=texto,
            canal=canal,
            cpf=cpf,
            chave_idempotencia=chave_idempotencia,
        )
    criada = await buscar(sessao, solicitacao.protocolo)
    assert criada is not None
    return criada, True


async def transicionar(
    sessao: AsyncSession,
    solicitacao: SolicitacaoModelo,
    para: SituacaoSolicitacao,
    *,
    ator: TipoAtor,
    ator_id: str | None = None,
    perfil: Perfil | None = None,
    justificativa: str | None = None,
) -> None:
    validar_transicao(solicitacao.situacao, para, ator, perfil, justificativa)
    solicitacao.historico.append(
        HistoricoSituacaoModelo(
            de=solicitacao.situacao,
            para=para,
            ator_tipo=ator,
            ator_id=ator_id,
            perfil=perfil,
            justificativa=justificativa,
        )
    )
    solicitacao.situacao = para
    await sessao.commit()
