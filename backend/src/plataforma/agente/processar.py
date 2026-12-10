"""Uma passada do agente: contexto → proposta do modelo → barreira → dicionário → revisão.
O modelo propõe; quem grava e transiciona é o código."""

import logging

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from plataforma.acervo.manifesto import carregar_manifesto
from plataforma.agente.contratos import (
    ComplementacaoEnviada,
    CorrecaoPedida,
    Entrada,
    Metricas,
    Proponente,
    Proposicao,
    ServicoListado,
)
from plataforma.agente.ferramentas import (
    consultar_servico,
    trecho_citado,
    verificar_documentacao,
)
from plataforma.aplicacao import revisao
from plataforma.aplicacao.catalogo import carregar_catalogo
from plataforma.auditoria.registro import auditar
from plataforma.contratos.dicionario import (
    CampoExtraido,
    DicionarioResposta,
    FonteCitada,
    Origem,
    Pendencia,
    ResultadoProposto,
    Verificacao,
)
from plataforma.contratos.enums import SituacaoSolicitacao, TipoAtor
from plataforma.nucleo import barreira
from plataforma.nucleo.minimizacao import mascarar
from plataforma.persistencia.modelos import ArquivoModelo, SolicitacaoModelo

log = logging.getLogger(__name__)


def escrito_pelo_solicitante(solicitacao: SolicitacaoModelo) -> str:
    """Tudo o que o solicitante escreveu: o pedido e cada complementação, mascarados como o
    modelo os recebe. É a única fonte que a barreira aceita além das ferramentas."""
    return "\n".join(
        [solicitacao.protocolo, mascarar(solicitacao.texto_original)]
        + [mascarar(c.texto) for c in solicitacao.complementacoes]
    )


def montar_entrada(
    solicitacao: SolicitacaoModelo, anterior: DicionarioResposta | None = None
) -> Entrada:
    """`anterior` é o último dicionário: se o revisor o devolveu para correção, o agente recebe
    a minuta e o pedido dele, para não refazer a mesma."""
    ficha = consultar_servico(solicitacao.servico_codigo)
    devolvida = anterior.revisao if anterior else None
    correcao = (
        CorrecaoPedida(
            minuta_anterior=anterior.minuta_resposta,
            pedido_do_revisor=devolvida.justificativa or "",
        )
        if anterior and devolvida and devolvida.decisao == "em_correcao"
        else None
    )
    return Entrada(
        protocolo=solicitacao.protocolo,
        servico_escolhido=solicitacao.servico_codigo,
        canal=solicitacao.canal,
        texto_do_solicitante=mascarar(solicitacao.texto_original),
        complementacoes=[
            ComplementacaoEnviada(
                pendencias_pedidas=c.pendencias,
                texto=mascarar(c.texto),
                arquivos_enviados=len(c.arquivos),
            )
            for c in solicitacao.complementacoes
        ],
        correcao=correcao,
        ficha_do_servico=ficha.texto if ficha else None,
        servicos=[
            ServicoListado(codigo=s.codigo, nome=s.nome) for s in carregar_catalogo().servicos
        ],
    )


def _evidencias(solicitacao: SolicitacaoModelo, proposicao: Proposicao) -> list[barreira.Evidencia]:
    ficha = consultar_servico(solicitacao.servico_codigo)
    return ([ficha.evidencia()] if ficha else []) + proposicao.evidencias


def problemas_da_proposta(solicitacao: SolicitacaoModelo, proposicao: Proposicao) -> list[str]:
    """O que impede a minuta de seguir: a barreira e as fontes fora do manifesto."""
    p = proposicao.proposta
    manifesto = carregar_manifesto()
    problemas = barreira.verificar(
        p.minuta,
        solicitacao=escrito_pelo_solicitante(solicitacao),
        evidencias=_evidencias(solicitacao, proposicao),
        citacoes=[barreira.Citacao(f.documento_id, trecho_citado(f.trecho)) for f in p.fontes],
        campos=[barreira.CampoLido(c.nome, c.trecho) for c in p.campos],
    )
    return problemas + [
        f"{f.documento_id}: não está no manifesto do acervo"
        for f in p.fontes
        if manifesto.por_id(f.documento_id) is None
    ]


async def propor(
    solicitacao: SolicitacaoModelo, entrada: Entrada, proponente: Proponente
) -> tuple[Proposicao, list[Metricas]]:
    """Uma citação mal copiada derrubaria a minuta inteira: o modelo tem uma chance de corrigir,
    com o que a barreira achou, e a correção passa pela mesma barreira. Abstenção não se repete."""
    proposicao = await proponente(entrada)
    metricas = [proposicao.metricas] if proposicao.metricas else []
    problemas = problemas_da_proposta(solicitacao, proposicao)
    if problemas and proposicao.proposta.minuta is not None:
        proposicao = await proponente(entrada.model_copy(update={"revisar": problemas}))
        metricas += [proposicao.metricas] if proposicao.metricas else []
    return proposicao, metricas


def montar_dicionario(
    solicitacao: SolicitacaoModelo, proposicao: Proposicao, anexos: int
) -> DicionarioResposta:
    """Monta o dicionário de resposta (Final §9). A minuta só entra se a barreira passa."""
    p = proposicao.proposta
    evidencias = _evidencias(solicitacao, proposicao)
    manifesto = carregar_manifesto()
    problemas = problemas_da_proposta(solicitacao, proposicao)
    fontes = []
    for f in p.fontes:
        documento = manifesto.por_id(f.documento_id)
        if documento is None:
            continue
        citacao = barreira.Citacao(f.documento_id, trecho_citado(f.trecho))
        lida = barreira.origem(citacao, evidencias)
        fontes.append(
            FonteCitada(
                documento_id=documento.identificador,
                titulo=documento.titulo,
                versao=documento.versao,
                pagina=lida.pagina if lida else None,
                secao=lida.secao if lida and lida.pagina is None else None,
                trecho=trecho_citado(f.trecho),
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
    sessao: AsyncSession,
    solicitacao: SolicitacaoModelo,
    proponente: Proponente,
    tentativa: int = 1,
) -> DicionarioResposta:
    entrada = montar_entrada(solicitacao, await revisao.ultimo_dicionario(sessao, solicitacao))
    async with auditar(
        "agente.propor", ator=TipoAtor.AGENTE, protocolo=solicitacao.protocolo, tentativa=tentativa
    ) as execucao:
        execucao.entrada = entrada.model_dump(mode="json")
        proposicao, metricas = await propor(solicitacao, entrada, proponente)
        execucao.saida = proposicao.proposta.model_dump(mode="json")
        execucao.fontes = sorted({f.documento_id for f in proposicao.proposta.fontes})
        if metricas:
            execucao.modelo, execucao.versao_prompt = (
                metricas[-1].modelo,
                metricas[-1].versao_prompt,
            )
            execucao.tokens_entrada = sum(m.tokens_entrada for m in metricas)
            execucao.tokens_saida = sum(m.tokens_saida for m in metricas)
    anexos = await sessao.scalar(
        select(func.count()).where(ArquivoModelo.solicitacao_id == solicitacao.id)
    )
    dicionario = montar_dicionario(solicitacao, proposicao, anexos or 0)
    log.info("agente %s em %d tentativa(s): %s", solicitacao.protocolo, len(metricas), metricas)
    return await revisao.propor_minuta(sessao, solicitacao, dicionario)
