"""Dashboard de indicadores (RF07): as 5 tabelas e os 5 gráficos de `/indicadores`, com filtros de
período, categoria e situação. Só leitura; quem pode ver decide a API."""

import os
from datetime import date, datetime
from typing import NoReturn

import streamlit as st

from api import COOKIE_SESSAO, Cliente, Falha, FalhaDaApi, Filtros, Quadro
from apresentacao import SITUACOES, link_na_mesma_aba, tabela, texto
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


def filtros(assuntos: list[str]) -> Filtros:
    with st.sidebar:
        st.header("Filtros")
        st.caption("O período conta meses inteiros: o mês de cada data entra todo.")
        de = st.date_input("De", value=None, format="DD/MM/YYYY")
        ate = st.date_input("Até", value=None, format="DD/MM/YYYY")
        categoria = st.selectbox(
            "Categoria (assunto)",
            [None, *assuntos],
            format_func=lambda a: texto(a) if a else "Todas",
        )
        situacao = st.selectbox(
            "Situação",
            [None, *SITUACOES],
            format_func=lambda s: SITUACOES[s] if s else "Todas",
        )
        st.caption("O quadro de qualidade dos dados não usa filtros.")
    if isinstance(de, date) and isinstance(ate, date) and de > ate:
        st.sidebar.error("A data inicial vem depois da final.")
        st.stop()
    return Filtros(
        de=de if isinstance(de, date) else None,
        ate=ate if isinstance(ate, date) else None,
        categoria=categoria,
        situacao=situacao,
    )


def mostrar(quadro: Quadro) -> None:
    st.subheader(quadro["titulo"])
    st.caption(quadro["descricao"])
    if not quadro["linhas"]:
        st.info("Sem dados para este recorte.")
        return
    grafico = especificacao(quadro)
    if grafico is not None:
        st.vega_lite_chart(grafico, width="stretch")
    st.dataframe(tabela(quadro), hide_index=True, width="stretch")
    with st.expander("Como se calcula"):
        st.markdown(f"**Denominador.** {quadro['denominador']}")
        st.markdown(f"**Duplicados e ausentes.** {quadro['tratamento']}")


cliente = Cliente(API_URL, st.context.cookies.get(COOKIE_SESSAO))
try:
    catalogo = cliente.catalogo()
    assuntos = [
        str(linha["assunto"])
        for linha in cliente.quadro("atendimentos_por_assunto", Filtros())["linhas"]
    ]
except FalhaDaApi as e:
    parar(e.falha)

st.title("Indicadores de atendimento")
st.html(link_na_mesma_aba("← Voltar ao painel", URL_PAINEL))
escolhidos = filtros(assuntos)

ultimo: Quadro | None = None
for resumo in catalogo:
    try:
        ultimo = cliente.quadro(resumo["nome"], escolhidos if resumo["usa_filtros"] else Filtros())
    except FalhaDaApi as e:
        parar(e.falha)
    st.divider()
    mostrar(ultimo)

if ultimo is not None:
    calculado = datetime.fromisoformat(ultimo["calculado_em"]).strftime("%d/%m/%Y %H:%M")
    st.divider()
    st.caption(f"Dados: {ultimo['versao_dados']}. Calculado em {calculado} (UTC).")
