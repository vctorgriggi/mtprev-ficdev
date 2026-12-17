import asyncio
import logging
from datetime import UTC, datetime, timedelta
from typing import Any, ClassVar

from arq import Retry, cron
from arq.connections import RedisSettings

from plataforma.acervo import coleta, operacoes
from plataforma.acervo.curadoria import carregar_curadoria
from plataforma.acervo.embeddings import embutidor_configurado
from plataforma.acervo.manifesto import carregar_manifesto
from plataforma.acervo.trechos import Parametros
from plataforma.agente.modelo import proponente_configurado
from plataforma.agente.processar import processar
from plataforma.api.fila import FilaArq
from plataforma.aplicacao import acervo, revisao, solicitacoes
from plataforma.armazenamento import dos_anexos
from plataforma.auditoria.registro import auditar
from plataforma.camadas import pedidos
from plataforma.canais.whatsapp.config import config_whatsapp
from plataforma.canais.whatsapp.tarefas import (
    atender_whatsapp,
    avisar_abertura_whatsapp,
    avisar_whatsapp,
)
from plataforma.config import configuracao
from plataforma.contratos.enums import SituacaoSolicitacao, TipoAtor
from plataforma.ingestao.audio import transcritor_configurado
from plataforma.ingestao.ocr import ocr_disponivel
from plataforma.logs import mostrar_logs
from plataforma.persistencia.sessao import fabrica_sessoes

log = logging.getLogger(__name__)

TENTATIVAS = 3
PRAZO_DO_JOB_S = 300
# Antes do prazo do arq: estourado o dele, o job morre sem nova tentativa e o pedido fica em
# em_processamento até o resultado expirar. Estourado o nosso, vale a regra das tentativas.
PRAZO_DO_PROCESSAMENTO_S = PRAZO_DO_JOB_S - 30


async def ao_iniciar(ctx: dict[str, Any]) -> None:
    mostrar_logs()
    cfg = configuracao()
    ctx["armazenamento"] = dos_anexos()
    ctx["motor_ocr"] = ocr_disponivel()
    if cfg.openai_api_key is None:
        log.warning("sem OPENAI_API_KEY: as solicitações param em em_processamento")
        return
    ctx["proponente"] = proponente_configurado()
    ctx["embutidor"] = embutidor_configurado()
    ctx["transcritor"] = transcritor_configurado()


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
        tentativa = int(ctx.get("job_try", 1))
        try:
            async with asyncio.timeout(PRAZO_DO_PROCESSAMENTO_S):
                await processar(
                    sessao,
                    solicitacao,
                    proponente,
                    tentativa,
                    armazenamento=ctx.get("armazenamento"),
                    motor_ocr=ctx.get("motor_ocr"),
                    transcritor=ctx.get("transcritor"),
                )
        except Exception:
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
        rodada = solicitacoes.rodada(solicitacao)
        async with auditar(
            "worker.entregar",
            protocolo=protocolo,
            tentativa=int(ctx.get("job_try", 1)),
            chave_idempotencia=f"entrega:{protocolo}:{rodada}",
        ):
            await revisao.entregar(sessao, solicitacao)
        redis = ctx.get("redis")
        if redis is not None and config_whatsapp().ligado:
            # Num job próprio: o WhatsApp fora do ar não desfaz nem repete a entrega. Quem chama
            # a entrega fora do arq (a fila da demonstração, os testes) não tem Redis no ctx.
            try:
                await FilaArq(redis).avisar(protocolo, rodada)
            except Exception:
                log.warning("aviso do WhatsApp não enfileirado; a entrega vale mesmo assim")
        return "respondida"


async def atualizar_acervo(ctx: dict[str, Any], identificador: str, coletar: bool) -> str:
    """O pedido do curador no painel: coleta da origem (se pedida) e indexação de um documento."""
    doc = carregar_manifesto().por_id(identificador)
    if doc is None:
        resultado, falhou = "saiu do manifesto antes de o pedido rodar", True
    elif (embutidor := ctx.get("embutidor")) is None:
        resultado, falhou = "worker sem chave da OpenAI: nada foi indexado", True
    else:
        ajuste = carregar_curadoria().de(identificador)
        try:
            async with fabrica_sessoes()() as sessao:
                partes = []
                if coletar:
                    async with coleta.novo_cliente() as cliente:
                        partes.append(await operacoes.coletar(sessao, cliente, doc, ajuste))
                partes.append(await operacoes.indexar(sessao, doc, ajuste, embutidor, Parametros()))
            resultado, falhou = "; ".join(partes), False
        except Exception:
            tentativa = int(ctx.get("job_try", 1))
            if tentativa < TENTATIVAS:
                log.warning("acervo falhou em %s (tentativa %s)", identificador, tentativa)
                raise Retry(defer=15 * tentativa) from None
            log.exception("acervo falhou em %s", identificador)
            resultado, falhou = "a coleta ou a indexação falhou; tente de novo", True
    async with fabrica_sessoes()() as sessao:
        await acervo.concluir_atualizacao(sessao, identificador, resultado, falhou=falhou)
    return resultado


_PEDEM_O_AGENTE = {SituacaoSolicitacao.RECEBIDA, SituacaoSolicitacao.EM_CORRECAO}
_PEDEM_PROCESSAMENTO = _PEDEM_O_AGENTE | {SituacaoSolicitacao.EM_PROCESSAMENTO}
VARRIDAS = frozenset(_PEDEM_PROCESSAMENTO | {SituacaoSolicitacao.APROVADA})
# Onde o pedido para até alguém agir. Reprovada não para: a revisão a leva de volta à fila do
# analista na mesma transação.
PARADAS = frozenset(SituacaoSolicitacao) - VARRIDAS - {SituacaoSolicitacao.REPROVADA}
# Mais que o intervalo entre o commit da API e o enfileiramento; o id do job evita o segundo.
PARADO_HA = timedelta(minutes=2)


async def varrer_parados(ctx: dict[str, Any]) -> int:
    """Reenfileira o pedido que ficou sem job: a fila estava fora quando a API o gravou, ou o
    worker caiu no meio. Mesmo id de job (`solicitacoes.rodada`): o que ainda está na fila não
    roda duas vezes."""
    fila = FilaArq(ctx["redis"])
    limite = datetime.now(UTC) - PARADO_HA
    async with fabrica_sessoes()() as sessao:
        parados = await solicitacoes.paradas(sessao, VARRIDAS, antes_de=limite)
    for s in parados:
        if s.situacao is SituacaoSolicitacao.APROVADA:
            await fila.entregar(s.protocolo, solicitacoes.rodada(s))
        else:
            await fila.processar(s.protocolo, solicitacoes.rodada(s))
    return len(parados)


async def copiar_pedidos(ctx: dict[str, Any]) -> int:
    """O pedido feito na plataforma chega ao dashboard em até um minuto."""
    async with fabrica_sessoes()() as sessao:
        return (await pedidos.copiar(sessao)).aceitos


class Configuracoes:
    functions: ClassVar = [
        iniciar_processamento,
        entregar_resposta,
        atualizar_acervo,
        atender_whatsapp,
        avisar_whatsapp,
        avisar_abertura_whatsapp,
    ]
    cron_jobs: ClassVar = [
        cron(varrer_parados, second=0, run_at_startup=True),
        cron(copiar_pedidos, second=30, run_at_startup=True),
    ]
    on_startup = ao_iniciar
    redis_settings = RedisSettings.from_dsn(configuracao().redis_url)
    max_tries = TENTATIVAS
    job_timeout = PRAZO_DO_JOB_S
