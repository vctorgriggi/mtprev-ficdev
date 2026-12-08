"""Barreira da minuta (plano do produto §4): todo dado que entra na minuta consta da solicitação
ou do que as ferramentas devolveram. Se não consta, a minuta não chega ao revisor."""

import re
from collections.abc import Sequence
from dataclasses import dataclass

REGRA = "Barreira: todo dado da minuta tem origem"

# Número com separadores: prazo, data, telefone, artigo de lei, valor.
_NUMERO = re.compile(r"\d+(?:[.,/:-]\d+)*")
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_URL = re.compile(r"(?:https?://|www\.)[^\s)>\]]+")
# "1. " ou "2) " no começo da linha é marcador de lista, não dado.
_MARCADOR = re.compile(r"^\s*\d+[.)]\s", re.MULTILINE)


@dataclass(frozen=True)
class Evidencia:
    """Texto que uma ferramenta devolveu, com os documentos do acervo de onde ele vem."""

    texto: str
    documentos: frozenset[str] = frozenset()
    # Onde o trecho está no documento, quando a evidência veio da busca no acervo.
    pagina: int | None = None
    secao: str | None = None


@dataclass(frozen=True)
class Citacao:
    documento_id: str
    trecho: str


@dataclass(frozen=True)
class CampoLido:
    nome: str
    trecho: str


def _normal(texto: str) -> str:
    return " ".join(texto.lower().split())


def _numeros(texto: str) -> set[str]:
    return {re.sub(r"\D", "", n) for n in _NUMERO.findall(texto)}


def _sem_pontuacao_final(valor: str) -> str:
    return valor.rstrip(".,;:")


def origem(citacao: Citacao, evidencias: Sequence[Evidencia]) -> Evidencia | None:
    """A evidência do documento citado que contém o trecho, literal a menos de espaços."""
    trecho = _normal(citacao.trecho)
    return next(
        (
            e
            for e in evidencias
            if citacao.documento_id in e.documentos and trecho in _normal(e.texto)
        ),
        None,
    )


def verificar(
    minuta: str | None,
    *,
    solicitacao: str,
    evidencias: Sequence[Evidencia],
    citacoes: Sequence[Citacao] = (),
    campos: Sequence[CampoLido] = (),
) -> list[str]:
    """Os problemas encontrados; lista vazia é minuta liberada para revisão."""
    problemas: list[str] = []
    base = "\n".join([solicitacao, *(e.texto for e in evidencias)])
    base_normal = _normal(base)

    for campo in campos:
        if _normal(campo.trecho) not in _normal(solicitacao):
            problemas.append(f"campo {campo.nome}: o trecho não está no texto do solicitante")

    for c in citacoes:
        if not any(c.documento_id in e.documentos for e in evidencias):
            problemas.append(f"{c.documento_id}: nenhuma ferramenta devolveu este documento")
        elif origem(c, evidencias) is None:
            problemas.append(f"{c.documento_id}: o trecho citado não está no texto devolvido")

    if minuta:
        texto = _MARCADOR.sub("", minuta)
        for numero in sorted(_numeros(texto) - _numeros(base)):
            problemas.append(f"número {numero} não consta da solicitação nem das fontes")
        for achado in [*_EMAIL.findall(texto), *_URL.findall(texto)]:
            valor = _sem_pontuacao_final(achado)
            if _normal(valor) not in base_normal:
                problemas.append(f"{valor} não consta da solicitação nem das fontes")
    return problemas
