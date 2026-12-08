"""Criação e transição de solicitações. Toda mudança de situação passa por `transicionar`."""

import hashlib
import hmac
import secrets
from datetime import UTC, datetime

from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from plataforma.aplicacao import limites
from plataforma.contratos.enums import (
    Canal,
    CodigoServico,
    Perfil,
    SituacaoSolicitacao,
    TipoAtor,
)
from plataforma.nucleo.estados import validar_transicao
from plataforma.persistencia.modelos import (
    HistoricoSituacaoModelo,
    SeguradoModelo,
    SolicitacaoModelo,
)

# Sem 0/O, 1/I: o código é lido em voz alta e digitado à mão. 32 símbolos, 8 posições: 40 bits.
_ALFABETO = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def gerar_codigo() -> str:
    codigo = "".join(secrets.choice(_ALFABETO) for _ in range(8))
    return f"{codigo[:4]}-{codigo[4:]}"


def _hash_codigo(codigo: str) -> str:
    normalizado = "".join(c for c in codigo.upper() if c.isalnum())
    return hashlib.sha256(normalizado.encode()).hexdigest()


async def _novo_protocolo(sessao: AsyncSession) -> str:
    numero = (await sessao.execute(text("SELECT nextval('protocolo_seq')"))).scalar_one()
    return f"MTP-{datetime.now(UTC).year}-{numero:06d}"


async def buscar(sessao: AsyncSession, protocolo: str) -> SolicitacaoModelo | None:
    consulta = (
        select(SolicitacaoModelo)
        .where(SolicitacaoModelo.protocolo == protocolo)
        .options(selectinload(SolicitacaoModelo.historico))
    )
    return (await sessao.execute(consulta)).scalar_one_or_none()


async def criar(
    sessao: AsyncSession,
    *,
    servico: CodigoServico,
    texto: str,
    canal: Canal,
    cpf: str | None,
    chave_idempotencia: str | None,
) -> tuple[SolicitacaoModelo, bool, str]:
    """Devolve (solicitação, criada_agora, código de acompanhamento).

    Mesma chave de idempotência devolve a existente com um código novo: o banco só guarda o
    hash, e quem reenvia com a chave é quem abriu o pedido e talvez não tenha visto o código.
    """
    codigo = gerar_codigo()
    if chave_idempotencia is not None:
        existente = (
            await sessao.execute(
                select(SolicitacaoModelo.protocolo).where(
                    SolicitacaoModelo.chave_idempotencia == chave_idempotencia
                )
            )
        ).scalar_one_or_none()
        if existente is not None:
            encontrada = await buscar(sessao, existente)
            assert encontrada is not None
            encontrada.codigo_acompanhamento_hash = _hash_codigo(codigo)
            await sessao.commit()
            return encontrada, False, codigo

    segurado_id = None
    if cpf is not None:
        segurado_id = (
            await sessao.execute(select(SeguradoModelo.id).where(SeguradoModelo.cpf == cpf))
        ).scalar_one_or_none()

    solicitacao = SolicitacaoModelo(
        protocolo=await _novo_protocolo(sessao),
        chave_idempotencia=chave_idempotencia,
        segurado_id=segurado_id,
        servico_codigo=servico,
        situacao=SituacaoSolicitacao.RECEBIDA,
        canal=canal,
        texto_original=texto,
        codigo_acompanhamento_hash=_hash_codigo(codigo),
    )
    solicitacao.historico.append(
        HistoricoSituacaoModelo(
            de=None, para=SituacaoSolicitacao.RECEBIDA, ator_tipo=TipoAtor.SOLICITANTE
        )
    )
    sessao.add(solicitacao)
    try:
        await sessao.commit()
    except IntegrityError:
        # Corrida entre dois envios com a mesma chave: o segundo devolve o primeiro.
        await sessao.rollback()
        if chave_idempotencia is None:
            raise
        return await criar(
            sessao,
            servico=servico,
            texto=texto,
            canal=canal,
            cpf=cpf,
            chave_idempotencia=chave_idempotencia,
        )
    criada = await buscar(sessao, solicitacao.protocolo)
    assert criada is not None
    return criada, True, codigo


async def consultar_andamento(
    sessao: AsyncSession, protocolo: str, codigo: str
) -> SolicitacaoModelo | None:
    """A solicitação, se o código bate com o protocolo. Protocolo inexistente e código errado
    dão o mesmo None, e os dois contam para a trava do protocolo."""
    chave = f"andamento:{protocolo}"
    if await limites.bloqueado(sessao, chave):
        raise limites.MuitasTentativas
    solicitacao = await buscar(sessao, protocolo)
    guardado = solicitacao.codigo_acompanhamento_hash if solicitacao else None
    if guardado is None or not hmac.compare_digest(guardado, _hash_codigo(codigo)):
        await limites.registrar_falha(sessao, chave)
        return None
    return solicitacao


async def transicionar(
    sessao: AsyncSession,
    solicitacao: SolicitacaoModelo,
    para: SituacaoSolicitacao,
    *,
    ator: TipoAtor,
    ator_id: str | None = None,
    perfil: Perfil | None = None,
    justificativa: str | None = None,
) -> None:
    validar_transicao(solicitacao.situacao, para, ator, perfil, justificativa)
    solicitacao.historico.append(
        HistoricoSituacaoModelo(
            de=solicitacao.situacao,
            para=para,
            ator_tipo=ator,
            ator_id=ator_id,
            perfil=perfil,
            justificativa=justificativa,
        )
    )
    solicitacao.situacao = para
    await sessao.commit()
