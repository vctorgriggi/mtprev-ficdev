"""As tarefas do worker para o canal: atender uma mensagem, mandar o link do pedido aberto no
site e avisar do andamento."""

import logging
from typing import Any

from arq import Retry

from plataforma.agente.modelo import orientador_configurado
from plataforma.api.cota import CotaRedis
from plataforma.api.fila import FilaArq
from plataforma.auditoria.idempotencia import ja_executado
from plataforma.auditoria.registro import auditar
from plataforma.canais.whatsapp.atendimento import (
    Dependencias,
    atender,
    avisar,
    avisar_abertura,
)
from plataforma.canais.whatsapp.config import config_whatsapp
from plataforma.canais.whatsapp.evolution import ClienteEvolution
from plataforma.canais.whatsapp.memoria import MemoriaRedis
from plataforma.config import configuracao
from plataforma.ingestao.audio import transcritor_configurado
from plataforma.persistencia.sessao import fabrica_sessoes

log = logging.getLogger(__name__)

TENTATIVAS = 3


def dependencias(ctx: dict[str, Any]) -> Dependencias | None:
    """Montadas uma vez por worker; None com o canal desligado."""
    if "whatsapp" in ctx:
        return ctx["whatsapp"]  # type: ignore[no-any-return]
    cfg = config_whatsapp()
    if not cfg.ligado:
        return None
    ctx["whatsapp"] = Dependencias(
        sessoes=fabrica_sessoes(),
        evolution=ClienteEvolution(cfg),
        memoria=MemoriaRedis(ctx["redis"], cfg),
        fila=FilaArq(ctx["redis"]),
        armazenamento=ctx["armazenamento"],
        orientador=orientador_configurado() if configuracao().openai_api_key else None,
        cota=CotaRedis(
            ctx["redis"],
            "whatsapp",
            por_cliente=cfg.whatsapp_por_numero,
            janela_s=cfg.whatsapp_janela_s,
            por_dia=cfg.whatsapp_por_dia,
        ),
        cfg=cfg,
        transcritor=transcritor_configurado(),
    )
    return ctx["whatsapp"]  # type: ignore[no-any-return]


async def atender_whatsapp(ctx: dict[str, Any], mensagem_id: str) -> str:
    """A mensagem vem da memória, pelo id que o webhook guardou (`rotas.EntradaWhatsApp`)."""
    d = dependencias(ctx)
    if d is None:
        return "canal desligado"
    msg = await d.memoria.tirar_mensagem(mensagem_id)
    if msg is None:
        return "mensagem expirada"
    desfecho = await atender(msg, d)
    # Sem o número e sem o texto: só o desfecho.
    log.info("whatsapp: %s", desfecho)
    return desfecho


async def avisar_abertura_whatsapp(ctx: dict[str, Any], protocolo: str) -> str:
    """O link do pedido para o número informado nele. O número e o código vêm da memória
    (`rotas.EntradaWhatsApp`) e somem no envio: o job que não os acha não manda nada."""
    d = dependencias(ctx)
    if d is None:
        return "canal desligado"
    abertura = await d.memoria.abertura(protocolo)
    if abertura is None:
        return "nada a enviar"
    tentativa = int(ctx.get("job_try", 1))
    try:
        async with auditar("whatsapp.abertura", protocolo=protocolo, tentativa=tentativa):
            desfecho = await avisar_abertura(protocolo, abertura, d)
    except Exception:
        if tentativa < TENTATIVAS:
            raise Retry(defer=15 * tentativa) from None
        log.exception("whatsapp: abertura de %s não enviada", protocolo)
        desfecho = "falhou"
    await d.memoria.apagar_abertura(protocolo)
    log.info("whatsapp: abertura %s", desfecho)
    return desfecho


async def avisar_whatsapp(ctx: dict[str, Any], protocolo: str, rodada: int) -> str:
    """Depois da entrega (`worker.entregar_resposta`) ou do pedido de complementação. A chave de
    idempotência impede o segundo aviso da mesma rodada, se o job rodar de novo depois de a
    mensagem ter saído."""
    d = dependencias(ctx)
    if d is None:
        return "canal desligado"
    if await d.memoria.quem_avisar(protocolo) is None:
        return "ninguém pediu aviso"
    chave = f"whatsapp.aviso:{protocolo}:{rodada}"
    async with d.sessoes() as sessao:
        if await ja_executado(sessao, chave):
            return "já avisado"
    async with auditar(
        "whatsapp.avisar",
        protocolo=protocolo,
        tentativa=int(ctx.get("job_try", 1)),
        chave_idempotencia=chave,
    ):
        avisou = await avisar(protocolo, d)
    return "avisado" if avisou else "ninguém pediu aviso"
