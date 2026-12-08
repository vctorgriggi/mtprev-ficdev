"""Uma pergunta ao chatbot: máscara → modelo → barreira. O texto do modelo só chega ao cidadão
se a barreira passa; todo o resto é texto fixo, escrito aqui."""

import logging

from plataforma.acervo.manifesto import carregar_manifesto
from plataforma.agente.contratos import Consulta, Orientada, Orientador, ServicoListado
from plataforma.agente.ferramentas import trecho_citado
from plataforma.aplicacao.catalogo import carregar_catalogo
from plataforma.contratos.enums import CodigoServico
from plataforma.contratos.orientacao import (
    MAXIMO_DE_TURNOS,
    ConsultaOrientacao,
    FonteOrientacao,
    RespostaOrientacao,
    ServicoIndicado,
    SituacaoOrientacao,
    TurnoConversa,
)
from plataforma.nucleo import barreira
from plataforma.nucleo.minimizacao import mascarar

log = logging.getLogger(__name__)

SEM_BASE = (
    "Não encontrei nos documentos oficiais do MTPrev uma resposta segura para essa pergunta, e "
    "prefiro não arriscar uma informação errada. Você pode abrir uma solicitação: um servidor do "
    "MTPrev analisa e responde por escrito."
)
ANDAMENTO = (
    "Por aqui eu não consulto pedidos. Para saber em que pé está o seu, use a página Acompanhar "
    "pedido, com o protocolo e o código de acompanhamento que você recebeu ao fazer a solicitação."
)
FORA_DO_ESCOPO = (
    "Sou o assistente virtual do MTPrev, um programa de computador, e tiro dúvidas sobre os "
    "serviços do MTPrev: aposentadoria, pensão, certidões, recadastramento e afins. Sobre o que "
    "você quer saber?"
)


def montar_consulta(consulta: ConsultaOrientacao) -> Consulta:
    return Consulta(
        pergunta=mascarar(consulta.pergunta),
        historico=[
            TurnoConversa(papel=t.papel, texto=mascarar(t.texto))
            for t in consulta.historico[-MAXIMO_DE_TURNOS:]
        ],
        servicos=[
            ServicoListado(codigo=s.codigo, nome=s.nome) for s in carregar_catalogo().servicos
        ],
    )


def _servico(codigo: CodigoServico | None) -> ServicoIndicado | None:
    servico = carregar_catalogo().por_codigo(codigo) if codigo else None
    return ServicoIndicado(codigo=servico.codigo, nome=servico.nome) if servico else None


def conferir(consulta: Consulta, orientada: Orientada) -> tuple[RespostaOrientacao, list[str]]:
    """A resposta ao cidadão e os problemas que a barreira achou na do modelo."""
    o = orientada.orientacao
    servico = _servico(o.servico)
    if o.assunto == "andamento":
        return RespostaOrientacao(
            situacao=SituacaoOrientacao.ANDAMENTO, resposta=ANDAMENTO, fontes=[], servico=None
        ), []
    if o.assunto == "fora_do_escopo":
        return RespostaOrientacao(
            situacao=SituacaoOrientacao.FORA_DO_ESCOPO,
            resposta=FORA_DO_ESCOPO,
            fontes=[],
            servico=None,
        ), []

    # Só o que o cidadão escreveu: o que o "assistente" disse no histórico veio do navegador.
    base = "\n".join(
        [consulta.pergunta, *(t.texto for t in consulta.historico if t.papel == "cidadao")]
    )
    citacoes = [barreira.Citacao(f.documento_id, trecho_citado(f.trecho)) for f in o.fontes]
    problemas = barreira.verificar(o.resposta, solicitacao=base, evidencias=orientada.evidencias)
    # A mensagem traz o trecho: na segunda tentativa, o modelo precisa saber qual corrigir.
    problemas += [
        f'o trecho "{c.trecho}" não está, literalmente, no que as ferramentas devolveram de '
        f"{c.documento_id}"
        for c in citacoes
        if barreira.origem(c, orientada.evidencias) is None
    ]
    if o.resposta is None:
        problemas.append("o modelo se absteve")
    elif not citacoes:
        problemas.append("resposta sem fonte")

    manifesto = carregar_manifesto()
    fontes: list[FonteOrientacao] = []
    for c in dict.fromkeys(citacoes):
        documento = manifesto.por_id(c.documento_id)
        if documento is None:
            problemas.append(f"{c.documento_id}: não está no manifesto do acervo")
            continue
        lida = barreira.origem(c, orientada.evidencias)
        fontes.append(
            FonteOrientacao(
                documento_id=documento.identificador,
                titulo=documento.titulo,
                versao=documento.versao,
                pagina=lida.pagina if lida else None,
                secao=lida.secao if lida and lida.pagina is None else None,
                url=documento.url,
                trecho=c.trecho,
            )
        )

    if problemas or o.resposta is None:
        return RespostaOrientacao(
            situacao=SituacaoOrientacao.SEM_BASE, resposta=SEM_BASE, fontes=[], servico=servico
        ), problemas
    return RespostaOrientacao(
        situacao=SituacaoOrientacao.RESPONDIDA, resposta=o.resposta, fontes=fontes, servico=servico
    ), []


async def responder(consulta: ConsultaOrientacao, orientador: Orientador) -> RespostaOrientacao:
    mascarada = montar_consulta(consulta)
    orientada = await orientador(mascarada)
    resposta, problemas = conferir(mascarada, orientada)
    metricas = [orientada.metricas]
    # Uma citação mal copiada derrubaria a resposta inteira: o modelo tem uma chance de corrigir,
    # e a correção passa pela mesma barreira. Abstenção não se repete.
    if problemas and orientada.orientacao.resposta is not None:
        orientada = await orientador(mascarada.model_copy(update={"revisar": problemas}))
        resposta, problemas = conferir(mascarada, orientada)
        metricas.append(orientada.metricas)
    # Nada do que o cidadão escreveu vai para o log: só o desfecho e o custo.
    log.info(
        "orientacao %s em %d tentativa(s), %d problema(s) na barreira: %s",
        resposta.situacao,
        len(metricas),
        len(problemas),
        metricas,
    )
    return resposta
