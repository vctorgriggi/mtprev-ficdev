"""A resposta aprovada lida em voz alta, guardada para não pagar a mesma leitura duas vezes."""

import hashlib
import re
from typing import Protocol

from openai import AsyncOpenAI
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from plataforma.armazenamento import Armazenamento
from plataforma.config import configuracao
from plataforma.persistencia.modelos import AudioRespostaModelo

# O endpoint de fala aceita até 4096 caracteres por chamada; a resposta pode ter até 5000.
LIMITE_POR_TRECHO = 4096

INSTRUCOES = (
    "Leia em português do Brasil, com voz clara, calma e cordial. Leia o texto exatamente como "
    "está escrito, sem acrescentar, resumir nem trocar palavras."
)


class Locutor(Protocol):
    @property
    def identidade(self) -> str:
        """Modelo, voz e instruções: o que muda o áudio além do texto."""
        ...

    async def __call__(self, texto: str) -> bytes: ...


class LocutorOpenAI:
    def __init__(self, modelo: str, voz: str, instrucoes: str = INSTRUCOES) -> None:
        cfg = configuracao()
        if cfg.openai_api_key is None:
            raise RuntimeError("OPENAI_API_KEY não configurada")
        self._cliente = AsyncOpenAI(
            api_key=cfg.openai_api_key.get_secret_value(), timeout=cfg.tempo_limite_modelo_s
        )
        self._modelo = modelo
        self._voz = voz
        self._instrucoes = instrucoes

    @property
    def identidade(self) -> str:
        return f"{self._modelo}|{self._voz}|{self._instrucoes}"

    async def __call__(self, texto: str) -> bytes:
        audio = b""
        # Quadros MP3 em sequência tocam como um arquivo só: dá para emendar os trechos.
        for trecho in partir_para_fala(texto):
            resposta = await self._cliente.audio.speech.create(
                model=self._modelo,
                voice=self._voz,
                input=trecho,
                instructions=self._instrucoes,
                response_format="mp3",
            )
            audio += resposta.content
        return audio


def locutor_configurado() -> LocutorOpenAI:
    cfg = configuracao()
    return LocutorOpenAI(cfg.modelo_voz, cfg.voz)


def partir_para_fala(texto: str, limite: int = LIMITE_POR_TRECHO) -> list[str]:
    """Trechos de até `limite` caracteres, cortados em parágrafo ou frase, nunca no meio da palavra
    se houver espaço antes."""
    trechos: list[str] = []
    atual = ""
    for frase in re.split(r"(?<=[.!?;:\n])\s+", texto.strip()):
        while len(frase) > limite:
            corte = frase.rfind(" ", 0, limite)
            corte = corte if corte > 0 else limite
            trechos += [atual] if atual else []
            atual = ""
            trechos.append(frase[:corte])
            frase = frase[corte:].lstrip()
        if atual and len(atual) + 1 + len(frase) > limite:
            trechos.append(atual)
            atual = frase
        else:
            atual = f"{atual} {frase}" if atual else frase
    if atual:
        trechos.append(atual)
    return trechos


async def audio_da_resposta(
    sessao: AsyncSession, armazenamento: Armazenamento, locutor: Locutor, texto: str
) -> bytes:
    chave = hashlib.sha256(f"{locutor.identidade}\n{texto}".encode()).hexdigest()
    guardado = (
        await sessao.execute(
            select(AudioRespostaModelo.sha256).where(AudioRespostaModelo.chave == chave)
        )
    ).scalar_one_or_none()
    if guardado is not None and armazenamento.existe(guardado):
        return armazenamento.ler(guardado)
    audio = await locutor(texto)
    sha256 = armazenamento.salvar(audio)
    # Duas primeiras escutas ao mesmo tempo geram duas vezes; a segunda gravação não falha.
    await sessao.execute(
        insert(AudioRespostaModelo)
        .values(chave=chave, sha256=sha256)
        .on_conflict_do_update(index_elements=["chave"], set_={"sha256": sha256})
    )
    await sessao.commit()
    return audio
