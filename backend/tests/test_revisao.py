from collections.abc import Awaitable, Callable
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from plataforma.aplicacao import revisao, solicitacoes
from plataforma.contratos.dicionario import DicionarioResposta
from plataforma.contratos.enums import Perfil, SituacaoSolicitacao, TipoAtor
from plataforma.worker import entregar_resposta, iniciar_processamento
from tests.conftest import FilaFalsa

EntrarComo = Callable[[Perfil], Awaitable[dict[str, str]]]

NOVA = {"servico": "MTP03", "texto": "Quais documentos para pensão por morte?"}
MINUTA = "Para a pensão por morte, apresente a certidão de óbito e os documentos do dependente."


async def _aguardando_revisao(
    cliente: AsyncClient, sessao: AsyncSession, minuta: str | None = MINUTA
) -> dict[str, Any]:
    """Faz o papel do agente: grava o dicionário e propõe a revisão."""
    criada = (await cliente.post("/solicitacoes", json=NOVA)).json()
    protocolo = criada["protocolo"]
    await iniciar_processamento({}, protocolo)
    solicitacao = await solicitacoes.buscar(sessao, protocolo)
    assert solicitacao is not None
    await revisao.gravar_dicionario(
        sessao,
        solicitacao,
        DicionarioResposta(
            protocolo=protocolo,
            categoria="MTP03",
            fontes=[
                {
                    "documento_id": "MTPREV-DOC-03",
                    "titulo": "Solicitar Benefício de Pensão por Morte",
                    "pagina": 2,
                    "trecho": "certidão de óbito",
                }
            ],
            minuta_resposta=minuta,
            situacao=SituacaoSolicitacao.AGUARDANDO_REVISAO,
        ),
    )
    await solicitacoes.transicionar(
        sessao, solicitacao, SituacaoSolicitacao.AGUARDANDO_REVISAO, ator=TipoAtor.AGENTE
    )
    return dict(criada)


async def _revisar(
    cliente: AsyncClient, cabecalho: dict[str, str], protocolo: str, **corpo: str
) -> int:
    r = await cliente.post(f"/solicitacoes/{protocolo}/revisao", json=corpo, headers=cabecalho)
    return r.status_code


async def _andamento(cliente: AsyncClient, criada: dict[str, Any]) -> dict[str, Any]:
    r = await cliente.post(
        "/solicitacoes/andamento",
        json={"protocolo": criada["protocolo"], "codigo": criada["codigo_acompanhamento"]},
    )
    assert r.status_code == 200, r.text
    return dict(r.json())


async def test_ficha_traz_o_dicionario(
    cliente: AsyncClient, sessao: AsyncSession, entrar_como: EntrarComo
) -> None:
    protocolo = (await _aguardando_revisao(cliente, sessao))["protocolo"]
    atendente = await entrar_como(Perfil.ATENDENTE)
    ficha = (await cliente.get(f"/solicitacoes/{protocolo}", headers=atendente)).json()
    assert ficha["dicionario"]["minuta_resposta"] == MINUTA
    assert ficha["dicionario"]["versao"] == 1


async def test_analista_aprova_e_o_worker_entrega(
    cliente: AsyncClient, sessao: AsyncSession, entrar_como: EntrarComo, fila: FilaFalsa
) -> None:
    criada = await _aguardando_revisao(cliente, sessao)
    protocolo = criada["protocolo"]
    assert (await _andamento(cliente, criada))["resposta"] is None

    analista = await entrar_como(Perfil.ANALISTA_BENEFICIOS)
    assert await _revisar(cliente, analista, protocolo, decisao="aprovada") == 204
    assert fila.entregas == [protocolo]

    assert await entregar_resposta({}, protocolo) == "respondida"
    assert (await entregar_resposta({}, protocolo)).startswith("ignorado")
    andamento = await _andamento(cliente, criada)
    assert andamento["situacao"] == "respondida"
    assert andamento["resposta"] == MINUTA
    assert andamento["fontes"] == ["Solicitar Benefício de Pensão por Morte"]

    ficha = (await cliente.get(f"/solicitacoes/{protocolo}", headers=analista)).json()
    assert ficha["dicionario"]["revisao"]["responsavel_id"] == "analista_beneficios"
    assert ficha["dicionario"]["situacao"] == "respondida"
    assert ficha["historico"][-2]["perfil"] == "analista_beneficios"


@pytest.mark.parametrize("decisao", ["reprovada", "em_correcao"])
async def test_atendente_so_pede_complementacao(
    cliente: AsyncClient, sessao: AsyncSession, entrar_como: EntrarComo, decisao: str
) -> None:
    protocolo = (await _aguardando_revisao(cliente, sessao))["protocolo"]
    atendente = await entrar_como(Perfil.ATENDENTE)
    assert await _revisar(cliente, atendente, protocolo, decisao="aprovada") == 403
    assert await _revisar(cliente, atendente, protocolo, decisao=decisao, justificativa="x") == 403
    assert (
        await _revisar(
            cliente,
            atendente,
            protocolo,
            decisao="aguardando_complementacao",
            justificativa="Falta a certidão de óbito.",
        )
        == 204
    )


@pytest.mark.parametrize("perfil", [Perfil.AUDITOR, Perfil.GESTOR, Perfil.ADMIN])
async def test_outros_perfis_nao_revisam(
    cliente: AsyncClient, sessao: AsyncSession, entrar_como: EntrarComo, perfil: Perfil
) -> None:
    protocolo = (await _aguardando_revisao(cliente, sessao))["protocolo"]
    cabecalho = await entrar_como(perfil)
    assert await _revisar(cliente, cabecalho, protocolo, decisao="aprovada") == 403


async def test_reprovar_exige_justificativa_e_nao_libera_resposta(
    cliente: AsyncClient, sessao: AsyncSession, entrar_como: EntrarComo, fila: FilaFalsa
) -> None:
    criada = await _aguardando_revisao(cliente, sessao)
    protocolo = criada["protocolo"]
    analista = await entrar_como(Perfil.ANALISTA_BENEFICIOS)
    assert await _revisar(cliente, analista, protocolo, decisao="reprovada") == 422
    assert (
        await _revisar(
            cliente, analista, protocolo, decisao="reprovada", justificativa="Fonte errada."
        )
        == 204
    )
    assert fila.entregas == []
    andamento = await _andamento(cliente, criada)
    assert andamento["situacao"] == "reprovada"
    assert andamento["resposta"] is None


async def test_so_revisa_o_que_aguarda_revisao(
    cliente: AsyncClient, entrar_como: EntrarComo
) -> None:
    protocolo = (await cliente.post("/solicitacoes", json=NOVA)).json()["protocolo"]
    analista = await entrar_como(Perfil.ANALISTA_BENEFICIOS)
    assert await _revisar(cliente, analista, protocolo, decisao="aprovada") == 409
    assert await _revisar(cliente, analista, "MTP-2026-999999", decisao="aprovada") == 404


async def test_sem_minuta_nao_aprova(
    cliente: AsyncClient, sessao: AsyncSession, entrar_como: EntrarComo
) -> None:
    protocolo = (await _aguardando_revisao(cliente, sessao, minuta=None))["protocolo"]
    analista = await entrar_como(Perfil.ANALISTA_BENEFICIOS)
    assert await _revisar(cliente, analista, protocolo, decisao="aprovada") == 409


async def test_nova_versao_preserva_a_anterior(cliente: AsyncClient, sessao: AsyncSession) -> None:
    protocolo = (await _aguardando_revisao(cliente, sessao))["protocolo"]
    solicitacao = await solicitacoes.buscar(sessao, protocolo)
    assert solicitacao is not None
    atual = await revisao.ultimo_dicionario(sessao, solicitacao)
    assert atual is not None
    nova = await revisao.gravar_dicionario(
        sessao, solicitacao, atual.model_copy(update={"minuta_resposta": "Outra redação."})
    )
    assert nova.versao == 2
    ultimo = await revisao.ultimo_dicionario(sessao, solicitacao)
    assert ultimo is not None and ultimo.minuta_resposta == "Outra redação."
