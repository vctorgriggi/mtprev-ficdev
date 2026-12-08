from typing import Protocol

from arq.connections import ArqRedis


class Fila(Protocol):
    async def processar(self, protocolo: str) -> None: ...

    async def entregar(self, protocolo: str) -> None: ...


class FilaArq:
    def __init__(self, redis: ArqRedis) -> None:
        self.redis = redis

    async def processar(self, protocolo: str) -> None:
        # _job_id fixo: reenfileirar o mesmo protocolo não cria um segundo job.
        await self.redis.enqueue_job(
            "iniciar_processamento", protocolo, _job_id=f"processar:{protocolo}"
        )

    async def entregar(self, protocolo: str) -> None:
        # Sem _job_id: o arq guarda o id por uma hora, e uma reaprovação (RF10) seria engolida.
        # O job confere a situação, então rodar duas vezes não entrega duas.
        await self.redis.enqueue_job("entregar_resposta", protocolo)
