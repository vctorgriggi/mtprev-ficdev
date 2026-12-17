"""Leva os pedidos feitos na plataforma às camadas, só de leitura: a situação continua mudando só
por `aplicacao.solicitacoes`. Cada versão de um pedido é um registro novo na bronze, e a gold conta
a mais recente de cada protocolo, então a mudança de situação não conta o pedido duas vezes."""

from datetime import date, datetime
from zoneinfo import ZoneInfo

from sqlalchemy import ColumnElement, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from plataforma.camadas import bronze, silver
from plataforma.camadas.conjuntos import CONJUNTOS
from plataforma.contratos.enums import SituacaoSolicitacao
from plataforma.contratos.registro_pedido import RegistroPedido
from plataforma.persistencia.modelos import (
    HistoricoSituacaoModelo,
    PedidoSilverModelo,
    SolicitacaoModelo,
)

PEDIDOS = CONJUNTOS["pedidos"]
_FUSO = ZoneInfo("America/Cuiaba")


def _passagens(*situacoes: SituacaoSolicitacao) -> ColumnElement[int]:
    return func.count().filter(HistoricoSituacaoModelo.para.in_(situacoes))


async def copiar(sessao: AsyncSession) -> silver.Refino:
    """Copia os pedidos que mudaram desde a última cópia. Sem mudança, não grava nada."""
    copiada = (
        select(func.max(PedidoSilverModelo.versao))
        .where(PedidoSilverModelo.protocolo == SolicitacaoModelo.protocolo)
        .scalar_subquery()
    )
    mudaram = await sessao.execute(
        # Coluna a coluna: o texto, o CPF e o dono do pedido nem saem do banco.
        select(
            SolicitacaoModelo.protocolo,
            SolicitacaoModelo.versao_registro,
            SolicitacaoModelo.servico_codigo,
            SolicitacaoModelo.canal,
            SolicitacaoModelo.situacao,
            SolicitacaoModelo.criada_em,
            func.max(HistoricoSituacaoModelo.em)
            .filter(HistoricoSituacaoModelo.para == SituacaoSolicitacao.RESPONDIDA)
            .label("respondida_em"),
            _passagens(SituacaoSolicitacao.AGUARDANDO_COMPLEMENTACAO).label("complementacoes"),
            _passagens(SituacaoSolicitacao.REPROVADA, SituacaoSolicitacao.EM_CORRECAO).label(
                "reprovacoes"
            ),
        )
        .outerjoin(
            HistoricoSituacaoModelo, HistoricoSituacaoModelo.solicitacao_id == SolicitacaoModelo.id
        )
        .where(SolicitacaoModelo.versao_registro > func.coalesce(copiada, 0))
        .group_by(SolicitacaoModelo.id)
        .order_by(SolicitacaoModelo.id)
    )
    linhas = [
        RegistroPedido(
            identificador=f"{p.protocolo}:{p.versao_registro}",
            protocolo=p.protocolo,
            versao=p.versao_registro,
            servico=p.servico_codigo,
            canal=p.canal,
            recebida_em=_dia(p.criada_em),
            situacao=p.situacao,
            concluida_em=_dia(p.respondida_em) if p.respondida_em else None,
            complementacoes=p.complementacoes,
            reprovacoes=p.reprovacoes,
        ).model_dump_json()
        for p in mudaram
    ]
    if linhas:
        await bronze.carregar(sessao, PEDIDOS, "plataforma", "\n".join(linhas).encode())
    # Mesmo sem mudança: termina o refino de uma cópia interrompida.
    return await silver.refinar(sessao, PEDIDOS)


def _dia(instante: datetime) -> date:
    return instante.astimezone(_FUSO).date()
