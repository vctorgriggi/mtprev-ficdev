"""Quem fala com a Evolution API. Os testes e o simulador usam `EvolutionFalsa`: nenhum deles
manda mensagem de verdade.

Corpos e rotas como no código da Evolution 2.3.8 (`docs/pesquisa/canal-whatsapp.md` §2 a §4)."""

import base64
import logging
from typing import Any, Protocol

import httpx

from plataforma.canais.whatsapp.config import ConfigWhatsApp

log = logging.getLogger(__name__)


class Evolution(Protocol):
    async def localizar(self, numero: str) -> str | None: ...

    async def enviar_texto(self, jid: str, texto: str) -> None: ...

    async def baixar_midia(self, midia: dict[str, Any]) -> bytes: ...


class ClienteEvolution:
    def __init__(
        self,
        cfg: ConfigWhatsApp,
        cliente: httpx.AsyncClient | None = None,
        cliente_envio: httpx.AsyncClient | None = None,
    ) -> None:
        assert cfg.evolution_url and cfg.evolution_chave
        self.instancia = cfg.evolution_instancia
        self.cfg = cfg
        self.http = cliente or httpx.AsyncClient(
            base_url=cfg.evolution_url.rstrip("/"),
            headers={"apikey": cfg.evolution_chave.get_secret_value()},
            timeout=30,
        )
        self.http_envio = cliente_envio or httpx.AsyncClient(timeout=httpx.Timeout(40, connect=5))

    async def localizar(self, numero: str) -> str | None:
        """O JID de um número com DDI, ou None se não tem WhatsApp. Conta brasileira antiga fica
        sem o nono dígito no JID: quem resolve é o WhatsApp, e o aviso e o SAIR usam o mesmo."""
        resposta = await self.http.post(
            f"/chat/whatsappNumbers/{self.instancia}", json={"numbers": [numero]}
        )
        resposta.raise_for_status()
        achado = next(iter(resposta.json()), None)
        return str(achado["jid"]) if achado and achado.get("exists") else None

    async def enviar_texto(self, jid: str, texto: str) -> None:
        corpo = {"number": jid, "text": texto}
        if self.cfg.whatsapp_url_envio is not None and await self._pelo_n8n(corpo):
            return
        resposta = await self.http.post(f"/message/sendText/{self.instancia}", json=corpo)
        resposta.raise_for_status()

    async def _pelo_n8n(self, corpo: dict[str, str]) -> bool:
        """False só quando o n8n com certeza não recebeu: fora do ar, ou sem o fluxo publicado
        (404). Nos outros erros a mensagem pode ter saído, e o envio direto a repetiria."""
        assert self.cfg.whatsapp_url_envio and self.cfg.whatsapp_segredo
        try:
            # Cliente próprio: o outro leva a chave da Evolution em todo pedido, e o n8n guarda os
            # cabeçalhos que recebe.
            resposta = await self.http_envio.post(
                self.cfg.whatsapp_url_envio,
                json={"instancia": self.instancia, **corpo},
                headers={"x-mtprev-segredo": self.cfg.whatsapp_segredo.get_secret_value()},
            )
        except httpx.ConnectError, httpx.ConnectTimeout:
            log.warning("whatsapp: n8n fora do ar; envio direto")
            return False
        if resposta.status_code == httpx.codes.NOT_FOUND:
            log.warning("whatsapp: fluxo do n8n não publicado; envio direto")
            return False
        resposta.raise_for_status()
        return True

    async def baixar_midia(self, midia: dict[str, Any]) -> bytes:
        resposta = await self.http.post(
            f"/chat/getBase64FromMediaMessage/{self.instancia}", json={"message": midia}
        )
        resposta.raise_for_status()
        return base64.b64decode(resposta.json()["base64"])

    def _webhook(self) -> dict[str, Any]:
        assert self.cfg.whatsapp_segredo
        return {
            "enabled": True,
            "url": self.cfg.whatsapp_url_webhook,
            "headers": {"x-mtprev-segredo": self.cfg.whatsapp_segredo.get_secret_value()},
            "byEvents": False,
            # Sem os bytes no webhook: a mídia é baixada no worker, só quando o canal precisa.
            "base64": False,
            "events": ["MESSAGES_UPSERT"],
        }

    async def preparar_instancia(self) -> None:
        """Cria a instância, se não existe, e aponta o webhook para a API."""
        existentes = await self.http.get("/instance/fetchInstances")
        existentes.raise_for_status()
        nomes = {i.get("name") or i.get("instanceName") for i in existentes.json()}
        if self.instancia not in nomes:
            criada = await self.http.post(
                "/instance/create",
                json={
                    "instanceName": self.instancia,
                    "integration": "WHATSAPP-BAILEYS",
                    "qrcode": True,
                },
            )
            criada.raise_for_status()
        webhook = await self.http.post(
            f"/webhook/set/{self.instancia}", json={"webhook": self._webhook()}
        )
        webhook.raise_for_status()

    async def qrcode(self) -> bytes | None:
        """O QR code em PNG para o celular ler, ou None se a instância já está conectada."""
        resposta = await self.http.get(f"/instance/connect/{self.instancia}")
        resposta.raise_for_status()
        imagem = resposta.json().get("base64")
        if not imagem:
            return None
        return base64.b64decode(str(imagem).split(",", 1)[-1])

    async def estado(self) -> str:
        resposta = await self.http.get(f"/instance/connectionState/{self.instancia}")
        if resposta.status_code == 404:
            return "não criada (rode conectar)"
        resposta.raise_for_status()
        return str(resposta.json().get("instance", {}).get("state", "desconhecido"))


class EvolutionFalsa:
    """Guarda o que seria enviado; a mídia vem de um dicionário montado por quem testa."""

    def __init__(self, midias: dict[str, bytes] | None = None) -> None:
        self.enviadas: list[tuple[str, str]] = []
        self.midias = midias or {}
        self.sem_whatsapp: set[str] = set()

    async def localizar(self, numero: str) -> str | None:
        return None if numero in self.sem_whatsapp else f"{numero}@s.whatsapp.net"

    async def enviar_texto(self, jid: str, texto: str) -> None:
        self.enviadas.append((jid, texto))

    async def baixar_midia(self, midia: dict[str, Any]) -> bytes:
        return self.midias[midia["key"]["id"]]
