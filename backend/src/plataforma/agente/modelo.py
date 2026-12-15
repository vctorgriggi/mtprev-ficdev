"""O proponente de verdade: um agente Agno com a OpenAI. O resto do agente não depende disto."""

import hashlib
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from functools import lru_cache
from typing import Any

from agno.agent import Agent
from agno.models.openai import OpenAIResponses
from agno.run.base import RunStatus
from pydantic import BaseModel

from plataforma.acervo.embeddings import embutidor_configurado
from plataforma.acervo.indice import Buscador, buscador_do_acervo
from plataforma.agente.contratos import (
    ANOTAR_CHAMADA,
    ChamadaFerramenta,
    Consulta,
    Entrada,
    Metricas,
    Orientacao,
    Orientada,
    Orientador,
    Proponente,
    Proposicao,
    Proposta,
)
from plataforma.agente.ferramentas import consultar_servico as ficha_do_servico
from plataforma.agente.ferramentas import resultado_da_busca
from plataforma.config import Esforco, configuracao
from plataforma.contratos.enums import CodigoServico
from plataforma.nucleo.barreira import Evidencia


class FalhaDoModelo(Exception):
    pass


@lru_cache
def instrucoes(nome: str) -> str:
    return (configuracao().dominio_dir / "prompts" / f"{nome}.md").read_text(encoding="utf-8")


def chave_da_openai() -> str:
    cfg = configuracao()
    if cfg.openai_api_key is None:
        raise RuntimeError("OPENAI_API_KEY não configurada")
    return cfg.openai_api_key.get_secret_value()


@contextmanager
def _anotar(
    chamadas: list[ChamadaFerramenta] | None,
    evidencias: list[Evidencia],
    nome: str,
    **argumentos: str,
) -> Iterator[list[Evidencia]]:
    """Anota a chamada com as fontes que ela devolveu, dê certo ou não. A ferramenta põe as suas
    evidências na lista que recebe: as chamadas correm em paralelo, e o que entra em `evidencias`
    enquanto uma roda pode ser de outra."""
    minhas: list[Evidencia] = []
    inicio = datetime.now(UTC)
    erro = None
    try:
        yield minhas
    except Exception as excecao:
        erro = f"{type(excecao).__name__}: {excecao}"
        raise
    finally:
        evidencias.extend(minhas)
        if chamadas is not None:
            fontes = {d for e in minhas for d in e.documentos}
            chamada = ChamadaFerramenta(
                nome, argumentos, inicio, datetime.now(UTC), sorted(fontes), erro
            )
            chamadas.append(chamada)
            if (anotar := ANOTAR_CHAMADA.get()) is not None:
                anotar(chamada)


def ferramentas(
    evidencias: list[Evidencia],
    buscador: Buscador | None,
    chamadas: list[ChamadaFerramenta] | None = None,
) -> list[Callable[..., Any]]:
    """As ferramentas do modelo. Tudo o que elas devolvem vai para `evidencias`, a base da
    barreira; cada chamada vai para `chamadas`, a base da auditoria."""

    def consultar_servico(codigo: str) -> str:
        """Ficha oficial de um serviço do MTPrev: quem pode pedir, documentos, como pedir,
        prazo, canais e os documentos do acervo de onde a ficha vem.

        Args:
            codigo: código do serviço, de MTP01 a MTP10.
        """
        with _anotar(chamadas, evidencias, "consultar_servico", codigo=codigo) as minhas:
            try:
                ficha = ficha_do_servico(CodigoServico(codigo.strip().upper()))
            except ValueError:
                ficha = None
            if ficha is None:
                return f"Não há serviço com o código {codigo}."
            minhas.append(ficha.evidencia())
            return ficha.texto

    if buscador is None:
        return [consultar_servico]

    async def buscar_acervo(pergunta: str) -> str:
        """Trechos dos documentos oficiais do MTPrev (leis, portarias, cartilhas, fichas,
        perguntas frequentes) mais próximos da pergunta. Cada trecho vem com o documento de
        onde saiu, o lugar nele e a versão.

        Args:
            pergunta: o que procurar, numa frase curta e específica.
        """
        with _anotar(chamadas, evidencias, "buscar_acervo", pergunta=pergunta) as minhas:
            texto, achadas = resultado_da_busca(await buscador(pergunta))
            minhas.extend(achadas)
            return texto

    return [consultar_servico, buscar_acervo]


async def executar[T: BaseModel](
    *,
    modelo: str,
    esforco: Esforco | None,
    instrucoes: str,
    ferramentas: list[Callable[..., Any]],
    esquema: type[T],
    mensagem: str,
) -> tuple[T, Metricas]:
    agente = Agent(
        model=OpenAIResponses(
            id=modelo,
            api_key=chave_da_openai(),
            # Não guardar a conversa na OpenAI: cada execução manda o contexto inteiro.
            store=False,
            reasoning_effort=esforco,
            timeout=configuracao().tempo_limite_modelo_s,
        ),
        instructions=instrucoes,
        tools=ferramentas,
        tool_call_limit=4,
        output_schema=esquema,
        telemetry=False,
    )
    inicio = time.monotonic()
    execucao = await agente.arun(mensagem)
    duracao = time.monotonic() - inicio
    if execucao.status is not RunStatus.completed or not isinstance(execucao.content, esquema):
        raise FalhaDoModelo(f"execução {execucao.status}: saída fora do esquema")
    m = execucao.metrics
    return execucao.content, Metricas(
        modelo=modelo,
        esforco=esforco,
        duracao_s=round(duracao, 2),
        tokens_entrada=m.input_tokens if m else 0,
        tokens_cache=m.cache_read_tokens if m else 0,
        tokens_saida=m.output_tokens if m else 0,
        tokens_raciocinio=m.reasoning_tokens if m else 0,
        versao_prompt=hashlib.sha256(instrucoes.encode()).hexdigest()[:12],
    )


def criar_proponente(
    modelo: str, esforco: Esforco | None = None, buscador: Buscador | None = None
) -> Proponente:
    chave_da_openai()

    async def propor(entrada: Entrada) -> Proposicao:
        evidencias: list[Evidencia] = []
        chamadas: list[ChamadaFerramenta] = []
        proposta, metricas = await executar(
            modelo=modelo,
            esforco=esforco,
            instrucoes=instrucoes("agente"),
            ferramentas=ferramentas(evidencias, buscador, chamadas),
            esquema=Proposta,
            mensagem=entrada.model_dump_json(indent=2),
        )
        return Proposicao(
            proposta=proposta, evidencias=evidencias, metricas=metricas, chamadas=chamadas
        )

    return propor


def proponente_configurado() -> Proponente:
    cfg = configuracao()
    buscador = buscador_do_acervo(embutidor_configurado())
    return criar_proponente(cfg.modelo_agente, cfg.esforco_agente, buscador)


def criar_orientador(
    modelo: str,
    esforco: Esforco | None = None,
    buscador: Buscador | None = None,
    prompt: str = "orientador",
) -> Orientador:
    """`prompt`: "orientador" responde ao cidadão; "consultor", ao servidor no painel."""
    chave_da_openai()

    async def orientar(consulta: Consulta) -> Orientada:
        evidencias: list[Evidencia] = []
        orientacao, metricas = await executar(
            modelo=modelo,
            esforco=esforco,
            instrucoes=instrucoes(prompt),
            ferramentas=ferramentas(evidencias, buscador),
            esquema=Orientacao,
            mensagem=consulta.model_dump_json(indent=2),
        )
        return Orientada(orientacao=orientacao, evidencias=evidencias, metricas=metricas)

    return orientar


def orientador_configurado(prompt: str = "orientador") -> Orientador:
    cfg = configuracao()
    buscador = buscador_do_acervo(embutidor_configurado())
    return criar_orientador(cfg.modelo_agente, cfg.esforco_agente, buscador, prompt)
