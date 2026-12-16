"""Canal WhatsApp: `python -m plataforma.canais.whatsapp <comando>`, no contêiner da API.

simular TEXTO [--arquivo CAMINHO] [--numero N]
    monta o mesmo webhook que a Evolution mandaria e atende como o worker, mas imprime a resposta
    em vez de enviar: testa o canal sem celular. A conversa fica no Redis como a de verdade, e a
    pergunta ao chatbot chama a OpenAI. Com --arquivo, a mensagem é o arquivo (áudio ou
    documento) e TEXTO vira a legenda.
conectar [--qr CAMINHO]
    cria a instância na Evolution, se não existe, aponta o webhook para a API e grava o QR code
    em PNG para o celular do número do bot ler
estado
    o estado da conexão da instância
"""

import argparse
import asyncio
import secrets
from pathlib import Path
from typing import Any

from arq import create_pool
from arq.connections import RedisSettings

from plataforma.agente.modelo import orientador_configurado
from plataforma.api.fila import FilaArq
from plataforma.armazenamento import ArmazenamentoLocal
from plataforma.canais.whatsapp.atendimento import Dependencias, atender
from plataforma.canais.whatsapp.config import config_whatsapp
from plataforma.canais.whatsapp.evolution import ClienteEvolution, EvolutionFalsa
from plataforma.canais.whatsapp.memoria import MemoriaRedis
from plataforma.canais.whatsapp.mensagens import ler_webhook
from plataforma.config import configuracao
from plataforma.ingestao.audio import transcritor_configurado
from plataforma.persistencia.sessao import fabrica_sessoes

# Número fictício: o simulador nunca fala com um telefone de verdade.
NUMERO_FICTICIO = "556500000000"


class CotaLivre:
    async def consumir(self, cliente: str) -> bool:
        return True


def webhook_simulado(texto: str, numero: str, arquivo: Path | None) -> dict[str, Any]:
    """O corpo que a Evolution 2.3.8 manda no MESSAGES_UPSERT, só com o que o canal lê."""
    chave = {"remoteJid": f"{numero}@s.whatsapp.net", "fromMe": False, "id": secrets.token_hex(8)}
    if arquivo is None:
        mensagem: dict[str, Any] = {"conversation": texto}
    elif arquivo.suffix.lower() in {".ogg", ".oga", ".opus", ".mp3", ".wav", ".m4a", ".webm"}:
        mensagem = {"audioMessage": {"mimetype": "audio/ogg"}}
    else:
        mensagem = {"documentMessage": {"fileName": arquivo.name, "caption": texto}}
    return {
        "event": "messages.upsert",
        "instance": "simulador",
        "data": {"key": chave, "message": mensagem},
    }


async def simular(texto: str, numero: str, arquivo: Path | None, conteudo: bytes) -> None:
    cfg, geral = config_whatsapp(), configuracao()
    msg = ler_webhook(webhook_simulado(texto, numero, arquivo))
    assert msg is not None
    evolution = EvolutionFalsa({msg.id: conteudo})
    redis = await create_pool(RedisSettings.from_dsn(geral.redis_url))
    try:
        d = Dependencias(
            sessoes=fabrica_sessoes(),
            evolution=evolution,
            memoria=MemoriaRedis(redis, cfg),
            fila=FilaArq(redis),
            armazenamento=ArmazenamentoLocal(geral.arquivos_dir / "anexos"),
            orientador=orientador_configurado() if geral.openai_api_key else None,
            cota=CotaLivre(),
            cfg=cfg,
            transcritor=transcritor_configurado(),
        )
        desfecho = await atender(msg, d)
    finally:
        await redis.aclose()
    for _, enviada in evolution.enviadas:
        print("─" * 60)
        print(enviada)
    print("─" * 60)
    print(f"desfecho: {desfecho}")


async def conectar() -> bytes | None:
    cfg = config_whatsapp()
    if not cfg.ligado:
        raise SystemExit(
            "canal desligado: defina EVOLUTION_URL, EVOLUTION_CHAVE e WHATSAPP_SEGREDO"
        )
    cliente = ClienteEvolution(cfg)
    await cliente.preparar_instancia()
    return await cliente.qrcode()


async def estado() -> None:
    cfg = config_whatsapp()
    if not cfg.ligado:
        raise SystemExit(
            "canal desligado: defina EVOLUTION_URL, EVOLUTION_CHAVE e WHATSAPP_SEGREDO"
        )
    print(await ClienteEvolution(cfg).estado())


def main() -> None:
    raiz = argparse.ArgumentParser(prog="python -m plataforma.canais.whatsapp", description=__doc__)
    comandos = raiz.add_subparsers(dest="comando", required=True)
    c = comandos.add_parser("simular")
    c.add_argument("texto")
    c.add_argument("--arquivo", type=Path)
    c.add_argument("--numero", default=NUMERO_FICTICIO)
    c = comandos.add_parser("conectar")
    c.add_argument("--qr", type=Path, default=configuracao().arquivos_dir / "whatsapp-qr.png")
    comandos.add_parser("estado")
    args = raiz.parse_args()
    if args.comando == "simular":
        # Lido antes do loop: leitura de arquivo bloqueia.
        conteudo = args.arquivo.read_bytes() if args.arquivo else b""
        asyncio.run(simular(args.texto, args.numero, args.arquivo, conteudo))
    elif args.comando == "conectar":
        imagem = asyncio.run(conectar())
        if imagem is None:
            print("a instância já está conectada")
            return
        args.qr.write_bytes(imagem)
        print(f"QR code gravado em {args.qr}: leia com o WhatsApp do número do bot (vale ~30 s)")
    else:
        asyncio.run(estado())


if __name__ == "__main__":
    main()
