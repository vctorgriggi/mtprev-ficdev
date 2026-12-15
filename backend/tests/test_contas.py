import asyncio
import re
from collections.abc import Awaitable, Callable

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from plataforma.aplicacao import contas
from plataforma.aplicacao.autenticacao import buscar_usuario, gravar_usuario
from plataforma.contratos.enums import Perfil
from plataforma.persistencia.modelos import UsuarioModelo
from plataforma.persistencia.sessao import fabrica_sessoes
from tests.conftest import SENHA_TESTE

EntrarComo = Callable[[Perfil], Awaitable[dict[str, str]]]

MARIA = {"login": "maria.silva", "nome": "Maria Fictícia", "perfil": "atendente"}
SENHA_NOVA = "uma-senha-nova-e-longa"


async def _entrar(cliente: AsyncClient, login: str, senha: str) -> dict[str, str]:
    r = await cliente.post("/autenticacao/entrar", json={"login": login, "senha": senha})
    assert r.status_code == 200, r.text
    return {"authorization": f"Bearer {r.json()['token']}"}


async def _criar_maria(cliente: AsyncClient, admin: dict[str, str]) -> str:
    r = await cliente.post("/contas", json=MARIA, headers=admin)
    assert r.status_code == 201, r.text
    return str(r.json()["senha_temporaria"])


async def test_sem_sessao_e_401(cliente: AsyncClient) -> None:
    assert (await cliente.get("/contas")).status_code == 401


# O coringa abre tudo por exceção (tests/test_coringa.py).
@pytest.mark.parametrize("perfil", [p for p in Perfil if p not in {Perfil.ADMIN, Perfil.CORINGA}])
async def test_so_admin_gere_contas(
    cliente: AsyncClient, entrar_como: EntrarComo, perfil: Perfil
) -> None:
    cabecalho = await entrar_como(perfil)
    assert (await cliente.get("/contas", headers=cabecalho)).status_code == 403
    assert (await cliente.post("/contas", json=MARIA, headers=cabecalho)).status_code == 403


async def test_admin_cria_conta_com_senha_temporaria(
    cliente: AsyncClient, entrar_como: EntrarComo
) -> None:
    admin = await entrar_como(Perfil.ADMIN)
    r = await cliente.post("/contas", json=MARIA, headers=admin)
    assert r.status_code == 201
    corpo = r.json()
    assert re.fullmatch(r"([A-Z2-9]{4}-){3}[A-Z2-9]{4}", corpo["senha_temporaria"])
    assert corpo["conta"]["troca_senha_pendente"] is True
    assert corpo["conta"]["ultimo_acesso_em"] is None
    assert (await cliente.post("/contas", json=MARIA, headers=admin)).status_code == 409
    maiuscula = MARIA | {"login": "Maria.Silva"}
    assert (await cliente.post("/contas", json=maiuscula, headers=admin)).status_code == 422
    logins = [c["login"] for c in (await cliente.get("/contas", headers=admin)).json()]
    assert sorted(logins) == ["admin", "maria.silva"]


async def test_troca_pendente_bloqueia_tudo_menos_a_troca(
    cliente: AsyncClient, entrar_como: EntrarComo
) -> None:
    senha = await _criar_maria(cliente, await entrar_como(Perfil.ADMIN))
    maria = await _entrar(cliente, "maria.silva", senha)
    outra_sessao = await _entrar(cliente, "maria.silva", senha)

    eu = (await cliente.get("/autenticacao/eu", headers=maria)).json()
    assert eu["troca_senha_pendente"] is True
    assert (await cliente.get("/solicitacoes", headers=maria)).status_code == 428

    def troca(atual: str, nova: str) -> dict[str, str]:
        return {"atual": atual, "nova": nova}

    url = "/autenticacao/senha"
    assert (
        await cliente.post(url, json=troca("errada", SENHA_NOVA), headers=maria)
    ).status_code == 422
    assert (await cliente.post(url, json=troca(senha, "curta"), headers=maria)).status_code == 422
    assert (await cliente.post(url, json=troca(senha, senha), headers=maria)).status_code == 422
    assert (
        await cliente.post(url, json=troca(senha, SENHA_NOVA), headers=maria)
    ).status_code == 204

    assert (await cliente.get("/solicitacoes", headers=maria)).status_code == 200
    # A troca derruba as outras sessões, não a desta requisição.
    assert (await cliente.get("/autenticacao/eu", headers=outra_sessao)).status_code == 401
    await _entrar(cliente, "maria.silva", SENHA_NOVA)


async def test_troca_de_senha_trava_depois_de_cinco_erros(
    cliente: AsyncClient, entrar_como: EntrarComo
) -> None:
    atendente = await entrar_como(Perfil.ATENDENTE)
    corpo = {"atual": "errada", "nova": SENHA_NOVA}
    for _ in range(5):
        r = await cliente.post("/autenticacao/senha", json=corpo, headers=atendente)
        assert r.status_code == 422
    r = await cliente.post("/autenticacao/senha", json=corpo, headers=atendente)
    assert r.status_code == 429


async def test_admin_muda_perfil_e_desativa(cliente: AsyncClient, entrar_como: EntrarComo) -> None:
    admin = await entrar_como(Perfil.ADMIN)
    senha = await _criar_maria(cliente, admin)
    maria = await _entrar(cliente, "maria.silva", senha)
    await cliente.post(
        "/autenticacao/senha", json={"atual": senha, "nova": SENHA_NOVA}, headers=maria
    )
    assert (await cliente.get("/solicitacoes", headers=maria)).status_code == 200

    r = await cliente.patch("/contas/maria.silva", json={"perfil": "gestor"}, headers=admin)
    assert r.json()["perfil"] == "gestor"
    assert (await cliente.get("/solicitacoes", headers=maria)).status_code == 403

    await cliente.patch("/contas/maria.silva", json={"ativo": False}, headers=admin)
    assert (await cliente.get("/autenticacao/eu", headers=maria)).status_code == 401
    entrar = {"login": "maria.silva", "senha": SENHA_NOVA}
    assert (await cliente.post("/autenticacao/entrar", json=entrar)).status_code == 401

    await cliente.patch("/contas/maria.silva", json={"ativo": True}, headers=admin)
    await _entrar(cliente, "maria.silva", SENHA_NOVA)


async def test_redefinir_senha_derruba_sessoes_e_pede_troca(
    cliente: AsyncClient, entrar_como: EntrarComo
) -> None:
    admin = await entrar_como(Perfil.ADMIN)
    primeira = await _criar_maria(cliente, admin)
    maria = await _entrar(cliente, "maria.silva", primeira)

    r = await cliente.post("/contas/maria.silva/senha", headers=admin)
    assert r.status_code == 200
    nova = r.json()["senha_temporaria"]
    assert nova != primeira
    assert (await cliente.get("/autenticacao/eu", headers=maria)).status_code == 401
    entrar = {"login": "maria.silva", "senha": primeira}
    assert (await cliente.post("/autenticacao/entrar", json=entrar)).status_code == 401
    de_novo = await _entrar(cliente, "maria.silva", nova)
    eu = (await cliente.get("/autenticacao/eu", headers=de_novo)).json()
    assert eu["troca_senha_pendente"] is True


async def test_admin_nao_altera_a_propria_conta(
    cliente: AsyncClient, entrar_como: EntrarComo
) -> None:
    admin = await entrar_como(Perfil.ADMIN)
    r = await cliente.patch("/contas/admin", json={"ativo": False}, headers=admin)
    assert r.status_code == 409
    assert (await cliente.post("/contas/admin/senha", headers=admin)).status_code == 409
    assert (await cliente.get("/contas", headers=admin)).status_code == 200
    r = await cliente.patch("/contas/ninguem", json={"ativo": False}, headers=admin)
    assert r.status_code == 404


async def test_cada_um_muda_o_proprio_nome(cliente: AsyncClient, entrar_como: EntrarComo) -> None:
    atendente = await entrar_como(Perfil.ATENDENTE)
    r = await cliente.patch(
        "/autenticacao/eu", json={"nome": "  Ana Fictícia  "}, headers=atendente
    )
    assert r.status_code == 200
    assert r.json()["nome"] == "Ana Fictícia"
    curto = await cliente.patch("/autenticacao/eu", json={"nome": "A"}, headers=atendente)
    assert curto.status_code == 422
    # Só o nome: perfil pelo /eu não passa.
    perfil = await cliente.patch(
        "/autenticacao/eu", json={"nome": "Ana", "perfil": "admin"}, headers=atendente
    )
    assert perfil.status_code == 422
    assert (await cliente.patch("/autenticacao/eu", json={"nome": "Ana"})).status_code == 401


async def test_senha_temporaria_nao_muda_o_nome(
    cliente: AsyncClient, entrar_como: EntrarComo
) -> None:
    senha = await _criar_maria(cliente, await entrar_como(Perfil.ADMIN))
    maria = await _entrar(cliente, "maria.silva", senha)
    r = await cliente.patch("/autenticacao/eu", json={"nome": "Outra"}, headers=maria)
    assert r.status_code == 428


async def test_admin_corrige_o_nome_de_outra_conta(
    cliente: AsyncClient, entrar_como: EntrarComo
) -> None:
    admin = await entrar_como(Perfil.ADMIN)
    await _criar_maria(cliente, admin)
    r = await cliente.patch(
        "/contas/maria.silva", json={"nome": "Maria S. Fictícia"}, headers=admin
    )
    assert r.json()["nome"] == "Maria S. Fictícia"
    assert r.json()["perfil"] == "atendente"
    proprio = await cliente.patch("/contas/admin", json={"nome": "Outro"}, headers=admin)
    assert proprio.status_code == 409


async def test_dois_admins_que_se_desativam_ao_mesmo_tempo_nao_esvaziam_o_painel(
    sessao: AsyncSession,
) -> None:
    for login in ("admin.um", "admin.dois"):
        await gravar_usuario(
            sessao, login=login, nome="Admin Fictício", perfil=Perfil.ADMIN, senha=SENHA_TESTE
        )

    async def desativar(quem: str, alvo: str) -> str:
        async with fabrica_sessoes()() as propria:
            ator = await buscar_usuario(propria, quem)
            assert ator is not None
            try:
                await contas.alterar(propria, ator, alvo, ativo=False)
            except contas.DeixouDeSerAdmin:
                return "recusado"
            return "desativou"

    resultados = await asyncio.gather(
        desativar("admin.um", "admin.dois"), desativar("admin.dois", "admin.um")
    )
    assert sorted(resultados) == ["desativou", "recusado"]
    ativos = await sessao.scalars(
        select(UsuarioModelo.login).where(UsuarioModelo.perfil == Perfil.ADMIN, UsuarioModelo.ativo)
    )
    assert len(list(ativos)) == 1
