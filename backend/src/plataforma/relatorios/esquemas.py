"""O relatório gerencial para fora: a fila, o detalhe com os quadros que o revisor vê ao lado do
texto (RF09) e os corpos das ações."""

from datetime import datetime

from pydantic import BaseModel, Field

from plataforma.contratos.enums import DecisaoRelatorio, SituacaoRelatorio, TipoAtor
from plataforma.indicadores.esquemas import Filtros, Quadro
from plataforma.persistencia.modelos import RelatorioModelo
from plataforma.relatorios import servico
from plataforma.relatorios.minuta import TEXTO_MAX


class ResumoRelatorio(BaseModel):
    id: int
    situacao: SituacaoRelatorio
    filtros: Filtros
    versao_dados: str
    versao_atual: int
    criado_por: str
    criado_em: datetime
    atualizado_em: datetime


class VersaoDoRelatorio(BaseModel):
    numero: int
    texto: str
    autor: TipoAtor
    # Nome de quem editou; nulo quando o autor é o modelo.
    editado_por: str | None
    modelo: str | None
    alertas: list[str]
    criada_em: datetime


class RevisaoDoRelatorio(BaseModel):
    versao: int
    decisao: DecisaoRelatorio
    justificativa: str | None
    revisor: str
    em: datetime


class Relatorio(ResumoRelatorio):
    texto: str
    alertas: list[str] = Field(description="Da versão atual: números sem origem e causas")
    quadros: list[Quadro]
    autores: list[str] = Field(
        description="Logins de quem gerou ou escreveu o texto atual e, por isso, não o aprova"
    )
    versoes: list[VersaoDoRelatorio]
    revisoes: list[RevisaoDoRelatorio]


class EdicaoDoTexto(BaseModel):
    texto: str = Field(min_length=1, max_length=TEXTO_MAX)


class DecisaoSobreRelatorio(BaseModel):
    decisao: DecisaoRelatorio
    justificativa: str | None = Field(
        default=None, max_length=2000, description="Obrigatória para reprovar e pedir correção"
    )


def resumo(r: RelatorioModelo) -> ResumoRelatorio:
    return ResumoRelatorio(
        id=r.id,
        situacao=r.situacao,
        filtros=Filtros.model_validate(r.filtros),
        versao_dados=r.versao_dados,
        versao_atual=r.versoes[-1].numero,
        criado_por=r.criado_por.nome,
        criado_em=r.criado_em,
        atualizado_em=r.atualizado_em,
    )


def detalhe(r: RelatorioModelo) -> Relatorio:
    atual = r.versoes[-1]
    return Relatorio(
        **resumo(r).model_dump(),
        texto=atual.texto,
        alertas=atual.alertas,
        quadros=[Quadro.model_validate(q) for q in r.indicadores],
        autores=servico.autores(r),
        versoes=[
            VersaoDoRelatorio(
                numero=v.numero,
                texto=v.texto,
                autor=v.autor,
                editado_por=v.usuario.nome if v.usuario else None,
                modelo=v.modelo,
                alertas=v.alertas,
                criada_em=v.criada_em,
            )
            for v in r.versoes
        ],
        revisoes=[
            RevisaoDoRelatorio(
                versao=rv.versao,
                decisao=rv.decisao,
                justificativa=rv.justificativa,
                revisor=rv.revisor.nome,
                em=rv.em,
            )
            for rv in r.revisoes
        ],
    )
