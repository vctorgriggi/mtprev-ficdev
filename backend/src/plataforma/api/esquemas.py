from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from plataforma.contratos.enums import (
    Canal,
    CodigoServico,
    Perfil,
    SituacaoSolicitacao,
    TipoAtor,
)


class NovaSolicitacao(BaseModel):
    model_config = ConfigDict(extra="forbid")

    servico: CodigoServico
    texto: str = Field(min_length=3, max_length=5000)
    canal: Canal = Canal.PORTAL
    cpf: str | None = Field(default=None, pattern=r"^\d{11}$")


class EventoHistorico(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    de: SituacaoSolicitacao | None
    para: SituacaoSolicitacao
    ator_tipo: TipoAtor
    perfil: Perfil | None
    justificativa: str | None
    em: datetime


class SolicitacaoResumo(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    protocolo: str
    servico_codigo: CodigoServico
    situacao: SituacaoSolicitacao
    canal: Canal
    criada_em: datetime
    atualizada_em: datetime


class SolicitacaoDetalhe(SolicitacaoResumo):
    texto_original: str
    historico: list[EventoHistorico]


class EtapaAndamento(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    situacao: SituacaoSolicitacao = Field(validation_alias="para")
    em: datetime


class AndamentoPublico(BaseModel):
    """O que qualquer um vê pelo protocolo: sem texto, sem quem mexeu, sem justificativa."""

    model_config = ConfigDict(from_attributes=True)

    protocolo: str
    servico_codigo: CodigoServico
    situacao: SituacaoSolicitacao
    criada_em: datetime
    etapas: list[EtapaAndamento] = Field(validation_alias="historico")


class Credenciais(BaseModel):
    model_config = ConfigDict(extra="forbid")

    login: str = Field(min_length=1, max_length=120)
    senha: str = Field(min_length=1, max_length=200)


class UsuarioLogado(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    login: str
    nome: str
    perfil: Perfil


class SessaoAberta(BaseModel):
    token: str
    expira_em: datetime
    usuario: UsuarioLogado
