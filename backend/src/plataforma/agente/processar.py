"""Uma passada do agente: contexto → proposta do modelo → barreira → dicionário → revisão.
O modelo propõe; quem grava e transiciona é o código."""

import logging

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from plataforma.acervo.manifesto import carregar_manifesto
from plataforma.agente.contratos import Entrada, Proponente, Proposicao, ServicoListado
from plataforma.agente.ferramentas import consultar_servico, verificar_documentacao
from plataforma.aplicacao import revisao
from plataforma.aplicacao.catalogo import carregar_catalogo
from plataforma.contratos.dicionario import (
    CampoExtraido,
    DicionarioResposta,
    FonteCitada,
    Origem,
    Pendencia,
    ResultadoProposto,
    Verificacao,
)
from plataforma.contratos.enums import SituacaoSolicitacao
from plataforma.nucleo import barreira
from plataforma.persistencia.modelos import ArquivoModelo, SolicitacaoModelo

log = logging.getLogger(__name__)


def montar_entrada(solicitacao: SolicitacaoModelo) -> Entrada:
    ficha = consultar_servico(solicitacao.servico_codigo)
    return Entrada(
        protocolo=solicitacao.protocolo,
        servico_escolhido=solicitacao.servico_codigo,
        canal=solicitacao.canal,
        texto_do_solicitante=solicitacao.texto_original,
        ficha_do_servico=ficha.texto if ficha else None,
        servicos=[
            ServicoListado(codigo=s.codigo, nome=s.nome) for s in carregar_catalogo().servicos
        ],
    )


def _trecho(texto: str) -> str:
    # O modelo copia a linha de lista da ficha com o hífen, que não é do documento.
    return texto.strip().removeprefix("- ").strip()


def montar_dicionario(
    solicitacao: SolicitacaoModelo, proposicao: Proposicao, anexos: int
) -> DicionarioResposta:
    """Monta o dicionário de resposta (Final §9). A minuta só entra se a barreira passa."""
    p = proposicao.proposta
    ficha = consultar_servico(solicitacao.servico_codigo)
    evidencias = [ficha.evidencia()] if ficha else []
    evidencias += proposicao.evidencias
    manifesto = carregar_manifesto()

    problemas = barreira.verificar(
        p.minuta,
        solicitacao=f"{solicitacao.protocolo}\n{solicitacao.texto_original}",
        evidencias=evidencias,
        citacoes=[barreira.Citacao(f.documento_id, _trecho(f.trecho)) for f in p.fontes],
        campos=[barreira.CampoLido(c.nome, c.trecho) for c in p.campos],
    )
    fontes = []
    for f in p.fontes:
        documento = manifesto.por_id(f.documento_id)
        if documento is None:
            problemas.append(f"{f.documento_id}: não está no manifesto do acervo")
            continue
        lida = barreira.origem(barreira.Citacao(f.documento_id, _trecho(f.trecho)), evidencias)
        fontes.append(
            FonteCitada(
                documento_id=documento.identificador,
                titulo=documento.titulo,
                versao=documento.versao,
                pagina=lida.pagina if lida else None,
                secao=lida.secao if lida and lida.pagina is None else None,
                trecho=_trecho(f.trecho),
            )
        )

    verificacoes = verificar_documentacao(solicitacao.servico_codigo, anexos)
    if p.categoria != solicitacao.servico_codigo:
        verificacoes.append(
            Verificacao(
                regra="Serviço escolhido pelo solicitante",
                resultado="inconclusivo",
                detalhe=f"escolheu {solicitacao.servico_codigo}; o texto parece {p.categoria}",
            )
        )
    if p.minuta is None:
        verificacoes.append(
            Verificacao(regra="Base para responder", resultado="falhou", detalhe=p.conclusao)
        )
    verificacoes.append(
        Verificacao(
            regra=barreira.REGRA,
            resultado="falhou" if problemas else "ok",
            detalhe="; ".join(problemas),
        )
    )

    return DicionarioResposta(
        protocolo=solicitacao.protocolo,
        categoria=p.categoria,
        dados_extraidos={
            c.nome: CampoExtraido(
                valor=c.valor, origem=Origem(tipo="texto_solicitacao", trecho=c.trecho)
            )
            for c in p.campos
        },
        verificacoes=verificacoes,
        fontes=fontes,
        pendencias=[Pendencia(descricao=d) for d in p.pendencias],
        resultado_proposto=ResultadoProposto(conclusao=p.conclusao, fundamentos=p.fundamentos),
        minuta_resposta=None if problemas else p.minuta,
        situacao=SituacaoSolicitacao.AGUARDANDO_REVISAO,
    )


async def processar(
    sessao: AsyncSession, solicitacao: SolicitacaoModelo, proponente: Proponente
) -> DicionarioResposta:
    entrada = montar_entrada(solicitacao)
    proposicao = await proponente(entrada)
    anexos = await sessao.scalar(
        select(func.count()).where(ArquivoModelo.solicitacao_id == solicitacao.id)
    )
    dicionario = montar_dicionario(solicitacao, proposicao, anexos or 0)
    log.info("agente %s: %s", solicitacao.protocolo, proposicao.metricas)
    return await revisao.propor_minuta(sessao, solicitacao, dicionario)
