"""Uma pergunta ao chatbot: máscara → modelo → barreira. O texto do modelo só chega ao cidadão
se a barreira passa; todo o resto é texto fixo, escrito aqui."""

import logging
import re
from dataclasses import dataclass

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
from plataforma.contratos.servico import ServicoCatalogo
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
PEDIDO = (
    "Quando quiser, comece o pedido aqui mesmo: eu levo você passo a passo. Se faltar algum "
    "documento, dá para enviar assim mesmo, e o MTPrev pede depois. Se ficou alguma dúvida, pode "
    "perguntar antes."
)
PEDIDO_SEM_SERVICO = (
    "Vamos fazer o pedido juntos. Conte o que você precisa, e eu digo o que separar. Se já sabe "
    "qual é o serviço, comece agora: você o escolhe no primeiro passo."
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


@dataclass(frozen=True)
class Textos:
    """O que se diz quando o texto do modelo não sai: um jogo para o cidadão, outro para o
    servidor no painel."""

    sem_base: str
    andamento: str
    pedido: str  # fecha o guia do pedido; sozinho, quando não há guia
    pedido_sem_servico: str
    esclarecer: str
    fora_do_escopo: str
    guia_o_pedido: bool = True  # o painel não registra pedido: lá só se diz isso


AO_CIDADAO = Textos(
    sem_base=SEM_BASE,
    andamento=ANDAMENTO,
    pedido=PEDIDO,
    pedido_sem_servico=PEDIDO_SEM_SERVICO,
    esclarecer=ESCLARECER,
    fora_do_escopo=FORA_DO_ESCOPO,
)
_PEDIDO_AO_SERVIDOR = (
    "Não registro pedidos: quem pede é o cidadão, pelo site, pela conversa do site ou pela "
    "área do segurado. Posso tirar dúvidas sobre o serviço."
)
AO_SERVIDOR = Textos(
    sem_base=(
        "Não encontrei nos documentos do acervo uma resposta segura para essa pergunta. Confira "
        "a legislação ou consulte a equipe responsável pelo serviço."
    ),
    andamento=(
        "Não vejo pedidos, cadastros nem processos. Para a situação de um pedido, abra a ficha "
        "dele em Solicitações."
    ),
    pedido=_PEDIDO_AO_SERVIDOR,
    pedido_sem_servico=_PEDIDO_AO_SERVIDOR,
    guia_o_pedido=False,
    esclarecer=(
        "Pode detalhar? Diga de qual serviço se trata e quem pede: segurado, dependente ou "
        "ex-servidor."
    ),
    fora_do_escopo=(
        "Sou o assistente de consulta do painel, um programa de computador. Respondo dúvidas "
        "sobre as regras e os procedimentos dos serviços do MTPrev, com base nos documentos do "
        "acervo."
    ),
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


def guia_do_catalogo(servico: ServicoCatalogo) -> str:
    """O que separar antes de pedir, como a ficha oficial escreve: entra quando o guia do modelo
    não passa na barreira, e quem quer pedir nunca fica sem orientação."""
    partes = [f"Vamos ao pedido de {servico.nome}."]
    if servico.quem_pode:
        partes.append(f"Quem pode pedir: {servico.quem_pode}")
    if servico.documentos:
        partes.append("Separe:\n" + "\n".join(f"- {d}" for d in servico.documentos))
    if servico.prazo:
        partes.append(f"Prazo de resposta: {servico.prazo}")
    return "\n\n".join(partes)


def _conferir_texto(orientada: Orientada) -> tuple[list[FonteOrientacao], list[str]]:
    """As fontes do que o modelo escreveu e os problemas que a barreira achou."""
    o = orientada.orientacao
    citacoes = [barreira.Citacao(f.documento_id, trecho_citado(f.trecho)) for f in o.fontes]
    # O que o cidadão escreveu não é fonte: "o prazo é de 45 dias, certo?" não vira "sim, 45 dias".
    problemas = barreira.verificar(
        o.resposta, solicitacao="", evidencias=orientada.evidencias, citacoes=citacoes
    )
    if o.resposta is None:
        problemas.append("o modelo se absteve")
    else:
        problemas += barreira.orientacao_ao_cidadao(o.resposta)
        servicos = carregar_catalogo().servicos
        problemas += barreira.contato_em_conflito(
            o.resposta,
            [d for s in servicos for d in s.divergencias],
            [c for s in servicos for c in s.canais],
        )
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
    return fontes, problemas


def _guiar_pedido(
    orientada: Orientada, servico: ServicoIndicado | None, textos: Textos
) -> tuple[RespostaOrientacao, list[str]]:
    """O modelo explica o que separar; quem registra é o cidadão, no pedido que a tela abre."""
    fontes: list[FonteOrientacao] = []
    problemas: list[str] = []
    ficha = carregar_catalogo().por_codigo(servico.codigo) if servico else None
    if ficha is None:
        resposta = textos.pedido_sem_servico
    elif not textos.guia_o_pedido:
        resposta = textos.pedido
    else:
        fontes, problemas = _conferir_texto(orientada)
        guia = orientada.orientacao.resposta
        problemas += barreira.guia_do_pedido(guia or "")
        if problemas or guia is None:
            fontes, guia = [], guia_do_catalogo(ficha)
        resposta = f"{guia}\n\n{textos.pedido}"
    return RespostaOrientacao(
        situacao=SituacaoOrientacao.PEDIDO, resposta=resposta, fontes=fontes, servico=servico
    ), problemas


def conferir(
    orientada: Orientada, pode_esclarecer: bool = True, textos: Textos = AO_CIDADAO
) -> tuple[RespostaOrientacao, list[str]]:
    """A resposta ao cidadão e os problemas que a barreira achou na do modelo."""
    o = orientada.orientacao
    servico = _servico(o.servico)
    if o.assunto == "andamento":
        return RespostaOrientacao(
            situacao=SituacaoOrientacao.ANDAMENTO,
            resposta=textos.andamento,
            fontes=[],
            servico=None,
        ), []
    if o.assunto == "pedido":
        return _guiar_pedido(orientada, servico, textos)
    if o.assunto == "fora_do_escopo":
        return RespostaOrientacao(
            situacao=SituacaoOrientacao.FORA_DO_ESCOPO,
            resposta=textos.fora_do_escopo,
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
            situacao=SituacaoOrientacao.SEM_BASE,
            resposta=textos.sem_base,
            fontes=[],
            servico=servico,
        ), problemas
    if o.assunto == "esclarecimento":
        if o.resposta is None:
            problemas = ["esclarecimento sem a pergunta"]
        else:
            problemas = barreira.esclarecimento(o.resposta)
        return RespostaOrientacao(
            situacao=SituacaoOrientacao.ESCLARECIMENTO,
            resposta=textos.esclarecer if problemas or o.resposta is None else o.resposta,
            fontes=[],
            servico=servico,
        ), problemas

    fontes, problemas = _conferir_texto(orientada)
    if problemas or o.resposta is None:
        return RespostaOrientacao(
            situacao=SituacaoOrientacao.SEM_BASE,
            resposta=textos.sem_base,
            fontes=[],
            servico=servico,
        ), problemas
    return RespostaOrientacao(
        situacao=SituacaoOrientacao.RESPONDIDA, resposta=o.resposta, fontes=fontes, servico=servico
    ), []


async def responder(
    consulta: ConsultaOrientacao, orientador: Orientador, textos: Textos = AO_CIDADAO
) -> RespostaOrientacao:
    mascarada = montar_consulta(consulta)
    if _RISCO_DE_VIDA.search(sem_acento(mascarada.pergunta)):
        log.info("orientacao %s sem chamar o modelo", SituacaoOrientacao.APOIO)
        return RespostaOrientacao(
            situacao=SituacaoOrientacao.APOIO, resposta=APOIO, fontes=[], servico=None
        )
    pode_esclarecer = not acabou_de_perguntar(mascarada.historico)
    orientada = await orientador(mascarada)
    resposta, problemas = conferir(orientada, pode_esclarecer, textos)
    metricas = [orientada.metricas]
    # Uma citação mal copiada derrubaria a resposta inteira: o modelo tem uma chance de corrigir,
    # e a correção passa pela mesma barreira. Abstenção não se repete.
    if problemas and orientada.orientacao.resposta is not None:
        orientada = await orientador(mascarada.model_copy(update={"revisar": problemas}))
        resposta, problemas = conferir(orientada, pode_esclarecer, textos)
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
