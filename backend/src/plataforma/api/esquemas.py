from datetime import datetime
from typing import Literal, Self

from fastapi import UploadFile
from pydantic import BaseModel, ConfigDict, Field, model_validator

from plataforma.contratos.anexos import AnexoResumo, ComplementacaoResumo
from plataforma.contratos.dicionario import DicionarioResposta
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
    arquivos: list[UploadFile] = Field(
        default_factory=list, description="PDF, DOCX, XLSX, CSV, JSON ou áudio"
    )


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
    arquivos: list[AnexoResumo]
    complementacoes: list[ComplementacaoResumo]
    dicionario: DicionarioResposta | None = None


class EdicaoMinuta(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    texto: str = Field(min_length=1, max_length=5000)
    versao: int = Field(ge=1, description="A versão do dicionário que o revisor editou")


class DecisaoRevisao(BaseModel):
    model_config = ConfigDict(extra="forbid")

    decisao: Literal["aprovada", "reprovada", "em_correcao", "aguardando_complementacao"]
    justificativa: str | None = Field(default=None, max_length=2000)
    versao: int = Field(ge=1, description="A versão do dicionário que o revisor leu")

    @model_validator(mode="after")
    def _justifica(self) -> Self:
        if self.decisao != "aprovada" and not (self.justificativa or "").strip():
            raise ValueError("só a aprovação dispensa justificativa")
        return self


class SolicitacaoRegistrada(BaseModel):
    """Resposta pública da abertura. O código só aparece aqui; o banco guarda o hash."""

    protocolo: str
    situacao: SituacaoSolicitacao
    criada_em: datetime
    codigo_acompanhamento: str


class ConsultaAndamento(BaseModel):
    model_config = ConfigDict(extra="forbid")

    protocolo: str = Field(pattern=r"^MTP-\d{4}-\d{6}$")
    codigo: str = Field(min_length=8, max_length=20)


class NovaComplementacao(BaseModel):
    """O que o solicitante responde às pendências: texto, arquivos ou os dois."""

    model_config = ConfigDict(extra="forbid")

    protocolo: str = Field(pattern=r"^MTP-\d{4}-\d{6}$")
    codigo: str = Field(min_length=8, max_length=20)
    texto: str = Field(default="", max_length=5000)
    arquivos: list[UploadFile] = Field(
        default_factory=list, description="PDF, DOCX, XLSX, CSV, JSON ou áudio"
    )

    @model_validator(mode="after")
    def _algo_enviado(self) -> Self:
        if not self.texto.strip() and not self.arquivos:
            raise ValueError("envie um texto ou um arquivo")
        return self


class EtapaAndamento(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    situacao: SituacaoSolicitacao = Field(validation_alias="para")
    em: datetime


class AndamentoPublico(BaseModel):
    """O que o cidadão vê com protocolo e código: sem texto, sem quem mexeu, sem justificativa."""

    model_config = ConfigDict(from_attributes=True)

    protocolo: str
    servico_codigo: CodigoServico
    situacao: SituacaoSolicitacao
    criada_em: datetime
    etapas: list[EtapaAndamento] = Field(validation_alias="historico")
    # De `DicionarioResposta.resposta_publica`: a resposta só depois da aprovação.
    resposta: str | None = None
    fontes: list[str] = Field(default_factory=list)
    pendencias: list[str] = Field(default_factory=list)


class Credenciais(BaseModel):
    model_config = ConfigDict(extra="forbid")

    login: str = Field(min_length=1, max_length=120)
    senha: str = Field(min_length=1, max_length=200)


class UsuarioLogado(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    login: str
    nome: str
    perfil: Perfil
    troca_senha_pendente: bool


class NovoNome(BaseModel):
    model_config = ConfigDict(extra="forbid")

    nome: str = Field(min_length=3, max_length=120)


class TrocaSenha(BaseModel):
    model_config = ConfigDict(extra="forbid")

    atual: str = Field(min_length=1, max_length=200)
    nova: str = Field(min_length=12, max_length=200)


class ContaPainel(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    login: str
    nome: str
    perfil: Perfil
    ativo: bool
    troca_senha_pendente: bool
    ultimo_acesso_em: datetime | None
    criado_em: datetime


class NovaConta(BaseModel):
    model_config = ConfigDict(extra="forbid")

    login: str = Field(pattern=r"^[a-z0-9][a-z0-9._-]{2,59}$")
    nome: str = Field(min_length=3, max_length=120)
    perfil: Perfil


class AlteracaoConta(BaseModel):
    model_config = ConfigDict(extra="forbid")

    nome: str | None = Field(default=None, min_length=3, max_length=120)
    perfil: Perfil | None = None
    ativo: bool | None = None


class ContaCriada(BaseModel):
    conta: ContaPainel
    senha_temporaria: str


class SenhaTemporaria(BaseModel):
    senha_temporaria: str


class SessaoAberta(BaseModel):
    token: str
    expira_em: datetime
    usuario: UsuarioLogado
