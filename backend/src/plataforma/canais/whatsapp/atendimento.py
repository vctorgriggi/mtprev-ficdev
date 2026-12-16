"""O atendimento de uma mensagem do WhatsApp, no worker: o mesmo chatbot do site, a consulta de
pedido com protocolo e código, e a complementação por áudio e documento. O áudio que não é de
uma complementação é uma pergunta falada: vira texto e segue como a escrita.

O canal não ganha poder nenhum que o site não tenha. A orientação passa pela mesma máscara e pela
mesma barreira (`agente.orientar.responder`); o pedido só aparece com protocolo e código, com a
mesma trava de tentativas; o arquivo passa pela mesma validação e entra pela mesma complementação.
Nunca se procura pedido pelo número de telefone."""

import asyncio
import logging
import re
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from sqlalchemy.orm.exc import StaleDataError

from plataforma.agente.contratos import Orientador
from plataforma.agente.orientar import responder
from plataforma.api.cota import Cota
from plataforma.api.fila import Fila
from plataforma.api.rotas.solicitacoes import montar_andamento
from plataforma.aplicacao import anexos, limites, revisao, solicitacoes
from plataforma.aplicacao.catalogo import carregar_catalogo
from plataforma.aplicacao.fala import FalaRecusada, entender
from plataforma.armazenamento import Armazenamento
from plataforma.auditoria.registro import auditar
from plataforma.canais.whatsapp import textos
from plataforma.canais.whatsapp.config import ConfigWhatsApp
from plataforma.canais.whatsapp.evolution import Evolution
from plataforma.canais.whatsapp.memoria import Abertura, Memoria, hash_do_numero
from plataforma.canais.whatsapp.mensagens import MensagemRecebida, TipoMensagem
from plataforma.config import configuracao
from plataforma.contratos.anexos import MotivoRecusa
from plataforma.contratos.enums import EtapaPublica, SituacaoSolicitacao, TipoAtor
from plataforma.contratos.orientacao import PERGUNTA_MAXIMA, ConsultaOrientacao
from plataforma.ingestao.audio import TranscritorAudio
from plataforma.nucleo.minimizacao import mascarar
from plataforma.nucleo.quantidades import sem_acento

log = logging.getLogger(__name__)

# O código de acompanhamento não usa 0, O, 1 nem I (`solicitacoes.gerar_codigo`).
_PROTOCOLO_E_CODIGO = re.compile(
    r"\b(MTP-\d{4}-\d{6,})\b.*?\b([A-HJ-NP-Z2-9]{4})-?([A-HJ-NP-Z2-9]{4})\b", re.DOTALL
)
_SAUDACOES = {"oi", "ola", "bom dia", "boa tarde", "boa noite", "menu", "ajuda", "inicio"}
_SAIR = {"sair", "parar", "pare", "cancelar"}
_PRONTO = {"pronto", "enviar", "terminei"}


@dataclass
class Dependencias:
    sessoes: async_sessionmaker[AsyncSession]
    evolution: Evolution
    memoria: Memoria
    fila: Fila
    armazenamento: Armazenamento
    orientador: Orientador | None
    cota: Cota
    cfg: ConfigWhatsApp
    transcritor: TranscritorAudio | None = None


def _comando(texto: str) -> str:
    return sem_acento(texto).strip().lower().strip("!.?, ")


async def atender(msg: MensagemRecebida, d: Dependencias) -> str:
    """Responde a mensagem e devolve o desfecho, para o log e para os testes."""
    numero = hash_do_numero(msg.jid)
    if not await d.cota.consumir(f"whatsapp:{numero}"):
        await d.evolution.enviar_texto(msg.jid, textos.MUITAS)
        return "cota"
    # O aviso de que o número é um teste vem antes de tudo, numa mensagem só dele.
    if await d.memoria.primeiro_contato(msg.jid):
        await d.evolution.enviar_texto(msg.jid, textos.AVISO)
    if msg.tipo is TipoMensagem.AUDIO and not await _espera_arquivo(msg.jid, d):
        if (falado := await _ouvir(msg, d)) is None:
            return "audio_nao_entendido"
        # Daqui em diante o áudio é uma mensagem escrita: pergunta, saudação ou SAIR.
        msg = msg.model_copy(update={"tipo": TipoMensagem.TEXTO, "texto": falado})
    comando = _comando(msg.texto)
    saudacao = msg.tipo is TipoMensagem.TEXTO and comando in _SAUDACOES
    if msg.tipo is TipoMensagem.TEXTO and comando in _SAIR:
        await d.memoria.esquecer(msg.jid)
        await d.evolution.enviar_texto(msg.jid, textos.SAIU)
        return "saiu"
    if msg.tipo in (TipoMensagem.AUDIO, TipoMensagem.DOCUMENTO):
        return await _receber_arquivo(msg, d)
    if msg.tipo is TipoMensagem.OUTRO or not msg.texto.strip():
        await d.evolution.enviar_texto(msg.jid, textos.SO_TEXTO)
        return "nao_suportado"
    if comando in _PRONTO:
        return await _complementar(msg.jid, d)
    if casou := _PROTOCOLO_E_CODIGO.search(msg.texto.upper()):
        protocolo, codigo = casou[1], f"{casou[2]}-{casou[3]}"
        return await _andamento(msg.jid, protocolo, codigo, d)
    if saudacao and not await d.memoria.historico(msg.jid):
        await d.evolution.enviar_texto(msg.jid, textos.BOAS_VINDAS)
        return "boas_vindas"
    return await _orientar(msg.jid, msg.texto.strip(), d)


async def _espera_arquivo(jid: str, d: Dependencias) -> bool:
    """Com um pedido conferido que espera complementação, o áudio é parte da resposta a ele."""
    protocolo = await d.memoria.protocolo(jid)
    if protocolo is None:
        return False
    async with d.sessoes() as sessao:
        return await _esperando(sessao, protocolo)


async def _ouvir(msg: MensagemRecebida, d: Dependencias) -> str | None:
    """O que a pessoa falou, repetido a ela: se a transcrição errou, ela vê antes da resposta."""
    if d.transcritor is None:
        await d.evolution.enviar_texto(msg.jid, textos.SEM_OUVIDO)
        return None
    assert msg.midia is not None
    try:
        conteudo = await d.evolution.baixar_midia(msg.midia)
        falado = await entender("audio-whatsapp.ogg", conteudo, d.transcritor)
    except FalaRecusada as recusa:
        await d.evolution.enviar_texto(msg.jid, textos.FALA_RECUSADA[recusa.motivo])
        return None
    except Exception:
        # Evolution ou transcrição fora do ar: a pessoa recebe o aviso, o log guarda a causa.
        log.exception("whatsapp: falha ao ouvir o áudio")
        await d.evolution.enviar_texto(msg.jid, textos.SEM_OUVIDO)
        return None
    await d.evolution.enviar_texto(msg.jid, textos.ouvi(mascarar(falado)))
    return falado


async def _orientar(jid: str, pergunta: str, d: Dependencias) -> str:
    if len(pergunta) > PERGUNTA_MAXIMA:
        await d.evolution.enviar_texto(jid, textos.LONGA)
        return "longa"
    if d.orientador is None:
        await d.evolution.enviar_texto(jid, textos.INDISPONIVEL)
        return "indisponivel"
    consulta = ConsultaOrientacao(pergunta=pergunta, historico=await d.memoria.historico(jid))
    try:
        resposta = await responder(
            consulta, d.orientador, textos.ao_whatsapp(d.cfg.whatsapp_url_site)
        )
    except Exception:
        # Modelo, rede ou busca fora do ar: a pessoa recebe o aviso, o log guarda a causa.
        log.exception("whatsapp: falha ao orientar")
        await d.evolution.enviar_texto(jid, textos.INDISPONIVEL)
        return "indisponivel"
    await d.evolution.enviar_texto(jid, textos.orientacao(resposta, d.cfg.whatsapp_url_site))
    await d.memoria.lembrar(jid, pergunta, resposta.resposta)
    return str(resposta.situacao)


async def _andamento(jid: str, protocolo: str, codigo: str, d: Dependencias) -> str:
    async with d.sessoes() as sessao:
        try:
            solicitacao = await solicitacoes.consultar_andamento(sessao, protocolo, codigo)
        except limites.MuitasTentativas:
            await d.evolution.enviar_texto(jid, textos.TRAVADO)
            return "travado"
        if solicitacao is None:
            await d.evolution.enviar_texto(jid, textos.NAO_CONFERE)
            return "nao_confere"
        andamento = await montar_andamento(sessao, solicitacao)
    await d.memoria.conferiu(jid, protocolo)
    if andamento.etapa is not EtapaPublica.RESPONDIDO:
        await d.memoria.pedir_aviso(protocolo, jid)
    await d.evolution.enviar_texto(jid, textos.andamento(andamento, d.cfg.whatsapp_url_site))
    return "andamento"


async def _esperando(sessao: AsyncSession, protocolo: str | None) -> bool:
    if protocolo is None:
        return False
    solicitacao = await solicitacoes.buscar(sessao, protocolo)
    return (
        solicitacao is not None
        and solicitacao.situacao is SituacaoSolicitacao.AGUARDANDO_COMPLEMENTACAO
    )


async def _receber_arquivo(msg: MensagemRecebida, d: Dependencias) -> str:
    """Guarda o arquivo e espera o PRONTO: no WhatsApp cada arquivo é uma mensagem, e o pedido
    sai da complementação no primeiro envio; juntar antes evita perder o segundo arquivo."""
    protocolo = await d.memoria.protocolo(msg.jid)
    if protocolo is None:
        await d.evolution.enviar_texto(msg.jid, textos.SEM_PROTOCOLO)
        return "sem_protocolo"
    async with d.sessoes() as sessao:
        if not await _esperando(sessao, protocolo):
            await d.evolution.enviar_texto(msg.jid, textos.NAO_ESPERA)
            return "nao_espera"
    assert msg.midia is not None
    padrao = "audio-whatsapp.ogg" if msg.tipo is TipoMensagem.AUDIO else "documento"
    nome = anexos.nome_seguro(msg.nome_arquivo or padrao)
    cfg = configuracao()
    if len((await d.memoria.anexos(msg.jid))[0]) >= cfg.anexos_por_solicitacao:
        await d.evolution.enviar_texto(
            msg.jid, textos.anexo_recusado(nome, MotivoRecusa.MUITOS_ARQUIVOS)
        )
        return "recusado"
    try:
        conteudo = await d.evolution.baixar_midia(msg.midia)
    except Exception:
        log.exception("whatsapp: falha ao baixar a mídia")
        await d.evolution.enviar_texto(msg.jid, textos.FALHA_MIDIA)
        return "falha_midia"
    try:
        anexo = await asyncio.to_thread(anexos.validar, nome, conteudo, cfg.anexo_max_bytes)
    except anexos.Recusado as recusa:
        await d.evolution.enviar_texto(msg.jid, textos.anexo_recusado(nome, recusa.motivo))
        return "recusado"
    guardado = await anexos.guardar(d.armazenamento, anexo)
    total = await d.memoria.guardar_anexo(msg.jid, guardado, msg.texto.strip())
    await d.evolution.enviar_texto(msg.jid, textos.anexo_recebido(anexo.nome, total))
    return "anexo_guardado"


async def _complementar(jid: str, d: Dependencias) -> str:
    guardados, legendas = await d.memoria.anexos(jid)
    if not guardados:
        await d.evolution.enviar_texto(jid, textos.SEM_ANEXOS)
        return "sem_anexos"
    protocolo = await d.memoria.protocolo(jid)
    async with d.sessoes() as sessao:
        solicitacao = await solicitacoes.buscar(sessao, protocolo) if protocolo else None
        if (
            solicitacao is None
            or solicitacao.situacao is not SituacaoSolicitacao.AGUARDANDO_COMPLEMENTACAO
        ):
            await d.memoria.limpar_anexos(jid)
            await d.evolution.enviar_texto(jid, textos.NAO_ESPERA)
            return "nao_espera"
        dicionario = await revisao.ultimo_dicionario(sessao, solicitacao)
        try:
            async with auditar(
                "whatsapp.complementar",
                ator=TipoAtor.SOLICITANTE,
                protocolo=solicitacao.protocolo,
            ):
                await solicitacoes.complementar(
                    sessao,
                    solicitacao,
                    texto=legendas,
                    pendencias=dicionario.resposta_publica().pendencias if dicionario else [],
                    anexos=guardados,
                )
        except solicitacoes.ForaDaComplementacao, StaleDataError:
            # Duas complementações ao mesmo tempo (site e WhatsApp): a segunda chega tarde.
            await d.memoria.limpar_anexos(jid)
            await d.evolution.enviar_texto(jid, textos.NAO_ESPERA)
            return "nao_espera"
        await d.fila.processar(solicitacao.protocolo, solicitacoes.rodada(solicitacao))
    await d.memoria.limpar_anexos(jid)
    await d.memoria.pedir_aviso(solicitacao.protocolo, jid)
    await d.evolution.enviar_texto(jid, textos.COMPLEMENTADO)
    return "complementado"


async def avisar_abertura(protocolo: str, abertura: Abertura, d: Dependencias) -> str:
    """Manda o link do pedido ao número informado nele, e passa a avisar do andamento."""
    jid = await d.evolution.localizar(f"55{abertura.numero}")
    if jid is None:
        return "numero_sem_whatsapp"
    if await d.memoria.recusou_avisos(jid):
        return "recusou_avisos"
    async with d.sessoes() as sessao:
        solicitacao = await solicitacoes.buscar(sessao, protocolo)
    if solicitacao is None:
        return "protocolo_inexistente"
    codigo = solicitacao.servico_codigo
    nome = next((s.nome for s in carregar_catalogo().servicos if s.codigo == codigo), None)
    await d.evolution.enviar_texto(
        jid,
        textos.abertura(
            protocolo,
            nome or "Outro assunto",
            solicitacao.canal,
            abertura.codigo,
            d.cfg.whatsapp_url_site,
        ),
    )
    await d.memoria.pedir_aviso(protocolo, jid)
    return "enviada"


async def avisar(protocolo: str, d: Dependencias) -> bool:
    """Avisa quem pediu, pelo WhatsApp, que a resposta saiu ou que falta complementar. Só o aviso:
    o conteúdo se lê no site, com protocolo e código ou pela área."""
    jid = await d.memoria.quem_avisar(protocolo)
    if jid is None:
        return False
    async with d.sessoes() as sessao:
        solicitacao = await solicitacoes.buscar(sessao, protocolo)
    if solicitacao is None:
        return False
    site = d.cfg.whatsapp_url_site
    if solicitacao.situacao is SituacaoSolicitacao.AGUARDANDO_COMPLEMENTACAO:
        await d.evolution.enviar_texto(
            jid, textos.complementacao_pedida(protocolo, solicitacao.canal, site)
        )
        return True
    if solicitacao.situacao is not SituacaoSolicitacao.RESPONDIDA:
        # Complementou antes de o aviso sair: não há mais o que avisar agora.
        return False
    await d.evolution.enviar_texto(jid, textos.aviso(protocolo, solicitacao.canal, site))
    await d.memoria.cancelar_aviso(protocolo)
    return True
