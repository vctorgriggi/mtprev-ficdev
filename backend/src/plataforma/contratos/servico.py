from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl

from plataforma.contratos.enums import CodigoServico


class ServicoCatalogo(BaseModel):
    """Ficha de serviço do portal; todo texto vem de fonte oficial citada em `urls`."""

    model_config = ConfigDict(extra="forbid")

    codigo: CodigoServico
    nome: str
    pergunta_exemplo: str
    quem_pode: str | None
    documentos: list[str]
    como_pedir: list[str]
    prazo: str | None = Field(description="Como a fonte escreve; None se não localizado")
    prazo_por_caso: list[str] = Field(
        default_factory=list,
        description="Prazo de cada caso que a Carta trata em ficha própria, como ela escreve",
    )
    canais: list[str]
    documentos_acervo: list[str] = Field(default_factory=list)
    urls: list[HttpUrl] = Field(min_length=1)
    cobertura: Literal["completa", "parcial"]
    lacunas: list[str] = Field(default_factory=list)
    divergencias: list[str] = Field(
        default_factory=list,
        description="Fontes oficiais que se contradizem e nenhuma resolve; o chatbot se abstém",
    )
