"""Leitura da trilha, comum à rota do painel e à exportação."""

from collections.abc import Sequence
from datetime import UTC, date, datetime, time, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from plataforma.persistencia.modelos import EventoAuditoriaModelo


async def trilha(
    sessao: AsyncSession, *, protocolo: str | None = None, relatorio_id: int | None = None
) -> Sequence[EventoAuditoriaModelo]:
    """Os eventos na ordem em que começaram; o id desempata etapas do mesmo instante."""
    consulta = select(EventoAuditoriaModelo)
    if protocolo is not None:
        consulta = consulta.where(EventoAuditoriaModelo.protocolo == protocolo)
    if relatorio_id is not None:
        consulta = consulta.where(EventoAuditoriaModelo.relatorio_id == relatorio_id)
    consulta = consulta.order_by(EventoAuditoriaModelo.inicio, EventoAuditoriaModelo.id)
    return (await sessao.scalars(consulta)).all()


async def do_dia(sessao: AsyncSession, dia: date) -> Sequence[EventoAuditoriaModelo]:
    """Eventos que começaram no dia, em UTC."""
    de = datetime.combine(dia, time.min, tzinfo=UTC)
    consulta = (
        select(EventoAuditoriaModelo)
        .where(EventoAuditoriaModelo.inicio >= de, EventoAuditoriaModelo.inicio < de + timedelta(1))
        .order_by(EventoAuditoriaModelo.inicio, EventoAuditoriaModelo.id)
    )
    return (await sessao.scalars(consulta)).all()
