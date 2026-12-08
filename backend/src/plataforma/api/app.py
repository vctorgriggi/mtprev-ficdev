from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from arq import create_pool
from arq.connections import RedisSettings
from fastapi import FastAPI

from plataforma.api.fila import FilaArq
from plataforma.api.rotas import autenticacao, contas, saude, servicos, solicitacoes
from plataforma.config import configuracao


@asynccontextmanager
async def ciclo_de_vida(app: FastAPI) -> AsyncIterator[None]:
    redis = await create_pool(RedisSettings.from_dsn(configuracao().redis_url))
    app.state.fila = FilaArq(redis)
    yield
    await redis.aclose()


def criar_app(ciclo: bool = True) -> FastAPI:
    app = FastAPI(
        title="Atendimento MTPrev",
        version="0.1.0",
        lifespan=ciclo_de_vida if ciclo else None,
    )
    app.include_router(saude.roteador)
    app.include_router(autenticacao.roteador)
    app.include_router(contas.roteador)
    app.include_router(servicos.roteador)
    app.include_router(solicitacoes.roteador)
    return app


app = criar_app()
