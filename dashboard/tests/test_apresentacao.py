from api import Coluna, Quadro
from apresentacao import (
    ABA_DO_DADO_REAL,
    AJUDA_DOS_CARTOES,
    CARTOES,
    ORIGEM_DAS_ABAS,
    SEM_VALOR,
    ajuda_do_cartao,
    colunas_em_cartao,
    colunas_numericas,
    destaque,
    link_na_mesma_aba,
    origem_da_aba,
    tabela,
    texto,
)

QUADRO: Quadro = {
    "nome": "atendimentos_por_canal",
    "titulo": "Atendimentos por mês e canal",
    "descricao": "",
    "usa_filtros": True,
    "conjunto": "atendimentos",
    "forma": "detalhe",
    "colunas": [
        {"nome": "mes", "titulo": "Mês", "tipo": "mes"},
        {"nome": "canal", "titulo": "Canal", "tipo": "texto"},
        {"nome": "atendimentos", "titulo": "Atendimentos", "tipo": "inteiro"},
        {"nome": "taxa_resolucao", "titulo": "Taxa de resolução", "tipo": "taxa"},
    ],
    "linhas": [
        {"mes": "2026-07-01", "canal": "presencial", "atendimentos": 12, "taxa_resolucao": 0.4567},
        {"mes": "2026-08-01", "canal": "digital", "atendimentos": 3, "taxa_resolucao": None},
    ],
    "denominador": "",
    "tratamento": "",
    "versao_dados": "",
    "calculado_em": "2026-12-10T12:00:00+00:00",
}


def test_tabela_usa_os_titulos_e_formata_em_portugues() -> None:
    assert tabela(QUADRO) == [
        {
            "Mês": "07/2026",
            "Canal": "Presencial",
            "Atendimentos": 12,
            "Taxa de resolução": "45,7%",
        },
        # Taxa sem denominador é nula na API: aparece como ausente, nunca como 0%.
        {"Mês": "08/2026", "Canal": "Digital", "Atendimentos": 3, "Taxa de resolução": SEM_VALOR},
    ]


def test_link_do_painel_abre_na_mesma_aba_e_escapa_o_endereco() -> None:
    html = link_na_mesma_aba("← Voltar", '/painel?a="x"&b=<y>')
    assert "target" not in html
    assert 'href="/painel?a=&quot;x&quot;&amp;b=&lt;y&gt;"' in html
    assert ">← Voltar</a>" in html


def test_destaque_escreve_milhar_percentual_e_dias() -> None:
    assert destaque(12774, {"nome": "recebidas", "titulo": "", "tipo": "inteiro"}) == "12.774"
    assert destaque(0.9342, {"nome": "taxa", "titulo": "", "tipo": "taxa"}) == "93,4%"
    assert destaque(45, {"nome": "mediana_dias", "titulo": "", "tipo": "inteiro"}) == "45 dias"
    assert destaque(None, {"nome": "taxa", "titulo": "", "tipo": "taxa"}) == SEM_VALOR


def test_codigos_da_base_saem_com_acento() -> None:
    assert texto("aguardando_complementacao") == "Aguardando complementação"
    assert texto("recusados_invalidos") == "Recusados inválidos"


def test_contagem_com_vazio_vira_texto_inteira_e_sem_vazio_fica_numero() -> None:
    quadro: Quadro = {
        **QUADRO,
        "colunas": [
            {"nome": "respondidas", "titulo": "Respondidas", "tipo": "inteiro"},
            {"nome": "prazo_dias", "titulo": "Prazo", "tipo": "inteiro"},
        ],
        "linhas": [
            {"respondidas": 1636, "prazo_dias": 120},
            {"respondidas": 3178, "prazo_dias": None},
        ],
    }
    assert colunas_numericas(quadro) == ["Respondidas"]
    assert tabela(quadro) == [
        {"Respondidas": 1636, "Prazo": "120"},
        {"Respondidas": 3178, "Prazo": SEM_VALOR},
    ]


def test_destaque_sem_rotulos_nao_tem_cartao() -> None:
    assert colunas_em_cartao({**QUADRO, "nome": "destaque_novo", "forma": "destaque"}) == []


def test_cartoes_do_resumo_seguem_a_ordem_das_colunas() -> None:
    resumo: Quadro = {
        **QUADRO,
        "nome": "resumo_atendimentos",
        "colunas": [
            {"nome": "taxa_resolucao", "titulo": "Taxa de resolução", "tipo": "taxa"},
            {"nome": "base", "titulo": "Base", "tipo": "inteiro"},
            {"nome": "atendimentos", "titulo": "Atendimentos", "tipo": "inteiro"},
        ],
    }
    assert [rotulo for _, rotulo in colunas_em_cartao(resumo)] == ["Resolução", "Atendimentos"]


def test_todo_cartao_tem_explicacao_e_nao_so_o_proprio_nome() -> None:
    for nome, rotulos in CARTOES.items():
        assert AJUDA_DOS_CARTOES[nome].keys() == rotulos.keys()
        for coluna, rotulo in rotulos.items():
            ajuda = AJUDA_DOS_CARTOES[nome][coluna]
            assert len(ajuda) > 60 and ajuda.lower() != rotulo.lower()


def test_ajuda_sem_explicacao_escrita_cai_no_titulo_da_coluna() -> None:
    coluna: Coluna = {"nome": "nova", "titulo": "Coluna nova", "tipo": "inteiro"}
    assert ajuda_do_cartao({**QUADRO, "nome": "resumo_atendimentos"}, coluna) == "Coluna nova"


def test_cada_aba_diz_se_o_dado_e_real_ou_sintetico() -> None:
    for aba, origem in ORIGEM_DAS_ABAS.items():
        if aba == ABA_DO_DADO_REAL:
            assert "real" in origem and "CADPREV" in origem and "sintético" not in origem
        else:
            assert origem.startswith("Dados sintéticos")


def test_aba_com_pedidos_da_plataforma_nao_se_diz_sintetica() -> None:
    assert origem_da_aba("Solicitações", "historico") == ORIGEM_DAS_ABAS["Solicitações"]
    assert "sintético" not in origem_da_aba("Solicitações", "plataforma")
    # A Visão geral junta os dois temas: os atendimentos continuam sintéticos.
    assert "sintéticos" in origem_da_aba("Visão geral", "plataforma")
    assert origem_da_aba("Atendimentos", "plataforma") == ORIGEM_DAS_ABAS["Atendimentos"]
