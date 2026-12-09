"""Curadoria do acervo: o que muda entre a URL do manifesto e o índice, lido de `dominio/`."""

from enum import StrEnum
from functools import lru_cache
from typing import Self

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator

from plataforma.config import configuracao


class FonteEspecial(StrEnum):
    PORTAL_CARTA = "portal_carta"
    PORTAL_FAQ = "portal_faq"


class Recorte(BaseModel):
    """O ato dentro do extrato do Diário Oficial, que traz outros atos na mesma página."""

    model_config = ConfigDict(extra="forbid")

    inicio: str = Field(min_length=1)
    fim: str | None = Field(default=None, min_length=1)
    # O ato é o último do arquivo, sem marca do Diário depois: conferido à mão, não presumido.
    ate_o_fim: bool = False

    @model_validator(mode="after")
    def _um_fim_so(self) -> Self:
        if self.fim and self.ate_o_fim:
            raise ValueError("recorte com `fim` e `ate_o_fim`: escolha um")
        return self


class Ajuste(BaseModel):
    model_config = ConfigDict(extra="forbid")

    fonte: FonteEspecial | None = None
    recorte: Recorte | None = None
    pendente: str | None = Field(default=None, min_length=1)


class Curadoria(BaseModel):
    versao: int
    documentos: dict[str, Ajuste]

    def de(self, identificador: str) -> Ajuste:
        return self.documentos.get(identificador, Ajuste())


@lru_cache
def carregar_curadoria() -> Curadoria:
    caminho = configuracao().dominio_dir / "acervo" / "curadoria.yaml"
    return Curadoria.model_validate(yaml.safe_load(caminho.read_text(encoding="utf-8")))
