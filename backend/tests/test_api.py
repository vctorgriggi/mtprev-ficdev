import re

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from plataforma.worker import iniciar_processamento
from tests.conftest import FilaFalsa

NOVA = {"servico": "MTP03", "texto": "Quais documentos para pensão por morte?"}


async def test_servicos(cliente: AsyncClient) -> None:
    lista = (await cliente.get("/servicos")).json()
    assert len(lista) == 10
    assert (await cliente.get("/servicos/MTP05")).json()["nome"].startswith("Certidão")
    assert (await cliente.get("/servicos/MTP99")).status_code == 422


async def test_criar_gera_protocolo_historico_e_enfileira(
    cliente: AsyncClient, fila: FilaFalsa
) -> None:
    r = await cliente.post("/solicitacoes", json=NOVA)
    assert r.status_code == 201
    corpo = r.json()
    assert re.fullmatch(r"MTP-\d{4}-\d{6}", corpo["protocolo"])
    assert corpo["situacao"] == "recebida"
    assert [(h["de"], h["para"]) for h in corpo["historico"]] == [(None, "recebida")]
    assert fila.protocolos == [corpo["protocolo"]]


async def test_mesma_chave_nao_duplica(cliente: AsyncClient, fila: FilaFalsa) -> None:
    cabecalho = {"chave-idempotencia": "envio-123"}
    primeira = await cliente.post("/solicitacoes", json=NOVA, headers=cabecalho)
    segunda = await cliente.post("/solicitacoes", json=NOVA, headers=cabecalho)
    assert (primeira.status_code, segunda.status_code) == (201, 200)
    assert primeira.json()["protocolo"] == segunda.json()["protocolo"]
    assert len(fila.protocolos) == 1
    assert len((await cliente.get("/solicitacoes")).json()) == 1


async def test_entrada_invalida(cliente: AsyncClient) -> None:
    assert (await cliente.post("/solicitacoes", json=NOVA | {"servico": "X"})).status_code == 422
    assert (await cliente.post("/solicitacoes", json=NOVA | {"texto": ""})).status_code == 422
    assert (await cliente.post("/solicitacoes", json=NOVA | {"extra": 1})).status_code == 422
    assert (await cliente.get("/solicitacoes/MTP-2026-999999")).status_code == 404


async def test_filtro_por_situacao(cliente: AsyncClient) -> None:
    await cliente.post("/solicitacoes", json=NOVA)
    assert len((await cliente.get("/solicitacoes?situacao=recebida")).json()) == 1
    assert (await cliente.get("/solicitacoes?situacao=aprovada")).json() == []


async def test_worker_inicia_processamento_uma_vez(
    cliente: AsyncClient, sessao: AsyncSession
) -> None:
    protocolo = (await cliente.post("/solicitacoes", json=NOVA)).json()["protocolo"]
    assert await iniciar_processamento({}, protocolo) == "em_processamento"
    assert (await iniciar_processamento({}, protocolo)).startswith("ignorado")
    detalhe = (await cliente.get(f"/solicitacoes/{protocolo}")).json()
    assert detalhe["situacao"] == "em_processamento"
    assert [h["para"] for h in detalhe["historico"]] == ["recebida", "em_processamento"]
    assert detalhe["historico"][1]["ator_tipo"] == "sistema"
