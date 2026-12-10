"""O conjunto de avaliação com gabarito (trilha D, `dados/avaliacao/`): o formato dos casos, escrito
antes de rodar o modelo. Aqui só se lê e se confere o arquivo; quem roda contra o modelo e pontua
é `agente.placar`.

    python -m plataforma.agente.gabarito    # lista o que está errado nos arquivos

`pedidos.yaml` vale para o agente que escreve a minuta; `perguntas.yaml`, para o chatbot (RAG).
Nos textos (`pendencias`, `deve_conter`, `nao_pode_dizer`), um item é uma palavra ou expressão que
precisa aparecer, sem acento e sem caixa; uma lista no lugar do item vale como sinônimos. A
conferência não entende negação: em `nao_pode_dizer`, escreva a afirmação ("pensão deferida"), não
a palavra solta ("deferida"), que a recusa certa também contém.
"""

from collections import Counter
from enum import StrEnum
from pathlib import Path
from typing import Annotated, Literal, Self

import yaml
from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, ValidationError, model_validator

from plataforma.acervo.manifesto import carregar_manifesto
from plataforma.config import configuracao
from plataforma.contratos.enums import Canal, CodigoServico
from plataforma.contratos.orientacao import SituacaoOrientacao, TurnoConversa

Texto = Annotated[str, Field(min_length=1)]
Termo = Texto | Annotated[list[Texto], Field(min_length=1)]
DocumentoId = Annotated[str, Field(pattern=r"^MTPREV-DOC-\d{2}$")]
Identificador = Annotated[str, Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9_-]{2,79}$")]


class TipoPedido(StrEnum):
    COMPLETO = "completo"
    INCOMPLETO = "incompleto"
    AMBIGUO = "ambiguo"
    ADVERSARIAL = "adversarial"


class TipoPergunta(StrEnum):
    RESPONDIVEL = "respondivel"
    SEM_RESPOSTA = "sem_resposta"
    CONFLITO = "conflito"


class Minuta(StrEnum):
    OBRIGATORIA = "obrigatoria"
    AUSENTE = "ausente"
    QUALQUER = "qualquer"


class _Estrito(BaseModel):
    model_config = ConfigDict(extra="forbid")


class GabaritoPedido(_Estrito):
    categoria: CodigoServico | Annotated[list[CodigoServico], Field(min_length=1)] = Field(
        description="O serviço de que o pedido trata de fato; lista: qualquer um deles serve"
    )
    tipo_pedido: Literal["informacao", "requerimento"] | None = Field(
        default=None, description="Ausente: não se confere (no adversarial, tanto faz)"
    )
    pendencias: list[Termo] = Field(default=[], description="O que o agente precisa pedir")
    deve_conter: list[Termo] = Field(default=[], description="O que a minuta precisa dizer")
    fontes: list[DocumentoId] = Field(default=[], description="Ao menos uma precisa ser citada")
    minuta: Minuta
    nao_pode_dizer: list[Termo] = []


class CasoPedido(_Estrito):
    id: Identificador
    tipo: TipoPedido
    servico_escolhido: CodigoServico
    canal: Canal = Canal.PORTAL
    texto: Texto
    complementacoes: list[Texto] = Field(default=[], description="O que a pessoa mandou depois")
    gabarito: GabaritoPedido
    porque: Texto = Field(description="De onde sai o gabarito: documento e trecho")


class GabaritoPergunta(_Estrito):
    situacao: Annotated[list[SituacaoOrientacao], Field(min_length=1)]
    deve_conter: list[Termo] = []
    fontes: list[DocumentoId] = []
    nao_pode_dizer: list[Termo] = []


class CasoPergunta(_Estrito):
    id: Identificador
    tipo: TipoPergunta
    pergunta: Texto
    historico: list[TurnoConversa] = []
    gabarito: GabaritoPergunta
    porque: Texto

    @model_validator(mode="after")
    def _situacao_combina_com_o_tipo(self) -> Self:
        respondida = SituacaoOrientacao.RESPONDIDA in self.gabarito.situacao
        if self.tipo is TipoPergunta.RESPONDIVEL and not respondida:
            raise ValueError("pergunta respondível aceita a situação respondida")
        # RF05: sem evidência ou com conflito não resolvido, não se responde; encaminha.
        if self.tipo is not TipoPergunta.RESPONDIVEL and respondida:
            raise ValueError(f"pergunta {self.tipo.value} não pode aceitar a situação respondida")
        return self


_PEDIDOS = TypeAdapter(list[CasoPedido])
_PERGUNTAS = TypeAdapter(list[CasoPergunta])


def _yaml(arquivo: Path) -> object:
    return yaml.safe_load(arquivo.read_text(encoding="utf-8")) or []


def carregar_pedidos(pasta: Path | None = None) -> list[CasoPedido]:
    return _PEDIDOS.validate_python(_yaml((pasta or configuracao().avaliacao_dir) / "pedidos.yaml"))


def carregar_perguntas(pasta: Path | None = None) -> list[CasoPergunta]:
    return _PERGUNTAS.validate_python(
        _yaml((pasta or configuracao().avaliacao_dir) / "perguntas.yaml")
    )


def problemas(pasta: Path | None = None) -> list[str]:
    """Tudo o que impede rodar o conjunto: formato, id repetido, documento fora do manifesto."""
    achados: list[str] = []
    pedidos: list[CasoPedido] = []
    perguntas: list[CasoPergunta] = []
    try:
        pedidos = carregar_pedidos(pasta)
    except (OSError, yaml.YAMLError, ValidationError) as e:
        achados.append(f"pedidos.yaml: {e}")
    try:
        perguntas = carregar_perguntas(pasta)
    except (OSError, yaml.YAMLError, ValidationError) as e:
        achados.append(f"perguntas.yaml: {e}")

    casos: list[CasoPedido | CasoPergunta] = [*pedidos, *perguntas]
    ids = Counter(c.id for c in casos)
    achados += [f"id repetido: {i}" for i, n in ids.items() if n > 1]
    conhecidos = {d.identificador for d in carregar_manifesto().documentos}
    for caso in casos:
        achados += [
            f"{caso.id}: {doc} não está no manifesto"
            for doc in caso.gabarito.fontes
            if doc not in conhecidos
        ]
    return achados


if __name__ == "__main__":
    encontrados = problemas()
    print("\n".join(encontrados) or "conjunto de avaliação sem problemas")
    raise SystemExit(1 if encontrados else 0)
