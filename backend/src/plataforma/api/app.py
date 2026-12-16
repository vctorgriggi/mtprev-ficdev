from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from arq import create_pool
from arq.connections import RedisSettings
from fastapi import FastAPI

from plataforma.agente.modelo import orientador_configurado
from plataforma.api.cota import CotaRedis
from plataforma.api.fila import FilaArq
from plataforma.api.rotas import (
    acervo,
    autenticacao,
    contas,
    orientacao,
    saude,
    segurado,
    servicos,
    simulacao,
    solicitacoes,
)
from plataforma.aplicacao.voz import locutor_configurado
from plataforma.auditoria import rotas as auditoria_rotas
from plataforma.canais.whatsapp import rotas as whatsapp_rotas
from plataforma.canais.whatsapp.config import config_whatsapp
from plataforma.canais.whatsapp.memoria import MemoriaRedis
from plataforma.config import configuracao
from plataforma.indicadores import rotas as indicadores_rotas
from plataforma.ingestao.audio import transcritor_configurado
from plataforma.logs import mostrar_logs
from plataforma.relatorios import rotas as relatorios_rotas
from plataforma.relatorios.minuta import redator_configurado


@asynccontextmanager
async def ciclo_de_vida(app: FastAPI) -> AsyncIterator[None]:
    mostrar_logs()
    cfg = configuracao()
    redis = await create_pool(RedisSettings.from_dsn(cfg.redis_url))
    app.state.fila = FilaArq(redis)
    app.state.cota = CotaRedis(
        redis,
        "orientacao",
        por_cliente=cfg.orientacao_por_cliente,
        janela_s=cfg.orientacao_janela_s,
        por_dia=cfg.orientacao_por_dia,
    )
    # À parte da cota das perguntas: quem fala gastaria duas por pergunta.
    app.state.cota_de_fala = CotaRedis(
        redis,
        "fala",
        por_cliente=cfg.orientacao_por_cliente,
        janela_s=cfg.orientacao_janela_s,
        por_dia=cfg.orientacao_por_dia,
    )
    app.state.cota_de_pedidos = CotaRedis(
        redis,
        "pedido",
        por_cliente=cfg.pedidos_por_cliente,
        janela_s=cfg.pedidos_janela_s,
        por_dia=cfg.pedidos_por_dia,
    )
    # Sem chave da OpenAI a API sobe do mesmo jeito; só o chatbot responde 503.
    app.state.orientador = orientador_configurado() if cfg.openai_api_key else None
    app.state.consultor = orientador_configurado("consultor") if cfg.openai_api_key else None
    app.state.transcritor = transcritor_configurado()
    app.state.locutor = locutor_configurado() if cfg.openai_api_key else None
    app.state.redator = redator_configurado() if cfg.openai_api_key else None
    if (cfg_whatsapp := config_whatsapp()).ligado:
        app.state.whatsapp = whatsapp_rotas.EntradaWhatsApp(
            redis,
            MemoriaRedis(redis, cfg_whatsapp),
            CotaRedis(
                redis,
                "whatsapp_abertura",
                por_cliente=cfg_whatsapp.whatsapp_aberturas_por_numero,
                janela_s=cfg_whatsapp.whatsapp_aberturas_janela_s,
                por_dia=cfg_whatsapp.whatsapp_aberturas_por_dia,
            ),
        )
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
    app.include_router(orientacao.roteador)
    app.include_router(simulacao.roteador)
    app.include_router(segurado.roteador)
    app.include_router(acervo.roteador)
    app.include_router(auditoria_rotas.roteador)
    app.include_router(indicadores_rotas.roteador)
    app.include_router(relatorios_rotas.roteador)
    app.include_router(whatsapp_rotas.roteador)
    return app


app = criar_app()
