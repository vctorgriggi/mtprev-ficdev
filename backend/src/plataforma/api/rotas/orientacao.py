import logging
from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, Request, status

from plataforma.agente.contratos import Orientador
from plataforma.agente.orientar import responder
from plataforma.api.cota import Cota
from plataforma.api.dependencias import obter_cota, obter_orientador
from plataforma.contratos.orientacao import ConsultaOrientacao, RespostaOrientacao

log = logging.getLogger(__name__)

roteador = APIRouter(prefix="/orientacao", tags=["orientacao"])


@roteador.post("")
async def orientar(
    consulta: ConsultaOrientacao,
    request: Request,
    orientador: Annotated[Orientador, Depends(obter_orientador)],
    cota: Annotated[Cota, Depends(obter_cota)],
    # Só o servidor do Next chama a API: ele repassa o endereço de quem perguntou.
    x_forwarded_for: Annotated[str | None, Header(max_length=200)] = None,
) -> RespostaOrientacao:
    cliente = (x_forwarded_for or "").split(",")[0].strip()
    if not cliente and request.client:
        cliente = request.client.host
    if not await cota.consumir(cliente or "desconhecido"):
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "muitas perguntas; tente mais tarde")
    try:
        return await responder(consulta, orientador)
    except Exception:
        # Modelo, rede ou busca fora do ar: o cidadão recebe 503, o log guarda a causa.
        log.exception("orientacao: falha ao responder")
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE, "chatbot indisponível no momento"
        ) from None
