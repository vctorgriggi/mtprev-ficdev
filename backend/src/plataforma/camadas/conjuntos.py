from dataclasses import dataclass

from pydantic import BaseModel

from plataforma.contratos.atendimento import Atendimento
from plataforma.contratos.registro_pedido import RegistroPedido
from plataforma.contratos.registro_solicitacao import RegistroSolicitacao
from plataforma.contratos.rpps_segurados import RegistroRppsSegurados
from plataforma.persistencia.modelos import (
    AtendimentoSilverModelo,
    PedidoSilverModelo,
    RppsSeguradosSilverModelo,
    SilverModelo,
    SolicitacaoSilverModelo,
)


@dataclass(frozen=True)
class Conjunto:
    nome: str
    contrato: type[BaseModel]
    silver: type[SilverModelo]
    # Campo do contrato que identifica o registro na origem: o segundo com o mesmo valor é
    # duplicado.
    chave: str


CONJUNTOS = {
    c.nome: c
    for c in [
        Conjunto(
            nome="atendimentos",
            contrato=Atendimento,
            silver=AtendimentoSilverModelo,
            chave="identificador",
        ),
        Conjunto(
            nome="solicitacoes",
            contrato=RegistroSolicitacao,
            silver=SolicitacaoSilverModelo,
            chave="protocolo",
        ),
        Conjunto(
            nome="pedidos",
            contrato=RegistroPedido,
            silver=PedidoSilverModelo,
            chave="identificador",
        ),
        Conjunto(
            nome="rpps_segurados",
            contrato=RegistroRppsSegurados,
            silver=RppsSeguradosSilverModelo,
            chave="identificador",
        ),
    ]
}
