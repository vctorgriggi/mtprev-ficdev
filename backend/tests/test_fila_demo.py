import io
import wave
from pathlib import Path

from PIL import Image
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from plataforma import fila_demo, segurados_demo
from plataforma.aplicacao import anexos
from plataforma.armazenamento import ArmazenamentoLocal
from plataforma.contratos.enums import Canal, CodigoServico
from plataforma.persistencia.modelos import SolicitacaoModelo
from tests.conftest import FilaFalsa

S = CodigoServico


def test_monta_a_fila_com_anexos_que_o_site_aceitaria(tmp_path: Path) -> None:
    pedidos = fila_demo.montar(tmp_path, quantos=10)

    assert len(pedidos) == 10 + len(fila_demo.PERGUNTAS) + 1
    assert len({p.chave for p in pedidos}) == len(pedidos)
    com_anexo = [p for p in pedidos if p.arquivos]
    assert len(com_anexo) == 10
    # O gerador também fotografa em JPEG e PNG, que o RF02 não aceita: tudo chega em PDF.
    assert {a.tipo_mime for p in com_anexo for a in p.arquivos} == {"application/pdf"}
    assert all(p.matricula is None for p in com_anexo if p.servico is S.MTP03)
    assert any(p.matricula for p in com_anexo) and any(p.cpf for p in com_anexo)
    (recado,) = [p for p in pedidos if p.fala]
    assert recado.texto == ""
    # Intercalados: as perguntas não ficam todas no fim da fila.
    sem_anexo = [i for i, p in enumerate(pedidos) if not p.arquivos]
    assert sem_anexo[0] < 3 and any(p.arquivos for p in pedidos[sem_anexo[0] + 1 :])


def _pdf() -> anexos.Anexo:
    pdf = io.BytesIO()
    Image.new("RGB", (200, 280), "white").save(pdf, "PDF")
    return anexos.validar("requerimento.pdf", pdf.getvalue(), 10 * 1024 * 1024)


async def _falar(_: str) -> tuple[str, bytes]:
    audio = io.BytesIO()
    with wave.open(audio, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(8000)
        w.writeframes(b"\x00\x00" * 8000)
    return "recado.wav", audio.getvalue()


async def test_abre_pelo_caminho_da_api_e_nao_duplica(
    sessao: AsyncSession, fila: FilaFalsa, armazenamento: ArmazenamentoLocal
) -> None:
    await segurados_demo.semear("senha-de-teste-longa")
    pedidos = [
        fila_demo.Pedido(
            "t-area", S.MTP05, "Preciso da CTC.", matricula="DEMO-0001", arquivos=(_pdf(),)
        ),  # fmt: skip
        fila_demo.Pedido("t-portal", S.MTP03, "Quero a pensão.", cpf="01000000100"),
        fila_demo.Pedido("t-recado", S.MTP04, "", fala="Quero averbar meu tempo."),
    ]

    abertos = await fila_demo.abrir(pedidos, fila, armazenamento, falar=_falar)

    assert fila.protocolos == abertos and len(abertos) == 3
    consulta = (
        select(SolicitacaoModelo)
        .where(SolicitacaoModelo.protocolo.in_(abertos))
        .options(selectinload(SolicitacaoModelo.arquivos))
    )
    por_chave = {s.chave_idempotencia: s for s in (await sessao.scalars(consulta)).all()}
    assert por_chave["t-area"].canal is Canal.AREA_SEGURADO
    assert por_chave["t-area"].segurado_id is not None
    assert [a.nome_original for a in por_chave["t-area"].arquivos] == ["requerimento.pdf"]
    assert por_chave["t-portal"].canal is Canal.PORTAL
    assert por_chave["t-portal"].cpf_informado == "01000000100"
    assert [a.tipo_mime for a in por_chave["t-recado"].arquivos] == ["audio/wav"]

    assert await fila_demo.abrir(pedidos, fila, armazenamento, falar=_falar) == []
    assert len(fila.protocolos) == 3
