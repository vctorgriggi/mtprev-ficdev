"""Um pedido feito na plataforma, na versão em que estava quando foi copiado para as camadas.
Conjunto `pedidos` (RF07). Como no histórico, nada do que a pessoa escreveu nem de quem é."""

from typing import Self

from pydantic import Field, model_validator

from plataforma.contratos.registro_solicitacao import RegistroSolicitacao


class RegistroPedido(RegistroSolicitacao):
    identificador: str = Field(max_length=40, description="protocolo:versao")
    protocolo: str = Field(pattern=r"^MTP-\d{4}-\d{6}$")
    versao: int = Field(ge=1, description="Sobe a cada mudança do pedido; a gold conta a maior")

    @model_validator(mode="after")
    def _identificador_da_versao(self) -> Self:
        if self.identificador != f"{self.protocolo}:{self.versao}":
            raise ValueError("identificador deve ser protocolo:versao")
        return self
