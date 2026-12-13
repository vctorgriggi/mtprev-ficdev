"""Relatórios da demonstração com o redator falso de `test_relatorios`: nenhuma chamada paga."""

from datetime import date

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from plataforma import relatorios_demo
from plataforma.aplicacao.autenticacao import gravar_usuario
from plataforma.contratos.enums import CodigoServico, Perfil, TipoAtor
from plataforma.indicadores.esquemas import Filtros
from plataforma.persistencia.modelos import RelatorioModelo
from plataforma.relatorios_demo import APROVAR, REGERAR, Demo, Passo
from tests.test_relatorios import BOM, INVENTADO, RedatorFalso
from tests.test_relatorios import carregados as carregados  # fixture dos indicadores


def _filtros(servico: CodigoServico) -> Filtros:
    return Filtros(de=date(2026, 7, 1), ate=date(2026, 8, 31), servico=servico)


def test_os_recortes_sao_unicos_e_passam_por_todas_as_situacoes() -> None:
    filtros = [d.filtros.model_dump(mode="json") for d in relatorios_demo.RELATORIOS]
    assert len(filtros) == len({str(f) for f in filtros})
    acoes = {p.acao for d in relatorios_demo.RELATORIOS for p in d.passos}
    assert acoes == {"aprovar", "corrigir", "reprovar", "regerar", "editar"}
    assert relatorios_demo._meses((2025, 12), (2026, 2)) == {
        "de": date(2025, 12, 1),
        "ate": date(2026, 2, 28),
    }


@pytest.mark.usefixtures("carregados")
async def test_gera_e_decide_pelas_funcoes_do_painel_sem_duplicar(sessao: AsyncSession) -> None:
    await gravar_usuario(
        sessao,
        login="analista_gestao",
        nome="Gestão",
        perfil=Perfil.ANALISTA_GESTAO,
        senha="x" * 12,
    )
    demos = [
        Demo("aprovado", _filtros(CodigoServico.MTP01), (APROVAR,)),
        Demo(
            "corrigido",
            _filtros(CodigoServico.MTP03),
            (Passo("corrigir", "Mais detalhe."), REGERAR),
        ),
        Demo("reprovado", _filtros(CodigoServico.MTP04), (Passo("reprovar", "Fora do recorte."),)),
        Demo(
            "editado", _filtros(CodigoServico.MTP05), (Passo("editar", "Nota da gestão."), APROVAR)
        ),
        Demo("recusado", _filtros(CodigoServico.MTP08)),
        Demo("na fila", _filtros(CodigoServico.MTP06)),
    ]
    redator = RedatorFalso(BOM, BOM, BOM, BOM, BOM, INVENTADO, INVENTADO, BOM)
    feitos = await relatorios_demo.semear(redator, demos)
    assert feitos == [
        ("aprovado", "aprovado", 1),
        ("corrigido", "em_revisao", 2),
        ("reprovado", "reprovado", 1),
        ("editado", "aprovado", 2),
        ("na fila", "em_revisao", 1),
    ]

    relatorios = (await sessao.scalars(select(RelatorioModelo).order_by(RelatorioModelo.id))).all()
    assert len(relatorios) == 5
    editado = relatorios[3]
    await sessao.refresh(editado, ["versoes"])
    assert editado.versoes[-1].autor is TipoAtor.HUMANO
    assert editado.versoes[-1].texto.endswith("\n\nNota da gestão.")

    # Os mesmos filtros já existem: nada é gerado de novo, só o que a barreira recusou antes.
    assert await relatorios_demo.semear(RedatorFalso(BOM), demos) == [("recusado", "em_revisao", 1)]
