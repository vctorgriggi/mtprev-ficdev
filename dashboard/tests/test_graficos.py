from api import Quadro
from graficos import especificacao


def _quadro(nome: str, colunas: list[str], linhas: list[dict[str, object]]) -> Quadro:
    return {
        "nome": nome,
        "titulo": "",
        "descricao": "",
        "usa_filtros": True,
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
