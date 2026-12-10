"""Indicadores (RF07) contra o Postgres de teste: os dados entram pela bronze, passam pela silver e
os quadros leem só a gold. As contas esperadas estão feitas à mão ao lado de cada linha."""

from collections.abc import Awaitable, Callable
from datetime import date

import pytest
from fastapi import FastAPI
from httpx import AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from plataforma.camadas import bronze, silver
from plataforma.camadas.conjuntos import CONJUNTOS
from plataforma.contratos.enums import Perfil
from plataforma.indicadores import consultas
from plataforma.indicadores.esquemas import Filtros, SituacaoAtendimento
from plataforma.indicadores.quadros import QUADROS
from plataforma.indicadores.rotas import roteador

ATENDIMENTOS = CONJUNTOS["atendimentos"]

LINHAS = [
    # julho: 3 de ctc
    '{"identificador": "ATD-2026-000001", "data": "2026-07-01", "canal": "presencial", '
    '"assunto": "ctc", "resolvido": true, "avaliacao": "otimo"}',
    '{"identificador": "ATD-2026-000002", "data": "2026-07-10", "canal": "presencial", '
    '"assunto": "ctc", "resolvido": false, "avaliacao": "regular"}',
    '{"identificador": "ATD-2026-000003", "data": "2026-07-20", "canal": "digital", '
    '"meio_digital": "chat_whatsapp", "assunto": "ctc", "resolvido": true}',
    # agosto: 2 de holerite, um sem desfecho informado
    '{"identificador": "ATD-2026-000004", "data": "2026-08-02", "canal": "telefone", '
    '"assunto": "holerite", "avaliacao": "bom"}',
    '{"identificador": "ATD-2026-000005", "data": "2026-08-03", "canal": "digital", '
    '"meio_digital": "email", "assunto": "holerite", "resolvido": true, "avaliacao": "ruim"}',
    # recusados: duplicado, campo ausente, inválido
    '{"identificador": "ATD-2026-000001", "data": "2026-08-09", "canal": "telefone", '
    '"assunto": "ctc"}',
    '{"identificador": "ATD-2026-000006", "canal": "telefone", "assunto": "ctc"}',
    '{"identificador": "ATD-2026-000007", "data": "2026-08-07", "canal": "fax", "assunto": "ctc"}',
]


@pytest.fixture
async def carregados(sessao: AsyncSession) -> bronze.Carga:
    carga = await bronze.carregar(sessao, ATENDIMENTOS, "a.jsonl", "\n".join(LINHAS).encode())
    assert await silver.refinar(sessao, ATENDIMENTOS) == silver.Refino(aceitos=5, rejeitados=3)
    return carga


async def _linhas(
    sessao: AsyncSession, nome: str, **filtros: object
) -> list[dict[str, str | int | float | None]]:
    return (await consultas.calcular(sessao, nome, Filtros.model_validate(filtros))).linhas


@pytest.mark.usefixtures("carregados")
async def test_por_assunto_divide_pela_soma_e_tira_o_sem_desfecho_do_denominador(
    sessao: AsyncSession,
) -> None:
    assert await _linhas(sessao, "atendimentos_por_assunto") == [
        # 3 de 5; desfecho informado nos 3, resolvidos 2 → 2/3
        {"assunto": "ctc", "atendimentos": 3, "participacao": 0.6,
         "com_resolucao_informada": 3, "resolvidos": 2, "taxa_resolucao": 0.6667},
        # 2 de 5; um sem desfecho, então a taxa é 1/1
        {"assunto": "holerite", "atendimentos": 2, "participacao": 0.4,
         "com_resolucao_informada": 1, "resolvidos": 1, "taxa_resolucao": 1.0},
    ]  # fmt: skip


@pytest.mark.usefixtures("carregados")
async def test_por_canal_bate_com_a_view_mensal_que_ja_existia(sessao: AsyncSession) -> None:
    mensal = await sessao.execute(
        text(
            "SELECT to_char(mes, 'YYYY-MM-DD') AS mes, canal, atendimentos, "
            "com_resolucao_informada, resolvidos, taxa_resolucao::float AS taxa_resolucao, "
            "avaliados, satisfeitos, taxa_satisfacao::float AS taxa_satisfacao "
            "FROM gold.atendimentos_mensais ORDER BY 1, 2"
        )
    )
    esperado = [dict(linha) for linha in mensal.mappings()]
    assert len(esperado) == 4
    assert await _linhas(sessao, "atendimentos_por_canal") == esperado


@pytest.mark.usefixtures("carregados")
async def test_satisfacao_e_canal_digital_mes_a_mes(sessao: AsyncSession) -> None:
    assert await _linhas(sessao, "satisfacao_mensal") == [
        # julho: ótimo e regular avaliados, o terceiro não avaliou → 1/2
        {"mes": "2026-07-01", "atendimentos": 3, "sem_avaliacao": 1, "avaliados": 2,
         "satisfeitos": 1, "taxa_satisfacao": 0.5},
        # agosto: bom e ruim → 1/2
        {"mes": "2026-08-01", "atendimentos": 2, "sem_avaliacao": 0, "avaliados": 2,
         "satisfeitos": 1, "taxa_satisfacao": 0.5},
    ]  # fmt: skip
    assert await _linhas(sessao, "canal_digital") == [
        {"mes": "2026-07-01", "atendimentos": 3, "digitais": 1, "whatsapp": 1, "email": 0,
         "participacao_digital": 0.3333},
        {"mes": "2026-08-01", "atendimentos": 2, "digitais": 1, "whatsapp": 0, "email": 1,
         "participacao_digital": 0.5},
    ]  # fmt: skip


@pytest.mark.usefixtures("carregados")
async def test_qualidade_separa_duplicado_ausente_e_invalido(sessao: AsyncSession) -> None:
    linhas = await _linhas(sessao, "qualidade_dos_dados")
    assert [(m["medida"], m["quantidade"], m["denominador"]) for m in linhas] == [
        ("recebidos", 8, 8),
        ("aceitos", 5, 8),
        ("recusados_duplicados", 1, 8),
        ("recusados_campo_ausente", 1, 8),
        ("recusados_invalidos", 1, 8),
        ("aguardando_refino", 0, 8),
        ("sem_resolucao_informada", 1, 5),
        ("sem_avaliacao", 1, 5),
    ]
    # Recusado não tem data confiável: o filtro de período não muda nada aqui.
    assert await _linhas(sessao, "qualidade_dos_dados", de=date(2030, 1, 1)) == linhas


@pytest.mark.usefixtures("carregados")
async def test_filtros_de_periodo_categoria_e_situacao(sessao: AsyncSession) -> None:
    # Mês inteiro: 15/08 ainda conta o agosto todo.
    agosto = await _linhas(sessao, "atendimentos_por_assunto", de=date(2026, 8, 15))
    assert [(a["assunto"], a["atendimentos"]) for a in agosto] == [("holerite", 2)]

    so_ctc = await _linhas(sessao, "atendimentos_por_canal", categoria="ctc")
    assert [(c["canal"], c["atendimentos"]) for c in so_ctc] == [("digital", 1), ("presencial", 2)]

    # Só os sem desfecho: a taxa de resolução fica nula, não zero.
    sem_desfecho = await _linhas(
        sessao, "atendimentos_por_assunto", situacao=SituacaoAtendimento.NAO_INFORMADO
    )
    assert sem_desfecho == [
        {"assunto": "holerite", "atendimentos": 1, "participacao": 1.0,
         "com_resolucao_informada": 0, "resolvidos": 0, "taxa_resolucao": None},
    ]  # fmt: skip

    assert await _linhas(sessao, "satisfacao_mensal", ate=date(2026, 6, 30)) == []


async def test_versao_dos_dados_aponta_o_lote(
    sessao: AsyncSession, carregados: bronze.Carga
) -> None:
    quadro = await consultas.calcular(sessao, "canal_digital")
    sha = await sessao.scalar(
        text("SELECT sha256 FROM bronze.lotes WHERE id = :id"), {"id": carregados.lote_id}
    )
    assert quadro.versao_dados == f"atendimentos: 1 lote(s), último {sha[:12]}"


async def test_sem_dados_os_quadros_vem_vazios(sessao: AsyncSession) -> None:
    for nome in QUADROS:
        quadro = await consultas.calcular(sessao, nome)
        assert quadro.linhas == [], nome
        assert quadro.versao_dados == "atendimentos: sem dados carregados"


def test_filtros_recusam_periodo_invertido_e_categoria_fora_do_formato() -> None:
    with pytest.raises(ValueError, match="de deve vir antes de ate"):
        Filtros(de=date(2026, 8, 1), ate=date(2026, 7, 1))
    with pytest.raises(ValueError):
        Filtros(categoria="CTC; DROP TABLE")


def test_todo_quadro_explica_denominador_e_tratamento() -> None:
    assert len(QUADROS) == 5
    for q in QUADROS.values():
        assert q.denominador and q.tratamento, q.nome
        assert len({c[0] for c in q.colunas}) == len(q.colunas), q.nome


@pytest.fixture
def app_com_indicadores(app: FastAPI) -> FastAPI:
    # TODO(parte A): quando o app.py incluir o roteador, basta o fixture `app`.
    app.include_router(roteador)
    return app


@pytest.mark.usefixtures("app_com_indicadores", "carregados")
async def test_rota_do_quadro_por_perfil_e_filtros(
    cliente: AsyncClient, entrar_como: Callable[[Perfil], Awaitable[dict[str, str]]]
) -> None:
    gestor = await entrar_como(Perfil.GESTOR)
    r = await cliente.get("/indicadores", headers=gestor)
    assert r.status_code == 200
    assert {q["nome"] for q in r.json()} == set(QUADROS)

    r = await cliente.get(
        "/indicadores/atendimentos_por_assunto", params={"categoria": "ctc"}, headers=gestor
    )
    assert r.status_code == 200
    corpo = r.json()
    assert corpo["filtros"]["categoria"] == "ctc"
    assert [linha["assunto"] for linha in corpo["linhas"]] == ["ctc"]
    assert corpo["colunas"][0] == {"nome": "assunto", "titulo": "Assunto", "tipo": "texto"}

    invertido = {"de": "2026-08-01", "ate": "2026-07-01"}
    r = await cliente.get("/indicadores/canal_digital", params=invertido, headers=gestor)
    assert r.status_code == 422
    assert (await cliente.get("/indicadores/nao_existe", headers=gestor)).status_code == 404

    analista = await entrar_como(Perfil.ANALISTA_GESTAO)
    assert (await cliente.get("/indicadores", headers=analista)).status_code == 200
    for perfil in (Perfil.ATENDENTE, Perfil.AUDITOR):
        cabecalho = await entrar_como(perfil)
        assert (await cliente.get("/indicadores", headers=cabecalho)).status_code == 403
    assert (await cliente.get("/indicadores")).status_code == 401
