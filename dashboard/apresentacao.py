"""Como os números da API aparecem na tela: mês, taxa e texto em português. Sem cálculo: a conta e
o denominador são da API."""

from html import escape

from api import Coluna, Quadro, Valor

SEM_VALOR = "—"

SITUACOES = {
    "resolvido": "Resolvido",
    "nao_resolvido": "Não resolvido",
    "nao_informado": "Sem desfecho informado",
}

# As medidas da qualidade dos dados, com acento: o código da base não tem.
MEDIDAS = {
    "recusados_invalidos": "Recusados inválidos",
    "invalidos": "Inválidos",
    "sem_resolucao_informada": "Sem desfecho informado",
    "sem_avaliacao": "Sem avaliação",
}

SITUACOES_SOLICITACAO = {
    "recebida": "Recebida",
    "em_processamento": "Em processamento",
    "aguardando_complementacao": "Aguardando complementação",
    "aguardando_revisao": "Aguardando revisão",
    "em_correcao": "Em correção",
    "reprovada": "Reprovada",
    "aprovada": "Aprovada",
    "respondida": "Respondida",
    "erro_processamento": "Erro de processamento",
}


# Os cartões do topo, com rótulo curto: o título inteiro da coluna vai na dica do cartão. As
# outras colunas (os denominadores) ficam no "Como se calcula" e na API.
CARTOES = {
    "resumo_solicitacoes": {
        "recebidas": "Recebidas",
        "pendentes": "Pendentes",
        "taxa_reprovacao": "Reprovação",
        "mediana_dias": "Tempo mediano",
        "taxa_no_prazo": "No prazo da Carta",
    },
    "resumo_atendimentos": {
        "atendimentos": "Atendimentos",
        "taxa_resolucao": "Resolução",
        "taxa_satisfacao": "Satisfação",
        "participacao_digital": "Digital",
    },
}


def mes(iso: str) -> str:
    """2026-07-01 → 07/2026."""
    return f"{iso[5:7]}/{iso[:4]}"


def percentual(taxa: float) -> str:
    return f"{taxa * 100:.1f}%".replace(".", ",")


def numero(valor: int) -> str:
    """12774 → 12.774."""
    return f"{valor:,}".replace(",", ".")


def destaque(valor: Valor, coluna: Coluna) -> str:
    """O número de um cartão do topo: milhar com ponto, taxa em percentual, dias por extenso."""
    if valor is None:
        return SEM_VALOR
    match coluna["tipo"]:
        case "taxa":
            return percentual(float(valor))
        case "inteiro" if coluna["nome"].endswith("_dias"):
            return f"{numero(int(valor))} dias"
        case "inteiro":
            return numero(int(valor))
        case _:
            return str(valor)


def texto(valor: str) -> str:
    """Os códigos da base (`nao_resolvido`, `chat_whatsapp`) em texto: sublinhado vira espaço e
    código de até três letras é sigla (`ctc` → CTC)."""
    if len(valor) <= 3:
        return valor.upper()
    legivel = (
        SITUACOES.get(valor)
        or SITUACOES_SOLICITACAO.get(valor)
        or MEDIDAS.get(valor)
        or valor.replace("_", " ")
    )
    return legivel[:1].upper() + legivel[1:]


def celula(valor: Valor, coluna: Coluna) -> str | int:
    if valor is None:
        return SEM_VALOR
    match coluna["tipo"]:
        case "mes":
            return mes(str(valor))
        case "taxa":
            return percentual(float(valor))
        case "inteiro":
            return int(valor)
        case _:
            return texto(str(valor))


def colunas_numericas(quadro: Quadro) -> list[str]:
    """Títulos das colunas de contagem sem vazio: ficam número, para a tabela ordenar e escrever
    o milhar no formato do navegador. Com vazio, a coluna inteira vira texto ("—" não é número, e
    misturar os dois quebra a tabela)."""
    return [
        c["titulo"]
        for c in quadro["colunas"]
        if c["tipo"] == "inteiro"
        and all(linha.get(c["nome"]) is not None for linha in quadro["linhas"])
    ]


def colunas_em_cartao(quadro: Quadro) -> list[tuple[Coluna, str]]:
    """As colunas do destaque que viram cartão, com o rótulo curto; vazia se o quadro não tem."""
    rotulos = CARTOES.get(quadro["nome"], {})
    return [(c, rotulos[c["nome"]]) for c in quadro["colunas"] if c["nome"] in rotulos]


def tabela(quadro: Quadro) -> list[dict[str, str | int]]:
    """Uma linha por linha do quadro, com o título de cada coluna como cabeçalho."""
    numericas = set(colunas_numericas(quadro))
    linhas: list[dict[str, str | int]] = []
    for linha in quadro["linhas"]:
        saida: dict[str, str | int] = {}
        for c in quadro["colunas"]:
            valor = celula(linha.get(c["nome"]), c)
            if isinstance(valor, int) and c["titulo"] not in numericas:
                valor = numero(valor)
            saida[c["titulo"]] = valor
        linhas.append(saida)
    return linhas


_ESTILO_LINK = (
    "display:inline-block;padding:0.375rem 0.75rem;border:1px solid rgba(28,36,48,0.2);"
    "border-radius:0.5rem;background:#ffffff;color:#1c2430;text-decoration:none;"
    "font-size:0.875rem;line-height:1.6"
)


def link_na_mesma_aba(rotulo: str, endereco: str) -> str:
    """Link com cara de botão para o painel. O `st.link_button` abre em nova aba e cada ida e
    volta deixaria uma aba aberta; este é para o `st.html`, que o sanitiza."""
    return f'<a href="{escape(endereco)}" style="{_ESTILO_LINK}">{escape(rotulo)}</a>'
