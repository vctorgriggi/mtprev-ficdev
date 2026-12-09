"""Conta, sessão e solicitações do segurado na área logada. O login é o CPF, que na base de
simulação é sempre fictício (`contratos.segurado`)."""

import asyncio
import re
import secrets
from collections.abc import Sequence
from datetime import UTC, datetime, timedelta

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from plataforma.aplicacao import limites, solicitacoes
from plataforma.aplicacao.autenticacao import (
    gerar_hash_senha,
    hash_de_ninguem,
    hash_do_token,
    senha_confere,
)
from plataforma.persistencia.modelos import (
    ContaSeguradoModelo,
    SeguradoModelo,
    SessaoSeguradoModelo,
    SolicitacaoModelo,
)

# Mais curta que a do painel: a área do segurado se abre em computador compartilhado.
DURACAO_SESSAO = timedelta(hours=2)


def normalizar_cpf(cpf: str) -> str:
    return re.sub(r"\D", "", cpf)


async def gravar_conta(
    sessao: AsyncSession, segurado: SeguradoModelo, senha: str
) -> ContaSeguradoModelo:
    """Cria a conta do segurado ou, se já existe, troca a senha, a reativa e encerra as sessões
    abertas com a senha anterior."""
    conta = (
        await sessao.execute(
            select(ContaSeguradoModelo).where(ContaSeguradoModelo.segurado_id == segurado.id)
        )
    ).scalar_one_or_none()
    if conta is None:
        conta = ContaSeguradoModelo(segurado=segurado)
        sessao.add(conta)
    else:
        await sessao.execute(
            update(SessaoSeguradoModelo)
            .where(
                SessaoSeguradoModelo.conta_id == conta.id,
                SessaoSeguradoModelo.encerrada_em.is_(None),
            )
            .values(encerrada_em=datetime.now(UTC))
        )
    conta.senha_hash = await gerar_hash_senha(senha)
    conta.ativo = True
    await sessao.commit()
    return conta


async def entrar(
    sessao: AsyncSession, cpf: str, senha: str
) -> tuple[str, SessaoSeguradoModelo] | None:
    """Devolve (token, sessão) ou None, sem dizer se o erro foi no CPF ou na senha."""
    cpf = normalizar_cpf(cpf)
    chave = f"segurado:{cpf}"
    await limites.tentar(sessao, chave)
    conta = (
        await sessao.execute(
            select(ContaSeguradoModelo)
            .join(SeguradoModelo, SeguradoModelo.id == ContaSeguradoModelo.segurado_id)
            .where(SeguradoModelo.cpf == cpf)
        )
    ).scalar_one_or_none()
    # CPF sem conta também paga o scrypt: o tempo da resposta não revela quem tem acesso.
    armazenado = conta.senha_hash if conta else await asyncio.to_thread(hash_de_ninguem)
    confere = await senha_confere(senha, armazenado)
    if conta is None or not conta.ativo or not confere:
        return None
    await limites.limpar(sessao, chave)
    conta.ultimo_acesso_em = datetime.now(UTC)
    token = secrets.token_urlsafe(32)
    aberta = SessaoSeguradoModelo(
        conta=conta,
        token_hash=hash_do_token(token),
        expira_em=datetime.now(UTC) + DURACAO_SESSAO,
    )
    sessao.add(aberta)
    await sessao.commit()
    await sessao.refresh(conta, ["segurado"])
    return token, aberta


async def segurado_do_token(sessao: AsyncSession, token: str) -> SeguradoModelo | None:
    consulta = (
        select(SeguradoModelo)
        .join(ContaSeguradoModelo, ContaSeguradoModelo.segurado_id == SeguradoModelo.id)
        .join(SessaoSeguradoModelo, SessaoSeguradoModelo.conta_id == ContaSeguradoModelo.id)
        .where(
            SessaoSeguradoModelo.token_hash == hash_do_token(token),
            SessaoSeguradoModelo.encerrada_em.is_(None),
            SessaoSeguradoModelo.expira_em > datetime.now(UTC),
            ContaSeguradoModelo.ativo.is_(True),
        )
    )
    return (await sessao.execute(consulta)).scalar_one_or_none()


async def sair(sessao: AsyncSession, token: str) -> None:
    await sessao.execute(
        update(SessaoSeguradoModelo)
        .where(
            SessaoSeguradoModelo.token_hash == hash_do_token(token),
            SessaoSeguradoModelo.encerrada_em.is_(None),
        )
        .values(encerrada_em=datetime.now(UTC))
    )
    await sessao.commit()


async def solicitacoes_do_segurado(
    sessao: AsyncSession, segurado: SeguradoModelo
) -> Sequence[SolicitacaoModelo]:
    consulta = (
        select(SolicitacaoModelo)
        .where(SolicitacaoModelo.segurado_id == segurado.id)
        .order_by(SolicitacaoModelo.criada_em.desc(), SolicitacaoModelo.id.desc())
    )
    return (await sessao.execute(consulta)).scalars().all()


async def solicitacao_do_segurado(
    sessao: AsyncSession, segurado: SeguradoModelo, protocolo: str
) -> SolicitacaoModelo | None:
    """A solicitação, se for deste segurado; a de outro volta como inexistente."""
    solicitacao = await solicitacoes.buscar(sessao, protocolo)
    if solicitacao is None or solicitacao.segurado_id != segurado.id:
        return None
    return solicitacao
