"""Orquestrador da camada de ingestão multiformato (RF02, RF03).

Recebe qualquer anexo suportado (PDF textual ou digitalizado, DOCX, XLSX, CSV, JSON,
imagem ou áudio), aciona o extrator correspondente preservando rastreabilidade e nunca
interrompe o fluxo quando um arquivo específico apresenta erro de leitura.
"""

import asyncio
import hashlib
import logging
from pathlib import PurePosixPath
from typing import Any

from plataforma.ingestao.audio import TranscritorAudio, extrair_audio
from plataforma.ingestao.contratos import ResultadoExtracao, TrechoExtraido
from plataforma.ingestao.documentos import extrair_docx
from plataforma.ingestao.imagem import abrir_imagem
from plataforma.ingestao.ocr import MotorOCR
from plataforma.ingestao.pdf import extrair_pdf
from plataforma.ingestao.planilhas import extrair_csv, extrair_json, extrair_xlsx

log = logging.getLogger(__name__)

_EXT_IMAGEM = {".png", ".jpg", ".jpeg", ".webp", ".tif", ".tiff", ".bmp"}
_EXT_AUDIO = {".ogg", ".oga", ".opus", ".mp3", ".wav", ".m4a", ".webm"}


def detectar_formato(nome_original: str, tipo_mime: str) -> str:
    """Identifica o formato lógico a partir do MIME validado e, em fallback, da extensão."""
    mime = tipo_mime.lower().split(";")[0].strip()
    ext = PurePosixPath(nome_original).suffix.lower()
    if mime == "application/pdf" or ext == ".pdf":
        return "pdf"
    if (
        mime == "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        or ext == ".docx"
    ):
        return "docx"
    if (
        mime == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        or ext == ".xlsx"
    ):
        return "xlsx"
    if mime == "text/csv" or ext == ".csv":
        return "csv"
    if mime == "application/json" or ext == ".json":
        return "json"
    if mime.startswith("audio/") or ext in _EXT_AUDIO:
        return "audio"
    if mime.startswith("image/") or ext in _EXT_IMAGEM:
        return "imagem"
    return "desconhecido"


async def extrair_imagem(
    conteudo: bytes,
    *,
    sha256: str,
    nome_original: str,
    tipo_mime: str,
    motor_ocr: MotorOCR | None = None,
) -> ResultadoExtracao:
    """Abre a imagem (Pillow) e aplica OCR (Tesseract padrão ou provedor plugável)."""
    imagem = await asyncio.to_thread(abrir_imagem, conteudo)
    metadados = {"largura": imagem.width, "altura": imagem.height, "modo": imagem.mode}
    if motor_ocr is None:
        return ResultadoExtracao(
            arquivo_sha256=sha256,
            nome_original=nome_original,
            tipo_mime=tipo_mime,
            formato="imagem",
            sucesso=False,
            metodo="imagem",
            erro="nenhum motor de OCR configurado para ler a imagem",
            metadados=metadados,
        )
    resultado_ocr = await motor_ocr.reconhecer_imagem(imagem)
    texto = resultado_ocr.texto.strip()
    inconsistencias = [] if texto else ["nenhum texto reconhecido na imagem"]
    trechos = (
        [
            TrechoExtraido(
                texto=texto,
                pagina=1,
                confianca=resultado_ocr.confianca,
                metodo=f"ocr:{resultado_ocr.provedor}",
            )
        ]
        if texto
        else []
    )
    return ResultadoExtracao(
        arquivo_sha256=sha256,
        nome_original=nome_original,
        tipo_mime=tipo_mime,
        formato="imagem",
        sucesso=True,
        metodo=f"ocr:{resultado_ocr.provedor}",
        texto_completo=texto,
        trechos=trechos,
        metadados={**metadados, "ocr": resultado_ocr.detalhes},
        inconsistencias=inconsistencias,
    )


def _sem_nulos(valor: Any) -> Any:
    if isinstance(valor, str):
        return valor.replace("\x00", "")
    if isinstance(valor, list):
        return [_sem_nulos(v) for v in valor]
    if isinstance(valor, dict):
        return {k: _sem_nulos(v) for k, v in valor.items()}
    return valor


async def extrair_anexo(
    conteudo: bytes,
    *,
    nome_original: str,
    tipo_mime: str,
    sha256: str | None = None,
    motor_ocr: MotorOCR | None = None,
    transcritor: TranscritorAudio | None = None,
    incluir_palavras_pdf: bool = False,
    preservar_layout_pdf: bool = False,
    diarizar_audio: bool = False,
) -> ResultadoExtracao:
    """Extrai conteúdo estruturado e rastreável de um anexo sem interromper o serviço em falhas."""
    resultado = await _extrair_anexo(
        conteudo,
        nome_original=nome_original,
        tipo_mime=tipo_mime,
        sha256=sha256,
        motor_ocr=motor_ocr,
        transcritor=transcritor,
        incluir_palavras_pdf=incluir_palavras_pdf,
        preservar_layout_pdf=preservar_layout_pdf,
        diarizar_audio=diarizar_audio,
    )
    # O Postgres recusa \x00 em texto e JSONB: um PDF ou planilha com o caractere derrubaria o
    # pedido inteiro ao gravar a leitura ou o dicionário.
    return ResultadoExtracao.model_validate(_sem_nulos(resultado.model_dump(mode="json")))


async def _extrair_anexo(
    conteudo: bytes,
    *,
    nome_original: str,
    tipo_mime: str,
    sha256: str | None,
    motor_ocr: MotorOCR | None,
    transcritor: TranscritorAudio | None,
    incluir_palavras_pdf: bool,
    preservar_layout_pdf: bool,
    diarizar_audio: bool,
) -> ResultadoExtracao:
    hash_arquivo = sha256 or hashlib.sha256(conteudo).hexdigest()
    formato = detectar_formato(nome_original, tipo_mime)

    try:
        if formato == "pdf":
            return await extrair_pdf(
                conteudo,
                sha256=hash_arquivo,
                nome_original=nome_original,
                tipo_mime=tipo_mime,
                motor_ocr=motor_ocr,
                incluir_palavras=incluir_palavras_pdf,
                preservar_layout=preservar_layout_pdf,
            )
        if formato == "docx":
            return await asyncio.to_thread(
                extrair_docx,
                conteudo,
                sha256=hash_arquivo,
                nome_original=nome_original,
                tipo_mime=tipo_mime,
            )
        if formato == "xlsx":
            return await asyncio.to_thread(
                extrair_xlsx,
                conteudo,
                sha256=hash_arquivo,
                nome_original=nome_original,
                tipo_mime=tipo_mime,
            )
        if formato == "csv":
            return await asyncio.to_thread(
                extrair_csv,
                conteudo,
                sha256=hash_arquivo,
                nome_original=nome_original,
                tipo_mime=tipo_mime,
            )
        if formato == "json":
            return await asyncio.to_thread(
                extrair_json,
                conteudo,
                sha256=hash_arquivo,
                nome_original=nome_original,
                tipo_mime=tipo_mime,
            )
        if formato == "audio":
            return await extrair_audio(
                conteudo,
                sha256=hash_arquivo,
                nome_original=nome_original,
                tipo_mime=tipo_mime,
                transcritor=transcritor,
                diarizar=diarizar_audio,
            )
        if formato == "imagem":
            return await extrair_imagem(
                conteudo,
                sha256=hash_arquivo,
                nome_original=nome_original,
                tipo_mime=tipo_mime,
                motor_ocr=motor_ocr,
            )
        return ResultadoExtracao(
            arquivo_sha256=hash_arquivo,
            nome_original=nome_original,
            tipo_mime=tipo_mime,
            formato=formato,
            sucesso=False,
            metodo="nao_suportado",
            erro=f"formato não suportado para extração: {tipo_mime}",
        )
    except Exception as exc:
        # RF02: informar erros de leitura sem interromper o serviço nem perder o pedido.
        log.warning("falha na extração de %s (%s): %s", nome_original, formato, exc)
        return ResultadoExtracao(
            arquivo_sha256=hash_arquivo,
            nome_original=nome_original,
            tipo_mime=tipo_mime,
            formato=formato,
            sucesso=False,
            metodo=formato,
            erro=f"erro na leitura do arquivo: {exc}",
            avisos=[f"extrator {formato} falhou sem interromper o atendimento"],
        )
