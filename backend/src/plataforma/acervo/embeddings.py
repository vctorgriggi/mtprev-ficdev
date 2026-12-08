"""Embeddings dos trechos e da pergunta. O índice depende só do protocolo; os testes usam um
embutidor determinístico, sem rede."""

from collections.abc import Sequence
from typing import Protocol

from openai import AsyncOpenAI

from plataforma.config import configuracao
from plataforma.persistencia.modelos import DIMENSOES_EMBEDDING

# A API aceita até 2048 entradas por chamada; lotes menores limitam o custo de uma falha.
_LOTE = 128


class Embutidor(Protocol):
    @property
    def modelo(self) -> str: ...

    async def __call__(self, textos: Sequence[str]) -> list[list[float]]: ...


class EmbutidorOpenAI:
    def __init__(self, modelo: str) -> None:
        chave = configuracao().openai_api_key
        if chave is None:
            raise RuntimeError("OPENAI_API_KEY não configurada")
        self._cliente = AsyncOpenAI(api_key=chave.get_secret_value())
        self._modelo = modelo
        self.tokens = 0

    @property
    def modelo(self) -> str:
        return self._modelo

    async def __call__(self, textos: Sequence[str]) -> list[list[float]]:
        vetores: list[list[float]] = []
        for i in range(0, len(textos), _LOTE):
            resposta = await self._cliente.embeddings.create(
                model=self._modelo,
                input=list(textos[i : i + _LOTE]),
                # O -large tem 3072 dimensões nativas; reduzido, cabe na mesma coluna do -small.
                dimensions=DIMENSOES_EMBEDDING,
            )
            self.tokens += resposta.usage.total_tokens
            vetores += [d.embedding for d in sorted(resposta.data, key=lambda d: d.index)]
        return vetores


def embutidor_configurado() -> EmbutidorOpenAI:
    return EmbutidorOpenAI(configuracao().modelo_embedding)
