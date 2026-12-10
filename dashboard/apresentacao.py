"""Como os números da API aparecem na tela: mês, taxa e texto em português. Sem cálculo: a conta e
o denominador são da API."""

from api import Coluna, Quadro, Valor

SEM_VALOR = "—"

SITUACOES = {
    "resolvido": "Resolvido",
    "nao_resolvido": "Não resolvido",
    "nao_informado": "Sem desfecho informado",
}


def mes(iso: str) -> str:
    """2026-07-01 → 07/2026."""
    return f"{iso[5:7]}/{iso[:4]}"


def percentual(taxa: float) -> str:
    return f"{taxa * 100:.1f}%".replace(".", ",")


def texto(valor: str) -> str:
    """Os códigos da base (`nao_resolvido`, `chat_whatsapp`) em texto: sublinhado vira espaço e
    código de até três letras é sigla (`ctc` → CTC)."""
    if len(valor) <= 3:
        return valor.upper()
    legivel = SITUACOES.get(valor, valor.replace("_", " "))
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


def tabela(quadro: Quadro) -> list[dict[str, str | int]]:
    """Uma linha por linha do quadro, com o título de cada coluna como cabeçalho."""
    return [
        {c["titulo"]: celula(linha.get(c["nome"]), c) for c in quadro["colunas"]}
        for linha in quadro["linhas"]
    ]
