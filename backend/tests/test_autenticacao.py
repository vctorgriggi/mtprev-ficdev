import asyncio
from datetime import UTC, datetime, timedelta

import pytest
from httpx import AsyncClient
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from plataforma.aplicacao import limites
from plataforma.aplicacao.autenticacao import (
    entrar,
    gerar_hash_senha,
    gravar_usuario,
    senha_confere,
)
from plataforma.contratos.enums import Perfil
from plataforma.persistencia.modelos import SessaoModelo, UsuarioModelo
from plataforma.persistencia.sessao import fabrica_sessoes
from plataforma.usuarios_demo import semear
from tests.conftest import SENHA_TESTE


async def test_hash_confere_so_com_a_senha_certa() -> None:
    armazenado = await gerar_hash_senha("correta-123")
    assert await senha_confere("correta-123", armazenado)
    assert not await senha_confere("errada-123", armazenado)
    assert armazenado != await gerar_hash_senha("correta-123")
    assert "correta" not in armazenado


@pytest.mark.parametrize("armazenado", ["", "md5$abc", "scrypt$x$8$1$00$00", "texto-qualquer"])
async def test_hash_malformado_nunca_confere(armazenado: str) -> None:
    assert not await senha_confere("qualquer", armazenado)


async def test_conferir_senha_nao_para_o_resto_da_api() -> None:
    armazenado = await gerar_hash_senha("correta-123")
    voltas = 0

    async def outra_requisicao() -> None:
        nonlocal voltas
        while True:
            voltas += 1
            await asyncio.sleep(0)

    vizinha = asyncio.create_task(outra_requisicao())
    await senha_confere("correta-123", armazenado)
    vizinha.cancel()
    assert voltas > 1


async def _criar(sessao: AsyncSession, perfil: Perfil = Perfil.ATENDENTE) -> None:
    await gravar_usuario(
        sessao, login="Maria.Teste", nome="Maria", perfil=perfil, senha=SENHA_TESTE
    )


async def _entrar(cliente: AsyncClient, login: str, senha: str = SENHA_TESTE) -> dict[str, str]:
    r = await cliente.post("/autenticacao/entrar", json={"login": login, "senha": senha})
    assert r.status_code == 200, r.text
    return {"authorization": f"Bearer {r.json()['token']}"}


async def test_entrar_devolve_token_e_usuario(cliente: AsyncClient, sessao: AsyncSession) -> None:
    await _criar(sessao)
    r = await cliente.post(
        "/autenticacao/entrar", json={"login": " MARIA.teste ", "senha": SENHA_TESTE}
    )
    assert r.status_code == 200
    corpo = r.json()
    assert corpo["usuario"] == {
        "login": "maria.teste",
        "nome": "Maria",
        "perfil": "atendente",
        "troca_senha_pendente": False,
        "demonstracao": False,
    }
    assert len(corpo["token"]) >= 40
    eu = await cliente.get(
        "/autenticacao/eu", headers={"authorization": f"Bearer {corpo['token']}"}
    )
    assert eu.json()["perfil"] == "atendente"


async def test_senha_errada_e_login_inexistente_respondem_igual(
    cliente: AsyncClient, sessao: AsyncSession
) -> None:
    await _criar(sessao)
    errada = await cliente.post(
        "/autenticacao/entrar", json={"login": "maria.teste", "senha": "outra-senha"}
    )
    ninguem = await cliente.post(
        "/autenticacao/entrar", json={"login": "ninguem", "senha": SENHA_TESTE}
    )
    assert errada.status_code == ninguem.status_code == 401
    assert errada.json() == ninguem.json()


async def test_cinco_senhas_erradas_travam_o_login(
    cliente: AsyncClient, sessao: AsyncSession
) -> None:
    await _criar(sessao)
    for _ in range(5):
        r = await cliente.post(
            "/autenticacao/entrar", json={"login": "maria.teste", "senha": "outra-senha"}
        )
        assert r.status_code == 401
    # Travado: nem a senha certa entra até a janela acabar, e login inexistente trava igual.
    certa = await cliente.post(
        "/autenticacao/entrar", json={"login": "MARIA.TESTE", "senha": SENHA_TESTE}
    )
    assert certa.status_code == 429
    for _ in range(5):
        await cliente.post("/autenticacao/entrar", json={"login": "ninguem", "senha": "x"})
    ninguem = await cliente.post("/autenticacao/entrar", json={"login": "ninguem", "senha": "x"})
    assert ninguem.status_code == 429


async def test_rajada_em_paralelo_nao_passa_da_trava(sessao: AsyncSession) -> None:
    await _criar(sessao)

    async def tentar() -> str:
        async with fabrica_sessoes()() as propria:
            try:
                await entrar(propria, "maria.teste", "outra-senha")
            except limites.MuitasTentativas:
                return "travada"
            return "conferida"

    resultados = await asyncio.gather(*(tentar() for _ in range(12)))
    assert resultados.count("conferida") <= limites.MAXIMO


async def test_entrar_zera_as_falhas(cliente: AsyncClient, sessao: AsyncSession) -> None:
    await _criar(sessao)
    for _ in range(4):
        await cliente.post(
            "/autenticacao/entrar", json={"login": "maria.teste", "senha": "outra-senha"}
        )
    await _entrar(cliente, "maria.teste")
    for _ in range(4):
        await cliente.post(
            "/autenticacao/entrar", json={"login": "maria.teste", "senha": "outra-senha"}
        )
    await _entrar(cliente, "maria.teste")


async def test_sem_token_ou_token_falso_e_401(cliente: AsyncClient) -> None:
    assert (await cliente.get("/autenticacao/eu")).status_code == 401
    falso = {"authorization": "Bearer nao-existe"}
    assert (await cliente.get("/autenticacao/eu", headers=falso)).status_code == 401


async def test_sair_encerra_a_sessao(cliente: AsyncClient, sessao: AsyncSession) -> None:
    await _criar(sessao)
    cabecalho = await _entrar(cliente, "maria.teste")
    assert (await cliente.post("/autenticacao/sair", headers=cabecalho)).status_code == 204
    assert (await cliente.get("/autenticacao/eu", headers=cabecalho)).status_code == 401


async def test_sessao_expirada_e_401(cliente: AsyncClient, sessao: AsyncSession) -> None:
    await _criar(sessao)
    cabecalho = await _entrar(cliente, "maria.teste")
    ontem = datetime.now(UTC) - timedelta(days=1)
    await sessao.execute(update(SessaoModelo).values(expira_em=ontem))
    await sessao.commit()
    assert (await cliente.get("/autenticacao/eu", headers=cabecalho)).status_code == 401


async def test_usuario_desativado_perde_o_acesso(
    cliente: AsyncClient, sessao: AsyncSession
) -> None:
    await _criar(sessao)
    cabecalho = await _entrar(cliente, "maria.teste")
    await sessao.execute(update(UsuarioModelo).values(ativo=False))
    await sessao.commit()
    assert (await cliente.get("/autenticacao/eu", headers=cabecalho)).status_code == 401
    r = await cliente.post(
        "/autenticacao/entrar", json={"login": "maria.teste", "senha": SENHA_TESTE}
    )
    assert r.status_code == 401


async def test_demo_cria_um_usuario_por_perfil(cliente: AsyncClient) -> None:
    logins = await semear("senha-demo-de-teste")
    assert sorted(logins) == sorted(p.value for p in Perfil)
    for perfil in Perfil:
        cabecalho = await _entrar(cliente, perfil.value, "senha-demo-de-teste")
        assert (await cliente.get("/autenticacao/eu", headers=cabecalho)).json()["perfil"] == perfil


async def _trocar(cliente: AsyncClient, cabecalho: dict[str, str], perfil: str) -> int:
    r = await cliente.post("/autenticacao/demonstracao", json={"perfil": perfil}, headers=cabecalho)
    return r.status_code


async def test_conta_de_demonstracao_troca_de_perfil(cliente: AsyncClient) -> None:
    await semear("senha-demo-de-teste")
    cabecalho = await _entrar(cliente, "atendente", "senha-demo-de-teste")
    assert (await cliente.get("/autenticacao/eu", headers=cabecalho)).json()["demonstracao"]
    r = await cliente.post(
        "/autenticacao/demonstracao", json={"perfil": "analista_beneficios"}, headers=cabecalho
    )
    assert r.status_code == 200, r.text
    assert r.json()["usuario"]["login"] == "analista_beneficios"
    novo = {"authorization": f"Bearer {r.json()['token']}"}
    eu = (await cliente.get("/autenticacao/eu", headers=novo)).json()
    assert eu["perfil"] == "analista_beneficios"
    # A sessão anterior acaba: cada ação fica registrada com um perfil só.
    assert (await cliente.get("/autenticacao/eu", headers=cabecalho)).status_code == 401


async def test_conta_comum_nao_troca_de_perfil(cliente: AsyncClient, sessao: AsyncSession) -> None:
    await semear("senha-demo-de-teste")
    await _criar(sessao, Perfil.ADMIN)
    cabecalho = await _entrar(cliente, "maria.teste")
    assert await _trocar(cliente, cabecalho, "analista_beneficios") == 403
    assert (await cliente.get("/autenticacao/eu", headers=cabecalho)).json()["perfil"] == "admin"


async def test_troca_so_para_conta_de_demonstracao_ativa(
    cliente: AsyncClient, sessao: AsyncSession
) -> None:
    await semear("senha-demo-de-teste")
    await _criar(sessao, Perfil.GESTOR)
    await sessao.execute(
        update(UsuarioModelo).where(UsuarioModelo.login == "gestor").values(ativo=False)
    )
    await sessao.commit()
    cabecalho = await _entrar(cliente, "atendente", "senha-demo-de-teste")
    # A conta comum com o perfil gestor não serve de destino.
    assert await _trocar(cliente, cabecalho, "gestor") == 404
    assert (await cliente.get("/autenticacao/eu", headers=cabecalho)).status_code == 200
