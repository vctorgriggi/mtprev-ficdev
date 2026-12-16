from typing import Protocol

from arq.connections import ArqRedis


class Fila(Protocol):
    async def processar(self, protocolo: str, rodada: int) -> None: ...

    async def entregar(self, protocolo: str, rodada: int) -> None: ...

    async def avisar(self, protocolo: str, rodada: int) -> None: ...

    async def atualizar_acervo(self, identificador: str, coletar: bool, pedido: int) -> None: ...


class FilaArq:
    """O id do job leva a rodada (`solicitacoes.rodada`): reenfileirar a mesma rodada não cria um
    segundo job, e a rodada nova não é engolida pelo id que o arq guarda por uma hora."""

    def __init__(self, redis: ArqRedis) -> None:
        self.redis = redis

    async def processar(self, protocolo: str, rodada: int) -> None:
        await self.redis.enqueue_job(
            "iniciar_processamento", protocolo, _job_id=f"processar:{protocolo}:{rodada}"
        )

    async def entregar(self, protocolo: str, rodada: int) -> None:
        await self.redis.enqueue_job(
            "entregar_resposta", protocolo, _job_id=f"entregar:{protocolo}:{rodada}"
        )

    async def avisar(self, protocolo: str, rodada: int) -> None:
        await self.redis.enqueue_job(
            "avisar_whatsapp", protocolo, rodada, _job_id=f"aviso:{protocolo}:{rodada}"
        )

    async def atualizar_acervo(self, identificador: str, coletar: bool, pedido: int) -> None:
        # O pedido é o evento do painel: cada clique aceito vira um job, e só um.
        await self.redis.enqueue_job(
            "atualizar_acervo", identificador, coletar, _job_id=f"acervo:{identificador}:{pedido}"
        )
