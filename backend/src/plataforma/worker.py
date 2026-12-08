from typing import Any, ClassVar

from arq.connections import RedisSettings

from plataforma.aplicacao import revisao, solicitacoes
from plataforma.config import configuracao
from plataforma.contratos.enums import SituacaoSolicitacao, TipoAtor
from plataforma.persistencia.sessao import fabrica_sessoes


async def iniciar_processamento(ctx: dict[str, Any], protocolo: str) -> str:
    """Recebida → em processamento. O agente entra aqui no marco 2."""
    async with fabrica_sessoes()() as sessao:
        solicitacao = await solicitacoes.buscar(sessao, protocolo)
        if solicitacao is None:
            return "protocolo inexistente"
        # Reentrega do mesmo job não transiciona duas vezes.
        if solicitacao.situacao is not SituacaoSolicitacao.RECEBIDA:
            return f"ignorado: já em {solicitacao.situacao}"
        await solicitacoes.transicionar(
            sessao, solicitacao, SituacaoSolicitacao.EM_PROCESSAMENTO, ator=TipoAtor.SISTEMA
        )
        return "em_processamento"


async def entregar_resposta(ctx: dict[str, Any], protocolo: str) -> str:
    """Aprovada → respondida. Canal com envio (WhatsApp) entra aqui."""
    async with fabrica_sessoes()() as sessao:
        solicitacao = await solicitacoes.buscar(sessao, protocolo)
        if solicitacao is None:
            return "protocolo inexistente"
        if solicitacao.situacao is not SituacaoSolicitacao.APROVADA:
            return f"ignorado: já em {solicitacao.situacao}"
        await revisao.entregar(sessao, solicitacao)
        return "respondida"


class Configuracoes:
    functions: ClassVar = [iniciar_processamento, entregar_resposta]
    redis_settings = RedisSettings.from_dsn(configuracao().redis_url)
    max_tries = 3
    job_timeout = 300
