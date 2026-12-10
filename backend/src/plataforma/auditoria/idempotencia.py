"""Retomada idempotente (RF12): antes de repetir uma etapa com efeito fora do sistema (enviar
WhatsApp, gerar o PDF do relatório), pergunte se ela já terminou bem com a mesma chave."""

from sqlalchemy import exists, select
from sqlalchemy.ext.asyncio import AsyncSession

from plataforma.persistencia.modelos import EventoAuditoriaModelo


async def ja_executado(sessao: AsyncSession, chave: str) -> bool:
    # Só o sucesso grava a chave (ver `registrar_evento`): achou, terminou bem.
    consulta = select(exists().where(EventoAuditoriaModelo.chave_idempotencia == chave))
    return bool(await sessao.scalar(consulta))
