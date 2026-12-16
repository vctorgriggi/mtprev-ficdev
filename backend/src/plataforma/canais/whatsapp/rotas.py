"""O webhook que a Evolution chama a cada mensagem. Confere o segredo, descarta o que não é para
atender e põe na fila: o modelo leva segundos, e a Evolution reenviaria a mensagem se a resposta
demorasse. Quem responde é o worker (`tarefas.atender_whatsapp`).

Fora do openapi.json: é rota de máquina para máquina, dentro da rede do Docker, e o front não a
chama."""

import hmac
import json
import logging
from typing import Annotated, Any, cast

from arq.connections import ArqRedis
from fastapi import APIRouter, Depends, Header, HTTPException, Request, status

from plataforma.api.cota import Cota
from plataforma.canais.whatsapp.config import ConfigWhatsApp, config_whatsapp
from plataforma.canais.whatsapp.memoria import Abertura, Memoria
from plataforma.canais.whatsapp.mensagens import MensagemRecebida, ler_webhook

log = logging.getLogger(__name__)

roteador = APIRouter(prefix="/canais/whatsapp", tags=["canais"], include_in_schema=False)


class EntradaWhatsApp:
    def __init__(self, redis: ArqRedis, memoria: Memoria, cota_de_aberturas: Cota) -> None:
        self.redis = redis
        self.memoria = memoria
        self.cota_de_aberturas = cota_de_aberturas

    async def ja_visto(self, mensagem_id: str) -> bool:
        return await self.memoria.ja_visto(mensagem_id)

    async def enfileirar(self, msg: MensagemRecebida) -> None:
        # Só o id vai ao job: o arq escreve os argumentos no log ao iniciar cada um, e a mensagem
        # traz o número de quem a mandou.
        await self.memoria.guardar_mensagem(msg)
        await self.redis.enqueue_job("atender_whatsapp", msg.id, _job_id=f"whatsapp:{msg.id}")

    async def avisar_abertura(self, protocolo: str, numero: str, codigo: str | None) -> bool:
        """Põe na fila o link do pedido. False se não vai sair; o pedido vale do mesmo jeito."""
        try:
            if not await self.cota_de_aberturas.consumir(numero):
                return False
            # O reenvio do formulário troca o código: fica o último, e o job lê o que estiver aqui.
            await self.memoria.guardar_abertura(protocolo, Abertura(numero=numero, codigo=codigo))
            await self.redis.enqueue_job("avisar_abertura_whatsapp", protocolo)
        except Exception:
            log.warning("whatsapp: abertura de %s não enfileirada", protocolo)
            return False
        return True


def obter_config_whatsapp() -> ConfigWhatsApp:
    return config_whatsapp()


def obter_aviso_de_abertura(request: Request) -> EntradaWhatsApp | None:
    """Para a abertura do pedido: com o canal desligado, ele é registrado sem o aviso."""
    return cast(EntradaWhatsApp | None, getattr(request.app.state, "whatsapp", None))


def obter_entrada(request: Request) -> EntradaWhatsApp:
    entrada = getattr(request.app.state, "whatsapp", None)
    if entrada is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND)
    return cast(EntradaWhatsApp, entrada)


@roteador.post("")
async def receber(
    request: Request,
    cfg: Annotated[ConfigWhatsApp, Depends(obter_config_whatsapp)],
    entrada: Annotated[EntradaWhatsApp, Depends(obter_entrada)],
    x_mtprev_segredo: Annotated[str | None, Header()] = None,
) -> dict[str, str]:
    if not cfg.ligado or cfg.whatsapp_segredo is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND)
    esperado = cfg.whatsapp_segredo.get_secret_value().encode()
    # 401 a Evolution não repete: segredo errado não vira rajada de retentativas. Em bytes: com
    # str, um header fora do ASCII faria o compare_digest lançar TypeError, e a resposta seria 500.
    if x_mtprev_segredo is None or not hmac.compare_digest(x_mtprev_segredo.encode(), esperado):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED)
    try:
        corpo: Any = await request.json()
    except json.JSONDecodeError, UnicodeDecodeError:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "corpo inválido") from None
    # O corpo nunca vai para o log: traz o número e, às vezes, o token da instância.
    msg = ler_webhook(corpo) if isinstance(corpo, dict) else None
    if msg is None:
        return {"desfecho": "ignorada"}
    if await entrada.ja_visto(msg.id):
        return {"desfecho": "repetida"}
    await entrada.enfileirar(msg)
    return {"desfecho": "na_fila"}
