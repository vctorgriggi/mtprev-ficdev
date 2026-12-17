"""Do pedido feito na plataforma ao quadro do dashboard (issue #94)."""

from collections.abc import Awaitable, Callable
from typing import Any

from httpx import AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from plataforma.camadas import bronze, pedidos, silver
from plataforma.camadas.conjuntos import CONJUNTOS
from plataforma.contratos.enums import Perfil
from plataforma.indicadores import consultas
from plataforma.indicadores.esquemas import Filtros, OrigemSolicitacao, Quadro
from plataforma.persistencia.modelos import LoteBronzeModelo, RegistroBronzeModelo
from plataforma.worker import copiar_pedidos, entregar_resposta
from tests.test_revisao import NOVA, _aguardando_revisao, _revisar, propor_revisao

EntrarComo = Callable[..., Awaitable[dict[str, str]]]
DA_PLATAFORMA = Filtros(origem=OrigemSolicitacao.PLATAFORMA)
HISTORICO = (
    '{"protocolo": "SOL-2026-000001", "servico": "MTP03", "canal": "portal", '
    '"recebida_em": "2026-07-01", "situacao": "recebida"}'
)


async def _quadro(sessao: AsyncSession, nome: str, filtros: Filtros = DA_PLATAFORMA) -> Quadro:
    return await consultas.calcular(sessao, nome, filtros)


async def _situacoes(sessao: AsyncSession, filtros: Filtros = DA_PLATAFORMA) -> dict[Any, Any]:
    quadro = await _quadro(sessao, "solicitacoes_por_situacao", filtros)
    return {linha["situacao"]: linha["solicitacoes"] for linha in quadro.linhas}


async def test_pedido_chega_ao_quadro_e_a_mudanca_nao_o_conta_duas_vezes(
    cliente: AsyncClient, sessao: AsyncSession, entrar_como: EntrarComo
) -> None:
    protocolo = (await cliente.post("/solicitacoes", data=NOVA)).json()["protocolo"]
    assert await copiar_pedidos({}) == 1
    assert await _situacoes(sessao) == {"recebida": 1}

    # Devolvido uma vez, aprovado e entregue: sempre um pedido só, na situação de agora.
    analista = await entrar_como(Perfil.ANALISTA_BENEFICIOS)
    await propor_revisao(sessao, protocolo)
    situacao = await _revisar(
        cliente, analista, protocolo, decisao="em_correcao", justificativa="x"
    )
    assert situacao == 204
    assert await copiar_pedidos({}) == 1
    assert await _situacoes(sessao) == {"em_correcao": 1}

    sessao.expire_all()  # a API mudou o pedido em outra sessão
    await propor_revisao(sessao, protocolo)
    assert await _revisar(cliente, analista, protocolo, versao=2, decisao="aprovada") == 204
    assert await entregar_resposta({}, protocolo) == "respondida"
    assert await copiar_pedidos({}) == 1
    assert await _situacoes(sessao) == {"respondida": 1}

    [resumo] = (await _quadro(sessao, "resumo_solicitacoes")).linhas
    assert (resumo["recebidas"], resumo["pendentes"]) == (1, 0)
    assert (resumo["aprovacoes"], resumo["reprovacoes"]) == (1, 1)
    # Aberto e respondido no mesmo dia.
    assert resumo["mediana_dias"] == 0


async def test_sem_mudanca_a_copia_nao_grava_nada(
    cliente: AsyncClient, sessao: AsyncSession
) -> None:
    await _aguardando_revisao(cliente, sessao)
    assert (await pedidos.copiar(sessao)).aceitos == 1
    assert await pedidos.copiar(sessao) == silver.Refino(aceitos=0, rejeitados=0)
    assert await sessao.scalar(select(func.count()).select_from(LoteBronzeModelo)) == 1


async def test_origem_separa_o_pedido_do_historico(
    cliente: AsyncClient, sessao: AsyncSession
) -> None:
    solicitacoes = CONJUNTOS["solicitacoes"]
    await bronze.carregar(sessao, solicitacoes, "h.jsonl", f"{HISTORICO}\n".encode())
    await silver.refinar(sessao, solicitacoes)
    await _aguardando_revisao(cliente, sessao)
    await pedidos.copiar(sessao)

    assert await _situacoes(sessao) == {"aguardando_revisao": 1}
    # Sem escolher a origem vale o histórico, e o quadro diz qual aplicou.
    quadro = await _quadro(sessao, "solicitacoes_por_situacao", Filtros())
    assert [linha["situacao"] for linha in quadro.linhas] == ["recebida"]
    assert quadro.filtros.origem is OrigemSolicitacao.HISTORICO
    assert quadro.versao_dados.startswith("solicitacoes: 1 lote(s)")

    da_plataforma = await _quadro(sessao, "tempo_de_processamento")
    assert da_plataforma.versao_dados.startswith("pedidos: 1 lote(s)")
    usados = consultas.conjuntos_usados(["solicitacoes_mensais"], DA_PLATAFORMA)
    assert usados == ("pedidos",)


async def test_nada_do_que_a_pessoa_escreveu_vai_para_as_camadas(
    cliente: AsyncClient, sessao: AsyncSession
) -> None:
    corpo = {"servico": "MTP03", "texto": "Meu nome é Fulana Fictícia, CPF 111.111.111-11."}
    assert (await cliente.post("/solicitacoes", data=corpo)).status_code == 201
    await pedidos.copiar(sessao)

    [conteudo] = (await sessao.scalars(select(RegistroBronzeModelo.conteudo))).all()
    assert "Fulana" not in conteudo and "111" not in conteudo
    assert set(CONJUNTOS["pedidos"].contrato.model_fields) == {
        "identificador", "protocolo", "versao", "servico", "canal", "recebida_em", "situacao",
        "concluida_em", "complementacoes", "reprovacoes",
    }  # fmt: skip
