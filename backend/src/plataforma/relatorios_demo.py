"""Relatórios gerenciais da demonstração (RF08, RF09): o agente redige cada um de verdade, a partir
dos indicadores da gold, e a gestão estratégica decide pelas mesmas funções do painel.

`docker compose exec api python -m plataforma.relatorios_demo`, depois de `camadas` (indicadores) e
de `usuarios_demo`: `analista_gestao` gera e edita, `analista_gestao_2` decide. Custa uma chamada
ao modelo por relatório, e outra a cada correção ou reprovação refeita. Os recortes variam período,
serviço, assunto e desfecho; os passos deixam relatórios em todas as situações: aprovados (os
únicos que o gestor vê), editados, em correção, reprovados e na fila de revisão. Rodar de novo não
duplica: um relatório com os mesmos filtros já existe e é pulado.
"""

import argparse
import asyncio
import sys
from dataclasses import dataclass
from datetime import date
from typing import Literal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from plataforma.contratos.enums import CodigoServico as S
from plataforma.contratos.enums import DecisaoRelatorio, Perfil
from plataforma.indicadores.esquemas import Filtros, SituacaoAtendimento
from plataforma.persistencia.modelos import RelatorioModelo, UsuarioModelo
from plataforma.persistencia.sessao import fabrica_sessoes
from plataforma.relatorios import servico
from plataforma.relatorios.minuta import Redator, redator_configurado
from plataforma.usuarios_demo import login_do_segundo


@dataclass(frozen=True)
class Passo:
    acao: Literal["aprovar", "corrigir", "reprovar", "regerar", "editar"]
    # A justificativa de corrigir e reprovar; em editar, o parágrafo que a gestão acrescenta.
    texto: str | None = None


@dataclass(frozen=True)
class Demo:
    nome: str
    filtros: Filtros
    passos: tuple[Passo, ...] = ()


def _meses(de: tuple[int, int], ate: tuple[int, int]) -> dict[str, date]:
    fim = date(ate[0] + ate[1] // 12, ate[1] % 12 + 1, 1)
    return {"de": date(*de, 1), "ate": date.fromordinal(fim.toordinal() - 1)}


APROVAR = Passo("aprovar")
REGERAR = Passo("regerar")

RELATORIOS = [
    Demo("Ano de 2025", Filtros(**_meses((2025, 1), (2025, 12))), (APROVAR,)),
    Demo("Primeiro semestre de 2026", Filtros(**_meses((2026, 1), (2026, 6))), (APROVAR,)),
    Demo(
        "Últimos doze meses",
        Filtros(**_meses((2025, 12), (2026, 11))),
        (
            Passo(
                "editar",
                "Encaminhamento da gestão: apresentar este relatório na reunião mensal da "
                "diretoria, com atenção aos assuntos de maior procura.",
            ),
            APROVAR,
        ),
    ),
    Demo("Terceiro trimestre de 2026", Filtros(**_meses((2026, 7), (2026, 9))), (APROVAR,)),
    Demo("Outubro e novembro de 2026", Filtros(**_meses((2026, 10), (2026, 11)))),
    Demo("Revisão de benefício (MTP08)", Filtros(servico=S.MTP08), (APROVAR,)),
    Demo(
        "Certidão de tempo de contribuição em 2026 (MTP05)",
        Filtros(servico=S.MTP05, **_meses((2026, 1), (2026, 11))),
        (
            Passo(
                "corrigir",
                "Descreva a variação mês a mês e destaque o mês de maior volume de pedidos.",
            ),
            REGERAR,
            APROVAR,
        ),
    ),
    Demo(
        "Averbação de tempo em 2026 (MTP04)",
        Filtros(servico=S.MTP04, **_meses((2026, 1), (2026, 11))),
        (
            Passo(
                "corrigir",
                "Inclua uma recomendação de ação para reduzir os pedidos de complementação.",
            ),
            REGERAR,
        ),
    ),
    Demo(
        "Pensão por morte (MTP03)",
        Filtros(servico=S.MTP03),
        (
            Passo(
                "reprovar",
                "O texto comenta os atendimentos em geral e não o serviço escolhido; refazer "
                "quando o recorte tiver mais meses de pedidos.",
            ),
        ),
    ),
    Demo(
        "Aposentadoria voluntária (MTP01)",
        Filtros(servico=S.MTP01),
        (
            Passo(
                "reprovar",
                "As conclusões não separam os canais; gerar de novo com os mesmos filtros.",
            ),
            REGERAR,
        ),
    ),
    Demo(
        "Dúvidas sobre CTC em 2026",
        Filtros(categoria="ctc", **_meses((2026, 1), (2026, 11))),
        (APROVAR,),
    ),
    Demo(
        "Holerite em 2026",
        Filtros(categoria="holerite", **_meses((2026, 1), (2026, 11))),
        (Passo("corrigir", "Separe as dúvidas sobre holerite por canal de atendimento."),),
    ),
    Demo(
        "Censo e prova de vida em 2026",
        Filtros(categoria="censo_prova_de_vida", **_meses((2026, 1), (2026, 11))),
        (APROVAR,),
    ),
    Demo(
        "Atendimentos não resolvidos",
        Filtros(situacao=SituacaoAtendimento.NAO_RESOLVIDO),
        (APROVAR,),
    ),
    Demo(
        "Telefone mudo em 2026",
        Filtros(categoria="telefone_mudo", **_meses((2026, 1), (2026, 11))),
        (
            Passo(
                "editar",
                "Nota da gestão: levar o tema à equipe de telefonia antes de aprovar.",
            ),
        ),
    ),
    Demo(
        "Concessão de aposentadoria em 2026",
        Filtros(categoria="concessao_aposentadoria", **_meses((2026, 1), (2026, 11))),
    ),
]


async def _conta(sessao: AsyncSession, login: str) -> UsuarioModelo:
    usuario = await sessao.scalar(select(UsuarioModelo).where(UsuarioModelo.login == login))
    if usuario is None:
        sys.exit(f"falta a conta {login}: rode antes o usuarios_demo")
    return usuario


async def _autor_e_revisor(sessao: AsyncSession) -> tuple[UsuarioModelo, UsuarioModelo]:
    """Quem gera ou edita não aprova: as decisões são da segunda pessoa."""
    perfil = Perfil.ANALISTA_GESTAO
    return await _conta(sessao, perfil.value), await _conta(sessao, login_do_segundo(perfil))


async def _seguir(
    sessao: AsyncSession,
    redator: Redator,
    autor: UsuarioModelo,
    revisor: UsuarioModelo,
    relatorio: RelatorioModelo,
    passos: tuple[Passo, ...],
) -> RelatorioModelo:
    for passo in passos:
        match passo.acao:
            case "aprovar":
                relatorio = await servico.decidir(
                    sessao, relatorio, revisor, DecisaoRelatorio.APROVAR, None
                )
            case "corrigir":
                relatorio = await servico.decidir(
                    sessao, relatorio, revisor, DecisaoRelatorio.SOLICITAR_CORRECAO, passo.texto
                )
            case "reprovar":
                relatorio = await servico.decidir(
                    sessao, relatorio, revisor, DecisaoRelatorio.REPROVAR, passo.texto
                )
            case "regerar":
                relatorio = await servico.regerar(sessao, redator, relatorio)
            case "editar":
                texto = f"{servico.versao_atual(relatorio).texto}\n\n{passo.texto}"
                relatorio = await servico.editar(sessao, relatorio, autor, texto)
    return relatorio


async def semear(redator: Redator, demos: list[Demo] = RELATORIOS) -> list[tuple[str, str, int]]:
    """Gera e decide os que faltam; devolve (nome, situação, versões) de cada um gerado agora."""
    feitos: list[tuple[str, str, int]] = []
    async with fabrica_sessoes()() as sessao:
        autor, revisor = await _autor_e_revisor(sessao)
        existentes = list(await sessao.scalars(select(RelatorioModelo.filtros)))
        for demo in demos:
            if demo.filtros.model_dump(mode="json") in existentes:
                continue
            try:
                relatorio = await servico.gerar(sessao, redator, autor, demo.filtros)
                relatorio = await _seguir(sessao, redator, autor, revisor, relatorio, demo.passos)
            except servico.MinutaRecusada as e:
                print(f"{demo.nome}: a barreira recusou a minuta ({e}); fica para outra rodada")
                # O rollback de `gerar` expira as contas carregadas.
                autor, revisor = await _autor_e_revisor(sessao)
                continue
            feitos.append((demo.nome, relatorio.situacao.value, len(relatorio.versoes)))
            print(f"{demo.nome}: {relatorio.situacao.value}, {len(relatorio.versoes)} versão(ões)")
    return feitos


def main() -> None:
    argparse.ArgumentParser(description=__doc__).parse_args()
    feitos = asyncio.run(semear(redator_configurado()))
    print(f"{len(feitos)} relatório(s) gerado(s) agora")


if __name__ == "__main__":
    main()
