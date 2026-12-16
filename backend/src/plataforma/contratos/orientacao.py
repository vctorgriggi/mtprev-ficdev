"""O chatbot de orientação (RF06): o que o portal manda e o que recebe."""

from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl

from plataforma.contratos.enums import CodigoServico

MAXIMO_DE_TURNOS = 6
# Cabem uns dois minutos de fala: quem pergunta por áudio conta a história inteira.
PERGUNTA_MAXIMA = 2000


class TurnoConversa(BaseModel):
    model_config = ConfigDict(extra="forbid")

    papel: Literal["cidadao", "assistente"]
    texto: str = Field(min_length=1, max_length=PERGUNTA_MAXIMA)


class ConsultaOrientacao(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    pergunta: str = Field(min_length=2, max_length=PERGUNTA_MAXIMA)
    # Vem do navegador: o código não confia no que o "assistente" teria dito.
    historico: list[TurnoConversa] = Field(default_factory=list, max_length=MAXIMO_DE_TURNOS)


class PerguntaFalada(BaseModel):
    texto: str


class SituacaoOrientacao(StrEnum):
    RESPONDIDA = "respondida"  # resposta do modelo, conferida pela barreira
    SEM_BASE = "sem_base"  # nada nos documentos sustenta uma resposta
    ESCLARECIMENTO = "esclarecimento"  # pergunta de volta, quando a resposta depende do caso
    ANDAMENTO = "andamento"  # pergunta sobre um pedido: a tela consulta com protocolo e código
    PEDIDO = "pedido"  # quer registrar um pedido: o que separar, e a tela oferece começar
    FORA_DO_ESCOPO = "fora_do_escopo"
    APOIO = "apoio"  # sinal de risco de vida: texto fixo com o CVV, sem chamar o modelo


class FonteOrientacao(BaseModel):
    documento_id: str
    titulo: str
    versao: str | None
    pagina: int | None
    secao: str | None
    url: HttpUrl
    trecho: str


class ServicoIndicado(BaseModel):
    codigo: CodigoServico
    nome: str


class RespostaOrientacao(BaseModel):
    situacao: SituacaoOrientacao
    resposta: str
    fontes: list[FonteOrientacao]
    servico: ServicoIndicado | None
