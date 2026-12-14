"""Testes da ingestão multiformato (RF02, RF03) e integração com o agente/worker.

Todos os arquivos (PDF, DOCX, XLSX, CSV, JSON, imagem e WAV) são gerados em memória
com dados fictícios, sem depender de chaves externas nem rede.
"""

import asyncio
import io
import math
import struct
import wave
from pathlib import Path

import httpx
import pandas as pd
import pymupdf
import pytest
from arq import Retry
from docx import Document
from httpx import AsyncClient
from openpyxl import Workbook
from PIL import Image, ImageDraw
from sqlalchemy.ext.asyncio import AsyncSession

from plataforma import worker
from plataforma.agente import processar as processar_modulo
from plataforma.agente.contratos import (
    CampoInformado,
    Entrada,
    Proposicao,
    Proposta,
    TrechoCitado,
)
from plataforma.agente.ferramentas import verificar_documentacao
from plataforma.agente.processar import (
    extrair_anexos_da_solicitacao,
    montar_dicionario,
    montar_entrada,
)
from plataforma.aplicacao import extracoes, revisao, solicitacoes
from plataforma.armazenamento import ArmazenamentoLocal
from plataforma.auditoria import consultas
from plataforma.config import configuracao
from plataforma.contratos.enums import Canal, CodigoServico, SituacaoSolicitacao
from plataforma.ingestao import (
    OCRTesseract,
    ResultadoOCR,
    ResultadoTranscricao,
    SegmentoAudio,
    abrir_imagem,
    agrupar_dataframe,
    ajustar_brilho,
    binarizar_pillow,
    concatenar_audios,
    converter_audio,
    cortar_audio,
    criar_motor_ocr,
    dividir_pdf,
    escala_de_cinza_pillow,
    exportar_csv_registros,
    extrair_anexo,
    extrair_audio,
    extrair_csv,
    extrair_docx,
    extrair_json,
    extrair_pdf,
    extrair_xlsx,
    ffmpeg_disponivel,
    inspecionar_audio,
    juntar_pdfs,
    ler_metadados_pdf,
    preprocessar_para_ocr,
    rotacionar_pdf,
)
from plataforma.ingestao.audio import FormatoLegenda
from plataforma.ingestao.contratos import ResultadoExtracao
from plataforma.ingestao.ocr import OCRGemini
from plataforma.nucleo.barreira import REGRA
from plataforma.persistencia.modelos import SolicitacaoModelo
from plataforma.worker import iniciar_processamento


def _pdf_nativo_com_tabela() -> bytes:
    doc = pymupdf.open()
    pag1 = doc.new_page(width=595, height=842)
    pag1.insert_text(
        (50, 70),
        "Declaracao de tempo de contribuicao no servico publico estadual.\n"
        "Ingresso no cargo efetivo em 12/03/2008 com 18 anos de contribuicao.\n"
        "CPF ficticio 111.222.333-00 e e-mail teste@exemplo.invalid.",
        fontsize=12,
    )
    # Desenha uma grade simples de tabela 2x2 para validar extração estruturada do pdfplumber.
    x0, y0, largura, altura = 50, 180, 220, 30
    linhas_tab = [["Orgao", "Periodo"], ["SEFAZ-MT", "2008 a 2026"]]
    for i, linha in enumerate(linhas_tab):
        for j, celula in enumerate(linha):
            rect = pymupdf.Rect(
                x0 + j * largura,
                y0 + i * altura,
                x0 + (j + 1) * largura,
                y0 + (i + 1) * altura,
            )
            pag1.draw_rect(rect, color=(0, 0, 0), width=1)
            pag1.insert_text((rect.x0 + 8, rect.y0 + 20), celula, fontsize=11)

    pag2 = doc.new_page(width=595, height=842)
    pag2.insert_text(
        (50, 70),
        "Segunda pagina do documento de comprovacao previdenciaria do servidor.",
        fontsize=12,
    )
    doc.set_metadata({"title": "Comprovante Teste", "author": "MTPrev Demo"})
    conteudo = bytes(doc.tobytes())
    doc.close()
    return conteudo


def _pdf_digitalizado() -> bytes:
    """PDF sem camada de texto nativo: apenas uma página rasterizada com texto desenhado."""
    img = Image.new("RGB", (600, 180), color="white")
    desenho = ImageDraw.Draw(img)
    desenho.text((30, 70), "MTPREV CERTIDAO 2026", fill="black")
    buf_img = io.BytesIO()
    img.save(buf_img, format="PNG")

    doc = pymupdf.open()
    pagina = doc.new_page(width=600, height=180)
    pagina.insert_image(pagina.rect, stream=buf_img.getvalue())
    conteudo = bytes(doc.tobytes())
    doc.close()
    return conteudo


def _docx_teste() -> bytes:
    doc = Document()
    doc.add_paragraph("Requerimento de aposentadoria voluntaria.")
    doc.add_paragraph("Tempo total declarado: 25 anos no cargo efetivo.")
    tabela = doc.add_table(rows=2, cols=2)
    tabela.cell(0, 0).text = "Documento"
    tabela.cell(0, 1).text = "Situacao"
    tabela.cell(1, 0).text = "RG"
    tabela.cell(1, 1).text = "Anexado"
    saida = io.BytesIO()
    doc.save(saida)
    return saida.getvalue()


def _xlsx_teste() -> bytes:
    wb = Workbook()
    aba1 = wb.active
    assert aba1 is not None
    aba1.title = "Vinculos"
    aba1.append(["Orgao", "Anos", "Cargo"])
    aba1.append(["SEFAZ-MT", 10, "Analista"])
    aba1.append(["SEFAZ-MT", 10, "Analista"])  # duplicada de propósito
    aba1.append(["SEDUC-MT", 5, None])  # ausente de propósito

    aba2 = wb.create_sheet("Resumo")
    aba2.append(["Indicador", "Valor"])
    aba2.append(["Total", 25])

    saida = io.BytesIO()
    wb.save(saida)
    return saida.getvalue()


def _wav_teste(duracao_s: float = 0.5, taxa: int = 16000) -> bytes:
    amostras = int(duracao_s * taxa)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(taxa)
        frames = bytearray()
        for i in range(amostras):
            valor = int(12000 * math.sin(2 * math.pi * 440 * i / taxa))
            frames.extend(struct.pack("<h", valor))
        wav.writeframes(bytes(frames))
    return buf.getvalue()


class MotorOCRFalso:
    @property
    def provedor(self) -> str:
        return "falso"

    async def reconhecer_imagem(self, imagem: Image.Image) -> ResultadoOCR:
        assert imagem.width > 0 and imagem.height > 0
        return ResultadoOCR(
            texto="Certidao digitalizada reconhecida via OCR no ano 2026.",
            provedor=self.provedor,
            confianca=0.95,
        )


class TranscritorFalso:
    async def transcrever(
        self, conteudo: bytes, *, nome_arquivo: str, idioma: str = "pt"
    ) -> ResultadoTranscricao:
        assert len(conteudo) > 0 and idioma == "pt"
        return ResultadoTranscricao(
            texto="Solicito informacoes sobre pensao por morte para conjuge.",
            modelo="gpt-4o-mini-transcribe",
            formato_saida="json",
        )

    async def gerar_legendas(
        self,
        conteudo: bytes,
        *,
        nome_arquivo: str,
        formato: FormatoLegenda = "srt",
        idioma: str = "pt",
    ) -> ResultadoTranscricao:
        legenda = "1\n00:00:00,000 --> 00:00:02,000\nSolicito informacoes sobre pensao."
        return ResultadoTranscricao(
            texto=legenda,
            modelo="whisper-1",
            formato_saida=formato,
            legendas=legenda,
        )

    async def transcrever_com_diarizacao(
        self, conteudo: bytes, *, nome_arquivo: str, idioma: str = "pt"
    ) -> ResultadoTranscricao:
        return ResultadoTranscricao(
            texto="[Falante 1] Bom dia.\n[Falante 2] Preciso da certidao.",
            modelo="gpt-4o-transcribe-diarize",
            formato_saida="diarized_json",
            segmentos=[
                SegmentoAudio(texto="Bom dia.", inicio_s=0.0, fim_s=1.2, falante="Falante 1"),
                SegmentoAudio(
                    texto="Preciso da certidao.", inicio_s=1.3, fim_s=3.0, falante="Falante 2"
                ),
            ],
        )


async def test_pdf_nativo_extrai_metadados_texto_tabelas_e_palavras() -> None:
    pdf = _pdf_nativo_com_tabela()
    meta = ler_metadados_pdf(pdf)
    assert meta["total_paginas"] == 2
    assert meta["titulo"] == "Comprovante Teste"

    # Manipulação de páginas via pypdf: dividir, juntar e rotacionar.
    so_pag1 = dividir_pdf(pdf, 1, 1)
    assert ler_metadados_pdf(so_pag1)["total_paginas"] == 1
    junto = juntar_pdfs([so_pag1, so_pag1])
    assert ler_metadados_pdf(junto)["total_paginas"] == 2
    rotacionado = rotacionar_pdf(so_pag1, 90)
    assert ler_metadados_pdf(rotacionado)["total_paginas"] == 1

    resultado = await extrair_pdf(
        pdf,
        sha256="a" * 64,
        nome_original="comprovante.pdf",
        incluir_palavras=True,
        preservar_layout=True,
    )
    assert resultado.sucesso is True
    assert len(resultado.trechos) == 2
    assert resultado.trechos[0].pagina == 1
    assert resultado.trechos[1].pagina == 2
    assert "12/03/2008" in resultado.texto_completo
    assert len(resultado.tabelas) >= 1
    assert resultado.tabelas[0].cabecalhos == ["Orgao", "Periodo"]
    assert ["SEFAZ-MT", "2008 a 2026"] in resultado.tabelas[0].linhas
    assert len(resultado.palavras) > 0


async def test_pdf_digitalizado_aciona_pdf2image_e_ocr() -> None:
    pdf = _pdf_digitalizado()
    resultado = await extrair_pdf(
        pdf,
        sha256="b" * 64,
        nome_original="escaneado.pdf",
        motor_ocr=MotorOCRFalso(),
    )
    assert resultado.sucesso is True
    assert "ocr" in resultado.metodo
    assert resultado.trechos[0].pagina == 1
    assert resultado.trechos[0].confianca == 0.95
    assert "2026" in resultado.texto_completo


def test_docx_extrai_paragrafos_e_tabelas() -> None:
    resultado = extrair_docx(_docx_teste(), sha256="c" * 64, nome_original="requerimento.docx")
    assert resultado.sucesso is True
    assert len(resultado.trechos) == 2
    assert resultado.trechos[0].linha == 1
    assert "25 anos" in resultado.texto_completo
    assert len(resultado.tabelas) == 1
    assert resultado.tabelas[0].cabecalhos == ["Documento", "Situacao"]


def test_csv_xlsx_e_json_extraem_com_rastreabilidade_e_qualidade() -> None:
    csv_bytes = "nome;vinculo;anos\nFulana;conjuge;10\nFulana;conjuge;10\nBeltrano;;5\n".encode(
        "cp1252"
    )
    res_csv = extrair_csv(csv_bytes, sha256="d" * 64, nome_original="dependentes.csv")
    assert res_csv.sucesso is True
    assert res_csv.metadados["delimitador"] == ";"
    assert res_csv.metadados["duplicadas"] == 1
    assert res_csv.metadados["ausentes_por_coluna"]["vinculo"] == 1
    assert res_csv.trechos[0].linha == 2
    assert any("duplicada" in i for i in res_csv.inconsistencias)

    df = pd.DataFrame([{"orgao": "SEFAZ", "anos": 10}, {"orgao": "SEFAZ", "anos": 5}])
    agrupado = agrupar_dataframe(df, "orgao", "anos")
    assert float(agrupado.loc[0, "sum"]) == 15.0
    exportado = exportar_csv_registros([{"a": 1, "b": "x"}])
    assert exportado == "a;b\n1;x\n"

    res_xlsx = extrair_xlsx(_xlsx_teste(), sha256="e" * 64, nome_original="vinculos.xlsx")
    assert res_xlsx.sucesso is True
    assert res_xlsx.metadados["abas"] == ["Vinculos", "Resumo"]
    assert len(res_xlsx.tabelas) == 2
    assert res_xlsx.trechos[0].secao == "Vinculos"
    assert res_xlsx.trechos[0].linha == 2
    assert any("duplicada" in i for i in res_xlsx.inconsistencias)

    res_json = extrair_json(
        b'{"servico": "MTP03", "vinculo": "conjuge", "observacao": null}',
        sha256="f" * 64,
        nome_original="dados.json",
    )
    assert res_json.sucesso is True
    assert "conjuge" in res_json.texto_completo
    assert any("observacao" in i for i in res_json.inconsistencias)


async def test_preprocessamento_imagem_e_tesseract_local() -> None:
    img = Image.new("RGB", (420, 120), color="white")
    desenho = ImageDraw.Draw(img)
    desenho.text((20, 45), "MTPREV 2026", fill="black")
    buf = io.BytesIO()
    img.save(buf, format="PNG")

    aberta = abrir_imagem(buf.getvalue())
    assert aberta.mode == "RGB"
    assert escala_de_cinza_pillow(ajustar_brilho(aberta, 1.05)).mode == "L"
    assert binarizar_pillow(aberta).mode == "L"
    tratada = preprocessar_para_ocr(aberta)
    assert tratada.size == aberta.size

    # Valida Tesseract real instalado no ambiente.
    motor = OCRTesseract(idioma="por", preprocessar=False)
    res_ocr = await motor.reconhecer_imagem(aberta)
    assert res_ocr.provedor == "tesseract"
    assert isinstance(res_ocr.texto, str)


def test_provedores_ocr_plugaveis_validam_chaves(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("MISTRAL_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.delenv("HUGGINGFACE_API_KEY", raising=False)
    from plataforma.config import configuracao

    configuracao.cache_clear()
    try:
        assert criar_motor_ocr("tesseract").provedor == "tesseract"
        assert criar_motor_ocr("easyocr").provedor == "easyocr"
        for provedor in ("mistral", "gemini", "groq", "huggingface"):
            with pytest.raises(RuntimeError):
                criar_motor_ocr(provedor)
    finally:
        configuracao.cache_clear()


async def test_audio_ffmpeg_e_transcricao_com_diarizacao() -> None:
    wav = _wav_teste(duracao_s=0.6)
    if ffmpeg_disponivel():
        meta = await inspecionar_audio(wav, "fala.wav")
        assert meta.codec is not None
        assert meta.duracao_s is not None and meta.duracao_s > 0.3

        mp3 = await converter_audio(wav, extensao_entrada=".wav", formato_saida="mp3")
        assert len(mp3) > 100

        corte = await cortar_audio(
            wav, extensao_entrada=".wav", inicio_s=0.1, fim_s=0.4, formato_saida="wav"
        )
        assert len(corte) > 44

        junto = await concatenar_audios([wav, wav], extensao_entrada=".wav", formato_saida="wav")
        meta_junto = await inspecionar_audio(junto, "junto.wav")
        assert meta_junto.duracao_s is not None and meta_junto.duracao_s >= 1.0

    transcritor = TranscritorFalso()
    res = await extrair_audio(
        wav,
        sha256="1" * 64,
        nome_original="relato.wav",
        tipo_mime="audio/wav",
        transcritor=transcritor,
    )
    assert res.sucesso is True
    assert "pensao por morte" in res.texto_completo

    res_diar = await extrair_audio(
        wav,
        sha256="2" * 64,
        nome_original="ata.wav",
        tipo_mime="audio/wav",
        transcritor=transcritor,
        diarizar=True,
    )
    assert res_diar.sucesso is True
    assert len(res_diar.trechos) == 2
    assert res_diar.trechos[0].secao and "Falante 1" in res_diar.trechos[0].secao

    sem_stt = await extrair_audio(
        wav,
        sha256="3" * 64,
        nome_original="relato.wav",
        tipo_mime="audio/wav",
        transcritor=None,
    )
    assert sem_stt.sucesso is False


async def test_extrair_anexo_corrompido_nao_interrompe_servico() -> None:
    res = await extrair_anexo(
        b"%PDF-1.7 corrompido",
        nome_original="quebrado.pdf",
        tipo_mime="application/pdf",
    )
    assert res.sucesso is False
    assert res.erro is not None


async def test_worker_extrai_anexos_mascara_pii_e_rastreia_origem_no_dicionario(
    cliente: AsyncClient,
    sessao: AsyncSession,
    armazenamento: ArmazenamentoLocal,
) -> None:
    pdf = _pdf_nativo_com_tabela()
    entradas_recebidas: list[Entrada] = []

    async def proponente_falso(entrada: Entrada) -> Proposicao:
        entradas_recebidas.append(entrada)
        return Proposicao(
            proposta=Proposta(
                categoria=CodigoServico.MTP03,
                tipo_pedido="requerimento",
                campos=[
                    CampoInformado(
                        nome="ingresso",
                        valor="12/03/2008",
                        trecho="Ingresso no cargo efetivo em 12/03/2008",
                    )
                ],
                pendencias=["Certidão de óbito original"],
                conclusao="Identificada declaração de tempo anexada; prazo oficial de 30 dias.",
                fundamentos=["Ficha MTP03 e anexo enviado"],
                fontes=[
                    TrechoCitado(documento_id="MTPREV-DOC-03", trecho="- Até 30 dias corridos")
                ],
                minuta=(
                    "Recebemos sua solicitação referente ao vínculo iniciado em 12/03/2008. "
                    "O prazo de análise é de até 30 dias corridos."
                ),
            )
        )

    r = await cliente.post(
        "/solicitacoes",
        data={"servico": "MTP03", "texto": "Envio em anexo minha declaração."},
        files=[("arquivos", ("declaracao.pdf", pdf, "application/pdf"))],
    )
    assert r.status_code == 201, r.text
    protocolo = r.json()["protocolo"]

    resultado = await iniciar_processamento(
        {
            "proponente": proponente_falso,
            "armazenamento": armazenamento,
            "motor_ocr": MotorOCRFalso(),
            "transcritor": TranscritorFalso(),
            "job_try": 1,
        },
        protocolo,
    )
    assert resultado == "aguardando_revisao"
    assert len(entradas_recebidas) == 1

    # Conteúdo do anexo chegou ao agente, mas sem CPF nem e-mail (minimização).
    anexos_entrada = entradas_recebidas[0].anexos_extraidos
    assert len(anexos_entrada) == 1
    assert anexos_entrada[0].sucesso is True
    assert "12/03/2008" in anexos_entrada[0].conteudo_mascarado
    assert "111.222.333-00" not in anexos_entrada[0].conteudo_mascarado
    assert "teste@exemplo.invalid" not in anexos_entrada[0].conteudo_mascarado

    solicitacao = await solicitacoes.buscar(sessao, protocolo)
    assert solicitacao is not None
    dicionario = await revisao.ultimo_dicionario(sessao, solicitacao)
    assert dicionario is not None
    assert dicionario.minuta_resposta is not None
    barreira = next(v for v in dicionario.verificacoes if v.regra == REGRA)
    assert barreira.resultado == "ok"

    # Origem do campo extraído aponta para o anexo e página exata.
    origem_ingresso = dicionario.dados_extraidos["ingresso"].origem
    assert origem_ingresso.tipo == "anexo"
    assert origem_ingresso.arquivo_sha256 == solicitacao.arquivos[0].sha256
    assert origem_ingresso.pagina == 1

    # Auditoria registrou tanto a ingestão quanto a proposição do agente.
    trilha = await consultas.trilha(sessao, protocolo=protocolo)
    etapas = [e.etapa for e in trilha]
    assert "ingestao.extrair" in etapas
    leitura = next(e for e in trilha if e.etapa == "ingestao.extrair")
    assert leitura.ferramenta == "extrair_anexo"
    assert "agente.propor" in etapas


async def test_nova_rodada_usa_a_leitura_guardada_e_troca_de_leitor_le_de_novo(
    cliente: AsyncClient,
    sessao: AsyncSession,
    armazenamento: ArmazenamentoLocal,
    tmp_path: Path,
) -> None:
    docx = _docx_teste()
    r = await cliente.post(
        "/solicitacoes",
        data={"servico": "MTP01", "texto": "Segue o requerimento em anexo."},
        files=[("arquivos", ("requerimento.docx", docx, "application/octet-stream"))],
    )
    assert r.status_code == 201, r.text
    solicitacao = await solicitacoes.buscar(sessao, r.json()["protocolo"])
    assert solicitacao is not None

    primeira = await extrair_anexos_da_solicitacao(
        sessao, solicitacao, armazenamento=armazenamento, motor_ocr=MotorOCRFalso()
    )
    assert primeira[0].sucesso is True

    # Sem o arquivo no armazenamento, só a leitura guardada explica o sucesso.
    vazio = ArmazenamentoLocal(tmp_path / "vazio")
    segunda = await extrair_anexos_da_solicitacao(
        sessao, solicitacao, armazenamento=vazio, motor_ocr=MotorOCRFalso()
    )
    assert segunda[0].sucesso is True
    assert segunda[0].texto_completo == primeira[0].texto_completo

    outro_leitor = await extrair_anexos_da_solicitacao(
        sessao, solicitacao, armazenamento=vazio, motor_ocr=OCRTesseract()
    )
    assert outro_leitor[0].sucesso is False


_SHA = "a" * 64


def _lida(**campos: object) -> ResultadoExtracao:
    base: dict[str, object] = {
        "arquivo_sha256": _SHA,
        "nome_original": "anexo.pdf",
        "tipo_mime": "application/pdf",
        "formato": "pdf",
        "sucesso": True,
        "metodo": "pypdf",
    }
    return ResultadoExtracao.model_validate({**base, **campos})


async def test_caractere_nulo_do_anexo_nao_chega_ao_banco(sessao: AsyncSession) -> None:
    lida = await extrair_anexo(
        b'{"nome": "Maria\\u0000 Fict\\u00edcia", "valor": 10}',
        nome_original="dados.json",
        tipo_mime="application/json",
        sha256=_SHA,
    )
    assert lida.sucesso is True
    assert "\x00" not in lida.model_dump_json()
    # Com o caractere, o JSONB recusaria a gravação e o pedido inteiro iria a erro.
    await extracoes.guardar(sessao, lida, "leitor")
    assert await extracoes.guardada(sessao, _SHA, "leitor") is not None


async def test_leitura_parcial_nao_vai_ao_cache(sessao: AsyncSession) -> None:
    await extracoes.guardar(sessao, _lida(parcial=True), "leitor")
    assert await extracoes.guardada(sessao, _SHA, "leitor") is None


class MotorOCRQueCai(MotorOCRFalso):
    async def reconhecer_imagem(self, imagem: Image.Image) -> ResultadoOCR:
        raise RuntimeError("provedor fora do ar")


async def test_ocr_que_cai_numa_pagina_marca_a_leitura_como_parcial() -> None:
    res = await extrair_pdf(
        _pdf_digitalizado(),
        sha256=_SHA,
        nome_original="digitalizado.pdf",
        tipo_mime="application/pdf",
        motor_ocr=MotorOCRQueCai(),
    )
    assert res.sucesso is True
    assert res.parcial is True


def test_nome_erro_e_inconsistencias_do_anexo_chegam_mascarados_ao_modelo() -> None:
    solicitacao = SolicitacaoModelo(
        protocolo="MTP-2026-000001",
        servico_codigo=CodigoServico.MTP01,
        canal=Canal.PORTAL,
        texto_original="Segue meu documento.",
    )
    lida = _lida(
        nome_original="RG 111.222.333-00.pdf",
        sucesso=False,
        erro="falha ao ler 111.222.333-00",
        inconsistencias=["linha com 111.222.333-00"],
    )
    anexo = montar_entrada(solicitacao, None, [lida]).anexos_extraidos[0]
    texto = anexo.model_dump_json()
    assert "111.222.333-00" not in texto
    assert "[CPF]" in anexo.nome_original


def test_falha_de_um_anexo_nao_esconde_as_inconsistencias_dos_outros() -> None:
    falhou = _lida(nome_original="quebrado.pdf", sucesso=False, erro="corrompido")
    duplicada = _lida(
        arquivo_sha256="b" * 64,
        nome_original="contribuicoes.csv",
        formato="csv",
        inconsistencias=["1 linha(s) duplicada(s)"],
    )
    leitura = next(
        v
        for v in verificar_documentacao(CodigoServico.MTP04, 2, [falhou, duplicada])
        if v.regra == "Leitura dos anexos (ingestão)"
    )
    assert leitura.resultado == "falhou"
    assert "quebrado.pdf" in leitura.detalhe
    assert "duplicada" in leitura.detalhe


def test_campo_sem_trecho_de_origem_nao_entra_no_dicionario() -> None:
    solicitacao = SolicitacaoModelo(
        protocolo="MTP-2026-000002",
        servico_codigo=CodigoServico.MTP01,
        canal=Canal.PORTAL,
        texto_original="Quero me aposentar.",
    )
    proposicao = Proposicao(
        proposta=Proposta(
            categoria=CodigoServico.MTP01,
            tipo_pedido="informacao",
            campos=[
                CampoInformado(nome="pedido", valor="aposentadoria", trecho="Quero me aposentar"),
                CampoInformado(nome="ingresso", valor="2003", trecho="ingressei em 2003"),
            ],
            pendencias=[],
            conclusao="Sem base.",
            fundamentos=[],
            fontes=[],
            minuta=None,
        )
    )
    dicionario = montar_dicionario(solicitacao, proposicao, 0)
    assert set(dicionario.dados_extraidos) == {"pedido"}
    assert dicionario.dados_extraidos["pedido"].origem.tipo == "texto_solicitacao"


async def test_anexo_que_passa_do_prazo_vai_ao_revisor_como_nao_lido(
    cliente: AsyncClient,
    sessao: AsyncSession,
    armazenamento: ArmazenamentoLocal,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    r = await cliente.post(
        "/solicitacoes",
        data={"servico": "MTP01", "texto": "Segue o requerimento em anexo."},
        files=[("arquivos", ("requerimento.docx", _docx_teste(), "application/octet-stream"))],
    )
    assert r.status_code == 201, r.text
    solicitacao = await solicitacoes.buscar(sessao, r.json()["protocolo"])
    assert solicitacao is not None

    async def leitura_lenta(*_: object, **__: object) -> ResultadoExtracao:
        await asyncio.sleep(5)
        raise AssertionError("o prazo deveria ter cortado a leitura")

    monkeypatch.setattr(processar_modulo, "extrair_anexo", leitura_lenta)
    monkeypatch.setattr(configuracao(), "prazo_ingestao_s", 0.05)
    lidas = await extrair_anexos_da_solicitacao(
        sessao, solicitacao, armazenamento=armazenamento, motor_ocr=MotorOCRFalso()
    )
    assert lidas[0].sucesso is False
    assert lidas[0].metodo == "prazo"
    assert await extracoes.guardada(sessao, lidas[0].arquivo_sha256, "qualquer") is None


async def test_processamento_que_passa_do_prazo_segue_a_regra_das_tentativas(
    cliente: AsyncClient,
    sessao: AsyncSession,
    armazenamento: ArmazenamentoLocal,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    r = await cliente.post(
        "/solicitacoes", data={"servico": "MTP01", "texto": "Quero me aposentar."}
    )
    assert r.status_code == 201, r.text
    protocolo = r.json()["protocolo"]

    async def proponente_lento(entrada: Entrada) -> Proposicao:
        await asyncio.sleep(5)
        raise AssertionError("o prazo deveria ter cortado o agente")

    monkeypatch.setattr(worker, "PRAZO_DO_PROCESSAMENTO_S", 0.05)
    ctx = {"proponente": proponente_lento, "armazenamento": armazenamento}
    with pytest.raises(Retry):
        await iniciar_processamento({**ctx, "job_try": 1}, protocolo)
    # Na última tentativa o pedido vai a erro, com o botão Reprocessar, em vez de ficar preso.
    assert await iniciar_processamento({**ctx, "job_try": 3}, protocolo) == "erro_processamento"
    solicitacao = await solicitacoes.buscar(sessao, protocolo)
    assert solicitacao is not None
    await sessao.refresh(solicitacao)
    assert solicitacao.situacao is SituacaoSolicitacao.ERRO_PROCESSAMENTO


async def test_chave_do_gemini_vai_no_cabecalho_e_nao_na_url(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    chamadas: list[dict[str, object]] = []

    async def post_falso(self: httpx.AsyncClient, url: str, **kwargs: object) -> httpx.Response:
        chamadas.append({"url": url, **kwargs})
        return httpx.Response(200, json={"candidates": []}, request=httpx.Request("POST", url))

    monkeypatch.setattr(httpx.AsyncClient, "post", post_falso)
    await OCRGemini(api_key="chave-de-teste")._via_rest(b"png", "image/png")
    [chamada] = chamadas
    # O erro do httpx traz a URL, e ela vai a log e banco: a chave não pode estar nela.
    assert "chave-de-teste" not in str(chamada["url"])
    assert "params" not in chamada
    assert chamada["headers"] == {"x-goog-api-key": "chave-de-teste"}
