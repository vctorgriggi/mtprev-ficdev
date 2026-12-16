"""Processamento de áudio (`ffmpeg`) e transcrição (STT) dos anexos (RF02, RF03).

- `ffmpeg` / `ffprobe`: inspeção e conversão para um formato que a transcrição aceita;
- STT OpenAI (`gpt-4o-mini-transcribe`): transcrição em português.

A leitura da resposta em voz (TTS) é de `plataforma.aplicacao.voz`.
"""

import asyncio
import json
import shutil
import tempfile
from pathlib import Path, PurePosixPath
from typing import Any, Literal, Protocol

from openai import AsyncOpenAI

from plataforma.config import configuracao
from plataforma.ingestao.contratos import (
    MetadadosAudio,
    ResultadoExtracao,
    ResultadoTranscricao,
    TrechoExtraido,
)

_EXTENSOES_CONVERSAO_STT = {".ogg", ".oga", ".opus", ".webm"}


def ffmpeg_disponivel() -> bool:
    return shutil.which("ffmpeg") is not None


def ffprobe_disponivel() -> bool:
    return shutil.which("ffprobe") is not None


async def _rodar_processo(*args: str) -> bytes:
    processo = await asyncio.create_subprocess_exec(
        *args,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout, stderr = await processo.communicate()
    if processo.returncode != 0:
        erro = stderr.decode("utf-8", errors="replace").strip()
        raise RuntimeError(f"falha ao executar {args[0]}: {erro}")
    return stdout


async def inspecionar_audio(conteudo: bytes, nome_arquivo: str = "audio.mp3") -> MetadadosAudio:
    """Extrai duração, codec, taxa de amostragem e canais via `ffprobe`."""
    if not ffprobe_disponivel():
        return MetadadosAudio()
    ext = PurePosixPath(nome_arquivo).suffix.lower() or ".bin"
    with tempfile.TemporaryDirectory() as pasta:
        entrada = Path(pasta) / f"entrada{ext}"
        entrada.write_bytes(conteudo)
        saida = await _rodar_processo(
            "ffprobe",
            "-v",
            "error",
            "-print_format",
            "json",
            "-show_format",
            "-show_streams",
            str(entrada),
        )
    info = json.loads(saida.decode("utf-8", errors="replace"))
    formato = info.get("format") or {}
    streams = [s for s in (info.get("streams") or []) if s.get("codec_type") == "audio"]
    trilha = streams[0] if streams else {}

    def _float(valor: Any) -> float | None:
        try:
            return round(float(valor), 3) if valor is not None else None
        except TypeError, ValueError:
            return None

    def _int(valor: Any) -> int | None:
        try:
            return int(valor) if valor is not None else None
        except TypeError, ValueError:
            return None

    return MetadadosAudio(
        duracao_s=_float(formato.get("duration") or trilha.get("duration")),
        codec=str(trilha["codec_name"]) if trilha.get("codec_name") else None,
        taxa_amostragem_hz=_int(trilha.get("sample_rate")),
        canais=_int(trilha.get("channels")),
        formato=str(formato["format_name"]) if formato.get("format_name") else None,
    )


async def converter_audio(
    conteudo: bytes,
    *,
    extensao_entrada: str,
    formato_saida: Literal["mp3", "wav"] = "mp3",
    maximo_s: float | None = None,
) -> bytes:
    """Converte áudio para MP3 ou WAV mono 16kHz usando `ffmpeg`, até `maximo_s` segundos."""
    if not ffmpeg_disponivel():
        raise RuntimeError("ffmpeg não encontrado no sistema")
    ext = extensao_entrada if extensao_entrada.startswith(".") else f".{extensao_entrada}"
    with tempfile.TemporaryDirectory() as pasta:
        entrada = Path(pasta) / f"entrada{ext}"
        saida = Path(pasta) / f"saida.{formato_saida}"
        entrada.write_bytes(conteudo)
        await _rodar_processo(
            "ffmpeg",
            "-y",
            "-i",
            str(entrada),
            "-ac",
            "1",
            "-ar",
            "16000",
            *(("-t", str(maximo_s)) if maximo_s is not None else ()),
            str(saida),
        )
        return saida.read_bytes()


class TranscritorAudio(Protocol):
    async def transcrever(
        self, conteudo: bytes, *, nome_arquivo: str, idioma: str = "pt"
    ) -> ResultadoTranscricao: ...


class TranscritorOpenAI:
    """Cliente STT da OpenAI."""

    def __init__(self, *, modelo: str | None = None) -> None:
        cfg = configuracao()
        if cfg.openai_api_key is None:
            raise RuntimeError("OPENAI_API_KEY não configurada para transcrição de áudio")
        self._modelo = modelo or cfg.modelo_stt
        self._cliente = AsyncOpenAI(
            api_key=cfg.openai_api_key.get_secret_value(),
            timeout=cfg.tempo_limite_modelo_s,
        )

    async def transcrever(
        self, conteudo: bytes, *, nome_arquivo: str, idioma: str = "pt"
    ) -> ResultadoTranscricao:
        """Transcrição rápida em português com `gpt-4o-mini-transcribe` / `gpt-transcribe`."""
        resposta = await self._cliente.audio.transcriptions.create(
            model=self._modelo,
            file=(nome_arquivo, conteudo),
            language=idioma,
            response_format="json",
        )
        texto = str(getattr(resposta, "text", "") or "").strip()
        return ResultadoTranscricao(texto=texto, modelo=self._modelo, formato_saida="json")


def transcritor_configurado() -> TranscritorOpenAI | None:
    if configuracao().openai_api_key is None:
        return None
    return TranscritorOpenAI()


async def extrair_audio(
    conteudo: bytes,
    *,
    sha256: str,
    nome_original: str,
    tipo_mime: str,
    transcritor: TranscritorAudio | None = None,
    idioma: str = "pt",
) -> ResultadoExtracao:
    """Extrai metadados via ffprobe, normaliza via ffmpeg quando útil e transcreve via STT."""
    avisos: list[str] = []
    inconsistencias: list[str] = []

    meta_audio = MetadadosAudio()
    try:
        meta_audio = await inspecionar_audio(conteudo, nome_original)
    except Exception as erro_probe:
        avisos.append(f"ffprobe não conseguiu inspecionar o áudio: {erro_probe}")

    if transcritor is None:
        return ResultadoExtracao(
            arquivo_sha256=sha256,
            nome_original=nome_original,
            tipo_mime=tipo_mime,
            formato="audio",
            sucesso=False,
            metodo="audio",
            erro="transcritor de áudio não configurado (verifique OPENAI_API_KEY)",
            metadados=meta_audio.model_dump(exclude_none=True),
            avisos=avisos,
        )

    ext = PurePosixPath(nome_original).suffix.lower() or ".mp3"
    nome_envio = nome_original
    dados_envio = conteudo
    metodo_prep = ""

    if ext in _EXTENSOES_CONVERSAO_STT and ffmpeg_disponivel():
        try:
            dados_envio = await converter_audio(conteudo, extensao_entrada=ext, formato_saida="mp3")
            nome_envio = f"{PurePosixPath(nome_original).stem}.mp3"
            metodo_prep = "ffmpeg+"
        except Exception as erro_conv:
            avisos.append(f"conversão ffmpeg falhou ({erro_conv}); enviando formato original")

    transcricao = await transcritor.transcrever(dados_envio, nome_arquivo=nome_envio, idioma=idioma)

    trechos: list[TrechoExtraido] = []
    if transcricao.segmentos:
        for idx, seg in enumerate(transcricao.segmentos, start=1):
            rotulo_tempo = ""
            if seg.inicio_s is not None and seg.fim_s is not None:
                rotulo_tempo = f"{seg.inicio_s:.1f}s-{seg.fim_s:.1f}s"
            secao = " ".join(p for p in [seg.falante, rotulo_tempo] if p) or "áudio"
            trechos.append(
                TrechoExtraido(
                    texto=seg.texto,
                    linha=idx,
                    secao=secao,
                    metodo=transcricao.modelo,
                )
            )
    elif transcricao.texto.strip():
        trechos.append(
            TrechoExtraido(
                texto=transcricao.texto.strip(),
                secao="transcrição de áudio",
                metodo=transcricao.modelo,
            )
        )
    else:
        inconsistencias.append("áudio sem fala reconhecível na transcrição")

    return ResultadoExtracao(
        arquivo_sha256=sha256,
        nome_original=nome_original,
        tipo_mime=tipo_mime,
        formato="audio",
        sucesso=True,
        metodo=f"{metodo_prep}stt:{transcricao.modelo}",
        texto_completo=transcricao.texto,
        trechos=trechos,
        metadados={
            **meta_audio.model_dump(exclude_none=True),
            "modelo_stt": transcricao.modelo,
            "formato_saida": transcricao.formato_saida,
        },
        inconsistencias=inconsistencias,
        avisos=avisos,
    )
