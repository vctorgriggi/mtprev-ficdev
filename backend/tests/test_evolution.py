"""O que o canal manda à Evolution API, conferido sem rede: preparar a instância, ler o QR code e
baixar a mídia. E o que o worker faz quando o canal está desligado."""

import base64
import json
from typing import Any

import httpx
import pytest

from plataforma.canais.whatsapp import tarefas
from plataforma.canais.whatsapp.config import ConfigWhatsApp
from plataforma.canais.whatsapp.evolution import ClienteEvolution
from tests.test_whatsapp import SEGREDO, _cfg

WEBHOOK = "http://api:8000/canais/whatsapp"


class Servidor:
    """Responde por caminho e guarda o que recebeu."""

    def __init__(self, respostas: dict[str, httpx.Response]) -> None:
        self.respostas = respostas
        self.pedidos: list[httpx.Request] = []

    def __call__(self, pedido: httpx.Request) -> httpx.Response:
        self.pedidos.append(pedido)
        return self.respostas.get(pedido.url.path, httpx.Response(201, json={}))

    def cliente(self) -> ClienteEvolution:
        http = httpx.AsyncClient(
            base_url="http://evolution:8080", transport=httpx.MockTransport(self)
        )
        return ClienteEvolution(_cfg(whatsapp_url_webhook=WEBHOOK), http)

    def corpo(self, caminho: str) -> Any:
        [pedido] = [p for p in self.pedidos if p.url.path == caminho]
        return json.loads(pedido.content)


@pytest.mark.parametrize(("existentes", "cria"), [([], True), ([{"name": "mtprev"}], False)])
async def test_prepara_a_instancia_sem_criar_outra(
    existentes: list[dict[str, str]], cria: bool
) -> None:
    servidor = Servidor({"/instance/fetchInstances": httpx.Response(200, json=existentes)})
    await servidor.cliente().preparar_instancia()

    assert ("/instance/create" in [p.url.path for p in servidor.pedidos]) is cria
    webhook = servidor.corpo("/webhook/set/mtprev")["webhook"]
    assert webhook["url"] == WEBHOOK
    # Sem o segredo, a API recusaria a mensagem; com os bytes, a mídia iria em todo aviso.
    assert webhook["headers"] == {"x-mtprev-segredo": SEGREDO} and webhook["base64"] is False


async def test_qrcode_some_quando_ja_esta_conectado() -> None:
    caminho = "/instance/connect/mtprev"
    imagem = "data:image/png;base64," + base64.b64encode(b"png").decode()
    esperando = Servidor({caminho: httpx.Response(200, json={"base64": imagem})})
    assert await esperando.cliente().qrcode() == b"png"
    conectado = Servidor({caminho: httpx.Response(200, json={"instance": {"state": "open"}})})
    assert await conectado.cliente().qrcode() is None


async def test_estado_distingue_conectada_de_nao_criada() -> None:
    caminho = "/instance/connectionState/mtprev"
    aberta = Servidor({caminho: httpx.Response(200, json={"instance": {"state": "open"}})})
    assert await aberta.cliente().estado() == "open"
    ausente = Servidor({caminho: httpx.Response(404)})
    assert "não criada" in await ausente.cliente().estado()


async def test_midia_e_baixada_em_bytes_e_o_erro_aparece() -> None:
    caminho = "/chat/getBase64FromMediaMessage/mtprev"
    audio = base64.b64encode(b"OggS").decode()
    servidor = Servidor({caminho: httpx.Response(200, json={"base64": audio})})
    midia = {"key": {"id": "MSG1"}}
    assert await servidor.cliente().baixar_midia(midia) == b"OggS"
    assert servidor.corpo(caminho) == {"message": midia}
    with pytest.raises(httpx.HTTPStatusError):
        await Servidor({caminho: httpx.Response(500)}).cliente().baixar_midia(midia)


async def test_canal_desligado_nao_faz_nada(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(tarefas, "config_whatsapp", lambda: ConfigWhatsApp(evolution_url=None))
    assert await tarefas.atender_whatsapp({}, "MSG1") == "canal desligado"
    assert await tarefas.avisar_abertura_whatsapp({}, "MTP-2026-000001") == "canal desligado"
    assert await tarefas.avisar_whatsapp({}, "MTP-2026-000001", 1) == "canal desligado"
