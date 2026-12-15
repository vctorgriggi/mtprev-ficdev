"""Dicionário de resposta (Final §9), esquema versão 1."""

from datetime import datetime
from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from plataforma.contratos.enums import (
    CodigoServico,
    Perfil,
    SituacaoSolicitacao,
    perfil_autoriza,
)

Valor = str | int | float | bool | None


class _Base(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Origem(_Base):
    tipo: Literal["texto_solicitacao", "anexo", "base_segurado", "base_solicitacao"]
    arquivo_sha256: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    pagina: int | None = Field(default=None, ge=1)
    linha: int | None = Field(default=None, ge=1)
    trecho: str | None = None

    @model_validator(mode="after")
    def _anexo_tem_arquivo(self) -> Self:
        if self.tipo == "anexo" and self.arquivo_sha256 is None:
            raise ValueError("origem do tipo anexo exige arquivo_sha256")
        return self


class CampoExtraido(_Base):
    valor: Valor
    origem: Origem


class Verificacao(_Base):
    regra: str = Field(min_length=1)
    resultado: Literal["ok", "falhou", "inconclusivo"]
    detalhe: str = ""


class FonteCitada(_Base):
    documento_id: str = Field(pattern=r"^MTPREV-DOC-\d{2,}$")
    titulo: str
    versao: str | None = None
    pagina: int | None = Field(default=None, ge=1)
    secao: str | None = Field(
        default=None, min_length=1, description="Artigo, ficha ou pergunta, quando não há página"
    )
    trecho: str = Field(min_length=1)


class Pendencia(_Base):
    descricao: str = Field(min_length=1)
    campo: str | None = None


class LeituraDivergente(_Base):
    documento_id: str = Field(pattern=r"^MTPREV-DOC-\d{2,}$")
    leitura: str = Field(min_length=1)


class ResultadoProposto(_Base):
    conclusao: str = Field(min_length=1)
    fundamentos: list[str] = Field(default_factory=list)
    leituras_divergentes: list[LeituraDivergente] = Field(default_factory=list)


class Revisao(_Base):
    decisao: Literal["aprovada", "reprovada", "em_correcao", "aguardando_complementacao"]
    responsavel_id: str = Field(min_length=1)
    perfil: Perfil
    em: datetime
    versao_revisada: int = Field(ge=1)
    justificativa: str | None = None
    # O que o revisor confirmou para o solicitante ver. A justificativa fica no histórico interno.
    pendencias: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def _regras(self) -> Self:
        aprova = perfil_autoriza(self.perfil, [Perfil.ANALISTA_BENEFICIOS])
        if self.decisao == "aprovada" and not aprova:
            raise ValueError("só analista_beneficios aprova resposta individual")
        if self.decisao != "aprovada" and not (self.justificativa or "").strip():
            raise ValueError(f"decisão {self.decisao} exige justificativa")
        if self.pendencias and self.decisao != "aguardando_complementacao":
            raise ValueError("só o pedido de complementação leva pendências")
        return self


class Edicao(_Base):
    """Quem reescreveu a minuta nesta versão. A versão editada precisa de nova aprovação (RF10)."""

    responsavel_id: str = Field(min_length=1)
    perfil: Perfil
    em: datetime


# "MTP-2026-000001"; o número cresce além de seis dígitos quando a sequência passa de 999.999.
PADRAO_PROTOCOLO = r"^MTP-\d{4}-\d{6,}$"


class DicionarioResposta(_Base):
    esquema_versao: Literal[1] = 1
    protocolo: str = Field(pattern=PADRAO_PROTOCOLO)
    categoria: CodigoServico
    dados_extraidos: dict[str, CampoExtraido] = Field(default_factory=dict)
    verificacoes: list[Verificacao] = Field(default_factory=list)
    fontes: list[FonteCitada] = Field(default_factory=list)
    pendencias: list[Pendencia] = Field(default_factory=list)
    resultado_proposto: ResultadoProposto | None = None
    minuta_resposta: str | None = None
    versao: int = Field(default=1, ge=1)
    situacao: SituacaoSolicitacao
    revisao: Revisao | None = None
    edicao: Edicao | None = None

    @model_validator(mode="after")
    def _coerencia(self) -> Self:
        if self.revisao is not None and self.revisao.versao_revisada != self.versao:
            raise ValueError("a revisão precisa se referir à versão atual do dicionário")
        aprovado = self.revisao is not None and self.revisao.decisao == "aprovada"
        if aprovado and self.minuta_resposta is None:
            raise ValueError("não há o que aprovar sem minuta")
        situacoes_aprovadas = {SituacaoSolicitacao.APROVADA, SituacaoSolicitacao.RESPONDIDA}
        if self.situacao in situacoes_aprovadas and not aprovado:
            raise ValueError(f"situação {self.situacao} exige revisão aprovada")
        return self

    def resposta_publica(self) -> RespostaPublica:
        """Só os campos autorizados ao solicitante (Final §9); nunca dados_extraidos."""
        # Aprovada ainda não é do cidadão: a resposta é dele quando entregue.
        liberada = self.situacao is SituacaoSolicitacao.RESPONDIDA
        espera_o_cidadao = self.situacao is SituacaoSolicitacao.AGUARDANDO_COMPLEMENTACAO
        return RespostaPublica(
            protocolo=self.protocolo,
            situacao=self.situacao,
            resposta=self.minuta_resposta if liberada else None,
            # Um título por documento, mesmo que a minuta cite vários trechos dele.
            fontes=list(dict.fromkeys(f.titulo for f in self.fontes)) if liberada else [],
            # A lista que o revisor confirmou; as pendências do agente são proposta interna.
            pendencias=self.revisao.pendencias if espera_o_cidadao and self.revisao else [],
        )


class RespostaPublica(_Base):
    protocolo: str
    situacao: SituacaoSolicitacao
    resposta: str | None
    fontes: list[str]
    pendencias: list[str]
