"""Contas do painel, geridas pelo admin. Ninguém altera a própria conta por aqui: o próprio nome
se muda em `/autenticacao/eu`.

Como o admin que age está ativo e não mexe na própria conta, o painel nunca fica sem admin ativo:
quem tira um admin trava as linhas dos admins ativos e confere, já com a trava, que continua
sendo um deles. Sem isso, dois admins que se desativam ao mesmo tempo deixariam o painel sem
nenhum.
"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from plataforma.aplicacao.autenticacao import (
    buscar_usuario,
    encerrar_sessoes,
    gerar_hash_senha,
    gerar_senha_temporaria,
    normalizar_login,
)
from plataforma.contratos.enums import Perfil
from plataforma.persistencia.modelos import UsuarioModelo


class ContaJaExiste(Exception):
    pass


class ContaPropria(Exception):
    pass


class ContaInexistente(Exception):
    pass


class DeixouDeSerAdmin(Exception):
    """Outro admin tirou o poder de quem age enquanto o pedido estava em curso."""


async def listar(sessao: AsyncSession) -> list[UsuarioModelo]:
    consulta = select(UsuarioModelo).order_by(UsuarioModelo.nome)
    return list((await sessao.execute(consulta)).scalars().all())


async def criar(
    sessao: AsyncSession, *, login: str, nome: str, perfil: Perfil
) -> tuple[UsuarioModelo, str]:
    """Devolve a conta e a senha temporária, que só existe nesta resposta."""
    if await buscar_usuario(sessao, login) is not None:
        raise ContaJaExiste
    senha = gerar_senha_temporaria()
    conta = UsuarioModelo(
        login=normalizar_login(login),
        nome=nome.strip(),
        perfil=perfil,
        senha_hash=await gerar_hash_senha(senha),
        ativo=True,
        troca_senha_pendente=True,
    )
    sessao.add(conta)
    await sessao.commit()
    return conta, senha


async def _alvo(sessao: AsyncSession, ator: UsuarioModelo, login: str) -> UsuarioModelo:
    conta = await buscar_usuario(sessao, login)
    if conta is None:
        raise ContaInexistente
    if conta.id == ator.id:
        raise ContaPropria
    return conta


async def alterar(
    sessao: AsyncSession,
    ator: UsuarioModelo,
    login: str,
    *,
    nome: str | None = None,
    perfil: Perfil | None = None,
    ativo: bool | None = None,
) -> UsuarioModelo:
    conta = await _alvo(sessao, ator, login)
    tira_um_admin = conta.perfil is Perfil.ADMIN and (
        ativo is False or (perfil is not None and perfil is not Perfil.ADMIN)
    )
    if tira_um_admin:
        admins_ativos = await sessao.scalars(
            select(UsuarioModelo.id)
            .where(UsuarioModelo.perfil == Perfil.ADMIN, UsuarioModelo.ativo)
            .with_for_update()
        )
        if ator.id not in set(admins_ativos):
            raise DeixouDeSerAdmin
    if nome is not None:
        conta.nome = nome.strip()
    if perfil is not None:
        conta.perfil = perfil
    if ativo is not None:
        conta.ativo = ativo
        if not ativo:
            await encerrar_sessoes(sessao, conta)
    await sessao.commit()
    return conta


async def redefinir_senha(sessao: AsyncSession, ator: UsuarioModelo, login: str) -> str:
    """Nova senha temporária: as sessões da conta caem e ela troca no próximo acesso."""
    conta = await _alvo(sessao, ator, login)
    senha = gerar_senha_temporaria()
    conta.senha_hash = await gerar_hash_senha(senha)
    conta.troca_senha_pendente = True
    await encerrar_sessoes(sessao, conta)
    await sessao.commit()
    return senha
