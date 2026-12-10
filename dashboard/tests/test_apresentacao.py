from api import Quadro
from apresentacao import SEM_VALOR, link_na_mesma_aba, tabela

QUADRO: Quadro = {
    "nome": "atendimentos_por_canal",
    "titulo": "Atendimentos por mês e canal",
    "descricao": "",
    "usa_filtros": True,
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
