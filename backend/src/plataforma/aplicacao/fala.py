"""A pergunta falada, no site e no WhatsApp: o áudio vira texto, e o texto segue como se a pessoa
o tivesse escrito, pela mesma máscara e pela mesma barreira. O áudio não é guardado."""

import asyncio
from enum import StrEnum
from pathlib import PurePosixPath

from plataforma.aplicacao import anexos
from plataforma.config import configuracao
from plataforma.contratos.orientacao import PERGUNTA_MAXIMA
from plataforma.ingestao.audio import TranscritorAudio, converter_audio, inspecionar_audio


class MotivoDaFala(StrEnum):
    INVALIDO = "invalido"  # não é áudio, veio vazio ou corrompido
    LONGO = "longo"
    SEM_FALA = "sem_fala"


class FalaRecusada(Exception):
    def __init__(self, motivo: MotivoDaFala) -> None:
        super().__init__(motivo)
        self.motivo = motivo


async def entender(nome: str, conteudo: bytes, transcritor: TranscritorAudio) -> str:
    cfg = configuracao()
    try:
        audio = await asyncio.to_thread(anexos.validar, nome, conteudo, cfg.anexo_max_bytes)
    except anexos.Recusado:
        raise FalaRecusada(MotivoDaFala.INVALIDO) from None
    if not audio.tipo_mime.startswith("audio/"):
        raise FalaRecusada(MotivoDaFala.INVALIDO)
    try:
        # Um segundo além do limite basta para saber que passou. A duração se mede no convertido:
        # a gravação do navegador (webm) não a traz no cabeçalho.
        mp3 = await converter_audio(
            conteudo,
            extensao_entrada=PurePosixPath(audio.nome).suffix,
            maximo_s=cfg.fala_maxima_s + 1,
        )
    except RuntimeError:
        raise FalaRecusada(MotivoDaFala.INVALIDO) from None
    duracao = (await inspecionar_audio(mp3, "fala.mp3")).duracao_s
    if duracao is not None and duracao > cfg.fala_maxima_s + 0.5:
        raise FalaRecusada(MotivoDaFala.LONGO)
    texto = (await transcritor.transcrever(mp3, nome_arquivo="fala.mp3")).texto.strip()
    if len(texto) < 2:
        raise FalaRecusada(MotivoDaFala.SEM_FALA)
    return texto[:PERGUNTA_MAXIMA]
