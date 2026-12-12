"""Uma solicitação como o dashboard a conta: serviço, situação, datas e quantas vezes voltou, sem
nada do que a pessoa pediu nem de quem é. Conjunto `solicitacoes` das camadas (RF07)."""

from datetime import date
from typing import Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from plataforma.contratos.enums import Canal, CodigoServico, SituacaoSolicitacao


class RegistroSolicitacao(BaseModel):
    model_config = ConfigDict(extra="forbid")

    protocolo: str = Field(pattern=r"^SOL-\d{4}-\d{6}$")
    servico: CodigoServico
    canal: Canal
    recebida_em: date
    situacao: SituacaoSolicitacao = Field(description="A de hoje")
    concluida_em: date | None = Field(
        default=None, description="Dia da resposta entregue; só na situação respondida"
    )
    complementacoes: int = Field(default=0, ge=0, description="Pedidos de complementação")
    reprovacoes: int = Field(
        default=0, ge=0, description="Minutas reprovadas ou devolvidas para correção pelo revisor"
    )

    @model_validator(mode="after")
    def _conclusao_coerente(self) -> Self:
        respondida = self.situacao is SituacaoSolicitacao.RESPONDIDA
        if respondida != (self.concluida_em is not None):
            raise ValueError("concluida_em é obrigatório na situação respondida e só nela")
        if self.concluida_em is not None and self.concluida_em < self.recebida_em:
            raise ValueError("concluida_em antes de recebida_em")
        return self
