"""Quantas perguntas o chatbot aceita: cada uma custa uma chamada paga ao modelo, e a rota é
pública."""

import hashlib
from datetime import UTC, datetime
from typing import Protocol

from redis.asyncio import Redis


class Cota(Protocol):
    async def consumir(self, cliente: str) -> bool: ...


class CotaRedis:
    def __init__(self, redis: Redis, *, por_cliente: int, janela_s: int, por_dia: int) -> None:
        self.redis = redis
        self.por_cliente = por_cliente
        self.janela_s = janela_s
        self.por_dia = por_dia

    async def _contar(self, chave: str, segundos: int) -> int:
        # Numa transação: separados, uma queda entre os dois deixaria a chave sem validade, e o
        # cliente que chegou ao limite ficaria bloqueado para sempre.
        async with self.redis.pipeline(transaction=True) as transacao:
            transacao.incr(chave)
            transacao.expire(chave, segundos, nx=True)
            n, _ = await transacao.execute()
        return int(n)

    async def consumir(self, cliente: str) -> bool:
        # O endereço do cliente não fica guardado: a chave é o hash dele.
        anonimo = hashlib.sha256(cliente.encode()).hexdigest()[:32]
        if await self._contar(f"orientacao:cliente:{anonimo}", self.janela_s) > self.por_cliente:
            return False
        # Quem já estourou a própria cota não gasta a de todos.
        dia = datetime.now(UTC).date().isoformat()
        return await self._contar(f"orientacao:dia:{dia}", 2 * 86400) <= self.por_dia
