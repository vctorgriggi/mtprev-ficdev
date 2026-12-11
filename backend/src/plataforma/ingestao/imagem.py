"""Análise, pré-processamento e geração de imagens (Pillow, OpenCV e gpt-image-2).

- `Pillow` (`PIL`): abertura, escala de cinza, ajuste de brilho e binarização básica;
- `OpenCV` (`cv2`): remoção de ruído, correção de inclinação (deskew), contraste adaptativo
  (CLAHE) e binarização adaptativa antes do OCR;
- `gpt-image-2` (OpenAI): geração declarativa de peças visuais institucionais sob demanda.
"""

import base64
import io
from typing import Any, Literal, Protocol

import cv2
import numpy as np
from openai import AsyncOpenAI
from PIL import Image, ImageEnhance, ImageOps

from plataforma.config import configuracao

TamanhoImagem = Literal["1024x1024", "1536x1024", "1024x1536", "auto"]
QualidadeImagem = Literal["low", "medium", "high", "auto"]


def abrir_imagem(conteudo: bytes) -> Image.Image:
    """Abre imagem aplicando orientação EXIF (evita documentos fotografados de lado)."""
    imagem = Image.open(io.BytesIO(conteudo))
    corrigida = ImageOps.exif_transpose(imagem)
    return corrigida.convert("RGB")


def imagem_para_bytes(imagem: Image.Image, formato: str = "PNG") -> bytes:
    saida = io.BytesIO()
    imagem.save(saida, format=formato)
    return saida.getvalue()


def imagem_para_base64(imagem: Image.Image, formato: str = "PNG") -> str:
    return base64.b64encode(imagem_para_bytes(imagem, formato=formato)).decode("ascii")


def ajustar_brilho(imagem: Image.Image, fator: float = 1.15) -> Image.Image:
    """Pré-processamento básico com Pillow: ajusta brilho (1.0 = original)."""
    return ImageEnhance.Brightness(imagem).enhance(fator)


def escala_de_cinza_pillow(imagem: Image.Image) -> Image.Image:
    """Converte a imagem para escala de cinza usando Pillow."""
    return ImageOps.grayscale(imagem)


def binarizar_pillow(imagem: Image.Image, limiar: int = 160) -> Image.Image:
    """Binarização simples em preto e branco via Pillow."""
    cinza = escala_de_cinza_pillow(imagem)
    return cinza.point(lambda px: 255 if px > limiar else 0, mode="1").convert("L")


def _pil_para_cv2_cinza(imagem: Image.Image) -> Any:
    arr = np.array(imagem.convert("RGB"))
    return cv2.cvtColor(arr, cv2.COLOR_RGB2GRAY)


def corrigir_inclinacao(cinza: Any) -> Any:
    """Deskew via OpenCV: estima o ângulo do bloco de texto e corrige inclinações leves."""
    invertida = cv2.bitwise_not(cinza)
    _, limiarizada = cv2.threshold(invertida, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)
    coordenadas = np.column_stack(np.where(limiarizada > 0))
    if len(coordenadas) < 50:
        return cinza

    angulo = float(cv2.minAreaRect(coordenadas)[-1])
    if angulo < -45:
        angulo = -(90 + angulo)
    elif angulo > 45:
        angulo = 90 - angulo
    else:
        angulo = -angulo

    # Ignora micro-inclinações e rotações extremas (evita virar páginas já retas).
    if abs(angulo) < 0.5 or abs(angulo) > 25.0:
        return cinza

    altura, largura = cinza.shape[:2]
    centro = (largura / 2.0, altura / 2.0)
    matriz = cv2.getRotationMatrix2D(centro, angulo, 1.0)
    return cv2.warpAffine(
        cinza,
        matriz,
        (largura, altura),
        flags=cv2.INTER_CUBIC,
        borderMode=cv2.BORDER_REPLICATE,
    )


def preprocessar_para_ocr(
    imagem: Image.Image,
    *,
    corrigir_angulo: bool = True,
    binarizar: bool = True,
    brilho: float | None = None,
) -> Image.Image:
    """Pipeline Pillow + OpenCV para melhorar nitidez de documentos escaneados antes do OCR."""
    base = ajustar_brilho(imagem, brilho) if brilho is not None else imagem
    cinza = _pil_para_cv2_cinza(base)

    # Contraste adaptativo (CLAHE) ajuda em páginas amareladas ou com sombra.
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    contrastada = clahe.apply(cinza)

    # Remoção leve de ruído preservando bordas das letras.
    sem_ruido = cv2.fastNlMeansDenoising(
        contrastada, None, h=10, templateWindowSize=7, searchWindowSize=21
    )

    alinhada = corrigir_inclinacao(sem_ruido) if corrigir_angulo else sem_ruido

    if binarizar:
        final = cv2.adaptiveThreshold(
            alinhada,
            255,
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY,
            31,
            11,
        )
    else:
        final = alinhada

    return Image.fromarray(final)


class GeradorImagem(Protocol):
    async def gerar(
        self,
        prompt: str,
        *,
        tamanho: TamanhoImagem = "1024x1024",
        qualidade: QualidadeImagem = "medium",
    ) -> bytes: ...


class GeradorImagemOpenAI:
    """Geração declarativa de peças visuais institucionais via OpenAI (`gpt-image-2`)."""

    def __init__(self, modelo: str | None = None) -> None:
        cfg = configuracao()
        if cfg.openai_api_key is None:
            raise RuntimeError("OPENAI_API_KEY não configurada")
        self._modelo = modelo or cfg.modelo_imagem
        self._cliente = AsyncOpenAI(
            api_key=cfg.openai_api_key.get_secret_value(),
            timeout=cfg.tempo_limite_modelo_s,
        )

    async def gerar(
        self,
        prompt: str,
        *,
        tamanho: TamanhoImagem = "1024x1024",
        qualidade: QualidadeImagem = "medium",
    ) -> bytes:
        resposta = await self._cliente.images.generate(
            model=self._modelo,
            prompt=prompt,
            size=tamanho,
            quality=qualidade,
        )
        dados = resposta.data or []
        if not dados or not dados[0].b64_json:
            raise RuntimeError("API de imagem não retornou conteúdo base64")
        return base64.b64decode(dados[0].b64_json)


def gerador_imagem_configurado() -> GeradorImagemOpenAI:
    return GeradorImagemOpenAI()
