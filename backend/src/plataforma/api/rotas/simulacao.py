from datetime import datetime
from zoneinfo import ZoneInfo

from fastapi import APIRouter, HTTPException, status

from plataforma.aplicacao.regras import carregar_regras_aposentadoria
from plataforma.contratos.simulacao import PedidoSimulacao, Simulacao
from plataforma.nucleo.simulacao import SimulacaoInvalida, simular

roteador = APIRouter(prefix="/simulacao", tags=["simulacao"])

# O dia da simulação é o de Mato Grosso: perto da meia-noite o UTC já virou a data.
_FUSO = ZoneInfo("America/Cuiaba")


@roteador.post("/aposentadoria")
async def simular_aposentadoria(pedido: PedidoSimulacao) -> Simulacao:
    try:
        return simular(pedido, carregar_regras_aposentadoria(), datetime.now(_FUSO).date())
    except SimulacaoInvalida as e:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(e)) from None
