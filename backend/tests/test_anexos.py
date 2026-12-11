"""Anexos: o formato vem do conteúdo, a extensão tem de concordar, e um arquivo recusado não deixa
nada gravado. Os arquivos são montados aqui, sem dado de ninguém."""

import io
import zipfile
from collections.abc import Awaitable, Callable
from typing import Any

import pytest
from httpx import AsyncClient
from pypdf import PdfWriter
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from plataforma.aplicacao.anexos import Recusado, nome_seguro, validar
from plataforma.armazenamento import ArmazenamentoLocal
from plataforma.contratos.anexos import MotivoRecusa
from plataforma.contratos.enums import Perfil
from plataforma.persistencia.modelos import ArquivoModelo, SolicitacaoModelo
from tests.conftest import FilaFalsa

EntrarComo = Callable[[Perfil], Awaitable[dict[str, str]]]
MAXIMO = 10 * 1024 * 1024
PEDIDO = {"servico": "MTP03", "texto": "Segue a certidão de óbito para a pensão."}


def _pdf(senha: str | None = None) -> bytes:
    escritor = PdfWriter()
    escritor.add_blank_page(width=72, height=72)
    if senha:
        escritor.encrypt(senha)
    saida = io.BytesIO()
    escritor.write(saida)
    return saida.getvalue()


def _zip(entradas: dict[str, bytes]) -> bytes:
    saida = io.BytesIO()
    with zipfile.ZipFile(saida, "w", zipfile.ZIP_DEFLATED) as pacote:
        for nome, conteudo in entradas.items():
            pacote.writestr(nome, conteudo)
    return saida.getvalue()


PDF = _pdf()
DOCX = _zip({"[Content_Types].xml": b"<Types/>", "word/document.xml": b"<w:document/>"})
XLSX = _zip({"[Content_Types].xml": b"<Types/>", "xl/workbook.xml": b"<workbook/>"})
CSV = "nome;vínculo\nFulana de Tal;cônjuge\n".encode()


@pytest.mark.parametrize(
    ("nome", "conteudo", "mime"),
    [
        ("certidao.pdf", PDF, "application/pdf"),
        (
            "declaracao.docx",
            DOCX,
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        ),
        (
            "planilha.XLSX",
            XLSX,
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        ),
        ("dependentes.csv", CSV, "text/csv"),
        ("excel.csv", "nome;vínculo\nFulana;cônjuge\n".encode("cp1252"), "text/csv"),
        ("dados.json", b'{"vinculo": "conjuge"}', "application/json"),
        ("audio.ogg", b"OggS" + bytes(64), "audio/ogg"),
        ("audio.mp3", b"ID3" + bytes(64), "audio/mpeg"),
        ("audio.wav", b"RIFF\x00\x00\x00\x00WAVE" + bytes(64), "audio/wav"),
        ("audio.m4a", b"\x00\x00\x00\x20ftypM4A " + bytes(64), "audio/mp4"),
        ("audio.webm", b"\x1a\x45\xdf\xa3" + bytes(64), "audio/webm"),
    ],
)
def test_formato_aceito_vem_do_conteudo(nome: str, conteudo: bytes, mime: str) -> None:
    anexo = validar(nome, conteudo, MAXIMO)
    assert (anexo.nome, anexo.tipo_mime, anexo.conteudo) == (nome, mime, conteudo)


@pytest.mark.parametrize(
    ("nome", "conteudo", "motivo"),
    [
        ("programa.exe", b"MZ" + bytes(64), MotivoRecusa.FORMATO_NAO_ACEITO),
        ("foto.jpg", b"\xff\xd8\xff" + bytes(64), MotivoRecusa.FORMATO_NAO_ACEITO),
        ("sem_extensao", PDF, MotivoRecusa.FORMATO_NAO_ACEITO),
        ("certidao.docx", PDF, MotivoRecusa.EXTENSAO_NAO_CONFERE),
        ("certidao.pdf", DOCX, MotivoRecusa.EXTENSAO_NAO_CONFERE),
        ("certidao.pdf", b"isto nao e um pdf", MotivoRecusa.EXTENSAO_NAO_CONFERE),
        ("audio.ogg", PDF, MotivoRecusa.EXTENSAO_NAO_CONFERE),
        ("vazio.pdf", b"", MotivoRecusa.VAZIO),
        ("linhas.csv", b"\n \n", MotivoRecusa.VAZIO),
        ("grande.pdf", PDF + bytes(MAXIMO), MotivoRecusa.GRANDE_DEMAIS),
        ("quebrado.pdf", b"%PDF-1.7 truncado", MotivoRecusa.CORROMPIDO),
        ("quebrado.docx", b"PK\x03\x04" + bytes(64), MotivoRecusa.CORROMPIDO),
        ("outro.docx", _zip({"a.txt": b"oi"}), MotivoRecusa.FORMATO_NAO_ACEITO),
        ("binario.csv", b"a;b\x00c", MotivoRecusa.CORROMPIDO),
        ("dados.json", b'{"vinculo": ', MotivoRecusa.CORROMPIDO),
        ("senha.pdf", _pdf(senha="123"), MotivoRecusa.PROTEGIDO_POR_SENHA),
    ],
)
def test_arquivo_recusado_diz_o_motivo(nome: str, conteudo: bytes, motivo: MotivoRecusa) -> None:
    with pytest.raises(Recusado) as recusa:
        validar(nome, conteudo, MAXIMO)
    assert recusa.value.motivo is motivo


def test_zip_que_se_expande_demais_e_recusado() -> None:
    bomba = _zip({"word/document.xml": bytes(51 * 1024 * 1024)})
    assert len(bomba) < MAXIMO
    with pytest.raises(Recusado) as recusa:
        validar("bomba.docx", bomba, MAXIMO)
    assert recusa.value.motivo is MotivoRecusa.GRANDE_DEMAIS


@pytest.mark.parametrize(
    ("nome", "seguro"),
    [
        ("../../etc/passwd.pdf", "passwd.pdf"),
        ("C:\\Users\\fulana\\certidao.pdf", "certidao.pdf"),
        ("cert\x00i\ndao.pdf", "certidao.pdf"),
        ("", "anexo"),
        ("a" * 300 + ".pdf", "a" * 251 + ".pdf"),
    ],
)
def test_nome_do_arquivo_perde_pasta_e_controle(nome: str, seguro: str) -> None:
    assert nome_seguro(nome) == seguro


def _arquivos(*itens: tuple[str, bytes]) -> list[tuple[str, tuple[str, bytes, str]]]:
    # O tipo que o navegador declara é ignorado: vai sempre o mesmo, de propósito.
    return [("arquivos", (nome, conteudo, "application/octet-stream")) for nome, conteudo in itens]


async def _contar(sessao: AsyncSession, modelo: Any) -> int:
    return int(await sessao.scalar(select(func.count()).select_from(modelo)) or 0)


async def test_pedido_com_anexos_guarda_o_original_e_o_painel_baixa(
    cliente: AsyncClient,
    sessao: AsyncSession,
    armazenamento: ArmazenamentoLocal,
    fila: FilaFalsa,
    entrar_como: EntrarComo,
) -> None:
    r = await cliente.post(
        "/solicitacoes",
        data=PEDIDO,
        files=_arquivos(("certidao.pdf", PDF), ("dependentes.csv", CSV), ("copia.pdf", PDF)),
    )
    assert r.status_code == 201, r.text
    protocolo = r.json()["protocolo"]
    assert fila.protocolos == [protocolo]

    atendente = await entrar_como(Perfil.ATENDENTE)
    ficha = (await cliente.get(f"/solicitacoes/{protocolo}", headers=atendente)).json()
    # O mesmo conteúdo duas vezes é um anexo só.
    assert [
        (a["nome_original"], a["tipo_mime"], a["tamanho_bytes"]) for a in ficha["arquivos"]
    ] == [
        ("certidao.pdf", "application/pdf", len(PDF)),
        ("dependentes.csv", "text/csv", len(CSV)),
    ]

    pdf = ficha["arquivos"][0]
    baixado = await cliente.get(
        f"/solicitacoes/{protocolo}/arquivos/{pdf['id']}", headers=atendente
    )
    assert baixado.status_code == 200
    assert baixado.content == PDF
    assert baixado.headers["content-type"] == "application/pdf"
    assert baixado.headers["content-disposition"] == "attachment; filename*=UTF-8''certidao.pdf"
    assert baixado.headers["x-content-type-options"] == "nosniff"
    assert len([p for p in armazenamento.raiz.rglob("*") if p.is_file()]) == 2


async def test_um_arquivo_recusado_nao_grava_nada(
    cliente: AsyncClient, sessao: AsyncSession, fila: FilaFalsa
) -> None:
    r = await cliente.post(
        "/solicitacoes",
        data=PEDIDO,
        files=_arquivos(("certidao.pdf", PDF), ("foto.pdf", b"\xff\xd8\xff" + bytes(64))),
    )
    assert r.status_code == 422
    assert r.json()["detail"] == {
        "arquivos": [{"indice": 1, "nome": "foto.pdf", "motivo": "extensao_nao_confere"}]
    }
    assert await _contar(sessao, SolicitacaoModelo) == 0
    assert await _contar(sessao, ArquivoModelo) == 0
    assert fila.protocolos == []


async def test_arquivo_alem_do_limite_de_quantidade_e_recusado(cliente: AsyncClient) -> None:
    csvs = [(f"lista{i}.csv", f"linha {i}\n".encode()) for i in range(6)]
    r = await cliente.post("/solicitacoes", data=PEDIDO, files=_arquivos(*csvs))
    assert r.status_code == 422
    assert r.json()["detail"]["arquivos"] == [
        {"indice": 5, "nome": "lista5.csv", "motivo": "muitos_arquivos"}
    ]


async def test_reenvio_com_a_mesma_chave_nao_duplica_anexos(
    cliente: AsyncClient, sessao: AsyncSession
) -> None:
    for _ in range(2):
        r = await cliente.post(
            "/solicitacoes",
            data=PEDIDO,
            files=_arquivos(("certidao.pdf", PDF)),
            headers={"chave-idempotencia": "formulario-1"},
        )
        assert r.status_code in (200, 201)
    assert await _contar(sessao, SolicitacaoModelo) == 1
    assert await _contar(sessao, ArquivoModelo) == 1


async def test_download_so_para_quem_le_a_fila_e_do_proprio_pedido(
    cliente: AsyncClient, entrar_como: EntrarComo
) -> None:
    com_anexo = (
        await cliente.post("/solicitacoes", data=PEDIDO, files=_arquivos(("certidao.pdf", PDF)))
    ).json()["protocolo"]
    outro = (await cliente.post("/solicitacoes", data=PEDIDO)).json()["protocolo"]
    atendente = await entrar_como(Perfil.ATENDENTE)
    ficha = (await cliente.get(f"/solicitacoes/{com_anexo}", headers=atendente)).json()
    caminho = f"/arquivos/{ficha['arquivos'][0]['id']}"

    assert (await cliente.get(f"/solicitacoes/{com_anexo}{caminho}")).status_code == 401
    gestor = await entrar_como(Perfil.GESTOR)
    assert (
        await cliente.get(f"/solicitacoes/{com_anexo}{caminho}", headers=gestor)
    ).status_code == 403
    # O id do anexo de um pedido não abre por outro protocolo.
    assert (
        await cliente.get(f"/solicitacoes/{outro}{caminho}", headers=atendente)
    ).status_code == 404


async def test_corpo_alem_do_teto_e_cortado_antes_da_rota(cliente: AsyncClient) -> None:
    enorme = [(f"parte{i}.pdf", PDF + bytes(MAXIMO)) for i in range(6)]
    r = await cliente.post("/solicitacoes", data=PEDIDO, files=_arquivos(*enorme))
    assert r.status_code == 413


async def test_pedido_aceita_audio_sem_texto_mas_recusa_so_documento(
    cliente: AsyncClient, fila: FilaFalsa
) -> None:
    # Só PDF sem texto e sem áudio é recusado (documentos são à parte).
    so_pdf = await cliente.post(
        "/solicitacoes",
        data={"servico": "MTP03", "texto": ""},
        files=_arquivos(("certidao.pdf", PDF)),
    )
    assert so_pdf.status_code == 422
    assert fila.protocolos == []

    # Áudio sem texto é aceito (com ou sem documentos juntos).
    com_audio = await cliente.post(
        "/solicitacoes",
        data={"servico": "MTP03", "texto": ""},
        files=_arquivos(("relato.ogg", b"OggS" + bytes(64)), ("certidao.pdf", PDF)),
    )
    assert com_audio.status_code == 201, com_audio.text
    assert len(fila.protocolos) == 1
