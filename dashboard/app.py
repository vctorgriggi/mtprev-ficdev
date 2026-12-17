"""Dashboard de indicadores (RF07): os quadros de `/indicadores`, cada um com gráfico e tabela, e
os números de destaque no topo, com filtros de período, categoria e situação. Só leitura; quem
pode ver e toda conta ficam com a API."""

import os
from datetime import date, datetime
from typing import NoReturn

import streamlit as st

from api import COOKIE_SESSAO, Cliente, Falha, FalhaDaApi, Filtros, Quadro, ResumoQuadro
from apresentacao import (
    ABA_DO_DADO_REAL,
    ORIGEM_DAS_ABAS,
    ORIGENS,
    SITUACOES,
    SITUACOES_SOLICITACAO,
    ajuda_do_cartao,
    colunas_em_cartao,
    colunas_numericas,
    destaque,
    link_na_mesma_aba,
    origem_da_aba,
    tabela,
    texto,
)
from graficos import especificacao

API_URL = os.environ.get("API_URL", "http://api:8000")
# Em produção o painel está no mesmo endereço; em desenvolvimento, na porta do Next.
URL_PAINEL = os.environ.get("URL_PAINEL", "/painel")

st.set_page_config(page_title="Dashboard · MTPrev", page_icon="📊", layout="wide")

_AVISOS = {
    Falha.SEM_SESSAO: (
        "Entre no painel para ver o dashboard; ele abre pelo início do painel ou pelo menu.",
        f"{URL_PAINEL}/entrar",
        "Entrar no painel",
    ),
    Falha.SEM_PERMISSAO: (
        "O dashboard é da gestão: abre para os perfis Gestão e Gestão estratégica.",
        URL_PAINEL,
        "Voltar ao painel",
    ),
    Falha.TROCA_DE_SENHA: (
        "Antes de abrir o dashboard, troque a senha temporária no painel.",
        f"{URL_PAINEL}/trocar-senha",
        "Trocar a senha",
    ),
    Falha.INDISPONIVEL: (
        "Não foi possível carregar os indicadores agora. Tente de novo em instantes.",
        None,
        None,
    ),
}


def parar(falha: Falha) -> NoReturn:
    aviso, link, rotulo = _AVISOS[falha]
    st.warning(aviso)
    if link and rotulo:
        st.html(link_na_mesma_aba(rotulo, link))
    st.stop()


def filtros(assuntos: list[str], servicos: dict[str, str]) -> Filtros:
    with st.sidebar:
        st.header("Filtros")
        st.caption("O período conta meses inteiros: o mês de cada data entra todo.")
        de = st.date_input("De", value=None, format="DD/MM/YYYY")
        ate = st.date_input("Até", value=None, format="DD/MM/YYYY")
        st.subheader("Solicitações")
        # No endereço, e não só na sessão: recarregar a página para ver a mudança mantém a escolha.
        na_url = st.query_params.get("origem")
        origem = st.radio(
            "Origem",
            list(ORIGENS),
            index=list(ORIGENS).index(na_url) if na_url in ORIGENS else 0,
            format_func=lambda o: ORIGENS[o],
            key="origem",
        )
        st.query_params["origem"] = origem
        servico = st.selectbox(
            "Serviço",
            [None, *servicos],
            format_func=lambda s: f"{s} · {servicos[s]}" if s else "Todos",
        )
        situacao_solicitacao = st.selectbox(
            "Situação da solicitação",
            [None, *SITUACOES_SOLICITACAO],
            format_func=lambda s: SITUACOES_SOLICITACAO[s] if s else "Todas",
        )
        st.subheader("Atendimentos")
        categoria = st.selectbox(
            "Assunto",
            [None, *assuntos],
            format_func=lambda a: texto(a) if a else "Todos",
        )
        situacao = st.selectbox(
            "Desfecho",
            [None, *SITUACOES],
            format_func=lambda s: SITUACOES[s] if s else "Todos",
        )
        st.caption(
            "Cada filtro recorta só os quadros do seu tema. A qualidade dos dados não usa filtros."
        )
    if isinstance(de, date) and isinstance(ate, date) and de > ate:
        st.sidebar.error("A data inicial vem depois da final.")
        st.stop()
    return Filtros(
        de=de if isinstance(de, date) else None,
        ate=ate if isinstance(ate, date) else None,
        categoria=categoria,
        situacao=situacao,
        servico=servico,
        situacao_solicitacao=situacao_solicitacao,
        origem=origem,
    )


def como_se_calcula(quadro: Quadro) -> None:
    with st.expander("Como se calcula"):
        st.markdown(f"**Denominador.** {quadro['denominador']}")
        st.markdown(f"**Duplicados e ausentes.** {quadro['tratamento']}")


def mostrar_destaque(quadro: Quadro) -> None:
    """Uma linha de cartões, um por coluna do quadro; o número já vem calculado da API."""
    cartoes = colunas_em_cartao(quadro)
    if not cartoes:
        # Destaque novo na API sem rótulos aqui: sai como tabela em vez de derrubar a página.
        mostrar(quadro)
        return
    st.subheader(quadro["titulo"])
    st.caption(quadro["descricao"])
    if not quadro["linhas"]:
        st.info("Sem dados para este recorte.")
        return
    [linha] = quadro["linhas"]
    for (coluna, rotulo), lugar in zip(cartoes, st.columns(len(cartoes)), strict=True):
        lugar.metric(
            rotulo,
            destaque(linha.get(coluna["nome"]), coluna),
            help=ajuda_do_cartao(quadro, coluna),
            border=True,
        )
    como_se_calcula(quadro)


def mostrar(quadro: Quadro) -> None:
    st.subheader(quadro["titulo"])
    st.caption(quadro["descricao"])
    if not quadro["linhas"]:
        st.info("Sem dados para este recorte.")
        return
    grafico = especificacao(quadro)
    if grafico is not None:
        st.vega_lite_chart(grafico, width="stretch")
    if quadro["nome"] in _LEGENDAS:
        st.caption(_LEGENDAS[quadro["nome"]])
    st.dataframe(
        tabela(quadro),
        hide_index=True,
        width="stretch",
        column_config={
            titulo: st.column_config.NumberColumn(format="localized")
            for titulo in colunas_numericas(quadro)
        },
    )
    como_se_calcula(quadro)


# O que o gráfico mostra quando não é a tabela inteira.
_LEGENDAS = {
    "solicitacoes_por_situacao": "O gráfico mostra só as não respondidas; a tabela traz todas.",
    "tempo_de_processamento": "Barra: mediana de dias. Traço: prazo da Carta, quando há.",
}


def aba(resumo: ResumoQuadro) -> str:
    if resumo["conjunto"] == "rpps_segurados":
        return ABA_DO_DADO_REAL
    if resumo["forma"] == "destaque":
        return "Visão geral"
    if resumo["nome"] == "qualidade_dos_dados":
        return "Qualidade dos dados"
    return "Solicitações" if resumo["conjunto"] == "solicitacoes" else "Atendimentos"


cliente = Cliente(API_URL, st.context.cookies.get(COOKIE_SESSAO))
try:
    catalogo = cliente.catalogo()
    assuntos = [
        str(linha["assunto"])
        for linha in cliente.quadro("atendimentos_por_assunto", Filtros())["linhas"]
    ]
    servicos = {
        str(linha["servico"]): str(linha["servico_nome"])
        for linha in cliente.quadro("tempo_de_processamento", Filtros())["linhas"]
    }
except FalhaDaApi as e:
    parar(e.falha)

st.title("Indicadores de atendimento e solicitações")
st.html(link_na_mesma_aba("← Voltar ao painel", URL_PAINEL))
escolhidos = filtros(assuntos, servicos)

nomes_das_abas = list(ORIGEM_DAS_ABAS)
abas = dict(zip(nomes_das_abas, st.tabs(nomes_das_abas), strict=True))
for nome, lugar in abas.items():
    if nome == ABA_DO_DADO_REAL:
        lugar.success(ORIGEM_DAS_ABAS[nome])
    else:
        lugar.caption(origem_da_aba(nome, escolhidos.origem or "historico"))
versoes: dict[str, str] = {}
calculado: str | None = None
for resumo in catalogo:
    try:
        quadro = cliente.quadro(resumo["nome"], escolhidos if resumo["usa_filtros"] else Filtros())
    except FalhaDaApi as e:
        parar(e.falha)
    versoes[resumo["conjunto"]] = quadro["versao_dados"]
    calculado = quadro["calculado_em"]
    with abas[aba(resumo)]:
        if resumo["forma"] == "destaque":
            mostrar_destaque(quadro)
        else:
            mostrar(quadro)
            st.divider()

if calculado is not None:
    quando = datetime.fromisoformat(calculado).strftime("%d/%m/%Y %H:%M")
    st.divider()
    st.caption(f"Dados: {'; '.join(versoes.values())}. Calculado em {quando} (UTC).")
