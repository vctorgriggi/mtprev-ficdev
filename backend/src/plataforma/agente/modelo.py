"""O proponente de verdade: um agente Agno com a OpenAI. O resto do agente não depende disto."""

import time
from functools import lru_cache

from agno.agent import Agent
from agno.models.openai import OpenAIResponses
from agno.run.base import RunStatus

from plataforma.acervo.embeddings import embutidor_configurado
from plataforma.acervo.indice import Buscador, buscador_do_acervo
from plataforma.agente.contratos import Entrada, Metricas, Proponente, Proposicao, Proposta
from plataforma.agente.ferramentas import consultar_servico as ficha_do_servico
from plataforma.agente.ferramentas import resultado_da_busca
from plataforma.config import Esforco, configuracao
from plataforma.contratos.enums import CodigoServico
from plataforma.nucleo.barreira import Evidencia


class FalhaDoModelo(Exception):
    pass


@lru_cache
def _instrucoes() -> str:
    return (configuracao().dominio_dir / "prompts" / "agente.md").read_text(encoding="utf-8")


def criar_proponente(
    modelo: str, esforco: Esforco | None = None, buscador: Buscador | None = None
) -> Proponente:
    cfg = configuracao()
    if cfg.openai_api_key is None:
        raise RuntimeError("OPENAI_API_KEY não configurada")
    chave = cfg.openai_api_key.get_secret_value()

    async def propor(entrada: Entrada) -> Proposicao:
        evidencias: list[Evidencia] = []

        def consultar_servico(codigo: str) -> str:
            """Ficha oficial de um serviço do MTPrev: quem pode pedir, documentos, como pedir,
            prazo, canais e os documentos do acervo de onde a ficha vem.

            Args:
                codigo: código do serviço, de MTP01 a MTP10.
            """
            try:
                ficha = ficha_do_servico(CodigoServico(codigo.strip().upper()))
            except ValueError:
                ficha = None
            if ficha is None:
                return f"Não há serviço com o código {codigo}."
            evidencias.append(ficha.evidencia())
            return ficha.texto

        async def buscar_acervo(pergunta: str) -> str:
            """Trechos dos documentos oficiais do MTPrev (leis, portarias, cartilhas, fichas,
            perguntas frequentes) mais próximos da pergunta. Cada trecho vem com o documento de
            onde saiu, o lugar nele e a versão.

            Args:
                pergunta: o que procurar, numa frase curta e específica.
            """
            assert buscador is not None  # só vira ferramenta quando há buscador
            texto, achadas = resultado_da_busca(await buscador(pergunta))
            evidencias.extend(achadas)
            return texto

        agente = Agent(
            model=OpenAIResponses(
                id=modelo,
                api_key=chave,
                # Não guardar a conversa na OpenAI: cada execução manda o contexto inteiro.
                store=False,
                reasoning_effort=esforco,
            ),
            instructions=_instrucoes(),
            tools=[consultar_servico, buscar_acervo] if buscador else [consultar_servico],
            tool_call_limit=4,
            output_schema=Proposta,
            telemetry=False,
        )
        inicio = time.monotonic()
        execucao = await agente.arun(entrada.model_dump_json(indent=2))
        duracao = time.monotonic() - inicio
        if execucao.status is not RunStatus.completed or not isinstance(execucao.content, Proposta):
            raise FalhaDoModelo(f"execução {execucao.status}: saída fora do esquema")
        m = execucao.metrics
        return Proposicao(
            proposta=execucao.content,
            evidencias=evidencias,
            metricas=Metricas(
                modelo=modelo,
                esforco=esforco,
                duracao_s=round(duracao, 2),
                tokens_entrada=m.input_tokens if m else 0,
                tokens_cache=m.cache_read_tokens if m else 0,
                tokens_saida=m.output_tokens if m else 0,
                tokens_raciocinio=m.reasoning_tokens if m else 0,
            ),
        )

    return propor


def proponente_configurado() -> Proponente:
    cfg = configuracao()
    buscador = buscador_do_acervo(embutidor_configurado())
    return criar_proponente(cfg.modelo_agente, cfg.esforco_agente, buscador)
