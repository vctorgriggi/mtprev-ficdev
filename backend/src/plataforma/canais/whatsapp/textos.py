"""O que o canal escreve. No WhatsApp não há tela: links e instruções vão no próprio texto, e
`*assim*` é negrito."""

from plataforma.agente.orientar import ESCLARECER, FORA_DO_ESCOPO, SEM_BASE, Textos
from plataforma.api.esquemas import AndamentoPublico
from plataforma.aplicacao.fala import MotivoDaFala
from plataforma.contratos.anexos import MotivoRecusa
from plataforma.contratos.enums import Canal, EtapaPublica
from plataforma.contratos.orientacao import RespostaOrientacao, SituacaoOrientacao

LIMITE = 4000  # o WhatsApp corta perto de 4096 caracteres

AVISO = (
    "⚠️ *Atenção: este número é um teste.* Este é um assistente de inteligência artificial "
    "feito como projeto do FIC_DEV, programa em parceria com a UNEMAT. *Não é o atendimento "
    "oficial do MTPrev* e nenhum serviço é realizado aqui: nenhum pedido é aberto nem "
    "analisado de verdade.\n"
    "*Não envie documentos oficiais nem dados pessoais* (CPF, RG, matrícula, endereço, "
    "laudos). Para testar, use só os dados fictícios da demonstração."
)
BOAS_VINDAS = (
    "Olá! Sou o assistente virtual de demonstração do MTPrev, um programa de computador. "
    "Pode *escrever ou mandar áudio*. Posso:\n"
    "• tirar dúvidas sobre aposentadoria, pensão, certidões e recadastramento;\n"
    "• guiar você num pedido: diga o que precisa, e eu explico quem pode pedir e o que separar;\n"
    "• consultar um pedido: mande o *protocolo* e o *código de acompanhamento*, por exemplo "
    "MTP-2026-000123 ABCD-EF23;\n"
    "• receber áudio ou documento para um pedido que está esperando complementação.\n"
    "Não peça CPF nem senha a ninguém por aqui. Para apagar esta conversa, escreva *SAIR*."
)
ANDAMENTO = (
    "Para consultar o seu pedido, mande numa mensagem o *protocolo* e o *código de "
    "acompanhamento* que você recebeu, por exemplo: MTP-2026-000123 ABCD-EF23."
)
SAIU = "Pronto: apaguei esta conversa e não vou mais te avisar de pedidos. Até logo!"
SO_TEXTO = "Por aqui eu entendo texto, áudio e documento (PDF, DOCX, XLSX, CSV ou JSON)."
LONGA = "A mensagem ficou longa demais para mim. Pode resumir?"
SEM_OUVIDO = "Não consegui ouvir o seu áudio agora. Pode escrever, ou tentar de novo daqui a pouco?"
FALA_RECUSADA = {
    MotivoDaFala.INVALIDO: "Não consegui abrir esse áudio. Pode gravar de novo ou escrever?",
    MotivoDaFala.LONGO: "O áudio passou de 2 minutos. Pode mandar um mais curto?",
    MotivoDaFala.SEM_FALA: "Não entendi o que foi dito nesse áudio. Pode gravar de novo?",
}
MUITAS = "Recebi muitas mensagens deste número em pouco tempo. Tente de novo em alguns minutos."
INDISPONIVEL = "O assistente está indisponível agora. Tente de novo em alguns minutos."
NAO_CONFERE = "O protocolo e o código não conferem. Confira os dois e mande de novo."
TRAVADO = "Foram muitas tentativas com esse protocolo. Espere uns 15 minutos e tente de novo."
SEM_PROTOCOLO = (
    "Para enviar arquivos a um pedido, mande primeiro o *protocolo* e o *código de "
    "acompanhamento* dele, por exemplo: MTP-2026-000123 ABCD-EF23."
)
NAO_ESPERA = (
    "Esse pedido não está esperando complementação, então não posso juntar arquivos a ele "
    "agora. Se precisar, abra um pedido novo pelo site."
)
SEM_ANEXOS = "Não há arquivos esperando envio. Mande o áudio ou o documento primeiro."
FALHA_MIDIA = "Não consegui baixar esse arquivo. Pode mandar de novo?"
COMPLEMENTADO = (
    "Enviei os arquivos ao MTPrev. O pedido voltou para análise, e eu aviso aqui quando a "
    "resposta sair."
)

_RECUSA = {
    MotivoRecusa.FORMATO_NAO_ACEITO: (
        "o formato não é aceito (só PDF, DOCX, XLSX, CSV, JSON e áudio)"
    ),
    MotivoRecusa.EXTENSAO_NAO_CONFERE: "o conteúdo não corresponde à extensão do arquivo",
    MotivoRecusa.VAZIO: "o arquivo está vazio",
    MotivoRecusa.GRANDE_DEMAIS: "o arquivo passa de 10 MB",
    MotivoRecusa.CORROMPIDO: "o arquivo está corrompido",
    MotivoRecusa.PROTEGIDO_POR_SENHA: "o arquivo está protegido por senha",
    MotivoRecusa.MUITOS_ARQUIVOS: "já há arquivos demais neste envio",
}

_ETAPA = {
    EtapaPublica.PROTOCOLADO: "Protocolado",
    EtapaPublica.EM_ANALISE: "Em análise",
    EtapaPublica.AGUARDANDO_COMPLEMENTACAO: "Aguardando complementação",
    EtapaPublica.RESPONDIDO: "Respondido",
}


def ao_whatsapp(site: str) -> Textos:
    """Os textos fixos do chatbot, trocando os que mandam para um formulário da tela."""
    return Textos(
        sem_base=f"{SEM_BASE} Para abrir, acesse {site}/solicitar.",
        andamento=ANDAMENTO,
        pedido=(
            "Separou tudo? O pedido se faz pelo site, no link abaixo. Se faltar algum documento, "
            "dá para enviar assim mesmo. Informe este número lá, e eu mando aqui o link para "
            "acompanhar. Se ficou alguma dúvida, pode perguntar, por texto ou por áudio."
        ),
        pedido_sem_servico=(
            "Vamos fazer o pedido juntos. Conte o que você precisa, por texto ou por áudio, e eu "
            f"digo o que separar. Se já sabe qual é o serviço, o pedido se faz em {site}/solicitar."
        ),
        esclarecer=ESCLARECER,
        fora_do_escopo=FORA_DO_ESCOPO,
    )


def ouvi(falado: str) -> str:
    return cortar(f"🎤 Entendi: _{' '.join(falado.split())}_")


def cortar(texto: str) -> str:
    return texto if len(texto) <= LIMITE else texto[: LIMITE - 1] + "…"


def orientacao(resposta: RespostaOrientacao, site: str) -> str:
    partes = [resposta.resposta]
    if resposta.fontes:
        # Vários trechos do mesmo documento viram uma linha só: aqui não se mostra o trecho.
        linhas: list[str] = []
        for f in resposta.fontes:
            pagina = f", p. {f.pagina}" if f.pagina else ""
            if (linha := f"• {f.titulo}{pagina}: {f.url}") not in linhas:
                linhas.append(linha)
        partes.append("*Com base em*\n" + "\n".join(linhas))
    if resposta.servico is not None and resposta.situacao is SituacaoOrientacao.PEDIDO:
        partes.append(f"*Fazer o pedido*: {site}/solicitar?servico={resposta.servico.codigo}")
    elif resposta.servico is not None:
        partes.append(f"*{resposta.servico.nome}*: {site}/servicos/{resposta.servico.codigo}")
    return cortar("\n\n".join(partes))


def andamento(a: AndamentoPublico, site: str) -> str:
    partes = [f"*Pedido {a.protocolo}*\nEtapa: {_ETAPA[a.etapa]}"]
    if a.etapa is EtapaPublica.AGUARDANDO_COMPLEMENTACAO:
        if a.pendencias:
            partes.append("O MTPrev precisa de:\n" + "\n".join(f"• {p}" for p in a.pendencias))
        partes.append(
            "Pode mandar aqui os áudios e documentos, um por mensagem. Quando terminar, "
            "escreva *PRONTO* para eu enviar tudo ao MTPrev."
        )
    elif a.etapa is EtapaPublica.RESPONDIDO:
        partes.append(f"A resposta está disponível em {site}/acompanhar.")
    else:
        partes.append(
            "Vou te avisar aqui quando a resposta sair. Para não receber o aviso, escreva *SAIR*."
        )
    return cortar("\n\n".join(partes))


def _onde_ver(protocolo: str, canal: Canal, site: str) -> str:
    if canal is Canal.AREA_SEGURADO:
        return f"{site}/minha-area/pedidos/{protocolo}"
    return f"{site}/acompanhar"


def abertura(protocolo: str, servico: str, canal: Canal, codigo: str | None, site: str) -> str:
    link = _onde_ver(protocolo, canal, site)
    linhas = [f"Recebemos o pedido *{protocolo}*.", f"Serviço: {servico}"]
    if codigo is not None:
        linhas.append(f"Código de acompanhamento: {codigo}")
        # Depois do `#` o navegador não manda nada ao servidor: o código não fica em log.
        link += f"#protocolo={protocolo}&codigo={codigo}"
    return "\n\n".join(
        [
            "*MTPrev, demonstração do FIC_DEV.* Este número é um teste, não o atendimento oficial.",
            "\n".join(linhas),
            f"Para ver o requerimento: {link}",
            "Usamos o seu número só para avisar do andamento deste pedido. Não foi você que pediu, "
            "ou não quer os avisos? Escreva *SAIR*.",
        ]
    )


def complementacao_pedida(protocolo: str, canal: Canal, site: str) -> str:
    return (
        f"O MTPrev precisa de mais informações para responder ao pedido *{protocolo}*. Para ver o "
        f"que falta e responder, acesse {_onde_ver(protocolo, canal, site)}."
    )


def anexo_recebido(nome: str, total: int) -> str:
    return (
        f"Recebi {nome} ({total} arquivo(s) até agora). Mande mais, se tiver, ou escreva "
        "*PRONTO* para enviar ao MTPrev."
    )


def anexo_recusado(nome: str, motivo: MotivoRecusa) -> str:
    return f"Não aceitei {nome}: {_RECUSA[motivo]}."


def aviso(protocolo: str, canal: Canal, site: str) -> str:
    if canal is Canal.AREA_SEGURADO:
        onde = _onde_ver(protocolo, canal, site)
        return f"A resposta do seu pedido *{protocolo}* saiu. Para ler, acesse {onde}."
    return (
        f"A resposta do seu pedido *{protocolo}* saiu. Para ler, acesse {site}/acompanhar com o "
        "protocolo e o código de acompanhamento."
    )
