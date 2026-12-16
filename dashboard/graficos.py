"""Um gráfico por quadro, em Vega-Lite (o `st.vega_lite_chart`). Os dados vêm prontos da API; aqui
só se escolhe a forma. Quadro sem gráfico definido ou sem as colunas esperadas fica só na tabela."""

from collections.abc import Callable
from typing import Any

from api import Quadro, Valor
from apresentacao import SITUACOES_SOLICITACAO, mes, texto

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
# A situação da solicitação em cinco grupos, nesta ordem fixa da paleta (validada para daltonismo
# entre vizinhos da pilha); a situação exata fica no tooltip e na tabela.
_GRUPO_DA_SITUACAO = {
    "respondida": "Respondida",
    "recebida": "Em análise",
    "em_processamento": "Em análise",
    "aguardando_revisao": "Em análise",
    "em_correcao": "Em análise",
    "reprovada": "Em análise",
    "aguardando_complementacao": "Aguardando o solicitante",
    "aprovada": "Aprovada, a entregar",
    "erro_processamento": "Erro de processamento",
}
_GRUPOS = {
    "domain": [
        "Respondida",
        "Em análise",
        "Aguardando o solicitante",
        "Aprovada, a entregar",
        "Erro de processamento",
    ],
    "range": ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac"],
}
_GRUPOS_RPPS = {
    "domain": ["Ativos", "Aposentados", "Pensionistas"],
    "range": ["#257de0", "#f47230", "#00b894"],
}
_RESPOSTA_E_PENDENCIA = {"domain": ["Respondidas", "Pendentes"], "range": ["#257de0", "#f47230"]}
# O nome do serviço é longo ("MTP05 · Certidão de Tempo de Contribuição (CTC)"): cabe inteiro.
_EIXO_SERVICO = {
    "field": "servico_rotulo",
    "type": "nominal",
    "title": None,
    "sort": None,
    "axis": {"labelLimit": 320},
}
_TINTA = "#1c2430"
# Eixos e dicas em português: vírgula decimal e ponto no milhar (3.500; 93,4%).
_PT_BR = {"number": {"decimal": ",", "thousands": ".", "grouping": [3], "currency": ["R$ ", ""]}}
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
        if isinstance(linha.get("servico"), str):
            nome = linha.get("servico_nome") or linha["servico"]
            nova["servico_rotulo"] = f"{linha['servico']} · {nome}"
        if isinstance(linha.get("situacao"), str) and linha["situacao"] in _GRUPO_DA_SITUACAO:
            situacao = str(linha["situacao"])
            nova["situacao_rotulo"] = SITUACOES_SOLICITACAO[situacao]
            grupo = _GRUPO_DA_SITUACAO[situacao]
            nova["grupo"] = grupo
            nova["grupo_ordem"] = _GRUPOS["domain"].index(grupo)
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


def _por_situacao(linhas: Linhas) -> Especificacao:
    """Só as que não foram respondidas, por serviço: as respondidas passam de 85% em todo serviço e
    achatariam o que ainda pede trabalho. Elas ficam na tabela, com a participação de cada uma."""
    pendentes = [linha for linha in _com_rotulos(linhas) if linha.get("situacao") != "respondida"]
    return {
        "data": {"values": pendentes},
        "height": {"step": 32},
        "mark": {**_BARRA, "size": 20, "stroke": "#ffffff", "strokeWidth": 2},
        "encoding": {
            "y": _EIXO_SERVICO,
            "x": {
                "field": "solicitacoes",
                "type": "quantitative",
                "stack": "zero",
                "title": "Solicitações não respondidas",
                "axis": {"format": ",d", "tickMinStep": 1},
            },
            "color": {
                "field": "grupo",
                "type": "nominal",
                "title": "Situação",
                "scale": _GRUPOS,
                # A escala guarda a respondida para as cores não mudarem; a legenda, não.
                "legend": {"orient": "top", "values": _GRUPOS["domain"][1:]},
            },
            "order": {"field": "grupo_ordem", "type": "quantitative"},
            "tooltip": [
                {"field": "servico_rotulo", "title": "Serviço"},
                {"field": "situacao_rotulo", "title": "Situação"},
                {"field": "solicitacoes", "title": "Solicitações", "format": ",d"},
                {"field": "participacao_no_servico", "title": "No serviço", "format": ".1%"},
            ],
        },
    }


def _mensais(linhas: Linhas) -> Especificacao:
    """Respondidas e pendentes empilhadas pelo mês de entrada: a barra inteira é o que chegou no
    mês, e a parte de cima, o que daquele mês ainda espera resposta."""
    return {
        "data": {"values": _com_rotulos(linhas)},
        "transform": [
            {"calculate": "datum.respondidas", "as": "Respondidas"},
            {"calculate": "datum.pendentes", "as": "Pendentes"},
            {"fold": ["Respondidas", "Pendentes"], "as": ["serie", "solicitacoes"]},
            {"calculate": "datum.serie == 'Respondidas' ? 0 : 1", "as": "ordem"},
        ],
        "mark": {**_BARRA, "stroke": "#ffffff", "strokeWidth": 1},
        "encoding": {
            "x": _EIXO_MES,
            "y": {
                "field": "solicitacoes",
                "type": "quantitative",
                "stack": "zero",
                "title": "Solicitações recebidas",
            },
            "color": {
                "field": "serie",
                "type": "nominal",
                "title": None,
                "scale": _RESPOSTA_E_PENDENCIA,
                "legend": {"orient": "top"},
            },
            "order": {"field": "ordem", "type": "quantitative"},
            "tooltip": [
                {"field": "mes_rotulo", "title": "Mês"},
                {"field": "recebidas", "title": "Recebidas", "format": ",d"},
                {"field": "respondidas", "title": "Respondidas", "format": ",d"},
                {"field": "pendentes", "title": "Pendentes", "format": ",d"},
                {"field": "aprovacoes", "title": "Aprovações", "format": ",d"},
                {"field": "reprovacoes", "title": "Reprovações", "format": ",d"},
                {"field": "taxa_reprovacao", "title": "Taxa de reprovação", "format": ".1%"},
            ],
        },
    }


def _tempo(linhas: Linhas) -> Especificacao:
    """A mediana em barra e o prazo da Carta como um traço sobre ela, no mesmo eixo de dias."""
    dados = _com_rotulos(linhas)
    eixo_y = _EIXO_SERVICO
    dicas = [
        {"field": "servico_rotulo", "title": "Serviço"},
        {"field": "mediana_dias", "title": "Mediana (dias)"},
        {"field": "p90_dias", "title": "90% em até (dias)"},
        {"field": "prazo_dias", "title": "Prazo da Carta (dias)"},
        {"field": "taxa_no_prazo", "title": "No prazo", "format": ".1%"},
    ]
    return {
        "data": {"values": dados},
        "height": {"step": 32},
        "layer": [
            {
                "mark": {**_BARRA, "size": 20, "color": _COR_UNICA},
                "encoding": {
                    "y": eixo_y,
                    "x": {
                        "field": "mediana_dias",
                        "type": "quantitative",
                        "title": "Dias corridos até a resposta (mediana)",
                    },
                    "tooltip": dicas,
                },
            },
            {
                "transform": [{"filter": "datum.prazo_dias != null"}],
                "mark": {"type": "tick", "color": _TINTA, "thickness": 3, "size": 28},
                "encoding": {
                    "y": eixo_y,
                    "x": {"field": "prazo_dias", "type": "quantitative"},
                    "tooltip": dicas,
                },
            },
        ],
    }


def _rpps(linhas: Linhas) -> Especificacao:
    """Ativos, aposentados e pensionistas empilhados por exercício, civis e militares juntos; a
    tabela separa as massas."""
    return {
        "data": {"values": linhas},
        "transform": [
            {"fold": ["ativos", "aposentados", "pensionistas"], "as": ["grupo", "segurados"]},
            {"calculate": "upper(slice(datum.grupo, 0, 1)) + slice(datum.grupo, 1)", "as": "Grupo"},
        ],
        "mark": {**_BARRA, "stroke": "#ffffff", "strokeWidth": 1},
        "encoding": {
            "x": {
                "field": "exercicio",
                "type": "ordinal",
                "title": "Exercício",
                "axis": {"labelAngle": 0},
            },
            "y": {
                "aggregate": "sum",
                "field": "segurados",
                "type": "quantitative",
                "stack": "zero",
                "title": "Segurados",
            },
            "color": {
                "field": "Grupo",
                "type": "nominal",
                "title": None,
                "scale": _GRUPOS_RPPS,
                "legend": {"orient": "top"},
            },
            "tooltip": [
                {"field": "exercicio", "title": "Exercício"},
                {"field": "Grupo", "title": "Grupo"},
                {"aggregate": "sum", "field": "segurados", "title": "Segurados", "format": ",d"},
            ],
        },
    }


# Nome do quadro → as colunas que o gráfico usa e como desenhá-lo.
_GRAFICOS: dict[str, tuple[set[str], Callable[[Linhas], Especificacao]]] = {
    "rpps_segurados": ({"exercicio", "ativos", "aposentados", "pensionistas"}, _rpps),
    "atendimentos_por_canal": ({"mes", "canal", "atendimentos"}, _por_canal),
    "atendimentos_por_assunto": ({"assunto", "atendimentos", "participacao"}, _por_assunto),
    "satisfacao_mensal": ({"mes", "taxa_satisfacao", "avaliados"}, _satisfacao),
    "canal_digital": (
        {"mes", "whatsapp", "email", "participacao_digital"},
        _canal_digital,
    ),
    "qualidade_dos_dados": ({"medida", "quantidade", "proporcao"}, _qualidade),
    "solicitacoes_por_situacao": (
        {"servico", "situacao", "solicitacoes", "participacao_no_servico"},
        _por_situacao,
    ),
    "solicitacoes_mensais": ({"mes", "recebidas", "respondidas", "pendentes"}, _mensais),
    "tempo_de_processamento": ({"servico", "mediana_dias", "prazo_dias"}, _tempo),
}


def especificacao(quadro: Quadro) -> Especificacao | None:
    grafico = _GRAFICOS.get(quadro["nome"])
    if grafico is None or not quadro["linhas"]:
        return None
    colunas, desenhar = grafico
    if not colunas <= {c["nome"] for c in quadro["colunas"]}:
        return None
    return {**desenhar(quadro["linhas"]), "config": {"locale": _PT_BR}}
