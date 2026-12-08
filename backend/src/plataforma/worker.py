import logging
from typing import Any, ClassVar

from arq import Retry
from arq.connections import RedisSettings

from plataforma.agente.modelo import proponente_configurado
from plataforma.agente.processar import processar
from plataforma.aplicacao import revisao, solicitacoes
from plataforma.config import configuracao
from plataforma.contratos.enums import SituacaoSolicitacao, TipoAtor
from plataforma.persistencia.sessao import fabrica_sessoes

log = logging.getLogger(__name__)

TENTATIVAS = 3


def _mostrar_logs() -> None:
    # O arq só configura o logger dele; sem isto o que o agente registra não aparece.
    saida = logging.StreamHandler()
    saida.setFormatter(logging.Formatter("%(asctime)s: %(name)s: %(message)s", "%H:%M:%S"))
    plataforma = logging.getLogger("plataforma")
    plataforma.setLevel(logging.INFO)
    plataforma.addHandler(saida)


async def ao_iniciar(ctx: dict[str, Any]) -> None:
    _mostrar_logs()
    if configuracao().openai_api_key is None:
        log.warning("sem OPENAI_API_KEY: as solicitações param em em_processamento")
        return
    ctx["proponente"] = proponente_configurado()


async def iniciar_processamento(ctx: dict[str, Any], protocolo: str) -> str:
    """Recebida → em processamento → agente → aguardando revisão."""
    async with fabrica_sessoes()() as sessao:
        solicitacao = await solicitacoes.buscar(sessao, protocolo)
        if solicitacao is None:
            return "protocolo inexistente"
        if solicitacao.situacao is SituacaoSolicitacao.RECEBIDA:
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


class Configuracoes:
    functions: ClassVar = [iniciar_processamento, entregar_resposta]
    on_startup = ao_iniciar
    redis_settings = RedisSettings.from_dsn(configuracao().redis_url)
    max_tries = TENTATIVAS
    job_timeout = 300
