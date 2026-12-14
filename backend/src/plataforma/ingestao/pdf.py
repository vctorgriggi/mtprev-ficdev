"""Análise, manipulação e extração de PDFs (RF02, RF03).

Combina quatro bibliotecas com papéis complementares:
- `pypdf`: metadados rápidos, extração leve de fallback e manipulação de páginas (dividir,
  juntar, rotacionar);
- `pymupdf` (`fitz`): extração direta e ultrarrápida de texto nativo por página;
- `pdfplumber`: preservação de layout visual, tabelas estruturadas (`extract_table`) e
  coordenadas/caixas delimitadoras de palavras;
- `pdf2image`: renderização de páginas digitalizadas/escaneadas em imagem para OCR.
"""

import asyncio
import io
from collections.abc import Sequence
from typing import Any

import pdfplumber
import pymupdf
from pdf2image import convert_from_bytes
from PIL import Image
from pypdf import PdfReader, PdfWriter

from plataforma.config import configuracao
from plataforma.ingestao.contratos import (
    CaixaPalavra,
    ResultadoExtracao,
    TabelaExtraida,
    TrechoExtraido,
)
from plataforma.ingestao.ocr import MotorOCR


def ler_metadados_pdf(conteudo: bytes) -> dict[str, Any]:
    """Lê metadados e contagem de páginas rapidamente usando pypdf."""
    leitor = PdfReader(io.BytesIO(conteudo))
    info = leitor.metadata
    return {
        "total_paginas": len(leitor.pages),
        "criptografado": bool(leitor.is_encrypted),
        "titulo": str(info.title) if info and info.title else None,
        "autor": str(info.author) if info and info.author else None,
        "assunto": str(info.subject) if info and info.subject else None,
        "criador": str(info.creator) if info and info.creator else None,
        "produtor": str(info.producer) if info and info.producer else None,
    }


def dividir_pdf(conteudo: bytes, pagina_inicio: int, pagina_fim: int) -> bytes:
    """Recorta um intervalo inclusivo de páginas (1-indexado) com pypdf."""
    leitor = PdfReader(io.BytesIO(conteudo))
    total = len(leitor.pages)
    if pagina_inicio < 1 or pagina_fim > total or pagina_inicio > pagina_fim:
        raise ValueError(f"intervalo inválido ({pagina_inicio}..{pagina_fim}) para {total} páginas")
    escritor = PdfWriter()
    for indice in range(pagina_inicio - 1, pagina_fim):
        escritor.add_page(leitor.pages[indice])
    saida = io.BytesIO()
    escritor.write(saida)
    return saida.getvalue()


def juntar_pdfs(documentos: Sequence[bytes]) -> bytes:
    """Concatena múltiplos PDFs em um único arquivo com pypdf."""
    if not documentos:
        raise ValueError("informe ao menos um PDF para juntar")
    escritor = PdfWriter()
    for doc in documentos:
        leitor = PdfReader(io.BytesIO(doc))
        for pagina in leitor.pages:
            escritor.add_page(pagina)
    saida = io.BytesIO()
    escritor.write(saida)
    return saida.getvalue()


def rotacionar_pdf(conteudo: bytes, angulo: int, paginas: Sequence[int] | None = None) -> bytes:
    """Rotaciona páginas selecionadas (ou todas) em múltiplos de 90 graus com pypdf."""
    if angulo % 90 != 0:
        raise ValueError("o ângulo de rotação precisa ser múltiplo de 90")
    leitor = PdfReader(io.BytesIO(conteudo))
    alvo = set(paginas) if paginas is not None else set(range(1, len(leitor.pages) + 1))
    escritor = PdfWriter()
    for numero, pagina in enumerate(leitor.pages, start=1):
        if numero in alvo:
            pagina.rotate(angulo)
        escritor.add_page(pagina)
    saida = io.BytesIO()
    escritor.write(saida)
    return saida.getvalue()


def _extrair_texto_pymupdf(conteudo: bytes) -> list[str]:
    """Extração nativa rápida página a página com PyMuPDF."""
    with pymupdf.open(stream=conteudo, filetype="pdf") as doc:
        return [str(pagina.get_text("text") or "").strip() for pagina in doc]


def _extrair_tabelas_e_layout_pdfplumber(
    conteudo: bytes,
    *,
    incluir_palavras: bool = False,
    preservar_layout: bool = False,
) -> tuple[list[str], list[TabelaExtraida], list[CaixaPalavra]]:
    """Extrai texto com layout, tabelas estruturadas e caixas delimitadoras com pdfplumber."""
    textos: list[str] = []
    tabelas: list[TabelaExtraida] = []
    palavras: list[CaixaPalavra] = []
    indice_tabela = 0

    with pdfplumber.open(io.BytesIO(conteudo)) as pdf:
        for num_pagina, pagina in enumerate(pdf.pages, start=1):
            texto_pag = pagina.extract_text(layout=preservar_layout) or ""
            textos.append(texto_pag.strip())

            for bruta in pagina.extract_tables() or []:
                linhas_limpas = [
                    [str(c or "").strip() for c in linha]
                    for linha in bruta
                    if linha and any(str(c or "").strip() for c in linha)
                ]
                if not linhas_limpas:
                    continue
                indice_tabela += 1
                cabecalhos = linhas_limpas[0] if len(linhas_limpas) > 1 else []
                corpo = linhas_limpas[1:] if len(linhas_limpas) > 1 else linhas_limpas
                tabelas.append(
                    TabelaExtraida(
                        indice=indice_tabela,
                        pagina=num_pagina,
                        cabecalhos=cabecalhos,
                        linhas=corpo,
                    )
                )

            if incluir_palavras:
                for p in pagina.extract_words() or []:
                    palavras.append(
                        CaixaPalavra(
                            texto=str(p["text"]),
                            x0=float(p["x0"]),
                            y0=float(p["top"]),
                            x1=float(p["x1"]),
                            y1=float(p["bottom"]),
                            pagina=num_pagina,
                        )
                    )

    return textos, tabelas, palavras


def converter_paginas_para_imagens(
    conteudo: bytes,
    paginas: Sequence[int] | None = None,
    *,
    dpi: int | None = None,
) -> dict[int, Image.Image]:
    """Renderiza páginas de PDF escaneado em imagens PIL usando pdf2image (poppler)."""
    resolucao = dpi or configuracao().ocr_dpi
    if paginas is None:
        imagens = convert_from_bytes(conteudo, dpi=resolucao)
        return {idx: img for idx, img in enumerate(imagens, start=1)}
    resultado: dict[int, Image.Image] = {}
    for numero in sorted(set(paginas)):
        renderizadas = convert_from_bytes(
            conteudo, dpi=resolucao, first_page=numero, last_page=numero
        )
        if renderizadas:
            resultado[numero] = renderizadas[0]
    return resultado


def _renderizar_fallback_pymupdf(
    conteudo: bytes, paginas: Sequence[int], dpi: int
) -> dict[int, Image.Image]:
    """Fallback caso poppler/pdftoppm não esteja presente no host fora do container."""
    imagens: dict[int, Image.Image] = {}
    escala = dpi / 72.0
    matriz = pymupdf.Matrix(escala, escala)
    with pymupdf.open(stream=conteudo, filetype="pdf") as doc:
        for numero in sorted(set(paginas)):
            if 1 <= numero <= len(doc):
                pix = doc[numero - 1].get_pixmap(matrix=matriz)
                imagens[numero] = Image.open(io.BytesIO(pix.tobytes("png"))).convert("RGB")
    return imagens


async def extrair_pdf(
    conteudo: bytes,
    *,
    sha256: str,
    nome_original: str,
    tipo_mime: str = "application/pdf",
    motor_ocr: MotorOCR | None = None,
    incluir_palavras: bool = False,
    preservar_layout: bool = False,
    min_caracteres_pagina: int | None = None,
) -> ResultadoExtracao:
    """Extrai texto, tabelas, metadados e aplica OCR automático nas páginas escaneadas."""
    cfg = configuracao()
    limiar = (
        cfg.ocr_min_caracteres_pagina if min_caracteres_pagina is None else min_caracteres_pagina
    )
    avisos: list[str] = []
    inconsistencias: list[str] = []

    metadados = await asyncio.to_thread(ler_metadados_pdf, conteudo)
    textos_fitz = await asyncio.to_thread(_extrair_texto_pymupdf, conteudo)
    textos_plumber, tabelas, palavras = await asyncio.to_thread(
        _extrair_tabelas_e_layout_pdfplumber,
        conteudo,
        incluir_palavras=incluir_palavras,
        preservar_layout=preservar_layout,
    )

    total_paginas = max(len(textos_fitz), len(textos_plumber), int(metadados["total_paginas"]))
    paginas_para_ocr: list[int] = []
    trechos_por_pagina: dict[int, TrechoExtraido] = {}
    usou_pdfplumber_layout = False

    for numero in range(1, total_paginas + 1):
        t_fitz = textos_fitz[numero - 1] if numero <= len(textos_fitz) else ""
        t_plumber = textos_plumber[numero - 1] if numero <= len(textos_plumber) else ""
        # Quando o layout visual é pedido ou pdfplumber traz substancialmente mais conteúdo,
        # preferimos a saída do pdfplumber; caso contrário ficamos com a extração rápida do PyMuPDF.
        if (preservar_layout and t_plumber) or len(t_plumber) > len(t_fitz) + 20:
            escolhido, metodo_pag = t_plumber, "pdfplumber"
            usou_pdfplumber_layout = True
        else:
            escolhido, metodo_pag = t_fitz, "pymupdf"

        if len(escolhido.strip()) < limiar:
            paginas_para_ocr.append(numero)
            if escolhido.strip():
                trechos_por_pagina[numero] = TrechoExtraido(
                    texto=escolhido.strip(), pagina=numero, metodo=metodo_pag
                )
        else:
            trechos_por_pagina[numero] = TrechoExtraido(
                texto=escolhido.strip(), pagina=numero, metodo=metodo_pag
            )

    if len(paginas_para_ocr) > cfg.ocr_max_paginas:
        inconsistencias.append(
            f"página(s) {paginas_para_ocr[cfg.ocr_max_paginas :]} sem OCR: o limite é de "
            f"{cfg.ocr_max_paginas} páginas digitalizadas por documento"
        )
        paginas_para_ocr = paginas_para_ocr[: cfg.ocr_max_paginas]

    usou_ocr = False
    parcial = False
    if paginas_para_ocr and motor_ocr is not None:
        imagens: dict[int, Image.Image] = {}
        try:
            imagens = await asyncio.to_thread(
                converter_paginas_para_imagens, conteudo, paginas_para_ocr, dpi=cfg.ocr_dpi
            )
        except Exception as erro_poppler:
            avisos.append(
                f"pdf2image indisponível ({erro_poppler}); renderização feita via PyMuPDF"
            )
            imagens = await asyncio.to_thread(
                _renderizar_fallback_pymupdf, conteudo, paginas_para_ocr, cfg.ocr_dpi
            )

        for numero in paginas_para_ocr:
            imagem = imagens.get(numero)
            if imagem is None:
                inconsistencias.append(f"página {numero}: não foi possível renderizar para OCR")
                continue
            try:
                resultado_ocr = await motor_ocr.reconhecer_imagem(imagem)
            except Exception as erro_ocr:
                avisos.append(f"OCR falhou na página {numero}: {erro_ocr}")
                parcial = True
                continue
            texto_ocr = resultado_ocr.texto.strip()
            if texto_ocr:
                usou_ocr = True
                trechos_por_pagina[numero] = TrechoExtraido(
                    texto=texto_ocr,
                    pagina=numero,
                    confianca=resultado_ocr.confianca,
                    metodo=f"ocr:{resultado_ocr.provedor}",
                )
            else:
                inconsistencias.append(f"página {numero}: sem texto legível após OCR")
    elif paginas_para_ocr:
        avisos.append(
            f"página(s) {paginas_para_ocr} com pouco texto nativo e nenhum motor de OCR ativo"
        )

    trechos = [trechos_por_pagina[n] for n in sorted(trechos_por_pagina)]
    if not trechos:
        inconsistencias.append("nenhum texto extraído do PDF")

    metodos: list[str] = ["pypdf", "pymupdf"]
    if tabelas or usou_pdfplumber_layout or incluir_palavras:
        metodos.append("pdfplumber")
    if usou_ocr:
        metodos.append("pdf2image+ocr")

    metadados["paginas_ocr"] = paginas_para_ocr
    metadados["total_tabelas"] = len(tabelas)

    return ResultadoExtracao(
        arquivo_sha256=sha256,
        nome_original=nome_original,
        tipo_mime=tipo_mime,
        formato="pdf",
        sucesso=True,
        parcial=parcial,
        metodo="+".join(metodos),
        texto_completo="\n\n".join(t.texto for t in trechos if t.texto),
        trechos=trechos,
        tabelas=tabelas,
        palavras=palavras,
        metadados=metadados,
        inconsistencias=inconsistencias,
        avisos=avisos,
    )
