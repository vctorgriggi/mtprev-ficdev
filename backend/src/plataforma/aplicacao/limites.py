"""Limite de tentativas erradas por chave (um login, um protocolo), contado no banco."""

from datetime import UTC, datetime, timedelta

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from plataforma.persistencia.modelos import TentativaFalhaModelo

JANELA = timedelta(minutes=15)
MAXIMO = 5


class MuitasTentativas(Exception):
    """Tentativas erradas demais para a mesma chave dentro da janela."""


async def bloqueado(sessao: AsyncSession, chave: str) -> bool:
    desde = datetime.now(UTC) - JANELA
    falhas = (
        await sessao.execute(
            select(func.count())
            .select_from(TentativaFalhaModelo)
            .where(TentativaFalhaModelo.chave == chave, TentativaFalhaModelo.em > desde)
        )
    ).scalar_one()
    return falhas >= MAXIMO


async def registrar_falha(sessao: AsyncSession, chave: str) -> None:
    await sessao.execute(
        delete(TentativaFalhaModelo).where(
            TentativaFalhaModelo.chave == chave,
            TentativaFalhaModelo.em <= datetime.now(UTC) - JANELA,
        )
    )
    sessao.add(TentativaFalhaModelo(chave=chave))
    await sessao.commit()


async def limpar(sessao: AsyncSession, chave: str) -> None:
    await sessao.execute(delete(TentativaFalhaModelo).where(TentativaFalhaModelo.chave == chave))
    await sessao.commit()
