"""A barreira do relatório (RF08): "o modelo não deverá inventar números nem inferir causalidade
sem evidências". Todo número do texto precisa estar nos quadros que a minuta comenta; afirmação de
causa vira alerta para o revisor, porque os indicadores mostram o quê, nunca o porquê.

Regra pura: recebe o texto e os quadros, não fala com banco nem com modelo.
"""

import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal

from plataforma.indicadores.esquemas import Filtros, Quadro, Valor
from plataforma.nucleo.quantidades import Numero, numeros, sem_acento

_DATA_ISO = re.compile(r"^(\d{4})-(\d{2})-(\d{2})$")
# Identificador com letras e algarismos, como o hash do último lote em `versao_dados`.
_IDENTIFICADOR = re.compile(r"\b(?=[a-z]*\d)(?=\d*[a-z])[a-z0-9]{6,}\b", re.IGNORECASE)
_CAUSA = re.compile(
    r"\b(devido (a|ao|aos|as)|por causa d|em razao d|em virtude d|em decorrencia d|gracas a|"
    r"porque|causad[oa]s? por|motivad[oa]s? por|provocad[oa]s? por|"
    r"(causou|causaram|provocou|provocaram|explica|explicam|levou a|levaram a))\b"
)
# A ressalva que o prompt pede ("os dados não permitem afirmar o que explica") não é causa.
_RESSALVA = re.compile(
    r"\b(nao (permite|permitem|e possivel|ha base para|ha como|se pode|da para)|"
    r"sem (base|evidencia)s? para)\b"
)


def _digitos(valor: Decimal) -> str:
    # O mesmo formato de `quantidades.Numero.digitos`: sem ponto, sem zero à direita.
    return f"{valor.normalize():f}".replace(".", "")


def _arredondado(valor: Decimal, casas: int) -> Decimal:
    return valor.quantize(Decimal(1).scaleb(-casas), rounding=ROUND_HALF_UP)


@dataclass
class Permitidos:
    """O que o texto pode citar: os números dos quadros nas formas em que alguém os escreveria."""

    digitos: set[str] = field(default_factory=set)
    percentuais: set[Decimal] = field(default_factory=set)

    def numero(self, valor: Decimal) -> None:
        self.digitos.add(_digitos(valor))

    def taxa(self, valor: Decimal) -> None:
        # 0,6667 pode aparecer como 0,67, 66,67%, 66,7% ou 67%.
        for casas in (2, 3, 4):
            self.numero(_arredondado(valor, casas))
        for casas in (0, 1, 2):
            self.percentuais.add(_arredondado(valor * 100, casas).normalize())

    def data(self, texto: str) -> None:
        # 2026-07-01 vira "julho de 2026", "07/2026" ou "01/07/2026"; citada como veio, a data
        # ISO chega aqui como 20260701.
        achada = _DATA_ISO.match(texto)
        if achada is None:
            return
        ano, mes, dia = achada.groups()
        self.digitos.update(
            {ano, mes, str(int(mes)), f"{mes}{ano}", f"{dia}{mes}{ano}", f"{ano}{mes}{dia}"}
        )


def permitidos(quadros: Sequence[Quadro], filtros: Filtros, versao_dados: str) -> Permitidos:
    p = Permitidos()
    for quadro in quadros:
        tipos = {c.nome: c.tipo for c in quadro.colunas}
        for linha in quadro.linhas:
            for nome, valor in linha.items():
                _permitir(p, tipos.get(nome, "texto"), valor)
    for data in (filtros.de, filtros.ate):
        if data:
            p.data(data.isoformat())
    for n in numeros(_IDENTIFICADOR.sub(" ", versao_dados)):
        p.digitos.add(n.digitos)
    return p


def _permitir(p: Permitidos, tipo: str, valor: Valor) -> None:
    if valor is None:
        return
    match tipo:
        case "taxa":
            p.taxa(Decimal(str(valor)))
        case "inteiro":
            p.numero(Decimal(int(valor)))
        case "mes":
            p.data(str(valor))
        case _:
            # Texto com número dentro ("recusados_invalidos" não tem; um assunto poderia ter).
            for n in numeros(str(valor)):
                p.digitos.add(n.digitos)


def conferiveis(texto: str) -> list[Numero]:
    # "um", "uma": artigo, quase sempre. Por extenso de dois em diante é conferido.
    return [
        n
        for n in numeros(texto)
        if not (n.por_extenso and n.digitos == "1" and n.quantidade is None)
    ]


def numeros_sem_origem(texto: str, p: Permitidos) -> list[str]:
    faltam: list[str] = []
    for n in conferiveis(texto):
        if n.quantidade is not None and n.quantidade.unidade == "%":
            if n.quantidade.valor.normalize() not in p.percentuais:
                faltam.append(str(n.quantidade))
            continue
        if n.digitos not in p.digitos:
            faltam.append(str(n.quantidade) if n.quantidade else n.digitos)
    return list(dict.fromkeys(faltam))


def afirmacoes_de_causa(texto: str) -> list[str]:
    frases = re.split(r"(?<=[.!?])\s+|\n+", texto)
    return [
        f.strip()
        for f in frases
        if _CAUSA.search(sem_acento(f)) and not _RESSALVA.search(sem_acento(f))
    ]


@dataclass(frozen=True)
class Verificacao:
    # Bloqueiam a minuta do modelo.
    numeros_sem_origem: list[str]
    # Só avisam o revisor.
    causas: list[str]
    # Quantos números do texto foram conferidos contra os quadros.
    conferidos: int = 0

    @property
    def problemas(self) -> list[str]:
        return [f"Número que não está nos indicadores: {n}" for n in self.numeros_sem_origem]

    @property
    def alertas(self) -> list[str]:
        return self.problemas + [
            f"Atribui uma causa que os indicadores não mostram: “{f}”" for f in self.causas
        ]


def verificar(
    texto: str, quadros: Iterable[Quadro], filtros: Filtros, versao_dados: str
) -> Verificacao:
    p = permitidos(list(quadros), filtros, versao_dados)
    # O hash citado inteiro identifica os dados; os algarismos soltos dele não são números.
    sem_hash = texto
    for identificador in _IDENTIFICADOR.findall(versao_dados):
        sem_hash = sem_hash.replace(identificador, " ")
    return Verificacao(
        numeros_sem_origem(sem_hash, p), afirmacoes_de_causa(texto), len(conferiveis(sem_hash))
    )
