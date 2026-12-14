"""As tarefas do worker para o canal: atender uma mensagem e avisar que a resposta saiu."""

import logging
from typing import Any

from plataforma.agente.modelo import orientador_configurado
from plataforma.api.cota import CotaRedis
from plataforma.api.fila import FilaArq
from plataforma.auditoria.idempotencia import ja_executado
from plataforma.auditoria.registro import auditar
from plataforma.canais.whatsapp.atendimento import Dependencias, atender, avisar
from plataforma.canais.whatsapp.config import config_whatsapp
from plataforma.canais.whatsapp.evolution import ClienteEvolution
from plataforma.canais.whatsapp.memoria import MemoriaRedis
from plataforma.config import configuracao
from plataforma.persistencia.sessao import fabrica_sessoes

log = logging.getLogger(__name__)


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


async def avisar_whatsapp(ctx: dict[str, Any], protocolo: str, rodada: int) -> str:
    """Depois da entrega (`worker.entregar_resposta`). A chave de idempotência impede o segundo
    aviso da mesma rodada, se o job rodar de novo depois de a mensagem ter saído."""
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
