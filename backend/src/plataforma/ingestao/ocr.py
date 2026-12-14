"""OCR local (Tesseract padrão) e provedores plugáveis (EasyOCR, Mistral, OpenAI, Gemini, Groq, HF).

Por privacidade (plano-do-produto §6), documentos de cidadãos usam `tesseract` local por padrão.
Os demais motores ficam disponíveis como adaptadores plugáveis selecionáveis via `OCR_PROVEDOR`
no `.env`, sem inflar a imagem padrão do container.
"""

import asyncio
import base64
import importlib
import logging
from typing import Any, Protocol, cast

import httpx
import numpy as np
import pytesseract
from openai import AsyncOpenAI
from PIL import Image

from plataforma.config import ProvedorOCR, configuracao
from plataforma.ingestao.contratos import ResultadoOCR
from plataforma.ingestao.imagem import imagem_para_base64, imagem_para_bytes, preprocessar_para_ocr

log = logging.getLogger(__name__)

_PROMPT_OCR = (
    "Transcreva fielmente todo o texto visível nesta imagem ou documento em português, "
    "preservando parágrafos, números e tabelas em Markdown. Não invente, resuma nem "
    "complete informações ausentes."
)


class MotorOCR(Protocol):
    @property
    def provedor(self) -> str: ...

    async def reconhecer_imagem(self, imagem: Image.Image) -> ResultadoOCR: ...


class OCRTesseract:
    """OCR clássico executado localmente via Tesseract (`pytesseract`) + pré-processamento."""

    def __init__(self, idioma: str = "por", *, preprocessar: bool = True) -> None:
        self._idioma = idioma
        self._preprocessar = preprocessar

    @property
    def provedor(self) -> str:
        return "tesseract"

    def ler(self, imagem: Image.Image) -> ResultadoOCR:
        """Síncrono, para quem já está fora do event loop (a indexação do acervo)."""
        preparada = preprocessar_para_ocr(imagem) if self._preprocessar else imagem
        dados = pytesseract.image_to_data(
            preparada,
            lang=self._idioma,
            output_type=pytesseract.Output.DICT,
        )
        texto = str(pytesseract.image_to_string(preparada, lang=self._idioma) or "").strip()
        confiancas: list[float] = []
        for conf, palavra in zip(dados.get("conf", []), dados.get("text", []), strict=False):
            if not str(palavra).strip():
                continue
            try:
                valor = float(conf)
            except TypeError, ValueError:
                continue
            if valor >= 0:
                confiancas.append(valor / 100.0)
        media = round(sum(confiancas) / len(confiancas), 4) if confiancas else None
        return ResultadoOCR(
            texto=texto,
            provedor=self.provedor,
            confianca=media,
            detalhes={"idioma": self._idioma, "palavras_reconhecidas": len(confiancas)},
        )

    async def reconhecer_imagem(self, imagem: Image.Image) -> ResultadoOCR:
        return await asyncio.to_thread(self.ler, imagem)


class OCREasyOCR:
    """OCR local baseado em deep learning (opcional; requer extra `ocr-easyocr`)."""

    def __init__(self, idiomas: list[str] | None = None, *, gpu: bool = False) -> None:
        self._idiomas = idiomas or ["pt", "en"]
        self._gpu = gpu
        self._leitor: Any = None

    @property
    def provedor(self) -> str:
        return "easyocr"

    def _obter_leitor(self) -> Any:
        if self._leitor is None:
            try:
                modulo = importlib.import_module("easyocr")
            except ImportError as exc:
                raise RuntimeError(
                    "EasyOCR não instalado. Instale o extra opcional: uv sync --extra ocr-easyocr"
                ) from exc
            self._leitor = modulo.Reader(self._idiomas, gpu=self._gpu)
        return self._leitor

    def _executar(self, imagem: Image.Image) -> ResultadoOCR:
        leitor = self._obter_leitor()
        resultados = leitor.readtext(np.array(imagem.convert("RGB")))
        linhas: list[str] = []
        confiancas: list[float] = []
        for _, texto, conf in resultados:
            limpo = str(texto).strip()
            if limpo:
                linhas.append(limpo)
                confiancas.append(float(conf))
        media = round(sum(confiancas) / len(confiancas), 4) if confiancas else None
        return ResultadoOCR(
            texto="\n".join(linhas),
            provedor=self.provedor,
            confianca=media,
            detalhes={"idiomas": self._idiomas, "blocos": len(linhas)},
        )

    async def reconhecer_imagem(self, imagem: Image.Image) -> ResultadoOCR:
        return await asyncio.to_thread(self._executar, imagem)


class OCRMistral:
    """OCR especializado via Mistral API (`mistral-ocr-latest`), devolvendo Markdown e tabelas."""

    _ENDPOINT = "https://api.mistral.ai/v1/ocr"

    def __init__(
        self, api_key: str, modelo: str = "mistral-ocr-latest", timeout_s: float = 60
    ) -> None:
        self._api_key = api_key
        self._modelo = modelo
        self._timeout_s = timeout_s

    @property
    def provedor(self) -> str:
        return f"mistral:{self._modelo}"

    async def _chamar(self, documento: dict[str, str]) -> ResultadoOCR:
        payload = {
            "model": self._modelo,
            "document": documento,
            "table_format": "html",
        }
        headers = {"Authorization": f"Bearer {self._api_key}", "Content-Type": "application/json"}
        async with httpx.AsyncClient(timeout=self._timeout_s) as cliente:
            resposta = await cliente.post(self._ENDPOINT, json=payload, headers=headers)
            resposta.raise_for_status()
            corpo = resposta.json()

        paginas = corpo.get("pages") or []
        blocos_md = [str(p.get("markdown") or "").strip() for p in paginas if p.get("markdown")]
        tabelas_html = [
            str(t.get("content") or "")
            for p in paginas
            for t in (p.get("tables") or [])
            if t.get("content")
        ]
        return ResultadoOCR(
            texto="\n\n".join(blocos_md),
            provedor=self.provedor,
            tabelas_html=tabelas_html,
            detalhes={"paginas": len(paginas)},
        )

    async def reconhecer_imagem(self, imagem: Image.Image) -> ResultadoOCR:
        b64 = imagem_para_base64(imagem, formato="PNG")
        return await self._chamar(
            {"type": "image_url", "image_url": f"data:image/png;base64,{b64}"}
        )

    async def reconhecer_pdf(self, conteudo_pdf: bytes) -> ResultadoOCR:
        b64 = base64.b64encode(conteudo_pdf).decode("ascii")
        return await self._chamar(
            {"type": "document_url", "document_url": f"data:application/pdf;base64,{b64}"}
        )


class OCROpenAIVisao:
    """OCR multimodal via OpenAI (`gpt-5.6-luna`, `gpt-5.6-terra` ou `gpt-5.6-lunar`)."""

    def __init__(self, api_key: str, modelo: str = "gpt-5.6-luna", timeout_s: float = 60) -> None:
        self._modelo = modelo
        self._cliente = AsyncOpenAI(api_key=api_key, timeout=timeout_s)

    @property
    def provedor(self) -> str:
        return f"openai:{self._modelo}"

    async def reconhecer_imagem(self, imagem: Image.Image) -> ResultadoOCR:
        b64 = imagem_para_base64(imagem, formato="PNG")
        resposta = await self._cliente.chat.completions.create(
            model=self._modelo,
            messages=cast(
                Any,
                [
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": _PROMPT_OCR},
                            {
                                "type": "image_url",
                                "image_url": {"url": f"data:image/png;base64,{b64}"},
                            },
                        ],
                    }
                ],
            ),
        )
        conteudo = resposta.choices[0].message.content if resposta.choices else ""
        return ResultadoOCR(
            texto=str(conteudo or "").strip(),
            provedor=self.provedor,
            detalhes={"modelo": self._modelo},
        )


class OCRGemini:
    """OCR multimodal via Google Gemini (`gemini-3.7-flash`), usando `google-genai` ou REST."""

    def __init__(
        self, api_key: str, modelo: str = "gemini-3.7-flash", timeout_s: float = 60
    ) -> None:
        self._api_key = api_key
        self._modelo = modelo
        self._timeout_s = timeout_s

    @property
    def provedor(self) -> str:
        return f"gemini:{self._modelo}"

    async def reconhecer_imagem(self, imagem: Image.Image) -> ResultadoOCR:
        dados = imagem_para_bytes(imagem, formato="PNG")
        return await self.reconhecer_documento(dados, tipo_mime="image/png")

    async def reconhecer_documento(
        self, conteudo: bytes, *, tipo_mime: str = "application/pdf"
    ) -> ResultadoOCR:
        try:
            genai = importlib.import_module("google.genai")
            tipos = importlib.import_module("google.genai.types")
        except ImportError:
            return await self._via_rest(conteudo, tipo_mime)

        def _executar_sdk() -> str:
            cliente = genai.Client(api_key=self._api_key)
            parte = tipos.Part.from_bytes(data=conteudo, mime_type=tipo_mime)
            resposta = cliente.models.generate_content(
                model=self._modelo,
                contents=[_PROMPT_OCR, parte],
            )
            return str(getattr(resposta, "text", "") or "").strip()

        texto = await asyncio.to_thread(_executar_sdk)
        return ResultadoOCR(
            texto=texto,
            provedor=self.provedor,
            detalhes={"via": "google-genai", "tipo_mime": tipo_mime},
        )

    async def _via_rest(self, conteudo: bytes, tipo_mime: str) -> ResultadoOCR:
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self._modelo}:generateContent"
        )
        b64 = base64.b64encode(conteudo).decode("ascii")
        payload = {
            "contents": [
                {
                    "parts": [
                        {"text": _PROMPT_OCR},
                        {"inline_data": {"mime_type": tipo_mime, "data": b64}},
                    ]
                }
            ]
        }
        async with httpx.AsyncClient(timeout=self._timeout_s) as cliente:
            # No cabeçalho, não na URL: o erro do httpx traz a URL, e ela vai a log e banco.
            resposta = await cliente.post(
                url, headers={"x-goog-api-key": self._api_key}, json=payload
            )
            resposta.raise_for_status()
            corpo = resposta.json()
        partes = (
            corpo.get("candidates", [{}])[0].get("content", {}).get("parts", [])
            if corpo.get("candidates")
            else []
        )
        texto = "\n".join(str(p.get("text", "")).strip() for p in partes if p.get("text"))
        return ResultadoOCR(
            texto=texto.strip(),
            provedor=self.provedor,
            detalhes={"via": "rest", "tipo_mime": tipo_mime},
        )


class OCRGroq:
    """OCR multimodal via Groq API com modelo de pesos abertos (`qwen/qwen3.8-27b`)."""

    _BASE_URL = "https://api.groq.com/openai/v1"

    def __init__(
        self, api_key: str, modelo: str = "qwen/qwen3.8-27b", timeout_s: float = 60
    ) -> None:
        self._modelo = modelo
        self._cliente = AsyncOpenAI(api_key=api_key, base_url=self._BASE_URL, timeout=timeout_s)

    @property
    def provedor(self) -> str:
        return f"groq:{self._modelo}"

    async def reconhecer_imagem(self, imagem: Image.Image) -> ResultadoOCR:
        b64 = imagem_para_base64(imagem, formato="PNG")
        resposta = await self._cliente.chat.completions.create(
            model=self._modelo,
            messages=cast(
                Any,
                [
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": _PROMPT_OCR},
                            {
                                "type": "image_url",
                                "image_url": {"url": f"data:image/png;base64,{b64}"},
                            },
                        ],
                    }
                ],
            ),
        )
        conteudo = resposta.choices[0].message.content if resposta.choices else ""
        return ResultadoOCR(
            texto=str(conteudo or "").strip(),
            provedor=self.provedor,
            detalhes={"modelo": self._modelo},
        )


class OCRHuggingFace:
    """OCR multimodal via Hugging Face Inference API (`Qwen/Qwen3-VL-30B-A3B-Instruct`)."""

    _BASE_URL = "https://router.huggingface.co/v1"

    def __init__(
        self,
        api_key: str,
        modelo: str = "Qwen/Qwen3-VL-30B-A3B-Instruct",
        timeout_s: float = 60,
    ) -> None:
        self._modelo = modelo
        self._cliente = AsyncOpenAI(api_key=api_key, base_url=self._BASE_URL, timeout=timeout_s)

    @property
    def provedor(self) -> str:
        return f"huggingface:{self._modelo}"

    async def reconhecer_imagem(self, imagem: Image.Image) -> ResultadoOCR:
        b64 = imagem_para_base64(imagem, formato="PNG")
        resposta = await self._cliente.chat.completions.create(
            model=self._modelo,
            messages=cast(
                Any,
                [
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": _PROMPT_OCR},
                            {
                                "type": "image_url",
                                "image_url": {"url": f"data:image/png;base64,{b64}"},
                            },
                        ],
                    }
                ],
            ),
        )
        conteudo = resposta.choices[0].message.content if resposta.choices else ""
        return ResultadoOCR(
            texto=str(conteudo or "").strip(),
            provedor=self.provedor,
            detalhes={"modelo": self._modelo},
        )


def criar_motor_ocr(provedor: ProvedorOCR | None = None) -> MotorOCR:
    """Instancia o motor de OCR escolhido ou o configurado no ambiente (`tesseract` por padrão)."""
    cfg = configuracao()
    alvo = provedor or cfg.ocr_provedor

    if alvo == "tesseract":
        return OCRTesseract(idioma=cfg.ocr_idioma)
    if alvo == "easyocr":
        idiomas = ["pt", "en"] if cfg.ocr_idioma.startswith("por") else [cfg.ocr_idioma]
        return OCREasyOCR(idiomas=idiomas)
    if alvo == "mistral":
        if cfg.mistral_api_key is None:
            raise RuntimeError("MISTRAL_API_KEY não configurada para OCR Mistral")
        return OCRMistral(
            api_key=cfg.mistral_api_key.get_secret_value(),
            modelo=cfg.ocr_modelo_mistral,
            timeout_s=cfg.tempo_limite_modelo_s,
        )
    if alvo == "openai":
        if cfg.openai_api_key is None:
            raise RuntimeError("OPENAI_API_KEY não configurada para OCR OpenAI")
        return OCROpenAIVisao(
            api_key=cfg.openai_api_key.get_secret_value(),
            modelo=cfg.ocr_modelo_openai,
            timeout_s=cfg.tempo_limite_modelo_s,
        )
    if alvo == "gemini":
        if cfg.gemini_api_key is None:
            raise RuntimeError("GEMINI_API_KEY não configurada para OCR Gemini")
        return OCRGemini(
            api_key=cfg.gemini_api_key.get_secret_value(),
            modelo=cfg.ocr_modelo_gemini,
            timeout_s=cfg.tempo_limite_modelo_s,
        )
    if alvo == "groq":
        if cfg.groq_api_key is None:
            raise RuntimeError("GROQ_API_KEY não configurada para OCR Groq")
        return OCRGroq(
            api_key=cfg.groq_api_key.get_secret_value(),
            modelo=cfg.ocr_modelo_groq,
            timeout_s=cfg.tempo_limite_modelo_s,
        )
    if alvo == "huggingface":
        if cfg.huggingface_api_key is None:
            raise RuntimeError("HUGGINGFACE_API_KEY não configurada para OCR Hugging Face")
        return OCRHuggingFace(
            api_key=cfg.huggingface_api_key.get_secret_value(),
            modelo=cfg.ocr_modelo_huggingface,
            timeout_s=cfg.tempo_limite_modelo_s,
        )
    raise ValueError(f"provedor de OCR desconhecido: {alvo}")


def motor_ocr_configurado() -> MotorOCR:
    return criar_motor_ocr()


def ocr_disponivel() -> MotorOCR | None:
    """O motor configurado, ou nenhum se falta a chave do provedor: o pedido segue sem OCR, com
    a página digitalizada marcada como não lida, em vez de derrubar o worker."""
    try:
        return criar_motor_ocr()
    except RuntimeError:
        log.exception(
            "OCR_PROVEDOR sem a chave do provedor: anexos digitalizados ficam sem leitura"
        )
        return None
