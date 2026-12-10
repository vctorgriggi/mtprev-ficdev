"""Um gráfico por quadro, em Vega-Lite (o `st.vega_lite_chart`). Os dados vêm prontos da API; aqui
só se escolhe a forma. Quadro sem gráfico definido ou sem as colunas esperadas fica só na tabela."""

from collections.abc import Callable
from typing import Any

from api import Quadro, Valor
from apresentacao import mes, texto

Especificacao = dict[str, Any]
Linhas = list[dict[str, Valor]]

_EIXO_MES = {
    "field": "mes_rotulo",
    "type": "ordinal",
    "title": "Mês",
    "sort": None,
    "axis": {"labelAngle": 0},
}
_TAXA = {"type": "quantitative", "axis": {"format": ".0%"}, "scale": {"domain": [0, 1]}}
# Uma série: a cor da marca. Várias: azul, laranja e água, nesta ordem (validadas entre si para
# daltonismo); o contraste baixo dos dois últimos é coberto pela tabela sob cada gráfico.
_COR_UNICA = "#004868"
_CANAIS = {
    "domain": ["Presencial", "Telefone", "Digital"],
    "range": ["#257de0", "#f47230", "#00b894"],
}
_LINHA = {"type": "line", "strokeWidth": 2, "point": {"size": 64, "filled": True}}
_BARRA = {"type": "bar", "cornerRadiusEnd": 4}


def _com_rotulos(linhas: Linhas) -> Linhas:
    """`mes_rotulo` e os textos legíveis entram nos dados; a ordem é a que a API mandou."""
    saida = []
    for linha in linhas:
        nova = dict(linha)
        if isinstance(linha.get("mes"), str):
            nova["mes_rotulo"] = mes(str(linha["mes"]))
        for chave in ("canal", "assunto", "medida"):
            if isinstance(linha.get(chave), str):
                nova[f"{chave}_rotulo"] = texto(str(linha[chave]))
        saida.append(nova)
    return saida


def _por_canal(linhas: Linhas) -> Especificacao:
    return {
        "data": {"values": _com_rotulos(linhas)},
        "mark": _LINHA,
        "encoding": {
            "x": _EIXO_MES,
            "y": {"field": "atendimentos", "type": "quantitative", "title": "Atendimentos"},
            # Domínio fixo: filtrar não repinta o canal que sobra.
            "color": {
                "field": "canal_rotulo",
                "type": "nominal",
                "title": "Canal",
                "scale": _CANAIS,
            },
            "tooltip": [
                {"field": "mes_rotulo", "title": "Mês"},
                {"field": "canal_rotulo", "title": "Canal"},
                {"field": "atendimentos", "title": "Atendimentos"},
            ],
        },
    }


def _por_assunto(linhas: Linhas) -> Especificacao:
    return {
        "data": {"values": _com_rotulos(linhas[:10])},
        "mark": {**_BARRA, "color": _COR_UNICA},
        "encoding": {
            "y": {"field": "assunto_rotulo", "type": "nominal", "title": None, "sort": "-x"},
            "x": {"field": "atendimentos", "type": "quantitative", "title": "Atendimentos"},
            "tooltip": [
                {"field": "assunto_rotulo", "title": "Assunto"},
                {"field": "atendimentos", "title": "Atendimentos"},
                {"field": "participacao", "title": "Participação", "format": ".1%"},
            ],
        },
    }


def _satisfacao(linhas: Linhas) -> Especificacao:
    return {
        "data": {"values": _com_rotulos(linhas)},
        "mark": {**_LINHA, "color": _COR_UNICA},
        "encoding": {
            "x": _EIXO_MES,
            "y": {"field": "taxa_satisfacao", "title": "Satisfação", **_TAXA},
            "tooltip": [
                {"field": "mes_rotulo", "title": "Mês"},
                {"field": "taxa_satisfacao", "title": "Satisfação", "format": ".1%"},
                {"field": "avaliados", "title": "Avaliados"},
            ],
        },
    }


def _canal_digital(linhas: Linhas) -> Especificacao:
    """Só a participação: as contagens por meio têm outra escala e ficam na tabela (dois eixos
    numa figura confundem a leitura)."""
    return {
        "data": {"values": _com_rotulos(linhas)},
        "mark": {**_LINHA, "color": _COR_UNICA},
        "encoding": {
            "x": _EIXO_MES,
            "y": {"field": "participacao_digital", "title": "Participação do digital", **_TAXA},
            "tooltip": [
                {"field": "mes_rotulo", "title": "Mês"},
                {"field": "participacao_digital", "title": "Participação", "format": ".1%"},
                {"field": "whatsapp", "title": "WhatsApp"},
                {"field": "email", "title": "E-mail"},
            ],
        },
    }


def _qualidade(linhas: Linhas) -> Especificacao:
    recusas = [
        {**linha, "motivo": texto(str(linha["medida"]).removeprefix("recusados_"))}
        for linha in linhas
        if str(linha.get("medida", "")).startswith("recusados_")
    ]
    return {
        "data": {"values": recusas},
        "height": {"step": 36},
        "mark": {**_BARRA, "color": _COR_UNICA},
        "encoding": {
            "y": {"field": "motivo", "type": "nominal", "title": "Recusados por", "sort": None},
            "x": {
                "field": "quantidade",
                "type": "quantitative",
                "title": "Registros",
                "axis": {"format": "d", "tickMinStep": 1},
            },
            "tooltip": [
                {"field": "motivo", "title": "Recusados por"},
                {"field": "quantidade", "title": "Registros"},
                {"field": "proporcao", "title": "Dos recebidos", "format": ".1%"},
            ],
        },
    }


# Nome do quadro → as colunas que o gráfico usa e como desenhá-lo.
_GRAFICOS: dict[str, tuple[set[str], Callable[[Linhas], Especificacao]]] = {
    "atendimentos_por_canal": ({"mes", "canal", "atendimentos"}, _por_canal),
    "atendimentos_por_assunto": ({"assunto", "atendimentos", "participacao"}, _por_assunto),
    "satisfacao_mensal": ({"mes", "taxa_satisfacao", "avaliados"}, _satisfacao),
    "canal_digital": (
        {"mes", "whatsapp", "email", "participacao_digital"},
        _canal_digital,
    ),
    "qualidade_dos_dados": ({"medida", "quantidade", "proporcao"}, _qualidade),
}


def especificacao(quadro: Quadro) -> Especificacao | None:
    grafico = _GRAFICOS.get(quadro["nome"])
    if grafico is None or not quadro["linhas"]:
        return None
    colunas, desenhar = grafico
    if not colunas <= {c["nome"] for c in quadro["colunas"]}:
        return None
    return desenhar(quadro["linhas"])
