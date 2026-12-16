import asyncio
import re
from collections.abc import Awaitable, Callable
from typing import Any

import pytest
from httpx import AsyncClient, Response
from sqlalchemy.ext.asyncio import AsyncSession

from plataforma.aplicacao import solicitacoes
from plataforma.contratos.enums import Canal, CodigoServico, Perfil, SituacaoSolicitacao
from plataforma.persistencia.sessao import fabrica_sessoes
from plataforma.worker import iniciar_processamento
from tests.conftest import CotaFalsa, FilaFalsa

EntrarComo = Callable[[Perfil], Awaitable[dict[str, str]]]

NOVA = {"servico": "MTP03", "texto": "Quais documentos para pensão por morte?"}


async def consultar(cliente: AsyncClient, protocolo: str, codigo: str) -> Response:
    return await cliente.post(
        "/solicitacoes/andamento", json={"protocolo": protocolo, "codigo": codigo}
    )


async def test_servicos(cliente: AsyncClient) -> None:
    lista = (await cliente.get("/servicos")).json()
    assert len(lista) == 10
    assert (await cliente.get("/servicos/MTP05")).json()["nome"].startswith("Certidão")
    assert (await cliente.get("/servicos/MTP99")).status_code == 422


async def test_criar_gera_protocolo_historico_e_enfileira(
    cliente: AsyncClient, fila: FilaFalsa
) -> None:
    r = await cliente.post("/solicitacoes", data=NOVA)
    assert r.status_code == 201
    corpo = r.json()
    assert re.fullmatch(r"MTP-\d{4}-\d{6}", corpo["protocolo"])
    assert corpo["situacao"] == "recebida"
    assert re.fullmatch(r"[A-Z2-9]{4}-[A-Z2-9]{4}", corpo["codigo_acompanhamento"])
    # A resposta é pública: nada do que o cidadão escreveu volta nela.
    assert set(corpo) == {
        "protocolo",
        "situacao",
        "criada_em",
        "codigo_acompanhamento",
        "aviso_whatsapp",
    }
    assert fila.protocolos == [corpo["protocolo"]]


async def test_pedidos_demais_do_mesmo_endereco_nao_abrem_nem_rodam_o_agente(
    cliente: AsyncClient, fila: FilaFalsa, cota_de_pedidos: CotaFalsa, entrar_como: EntrarComo
) -> None:
    cota_de_pedidos.livre = False
    r = await cliente.post(
        "/solicitacoes", data=NOVA, headers={"x-forwarded-for": "203.0.113.7, 10.0.0.2"}
    )
    assert r.status_code == 429
    assert cota_de_pedidos.clientes == ["203.0.113.7"]
    assert fila.protocolos == []
    auditor = await entrar_como(Perfil.AUDITOR)
    assert (await cliente.get("/solicitacoes", headers=auditor)).json()["total"] == 0


async def test_mesma_chave_nao_duplica(
    cliente: AsyncClient, fila: FilaFalsa, entrar_como: EntrarComo
) -> None:
    cabecalho = {"chave-idempotencia": "envio-123"}
    primeira = await cliente.post("/solicitacoes", data=NOVA, headers=cabecalho)
    segunda = await cliente.post("/solicitacoes", data=NOVA, headers=cabecalho)
    assert (primeira.status_code, segunda.status_code) == (201, 200)
    assert primeira.json()["protocolo"] == segunda.json()["protocolo"]
    assert len(fila.protocolos) == 1
    # O reenvio troca o código: só o último vale.
    protocolo = segunda.json()["protocolo"]
    velho, novo = primeira.json()["codigo_acompanhamento"], segunda.json()["codigo_acompanhamento"]
    assert velho != novo
    assert (await consultar(cliente, protocolo, velho)).status_code == 404
    assert (await consultar(cliente, protocolo, novo)).status_code == 200
    atendente = await entrar_como(Perfil.ATENDENTE)
    assert (await cliente.get("/solicitacoes", headers=atendente)).json()["total"] == 1


async def test_reenvios_simultaneos_com_a_mesma_chave_abrem_um_pedido(sessao: AsyncSession) -> None:
    async def enviar() -> tuple[str, bool]:
        async with fabrica_sessoes()() as propria:
            criada, agora, _ = await solicitacoes.criar(
                propria,
                servico=CodigoServico.MTP03,
                texto="Quero saber da pensão.",
                canal=Canal.PORTAL,
                cpf=None,
                chave_idempotencia="envio-duplo",
            )
            return criada.protocolo, agora

    enviados = await asyncio.gather(*(enviar() for _ in range(6)))
    assert len({protocolo for protocolo, _ in enviados}) == 1
    assert [agora for _, agora in enviados].count(True) == 1


async def test_entrada_invalida(cliente: AsyncClient, entrar_como: EntrarComo) -> None:
    assert (await cliente.post("/solicitacoes", data=NOVA | {"servico": "X"})).status_code == 422
    assert (await cliente.post("/solicitacoes", data=NOVA | {"texto": ""})).status_code == 422
    assert (await cliente.post("/solicitacoes", data=NOVA | {"extra": 1})).status_code == 422
    analista = await entrar_como(Perfil.ANALISTA_BENEFICIOS)
    assert (await cliente.get("/solicitacoes/MTP-2026-999999", headers=analista)).status_code == 404
    assert (await consultar(cliente, "MTP-2026-999999", "ABCD-EFGH")).status_code == 404
    assert (await consultar(cliente, "../servicos", "ABCD-EFGH")).status_code == 422


async def test_filtro_por_situacao(cliente: AsyncClient, entrar_como: EntrarComo) -> None:
    await cliente.post("/solicitacoes", data=NOVA)
    auditor = await entrar_como(Perfil.AUDITOR)
    recebidas = await cliente.get("/solicitacoes?situacao=recebida", headers=auditor)
    assert recebidas.json()["total"] == 1
    aprovadas = await cliente.get("/solicitacoes?situacao=aprovada", headers=auditor)
    assert aprovadas.json() == {"itens": [], "total": 0}


async def test_worker_inicia_processamento_uma_vez(
    cliente: AsyncClient, sessao: AsyncSession, entrar_como: EntrarComo
) -> None:
    protocolo = (await cliente.post("/solicitacoes", data=NOVA)).json()["protocolo"]
    assert await iniciar_processamento({}, protocolo) == "em_processamento"
    assert await iniciar_processamento({}, protocolo) == "em_processamento"
    atendente = await entrar_como(Perfil.ATENDENTE)
    detalhe = (await cliente.get(f"/solicitacoes/{protocolo}", headers=atendente)).json()
    assert detalhe["situacao"] == "em_processamento"
    assert [h["para"] for h in detalhe["historico"]] == ["recebida", "em_processamento"]
    assert detalhe["historico"][1]["ator_tipo"] == "sistema"


async def test_andamento_publico_nao_expoe_texto_nem_quem_mexeu(cliente: AsyncClient) -> None:
    criada = (await cliente.post("/solicitacoes", data=NOVA)).json()
    protocolo = criada["protocolo"]
    await iniciar_processamento({}, protocolo)
    andamento = (await consultar(cliente, protocolo, criada["codigo_acompanhamento"])).json()
    assert set(andamento) == {
        "protocolo",
        "servico_codigo",
        "etapa",
        "criada_em",
        "etapas",
        "resposta",
        "fontes",
        "pendencias",
        "assistente",
    }
    assert andamento["etapa"] == "em_analise"
    assert [e["etapa"] for e in andamento["etapas"]] == ["protocolado", "em_analise"]
    assert set(andamento["etapas"][0]) == {"etapa", "em"}


async def test_andamento_exige_o_codigo_do_protocolo(cliente: AsyncClient) -> None:
    a = (await cliente.post("/solicitacoes", data=NOVA)).json()
    b = (await cliente.post("/solicitacoes", data=NOVA)).json()
    assert (await consultar(cliente, a["protocolo"], b["codigo_acompanhamento"])).status_code == 404
    # Minúsculas e sem hífen: o cidadão digita como der.
    digitado = a["codigo_acompanhamento"].replace("-", "").lower()
    assert (await consultar(cliente, a["protocolo"], digitado)).status_code == 200


async def test_andamento_trava_o_protocolo_depois_de_cinco_erros(cliente: AsyncClient) -> None:
    criada = (await cliente.post("/solicitacoes", data=NOVA)).json()
    protocolo, codigo = criada["protocolo"], criada["codigo_acompanhamento"]
    for _ in range(5):
        assert (await consultar(cliente, protocolo, "ZZZZ-ZZZZ")).status_code == 404
    # Travado: nem o código certo passa até a janela acabar.
    assert (await consultar(cliente, protocolo, codigo)).status_code == 429


async def test_ficha_e_fila_exigem_sessao(cliente: AsyncClient) -> None:
    protocolo = (await cliente.post("/solicitacoes", data=NOVA)).json()["protocolo"]
    assert (await cliente.get("/solicitacoes")).status_code == 401
    assert (await cliente.get(f"/solicitacoes/{protocolo}")).status_code == 401


@pytest.mark.parametrize("perfil", [Perfil.ATENDENTE, Perfil.ANALISTA_BENEFICIOS, Perfil.AUDITOR])
async def test_quem_trabalha_a_fila_le_solicitacoes(
    cliente: AsyncClient, entrar_como: EntrarComo, perfil: Perfil
) -> None:
    protocolo = (await cliente.post("/solicitacoes", data=NOVA)).json()["protocolo"]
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
    protocolo = (await cliente.post("/solicitacoes", data=NOVA)).json()["protocolo"]
    cabecalho = await entrar_como(perfil)
    assert (await cliente.get("/solicitacoes", headers=cabecalho)).status_code == 403
    assert (await cliente.get(f"/solicitacoes/{protocolo}", headers=cabecalho)).status_code == 403


async def test_fila_comeca_por_quem_espera_ha_mais_tempo(
    cliente: AsyncClient, sessao: AsyncSession, entrar_como: EntrarComo
) -> None:
    protocolos = [
        (await cliente.post("/solicitacoes", data=NOVA)).json()["protocolo"] for _ in range(3)
    ]
    respondida = await solicitacoes.buscar(sessao, protocolos[0])
    assert respondida is not None
    respondida.situacao = SituacaoSolicitacao.RESPONDIDA
    await sessao.commit()
    cabecalho = await entrar_como(Perfil.ANALISTA_BENEFICIOS)

    async def fila(**parametros: str | int) -> dict[str, Any]:
        r = await cliente.get("/solicitacoes", params=parametros, headers=cabecalho)
        assert r.status_code == 200
        corpo: dict[str, Any] = r.json()
        return corpo

    def protocolos_de(pagina: dict[str, Any]) -> list[str]:
        return [s["protocolo"] for s in pagina["itens"]]

    assert protocolos_de(await fila()) == protocolos
    assert protocolos_de(await fila(ordem="mais_recentes")) == protocolos[::-1]
    abertas = await fila(em_aberto="true")
    assert (protocolos_de(abertas), abertas["total"]) == (protocolos[1:], 2)
    segunda = await fila(por_pagina=2, pagina=2)
    assert (protocolos_de(segunda), segunda["total"]) == (protocolos[2:], 3)
    assert protocolos_de(await fila(protocolo=protocolos[1][-6:].lower())) == [protocolos[1]]
    assert (await fila(protocolo="%"))["total"] == 0


async def test_simulacao_de_aposentadoria(cliente: AsyncClient) -> None:
    pedido = {
        "nascimento": "1962-03-15",
        "sexo": "homem",
        "categoria": "geral",
        "ingresso_servico_publico": "1990-02-01",
        "ingresso_cargo": "1990-02-01",
        "contribuicao_anterior": {"anos": 2, "meses": 2},
    }
    r = await cliente.post("/simulacao/aposentadoria", json=pedido)
    assert r.status_code == 200
    assert r.json()["leituras"][0]["melhor_hoje"] == "pedagio"

    futuro = {**pedido, "ingresso_servico_publico": "2999-01-01", "ingresso_cargo": "2999-01-01"}
    assert (await cliente.post("/simulacao/aposentadoria", json=futuro)).status_code == 422
    invertido = {**pedido, "ingresso_cargo": "1980-01-01"}
    assert (await cliente.post("/simulacao/aposentadoria", json=invertido)).status_code == 422
