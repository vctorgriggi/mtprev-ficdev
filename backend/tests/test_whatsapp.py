"""Canal WhatsApp sem WhatsApp: a Evolution e a memória são falsas, o chatbot é o falso do teste da
orientação, e o banco e a barreira são de verdade. Dados fictícios: o número é inventado."""

from collections.abc import Awaitable, Callable
from typing import Any

import pytest
from fastapi import FastAPI
from httpx import AsyncClient
from pydantic import HttpUrl, SecretStr
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from plataforma.aplicacao import solicitacoes
from plataforma.aplicacao.anexos import AnexoGuardado
from plataforma.armazenamento import ArmazenamentoLocal
from plataforma.canais.whatsapp import textos
from plataforma.canais.whatsapp.atendimento import Dependencias, atender, avisar
from plataforma.canais.whatsapp.config import ConfigWhatsApp
from plataforma.canais.whatsapp.evolution import EvolutionFalsa
from plataforma.canais.whatsapp.mensagens import MensagemRecebida, TipoMensagem, ler_webhook
from plataforma.canais.whatsapp.rotas import EntradaWhatsApp, obter_config_whatsapp
from plataforma.canais.whatsapp.tarefas import atender_whatsapp
from plataforma.contratos.enums import Perfil, SituacaoSolicitacao
from plataforma.contratos.orientacao import (
    MAXIMO_DE_TURNOS,
    FonteOrientacao,
    RespostaOrientacao,
    SituacaoOrientacao,
    TurnoConversa,
)
from plataforma.persistencia.modelos import EventoAuditoriaModelo
from plataforma.persistencia.sessao import fabrica_sessoes
from tests.conftest import FilaFalsa
from tests.test_complementacao import _aguardando_complementacao
from tests.test_orientacao import RESPOSTA, CotaFalsa, OrientadorFalso
from tests.test_revisao import _aguardando_revisao

EntrarComo = Callable[[Perfil], Awaitable[dict[str, str]]]
JID = "556500000001@s.whatsapp.net"  # fictício
SEGREDO = "segredo-de-teste"
AUDIO = b"OggS" + b"\x00" * 60  # cabeçalho de Ogg: a validação reconhece como áudio


class MemoriaLocal:
    """A mesma interface da `MemoriaRedis`, num dicionário, sem prazo."""

    def __init__(self) -> None:
        self.vistos: set[str] = set()
        self.conversas: dict[str, list[TurnoConversa]] = {}
        self.protocolos: dict[str, str] = {}
        self.pendentes: dict[str, list[tuple[AnexoGuardado, str]]] = {}
        self.avisos: dict[str, str] = {}
        self.avisados: set[str] = set()
        self.mensagens: dict[str, MensagemRecebida] = {}

    async def primeiro_contato(self, jid: str) -> bool:
        novo = jid not in self.avisados
        self.avisados.add(jid)
        return novo

    async def ja_visto(self, mensagem_id: str) -> bool:
        visto = mensagem_id in self.vistos
        self.vistos.add(mensagem_id)
        return visto

    async def guardar_mensagem(self, msg: MensagemRecebida) -> None:
        self.mensagens[msg.id] = msg

    async def tirar_mensagem(self, mensagem_id: str) -> MensagemRecebida | None:
        return self.mensagens.pop(mensagem_id, None)

    async def historico(self, jid: str) -> list[TurnoConversa]:
        return list(self.conversas.get(jid, []))

    async def lembrar(self, jid: str, pergunta: str, resposta: str) -> None:
        turnos = self.conversas.setdefault(jid, [])
        turnos += [
            TurnoConversa(papel="cidadao", texto=pergunta),
            TurnoConversa(papel="assistente", texto=resposta),
        ]
        del turnos[:-MAXIMO_DE_TURNOS]

    async def protocolo(self, jid: str) -> str | None:
        return self.protocolos.get(jid)

    async def conferiu(self, jid: str, protocolo: str) -> None:
        self.protocolos[jid] = protocolo

    async def guardar_anexo(self, jid: str, anexo: AnexoGuardado, legenda: str) -> int:
        self.pendentes.setdefault(jid, []).append((anexo, legenda))
        return len(self.pendentes[jid])

    async def anexos(self, jid: str) -> tuple[list[AnexoGuardado], str]:
        itens = self.pendentes.get(jid, [])
        return [a for a, _ in itens], "\n".join(legenda for _, legenda in itens if legenda)

    async def limpar_anexos(self, jid: str) -> None:
        self.pendentes.pop(jid, None)

    async def pedir_aviso(self, protocolo: str, jid: str) -> None:
        self.avisos[protocolo] = jid

    async def quem_avisar(self, protocolo: str) -> str | None:
        return self.avisos.get(protocolo)

    async def cancelar_aviso(self, protocolo: str) -> None:
        self.avisos.pop(protocolo, None)

    async def esquecer(self, jid: str) -> None:
        for guardado in (self.conversas, self.protocolos, self.pendentes):
            guardado.pop(jid, None)
        self.avisados.discard(jid)
        self.avisos = {p: j for p, j in self.avisos.items() if j != jid}


def _cfg(**mudancas: Any) -> ConfigWhatsApp:
    base: dict[str, Any] = {
        "evolution_url": "http://evolution:8080",
        "evolution_chave": SecretStr("chave-de-teste"),
        "whatsapp_segredo": SecretStr(SEGREDO),
        "whatsapp_url_site": "https://site.exemplo",
    }
    return ConfigWhatsApp(**(base | mudancas))


class Canal:
    """O canal montado para o teste, com o que ele enviou à vista."""

    def __init__(self, fila: FilaFalsa, armazenamento: ArmazenamentoLocal) -> None:
        self.evolution = EvolutionFalsa()
        self.memoria = MemoriaLocal()
        self.orientador = OrientadorFalso()
        self.cota = CotaFalsa()
        self.d = Dependencias(
            sessoes=fabrica_sessoes(),
            evolution=self.evolution,
            memoria=self.memoria,
            fila=fila,
            armazenamento=armazenamento,
            orientador=self.orientador,
            cota=self.cota,
            cfg=_cfg(),
        )
        self._contador = 0

    def _id(self) -> str:
        self._contador += 1
        return f"MSG{self._contador}"

    async def texto(self, texto: str) -> str:
        msg = MensagemRecebida(id=self._id(), jid=JID, tipo=TipoMensagem.TEXTO, texto=texto)
        return await atender(msg, self.d)

    async def arquivo(self, conteudo: bytes, nome: str | None = None, legenda: str = "") -> str:
        ident = self._id()
        self.evolution.midias[ident] = conteudo
        tipo = TipoMensagem.DOCUMENTO if nome else TipoMensagem.AUDIO
        msg = MensagemRecebida(
            id=ident,
            jid=JID,
            tipo=tipo,
            texto=legenda,
            nome_arquivo=nome,
            midia={"key": {"id": ident}, "message": {}},
        )
        return await atender(msg, self.d)

    @property
    def ultima(self) -> str:
        return self.evolution.enviadas[-1][1]


@pytest.fixture
def canal(fila: FilaFalsa, armazenamento: ArmazenamentoLocal) -> Canal:
    return Canal(fila, armazenamento)


# ── O webhook da Evolution ───────────────────────────────────────────────────────────────────


def _webhook(mensagem: dict[str, Any], **chave: Any) -> dict[str, Any]:
    key = {"remoteJid": JID, "fromMe": False, "id": "ABC123"} | chave
    return {"event": "messages.upsert", "data": {"key": key, "message": mensagem}}


def test_le_texto_simples_e_estendido() -> None:
    simples = ler_webhook(_webhook({"conversation": "Oi"}))
    estendido = ler_webhook(_webhook({"extendedTextMessage": {"text": "Olá"}}))
    assert simples is not None and simples.tipo is TipoMensagem.TEXTO and simples.texto == "Oi"
    assert estendido is not None and estendido.texto == "Olá"
    assert simples.jid == JID and simples.id == "ABC123"


def test_ignora_o_que_nao_e_para_atender() -> None:
    assert ler_webhook(_webhook({"conversation": "eco"}, fromMe=True)) is None
    assert ler_webhook(_webhook({"conversation": "grupo"}, remoteJid="123@g.us")) is None
    assert ler_webhook(_webhook({"conversation": "x"}, remoteJid="status@broadcast")) is None
    assert ler_webhook({"event": "connection.update", "data": {}}) is None
    assert ler_webhook({"event": "messages.upsert", "data": "lixo"}) is None


def test_le_audio_e_documento_sem_os_bytes() -> None:
    audio = ler_webhook(_webhook({"audioMessage": {"seconds": 3}, "base64": "AAAA"}))
    assert audio is not None and audio.tipo is TipoMensagem.AUDIO
    assert audio.midia is not None and "base64" not in audio.midia["message"]

    com_legenda = {
        "documentWithCaptionMessage": {
            "message": {"documentMessage": {"fileName": "certidao.pdf", "caption": "segue"}}
        }
    }
    documento = ler_webhook(_webhook(com_legenda))
    assert documento is not None and documento.tipo is TipoMensagem.DOCUMENTO
    assert documento.nome_arquivo == "certidao.pdf" and documento.texto == "segue"

    figurinha = ler_webhook(_webhook({"stickerMessage": {}}))
    assert figurinha is not None and figurinha.tipo is TipoMensagem.OUTRO


class EntradaFalsa:
    def __init__(self) -> None:
        self.memoria = MemoriaLocal()
        self.fila: list[MensagemRecebida] = []

    async def ja_visto(self, mensagem_id: str) -> bool:
        return await self.memoria.ja_visto(mensagem_id)

    async def enfileirar(self, msg: MensagemRecebida) -> None:
        self.fila.append(msg)


async def test_rota_confere_segredo_e_enfileira_uma_vez(app: FastAPI, cliente: AsyncClient) -> None:
    entrada = EntradaFalsa()
    app.state.whatsapp = entrada
    app.dependency_overrides[obter_config_whatsapp] = lambda: _cfg()
    corpo = _webhook({"conversation": "Oi"})

    assert (await cliente.post("/canais/whatsapp", json=corpo)).status_code == 401
    errado = {"x-mtprev-segredo": "outro"}
    assert (await cliente.post("/canais/whatsapp", json=corpo, headers=errado)).status_code == 401
    fora_do_ascii = {b"x-mtprev-segredo": "segredo-çã".encode()}
    resposta = await cliente.post("/canais/whatsapp", json=corpo, headers=fora_do_ascii)
    assert resposta.status_code == 401

    certo = {"x-mtprev-segredo": SEGREDO}
    primeira = await cliente.post("/canais/whatsapp", json=corpo, headers=certo)
    repetida = await cliente.post("/canais/whatsapp", json=corpo, headers=certo)
    eco = await cliente.post(
        "/canais/whatsapp", json=_webhook({"conversation": "x"}, fromMe=True), headers=certo
    )
    assert primeira.json() == {"desfecho": "na_fila"}
    assert repetida.json() == {"desfecho": "repetida"}
    assert eco.json() == {"desfecho": "ignorada"}
    assert [m.texto for m in entrada.fila] == ["Oi"]


async def test_rota_some_com_o_canal_desligado(app: FastAPI, cliente: AsyncClient) -> None:
    app.state.whatsapp = EntradaFalsa()
    app.dependency_overrides[obter_config_whatsapp] = lambda: _cfg(evolution_url=None)
    resposta = await cliente.post(
        "/canais/whatsapp",
        json=_webhook({"conversation": "Oi"}),
        headers={"x-mtprev-segredo": SEGREDO},
    )
    assert resposta.status_code == 404


class RedisDoArq:
    """Guarda os jobs como o arq os receberia."""

    def __init__(self) -> None:
        self.jobs: list[tuple[str, tuple[Any, ...], dict[str, Any]]] = []

    async def enqueue_job(self, funcao: str, *args: Any, **opcoes: Any) -> None:
        self.jobs.append((funcao, args, opcoes))


async def test_numero_nao_vai_nos_argumentos_do_job(canal: Canal) -> None:
    # O arq escreve os argumentos de cada job no log do worker.
    redis = RedisDoArq()
    entrada = EntradaWhatsApp(redis, canal.memoria)  # type: ignore[arg-type]  # falso do arq
    msg = MensagemRecebida(id="MSG-LOG", jid=JID, tipo=TipoMensagem.TEXTO, texto="Oi")

    await entrada.enfileirar(msg)

    assert redis.jobs == [("atender_whatsapp", ("MSG-LOG",), {"_job_id": "whatsapp:MSG-LOG"})]
    ctx: dict[str, Any] = {"whatsapp": canal.d}
    assert await atender_whatsapp(ctx, "MSG-LOG") == "boas_vindas"
    assert canal.evolution.enviadas[-1] == (JID, textos.BOAS_VINDAS)
    # Lida uma vez: a reentrega do mesmo job não responde de novo.
    assert await atender_whatsapp(ctx, "MSG-LOG") == "mensagem expirada"


# ── Orientação: o mesmo chatbot do site ──────────────────────────────────────────────────────


async def test_saudacao_nao_chama_o_modelo(canal: Canal) -> None:
    assert await canal.texto("Bom dia!") == "boas_vindas"
    assert canal.ultima == textos.BOAS_VINDAS
    assert canal.orientador.consultas == []


async def test_aviso_de_teste_vem_antes_de_tudo_uma_vez(canal: Canal) -> None:
    # Quem começa com uma pergunta lê o aviso antes da resposta, numa mensagem separada.
    await canal.texto("Quanto tempo leva a análise da pensão?")
    enviadas = [texto for _, texto in canal.evolution.enviadas]
    assert enviadas[0] == textos.AVISO and enviadas[1].startswith(RESPOSTA)
    assert "UNEMAT" in textos.AVISO and "dados pessoais" in textos.AVISO

    await canal.texto("E a certidão?")
    assert [t for _, t in canal.evolution.enviadas].count(textos.AVISO) == 1

    # Depois do SAIR a conversa recomeça do zero: aviso e boas-vindas, em duas mensagens.
    await canal.texto("SAIR")
    antes = len(canal.evolution.enviadas)
    await canal.texto("oi")
    assert [t for _, t in canal.evolution.enviadas[antes:]] == [textos.AVISO, textos.BOAS_VINDAS]


async def test_pergunta_passa_pela_barreira_e_cita_as_fontes(canal: Canal) -> None:
    assert await canal.texto("Quanto tempo leva a análise da pensão?") == "respondida"
    assert canal.ultima.startswith(RESPOSTA)
    assert "*Com base em*" in canal.ultima and "https://" in canal.ultima
    assert "https://site.exemplo/servicos/MTP03" in canal.ultima

    # A segunda pergunta leva a primeira como histórico, como a conversa do site.
    await canal.texto("E se faltar um documento?")
    historico = canal.orientador.consultas[-1].historico
    assert [t.papel for t in historico] == ["cidadao", "assistente"]


def test_fonte_repetida_vira_uma_linha() -> None:
    fonte = FonteOrientacao(
        documento_id="MTPREV-DOC-03",
        titulo="Ficha da pensão",
        versao=None,
        pagina=None,
        secao=None,
        url=HttpUrl("https://exemplo.gov.br/ficha.pdf"),
        trecho="um trecho",
    )
    resposta = RespostaOrientacao(
        situacao=SituacaoOrientacao.RESPONDIDA,
        resposta=RESPOSTA,
        fontes=[fonte, fonte.model_copy(update={"trecho": "outro trecho"})],
        servico=None,
    )
    assert textos.orientacao(resposta, "https://site.exemplo").count("Ficha da pensão") == 1


async def test_cpf_nao_chega_ao_modelo(canal: Canal) -> None:
    await canal.texto("Meu CPF é 123.456.789-09, posso pedir pensão?")
    assert "123.456.789-09" not in canal.orientador.consultas[-1].pergunta


async def test_modelo_fora_do_ar_e_sem_chave(canal: Canal) -> None:
    canal.orientador.erro = True
    assert await canal.texto("Como peço a CTC?") == "indisponivel"
    assert canal.ultima == textos.INDISPONIVEL
    canal.d.orientador = None
    assert await canal.texto("Como peço a CTC?") == "indisponivel"


async def test_cota_por_numero(canal: Canal) -> None:
    canal.cota.livre = False
    assert await canal.texto("Como peço a CTC?") == "cota"
    assert canal.ultima == textos.MUITAS
    assert canal.orientador.consultas == []
    assert JID not in canal.cota.clientes[0]  # a cota conta pelo hash, não pelo número


async def test_imagem_e_mensagem_longa(canal: Canal) -> None:
    msg = MensagemRecebida(id="IMG", jid=JID, tipo=TipoMensagem.OUTRO)
    assert await atender(msg, canal.d) == "nao_suportado"
    assert await canal.texto("a" * 601) == "longa"


# ── Andamento com protocolo e código, e o aviso ──────────────────────────────────────────────


async def test_andamento_confere_codigo_e_pede_aviso(
    canal: Canal, cliente: AsyncClient, sessao: AsyncSession
) -> None:
    criada = await _aguardando_revisao(cliente, sessao)
    protocolo, codigo = criada["protocolo"], criada["codigo_acompanhamento"]

    assert await canal.texto(f"{protocolo} ZZZZ-ZZZZ") == "nao_confere"
    assert canal.ultima == textos.NAO_CONFERE
    assert canal.memoria.avisos == {}

    # Minúsculas e sem hífen no código também servem: é digitado à mão.
    assert await canal.texto(
        f"meu pedido {protocolo.lower()} {codigo.lower().replace('-', '')}"
    ) == ("andamento")
    assert f"*Pedido {protocolo}*" in canal.ultima and "Em análise" in canal.ultima
    assert canal.memoria.avisos == {protocolo: JID}

    assert await avisar(protocolo, canal.d)
    assert protocolo in canal.ultima and "https://site.exemplo/acompanhar" in canal.ultima
    assert canal.memoria.avisos == {}
    assert not await avisar(protocolo, canal.d)  # avisado uma vez só


async def test_sair_apaga_conversa_e_avisos(
    canal: Canal, cliente: AsyncClient, sessao: AsyncSession
) -> None:
    criada = await _aguardando_revisao(cliente, sessao)
    await canal.texto(f"{criada['protocolo']} {criada['codigo_acompanhamento']}")
    await canal.texto("Como peço a CTC?")
    assert await canal.texto("SAIR") == "saiu"
    assert canal.memoria.avisos == {} and canal.memoria.conversas == {}
    assert canal.memoria.protocolos == {}


# ── Áudio e documento para um pedido que espera complementação ───────────────────────────────


async def test_arquivo_sem_protocolo_conferido(canal: Canal) -> None:
    assert await canal.arquivo(AUDIO) == "sem_protocolo"
    assert canal.ultima == textos.SEM_PROTOCOLO


async def test_arquivo_para_pedido_que_nao_espera(
    canal: Canal, cliente: AsyncClient, sessao: AsyncSession
) -> None:
    criada = await _aguardando_revisao(cliente, sessao)
    await canal.texto(f"{criada['protocolo']} {criada['codigo_acompanhamento']}")
    assert await canal.arquivo(AUDIO) == "nao_espera"


async def test_complementacao_junta_os_arquivos_e_envia_no_pronto(
    canal: Canal,
    cliente: AsyncClient,
    sessao: AsyncSession,
    fila: FilaFalsa,
    entrar_como: EntrarComo,
) -> None:
    criada = await _aguardando_complementacao(cliente, sessao, entrar_como)
    protocolo = criada["protocolo"]
    await canal.texto(f"{protocolo} {criada['codigo_acompanhamento']}")
    assert "Aguardando complementação" in canal.ultima and "Certidão de óbito" in canal.ultima

    assert await canal.arquivo(AUDIO) == "anexo_guardado"
    assert await canal.arquivo(b"isto nao e pdf", nome="certidao.pdf") == "recusado"
    assert "certidao.pdf" in canal.ultima
    assert await canal.arquivo(b"a,b\n1,2\n", nome="vinculo.csv", legenda="comprovante") == (
        "anexo_guardado"
    )
    # Nada foi enviado ao MTPrev antes do PRONTO: o pedido ainda espera. A sessão do teste
    # guardou o pedido de antes da revisão; expire_all faz reler do banco.
    sessao.expire_all()
    solicitacao = await solicitacoes.buscar(sessao, protocolo)
    assert solicitacao is not None
    assert solicitacao.situacao is SituacaoSolicitacao.AGUARDANDO_COMPLEMENTACAO

    processados = len(fila.protocolos)
    assert await canal.texto("Pronto") == "complementado"
    assert canal.ultima == textos.COMPLEMENTADO
    assert fila.protocolos[processados:] == [protocolo]
    assert canal.memoria.avisos == {protocolo: JID}

    sessao.expire_all()
    solicitacao = await solicitacoes.buscar(sessao, protocolo)
    assert solicitacao is not None
    assert solicitacao.situacao is SituacaoSolicitacao.EM_PROCESSAMENTO
    complementacao = solicitacao.complementacoes[-1]
    assert complementacao.texto == "comprovante"
    assert sorted(a.nome_original for a in complementacao.arquivos) == [
        "audio-whatsapp.ogg",
        "vinculo.csv",
    ]
    evento = await sessao.scalar(
        select(EventoAuditoriaModelo).where(EventoAuditoriaModelo.etapa == "whatsapp.complementar")
    )
    assert evento is not None and evento.protocolo == protocolo

    # Um segundo PRONTO não tem o que enviar.
    assert await canal.texto("pronto") == "sem_anexos"
