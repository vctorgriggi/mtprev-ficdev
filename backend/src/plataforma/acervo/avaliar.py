"""Compara modelo de embedding e tamanho de trecho na recuperação do acervo, em memória, sem
tocar no índice: `python -m plataforma.acervo.avaliar`, no contêiner da API.

Cada pergunta é escrita como o segurado escreveria; o trecho é relevante quando contém uma das
frases-chave (e vem de um dos documentos indicados, quando a frase é genérica). Assim o
gabarito não depende de como a configuração corta os trechos."""

import asyncio
import math
from dataclasses import dataclass

from plataforma.acervo import coleta, extracao
from plataforma.acervo.curadoria import carregar_curadoria
from plataforma.acervo.embeddings import EmbutidorOpenAI
from plataforma.acervo.extracao import Pagina
from plataforma.acervo.indice import texto_para_embutir
from plataforma.acervo.manifesto import carregar_manifesto
from plataforma.acervo.trechos import Parametros, Trecho, dividir
from plataforma.contratos.acervo import DocumentoAcervo

# US$ por 1M de tokens, tabela Standard de https://developers.openai.com/api/docs/pricing,
# consultada em 2026-12-08.
PRECOS = {"text-embedding-3-small": 0.02, "text-embedding-3-large": 0.13}
CONFIGURACOES = [
    ("text-embedding-3-small", Parametros(1200, 200)),
    ("text-embedding-3-small", Parametros(800, 150)),
    ("text-embedding-3-large", Parametros(1200, 200)),
    ("text-embedding-3-large", Parametros(800, 150)),
]
PROFUNDIDADE = 10


@dataclass(frozen=True)
class Relevante:
    frase: str
    documentos: frozenset[str] = frozenset()
    # Parte do nome da seção: a Carta repete a mesma frase em fichas de serviços diferentes.
    secao: str | None = None


@dataclass(frozen=True)
class Pergunta:
    texto: str
    relevantes: tuple[Relevante, ...]


def _r(frase: str, *documentos: str, secao: str | None = None) -> Relevante:
    return Relevante(frase, frozenset(f"MTPREV-DOC-{d}" for d in documentos), secao)


PERGUNTAS = [
    Pergunta(
        "Quanto tempo o MTPrev leva para decidir um pedido de reconsideração?",
        (_r("noventa) dias para a decisão"),),
    ),
    Pergunta(
        "Tenho quantos dias para pedir reconsideração do ato da minha aposentadoria?",
        (_r("Prazo para apresentar o pedido: 15 (quinze) dias úteis"),),
    ),
    Pergunta(
        "Com que idade o servidor é obrigado a se aposentar?",
        (
            _r("compulsória ocorre aos 75"),
            _r("completar 75 (setenta e cinco) anos de idade será aposentado compulsoriamente"),
            _r("compulsoriamente, com proventos proporcionais ao tempo de contribuição, aos 75"),
            _r("Aposentadoria Compulsória Idade 75 anos"),
        ),
    ),
    Pergunta(
        "Como vejo em que pé está meu processo?",
        (_r("campo “Histórico”"), _r("Meus Processos")),
    ),
    Pergunta(
        "Quando foi o recadastramento de quem é do convênio entre MT, MS e União?",
        (_r("03 de agosto de 2026 a 11 de setembro de 2026"),),
    ),
    Pergunta(
        "Quem tem só cargo comissionado contribui para a previdência do Estado?",
        (_r("exclusivamente, de cargo em comissão"), _r("exclusivamente de cargo em comissão")),
    ),
    Pergunta(
        "Por quanto tempo o viúvo recebe a pensão por morte?",
        (
            _r("tempo de duração da pensão por morte"),
            _r("anos, para cônjuge com menos de 22"),
            _r("estabelecidos de acordo com a idade do beneficiário na data de óbito"),
        ),
    ),
    Pergunta(
        "Meu pai está de cama e não consegue fazer o censo. O que eu faço?",
        (_r("visita técnica ao hospitalizado ou acamado"), _r("Hospitalizado ou acamado")),
    ),
    Pergunta(
        "Em quanto tempo sai a pensão depois que eu fizer o pedido?",
        (
            _r("Até 30 dias corridos", "03"),
            _r("Até 30 dias corridos", "01", secao="Pensão por Morte"),
        ),
    ),
    Pergunta(
        "Quanto tempo demora a análise do pedido de aposentadoria?",
        (_r("120 dias corridos", "02", "01"),),
    ),
    Pergunta(
        "Mudei de banco. Como troco a conta onde recebo a aposentadoria?",
        (_r("atualização de seus dados bancários"),),
    ),
    Pergunta(
        "Fui agendado para a aposentadoria mas não posso ir até lá. Dá para fazer a distância?",
        (_r("procedimento remoto"), _r("Concessão da Aposentadoria Remota")),
    ),
    Pergunta(
        "Quanto é descontado de contribuição previdenciária do meu salário?",
        (_r("Base de Cálculo (R$) Alíquota (%)"),),
    ),
    Pergunta(
        "Como faço para averbar tempo de contribuição pela internet?",
        (_r("Averbação Digital"), _r("AVERBAÇÃO DE TEMPO DE CONTRIBUIÇÃO ON-LINE")),
    ),
    Pergunta(
        "De que jeitos posso fazer a prova de vida?",
        (_r("A Prova de Vida poderá ser realizada"),),
    ),
    Pergunta(
        "Sou aposentada e tenho câncer. Posso deixar de pagar imposto de renda?",
        (_r("portadores de doença grave, nos termos da lei"), _r("Portadores de doenças graves")),
    ),
    Pergunta(
        "Até que idade meu filho que faz faculdade recebe a pensão por morte?",
        (
            _r("filho não emancipado, de qualquer condição, menor de 21 (vinte e um) anos"),
            _r("Filhos não emancipados, menores de 21 anos"),
        ),
    ),
    Pergunta(
        "Que documentos levo para pedir a pensão do meu marido que faleceu?",
        (_r("certidão de óbito", "03", "35", "01"),),
    ),
    Pergunta(
        "O MTPrev é autarquia ou fundação?",
        (_r("fundação pública de direito público"),),
    ),
    Pergunta(
        "Minha filha é inválida. Ela precisa de laudo para receber a pensão?",
        (_r("laudo pericial emitido pela Coordenadoria Geral de Perícia Médica"),),
    ),
    Pergunta(
        "Qual o telefone ou WhatsApp do MTPrev?",
        (_r("3363-5300"), _r("3363.5300")),
    ),
    Pergunta(
        "Quem tem prioridade no atendimento presencial?",
        (_r("atendimento prioritário pessoas com deficiência"),),
    ),
]


def _normal(texto: str) -> str:
    return " ".join(texto.lower().split())


def relevante(pergunta: Pergunta, documento_id: str, trecho: Trecho) -> bool:
    normal = _normal(trecho.texto)
    return any(
        _normal(r.frase) in normal
        and (not r.documentos or documento_id in r.documentos)
        and (r.secao is None or r.secao in (trecho.secao or ""))
        for r in pergunta.relevantes
    )


def corpus() -> list[tuple[DocumentoAcervo, list[Pagina]]]:
    """O que `indexar` poria no índice: os documentos coletados, com a curadoria aplicada."""
    curadoria = carregar_curadoria()
    docs = []
    for doc in carregar_manifesto().documentos:
        ajuste = curadoria.de(doc.identificador)
        caminho = coleta.localizar(doc, ajuste)
        if ajuste.pendente or caminho is None:
            continue
        docs.append((doc, extracao.extrair(caminho, ajuste, extracao.leitor_local())))
    return docs


def _unitario(v: list[float]) -> list[float]:
    norma = math.sqrt(sum(x * x for x in v)) or 1.0
    return [x / norma for x in v]


@dataclass
class Resultado:
    rotulo: str
    trechos: int
    acerto_1: int = 0
    acerto_5: int = 0
    mrr: float = 0.0
    custo: float = 0.0
    errou: tuple[str, ...] = ()


async def avaliar(
    modelo: str, parametros: Parametros, docs: list[tuple[DocumentoAcervo, list[Pagina]]]
) -> Resultado:
    trechos: list[tuple[DocumentoAcervo, Trecho]] = [
        (doc, t) for doc, paginas in docs for t in dividir(paginas, parametros)
    ]
    sem_resposta = [
        p.texto for p in PERGUNTAS if not any(relevante(p, d.identificador, t) for d, t in trechos)
    ]
    if sem_resposta:
        raise SystemExit(f"gabarito quebrado, nenhum trecho relevante para: {sem_resposta}")

    embutidor = EmbutidorOpenAI(modelo)
    vetores = [
        _unitario(v) for v in await embutidor([texto_para_embutir(d, t) for d, t in trechos])
    ]
    consultas = [_unitario(v) for v in await embutidor([p.texto for p in PERGUNTAS])]

    r = Resultado(f"{modelo.removeprefix('text-embedding-3-')} {parametros}", len(trechos))
    errou = []
    for pergunta, consulta in zip(PERGUNTAS, consultas, strict=True):
        notas = [sum(a * b for a, b in zip(consulta, v, strict=True)) for v in vetores]
        ordem = sorted(range(len(trechos)), key=lambda i: -notas[i])[:PROFUNDIDADE]
        posicao = next(
            (
                n
                for n, i in enumerate(ordem, start=1)
                if relevante(pergunta, trechos[i][0].identificador, trechos[i][1])
            ),
            None,
        )
        r.acerto_1 += posicao == 1
        r.acerto_5 += posicao is not None and posicao <= 5
        r.mrr += 1 / posicao if posicao else 0.0
        if posicao is None or posicao > 5:
            errou.append(f"{pergunta.texto} ({posicao or f'>{PROFUNDIDADE}'})")
    r.mrr /= len(PERGUNTAS)
    r.custo = embutidor.tokens * PRECOS[modelo] / 1_000_000
    r.errou = tuple(errou)
    return r


async def main() -> None:
    docs = corpus()
    resultados = [await avaliar(m, p, docs) for m, p in CONFIGURACOES]
    n = len(PERGUNTAS)
    print(f"{n} perguntas, {len(docs)} documentos\n")
    print("| configuração | trechos | acerto@1 | acerto@5 | MRR@10 | US$ (corpus + perguntas) |")
    print("|---|---|---|---|---|---|")
    for r in resultados:
        print(
            f"| {r.rotulo} | {r.trechos} | {r.acerto_1}/{n} | {r.acerto_5}/{n} | "
            f"{r.mrr:.3f} | {r.custo:.4f} |"
        )
    for r in resultados:
        if r.errou:
            print(f"\n{r.rotulo}, fora dos 5 primeiros:")
            for e in r.errou:
                print(f"- {e}")


if __name__ == "__main__":
    asyncio.run(main())
