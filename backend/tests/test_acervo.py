"""Pipeline do acervo sem rede e sem OpenAI: extração, recorte, trechos, índice e a ferramenta."""

import io
import json
import re
import zlib
from collections.abc import Sequence
from datetime import timedelta
from pathlib import Path

import httpx
import pytest
from PIL import Image, ImageDraw
from sqlalchemy.ext.asyncio import AsyncSession

from plataforma.acervo import avaliar, coleta, extracao, indice
from plataforma.acervo.curadoria import Recorte, carregar_curadoria
from plataforma.acervo.extracao import Pagina, RecorteFalhou
from plataforma.acervo.manifesto import Manifesto, carregar_manifesto, hoje
from plataforma.acervo.trechos import Parametros, Trecho, dividir
from plataforma.agente.contratos import Proposicao, Proposta, TrechoCitado
from plataforma.agente.ferramentas import resultado_da_busca
from plataforma.agente.processar import montar_dicionario
from plataforma.contratos.acervo import FormatoDocumento, SituacaoAcervo, SituacaoVigencia, Vigencia
from plataforma.contratos.enums import Canal, CodigoServico, SituacaoSolicitacao
from plataforma.nucleo.barreira import REGRA
from plataforma.persistencia.modelos import DIMENSOES_EMBEDDING, SolicitacaoModelo


class EmbutidorFalso:
    """Saco de palavras: texto com as mesmas palavras fica perto."""

    modelo = "falso"

    async def __call__(self, textos: Sequence[str]) -> list[list[float]]:
        vetores = []
        for texto in textos:
            v = [0.0] * DIMENSOES_EMBEDDING
            for palavra in re.findall(r"\w+", texto.lower()):
                v[zlib.crc32(palavra.encode()) % DIMENSOES_EMBEDDING] += 1
            v[0] += 0.01  # vetor nulo não tem distância de cosseno
            vetores.append(v)
        return vetores


def test_curadoria_so_fala_de_documento_do_manifesto() -> None:
    manifesto = carregar_manifesto()
    assert {i for i in carregar_curadoria().documentos if manifesto.por_id(i) is None} == set()


def test_html_so_quebra_linha_onde_o_html_quebra() -> None:
    html = "<p>Veja o campo <strong>“Histórico”</strong>, onde<br>constam</p><p>Fim</p>"
    assert extracao.texto_de_html(html) == "Veja o campo “Histórico”, onde\nconstam\nFim"


def test_html_tira_script_e_menu() -> None:
    html = "<nav>Menu</nav><script>x()</script><form><p>Art. 1º Texto.</p></form>"
    assert extracao.texto_de_html(html) == "Art. 1º Texto."


DOE = [
    Pagina(
        1, None, "Outro ato\nMatrícula 123\n<END:1:1>\n<BEGIN:2:1>\nPORTARIA Nº 9/2026\nArt. 1º"
    ),
    Pagina(2, None, "Art. 2º Vigora.\n<END:2:2>\nNomeia FULANO"),
    Pagina(3, None, "Mais um ato"),
]


def test_recorte_vai_do_inicio_ate_a_marca_do_diario() -> None:
    paginas = extracao.recortar(DOE, Recorte(inicio="PORTARIA Nº 9/2026"))
    assert [p.numero for p in paginas] == [1, 2]
    texto = "\n".join(p.texto for p in extracao.limpar(paginas))
    assert texto == "PORTARIA Nº 9/2026\nArt. 1º\nArt. 2º Vigora."


def test_recorte_com_fim_explicito_e_marcador_quebrado_em_linhas() -> None:
    paginas = extracao.recortar(DOE, Recorte(inicio="PORTARIA Nº 9/2026 Art. 1º", fim="Vigora"))
    assert "\n".join(p.texto for p in paginas) == "PORTARIA Nº 9/2026\nArt. 1º\nArt. 2º "


def test_recorte_sem_fim_nem_marca_do_diario_falha() -> None:
    ultima = [Pagina(1, None, "PORTARIA Nº 9/2026\nArt. 1º Vigora."), Pagina(2, None, "Outro ato")]
    with pytest.raises(RecorteFalhou, match="marca do Diário"):
        extracao.recortar(ultima, Recorte(inicio="PORTARIA Nº 9/2026"))
    # A curadoria conferiu que o ato é o último do arquivo.
    paginas = extracao.recortar(ultima, Recorte(inicio="PORTARIA Nº 9/2026", ate_o_fim=True))
    assert [p.numero for p in paginas] == [1, 2]


def test_recorte_sem_marcador_falha_em_vez_de_indexar_tudo() -> None:
    with pytest.raises(RecorteFalhou, match="início"):
        extracao.recortar(DOE, Recorte(inicio="PORTARIA Nº 10/2026"))
    with pytest.raises(RecorteFalhou, match="fim"):
        extracao.recortar(DOE, Recorte(inicio="PORTARIA Nº 9/2026", fim="ANEXO I"))


def test_limpar_tira_cabecalho_repetido_e_pagina_vazia() -> None:
    def pagina(n: int, corpo: str) -> Pagina:
        return Pagina(n, None, f"Diário Oficial  Nº 29.{n}00\nGoverno de MT\n{corpo}\nPágina {n}")

    verbos = {1: "Cria", 2: "Altera", 3: "Revoga"}
    corpos = {
        n: f"Art. {n}º Dispõe.\nParágrafo único. Vale.\nArt. {n}º-A {v}." for n, v in verbos.items()
    }
    paginas = [pagina(n, c) for n, c in corpos.items()] + [pagina(4, "  ")]
    assert [(p.numero, p.texto) for p in extracao.limpar(paginas)] == list(corpos.items())


def test_limpar_nao_trata_secao_como_pagina() -> None:
    fichas = [Pagina(None, f"Serviço {n}", f"Serviço {n}\nAcompanhe no Portal.") for n in (1, 2, 3)]
    assert extracao.limpar(fichas) == fichas


def test_limpar_desfaz_ligadura_de_pdf() -> None:
    [pagina] = extracao.limpar([Pagina(1, None, "Diário O\ufb01cial, a\ufb02uxo")])
    assert pagina.texto == "Diário Oficial, afluxo"


def test_lei_em_html_vira_uma_secao_por_artigo() -> None:
    texto = (
        "LEI COMPLEMENTAR Nº 1\nNota: consolidada.\nArt. 1º Cria.\nParágrafo único. Vale.\n"
        "Art. 2° Altera o art. 5:\n“Art. 5º Texto novo.”\nArt. 2º-A Inclui.\nArt. 10 Revoga."
    )
    secoes = extracao.por_artigo(Pagina(None, None, texto))
    assert [(s.secao, s.texto.splitlines()[0]) for s in secoes] == [
        ("Ementa e notas", "LEI COMPLEMENTAR Nº 1"),
        ("Art. 1º", "Art. 1º Cria."),
        ("Art. 2º", "Art. 2° Altera o art. 5:"),
        ("Art. 2º-A", "Art. 2º-A Inclui."),
        ("Art. 10", "Art. 10 Revoga."),
    ]
    assert secoes[2].texto.endswith("“Art. 5º Texto novo.”")


def test_html_sem_artigos_fica_inteiro() -> None:
    pagina = Pagina(None, None, "Ficha técnica\nArt. 1º só um.")
    assert extracao.por_artigo(pagina) == [pagina]


def test_faq_vira_uma_secao_por_pergunta() -> None:
    faq = [{"pergunta": " Como consulto? ", "resposta_html": "<p>No <b>Portal</b>.</p>"}]
    [pagina] = extracao.de_faq(json.dumps(faq).encode())
    assert pagina == Pagina(
        None, "Como consulto?", "Pergunta: Como consulto?\nResposta: No Portal."
    )


def test_coleta_reconhece_pagina_de_bloqueio() -> None:
    with pytest.raises(coleta.Bloqueio):
        coleta.conferir(b"<html>Oi</html>", FormatoDocumento.PDF)
    with pytest.raises(coleta.Bloqueio, match="verificação"):
        coleta.conferir(b"<p>Verificando Acesso</p>" + b"<p>x</p>" * 400, FormatoDocumento.HTML)
    with pytest.raises(coleta.Bloqueio, match="JavaScript"):
        coleta.conferir(b"<div id=app></div>", FormatoDocumento.HTML)
    assert coleta.conferir(b"%PDF-1.7 ...", FormatoDocumento.PDF) == "pdf"
    assert coleta.conferir(b"<p>" + b"Art. 1. " * 200 + b"</p>", FormatoDocumento.HTML) == "html"


async def test_conexao_cortada_pela_origem_e_bloqueio() -> None:
    def cortar(requisicao: httpx.Request) -> httpx.Response:
        raise httpx.ReadError("conexão encerrada", request=requisicao)

    doc = carregar_manifesto().por_id("MTPREV-DOC-13")
    assert doc is not None
    async with httpx.AsyncClient(transport=httpx.MockTransport(cortar)) as cliente:
        with pytest.raises(coleta.Bloqueio, match="cortou a conexão"):
            await coleta.coletar(cliente, doc, carregar_curadoria().de(doc.identificador))


def test_gravar_troca_o_arquivo_de_outro_formato(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(coleta, "pasta", lambda: tmp_path)
    coleta.gravar("MTPREV-DOC-10", b"<html>ficha</html>", "html")
    coletado = coleta.gravar("MTPREV-DOC-10", b"%PDF-1.7", "pdf")
    assert sorted(p.name for p in tmp_path.iterdir()) == ["MTPREV-DOC-10.pdf"]
    doc = carregar_manifesto().por_id("MTPREV-DOC-10")
    assert doc is not None
    assert coleta.localizar(doc, carregar_curadoria().de(doc.identificador)) == coletado.caminho


def test_formato_do_manifesto_vale_tambem_para_pagina_e_json() -> None:
    # PDF aceito para documento marcado como HTML some na coleta seguinte, que traz a página.
    with pytest.raises(coleta.Bloqueio, match="corrija o formato"):
        coleta.conferir(b"%PDF-1.7 ...", FormatoDocumento.HTML)
    with pytest.raises(coleta.Bloqueio, match="corrija o formato"):
        coleta.conferir(b'{"lei": 810}', FormatoDocumento.HTML)


def test_indice_so_le_o_arquivo_do_formato_do_manifesto(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(coleta, "pasta", lambda: tmp_path)
    doc = carregar_manifesto().por_id("MTPREV-DOC-10")
    assert doc is not None and doc.formato is FormatoDocumento.PDF
    ajuste = carregar_curadoria().de(doc.identificador)
    # Casca de página de uma coleta antiga, de quando o manifesto dizia HTML.
    (tmp_path / "MTPREV-DOC-10.html").write_bytes(b"<html>casca</html>")
    assert coleta.localizar(doc, ajuste) is None

    pdf = coleta.gravar(doc.identificador, b"%PDF-1.7", "pdf")
    assert coleta.localizar(doc, ajuste) == pdf.caminho


def test_trechos_respeitam_tamanho_pagina_e_sobreposicao() -> None:
    frases = [f"Frase {i} do artigo com algumas palavras." for i in range(60)]
    paginas = [Pagina(1, None, " ".join(frases)), Pagina(2, None, "Curta.")]
    trechos = dividir(paginas, Parametros(tamanho=300, sobreposicao=80))

    assert all(len(t.texto) <= 300 for t in trechos)
    assert [t.ordem for t in trechos] == list(range(len(trechos)))
    assert trechos[-1].pagina == 2 and trechos[-1].texto == "Curta."
    da_primeira = [t.texto for t in trechos if t.pagina == 1]
    assert all(f in "\n".join(da_primeira) for f in frases)
    for anterior, seguinte in zip(da_primeira, da_primeira[1:], strict=False):
        assert seguinte.splitlines()[0] in anterior.splitlines()


def test_parametros_recusam_sobreposicao_maior_que_o_trecho() -> None:
    with pytest.raises(ValueError):
        Parametros(tamanho=100, sobreposicao=100)


PAGINAS_02 = [Pagina(1, None, "Aposentadoria: o prazo de análise é de 120 dias.")]
PAGINAS_03 = [Pagina(2, None, "Pensão por morte: leve a certidão de óbito do servidor.")]


async def _indexar_dois(sessao: AsyncSession) -> EmbutidorFalso:
    manifesto, embutidor = carregar_manifesto(), EmbutidorFalso()
    for doc, paginas in (("MTPREV-DOC-02", PAGINAS_02), ("MTPREV-DOC-03", PAGINAS_03)):
        documento = manifesto.por_id(doc)
        assert documento is not None
        assert await indice.indexar(sessao, documento, paginas, embutidor, Parametros())
    return embutidor


async def test_busca_devolve_trecho_com_documento_versao_e_pagina(sessao: AsyncSession) -> None:
    embutidor = await _indexar_dois(sessao)
    [achado] = await indice.buscar(
        sessao, embutidor, carregar_manifesto(), "certidão de óbito pensão", k=1
    )
    assert (achado.documento_id, achado.pagina, achado.lugar) == ("MTPREV-DOC-03", 2, "p. 2")
    assert achado.versao == "ficha atualizada em 2025-10-07"
    assert achado.texto == PAGINAS_03[0].texto


async def test_reindexar_sem_mudanca_nao_regrava(sessao: AsyncSession) -> None:
    embutidor = await _indexar_dois(sessao)
    doc = carregar_manifesto().por_id("MTPREV-DOC-02")
    assert doc is not None
    assert not await indice.indexar(sessao, doc, PAGINAS_02, embutidor, Parametros())
    assert await indice.indexar(sessao, doc, PAGINAS_02, embutidor, Parametros(800, 100))
    novas = [Pagina(1, None, "Aposentadoria: o prazo mudou.")]
    assert await indice.indexar(sessao, doc, novas, embutidor, Parametros(800, 100))
    registro = await indice.registro(sessao, "MTPREV-DOC-02")
    assert (registro.trechos, registro.parametros) == (1, "800/100")


async def test_pendente_e_fora_do_manifesto_saem_da_busca(sessao: AsyncSession) -> None:
    embutidor = await _indexar_dois(sessao)
    manifesto = carregar_manifesto()
    await indice.marcar(sessao, "MTPREV-DOC-03", SituacaoAcervo.PENDENTE, "recorte: mudou")
    so_o_02 = Manifesto(
        versao=1, documentos=[d for d in manifesto.documentos if d.identificador != "MTPREV-DOC-02"]
    )

    assert await indice.desautorizar_fora_do_manifesto(sessao, so_o_02) == ["MTPREV-DOC-02"]
    assert await indice.buscar(sessao, embutidor, manifesto, "prazo aposentadoria") == []
    registro = await indice.registro(sessao, "MTPREV-DOC-02")
    assert (registro.situacao, registro.trechos) == (SituacaoAcervo.DESAUTORIZADO, 0)


def _com_vigencia(identificador: str, vigencia: Vigencia | None) -> Manifesto:
    return Manifesto(
        versao=1,
        documentos=[
            d.model_copy(update={"vigencia": vigencia}) if d.identificador == identificador else d
            for d in carregar_manifesto().documentos
        ],
    )


async def test_trecho_de_documento_revogado_ou_vencido_nao_volta(sessao: AsyncSession) -> None:
    embutidor = await _indexar_dois(sessao)
    ontem, revogado = hoje() - timedelta(days=1), SituacaoVigencia.REVOGADO

    async def achados(vigencia: Vigencia | None) -> list[str]:
        manifesto = _com_vigencia("MTPREV-DOC-02", vigencia)
        encontrados = await indice.buscar(sessao, embutidor, manifesto, "prazo aposentadoria")
        return [a.documento_id for a in encontrados]

    for fora in (
        Vigencia(situacao=revogado),
        Vigencia(situacao=revogado, fim=hoje() + timedelta(days=30)),
        Vigencia(fim=ontem),
        Vigencia(situacao=SituacaoVigencia.VIGENTE, fim=ontem),
    ):
        assert await achados(fora) == ["MTPREV-DOC-03"], fora
    for dentro in (
        None,
        Vigencia(texto="Revogado, diz a fonte, mas ninguém conferiu"),
        Vigencia(situacao=SituacaoVigencia.VIGENTE),
        Vigencia(fim=hoje()),
    ):
        assert await achados(dentro) == ["MTPREV-DOC-02", "MTPREV-DOC-03"], dentro


async def test_coleta_nova_nao_tira_da_busca_o_indexado(sessao: AsyncSession) -> None:
    embutidor = await _indexar_dois(sessao)
    await indice.registrar_coleta(sessao, "MTPREV-DOC-02")
    achados = await indice.buscar(sessao, embutidor, carregar_manifesto(), "prazo aposentadoria")
    assert achados[0].documento_id == "MTPREV-DOC-02"


async def test_busca_ignora_indice_de_outro_modelo(sessao: AsyncSession) -> None:
    await _indexar_dois(sessao)
    outro = EmbutidorFalso()
    outro.modelo = "outro"
    assert await indice.buscar(sessao, outro, carregar_manifesto(), "prazo") == []


def _solicitacao() -> SolicitacaoModelo:
    return SolicitacaoModelo(
        id=0,
        protocolo="MTP-2026-999999",
        servico_codigo=CodigoServico.MTP06,
        situacao=SituacaoSolicitacao.EM_PROCESSAMENTO,
        canal=Canal.PORTAL,
        texto_original="Até quando faço o recadastramento?",
    )


async def test_trecho_do_acervo_vira_fonte_que_a_barreira_aceita(sessao: AsyncSession) -> None:
    manifesto, embutidor = carregar_manifesto(), EmbutidorFalso()
    doc = manifesto.por_id("MTPREV-DOC-26")
    assert doc is not None
    texto = (
        "Art. 1º Realizar, no período de 03 de agosto de 2026 a 11 de setembro de 2026,\n"
        "o recadastramento."
    )
    await indice.indexar(sessao, doc, [Pagina(1, None, texto)], embutidor, Parametros())
    achados = await indice.buscar(sessao, embutidor, manifesto, "recadastramento período", k=1)
    lido, evidencias = resultado_da_busca(achados)
    assert lido.startswith("[MTPREV-DOC-26, p. 1 — Portaria nº 473/2026")

    def proposta(documento_id: str) -> Proposta:
        return Proposta(
            categoria=CodigoServico.MTP06,
            tipo_pedido="informacao",
            campos=[],
            pendencias=[],
            conclusao="Informa o período.",
            fundamentos=["Portaria 473/2026"],
            fontes=[
                TrechoCitado(
                    documento_id=documento_id,
                    trecho="de 03 de agosto de 2026 a 11 de setembro de 2026, o recadastramento",
                )
            ],
            minuta="O recadastramento vai de 03 de agosto de 2026 a 11 de setembro de 2026.",
        )

    certo = montar_dicionario(_solicitacao(), Proposicao(proposta("MTPREV-DOC-26"), evidencias), 0)
    assert certo.minuta_resposta is not None
    assert [(f.titulo, f.pagina, f.secao) for f in certo.fontes] == [(doc.titulo, 1, None)]

    trocado = montar_dicionario(
        _solicitacao(), Proposicao(proposta("MTPREV-DOC-29"), evidencias), 0
    )
    barreira = next(v for v in trocado.verificacoes if v.regra == REGRA)
    assert trocado.minuta_resposta is None
    assert "MTPREV-DOC-29: nenhuma ferramenta devolveu este documento" in barreira.detalhe


def test_gabarito_da_avaliacao_separa_documento_e_secao() -> None:
    pergunta = avaliar.Pergunta(
        "Em quanto tempo sai a pensão?",
        (
            avaliar.Relevante("Até 30 dias corridos", frozenset({"MTPREV-DOC-03"})),
            avaliar.Relevante(
                "Até 30 dias corridos", frozenset({"MTPREV-DOC-01"}), secao="Pensão por Morte"
            ),
        ),
    )

    def trecho(secao: str | None) -> Trecho:
        return Trecho(0, None, secao, "Quanto tempo leva?\nAté  30 dias corridos.")

    assert avaliar.relevante(pergunta, "MTPREV-DOC-03", trecho(None))
    assert avaliar.relevante(pergunta, "MTPREV-DOC-01", trecho("Solicitar Pensão por Morte"))
    assert not avaliar.relevante(pergunta, "MTPREV-DOC-01", trecho("Solicitar CTC"))
    assert not avaliar.relevante(pergunta, "MTPREV-DOC-04", trecho(None))


def _pdf_so_imagem() -> bytes:
    """Uma página sem camada de texto, como a portaria digitalizada."""
    imagem = Image.new("RGB", (400, 120), "white")
    ImageDraw.Draw(imagem).text((20, 50), "PORTARIA 1068", fill="black")
    saida = io.BytesIO()
    imagem.save(saida, format="PDF")
    return saida.getvalue()


def _jpeg() -> bytes:
    saida = io.BytesIO()
    Image.new("RGB", (40, 20), "white").save(saida, format="JPEG")
    return saida.getvalue()


def test_pagina_digitalizada_e_imagem_passam_pelo_ocr_do_acervo() -> None:
    lidas: list[tuple[int, int]] = []

    def ler(imagem: Image.Image) -> str:
        lidas.append(imagem.size)
        return "Art. 1º Fica instituído o SISPREV Web no âmbito do MTPrev."

    sem_ajuste = carregar_curadoria().de("MTPREV-DOC-32")
    pdf = extracao.extrair_conteudo(_pdf_so_imagem(), "pdf", sem_ajuste, ler)
    assert [p.numero for p in pdf] == [1]
    assert "SISPREV Web" in pdf[0].texto

    jpg = extracao.extrair_conteudo(_jpeg(), "jpg", sem_ajuste, ler)
    assert jpg == [Pagina(1, None, "Art. 1º Fica instituído o SISPREV Web no âmbito do MTPrev.")]
    assert len(lidas) == 2

    # Sem leitor (fora do contêiner), o documento digitalizado não tem texto: não entra.
    assert extracao.extrair_conteudo(_jpeg(), "jpg", sem_ajuste) == []
    assert extracao.extrair_conteudo(_pdf_so_imagem(), "pdf", sem_ajuste) == []


def test_coleta_reconhece_a_imagem_do_calendario() -> None:
    assert coleta.conferir(_jpeg(), FormatoDocumento.OUTRO) == "jpg"
