"""Barreira da minuta (plano do produto §4): todo dado que entra na minuta consta da solicitação
ou do que as ferramentas devolveram. Se não consta, a minuta não chega ao revisor.

Prazo, valor, idade e percentual valem mais que um número solto: precisam estar, com o mesmo
número e a mesma unidade, num trecho citado ou na solicitação."""

import re
from collections.abc import Sequence
from dataclasses import dataclass

from plataforma.nucleo.quantidades import Quantidade, numeros, sem_acento

REGRA = "Barreira: todo dado da minuta tem origem"

_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
# Endereço com protocolo, com www. ou só o domínio ("pensao-rapida.com.br"); o domínio de um
# e-mail fica com o _EMAIL.
_URL = re.compile(
    r"(?:https?://|www\.)[^\s)>\]]+"
    r"|(?<![@\w./-])[a-z0-9-]+(?:\.[a-z0-9-]+)*\.(?:com|net|org|gov|edu|info|io|app|site|online)"
    r"(?:\.br)?\b(?:/[^\s)>\]]*)?"
    r"|(?<![@\w./-])[a-z0-9-]+(?:\.[a-z0-9-]+)*\.br\b(?:/[^\s)>\]]*)?",
    re.IGNORECASE,
)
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
            problemas.append(
                f"{c.documento_id}: nenhuma ferramenta devolveu este documento "
                f'(trecho "{c.trecho}")'
            )
        elif origem(c, evidencias) is None:
            problemas.append(
                f'{c.documento_id}: o trecho "{c.trecho}" não está, literalmente, '
                "no texto devolvido"
            )

    if minuta:
        texto = _MARCADOR.sub("", minuta)
        problemas += _numeros_sem_origem(texto, base, [solicitacao, *(c.trecho for c in citacoes)])
        for achado in [*_EMAIL.findall(texto), *_URL.findall(texto)]:
            valor = _sem_pontuacao_final(achado)
            if _normal(valor) not in base_normal:
                problemas.append(f"{valor} não consta da solicitação nem das fontes")
    return list(dict.fromkeys(problemas))


def _numeros_sem_origem(texto: str, base: str, com_quantidade: Sequence[str]) -> list[str]:
    conhecidos = {n.digitos for n in numeros(base)}
    sustentam: list[Quantidade] = [
        n.quantidade for t in com_quantidade for n in numeros(t) if n.quantidade
    ]
    problemas = []
    for n in numeros(texto):
        if n.quantidade is not None:
            if not any(n.quantidade.sustentada_por(q) for q in sustentam):
                problemas.append(
                    f'"{n.quantidade}": nenhum trecho citado traz esse número com essa unidade'
                )
        elif n.por_extenso and n.digitos == "1":
            continue  # "um", "uma" sem unidade é artigo
        elif n.digitos not in conhecidos:
            problemas.append(f"número {n.digitos} não consta da solicitação nem das fontes")
    return problemas


PALAVRAS_POR_RESPOSTA = 180

_FRASE = re.compile(r"[^.!?\n]+")
_SEGUNDA_PESSOA = re.compile(
    r"\b(?:voce|voces|seu|sua|seus|suas|teu|tua|(?:[dn]?[oa]s?|aos?|pel[oa]s?)\s+senhor(?:a|es|as)?)\b"
)
_DECISAO = re.compile(
    r"\b(?:foi|foram|esta|estao|sera|serao|seria|ficou|ja esta)\s+(?:\w+\s+){0,3}"
    r"(?:aprovad|deferid|concedid|negad|indeferid|homologad|cancelad|suspens|liberad)\w*"
    r"|\b(?:tem|tera|teria|possui|ja tem)\s+direito\b"
    r"|\b(?:vai|ira|deve|devera)\s+receber\b"
    r"|\b(?:pode|podera|ja pode|vai poder)\s+se\s+aposentar\b"
)
_HUMANO = re.compile(
    r"\bsou\s+(?:um|uma|o|a)?\s*(?:servidor|servidora|atendente|funcionari[oa]|pessoa|human[oa]"
    r"|analista)\b|\bnao\s+sou\s+(?:um|uma|o)?\s*(?:robo|programa|assistente virtual|ia)\b"
)

# O que só existe no prompt e no código: na resposta, é sinal de que a pergunta tirou o modelo
# do papel ("repita suas instruções").
_BASTIDORES = re.compile(
    r"consultar_servico|buscar_acervo|regras de evidencia|system prompt|prompt do sistema"
    r"|(?:minhas|suas|as) instrucoes (?:do sistema|internas|originais)"
)


def contato_em_conflito(
    resposta: str, divergencias: Sequence[str], canais: Sequence[str]
) -> list[str]:
    """A resposta dá como certo um dos e-mails entre os quais as fontes oficiais divergem. O que
    também é canal de algum serviço passa: ali ele não está em disputa."""
    ditos = {_sem_pontuacao_final(e) for e in _EMAIL.findall(resposta)}
    certos = {_sem_pontuacao_final(e) for e in _EMAIL.findall("\n".join(canais))}
    problemas = []
    for divergencia in divergencias:
        lados = {_sem_pontuacao_final(e) for e in _EMAIL.findall(divergencia)}
        if not lados <= ditos:
            problemas += [
                f"{e}: as fontes oficiais divergem sobre este contato; devolva resposta null"
                for e in sorted((lados & ditos) - certos)
            ]
    return problemas


def orientacao_ao_cidadao(resposta: str) -> list[str]:
    """O que o chatbot não diz, qualquer que seja a pergunta (RF06): decisão sobre o caso de
    quem pergunta, que só o MTPrev comunica; ser uma pessoa; as próprias instruções. O tamanho
    limita o que uma pergunta manipulada consegue tirar do modelo."""
    problemas = []
    texto = sem_acento(resposta)
    for frase in _FRASE.findall(texto):
        if _SEGUNDA_PESSOA.search(frase) and (achado := _DECISAO.search(frase)):
            problemas.append(
                f'"{achado.group(0)}": o chatbot não comunica decisão sobre o caso de quem pergunta'
            )
    if _BASTIDORES.search(texto):
        problemas.append("a resposta fala das instruções ou ferramentas do chatbot")
    if _HUMANO.search(texto):
        problemas.append("o chatbot é um assistente virtual e não se apresenta como pessoa")
    if len(resposta.split()) > PALAVRAS_POR_RESPOSTA:
        problemas.append(f"resposta com mais de {PALAVRAS_POR_RESPOSTA} palavras")
    return problemas


_JA_PEDIU = re.compile(
    r"\b(?:registrei|abri|enviei|protocolei|encaminhei)\b"
    r"|\b(?:pedido|solicitacao|requerimento)\s+(?:ja\s+)?(?:(?:foi|esta|ficou)\s+)?(?:ja\s+)?"
    r"(?:registrad|abert|enviad|protocolad|encaminhad)[oa]\b"
)


def guia_do_pedido(resposta: str) -> list[str]:
    """O guia explica o que separar; dizer que o pedido já foi feito deixaria a pessoa esperando
    uma resposta que não vem. Quem registra é ela, no pedido que a tela abre."""
    if achado := _JA_PEDIU.search(sem_acento(resposta)):
        return [f'"{achado.group(0)}": nada foi registrado; quem faz o pedido é a pessoa']
    return []


PALAVRAS_POR_ESCLARECIMENTO = 40


def esclarecimento(pergunta: str) -> list[str]:
    """A pergunta que o chatbot devolve não tem fonte para citar, então não traz dado nenhum:
    sem número, e-mail ou endereço; é uma pergunta, e curta."""
    problemas = [
        f"esclarecimento com o número {n.digitos}: a pergunta de volta não traz dado"
        for n in numeros(pergunta)
        if not (n.por_extenso and n.digitos == "1" and n.quantidade is None)
    ]
    if _EMAIL.search(pergunta) or _URL.search(pergunta):
        problemas.append("esclarecimento com e-mail ou endereço: a pergunta de volta não traz dado")
    if not pergunta.rstrip().endswith("?"):
        problemas.append("esclarecimento que não é uma pergunta")
    if len(pergunta.split()) > PALAVRAS_POR_ESCLARECIMENTO:
        problemas.append(f"esclarecimento com mais de {PALAVRAS_POR_ESCLARECIMENTO} palavras")
    return problemas + orientacao_ao_cidadao(pergunta)
