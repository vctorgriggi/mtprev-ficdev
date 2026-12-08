from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from plataforma.contratos.enums import Plano, SituacaoSegurado


def cpf_tem_digitos_validos(cpf: str) -> bool:
    numeros = [int(c) for c in cpf]
    for tamanho in (9, 10):
        soma = sum(
            n * peso for n, peso in zip(numeros[:tamanho], range(tamanho + 1, 1, -1), strict=True)
        )
        digito = (soma * 10 % 11) % 10
        if numeros[tamanho] != digito:
            return False
    return True


class Segurado(BaseModel):
    model_config = ConfigDict(extra="forbid", from_attributes=True)

    matricula: str = Field(min_length=1)
    nome: str = Field(min_length=1)
    cpf: str = Field(pattern=r"^\d{11}$", description="Fictício: dígito verificador inválido")
    data_nascimento: date
    sexo: Literal["F", "M"]
    plano: Plano
    situacao: SituacaoSegurado
    orgao_sigla: str
    cargo: str | None = None
    municipio: str

    @field_validator("cpf")
    @classmethod
    def _cpf_ficticio(cls, cpf: str) -> str:
        # Garante que nenhum CPF que possa existir entre na base de simulação.
        if cpf_tem_digitos_validos(cpf):
            raise ValueError("CPF com dígito verificador válido; a base só aceita CPF fictício")
        return cpf
