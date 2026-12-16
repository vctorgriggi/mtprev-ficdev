"""O que o canal lembra entre uma mensagem e outra, no Redis e sempre com prazo.

No site, a conversa fica no navegador; no WhatsApp não há navegador, então os últimos turnos
ficam aqui por 30 minutos. O número entra na chave só como hash; o valor guarda o número apenas
no pedido de aviso, porque é para ele que a mensagem vai."""

import hashlib
import json
from collections.abc import Awaitable
from dataclasses import asdict
from typing import Protocol, cast

from pydantic import BaseModel
from redis.asyncio import Redis

from plataforma.aplicacao.anexos import AnexoGuardado
from plataforma.canais.whatsapp.config import ConfigWhatsApp
from plataforma.canais.whatsapp.mensagens import MensagemRecebida
from plataforma.contratos.orientacao import MAXIMO_DE_TURNOS, TurnoConversa


def hash_do_numero(jid: str) -> str:
    return hashlib.sha256(jid.encode()).hexdigest()[:24]


class Abertura(BaseModel):
    """O que a mensagem de abertura precisa e o banco não guarda: o número e o código."""

    numero: str  # DDD e celular, só dígitos
    codigo: str | None = None  # None na área do segurado, onde o pedido se abre pelo login


class Memoria(Protocol):
    async def guardar_abertura(self, protocolo: str, abertura: Abertura) -> None: ...

    async def abertura(self, protocolo: str) -> Abertura | None: ...

    async def apagar_abertura(self, protocolo: str) -> None: ...

    async def recusou_avisos(self, jid: str) -> bool: ...

    async def ja_visto(self, mensagem_id: str) -> bool: ...

    async def guardar_mensagem(self, msg: MensagemRecebida) -> None: ...

    async def tirar_mensagem(self, mensagem_id: str) -> MensagemRecebida | None: ...

    async def primeiro_contato(self, jid: str) -> bool: ...

    async def historico(self, jid: str) -> list[TurnoConversa]: ...

    async def lembrar(self, jid: str, pergunta: str, resposta: str) -> None: ...

    async def protocolo(self, jid: str) -> str | None: ...

    async def conferiu(self, jid: str, protocolo: str) -> None: ...

    async def guardar_anexo(self, jid: str, anexo: AnexoGuardado, legenda: str) -> int: ...

    async def anexos(self, jid: str) -> tuple[list[AnexoGuardado], str]: ...

    async def limpar_anexos(self, jid: str) -> None: ...

    async def pedir_aviso(self, protocolo: str, jid: str) -> None: ...

    async def quem_avisar(self, protocolo: str) -> str | None: ...

    async def cancelar_aviso(self, protocolo: str) -> None: ...

    async def esquecer(self, jid: str) -> None: ...


def _texto(valor: bytes | str | None) -> str | None:
    if valor is None:
        return None
    return valor.decode() if isinstance(valor, bytes) else valor


def _lista(resposta: object) -> Awaitable[list[bytes]]:
    # O redis-py tipa os comandos como síncronos ou assíncronos; aqui são sempre assíncronos.
    return cast(Awaitable[list[bytes]], resposta)


def _chave_da_mensagem(mensagem_id: str) -> str:
    return f"whatsapp:mensagem:{mensagem_id}"


def _chave_da_abertura(protocolo: str) -> str:
    return f"whatsapp:abertura:{protocolo}"


class MemoriaRedis:
    def __init__(self, redis: Redis, cfg: ConfigWhatsApp) -> None:
        self.redis = redis
        self.memoria_s = cfg.whatsapp_memoria_s
        self.aviso_s = cfg.whatsapp_aviso_dias * 86400

    @staticmethod
    def _chave(jid: str, nome: str) -> str:
        return f"whatsapp:{hash_do_numero(jid)}:{nome}"

    async def guardar_abertura(self, protocolo: str, abertura: Abertura) -> None:
        await self.redis.set(_chave_da_abertura(protocolo), abertura.model_dump_json(), ex=3600)

    async def abertura(self, protocolo: str) -> Abertura | None:
        guardada = _texto(await self.redis.get(_chave_da_abertura(protocolo)))
        return None if guardada is None else Abertura.model_validate_json(guardada)

    async def apagar_abertura(self, protocolo: str) -> None:
        await self.redis.delete(_chave_da_abertura(protocolo))

    async def recusou_avisos(self, jid: str) -> bool:
        return bool(await self.redis.exists(self._chave(jid, "recusou")))

    async def ja_visto(self, mensagem_id: str) -> bool:
        # A Evolution reenvia o webhook que não recebeu 200 a tempo: o mesmo id, uma vez só.
        novo = await self.redis.set(f"whatsapp:visto:{mensagem_id}", 1, nx=True, ex=86400)
        return not novo

    async def guardar_mensagem(self, msg: MensagemRecebida) -> None:
        await self.redis.set(_chave_da_mensagem(msg.id), msg.model_dump_json(), ex=86400)

    async def tirar_mensagem(self, mensagem_id: str) -> MensagemRecebida | None:
        guardada = _texto(await self.redis.getdel(_chave_da_mensagem(mensagem_id)))
        return None if guardada is None else MensagemRecebida.model_validate_json(guardada)

    async def primeiro_contato(self, jid: str) -> bool:
        # Marca quem já leu o aviso de teste; some com a conversa, então volta depois de um tempo.
        novo = await self.redis.set(self._chave(jid, "avisado"), 1, nx=True, ex=self.memoria_s)
        return bool(novo)

    async def historico(self, jid: str) -> list[TurnoConversa]:
        turnos = await _lista(self.redis.lrange(self._chave(jid, "historico"), 0, -1))
        return [TurnoConversa.model_validate_json(t) for t in turnos]

    async def lembrar(self, jid: str, pergunta: str, resposta: str) -> None:
        chave = self._chave(jid, "historico")
        async with self.redis.pipeline(transaction=True) as t:
            t.rpush(chave, TurnoConversa(papel="cidadao", texto=pergunta[:2000]).model_dump_json())
            t.rpush(
                chave, TurnoConversa(papel="assistente", texto=resposta[:2000]).model_dump_json()
            )
            t.ltrim(chave, -MAXIMO_DE_TURNOS, -1)
            t.expire(chave, self.memoria_s)
            await t.execute()

    async def protocolo(self, jid: str) -> str | None:
        return _texto(await self.redis.get(self._chave(jid, "protocolo")))

    async def conferiu(self, jid: str, protocolo: str) -> None:
        await self.redis.set(self._chave(jid, "protocolo"), protocolo, ex=self.memoria_s)

    async def guardar_anexo(self, jid: str, anexo: AnexoGuardado, legenda: str) -> int:
        chave = self._chave(jid, "anexos")
        item = json.dumps({**asdict(anexo), "legenda": legenda})
        async with self.redis.pipeline(transaction=True) as t:
            t.rpush(chave, item)
            t.expire(chave, self.memoria_s)
            total, _ = await t.execute()
        return int(total)

    async def anexos(self, jid: str) -> tuple[list[AnexoGuardado], str]:
        itens = [
            json.loads(i)
            for i in await _lista(self.redis.lrange(self._chave(jid, "anexos"), 0, -1))
        ]
        legendas = "\n".join(i.pop("legenda") for i in itens if i.get("legenda"))
        return [AnexoGuardado(**i) for i in itens], legendas

    async def limpar_anexos(self, jid: str) -> None:
        await self.redis.delete(self._chave(jid, "anexos"))

    async def pedir_aviso(self, protocolo: str, jid: str) -> None:
        async with self.redis.pipeline(transaction=True) as t:
            t.set(f"whatsapp:aviso:{protocolo}", jid, ex=self.aviso_s)
            # Para o SAIR achar os avisos deste número sem guardar o número em outra chave.
            t.sadd(self._chave(jid, "avisos"), protocolo)
            t.expire(self._chave(jid, "avisos"), self.aviso_s)
            t.delete(self._chave(jid, "recusou"))
            await t.execute()

    async def quem_avisar(self, protocolo: str) -> str | None:
        return _texto(await self.redis.get(f"whatsapp:aviso:{protocolo}"))

    async def cancelar_aviso(self, protocolo: str) -> None:
        await self.redis.delete(f"whatsapp:aviso:{protocolo}")

    async def esquecer(self, jid: str) -> None:
        protocolos = [
            _texto(p)
            for p in await cast(
                Awaitable[set[bytes]], self.redis.smembers(self._chave(jid, "avisos"))
            )
        ]
        nomes = ("historico", "protocolo", "anexos", "avisos", "avisado")
        await self.redis.delete(
            *(self._chave(jid, n) for n in nomes), *(f"whatsapp:aviso:{p}" for p in protocolos)
        )
        # Sem isto, digitar o número no site voltaria a mandar mensagem a quem pediu para parar.
        await self.redis.set(self._chave(jid, "recusou"), 1, ex=self.aviso_s)
