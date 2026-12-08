from dataclasses import dataclass

from pydantic import BaseModel

from plataforma.contratos.atendimento import Atendimento
from plataforma.persistencia.modelos import AtendimentoSilverModelo, SilverModelo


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
        )
    ]
}
