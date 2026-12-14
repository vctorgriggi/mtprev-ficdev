"""Camada de ingestão multiformato (RF02, RF03): PDF, OCR, imagens, planilhas, DOCX e áudio."""

from plataforma.ingestao.audio import (
    TranscritorAudio,
    TranscritorOpenAI,
    converter_audio,
    extrair_audio,
    ffmpeg_disponivel,
    inspecionar_audio,
    transcritor_configurado,
)
from plataforma.ingestao.contratos import (
    MetadadosAudio,
    ResultadoExtracao,
    ResultadoOCR,
    ResultadoTranscricao,
    SegmentoAudio,
    TabelaExtraida,
    TrechoExtraido,
)
from plataforma.ingestao.documentos import extrair_docx
from plataforma.ingestao.extrator import detectar_formato, extrair_anexo, extrair_imagem
from plataforma.ingestao.imagem import (
    abrir_imagem,
    ajustar_brilho,
    corrigir_inclinacao,
    preprocessar_para_ocr,
)
from plataforma.ingestao.ocr import (
    MotorOCR,
    OCREasyOCR,
    OCRGemini,
    OCRGroq,
    OCRHuggingFace,
    OCRMistral,
    OCROpenAIVisao,
    OCRTesseract,
    criar_motor_ocr,
    motor_ocr_configurado,
)
from plataforma.ingestao.pdf import (
    converter_paginas_para_imagens,
    extrair_pdf,
    ler_metadados_pdf,
)
from plataforma.ingestao.planilhas import (
    extrair_csv,
    extrair_json,
    extrair_xlsx,
)

__all__ = [
    "MetadadosAudio",
    "MotorOCR",
    "OCREasyOCR",
    "OCRGemini",
    "OCRGroq",
    "OCRHuggingFace",
    "OCRMistral",
    "OCROpenAIVisao",
    "OCRTesseract",
    "ResultadoExtracao",
    "ResultadoOCR",
    "ResultadoTranscricao",
    "SegmentoAudio",
    "TabelaExtraida",
    "TranscritorAudio",
    "TranscritorOpenAI",
    "TrechoExtraido",
    "abrir_imagem",
    "ajustar_brilho",
    "converter_audio",
    "converter_paginas_para_imagens",
    "corrigir_inclinacao",
    "criar_motor_ocr",
    "detectar_formato",
    "extrair_anexo",
    "extrair_audio",
    "extrair_csv",
    "extrair_docx",
    "extrair_imagem",
    "extrair_json",
    "extrair_pdf",
    "extrair_xlsx",
    "ffmpeg_disponivel",
    "inspecionar_audio",
    "ler_metadados_pdf",
    "motor_ocr_configurado",
    "preprocessar_para_ocr",
    "transcritor_configurado",
]
