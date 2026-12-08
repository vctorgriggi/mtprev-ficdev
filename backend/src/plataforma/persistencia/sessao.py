from collections.abc import AsyncIterator
from functools import lru_cache

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from plataforma.config import configuracao


@lru_cache
def motor() -> AsyncEngine:
    return create_async_engine(configuracao().database_url, pool_pre_ping=True)


@lru_cache
def fabrica_sessoes() -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(motor(), expire_on_commit=False)


async def obter_sessao() -> AsyncIterator[AsyncSession]:
    async with fabrica_sessoes()() as sessao:
        yield sessao
