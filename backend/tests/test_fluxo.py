"""O pedido sempre tem saída: erro reprocessa, a varredura reenfileira o que ficou sem job, e o
cidadão vê etapas, não a situação interna. Dados fictícios."""

from collections.abc import Awaitable, Callable
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from plataforma.aplicacao import solicitacoes
from plataforma.contratos.enums import EtapaPublica, Perfil, SituacaoSolicitacao, TipoAtor
from plataforma.nucleo.estados import ETAPA_PUBLICA, etapas_publicas
from plataforma.persistencia.modelos import SolicitacaoModelo
from plataforma.worker import PARADAS, PARADO_HA, VARRIDAS, iniciar_processamento, varrer_parados
from tests.conftest import FilaFalsa
from tests.test_revisao import NOVA

EntrarComo = Callable[[Perfil], Awaitable[dict[str, str]]]
S = SituacaoSolicitacao


def test_toda_situacao_tem_etapa_publica() -> None:
    assert set(ETAPA_PUBLICA) == set(S)


@pytest.mark.parametrize("interna", [S.REPROVADA, S.EM_CORRECAO, S.ERRO_PROCESSAMENTO, S.APROVADA])
def test_decisao_interna_aparece_como_analise(interna: S) -> None:
    assert ETAPA_PUBLICA[interna] is EtapaPublica.EM_ANALISE


def test_linha_do_tempo_junta_a_mesma_etapa() -> None:
    historico = [
        (S.RECEBIDA, 1),
        (S.EM_PROCESSAMENTO, 2),
        (S.AGUARDANDO_REVISAO, 3),
        (S.AGUARDANDO_COMPLEMENTACAO, 4),
        (S.EM_PROCESSAMENTO, 5),
        (S.AGUARDANDO_REVISAO, 6),
        (S.REPROVADA, 7),
        (S.AGUARDANDO_REVISAO, 8),
        (S.APROVADA, 9),
        (S.RESPONDIDA, 10),
    ]
    assert etapas_publicas(historico) == [
        (EtapaPublica.PROTOCOLADO, 1),
        (EtapaPublica.EM_ANALISE, 2),
        (EtapaPublica.AGUARDANDO_COMPLEMENTACAO, 4),
        (EtapaPublica.EM_ANALISE, 5),
        (EtapaPublica.RESPONDIDO, 10),
    ]


async def _em_erro(cliente: AsyncClient, sessao: AsyncSession) -> str:
    protocolo: str = (await cliente.post("/solicitacoes", data=NOVA)).json()["protocolo"]
    solicitacao = await solicitacoes.buscar(sessao, protocolo)
    assert solicitacao is not None
    await solicitacoes.transicionar(
        sessao, solicitacao, S.ERRO_PROCESSAMENTO, ator=TipoAtor.SISTEMA
    )
    return protocolo


async def test_erro_de_processamento_volta_a_fila_por_quem_tria(
    cliente: AsyncClient, sessao: AsyncSession, entrar_como: EntrarComo, fila: FilaFalsa
) -> None:
    protocolo = await _em_erro(cliente, sessao)
    atendente = await entrar_como(Perfil.ATENDENTE)
    r = await cliente.post(f"/solicitacoes/{protocolo}/reprocessamento", headers=atendente)
    assert r.status_code == 204, r.text
    # Outra rodada: o id do job da abertura não engole o reprocessamento.
    assert len(set(fila.rodadas)) == 2
    assert await iniciar_processamento({}, protocolo) == "em_processamento"

    sessao.expire_all()
    solicitacao = await solicitacoes.buscar(sessao, protocolo)
    assert solicitacao is not None
    ultima = solicitacao.historico[-1]
    assert (ultima.de, ultima.para, ultima.ator_id) == (
        S.ERRO_PROCESSAMENTO,
        S.EM_PROCESSAMENTO,
        "atendente",
    )

    de_novo = await cliente.post(f"/solicitacoes/{protocolo}/reprocessamento", headers=atendente)
    assert de_novo.status_code == 409


async def test_auditor_nao_reprocessa(
    cliente: AsyncClient, sessao: AsyncSession, entrar_como: EntrarComo
) -> None:
    protocolo = await _em_erro(cliente, sessao)
    auditor = await entrar_como(Perfil.AUDITOR)
    r = await cliente.post(f"/solicitacoes/{protocolo}/reprocessamento", headers=auditor)
    assert r.status_code == 403


class RedisFalso:
    """Como o arq: um id de job que já existe não cria outro."""

    def __init__(self) -> None:
        self.jobs: list[str] = []

    async def enqueue_job(self, funcao: str, *args: Any, _job_id: str) -> object | None:
        if _job_id in self.jobs:
            return None
        self.jobs.append(_job_id)
        return object()


async def _envelhecer(sessao: AsyncSession, protocolo: str) -> None:
    await sessao.execute(
        update(SolicitacaoModelo)
        .where(SolicitacaoModelo.protocolo == protocolo)
        .values(atualizada_em=datetime.now(UTC) - PARADO_HA - timedelta(seconds=1))
    )
    await sessao.commit()


async def test_varredura_reenfileira_com_o_id_da_rodada(
    cliente: AsyncClient, sessao: AsyncSession
) -> None:
    parada = (await cliente.post("/solicitacoes", data=NOVA)).json()["protocolo"]
    recente = (await cliente.post("/solicitacoes", data=NOVA)).json()["protocolo"]
    em_erro = await _em_erro(cliente, sessao)
    for protocolo in (parada, em_erro):
        await _envelhecer(sessao, protocolo)

    redis = RedisFalso()
    # O mesmo id com que a API enfileirou: o job que ainda estiver na fila não roda duas vezes.
    assert await varrer_parados({"redis": redis}) == 1
    assert redis.jobs == [f"processar:{parada}:1"]
    assert recente not in "".join(redis.jobs)

    # O worker mexer no pedido não muda a rodada: o job em andamento não ganha um gêmeo.
    await iniciar_processamento({}, parada)
    await _envelhecer(sessao, parada)
    assert await varrer_parados({"redis": redis}) == 1
    assert redis.jobs == [f"processar:{parada}:1"]


def test_parada_e_varrida_cobrem_toda_situacao_de_repouso() -> None:
    # A carga de demonstração espera o pedido em PARADAS; uma situação nova na tabela que não
    # entre em nenhum dos dois deixaria a carga ou a varredura sem saber o que fazer.
    assert PARADAS.isdisjoint(VARRIDAS)
    assert set(SituacaoSolicitacao) - {SituacaoSolicitacao.REPROVADA} == PARADAS | VARRIDAS
