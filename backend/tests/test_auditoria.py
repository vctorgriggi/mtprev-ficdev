import asyncio
from collections.abc import AsyncIterator, Awaitable, Callable
from datetime import UTC, datetime, timedelta

import pytest
from fastapi import FastAPI
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from plataforma.auditoria import consultas
from plataforma.auditoria.__main__ import linhas_do_dia
from plataforma.auditoria.idempotencia import ja_executado
from plataforma.auditoria.modelos import BaseAuditoria, StatusEvento
from plataforma.auditoria.registro import auditado, auditar, registrar_evento, resumo
from plataforma.auditoria.rotas import roteador
from plataforma.contratos.enums import Perfil, TipoAtor
from plataforma.persistencia.sessao import motor

PROTOCOLO = "MTP-2026-000001"
# CPF de mentira com dígito inválido (123.456.789-09 seria o válido) e e-mail de exemplo.
TEXTO_PESSOAL = "falhou para 123.456.789-00, contato fulano@exemplo.com"


@pytest.fixture(autouse=True)
async def tabela_auditoria(sessao: AsyncSession) -> AsyncIterator[None]:
    # TODO(parte A): com a migração, a tabela vem do Alembic e este fixture some.
    async with motor().begin() as conexao:
        await conexao.run_sync(BaseAuditoria.metadata.create_all)
    yield
    await sessao.rollback()  # solta o que a sessão do teste leu, senão o DROP espera
    async with motor().begin() as conexao:
        await conexao.run_sync(BaseAuditoria.metadata.drop_all)


async def _registrar(sessao: AsyncSession, **campos: object) -> int | None:
    agora = datetime.now(UTC)
    padrao: dict[str, object] = {
        "etapa": "agente.propor",
        "ator": TipoAtor.AGENTE,
        "status": StatusEvento.OK,
        "inicio": agora,
        "fim": agora + timedelta(milliseconds=250),
        "protocolo": PROTOCOLO,
    }
    return await registrar_evento(sessao, **(padrao | campos))  # type: ignore[arg-type]


async def test_erro_gravado_sai_mascarado(sessao: AsyncSession) -> None:
    await _registrar(sessao, status=StatusEvento.ERRO, erro=TEXTO_PESSOAL)

    [evento] = await consultas.trilha(sessao, protocolo=PROTOCOLO)
    assert evento.erro == "falhou para [CPF], contato [e-mail]"
    assert evento.duracao_ms == 250


async def test_passou_do_limite_fica_abortado_e_a_excecao_segue(sessao: AsyncSession) -> None:
    with pytest.raises(TimeoutError):
        async with auditar("agente.propor", protocolo=PROTOCOLO, timeout_s=0.05):
            await asyncio.sleep(1)

    [evento] = await consultas.trilha(sessao, protocolo=PROTOCOLO)
    assert evento.status is StatusEvento.ABORTADO
    assert evento.erro == "passou do limite de 0.05 s"


async def test_erro_da_etapa_fica_gravado_e_a_excecao_segue(sessao: AsyncSession) -> None:
    with pytest.raises(ValueError):
        async with auditar("agente.propor", protocolo=PROTOCOLO, tentativa=2):
            raise ValueError("resposta fora do contrato")

    [evento] = await consultas.trilha(sessao, protocolo=PROTOCOLO)
    assert (evento.status, evento.tentativa) == (StatusEvento.ERRO, 2)
    assert evento.erro == "ValueError: resposta fora do contrato"


async def test_execucao_grava_modelo_tokens_e_resumos_sem_o_conteudo(sessao: AsyncSession) -> None:
    async with auditar("agente.propor", ator=TipoAtor.AGENTE, protocolo=PROTOCOLO) as execucao:
        execucao.modelo = "modelo-de-teste"
        execucao.fontes = ["lc-560-2014#art-12"]
        execucao.tokens_entrada, execucao.tokens_saida = 1200, 300
        execucao.entrada = {"texto": TEXTO_PESSOAL, "servico": "aposentadoria"}
        execucao.saida = "minuta"

    [evento] = await consultas.trilha(sessao, protocolo=PROTOCOLO)
    assert evento.status is StatusEvento.OK
    assert (evento.modelo, evento.fontes) == ("modelo-de-teste", ["lc-560-2014#art-12"])
    assert evento.hash_entrada == resumo({"servico": "aposentadoria", "texto": TEXTO_PESSOAL})
    assert evento.hash_saida is not None and len(evento.hash_saida) == 64


async def test_chave_de_idempotencia_so_vale_para_o_sucesso(sessao: AsyncSession) -> None:
    chave = f"entrega:{PROTOCOLO}:1"
    assert not await ja_executado(sessao, chave)

    # A tentativa que falhou não ocupa a chave: a próxima ainda grava.
    await _registrar(sessao, status=StatusEvento.ERRO, chave_idempotencia=chave)
    assert not await ja_executado(sessao, chave)
    assert await _registrar(sessao, chave_idempotencia=chave) is not None
    assert await ja_executado(sessao, chave)

    # Reentrega do mesmo job: não duplica a linha.
    assert await _registrar(sessao, chave_idempotencia=chave) is None
    assert len(await consultas.trilha(sessao, protocolo=PROTOCOLO)) == 2


async def test_trilha_vem_na_ordem_e_o_decorador_pega_o_protocolo(sessao: AsyncSession) -> None:
    @auditado("worker.entregar")
    async def entregar(*, protocolo: str) -> str:
        return protocolo

    t0 = datetime.now(UTC) - timedelta(minutes=5)
    um_minuto = timedelta(minutes=1)
    await _registrar(sessao, etapa="agente.propor", inicio=t0 + um_minuto, fim=t0 + 2 * um_minuto)
    await _registrar(sessao, etapa="worker.processar", inicio=t0, fim=t0 + um_minuto)
    assert await entregar(protocolo=PROTOCOLO) == PROTOCOLO
    await _registrar(sessao, protocolo="MTP-2026-000002", inicio=t0, fim=t0)

    etapas = [e.etapa for e in await consultas.trilha(sessao, protocolo=PROTOCOLO)]
    assert etapas == ["worker.processar", "agente.propor", "worker.entregar"]


async def test_exportacao_do_dia_em_jsonl(sessao: AsyncSession) -> None:
    await _registrar(sessao, erro=TEXTO_PESSOAL, status=StatusEvento.ERRO)
    ontem = datetime.now(UTC) - timedelta(days=1)
    await _registrar(sessao, inicio=ontem, fim=ontem)

    linhas = await linhas_do_dia(datetime.now(UTC).date())
    assert len(linhas) == 1
    assert '"status":"erro"' in linhas[0]
    assert "123.456" not in linhas[0]


@pytest.fixture
def app_com_auditoria(app: FastAPI) -> FastAPI:
    # TODO(parte A): quando o app.py incluir o roteador, basta o fixture `app`.
    app.include_router(roteador)
    return app


@pytest.mark.usefixtures("app_com_auditoria")
async def test_rota_le_a_trilha_so_com_perfil_de_auditoria(
    sessao: AsyncSession,
    cliente: AsyncClient,
    entrar_como: Callable[[Perfil], Awaitable[dict[str, str]]],
) -> None:
    await _registrar(sessao)

    auditor = await entrar_como(Perfil.AUDITOR)
    r = await cliente.get("/auditoria", params={"protocolo": PROTOCOLO}, headers=auditor)
    assert r.status_code == 200
    assert [e["etapa"] for e in r.json()] == ["agente.propor"]

    assert (await cliente.get("/auditoria", headers=auditor)).status_code == 422
    assert (await cliente.get("/auditoria", params={"protocolo": PROTOCOLO})).status_code == 401
    atendente = await entrar_como(Perfil.ATENDENTE)
    r = await cliente.get("/auditoria", params={"protocolo": PROTOCOLO}, headers=atendente)
    assert r.status_code == 403
