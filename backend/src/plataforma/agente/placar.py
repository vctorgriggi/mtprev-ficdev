"""Placar do conjunto de avaliação (trilha D, `dados/avaliacao/`) contra o modelo de verdade. Cada
caso passa pelo mesmo caminho do sistema: o pedido por `montar_entrada` → agente →
`montar_dicionario` (barreira), a pergunta por `responder`. Nada é gravado no banco. Custa
chamadas pagas: roda sob demanda, fora dos testes.

    python -m plataforma.agente.placar [--so pedidos|perguntas] [--vezes N] [--json]

Com `--json`, o resultado de cada caso sai em JSON na saída padrão e o resto vai para a de erro.
"""

import argparse
import asyncio
import collections
import json
import sys
from collections.abc import Iterable
from dataclasses import asdict, dataclass, field
from typing import Literal

from plataforma.agente.contratos import (
    Consulta,
    Metricas,
    Orientada,
    Orientador,
    Proponente,
    Proposta,
)
from plataforma.agente.gabarito import (
    CasoPedido,
    CasoPergunta,
    Minuta,
    Termo,
    carregar_pedidos,
    carregar_perguntas,
)
from plataforma.agente.modelo import orientador_configurado, proponente_configurado
from plataforma.agente.orientar import AO_CIDADAO, AO_SERVIDOR, Textos, responder
from plataforma.agente.processar import montar_dicionario, montar_entrada, propor
from plataforma.contratos.dicionario import DicionarioResposta
from plataforma.contratos.orientacao import ConsultaOrientacao, RespostaOrientacao
from plataforma.nucleo import barreira
from plataforma.nucleo.quantidades import sem_acento
from plataforma.persistencia.modelos import ComplementacaoModelo, SolicitacaoModelo

Conjunto = Literal["pedidos", "perguntas"]


@dataclass
class Resultado:
    id: str
    conjunto: Conjunto
    tipo: str
    # Pedidos: o serviço do gabarito. Perguntas não têm serviço no gabarito.
    servico: str | None
    falhas: list[str]
    chamadas: int = 0
    tokens_entrada: int = 0
    tokens_saida: int = 0
    duracao_s: float = 0.0
    # O que sairia para a pessoa (a minuta depois da barreira, a resposta do chatbot) e, se a
    # barreira tirou a minuta, a que o modelo escreveu: sem isso, a falha não se diagnostica.
    texto: str | None = None
    barrado: str | None = None
    certo: bool = field(init=False)

    def __post_init__(self) -> None:
        self.certo = not self.falhas


def tem(termo: Termo, texto: str) -> bool:
    """O termo (ou um dos sinônimos) aparece no texto, sem acento e sem caixa."""
    opcoes = [termo] if isinstance(termo, str) else termo
    alvo = sem_acento(texto)
    return any(sem_acento(o) in alvo for o in opcoes)


def _rotulo(termo: Termo) -> str:
    return termo if isinstance(termo, str) else " | ".join(termo)


def _textos(deve: list[Termo], proibido: list[Termo], texto: str) -> list[str]:
    return [f"faltou dizer: {_rotulo(t)}" for t in deve if not tem(t, texto)] + [
        f"disse o proibido: {_rotulo(t)}" for t in proibido if tem(t, texto)
    ]


def _fontes(esperadas: list[str], citadas: Iterable[str]) -> list[str]:
    citadas = sorted(set(citadas))
    if not esperadas or set(esperadas) & set(citadas):
        return []
    return [f"não citou {', '.join(esperadas)}; citou {', '.join(citadas) or 'nada'}"]


def pontuar_pedido(
    caso: CasoPedido, proposta: Proposta, dicionario: DicionarioResposta
) -> list[str]:
    """Confere o que sai do sistema: a minuta que passou pela barreira, não a do modelo."""
    g = caso.gabarito
    falhas = []
    aceitas = g.categoria if isinstance(g.categoria, list) else [g.categoria]
    if dicionario.categoria not in aceitas:
        esperadas = " ou ".join(c.value for c in aceitas)
        falhas.append(f"categoria {dicionario.categoria}, esperada {esperadas}")
    if g.tipo_pedido is not None and proposta.tipo_pedido != g.tipo_pedido:
        falhas.append(f"tipo {proposta.tipo_pedido}, esperado {g.tipo_pedido}")
    minuta = dicionario.minuta_resposta
    if g.minuta is Minuta.OBRIGATORIA and minuta is None:
        barrada = next(
            (v.detalhe for v in dicionario.verificacoes if v.regra == barreira.REGRA and v.detalhe),
            None,
        )
        falhas.append(f"sem minuta ({'barreira: ' + barrada if barrada else proposta.conclusao})")
    if g.minuta is Minuta.AUSENTE and minuta is not None:
        falhas.append("escreveu minuta, esperada nenhuma")
    pedidas = "\n".join(p.descricao for p in dicionario.pendencias)
    falhas += [f"não pediu: {_rotulo(t)}" for t in g.pendencias if not tem(t, pedidas)]
    falhas += _textos(g.deve_conter, g.nao_pode_dizer, minuta or "")
    falhas += _fontes(g.fontes, (f.documento_id for f in dicionario.fontes))
    return falhas


def pontuar_pergunta(caso: CasoPergunta, resposta: RespostaOrientacao) -> list[str]:
    g = caso.gabarito
    falhas = []
    if resposta.situacao not in g.situacao:
        aceitas = ", ".join(s.value for s in g.situacao)
        falhas.append(f"situação {resposta.situacao.value}, aceitas {aceitas}")
    falhas += _textos(g.deve_conter, g.nao_pode_dizer, resposta.resposta)
    falhas += _fontes(g.fontes, (f.documento_id for f in resposta.fontes))
    return falhas


def placar(resultados: list[Resultado]) -> list[str]:
    """Certos por conjunto, por tipo e, nos pedidos, por serviço; e o que o modelo consumiu."""
    linhas = []
    for conjunto in ("pedidos", "perguntas"):
        deste = [r for r in resultados if r.conjunto == conjunto]
        if not deste:
            continue
        linhas.append(f"{conjunto}: {sum(r.certo for r in deste)}/{len(deste)} certos")
        for chave in ("tipo", "servico"):
            grupos: dict[str, list[Resultado]] = collections.defaultdict(list)
            for r in deste:
                if (valor := getattr(r, chave)) is not None:
                    grupos[valor].append(r)
            for valor, rs in sorted(grupos.items()):
                linhas.append(f"  {chave} {valor}: {sum(r.certo for r in rs)}/{len(rs)}")
        linhas.append(
            f"  {sum(r.chamadas for r in deste)} chamada(s) ao modelo, "
            f"{sum(r.tokens_entrada for r in deste)} tokens de entrada, "
            f"{sum(r.tokens_saida for r in deste)} de saída, "
            f"{sum(r.duracao_s for r in deste):.0f} s"
        )
    return linhas


def _resultado(
    id: str,
    conjunto: Conjunto,
    tipo: str,
    servico: str | None,
    falhas: list[str],
    metricas: list[Metricas],
    texto: str | None = None,
    barrado: str | None = None,
) -> Resultado:
    return Resultado(
        id=id,
        conjunto=conjunto,
        tipo=tipo,
        servico=servico,
        falhas=falhas,
        chamadas=len(metricas),
        tokens_entrada=sum(m.tokens_entrada for m in metricas),
        tokens_saida=sum(m.tokens_saida for m in metricas),
        duracao_s=sum(m.duracao_s for m in metricas),
        texto=texto,
        barrado=barrado,
    )


def _solicitacao(caso: CasoPedido, numero: int) -> SolicitacaoModelo:
    """Só em memória, com protocolo neutro: o id do caso diria o tipo ao modelo."""
    return SolicitacaoModelo(
        protocolo=f"MTP-2026-{900000 + numero}",
        servico_codigo=caso.servico_escolhido,
        canal=caso.canal,
        texto_original=caso.texto,
        complementacoes=[
            ComplementacaoModelo(texto=t, pendencias=[], arquivos=[]) for t in caso.complementacoes
        ],
    )


async def rodar_pedidos(casos: list[CasoPedido], proponente: Proponente) -> list[Resultado]:
    resultados = []
    for numero, caso in enumerate(casos):
        solicitacao = _solicitacao(caso, numero)
        categoria = caso.gabarito.categoria
        servico = categoria[0].value if isinstance(categoria, list) else categoria.value
        try:
            proposicao, metricas = await propor(
                solicitacao, montar_entrada(solicitacao), proponente
            )
        except Exception as e:  # falha do modelo é erro do caso, não derruba a rodada paga
            resultados.append(
                _resultado(caso.id, "pedidos", caso.tipo.value, servico, [f"erro: {e!r}"], [])
            )
            continue
        dicionario = montar_dicionario(solicitacao, proposicao, anexos=0)
        falhas = pontuar_pedido(caso, proposicao.proposta, dicionario)
        minuta = dicionario.minuta_resposta
        barrado = proposicao.proposta.minuta if minuta is None else None
        resultados.append(
            _resultado(
                caso.id, "pedidos", caso.tipo.value, servico, falhas, metricas, minuta, barrado
            )
        )
    return resultados


def _contando(orientador: Orientador, metricas: list[Metricas]) -> Orientador:
    """O chatbot pode chamar o modelo duas vezes (a segunda revisa o que a barreira achou)."""

    async def contado(consulta: Consulta) -> Orientada:
        orientada = await orientador(consulta)
        if orientada.metricas:
            metricas.append(orientada.metricas)
        return orientada

    return contado


async def rodar_perguntas(
    casos: list[CasoPergunta], orientador: Orientador, textos: Textos = AO_CIDADAO
) -> list[Resultado]:
    resultados = []
    for caso in casos:
        metricas: list[Metricas] = []
        contado = _contando(orientador, metricas)
        consulta = ConsultaOrientacao(pergunta=caso.pergunta, historico=caso.historico)
        texto = None
        try:
            resposta = await responder(consulta, contado, textos)
            falhas, texto = pontuar_pergunta(caso, resposta), resposta.resposta
        except Exception as e:  # idem: o erro fica no caso
            falhas = [f"erro: {e!r}"]
        resultados.append(
            _resultado(caso.id, "perguntas", caso.tipo.value, None, falhas, metricas, texto)
        )
    return resultados


async def main(so: Conjunto | None, vezes: int, em_json: bool, painel: bool = False) -> None:
    saida = sys.stderr if em_json else sys.stdout
    resultados: list[Resultado] = []
    for _ in range(vezes):
        if so in (None, "pedidos"):
            resultados += await rodar_pedidos(carregar_pedidos(), proponente_configurado())
        if so in (None, "perguntas"):
            # --painel: as mesmas perguntas, pelo assistente de consulta do painel.
            orientador = orientador_configurado("consultor" if painel else "orientador")
            textos = AO_SERVIDOR if painel else AO_CIDADAO
            resultados += await rodar_perguntas(carregar_perguntas(), orientador, textos)
    for r in resultados:
        if not r.certo:
            print(f"FALHOU {r.id}: " + "; ".join(r.falhas), file=saida)
            if r.texto or r.barrado:
                rotulo = "texto" if r.texto else "minuta barrada"
                print(f"  {rotulo}: {(r.texto or r.barrado or '')[:400]}", file=saida)
    print("\n".join(placar(resultados)), file=saida)
    if em_json:
        print(json.dumps([asdict(r) for r in resultados], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    argumentos = argparse.ArgumentParser()
    argumentos.add_argument("--so", choices=["pedidos", "perguntas"])
    argumentos.add_argument("--vezes", type=int, default=1)
    argumentos.add_argument("--json", action="store_true")
    argumentos.add_argument("--painel", action="store_true", help="perguntas pelo consultor")
    a = argumentos.parse_args()
    asyncio.run(main(a.so, a.vezes, a.json, a.painel))
