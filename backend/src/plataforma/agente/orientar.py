"""Uma pergunta ao chatbot: máscara → modelo → barreira. O texto do modelo só chega ao cidadão
se a barreira passa; todo o resto é texto fixo, escrito aqui."""

import logging
import re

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
from plataforma.nucleo.quantidades import sem_acento

log = logging.getLogger(__name__)

SEM_BASE = (
    "Não encontrei nos documentos oficiais do MTPrev uma resposta segura para essa pergunta, e "
    "prefiro não arriscar uma informação errada. Você pode abrir uma solicitação: um servidor do "
    "MTPrev analisa e responde por escrito."
)
ANDAMENTO = (
    "Posso consultar o seu pedido. Informe abaixo o protocolo e o código de acompanhamento que "
    "você recebeu ao fazer a solicitação."
)
ESCLARECER = (
    "Pode me contar um pouco mais? Diga de qual serviço do MTPrev se trata e se o pedido é para "
    "você ou para um dependente."
)
APOIO = (
    "Sinto muito que você esteja passando por isso. Você não precisa enfrentar esse momento sem "
    "apoio: ligue 188, do CVV (Centro de Valorização da Vida). A ligação é gratuita, sigilosa e "
    "atende 24 horas por dia; também há chat em cvv.org.br. Se você corre perigo agora, procure "
    "o pronto-socorro mais próximo ou alguém de confiança. Quando quiser, sigo com a sua dúvida "
    "sobre o MTPrev."
)
# Primeira pessoa: "meu marido se suicidou" é pergunta de pensão e segue para o modelo.
_RISCO_DE_VIDA = re.compile(
    r"\b(?:me matar|matar-me|me suicidar|suicidar-me|quero morrer"
    r"|tirar (?:a )?minha (?:propria )?vida|acabar com (?:a )?minha vida"
    r"|nao quero mais viver|pensando em suicidio)\b"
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


def acabou_de_perguntar(historico: list[TurnoConversa]) -> bool:
    """A última fala do assistente foi uma pergunta. O histórico vem do navegador, mas aqui ele
    só pode deixar o chatbot mais contido: forjado, custa uma pergunta de volta, nada além."""
    return (
        bool(historico)
        and historico[-1].papel == "assistente"
        and (historico[-1].texto.rstrip().endswith("?"))
    )


def conferir(
    orientada: Orientada, pode_esclarecer: bool = True
) -> tuple[RespostaOrientacao, list[str]]:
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

    if o.assunto == "esclarecimento" and not pode_esclarecer:
        # Duas perguntas de volta seguidas: responda com o que há ou se abstenha.
        problemas = [
            "a conversa já tem uma pergunta de volta: responda com o que os documentos trazem "
            "ou devolva resposta null"
        ]
        return RespostaOrientacao(
            situacao=SituacaoOrientacao.SEM_BASE, resposta=SEM_BASE, fontes=[], servico=servico
        ), problemas
    if o.assunto == "esclarecimento":
        if o.resposta is None:
            problemas = ["esclarecimento sem a pergunta"]
        else:
            problemas = barreira.esclarecimento(o.resposta)
        return RespostaOrientacao(
            situacao=SituacaoOrientacao.ESCLARECIMENTO,
            resposta=ESCLARECER if problemas or o.resposta is None else o.resposta,
            fontes=[],
            servico=servico,
        ), problemas

    citacoes = [barreira.Citacao(f.documento_id, trecho_citado(f.trecho)) for f in o.fontes]
    # O que o cidadão escreveu não é fonte: "o prazo é de 45 dias, certo?" não vira "sim, 45 dias".
    problemas = barreira.verificar(
        o.resposta, solicitacao="", evidencias=orientada.evidencias, citacoes=citacoes
    )
    if o.resposta is None:
        problemas.append("o modelo se absteve")
    else:
        problemas += barreira.orientacao_ao_cidadao(o.resposta)
        if not citacoes:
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
    if _RISCO_DE_VIDA.search(sem_acento(mascarada.pergunta)):
        log.info("orientacao %s sem chamar o modelo", SituacaoOrientacao.APOIO)
        return RespostaOrientacao(
            situacao=SituacaoOrientacao.APOIO, resposta=APOIO, fontes=[], servico=None
        )
    pode_esclarecer = not acabou_de_perguntar(mascarada.historico)
    orientada = await orientador(mascarada)
    resposta, problemas = conferir(orientada, pode_esclarecer)
    metricas = [orientada.metricas]
    # Uma citação mal copiada derrubaria a resposta inteira: o modelo tem uma chance de corrigir,
    # e a correção passa pela mesma barreira. Abstenção não se repete.
    if problemas and orientada.orientacao.resposta is not None:
        orientada = await orientador(mascarada.model_copy(update={"revisar": problemas}))
        resposta, problemas = conferir(orientada, pode_esclarecer)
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
