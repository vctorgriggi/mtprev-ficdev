"""Números de um texto em português, em algarismos ou por extenso, e as quantidades que eles
formam com uma unidade de prazo, idade, valor ou percentual ("30 dias corridos", "R$ 1.412,00",
"vinte e um anos", "11%")."""

import re
import unicodedata
from collections.abc import Iterator
from dataclasses import dataclass
from decimal import Decimal

_TOKEN = re.compile(r"r\$|\d+(?:[.,/:-]\d+)*|%|\(|\)|[a-z]+")
_VALOR = re.compile(r"\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d+(?:,\d+)?")

_UNIDADES = {
    "minuto": "minuto",
    "minutos": "minuto",
    "hora": "hora",
    "horas": "hora",
    "dia": "dia",
    "dias": "dia",
    "semana": "semana",
    "semanas": "semana",
    "mes": "mês",
    "meses": "mês",
    "ano": "ano",
    "anos": "ano",
}
_PLURAL = {
    "minuto": "minutos",
    "hora": "horas",
    "dia": "dias",
    "semana": "semanas",
    "mês": "meses",
    "ano": "anos",
    "salário mínimo": "salários mínimos",
}
# "30 dias úteis" e "30 dias corridos" são prazos diferentes.
_QUALIFICADORES = {"uteis": "úteis", "corridos": "corridos"}

_EXTENSO = {
    "um": 1, "uma": 1, "dois": 2, "duas": 2, "tres": 3, "quatro": 4, "cinco": 5, "seis": 6,
    "sete": 7, "oito": 8, "nove": 9, "dez": 10, "onze": 11, "doze": 12, "treze": 13,
    "catorze": 14, "quatorze": 14, "quinze": 15, "dezesseis": 16, "dezessete": 17,
    "dezoito": 18, "dezenove": 19, "vinte": 20, "trinta": 30, "quarenta": 40,
    "cinquenta": 50, "sessenta": 60, "setenta": 70, "oitenta": 80, "noventa": 90, "cem": 100,
    "cento": 100, "duzentos": 200, "duzentas": 200, "trezentos": 300, "trezentas": 300,
    "quatrocentos": 400, "quatrocentas": 400, "quinhentos": 500, "quinhentas": 500,
    "seiscentos": 600, "seiscentas": 600, "setecentos": 700, "setecentas": 700,
    "oitocentos": 800, "oitocentas": 800, "novecentos": 900, "novecentas": 900,
}  # fmt: skip


@dataclass(frozen=True)
class Quantidade:
    valor: Decimal
    unidade: str
    qualificador: str | None = None

    def __str__(self) -> str:
        valor = f"{self.valor.normalize():f}"
        if self.unidade == "R$":
            return f"R$ {valor}"
        if self.unidade == "%":
            return f"{valor}%"
        unidade = self.unidade if self.valor == 1 else _PLURAL.get(self.unidade, self.unidade)
        return " ".join(filter(None, [valor, unidade, self.qualificador]))

    def sustentada_por(self, outra: Quantidade) -> bool:
        """Mesmo valor e unidade; o qualificador, se dito, precisa ser o mesmo."""
        return (
            self.valor == outra.valor
            and self.unidade == outra.unidade
            and self.qualificador in (None, outra.qualificador)
        )


@dataclass(frozen=True)
class Numero:
    digitos: str
    # Algarismo "1" ou palavra "um": artigo, quase sempre, quando não vem com unidade.
    por_extenso: bool
    quantidade: Quantidade | None


def sem_acento(texto: str) -> str:
    decomposto = unicodedata.normalize("NFKD", texto.lower())
    return "".join(c for c in decomposto if not unicodedata.combining(c))


def _tokens(texto: str) -> list[str]:
    return _TOKEN.findall(sem_acento(texto))


def _junta(ultimo: int, seguinte: int) -> bool:
    """ "Cento e vinte", "vinte e um": o seguinte é de ordem menor. "Trinta e sessenta" não."""
    if 100 <= ultimo < 1000 and ultimo % 100 == 0:
        return seguinte < 100
    return 20 <= ultimo < 100 and ultimo % 10 == 0 and seguinte < 10


def _grupo(tokens: list[str], j: int) -> tuple[int, int] | None:
    """Um número por extenso abaixo de mil que começa em `j`, e o índice depois dele."""
    if j >= len(tokens) or tokens[j] not in _EXTENSO:
        return None
    valor = ultimo = _EXTENSO[tokens[j]]
    j += 1
    while (
        j + 1 < len(tokens)
        and tokens[j] == "e"
        and tokens[j + 1] in _EXTENSO
        and _junta(ultimo, _EXTENSO[tokens[j + 1]])
    ):
        ultimo = _EXTENSO[tokens[j + 1]]
        valor += ultimo
        j += 2
    return valor, j


def _extenso(tokens: list[str], i: int) -> tuple[int, int] | None:
    """O número por extenso que começa em `i` ("dois mil e vinte e seis"), e o índice depois."""
    if tokens[i] == "mil":
        milhares, j = 1, i
    elif (grupo := _grupo(tokens, i)) is None:
        return None
    elif grupo[1] < len(tokens) and tokens[grupo[1]] == "mil":
        milhares, j = grupo
    else:
        return grupo
    j += 1
    resto = _grupo(tokens, j + 1) if j < len(tokens) and tokens[j] == "e" else _grupo(tokens, j)
    if resto is None:
        return milhares * 1000, j
    return milhares * 1000 + resto[0], resto[1]


def _valor(token: str) -> Decimal | None:
    if not _VALOR.fullmatch(token):
        return None
    return Decimal(token.replace(".", "").replace(",", "."))


def _unidade(tokens: list[str], j: int) -> tuple[str, str | None, int] | None:
    """A unidade que começa em `j`, o qualificador e o índice depois dela."""
    if j >= len(tokens):
        return None
    if tokens[j] == "%":
        return "%", None, j + 1
    if tokens[j : j + 2] == ["por", "cento"]:
        return "%", None, j + 2
    if tokens[j] in ("salario", "salarios") and tokens[j + 1 : j + 2] in (["minimo"], ["minimos"]):
        return "salário mínimo", None, j + 2
    unidade = _UNIDADES.get(tokens[j])
    if unidade is None:
        return None
    qualificador = _QUALIFICADORES.get(tokens[j + 1]) if j + 1 < len(tokens) else None
    return unidade, qualificador, j + (2 if qualificador else 1)


def _milhar(tokens: list[str], j: int, valor: Decimal) -> tuple[Decimal, int]:
    """'6 mil', '1,5 mil', '2 mil e 500': algarismo seguido de "mil" é um número só."""
    if j >= len(tokens) or tokens[j] != "mil":
        return valor, j
    valor, j = valor * 1000, j + 1
    if j + 1 < len(tokens) and tokens[j] == "e":
        seguinte = tokens[j + 1]
        if seguinte.isdigit() and int(seguinte) < 1000:
            return valor + int(seguinte), j + 2
        if (grupo := _grupo(tokens, j + 1)) is not None:
            return valor + grupo[0], grupo[1]
    return valor, j


def _pula_repeticao(tokens: list[str], j: int, valor: Decimal) -> int:
    """'30 (trinta) dias', '11% (onze por cento)': o parêntese que só repete o número é pulado;
    o que traz outro número fica para ser conferido."""
    if j >= len(tokens) or tokens[j] != "(":
        return j
    k = j + 1
    if k < len(tokens) and tokens[k][0].isdigit():
        repetido, k = _valor(tokens[k]), k + 1
    elif k < len(tokens) and (lido := _extenso(tokens, k)) is not None:
        repetido, k = Decimal(lido[0]), lido[1]
    else:
        return j
    if repetido != valor:
        return j
    if (achada := _unidade(tokens, k)) is not None:
        k = achada[2]
    return k + 1 if k < len(tokens) and tokens[k] == ")" else j


def numeros(texto: str) -> Iterator[Numero]:
    tokens = _tokens(texto)
    i = 0
    while i < len(tokens):
        token = tokens[i]
        moeda = token == "r$"
        if moeda:
            i += 1
            if i >= len(tokens):
                return
            token = tokens[i]
        if token[0].isdigit():
            valor = _valor(token)
            por_extenso, j = False, i + 1
            if valor is not None and (milhar := _milhar(tokens, j, valor))[1] > j:
                valor, j = milhar
            # "05" e "5", "6.000,00" e "6.000" são o mesmo número; "03/11/2026" fica com os zeros.
            if valor is None:
                digitos = re.sub(r"\D", "", token)
            else:
                digitos = f"{valor.normalize():f}".replace(".", "")
        elif (lido := _extenso(tokens, i)) is not None:
            numero, j = lido
            digitos, valor = str(numero), Decimal(numero)
            por_extenso = True
        else:
            i += 1
            continue

        quantidade = None
        if valor is not None:
            if moeda:
                quantidade = Quantidade(valor, "R$")
            else:
                depois = _pula_repeticao(tokens, j, valor)
                # "45 (quarenta e cinco) ou mais anos": o limite é do mesmo número e unidade.
                if tokens[depois : depois + 2] in (["ou", "mais"], ["ou", "menos"]):
                    depois += 2
                if (achada := _unidade(tokens, depois)) is not None:
                    unidade, qualificador, fim = achada
                    quantidade = Quantidade(valor, unidade, qualificador)
                    j = _pula_repeticao(tokens, fim, valor)
        yield Numero(digitos, por_extenso, quantidade)
        i = j
