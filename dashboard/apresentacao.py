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


# O que cada cartão mede, para o "?" ao lado do rótulo: a definição e a conta, em linguagem de
# quem lê o painel, não o nome da coluna repetido.
AJUDA_DOS_CARTOES = {
    "resumo_solicitacoes": {
        "recebidas": "Quantas solicitações chegaram no período, por qualquer canal e em qualquer "
        "situação. O mês conta pela data em que a solicitação foi recebida.",
        "pendentes": "Das recebidas no período, quantas ainda não tiveram a resposta entregue ao "
        "segurado: em processamento, aguardando complementação, em revisão ou em correção.",
        "taxa_reprovacao": "Das decisões do revisor sobre as minutas, a parte que reprovou ou "
        "devolveu para correção. Conta: reprovações ÷ (aprovações + reprovações).",
        "mediana_dias": "Metade das solicitações respondidas levou até este número de dias, do "
        "recebimento à resposta. As que ainda estão abertas ficam fora da conta.",
        "taxa_no_prazo": "Das solicitações respondidas cujo serviço tem prazo em dias na Carta de "
        "Serviços, a parte respondida dentro desse prazo. Serviços sem prazo ficam fora.",
    },
    "resumo_atendimentos": {
        "atendimentos": "Total de atendimentos ao público no período, somando os canais "
        "presencial, telefone e digital. Registros duplicados contam uma vez só.",
        "taxa_resolucao": "Dos atendimentos com desfecho informado, a parte em que a demanda foi "
        "resolvida. Atendimentos sem desfecho registrado ficam fora da conta.",
        "taxa_satisfacao": "Dos atendimentos que receberam avaliação, a parte avaliada como ótimo "
        "ou bom. Quem não avaliou fica fora da conta.",
        "participacao_digital": "Parte dos atendimentos que aconteceu pelo canal digital (chat "
        "pelo WhatsApp ou e-mail), sobre o total de atendimentos do período.",
    },
}

# A primeira linha de cada aba diz de onde vêm os números: só a do CADPREV é dado real.
URL_CADPREV = "https://apicadprev.trabalho.gov.br/api-docs/"
_SINTETICO = (
    "Dados sintéticos de demonstração: gerados por código a partir de números públicos, não são "
    "registros do MTPrev."
)
ORIGEM_DAS_ABAS = {
    "Visão geral": _SINTETICO,
    "Solicitações": _SINTETICO,
    "Atendimentos": _SINTETICO,
    "Qualidade dos dados": _SINTETICO,
    "Dado público real": (
        "Dado público real, coletado por código da API CADPREV do Ministério da Previdência "
        f"([documentação]({URL_CADPREV})): o que o Estado de Mato Grosso declara na avaliação "
        "atuarial anual (DRAA). Contagens por grupo, sem nenhuma pessoa identificada."
    ),
}
ABA_DO_DADO_REAL = "Dado público real"

# O filtro das solicitações. Uma origem por vez: somadas, as poucas da plataforma sumiriam.
ORIGENS = {"historico": "Histórico sintético", "plataforma": "Pedidos da plataforma"}
_DA_PLATAFORMA = {
    "Solicitações": "Pedidos feitos neste sistema, na situação em que estão agora. Uma mudança "
    "leva até um minuto para aparecer; recarregue a página para ver.",
    "Visão geral": "Solicitações: pedidos feitos neste sistema, com até um minuto de atraso. "
    "Atendimentos: dados sintéticos de demonstração.",
}


def origem_da_aba(aba: str, origem: str) -> str:
    if origem == "plataforma" and aba in _DA_PLATAFORMA:
        return _DA_PLATAFORMA[aba]
    return ORIGEM_DAS_ABAS[aba]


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


def ajuda_do_cartao(quadro: Quadro, coluna: Coluna) -> str:
    """O texto do "?" do cartão; sem explicação escrita, cai no título da coluna."""
    return AJUDA_DOS_CARTOES.get(quadro["nome"], {}).get(coluna["nome"], coluna["titulo"])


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
