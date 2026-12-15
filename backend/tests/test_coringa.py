"""O perfil coringa da apresentação: age como qualquer perfil, e só `usuarios_demo` o cria."""

from collections.abc import Awaitable, Callable

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from plataforma.aplicacao import solicitacoes
from plataforma.contratos.enums import Perfil, SituacaoSolicitacao, TipoAtor
from plataforma.nucleo.estados import TRANSICOES, validar_transicao
from tests.test_agente import PEDIDO, Falso, _rodar

S = SituacaoSolicitacao
Entrar = Callable[[Perfil], Awaitable[dict[str, str]]]


@pytest.mark.parametrize(
    ("de", "para"), [par for par, regra in TRANSICOES.items() if TipoAtor.HUMANO in regra.atores]
)
def test_coringa_faz_toda_transicao_humana(de: S, para: S) -> None:
    validar_transicao(de, para, TipoAtor.HUMANO, Perfil.CORINGA, "justificativa")


def test_coringa_nao_faz_o_que_e_so_do_sistema() -> None:
    with pytest.raises(Exception, match="não pode"):
        validar_transicao(S.APROVADA, S.RESPONDIDA, TipoAtor.HUMANO, Perfil.CORINGA)


async def test_coringa_aprova_e_o_historico_guarda_o_perfil(
    cliente: AsyncClient, sessao: AsyncSession, entrar_como: Entrar
) -> None:
    _, s = await _rodar(cliente, sessao, Falso(), PEDIDO)
    cabecalho = await entrar_como(Perfil.CORINGA)
    r = await cliente.post(
        f"/solicitacoes/{s.protocolo}/revisao",
        json={"decisao": "aprovada", "versao": 1},
        headers=cabecalho,
    )
    assert r.status_code == 204, r.text
    aprovada = await solicitacoes.buscar(sessao, s.protocolo)
    assert aprovada is not None
    await sessao.refresh(aprovada)
    assert aprovada.situacao is S.APROVADA
    ultima = aprovada.historico[-1]
    assert (ultima.ator_id, ultima.perfil) == ("coringa", Perfil.CORINGA)


async def test_coringa_abre_todas_as_areas(cliente: AsyncClient, entrar_como: Entrar) -> None:
    cabecalho = await entrar_como(Perfil.CORINGA)
    for rota in ("/solicitacoes", "/contas", "/relatorios", "/acervo", "/indicadores"):
        r = await cliente.get(rota, headers=cabecalho)
        assert r.status_code == 200, (rota, r.text)
    r = await cliente.get("/auditoria", params={"protocolo": "MTP-2026-000001"}, headers=cabecalho)
    assert r.status_code == 200


async def test_admin_nao_distribui_o_coringa(cliente: AsyncClient, entrar_como: Entrar) -> None:
    admin = await entrar_como(Perfil.ADMIN)
    r = await cliente.post(
        "/contas",
        json={"login": "outro.coringa", "nome": "Outro coringa", "perfil": "coringa"},
        headers=admin,
    )
    assert r.status_code == 422
    criada = await cliente.post(
        "/contas", json={"login": "maria.teste", "nome": "Maria", "perfil": "gestor"}, headers=admin
    )
    assert criada.status_code == 201
    r = await cliente.patch("/contas/maria.teste", json={"perfil": "coringa"}, headers=admin)
    assert r.status_code == 422
