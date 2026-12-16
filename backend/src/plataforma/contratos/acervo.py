"""Ficha de documento do acervo com os 12 campos do Final §6."""

from datetime import date
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field, HttpUrl

from plataforma.contratos.enums import CodigoServico


class FormatoDocumento(StrEnum):
    PDF = "pdf"
    DOCX = "docx"
    XLSX = "xlsx"
    CSV = "csv"
    JSON = "json"
    HTML = "html"
    OUTRO = "outro"


class SituacaoAcervo(StrEnum):
    PENDENTE = "pendente"  # sem texto utilizável ainda: bloqueado, sem coleta ou à espera de OCR
    COLETADO = "coletado"
    INDEXADO = "indexado"
    DESAUTORIZADO = "desautorizado"  # saiu do manifesto; a busca não devolve mais


class AcaoAcervo(StrEnum):
    SUSPENDEU = "suspendeu"  # tirou da busca; o índice fica e volta sem reindexar
    AUTORIZOU = "autorizou"
    ENVIOU_ARQUIVO = "enviou_arquivo"
    PEDIU_COLETA = "pediu_coleta"
    PEDIU_INDEXACAO = "pediu_indexacao"
    CONCLUIU = "concluiu"  # o worker, com o resultado no detalhe
    FALHOU = "falhou"


class SituacaoVigencia(StrEnum):
    VIGENTE = "vigente"
    REVOGADO = "revogado"


class Vigencia(BaseModel):
    """Situação e fim só quando alguém conferiu: sem eles o documento continua na busca."""

    model_config = ConfigDict(extra="forbid")

    texto: str | None = Field(default=None, min_length=1, description="Como consta na fonte")
    situacao: SituacaoVigencia | None = Field(default=None, description="None se não informada")
    fim: date | None = Field(default=None, description="Último dia em vigor")

    def encerrada(self, hoje: date) -> bool:
        return self.situacao is SituacaoVigencia.REVOGADO or (
            self.fim is not None and self.fim < hoje
        )


class DocumentoAcervo(BaseModel):
    model_config = ConfigDict(extra="forbid")

    identificador: str = Field(pattern=r"^MTPREV-DOC-\d{2,}$")
    titulo: str = Field(min_length=1)
    orgao: str = Field(min_length=1)
    tipo: str = Field(min_length=1, description="Lei, decreto, cartilha, formulário etc.")
    formato: FormatoDocumento
    url: HttpUrl
    data_publicacao: date | None = Field(description="None quando o documento não informa")
    data_acesso: date
    versao: str | None = None
    vigencia: Vigencia | None = Field(default=None, description="None se a fonte nada diz")
    servicos_relacionados: list[CodigoServico] = Field(
        default_factory=list, description="Vazio para documento só institucional"
    )
    finalidade: str = Field(min_length=1)

    def fora_de_vigencia(self, hoje: date) -> bool:
        return self.vigencia is not None and self.vigencia.encerrada(hoje)
