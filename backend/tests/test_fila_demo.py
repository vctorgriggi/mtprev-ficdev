import io
import wave
from pathlib import Path

from PIL import Image
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from plataforma import fila_demo, segurados_demo
from plataforma.aplicacao import anexos, revisao, solicitacoes
from plataforma.aplicacao.autenticacao import gravar_usuario
from plataforma.armazenamento import ArmazenamentoLocal
from plataforma.contratos.atendimento import Avaliacao
from plataforma.contratos.enums import Canal, CodigoServico, Perfil, SituacaoSolicitacao
from plataforma.persistencia.modelos import AvaliacaoAtendimentoModelo, SolicitacaoModelo
from plataforma.worker import entregar_resposta
from tests.conftest import FilaFalsa
from tests.test_revisao import MINUTA, propor_revisao

S = CodigoServico


def test_monta_a_fila_com_anexos_que_o_site_aceitaria(tmp_path: Path) -> None:
    pedidos = fila_demo.montar(tmp_path, quantos=10)

    assert len(pedidos) == 10 + len(fila_demo.PERGUNTAS) + 1 + len(fila_demo.PEDIDOS_DAS_CONTAS)
    assert len({p.chave for p in pedidos}) == len(pedidos)
    com_anexo = [p for p in pedidos if p.arquivos]
    assert len(com_anexo) == 10
    # O gerador também fotografa em JPEG e PNG, que o RF02 não aceita: tudo chega em PDF.
    assert {a.tipo_mime for p in com_anexo for a in p.arquivos} == {"application/pdf"}
    assert all(p.matricula is None for p in com_anexo if p.servico is S.MTP03)
    assert any(p.matricula for p in com_anexo) and any(p.cpf for p in com_anexo)
    # Cada conta de demonstração tem um pedido para responder e outro para avaliar.
    contas = {p.matricula for p in fila_demo.PEDIDOS_DAS_CONTAS}
    for conta in contas:
        chaves = [p.chave for p in fila_demo.PEDIDOS_DAS_CONTAS if p.matricula == conta]
        decisoes = sorted(fila_demo.ROTEIROS[c].decisao for c in chaves)
        assert decisoes == ["aprovar", "pedir"]
        assert all(fila_demo.ROTEIROS[c].nota is None for c in chaves)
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


async def test_roteiros_decidem_uma_vez_pelas_funcoes_do_painel(
    sessao: AsyncSession, fila: FilaFalsa, armazenamento: ArmazenamentoLocal
) -> None:
    for perfil in (Perfil.ATENDENTE, Perfil.ANALISTA_BENEFICIOS):
        await gravar_usuario(
            sessao, login=perfil.value, nome="Teste", perfil=perfil, senha="x" * 20
        )
    roteiros = {
        "t-aprovar": fila_demo.Roteiro(
            "aprovar", acrescimo="Responda por aqui.", nota=Avaliacao.BOM
        ),
        "t-sem-minuta": fila_demo.Roteiro("aprovar"),
        "t-corrigir": fila_demo.Roteiro("corrigir", "Inclua o prazo."),
        "t-reprovar": fila_demo.Roteiro("reprovar", "Não responde ao pedido."),
        "t-pedir": fila_demo.Roteiro("pedir", "Faltam documentos."),
        "t-complementar": fila_demo.Roteiro(
            "complementar", "Faltam documentos.", resposta="Segue."
        ),
    }
    pedidos = [fila_demo.Pedido(c, S.MTP03, "Quero a pensão por morte.") for c in roteiros]
    protocolos = dict(
        zip(roteiros, await fila_demo.abrir(pedidos, fila, armazenamento), strict=True)
    )
    for chave, protocolo in protocolos.items():
        minuta = None if chave == "t-sem-minuta" else MINUTA
        await propor_revisao(sessao, protocolo, minuta, ("Certidão de óbito",))

    decididas = await fila_demo.decidir(fila, roteiros)

    assert decididas == ["t-aprovar", "t-corrigir", "t-reprovar", "t-pedir", "t-complementar"]

    async def situacao(chave: str) -> SituacaoSolicitacao:
        sessao.expire_all()
        s = await solicitacoes.buscar(sessao, protocolos[chave])
        assert s is not None
        return s.situacao

    assert await situacao("t-aprovar") is SituacaoSolicitacao.APROVADA
    assert fila.entregas == [protocolos["t-aprovar"]]
    assert await situacao("t-sem-minuta") is SituacaoSolicitacao.AGUARDANDO_REVISAO
    assert await situacao("t-corrigir") is SituacaoSolicitacao.EM_CORRECAO
    assert await situacao("t-reprovar") is SituacaoSolicitacao.AGUARDANDO_REVISAO
    assert await situacao("t-pedir") is SituacaoSolicitacao.AGUARDANDO_COMPLEMENTACAO
    assert await situacao("t-complementar") is SituacaoSolicitacao.EM_PROCESSAMENTO
    # Abertura, mais a devolução e a complementação, que voltam ao agente.
    assert fila.protocolos.count(protocolos["t-corrigir"]) == 2
    assert fila.protocolos.count(protocolos["t-complementar"]) == 2
    aprovado = await solicitacoes.buscar(sessao, protocolos["t-aprovar"])
    assert aprovado is not None
    dicionario = await revisao.ultimo_dicionario(sessao, aprovado)
    assert dicionario is not None and dicionario.versao == 2
    assert (dicionario.minuta_resposta or "").endswith("Responda por aqui.")

    # O reprovado voltou à revisão sem minuta, mas já teve decisão humana: não se decide de novo.
    assert await fila_demo.decidir(fila, roteiros) == []

    await entregar_resposta({}, protocolos["t-aprovar"])
    await fila_demo.avaliar(roteiros)
    await fila_demo.avaliar(roteiros)
    notas = await sessao.scalars(select(AvaliacaoAtendimentoModelo.nota))
    assert list(notas) == [Avaliacao.BOM]
