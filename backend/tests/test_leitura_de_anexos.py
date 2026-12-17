"""O que a pessoa manda de verdade: foto de documento, áudio de celular, arquivo com senha ou no
formato errado. O anexo difícil nunca derruba o pedido, e o revisor sabe o que não foi lido."""

import io
import json
from typing import Any

import pymupdf
import pytest
from PIL import Image, ImageDraw, ImageFont

from plataforma.ingestao import ResultadoTranscricao, extrair_anexo, preprocessar_para_ocr
from plataforma.ingestao import audio as audio_modulo
from plataforma.ingestao.extrator import detectar_formato
from plataforma.ingestao.imagem import abrir_imagem
from tests.test_ingestao import MotorOCRFalso, TranscritorFalso, _wav_teste


def _foto(tamanho: tuple[int, int] = (400, 200), **salvar: Any) -> bytes:
    saida = io.BytesIO()
    Image.new("RGB", tamanho, "white").save(saida, format="JPEG", **salvar)
    return saida.getvalue()


@pytest.mark.parametrize(
    ("nome", "mime", "formato"),
    [
        ("certidao.pdf", "application/octet-stream", "pdf"),
        ("RG.JPG", "", "imagem"),
        ("audio", "audio/ogg; codecs=opus", "audio"),
        ("carta.docx", "application/zip", "docx"),
        ("tempo.xlsx", "application/octet-stream", "xlsx"),
        ("tempo.csv", "text/plain", "csv"),
        ("dados.json", "text/plain", "json"),
        ("programa.exe", "application/octet-stream", "desconhecido"),
    ],
)
def test_formato_vem_do_tipo_ou_da_extensao(nome: str, mime: str, formato: str) -> None:
    assert detectar_formato(nome, mime) == formato


async def test_foto_de_documento_e_lida_com_a_origem() -> None:
    lida = await extrair_anexo(
        _foto(), nome_original="rg.jpg", tipo_mime="image/jpeg", motor_ocr=MotorOCRFalso()
    )
    assert lida.sucesso and lida.formato == "imagem"
    [trecho] = lida.trechos
    assert trecho.pagina == 1 and trecho.metodo == "ocr:falso" and trecho.confianca == 0.95
    assert lida.metadados["largura"] == 400


async def test_foto_sem_ocr_diz_que_nao_foi_lida() -> None:
    lida = await extrair_anexo(_foto(), nome_original="rg.jpg", tipo_mime="image/jpeg")
    assert not lida.sucesso and "OCR" in (lida.erro or "")


async def test_arquivo_que_nao_e_o_que_diz_vira_erro_e_nao_excecao() -> None:
    falsa = await extrair_anexo(
        b"isto nao e uma imagem",
        nome_original="foto.png",
        tipo_mime="image/png",
        motor_ocr=MotorOCRFalso(),
    )
    assert not falsa.sucesso and falsa.avisos
    executavel = await extrair_anexo(b"MZ", nome_original="x.exe", tipo_mime="application/x-dos")
    assert not executavel.sucesso and "não suportado" in (executavel.erro or "")


async def test_pdf_com_senha_vira_erro_e_nao_excecao() -> None:
    doc = pymupdf.open()
    doc.new_page().insert_text((50, 50), "Conteúdo protegido")
    protegido = doc.tobytes(
        encryption=pymupdf.PDF_ENCRYPT_AES_256, owner_pw="dono-ficticio", user_pw="senha-ficticia"
    )
    lida = await extrair_anexo(protegido, nome_original="a.pdf", tipo_mime="application/pdf")
    assert not lida.sucesso and lida.erro
    assert "Conteúdo protegido" not in lida.texto_completo


def test_foto_tirada_de_lado_e_desvirada() -> None:
    exif = Image.Exif()
    exif[0x0112] = 6  # o celular girado em 90 graus
    assert abrir_imagem(_foto((400, 200), exif=exif)).size == (200, 400)


def test_pagina_torta_e_endireitada() -> None:
    pagina = Image.new("L", (900, 500), 255)
    fonte = ImageFont.load_default(size=40)
    for linha in range(4):
        ImageDraw.Draw(pagina).text((60, 60 + 90 * linha), "CERTIDAO DE TEMPO " * 2, 0, fonte)

    def altura_do_texto(imagem: Image.Image) -> int:
        caixa = imagem.convert("L").point(lambda p: 255 if p < 128 else 0).getbbox()
        assert caixa is not None
        return int(caixa[3] - caixa[1])

    torta = pagina.rotate(6, fillcolor=255)
    reta = preprocessar_para_ocr(torta, binarizar=False)
    # Inclinado, o bloco ocupa mais altura; endireitado, volta para perto da original.
    assert altura_do_texto(reta) < altura_do_texto(torta)


class TranscritorMudo(TranscritorFalso):
    async def transcrever(
        self, conteudo: bytes, *, nome_arquivo: str, idioma: str = "pt"
    ) -> ResultadoTranscricao:
        return ResultadoTranscricao(texto="  ", modelo="falso", formato_saida="json")


class TranscritorQueAnota(TranscritorFalso):
    def __init__(self) -> None:
        self.nomes: list[str] = []

    async def transcrever(
        self, conteudo: bytes, *, nome_arquivo: str, idioma: str = "pt"
    ) -> ResultadoTranscricao:
        self.nomes.append(nome_arquivo)
        return await super().transcrever(conteudo, nome_arquivo=nome_arquivo, idioma=idioma)


async def test_audio_sem_fala_avisa_o_revisor() -> None:
    lido = await extrair_anexo(
        _wav_teste(), nome_original="a.wav", tipo_mime="audio/wav", transcritor=TranscritorMudo()
    )
    assert lido.sucesso and lido.trechos == []
    assert lido.inconsistencias == ["áudio sem fala reconhecível na transcrição"]


async def test_audio_do_whatsapp_vai_convertido() -> None:
    # O conteúdo é WAV com nome de Ogg: o ffmpeg lê pelo conteúdo, e o envio troca a extensão.
    transcritor = TranscritorQueAnota()
    lido = await extrair_anexo(
        _wav_teste(), nome_original="fala.ogg", tipo_mime="audio/ogg", transcritor=transcritor
    )
    assert transcritor.nomes == ["fala.mp3"]
    assert lido.metodo == "ffmpeg+stt:gpt-4o-mini-transcribe"


async def test_conversao_que_falha_manda_o_audio_original(monkeypatch: pytest.MonkeyPatch) -> None:
    async def quebra(*args: Any, **opcoes: Any) -> bytes:
        raise RuntimeError("codec desconhecido")

    monkeypatch.setattr(audio_modulo, "converter_audio", quebra)
    transcritor = TranscritorQueAnota()
    lido = await extrair_anexo(
        _wav_teste(), nome_original="fala.ogg", tipo_mime="audio/ogg", transcritor=transcritor
    )
    assert lido.sucesso and transcritor.nomes == ["fala.ogg"]
    assert any("codec desconhecido" in aviso for aviso in lido.avisos)


@pytest.mark.parametrize(
    ("dado", "trechos", "inconsistencia"),
    [
        ([], [], "lista JSON vazia"),
        (["RG", 7], ['"RG"', "7"], None),
        ({"nome": "Fulana", "matricula": None}, ["nome: Fulana"], "ausentes"),
        ("texto solto", ["texto solto"], None),
    ],
)
async def test_json_de_qualquer_forma_e_lido(
    dado: object, trechos: list[str], inconsistencia: str | None
) -> None:
    lido = await extrair_anexo(
        json.dumps(dado).encode(), nome_original="d.json", tipo_mime="application/json"
    )
    assert lido.sucesso and [t.texto for t in lido.trechos] == trechos
    assert bool(lido.inconsistencias) == (inconsistencia is not None)
    assert inconsistencia is None or inconsistencia in lido.inconsistencias[0]
