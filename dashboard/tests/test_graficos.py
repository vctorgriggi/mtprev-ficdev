import graficos
from api import Quadro
from apresentacao import SITUACOES_SOLICITACAO
from graficos import especificacao


def _quadro(nome: str, colunas: list[str], linhas: list[dict[str, object]]) -> Quadro:
    return {
        "nome": nome,
        "titulo": "",
        "descricao": "",
        "usa_filtros": True,
        "conjunto": "atendimentos",
        "forma": "detalhe",
        "colunas": [{"nome": c, "titulo": c, "tipo": "texto"} for c in colunas],
        "linhas": linhas,  # type: ignore[typeddict-item]  # linhas de teste, valores simples
        "denominador": "",
        "tratamento": "",
        "versao_dados": "",
        "calculado_em": "",
    }


def test_canal_tem_cor_fixa_mesmo_quando_o_filtro_deixa_um_so() -> None:
    q = _quadro(
        "atendimentos_por_canal",
        ["mes", "canal", "atendimentos"],
        [{"mes": "2026-07-01", "canal": "telefone", "atendimentos": 3}],
    )
    grafico = especificacao(q)
    assert grafico is not None
    escala = grafico["encoding"]["color"]["scale"]
    assert escala["domain"] == ["Presencial", "Telefone", "Digital"]
    assert grafico["data"]["values"][0]["canal_rotulo"] == "Telefone"


def test_qualidade_desenha_so_as_recusas_pelo_motivo() -> None:
    q = _quadro(
        "qualidade_dos_dados",
        ["medida", "quantidade", "proporcao"],
        [
            {"medida": "recebidos", "quantidade": 10, "proporcao": 1.0},
            {"medida": "recusados_duplicados", "quantidade": 2, "proporcao": 0.2},
        ],
    )
    grafico = especificacao(q)
    assert grafico is not None
    assert [v["motivo"] for v in grafico["data"]["values"]] == ["Duplicados"]


def test_sem_linhas_ou_sem_as_colunas_esperadas_fica_so_a_tabela() -> None:
    assert (
        especificacao(_quadro("satisfacao_mensal", ["mes", "taxa_satisfacao", "avaliados"], []))
        is None
    )
    assert especificacao(_quadro("satisfacao_mensal", ["mes"], [{"mes": "2026-07-01"}])) is None
    assert especificacao(_quadro("quadro_novo", ["x"], [{"x": 1}])) is None


def test_situacao_da_solicitacao_tem_grupo_e_cor_fixos() -> None:
    quadro = _quadro(
        "solicitacoes_por_situacao",
        ["servico", "servico_nome", "situacao", "solicitacoes", "participacao_no_servico"],
        [
            {
                "servico": "MTP01",
                "servico_nome": "Aposentadoria",
                "situacao": "aguardando_revisao",
                "solicitacoes": 3,
                "participacao_no_servico": 0.5,
            },
            {
                "servico": "MTP01",
                "servico_nome": "Aposentadoria",
                "situacao": "respondida",
                "solicitacoes": 3,
                "participacao_no_servico": 0.5,
            },
        ],
    )
    grafico = especificacao(quadro)
    assert grafico is not None
    # O gráfico é das pendentes; a respondida fica só na tabela.
    [linha] = grafico["data"]["values"]
    assert (linha["servico_rotulo"], linha["grupo"]) == ("MTP01 · Aposentadoria", "Em análise")
    assert linha["situacao_rotulo"] == "Aguardando revisão"
    # Com um grupo só na tela, a escala continua a dos cinco: a cor de cada grupo não muda.
    assert grafico["encoding"]["color"]["scale"] == graficos._GRUPOS


def test_toda_situacao_da_api_tem_grupo_no_grafico() -> None:
    # Situação nova na API sem grupo aqui sumiria do gráfico das pendentes.
    assert set(graficos._GRUPO_DA_SITUACAO) == set(SITUACOES_SOLICITACAO)
    assert set(graficos._GRUPO_DA_SITUACAO.values()) == set(graficos._GRUPOS["domain"])


def test_tempo_so_desenha_o_traco_do_prazo_onde_a_carta_tem_prazo() -> None:
    quadro = _quadro(
        "tempo_de_processamento",
        ["servico", "servico_nome", "mediana_dias", "prazo_dias"],
        [
            {"servico": "MTP01", "servico_nome": "A", "mediana_dias": 80, "prazo_dias": 120},
            {"servico": "MTP05", "servico_nome": "B", "mediana_dias": 21, "prazo_dias": None},
        ],
    )
    grafico = especificacao(quadro)
    assert grafico is not None
    barra, traco = grafico["layer"]
    assert barra["encoding"]["x"]["field"] == "mediana_dias"
    assert traco["transform"] == [{"filter": "datum.prazo_dias != null"}]


def test_numero_do_grafico_sai_em_portugues() -> None:
    quadro = _quadro(
        "satisfacao_mensal",
        ["mes", "taxa_satisfacao", "avaliados"],
        [{"mes": "2026-07-01", "taxa_satisfacao": 0.9, "avaliados": 3}],
    )
    grafico = especificacao(quadro)
    assert grafico is not None
    assert grafico["config"]["locale"]["number"]["decimal"] == ","


def test_segurados_do_rpps_empilham_os_tres_grupos_por_exercicio() -> None:
    q = _quadro(
        "rpps_segurados",
        ["exercicio", "massa", "ativos", "aposentados", "pensionistas"],
        [
            {
                "exercicio": "2025",
                "massa": "civil",
                "ativos": 10,
                "aposentados": 5,
                "pensionistas": 1,
            },
            {
                "exercicio": "2025",
                "massa": "militar",
                "ativos": 2,
                "aposentados": 1,
                "pensionistas": 0,
            },
        ],
    )
    grafico = especificacao(q)
    assert grafico is not None
    assert grafico["encoding"]["x"]["field"] == "exercicio"
    assert grafico["encoding"]["y"]["aggregate"] == "sum"
    assert grafico["encoding"]["color"]["scale"]["domain"] == [
        "Ativos",
        "Aposentados",
        "Pensionistas",
    ]
