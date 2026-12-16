"""Manifesto do acervo: os documentos oficiais com os 12 campos, lidos de `dominio/`."""

from datetime import date, datetime
from functools import lru_cache
from zoneinfo import ZoneInfo

import yaml
from pydantic import BaseModel

from plataforma.config import configuracao
from plataforma.contratos.acervo import DocumentoAcervo

# O último dia em vigor termina à meia-noite de Mato Grosso, não à do UTC.
_FUSO = ZoneInfo("America/Cuiaba")


def hoje() -> date:
    return datetime.now(_FUSO).date()


class Manifesto(BaseModel):
    versao: int
    documentos: list[DocumentoAcervo]

    def por_id(self, identificador: str) -> DocumentoAcervo | None:
        return next((d for d in self.documentos if d.identificador == identificador), None)


@lru_cache
def carregar_manifesto() -> Manifesto:
    caminho = configuracao().dominio_dir / "acervo" / "manifesto.yaml"
    return Manifesto.model_validate(yaml.safe_load(caminho.read_text(encoding="utf-8")))
