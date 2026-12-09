"""Avaliação do atendimento pelo solicitante: uma por pedido, só depois da resposta entregue."""

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from plataforma.contratos.atendimento import Avaliacao
from plataforma.contratos.enums import SituacaoSolicitacao
from plataforma.persistencia.modelos import AvaliacaoAtendimentoModelo, SolicitacaoModelo


class AvaliacaoRecusada(Exception):
    """A solicitação ainda não foi respondida, ou já foi avaliada."""


async def avaliacao_de(
    sessao: AsyncSession, solicitacao: SolicitacaoModelo
) -> AvaliacaoAtendimentoModelo | None:
    consulta = select(AvaliacaoAtendimentoModelo).where(
        AvaliacaoAtendimentoModelo.solicitacao_id == solicitacao.id
    )
    return (await sessao.execute(consulta)).scalar_one_or_none()


async def avaliar(
    sessao: AsyncSession, solicitacao: SolicitacaoModelo, nota: Avaliacao, comentario: str | None
) -> AvaliacaoAtendimentoModelo:
    # Antes da resposta não há atendimento completo para avaliar.
    if solicitacao.situacao is not SituacaoSolicitacao.RESPONDIDA:
        raise AvaliacaoRecusada
    avaliacao = AvaliacaoAtendimentoModelo(
        solicitacao_id=solicitacao.id, nota=nota, comentario=comentario
    )
    sessao.add(avaliacao)
    try:
        await sessao.commit()
    except IntegrityError:
        # A restrição única decide entre dois envios ao mesmo tempo.
        await sessao.rollback()
        raise AvaliacaoRecusada from None
    await sessao.refresh(avaliacao)
    return avaliacao
