"""Limite de tentativas erradas por chave (um login, um protocolo), contado no banco."""

from datetime import UTC, datetime, timedelta

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from plataforma.persistencia.modelos import TentativaFalhaModelo

JANELA = timedelta(minutes=15)
MAXIMO = 5


class MuitasTentativas(Exception):
    """Tentativas erradas demais para a mesma chave dentro da janela."""


async def tentar(sessao: AsyncSession, chave: str) -> int:
    """Conta a tentativa antes de conferir a senha ou o código, e devolve o registro dela.

    Contar só depois de errar deixaria uma rajada em paralelo passar inteira: todas leriam a
    contagem antes de qualquer uma registrar. Errou, o registro fica; acertou, `acertou` o tira.
    """
    agora = datetime.now(UTC)
    await sessao.execute(
        delete(TentativaFalhaModelo).where(
            TentativaFalhaModelo.chave == chave, TentativaFalhaModelo.em <= agora - JANELA
        )
    )
    tentativa = TentativaFalhaModelo(chave=chave, em=agora)
    sessao.add(tentativa)
    await sessao.commit()
    contadas = (
        await sessao.execute(
            select(func.count())
            .select_from(TentativaFalhaModelo)
            .where(TentativaFalhaModelo.chave == chave, TentativaFalhaModelo.em > agora - JANELA)
        )
    ).scalar_one()
    if contadas > MAXIMO:
        # Bloqueada não conta: martelar durante a trava não a estende.
        await acertou(sessao, tentativa.id)
        raise MuitasTentativas
    return tentativa.id


async def acertou(sessao: AsyncSession, tentativa: int) -> None:
    await sessao.execute(delete(TentativaFalhaModelo).where(TentativaFalhaModelo.id == tentativa))
    await sessao.commit()


async def limpar(sessao: AsyncSession, chave: str) -> None:
    await sessao.execute(delete(TentativaFalhaModelo).where(TentativaFalhaModelo.chave == chave))
    await sessao.commit()
