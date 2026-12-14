"""O que chega da Evolution (evento `MESSAGES_UPSERT`), reduzido ao que o canal usa.

Formato lido do código da Evolution 2.3.8 (`docs/pesquisa/canal-whatsapp.md` §3), não da
documentação, que diverge dele."""

from enum import StrEnum
from typing import Any

from pydantic import BaseModel


class TipoMensagem(StrEnum):
    TEXTO = "texto"
    AUDIO = "audio"
    DOCUMENTO = "documento"
    OUTRO = "outro"  # imagem, figurinha, localização, contato: o canal pede texto


class MensagemRecebida(BaseModel):
    id: str
    jid: str  # quem mandou, como a Evolution identifica; nunca vai para o log
    tipo: TipoMensagem
    texto: str = ""  # o texto, ou a legenda do documento
    nome_arquivo: str | None = None
    # `key` e `message` como vieram, sem os bytes: o worker baixa a mídia depois, pela Evolution.
    midia: dict[str, Any] | None = None


def _evento(corpo: dict[str, Any]) -> str:
    # A Evolution manda "messages.upsert"; a configuração fala em MESSAGES_UPSERT.
    return str(corpo.get("event", "")).lower().replace("_", ".")


def ler_webhook(corpo: dict[str, Any]) -> MensagemRecebida | None:
    """A mensagem que o canal deve atender, ou None: outro evento, mensagem do próprio número,
    grupo, status ou formato que não se reconhece."""
    if _evento(corpo) != "messages.upsert":
        return None
    dados = corpo.get("data")
    if not isinstance(dados, dict):
        return None
    chave = dados.get("key")
    mensagem = dados.get("message")
    if not isinstance(chave, dict) or not isinstance(mensagem, dict):
        return None
    jid, ident = chave.get("remoteJid"), chave.get("id")
    if chave.get("fromMe") or not isinstance(jid, str) or not isinstance(ident, str):
        return None
    if jid.endswith("@g.us") or jid.endswith("@broadcast"):
        return None

    sem_bytes = {k: v for k, v in mensagem.items() if k != "base64"}
    if isinstance(texto := mensagem.get("conversation"), str):
        return MensagemRecebida(id=ident, jid=jid, tipo=TipoMensagem.TEXTO, texto=texto)
    estendida = mensagem.get("extendedTextMessage")
    if isinstance(estendida, dict) and isinstance(estendida.get("text"), str):
        return MensagemRecebida(id=ident, jid=jid, tipo=TipoMensagem.TEXTO, texto=estendida["text"])
    midia = {"key": chave, "message": sem_bytes}
    if isinstance(mensagem.get("audioMessage"), dict):
        return MensagemRecebida(id=ident, jid=jid, tipo=TipoMensagem.AUDIO, midia=midia)
    documento = mensagem.get("documentMessage")
    if not isinstance(documento, dict):
        com_legenda = mensagem.get("documentWithCaptionMessage")
        if isinstance(com_legenda, dict):
            documento = (com_legenda.get("message") or {}).get("documentMessage")
    if isinstance(documento, dict):
        return MensagemRecebida(
            id=ident,
            jid=jid,
            tipo=TipoMensagem.DOCUMENTO,
            texto=str(documento.get("caption") or ""),
            nome_arquivo=str(documento.get("fileName") or "") or None,
            midia=midia,
        )
    return MensagemRecebida(id=ident, jid=jid, tipo=TipoMensagem.OUTRO)
