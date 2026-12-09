"""O acervo no painel: o curador vê o manifesto com o estado do índice, suspende, envia o arquivo
bloqueado e pede atualização ao worker. Sem rede e sem OpenAI."""

from collections.abc import Awaitable, Callable
from pathlib import Path

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from plataforma.acervo import coleta, indice
from plataforma.acervo.manifesto import carregar_manifesto
from plataforma.contratos.enums import Perfil
from plataforma.worker import atualizar_acervo
from tests.conftest import FilaFalsa
from tests.test_acervo import EmbutidorFalso, _indexar_dois

Entrar = Callable[[Perfil], Awaitable[dict[str, str]]]

PAGINA_HTML = (
    "<html><body><main><h1>Perguntas frequentes</h1>"
    + "<p>O prazo de análise da aposentadoria é de cento e vinte dias.</p>" * 30
    + "</main></body></html>"
).encode()


@pytest.fixture(autouse=True)
def volume(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setattr(coleta, "pasta", lambda: tmp_path)
    return tmp_path


async def test_curador_ve_o_manifesto_com_o_estado_do_indice(
    cliente: AsyncClient, sessao: AsyncSession, entrar_como: Entrar
) -> None:
    await _indexar_dois(sessao)
    curador = await entrar_como(Perfil.CURADOR_ACERVO)
    r = await cliente.get("/acervo", headers=curador)
    assert r.status_code == 200
    docs = {d["documento"]["identificador"]: d for d in r.json()}
    assert list(docs) == [d.identificador for d in carregar_manifesto().documentos]

    assert docs["MTPREV-DOC-02"]["estado"]["situacao"] == "indexado"
    assert docs["MTPREV-DOC-02"]["estado"]["trechos"] == 1
    assert docs["MTPREV-DOC-04"]["estado"] | {"arquivo": None} == {
        "situacao": "pendente",
        "motivo": "não coletado",
        "paginas": 0,
        "trechos": 0,
        "suspenso": False,
        "na_fila": False,
        "arquivo": None,
        "coletado_em": None,
        "indexado_em": None,
    }
    assert docs["MTPREV-DOC-32"]["pendente_na_curadoria"].startswith("PDF sem camada de texto")
    assert docs["MTPREV-DOC-16"]["recorte"] is True
    assert docs["MTPREV-DOC-01"]["recebe_arquivo"] is False

    analista = await entrar_como(Perfil.ANALISTA_BENEFICIOS)
    assert (await cliente.get("/acervo", headers=analista)).status_code == 403
    assert (await cliente.get("/acervo/MTPREV-DOC-99", headers=curador)).status_code == 404


async def test_suspender_tira_da_busca_e_autorizar_devolve_sem_reindexar(
    cliente: AsyncClient, sessao: AsyncSession, entrar_como: Entrar
) -> None:
    embutidor = await _indexar_dois(sessao)
    curador = await entrar_como(Perfil.CURADOR_ACERVO)
    url = "/acervo/MTPREV-DOC-02/suspensao"

    async def achados() -> list[str]:
        manifesto = carregar_manifesto()
        encontrados = await indice.buscar(sessao, embutidor, manifesto, "prazo aposentadoria")
        return [a.documento_id for a in encontrados]

    assert await achados() == ["MTPREV-DOC-02", "MTPREV-DOC-03"]
    r = await cliente.post(url, json={"motivo": "  Norma revogada  "}, headers=curador)
    assert r.status_code == 200, r.text
    ficha = r.json()
    assert ficha["estado"]["suspenso"] is True
    assert ficha["estado"]["trechos"] == 1
    [evento] = ficha["eventos"]
    assert (evento["acao"], evento["detalhe"], evento["autor"]) == (
        "suspendeu",
        "Norma revogada",
        "Teste curador_acervo",
    )
    assert await achados() == ["MTPREV-DOC-03"]
    assert (await cliente.post(url, json={"motivo": "outra"}, headers=curador)).status_code == 409

    r = await cliente.delete(url, headers=curador)
    assert r.status_code == 200
    assert [e["acao"] for e in r.json()["eventos"]] == ["autorizou", "suspendeu"]
    assert await achados() == ["MTPREV-DOC-02", "MTPREV-DOC-03"]
    assert (await cliente.delete(url, headers=curador)).status_code == 409
    sem_motivo = await cliente.post(url, json={"motivo": "  "}, headers=curador)
    assert sem_motivo.status_code == 422


async def test_arquivo_enviado_passa_pela_conferencia_e_vai_para_a_fila(
    cliente: AsyncClient, entrar_como: Entrar, fila: FilaFalsa
) -> None:
    curador = await entrar_como(Perfil.CURADOR_ACERVO)

    async def enviar(identificador: str, conteudo: bytes) -> int:
        r = await cliente.post(
            f"/acervo/{identificador}/arquivo",
            files={"arquivo": ("baixado.pdf", conteudo)},
            headers=curador,
        )
        return r.status_code

    bloqueio = b"<html><body>Verificando acesso... captcha</body></html>"
    assert await enviar("MTPREV-DOC-02", bloqueio) == 422
    assert await enviar("MTPREV-DOC-01", b"%PDF-1.4") == 409  # montado pela API do portal
    assert await enviar("MTPREV-DOC-32", b"%PDF-1.4") == 409  # pendente na curadoria
    assert await enviar("MTPREV-DOC-99", b"%PDF-1.4") == 404
    assert fila.acervo == []
    assert coleta.localizar("MTPREV-DOC-02") is None

    assert await enviar("MTPREV-DOC-02", b"%PDF-1.4 conteudo") == 202
    assert fila.acervo == [("MTPREV-DOC-02", False)]
    ficha = (await cliente.get("/acervo/MTPREV-DOC-02", headers=curador)).json()
    estado = ficha["estado"]
    assert (estado["situacao"], estado["motivo"], estado["na_fila"], estado["arquivo"]) == (
        "coletado",
        None,
        True,
        "MTPREV-DOC-02.pdf",
    )
    assert ficha["eventos"][0]["acao"] == "enviou_arquivo"
    assert ficha["eventos"][0]["detalhe"].startswith("MTPREV-DOC-02.pdf, sha256 ")

    # Um pedido por vez: o segundo espera o worker concluir o primeiro.
    assert await enviar("MTPREV-DOC-02", b"%PDF-1.4 outro") == 409
    r = await cliente.post(
        "/acervo/MTPREV-DOC-02/atualizacao", json={"coletar": True}, headers=curador
    )
    assert r.status_code == 409
    assert fila.acervo == [("MTPREV-DOC-02", False)]


async def test_indexar_sem_arquivo_e_recusado_e_coleta_vai_para_a_fila(
    cliente: AsyncClient, entrar_como: Entrar, fila: FilaFalsa
) -> None:
    curador = await entrar_como(Perfil.CURADOR_ACERVO)
    url = "/acervo/MTPREV-DOC-03/atualizacao"
    assert (await cliente.post(url, json={"coletar": False}, headers=curador)).status_code == 409
    r = await cliente.post(url, json={"coletar": True}, headers=curador)
    assert r.status_code == 202
    assert r.json()["estado"]["na_fila"] is True
    assert r.json()["eventos"][0]["acao"] == "pediu_coleta"
    assert fila.acervo == [("MTPREV-DOC-03", True)]


async def test_worker_indexa_o_arquivo_enviado_e_libera_o_documento(
    cliente: AsyncClient, sessao: AsyncSession, entrar_como: Entrar
) -> None:
    curador = await entrar_como(Perfil.CURADOR_ACERVO)
    r = await cliente.post(
        "/acervo/MTPREV-DOC-09/arquivo",
        files={"arquivo": ("faq.html", PAGINA_HTML)},
        headers=curador,
    )
    assert r.status_code == 202, r.text

    resultado = await atualizar_acervo({"embutidor": EmbutidorFalso()}, "MTPREV-DOC-09", False)
    assert resultado.startswith("indexado")
    ficha = (await cliente.get("/acervo/MTPREV-DOC-09", headers=curador)).json()
    assert (ficha["estado"]["situacao"], ficha["estado"]["na_fila"]) == ("indexado", False)
    assert ficha["eventos"][0] | {"em": None} == {
        "acao": "concluiu",
        "detalhe": resultado,
        "autor": None,
        "em": None,
    }

    # Sem chave da OpenAI o worker não indexa, mas libera o documento e diz por quê.
    await cliente.post(
        "/acervo/MTPREV-DOC-09/atualizacao", json={"coletar": False}, headers=curador
    )
    await atualizar_acervo({}, "MTPREV-DOC-09", False)
    ficha = (await cliente.get("/acervo/MTPREV-DOC-09", headers=curador)).json()
    assert (ficha["estado"]["situacao"], ficha["estado"]["na_fila"]) == ("indexado", False)
    assert ficha["eventos"][0]["acao"] == "falhou"
