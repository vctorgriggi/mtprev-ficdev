import logging
from datetime import UTC, datetime, timedelta
from typing import Any, ClassVar

from arq import Retry, cron
from arq.connections import RedisSettings

from plataforma.agente.modelo import proponente_configurado
from plataforma.agente.processar import processar
from plataforma.api.fila import FilaArq
from plataforma.aplicacao import revisao, solicitacoes
from plataforma.config import configuracao
from plataforma.contratos.enums import SituacaoSolicitacao, TipoAtor
from plataforma.logs import mostrar_logs
from plataforma.persistencia.sessao import fabrica_sessoes

log = logging.getLogger(__name__)

TENTATIVAS = 3


async def ao_iniciar(ctx: dict[str, Any]) -> None:
    mostrar_logs()
    if configuracao().openai_api_key is None:
        log.warning("sem OPENAI_API_KEY: as solicitações param em em_processamento")
        return
    ctx["proponente"] = proponente_configurado()


async def iniciar_processamento(ctx: dict[str, Any], protocolo: str) -> str:
    """Recebida ou em correção → em processamento → agente → aguardando revisão."""
    async with fabrica_sessoes()() as sessao:
        solicitacao = await solicitacoes.buscar(sessao, protocolo)
        if solicitacao is None:
            return "protocolo inexistente"
        if solicitacao.situacao in _PEDEM_O_AGENTE:
            await solicitacoes.transicionar(
                sessao, solicitacao, SituacaoSolicitacao.EM_PROCESSAMENTO, ator=TipoAtor.SISTEMA
            )
        # Reentrega do mesmo job retoma daqui, sem transicionar duas vezes.
        elif solicitacao.situacao is not SituacaoSolicitacao.EM_PROCESSAMENTO:
            return f"ignorado: já em {solicitacao.situacao}"

        proponente = ctx.get("proponente")
        if proponente is None:
            return "em_processamento"
        try:
            await processar(sessao, solicitacao, proponente)
        except Exception:
            tentativa = int(ctx.get("job_try", 1))
            if tentativa < TENTATIVAS:
                log.warning("agente falhou em %s (tentativa %s)", protocolo, tentativa)
                raise Retry(defer=15 * tentativa) from None
            log.exception("agente falhou em %s; vai para erro_processamento", protocolo)
        else:
            return "aguardando_revisao"

    async with fabrica_sessoes()() as sessao:
        solicitacao = await solicitacoes.buscar(sessao, protocolo)
        if solicitacao is None or solicitacao.situacao is not SituacaoSolicitacao.EM_PROCESSAMENTO:
            return "ignorado"
        await solicitacoes.transicionar(
            sessao, solicitacao, SituacaoSolicitacao.ERRO_PROCESSAMENTO, ator=TipoAtor.SISTEMA
        )
        return "erro_processamento"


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


_PEDEM_O_AGENTE = {SituacaoSolicitacao.RECEBIDA, SituacaoSolicitacao.EM_CORRECAO}
_PEDEM_PROCESSAMENTO = _PEDEM_O_AGENTE | {SituacaoSolicitacao.EM_PROCESSAMENTO}
# Mais que o intervalo entre o commit da API e o enfileiramento; o id do job evita o segundo.
PARADO_HA = timedelta(minutes=2)


async def varrer_parados(ctx: dict[str, Any]) -> int:
    """Reenfileira o pedido que ficou sem job: a fila estava fora quando a API o gravou, ou o
    worker caiu no meio. Mesmo id de job (`solicitacoes.rodada`): o que ainda está na fila não
    roda duas vezes."""
    fila = FilaArq(ctx["redis"])
    limite = datetime.now(UTC) - PARADO_HA
    async with fabrica_sessoes()() as sessao:
        parados = await solicitacoes.paradas(
            sessao, _PEDEM_PROCESSAMENTO | {SituacaoSolicitacao.APROVADA}, antes_de=limite
        )
    for s in parados:
        if s.situacao is SituacaoSolicitacao.APROVADA:
            await fila.entregar(s.protocolo, solicitacoes.rodada(s))
        else:
            await fila.processar(s.protocolo, solicitacoes.rodada(s))
    return len(parados)


class Configuracoes:
    functions: ClassVar = [iniciar_processamento, entregar_resposta]
    cron_jobs: ClassVar = [cron(varrer_parados, second=0, run_at_startup=True)]
    on_startup = ao_iniciar
    redis_settings = RedisSettings.from_dsn(configuracao().redis_url)
    max_tries = TENTATIVAS
    job_timeout = 300
