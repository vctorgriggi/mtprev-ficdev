"""Indicadores (RF07) contra o Postgres de teste: os dados entram pela bronze, passam pela silver e
os quadros leem só a gold. As contas esperadas estão feitas à mão ao lado de cada linha."""

import json
from collections.abc import Awaitable, Callable
from datetime import date

import pytest
from httpx import AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from plataforma.aplicacao.catalogo import carregar_catalogo
from plataforma.camadas import bronze, silver
from plataforma.camadas.conjuntos import CONJUNTOS
from plataforma.contratos.enums import CodigoServico, Perfil, SituacaoSolicitacao
from plataforma.indicadores import consultas
from plataforma.indicadores.esquemas import Filtros, SituacaoAtendimento
from plataforma.indicadores.prazos import prazos_em_dias
from plataforma.indicadores.quadros import QUADROS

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
        assert quadro.versao_dados == f"{QUADROS[nome].conjunto}: sem dados carregados"


def test_filtros_recusam_periodo_invertido_e_categoria_fora_do_formato() -> None:
    with pytest.raises(ValueError, match="de deve vir antes de ate"):
        Filtros(de=date(2026, 8, 1), ate=date(2026, 7, 1))
    with pytest.raises(ValueError):
        Filtros(categoria="CTC; DROP TABLE")


def test_todo_quadro_explica_denominador_e_tratamento() -> None:
    # RF07 pede 5 tabelas e 5 gráficos: 9 quadros de detalhe (8 sintéticos e o do dado público
    # real), cada um com tabela e gráfico no dashboard, mais os 2 de destaque do topo.
    formas = [q.forma for q in QUADROS.values()]
    assert (formas.count("detalhe"), formas.count("destaque")) == (9, 2)
    for q in QUADROS.values():
        assert q.denominador and q.tratamento, q.nome
        assert len({c[0] for c in q.colunas}) == len(q.colunas), q.nome


@pytest.mark.usefixtures("carregados")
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


SOLICITACOES = CONJUNTOS["solicitacoes"]


def _sol(numero: int, servico: str, recebida: str, situacao: str, **extra: object) -> str:
    return json.dumps(
        {
            "protocolo": f"SOL-2026-{numero:06d}",
            "servico": servico,
            "canal": "portal",
            "recebida_em": recebida,
            "situacao": situacao,
            **extra,
        }
    )


LINHAS_SOLICITACOES = [
    # julho: três de aposentadoria; uma em 40 dias com uma reprovação, outra em 140 (fora dos 120)
    _sol(1, "MTP01", "2026-07-01", "respondida", concluida_em="2026-08-10", reprovacoes=1),
    _sol(2, "MTP01", "2026-07-05", "respondida", concluida_em="2026-11-22"),
    _sol(3, "MTP01", "2026-07-20", "aguardando_revisao"),
    # agosto: CTC (prazo que muda com quem pede) e pensão (30 dias corridos)
    _sol(4, "MTP05", "2026-08-01", "respondida", concluida_em="2026-08-21", complementacoes=1),
    _sol(5, "MTP03", "2026-08-02", "respondida", concluida_em="2026-08-12"),
    _sol(6, "MTP03", "2026-08-03", "em_correcao", reprovacoes=1),
    # recusados: protocolo repetido e data de resposta em quem não foi respondido
    _sol(1, "MTP01", "2026-08-09", "recebida"),
    _sol(7, "MTP08", "2026-08-09", "aguardando_revisao", concluida_em="2026-08-20"),
]


@pytest.fixture
async def solicitacoes_carregadas(sessao: AsyncSession) -> None:
    conteudo = "\n".join(LINHAS_SOLICITACOES).encode()
    await bronze.carregar(sessao, SOLICITACOES, "s.jsonl", conteudo)
    assert await silver.refinar(sessao, SOLICITACOES) == silver.Refino(aceitos=6, rejeitados=2)


def test_prazo_da_carta_so_vale_em_dias_corridos_unicos() -> None:
    assert prazos_em_dias(carregar_catalogo().servicos) == {"MTP01": 120, "MTP03": 30}


@pytest.mark.usefixtures("solicitacoes_carregadas")
async def test_solicitacoes_por_situacao_divide_pelo_servico(sessao: AsyncSession) -> None:
    linhas = await _linhas(sessao, "solicitacoes_por_situacao")
    mtp01 = [linha for linha in linhas if linha["servico"] == "MTP01"]
    assert mtp01 == [
        {
            "servico": "MTP01",
            "servico_nome": "Aposentadoria",
            "situacao": "respondida",
            "solicitacoes": 2,
            "participacao_no_servico": 0.6667,
        },
        {
            "servico": "MTP01",
            "servico_nome": "Aposentadoria",
            "situacao": "aguardando_revisao",
            "solicitacoes": 1,
            "participacao_no_servico": 0.3333,
        },
    ]
    filtrado = await consultas.calcular(
        sessao,
        "solicitacoes_por_situacao",
        Filtros(
            categoria="ctc",
            servico=CodigoServico.MTP01,
            situacao_solicitacao=SituacaoSolicitacao.RESPONDIDA,
        ),
    )
    assert [(lin["servico"], lin["solicitacoes"]) for lin in filtrado.linhas] == [("MTP01", 2)]
    # O assunto do atendimento não recorta solicitação, e o quadro não diz que recortou.
    assert filtrado.filtros.categoria is None and filtrado.filtros.servico is CodigoServico.MTP01
    assert filtrado.versao_dados.startswith("solicitacoes: 1 lote(s)")


@pytest.mark.usefixtures("solicitacoes_carregadas")
async def test_solicitacoes_mensais_contam_decisoes_do_revisor(sessao: AsyncSession) -> None:
    linhas = await _linhas(sessao, "solicitacoes_mensais")
    comum = {
        "recebidas": 3,
        "respondidas": 2,
        "pendentes": 1,
        "aguardando_complementacao": 0,
        "aprovacoes": 2,
        "reprovacoes": 1,
        "taxa_reprovacao": 0.3333,
    }
    assert linhas == [{"mes": "2026-07-01", **comum}, {"mes": "2026-08-01", **comum}]


@pytest.mark.usefixtures("solicitacoes_carregadas")
async def test_tempo_usa_mediana_e_so_o_prazo_que_a_carta_da_em_dias_corridos(
    sessao: AsyncSession,
) -> None:
    por_servico = {
        linha["servico"]: linha for linha in await _linhas(sessao, "tempo_de_processamento")
    }
    assert por_servico["MTP01"] == {
        "servico": "MTP01",
        "servico_nome": "Aposentadoria",
        "respondidas": 2,
        "em_aberto": 1,
        "mediana_dias": 90,
        "p90_dias": 130,
        "prazo_dias": 120,
        "no_prazo": 1,
        "taxa_no_prazo": 0.5,
    }
    assert (por_servico["MTP03"]["no_prazo"], por_servico["MTP03"]["taxa_no_prazo"]) == (1, 1.0)
    # CTC tem prazo, mas ele muda conforme quem pede: fica vazio, não zero.
    mtp05 = por_servico["MTP05"]
    assert (mtp05["mediana_dias"], mtp05["prazo_dias"], mtp05["no_prazo"]) == (20, None, None)
    assert mtp05["taxa_no_prazo"] is None


@pytest.mark.usefixtures("solicitacoes_carregadas", "carregados")
async def test_destaques_repetem_as_contas_dos_detalhes_no_recorte_inteiro(
    sessao: AsyncSession,
) -> None:
    [solicitacoes] = await _linhas(sessao, "resumo_solicitacoes")
    assert solicitacoes == {
        "recebidas": 6,
        "pendentes": 2,
        "aguardando_complementacao": 0,
        "aprovacoes": 4,
        "reprovacoes": 2,
        "taxa_reprovacao": 0.3333,
        "mediana_dias": 30,
        # MTP01 (40 e 140 dias, prazo 120) e MTP03 (10 dias, prazo 30); a CTC fica fora.
        "respondidas_com_prazo": 3,
        "no_prazo": 2,
        "taxa_no_prazo": 0.6667,
    }
    [atendimentos] = await _linhas(sessao, "resumo_atendimentos")
    assert atendimentos == {
        "atendimentos": 5,
        "taxa_resolucao": 0.75,
        "taxa_satisfacao": 0.5,
        "participacao_digital": 0.4,
    }
