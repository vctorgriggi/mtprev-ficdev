import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, UploadFile, status

from plataforma.agente.contratos import Orientador
from plataforma.agente.orientar import AO_SERVIDOR, responder
from plataforma.api.cota import Cota
from plataforma.api.dependencias import (
    UsuarioLiberado,
    obter_cliente,
    obter_consultor,
    obter_cota,
    obter_cota_de_fala,
    obter_orientador,
    obter_transcritor,
)
from plataforma.aplicacao.fala import FalaRecusada, entender
from plataforma.config import configuracao
from plataforma.contratos.orientacao import ConsultaOrientacao, PerguntaFalada, RespostaOrientacao
from plataforma.ingestao.audio import TranscritorAudio

log = logging.getLogger(__name__)

roteador = APIRouter(prefix="/orientacao", tags=["orientacao"])


@roteador.post("")
async def orientar(
    consulta: ConsultaOrientacao,
    orientador: Annotated[Orientador, Depends(obter_orientador)],
    cota: Annotated[Cota, Depends(obter_cota)],
    cliente: Annotated[str, Depends(obter_cliente)],
) -> RespostaOrientacao:
    if not await cota.consumir(cliente):
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "muitas perguntas; tente mais tarde")
    try:
        return await responder(consulta, orientador)
    except Exception:
        # Modelo, rede ou busca fora do ar: o cidadão recebe 503, o log guarda a causa.
        log.exception("orientacao: falha ao responder")
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE, "chatbot indisponível no momento"
        ) from None


@roteador.post("/audio")
async def ouvir_pergunta(
    audio: UploadFile,
    transcritor: Annotated[TranscritorAudio, Depends(obter_transcritor)],
    cota: Annotated[Cota, Depends(obter_cota_de_fala)],
    cliente: Annotated[str, Depends(obter_cliente)],
) -> PerguntaFalada:
    """O que a pessoa falou, em texto, para ela perguntar sem digitar. A 422 traz o motivo
    (`MotivoDaFala`) em `detail`."""
    if not await cota.consumir(cliente):
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "muitos áudios; tente mais tarde")
    # Um byte além do limite basta para saber que passou: o resto nem é lido.
    conteudo = await audio.read(configuracao().anexo_max_bytes + 1)
    try:
        return PerguntaFalada(texto=await entender(audio.filename or "", conteudo, transcritor))
    except FalaRecusada as recusa:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, recusa.motivo) from None
    except Exception:
        log.exception("orientacao: falha ao transcrever")
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE, "transcrição indisponível no momento"
        ) from None


@roteador.post("/painel")
async def orientar_servidor(
    consulta: ConsultaOrientacao,
    usuario: UsuarioLiberado,
    consultor: Annotated[Orientador, Depends(obter_consultor)],
    cota: Annotated[Cota, Depends(obter_cota)],
) -> RespostaOrientacao:
    """O assistente de consulta do painel: qualquer perfil logado; o mesmo caminho do chatbot
    (máscara, barreira, fontes), com o prompt e os textos fixos de quem atende. Não vê pedidos."""
    # A cota conta por conta do painel, não por endereço: o servidor do Next é um só.
    if not await cota.consumir(f"painel:{usuario.id}"):
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "muitas perguntas; tente mais tarde")
    try:
        return await responder(consulta, consultor, AO_SERVIDOR)
    except Exception:
        log.exception("orientacao do painel: falha ao responder")
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE, "assistente indisponível no momento"
        ) from None
