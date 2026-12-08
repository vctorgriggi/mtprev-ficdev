import re
from collections.abc import Awaitable, Callable

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from plataforma.contratos.enums import Perfil
from plataforma.worker import iniciar_processamento
from tests.conftest import FilaFalsa

EntrarComo = Callable[[Perfil], Awaitable[dict[str, str]]]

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


async def test_mesma_chave_nao_duplica(
    cliente: AsyncClient, fila: FilaFalsa, entrar_como: EntrarComo
) -> None:
    cabecalho = {"chave-idempotencia": "envio-123"}
    primeira = await cliente.post("/solicitacoes", json=NOVA, headers=cabecalho)
    segunda = await cliente.post("/solicitacoes", json=NOVA, headers=cabecalho)
    assert (primeira.status_code, segunda.status_code) == (201, 200)
    assert primeira.json()["protocolo"] == segunda.json()["protocolo"]
    assert len(fila.protocolos) == 1
    atendente = await entrar_como(Perfil.ATENDENTE)
    assert len((await cliente.get("/solicitacoes", headers=atendente)).json()) == 1


async def test_entrada_invalida(cliente: AsyncClient, entrar_como: EntrarComo) -> None:
    assert (await cliente.post("/solicitacoes", json=NOVA | {"servico": "X"})).status_code == 422
    assert (await cliente.post("/solicitacoes", json=NOVA | {"texto": ""})).status_code == 422
    assert (await cliente.post("/solicitacoes", json=NOVA | {"extra": 1})).status_code == 422
    analista = await entrar_como(Perfil.ANALISTA_BENEFICIOS)
    assert (await cliente.get("/solicitacoes/MTP-2026-999999", headers=analista)).status_code == 404
    assert (await cliente.get("/solicitacoes/MTP-2026-999999/andamento")).status_code == 404


async def test_filtro_por_situacao(cliente: AsyncClient, entrar_como: EntrarComo) -> None:
    await cliente.post("/solicitacoes", json=NOVA)
    auditor = await entrar_como(Perfil.AUDITOR)
    recebidas = await cliente.get("/solicitacoes?situacao=recebida", headers=auditor)
    assert len(recebidas.json()) == 1
    assert (await cliente.get("/solicitacoes?situacao=aprovada", headers=auditor)).json() == []


async def test_worker_inicia_processamento_uma_vez(
    cliente: AsyncClient, sessao: AsyncSession, entrar_como: EntrarComo
) -> None:
    protocolo = (await cliente.post("/solicitacoes", json=NOVA)).json()["protocolo"]
    assert await iniciar_processamento({}, protocolo) == "em_processamento"
    assert (await iniciar_processamento({}, protocolo)).startswith("ignorado")
    atendente = await entrar_como(Perfil.ATENDENTE)
    detalhe = (await cliente.get(f"/solicitacoes/{protocolo}", headers=atendente)).json()
    assert detalhe["situacao"] == "em_processamento"
    assert [h["para"] for h in detalhe["historico"]] == ["recebida", "em_processamento"]
    assert detalhe["historico"][1]["ator_tipo"] == "sistema"


async def test_andamento_publico_nao_expoe_texto_nem_quem_mexeu(cliente: AsyncClient) -> None:
    protocolo = (await cliente.post("/solicitacoes", json=NOVA)).json()["protocolo"]
    await iniciar_processamento({}, protocolo)
    andamento = (await cliente.get(f"/solicitacoes/{protocolo}/andamento")).json()
    assert set(andamento) == {"protocolo", "servico_codigo", "situacao", "criada_em", "etapas"}
    assert [e["situacao"] for e in andamento["etapas"]] == ["recebida", "em_processamento"]
    assert set(andamento["etapas"][0]) == {"situacao", "em"}


async def test_ficha_e_fila_exigem_sessao(cliente: AsyncClient) -> None:
    protocolo = (await cliente.post("/solicitacoes", json=NOVA)).json()["protocolo"]
    assert (await cliente.get("/solicitacoes")).status_code == 401
    assert (await cliente.get(f"/solicitacoes/{protocolo}")).status_code == 401


@pytest.mark.parametrize("perfil", [Perfil.ATENDENTE, Perfil.ANALISTA_BENEFICIOS, Perfil.AUDITOR])
async def test_quem_trabalha_a_fila_le_solicitacoes(
    cliente: AsyncClient, entrar_como: EntrarComo, perfil: Perfil
) -> None:
    protocolo = (await cliente.post("/solicitacoes", json=NOVA)).json()["protocolo"]
    cabecalho = await entrar_como(perfil)
    assert (await cliente.get("/solicitacoes", headers=cabecalho)).status_code == 200
    assert (await cliente.get(f"/solicitacoes/{protocolo}", headers=cabecalho)).status_code == 200


@pytest.mark.parametrize(
    "perfil",
    [Perfil.ANALISTA_GESTAO, Perfil.GESTOR, Perfil.CURADOR_ACERVO, Perfil.ADMIN],
)
async def test_outros_perfis_nao_leem_solicitacoes(
    cliente: AsyncClient, entrar_como: EntrarComo, perfil: Perfil
) -> None:
    protocolo = (await cliente.post("/solicitacoes", json=NOVA)).json()["protocolo"]
    cabecalho = await entrar_como(perfil)
    assert (await cliente.get("/solicitacoes", headers=cabecalho)).status_code == 403
    assert (await cliente.get(f"/solicitacoes/{protocolo}", headers=cabecalho)).status_code == 403
