"""Anexos de uma solicitação (RF01, RF02): o que entra, por que um arquivo é recusado e o que o
painel vê. A extração do conteúdo é da ingestão; aqui só se aceita ou recusa o original."""

from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, ConfigDict


class FormatoAnexo(StrEnum):
    PDF = "pdf"
    DOCX = "docx"
    XLSX = "xlsx"
    CSV = "csv"
    JSON = "json"
    AUDIO = "audio"


class MotivoRecusa(StrEnum):
    """Código, não frase: a tela escolhe o texto (convenção do front)."""

    FORMATO_NAO_ACEITO = "formato_nao_aceito"
    EXTENSAO_NAO_CONFERE = "extensao_nao_confere"  # "foto.pdf" que não é PDF
    VAZIO = "vazio"
    GRANDE_DEMAIS = "grande_demais"
    CORROMPIDO = "corrompido"
    PROTEGIDO_POR_SENHA = "protegido_por_senha"
    MUITOS_ARQUIVOS = "muitos_arquivos"


class AnexoRecusado(BaseModel):
    indice: int
    nome: str
    motivo: MotivoRecusa


class RecusaDeAnexos(BaseModel):
    """Corpo do 422 quando algum arquivo é recusado: nada é gravado, nem a solicitação."""

    arquivos: list[AnexoRecusado]


class AnexoResumo(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    # O dicionário aponta a origem de um campo pelo sha256; o painel o casa com o nome.
    sha256: str
    nome_original: str
    tipo_mime: str
    tamanho_bytes: int
    criado_em: datetime
    complementacao_id: int | None


class ComplementacaoResumo(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    texto: str
    pendencias: list[str]
    criada_em: datetime
