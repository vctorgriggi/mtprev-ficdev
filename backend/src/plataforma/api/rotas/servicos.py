from fastapi import APIRouter, HTTPException

from plataforma.aplicacao.catalogo import carregar_catalogo
from plataforma.contratos.enums import CodigoServico
from plataforma.contratos.servico import ServicoCatalogo

roteador = APIRouter(prefix="/servicos", tags=["servicos"])


@roteador.get("")
async def listar_servicos() -> list[ServicoCatalogo]:
    return carregar_catalogo().servicos


@roteador.get("/{codigo}")
async def obter_servico(codigo: CodigoServico) -> ServicoCatalogo:
    servico = carregar_catalogo().por_codigo(codigo)
    if servico is None:
        raise HTTPException(404, "serviço fora do catálogo")
    return servico
