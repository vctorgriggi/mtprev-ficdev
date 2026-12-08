"""Atendimento ao público, só metadados: canal, assunto, desfecho e avaliação, nada do que a pessoa
disse. Campos e valores de docs/pesquisa/numeros-para-dados-sinteticos.md §5.1."""

from datetime import date
from enum import StrEnum
from typing import Self

from pydantic import BaseModel, ConfigDict, Field, model_validator


class CanalAtendimento(StrEnum):
    PRESENCIAL = "presencial"
    TELEFONE = "telefone"
    DIGITAL = "digital"


class MeioDigital(StrEnum):
    CHAT_WHATSAPP = "chat_whatsapp"
    EMAIL = "email"


class Avaliacao(StrEnum):
    OTIMO = "otimo"
    BOM = "bom"
    REGULAR = "regular"
    RUIM = "ruim"
    PESSIMO = "pessimo"


class Atendimento(BaseModel):
    model_config = ConfigDict(extra="forbid")

    identificador: str = Field(pattern=r"^ATD-\d{4}-\d{6}$")
    data: date
    canal: CanalAtendimento
    meio_digital: MeioDigital | None = Field(
        default=None, description="Obrigatório no canal digital; ausente nos outros"
    )
    assunto: str = Field(
        pattern=r"^[a-z0-9_]{1,60}$", description="Como na pesquisa: ctc, holerite"
    )
    resolvido: bool | None = Field(default=None, description="None: o registro não informa")
    avaliacao: Avaliacao | None = Field(default=None, description="None: a pessoa não avaliou")

    @model_validator(mode="after")
    def _meio_so_no_digital(self) -> Self:
        if (self.canal is CanalAtendimento.DIGITAL) != (self.meio_digital is not None):
            raise ValueError("meio_digital é obrigatório no canal digital e só nele")
        return self
