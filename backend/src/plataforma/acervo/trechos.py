"""Divisão em trechos. Um trecho nunca atravessa página nem seção, para a citação apontar um
lugar só; dentro dela, junta frases até o tamanho e repete o fim do anterior no começo do
próximo, para a ideia cortada no limite aparecer inteira em algum trecho."""

import re
from dataclasses import dataclass

from plataforma.acervo.extracao import Pagina

_FIM_DE_FRASE = re.compile(r"(?<=[.;:!?])\s+")


@dataclass(frozen=True)
class Parametros:
    tamanho: int = 1200
    sobreposicao: int = 200

    def __post_init__(self) -> None:
        if not 0 <= self.sobreposicao < self.tamanho:
            raise ValueError("a sobreposição precisa ser menor que o tamanho")

    def __str__(self) -> str:
        return f"{self.tamanho}/{self.sobreposicao}"


@dataclass(frozen=True)
class Trecho:
    ordem: int
    pagina: int | None
    secao: str | None
    texto: str


def _pedacos(texto: str, tamanho: int) -> list[str]:
    """Linhas; a linha maior que o tamanho cai em frases, e a frase maior, em palavras."""
    pedacos: list[str] = []
    for linha in texto.splitlines():
        for frase in _FIM_DE_FRASE.split(linha) if len(linha) > tamanho else [linha]:
            if len(frase) <= tamanho:
                pedacos.append(frase)
                continue
            atual = ""
            for palavra in frase.split(" "):
                if atual and len(atual) + 1 + len(palavra) > tamanho:
                    pedacos.append(atual)
                    atual = ""
                atual = f"{atual} {palavra}" if atual else palavra
            pedacos.append(atual)
    return [p for p in pedacos if p.strip()]


def _janelas(pedacos: list[str], p: Parametros) -> list[str]:
    janelas: list[str] = []
    inicio = 0
    while inicio < len(pedacos):
        fim, tamanho = inicio, 0
        while fim < len(pedacos) and (
            fim == inicio or tamanho + 1 + len(pedacos[fim]) <= p.tamanho
        ):
            tamanho += len(pedacos[fim]) + (1 if fim > inicio else 0)
            fim += 1
        janelas.append("\n".join(pedacos[inicio:fim]))
        if fim == len(pedacos):
            break
        recuo, repetido = fim, 0
        while recuo - 1 > inicio and repetido + len(pedacos[recuo - 1]) <= p.sobreposicao:
            recuo -= 1
            repetido += len(pedacos[recuo]) + 1
        inicio = recuo
    return janelas


def dividir(paginas: list[Pagina], parametros: Parametros) -> list[Trecho]:
    trechos: list[Trecho] = []
    for pagina in paginas:
        for texto in _janelas(_pedacos(pagina.texto, parametros.tamanho), parametros):
            trechos.append(Trecho(len(trechos), pagina.numero, pagina.secao, texto))
    return trechos
