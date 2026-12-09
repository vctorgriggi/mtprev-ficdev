import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from plataforma.agente.contratos import Orientador
from plataforma.agente.orientar import responder
from plataforma.api.cota import Cota
from plataforma.api.dependencias import obter_cliente, obter_cota, obter_orientador
from plataforma.contratos.orientacao import ConsultaOrientacao, RespostaOrientacao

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
